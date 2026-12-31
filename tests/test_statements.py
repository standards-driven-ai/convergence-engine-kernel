"""Signed statements and the pre-merge gate: a mark counts only when its member signed a statement covering it.

Every key here is a throwaway made by ssh-keygen inside the test's own temporary directory.
"""

import dataclasses
import datetime
import shutil
import subprocess
from collections.abc import Callable, Iterator
from pathlib import Path, PurePosixPath
from typing import Any

import pytest

from convergence_engine_kernel.document_kinds import FieldDeclaration, LocatedDocument, kernel_kinds
from convergence_engine_kernel.errors import InvalidArgument, MalformedDocument
from convergence_engine_kernel.grants.workspaces import WorkspaceDocuments, register_workspace
from convergence_engine_kernel.lint.config import members_and_grants_workspace_uuid_in
from convergence_engine_kernel.machine_settings import set_group_workspace
from convergence_engine_kernel.review.battery import change_records_signed, gate_merge, members_and_grants_govern, members_for_signing
from convergence_engine_kernel.review.cli import main as review_main
from convergence_engine_kernel.review.diff import FileChange
from convergence_engine_kernel.review.selection import ChangedFile
from convergence_engine_kernel.statements.coverage import UNNAMED_SIGNER, named_member, public_keys, requirements, signing_key_problems
from convergence_engine_kernel.statements.model import (
    CoveredDocument,
    Statement,
    digest,
    parse_statement,
    render_statement,
    statement_path,
)
from convergence_engine_kernel.statements.sign import sign_statement
from convergence_engine_kernel.statements.signatures import sign_file, signature_verifies
from tests.conftest import fixed_uuid

pytestmark = pytest.mark.skipif(shutil.which("ssh-keygen") is None, reason="needs OpenSSH's ssh-keygen")

FOUNDER, EDITOR = fixed_uuid(901, 4), fixed_uuid(902, 4)
NOW = datetime.datetime(2026, 12, 8, 4, 10, 7, tzinfo=datetime.UTC)
LINT = 'governed_dirs: [members, decisions, changes]\nscanned_suffixes: [".md"]\nexcluded_dirs: [".git"]\n'
DECISION = "decisions/2026/12/2026-12-08-a-ruling.md"
ROOT_SLUG = "2026-12-07-the-root"
ROOT_GRANT_TEXT = (
    f'---\ngrant_uuid: {fixed_uuid(920, 4)}\ngrant_slug: {ROOT_SLUG}\ntitle: "The root"\n'
    f"document_schema_version: 1\nmember_uuid: {FOUNDER}\n"
    "basis: bootstrap\nstarts_on: 2026-12-07\nstatements: []\n---\n\n# The root\n"
)
CHANGE = "changes/2026/12/08/a-change.md"
OWN_WORKSPACE, GROUP_WORKSPACE = fixed_uuid(930, 4), fixed_uuid(931, 4)


def workspace_identity(workspace_uuid: str) -> str:
    return f"workspace_uuid: {workspace_uuid}\nworkspace_slug: group\nworkspace_name: Group\n"


def run_git(root: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, text=True, check=True).stdout


def make_key(directory: Path, name: str) -> tuple[Path, str]:
    key = directory / name
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", name, "-f", str(key)], check=True)
    return key, key.with_suffix(".pub").read_text().strip()


def member(member_uuid: str, slug: str, keys: list[str]) -> str:
    listed = ", ".join(f'"{key}"' for key in keys)
    header = f'member_uuid: {member_uuid}\nmember_slug: {slug}\ntitle: "A member"\ndocument_schema_version: 1\nmember_status: active\nsigning_keys: [{listed}]\n'  # noqa: E501
    return f"---\n{header}---\n\n# A member\n\n## Member\n\nA role.\n"


def mark(member_uuid: str) -> str:
    return (
        f"ratified: {{member_uuid: {member_uuid}, capability: ratify-decision, ratified_on: 2026-12-08, "
        'source: "https://example.invalid/pull/1"}\n'
    )


def decision(signed_by: str | None, body: str = "The ruling.") -> str:
    signed = mark(signed_by) if signed_by else ""
    return f'---\ndecision_uuid: {fixed_uuid(910, 4)}\ntitle: "A ruling"\ndocument_schema_version: 1\n{signed}---\n\n# A ruling\n\n{body}\n'


class Repository:
    """A workspace holding its own members and grants, or, with `holds_members` false, an official repository holding none."""

    def __init__(self, root: Path, keys: Path, holds_members: bool = True) -> None:
        self.root, self.keys = root, keys
        self.founder_key, founder_public = make_key(keys, "founder")
        self.editor_key, editor_public = make_key(keys, "editor")
        self.stranger_key, self.stranger_public = make_key(keys, "stranger")
        self.write(".engine-lint.yaml", LINT)
        if holds_members:
            self.write("workspace.yaml", workspace_identity(OWN_WORKSPACE))
            self.write("members/founder.md", member(FOUNDER, "founder", [founder_public]))
            self.write("members/editor.md", member(EDITOR, "editor", [editor_public]))
            self.write(f"grants/{ROOT_SLUG}.md", ROOT_GRANT_TEXT)
        self.write(DECISION, decision(None))
        self.founder_public, self.editor_public = founder_public, editor_public
        run_git(root, "init", "-q", "-b", "main")
        run_git(root, "config", "user.email", "test@example.invalid")
        run_git(root, "config", "user.name", "test")
        self.commit("start")
        run_git(root, "checkout", "-q", "-b", "request")
        self.minted = 0
        self.merges = 0

    def write(self, relative: str, text: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(self, message: str) -> None:
        run_git(self.root, "add", "-A")
        run_git(self.root, "commit", "-q", "-m", message)

    def mint(self) -> str:
        self.minted += 1
        return fixed_uuid(950 + self.minted, 4)

    def sign(self, member_uuid: str, key: Path) -> Path:
        members = members_for_signing(self.root, "main", lambda _uuid: pytest.fail("no workspace is named"))
        return sign_statement(self.root, "main", member_uuid, key, kernel_kinds(), members, NOW, self.mint)

    def gate(self) -> list[str]:
        self.commit("the request")
        return gate_merge(self.root, "main", "HEAD", lambda _uuid: pytest.fail("no workspace is named"))

    def merge(self) -> None:
        branch = run_git(self.root, "rev-parse", "--abbrev-ref", "HEAD").strip()
        run_git(self.root, "checkout", "-q", "main")
        run_git(self.root, "merge", "-q", "--ff-only", branch)
        self.merges += 1
        run_git(self.root, "checkout", "-q", "-b", f"request-{self.merges}")


@pytest.fixture
def repository(tmp_path: Path) -> Iterator[Repository]:
    (tmp_path / "repository").mkdir()
    (tmp_path / "keys").mkdir()
    yield Repository(tmp_path / "repository", tmp_path / "keys")


@pytest.fixture
def official(tmp_path: Path) -> Iterator[Repository]:
    (tmp_path / "official").mkdir()
    (tmp_path / "keys").mkdir()
    yield Repository(tmp_path / "official", tmp_path / "keys", holds_members=False)


def group_workspace(root: Path, founder_keys: list[str]) -> Path:
    """The group workspace this machine acts for, on main: the founder, listing `founder_keys`, holds its root grant."""
    files = {
        "workspace.yaml": workspace_identity(GROUP_WORKSPACE),
        "members/founder.md": member(FOUNDER, "founder", founder_keys),
        f"grants/{ROOT_SLUG}.md": ROOT_GRANT_TEXT,
    }
    for relative, text in files.items():
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text(text, encoding="utf-8")
    run_git(root, "init", "-q", "-b", "main")
    run_git(root, "add", "-A")
    run_git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "the group")
    register_workspace(GROUP_WORKSPACE, root)
    set_group_workspace(GROUP_WORKSPACE)
    return root


class TestTheStatement:
    def test_it_renders_and_parses_back(self) -> None:
        statement = Statement(fixed_uuid(1, 4), FOUNDER, NOW, (CoveredDocument(DECISION, None, digest(b"x"), None),))
        assert parse_statement(render_statement(statement)) == statement
        assert statement_path(statement.statement_uuid, NOW) == f"statements/2026-12-08-0410-{statement.statement_uuid}.yaml"

    @pytest.mark.parametrize(
        ("change", "expected"),
        [
            (lambda text: text.replace("made_at: 2026-12-08T04:10:07Z", "made_at: 2026-12-07T16:10:07-12:00"), "in UTC"),
            (lambda text: text.replace("member_uuid: ", "member: "), "in that order"),
            (lambda text: text.replace("before_sha256: null", "before_sha256: abc"), "SHA-256"),
            (lambda text: text.replace(f"after_sha256: {digest(b'x')}", "after_sha256: null"), "neither before nor after"),
            (lambda text: text.replace('path: "decisions', 'path: "../decisions'), "repository path"),
            (lambda text: "covers: [", "does not parse"),
        ],
    )
    def test_a_malformed_statement_is_refused(self, change: Callable[[str], str], expected: str) -> None:
        statement = Statement(fixed_uuid(1, 4), FOUNDER, NOW, (CoveredDocument(DECISION, None, digest(b"x"), None),))
        with pytest.raises(MalformedDocument, match=expected):
            parse_statement(change(render_statement(statement)))

    def test_a_signature_verifies_only_with_the_signers_key_and_bytes(self, tmp_path: Path) -> None:
        key, public = make_key(tmp_path, "one")
        _other, other_public = make_key(tmp_path, "two")
        file = tmp_path / "statement.yaml"
        file.write_text("made: yes\n")
        signature = sign_file(file, key).read_bytes()
        assert signature_verifies(b"made: yes\n", signature, FOUNDER, (public,))
        assert not signature_verifies(b"made: no\n", signature, FOUNDER, (public,))
        assert not signature_verifies(b"made: yes\n", signature, FOUNDER, (other_public,))
        assert not signature_verifies(b"made: yes\n", signature, FOUNDER, ())

    def test_member_keys_are_read_without_their_comments(self) -> None:
        assert public_keys(["ssh-ed25519 AAAAC3Nz comment here", "ssh-rsa AAAA", "ssh-ed25519 AAA\nevil"]) == ("ssh-ed25519 AAAAC3Nz",)
        assert signing_key_problems(["ssh-ed25519 AAAAC3Nz"]) == []
        assert signing_key_problems([]) and signing_key_problems(["ssh-rsa AAAA"])


class TestTheGate:
    def test_a_mark_covered_by_its_members_statement_passes(self, repository: Repository) -> None:
        repository.write(DECISION, decision(FOUNDER))
        repository.sign(FOUNDER, repository.founder_key)
        assert repository.gate() == []

    def test_a_forged_mark_with_no_statement_is_refused(self, repository: Repository) -> None:
        repository.write(DECISION, decision(FOUNDER))
        assert repository.gate() == [f"{DECISION}: its mark needs a statement signed by member {FOUNDER}, covering it"]

    def test_a_statement_signed_with_another_key_is_refused(self, repository: Repository) -> None:
        repository.write(DECISION, decision(FOUNDER))
        repository.sign(FOUNDER, repository.stranger_key)
        problems = repository.gate()
        assert any("not signed by a key member" in problem for problem in problems)
        assert any("needs a statement signed by member" in problem for problem in problems)

    def test_a_key_added_in_the_same_request_does_not_count(self, repository: Repository) -> None:
        text = (repository.root / "members/founder.md").read_text()
        repository.write("members/founder.md", text.replace("signing_keys: [", f'signing_keys: ["{repository.stranger_public}", '))
        repository.write(DECISION, decision(FOUNDER))
        repository.sign(FOUNDER, repository.stranger_key)
        assert any("not signed by a key" in problem for problem in repository.gate())

    def test_another_member_cannot_sign_for_the_member_the_mark_names(self, repository: Repository) -> None:
        repository.write(DECISION, decision(FOUNDER))
        with pytest.raises(InvalidArgument, match="nothing in this request needs a statement"):
            repository.sign(EDITOR, repository.editor_key)

    def test_a_statement_changed_after_signing_is_refused(self, repository: Repository) -> None:
        repository.write(DECISION, decision(FOUNDER))
        path = repository.sign(FOUNDER, repository.founder_key)
        path.write_text(path.read_text().replace("2026-12-08T04:10:07Z", "2026-12-08T04:10:08Z"))
        assert any("not signed by a key" in problem for problem in repository.gate())

    def test_a_document_changed_after_signing_is_refused(self, repository: Repository) -> None:
        repository.write(DECISION, decision(FOUNDER))
        repository.sign(FOUNDER, repository.founder_key)
        repository.write(DECISION, decision(FOUNDER, "A different ruling."))
        assert any("do not match" in problem for problem in repository.gate())

    def test_a_replayed_statement_is_refused(self, repository: Repository) -> None:
        repository.write(DECISION, decision(FOUNDER))
        first = repository.sign(FOUNDER, repository.founder_key)
        assert repository.gate() == []
        repository.merge()
        saved, saved_signature = first.read_bytes(), first.with_name(first.name + ".sig").read_bytes()
        repository.write(DECISION, decision(FOUNDER, "Edited under the mark."))
        copy = repository.root / "statements" / ("2026-12-09-0000-" + first.name.split("-", 4)[4])
        copy.write_bytes(saved)
        copy.with_name(copy.name + ".sig").write_bytes(saved_signature)
        problems = repository.gate()
        assert any("is already used" in problem for problem in problems)
        assert any("needs a statement signed by member" in problem for problem in problems)

    def test_a_replay_under_a_new_uuid_breaks_its_signature(self, repository: Repository) -> None:
        repository.write(DECISION, decision(FOUNDER))
        first = repository.sign(FOUNDER, repository.founder_key)
        repository.gate()
        repository.merge()
        repository.write(DECISION, decision(FOUNDER, "Edited under the mark."))
        old_uuid, new_uuid = first.name[16:-5], fixed_uuid(999, 4)
        replay = repository.root / statement_path(new_uuid, NOW)
        replay.write_text(first.read_text().replace(old_uuid, new_uuid))
        replay.with_name(replay.name + ".sig").write_bytes(first.with_name(first.name + ".sig").read_bytes())
        assert any("not signed by a key" in problem for problem in repository.gate())

    def test_a_merged_statement_is_append_only(self, repository: Repository) -> None:
        repository.write(DECISION, decision(FOUNDER))
        first = repository.sign(FOUNDER, repository.founder_key)
        repository.gate()
        repository.merge()
        first.unlink()
        assert any("never changed, moved or removed" in problem for problem in repository.gate())

    def test_a_statement_covering_what_needs_none_is_refused(self, repository: Repository) -> None:
        repository.write("decisions/2026/12/2026-12-08-unsigned.md", decision(None))
        statement = Statement(
            fixed_uuid(980, 4), FOUNDER, NOW, (CoveredDocument("decisions/2026/12/2026-12-08-unsigned.md", None, digest(b"x"), None),)
        )
        path = repository.root / statement_path(statement.statement_uuid, NOW)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_statement(statement))
        sign_file(path, repository.founder_key)
        assert any("which needs no statement" in problem for problem in repository.gate())

    def test_removing_a_mark_needs_the_statement_of_the_member_it_named(self, repository: Repository) -> None:
        repository.write(DECISION, decision(FOUNDER))
        repository.sign(FOUNDER, repository.founder_key)
        repository.gate()
        repository.merge()
        repository.write(DECISION, decision(None))
        assert repository.gate() == [f"{DECISION}: its mark needs a statement signed by member {FOUNDER}, covering it"]
        repository.sign(FOUNDER, repository.founder_key)
        assert repository.gate() == []

    def test_replacing_a_mark_needs_both_members(self, repository: Repository) -> None:
        repository.write(DECISION, decision(FOUNDER))
        repository.sign(FOUNDER, repository.founder_key)
        repository.gate()
        repository.merge()
        repository.write(DECISION, decision(EDITOR))
        repository.sign(EDITOR, repository.editor_key)
        assert repository.gate() == [f"{DECISION}: its mark needs a statement signed by member {FOUNDER}, covering it"]

    def test_a_change_sign_off_is_covered_the_same_way(self, repository: Repository) -> None:
        change = decision(FOUNDER).replace("decision_uuid", "change_uuid").replace("ratify-decision", "ratify-change")
        repository.write(CHANGE, change)
        assert repository.gate() == [f"{CHANGE}: its mark needs a statement signed by member {FOUNDER}, covering it"]
        statement = repository.sign(FOUNDER, repository.founder_key)
        assert CHANGE in statement.read_text() and repository.gate() == []

    def test_the_next_statement_names_the_one_before(self, repository: Repository) -> None:
        repository.write(DECISION, decision(FOUNDER))
        first = repository.sign(FOUNDER, repository.founder_key)
        repository.gate()
        repository.merge()
        repository.write(DECISION, decision(FOUNDER, "Edited under the mark."))
        second = parse_statement(repository.sign(FOUNDER, repository.founder_key).read_text())
        assert second.covers[0].previous_statement_uuid == first.name[16:-5]
        assert repository.gate() == []


BACKLOG_ITEM = "backlog/an-idea.md"
AGENT_FORM = (
    f'{{agent_definition: {{document_kind: agent_definition, document_uuid: {fixed_uuid(960, 4)}, document_title: "Engine Lead", '
    "version: v1}, model: claude-opus-5-5}"
)


def backlog_item(written_by: str | None, body: str = "An idea.") -> str:
    made = f"written_by: {written_by}\n" if written_by else ""
    return f'---\nbacklog_item_uuid: {fixed_uuid(912, 4)}\ntitle: "An idea"\ndocument_schema_version: 4\n{made}---\n\n# An idea\n\n{body}\n'


def made_by(member_uuid: str) -> str:
    return f"{{member_uuid: {member_uuid}}}"


def needs(path: str, field: str, member_uuid: str) -> str:
    return f"{path}: its {field}, which names the member as acting needs a statement signed by member {member_uuid}, covering it"


class TestAMemberNamedAsActor:
    """A field naming a member as the one who did or supplied something counts only under that member's signed statement
    (decision:2026-12-28-a-member-named-as-actor-counts-only-under-their-signed-statement)."""

    def test_a_document_naming_a_member_as_its_maker_needs_that_members_statement(self, repository: Repository) -> None:
        repository.write(BACKLOG_ITEM, backlog_item(made_by(FOUNDER)))
        assert repository.gate() == [needs(BACKLOG_ITEM, "written_by", FOUNDER)]

    def test_the_members_own_statement_covers_it(self, repository: Repository) -> None:
        repository.write(BACKLOG_ITEM, backlog_item(made_by(FOUNDER)))
        statement = repository.sign(FOUNDER, repository.founder_key)
        assert BACKLOG_ITEM in statement.read_text() and repository.gate() == []

    def test_another_member_cannot_sign_for_it(self, repository: Repository) -> None:
        repository.write(BACKLOG_ITEM, backlog_item(made_by(FOUNDER)))
        with pytest.raises(InvalidArgument, match="nothing in this request needs a statement"):
            repository.sign(EDITOR, repository.editor_key)

    def test_a_document_an_agent_made_needs_no_statement(self, repository: Repository) -> None:
        repository.write(BACKLOG_ITEM, backlog_item(AGENT_FORM))
        assert repository.gate() == []

    def test_editing_the_document_while_it_names_the_same_member_needs_none(self, repository: Repository) -> None:
        repository.write(BACKLOG_ITEM, backlog_item(made_by(FOUNDER)))
        repository.sign(FOUNDER, repository.founder_key)
        repository.gate()
        repository.merge()
        repository.write(BACKLOG_ITEM, backlog_item(made_by(FOUNDER), "A sharper idea."))
        assert repository.gate() == []

    def test_naming_another_member_needs_both(self, repository: Repository) -> None:
        repository.write(BACKLOG_ITEM, backlog_item(made_by(FOUNDER)))
        repository.sign(FOUNDER, repository.founder_key)
        repository.gate()
        repository.merge()
        repository.write(BACKLOG_ITEM, backlog_item(made_by(EDITOR)))
        assert repository.gate() == [needs(BACKLOG_ITEM, "written_by", EDITOR), needs(BACKLOG_ITEM, "written_by", FOUNDER)]

    def test_taking_a_member_out_needs_the_member_it_named(self, repository: Repository) -> None:
        repository.write(BACKLOG_ITEM, backlog_item(made_by(FOUNDER)))
        repository.sign(FOUNDER, repository.founder_key)
        repository.gate()
        repository.merge()
        repository.write(BACKLOG_ITEM, backlog_item(AGENT_FORM))
        assert repository.gate() == [needs(BACKLOG_ITEM, "written_by", FOUNDER)]

    def test_a_signed_document_needs_its_mark_and_its_maker(self, repository: Repository) -> None:
        change = decision(FOUNDER).replace("decision_uuid", "change_uuid").replace("ratify-decision", "ratify-change")
        repository.write(CHANGE, change.replace("ratified:", f"written_by: {made_by(EDITOR)}\nratified:"))
        assert repository.gate() == [
            f"{CHANGE}: its mark needs a statement signed by member {FOUNDER}, covering it",
            needs(CHANGE, "written_by", EDITOR),
        ]
        repository.sign(FOUNDER, repository.founder_key)
        repository.sign(EDITOR, repository.editor_key)
        assert repository.gate() == []


class EveryPathIs:
    def __init__(self, located: LocatedDocument) -> None:
        self.located = located

    def locate(self, relative_path: PurePosixPath) -> LocatedDocument | None:
        return self.located


class TestNamedMember:
    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            (None, None),
            (FOUNDER, FOUNDER),
            ({"engine_uuid": OWN_WORKSPACE, "member_uuid": FOUNDER}, FOUNDER),
            ({"agent_definition": {}, "model": "claude-opus-5-5"}, None),
            ({"member_uuid": 7}, UNNAMED_SIGNER),
            ([FOUNDER], UNNAMED_SIGNER),
        ],
    )
    def test_the_member_a_field_names(self, value: Any, expected: str | None) -> None:
        assert named_member(value) == expected

    def test_a_uuid_field_another_repository_declares_is_covered_the_same_way(self) -> None:
        backlog = kernel_kinds()["backlog_item"]
        supplied = FieldDeclaration("supplied_by_member_uuid", "uuid", False, None, (), True)
        kind = dataclasses.replace(backlog, fields=(*backlog.fields, supplied))
        locator = EveryPathIs(LocatedDocument(kind, "an-idea"))
        old = backlog_item(None).encode()
        new = (
            backlog_item(None)
            .replace("document_schema_version: 4\n", f"document_schema_version: 4\nsupplied_by_member_uuid: {EDITOR}\n")
            .encode()
        )
        needed, _refused = requirements([BACKLOG_ITEM], lambda _p: old, lambda _p: new, locator, frozenset())
        assert [(each.path, each.acceptable) for each in needed] == [(BACKLOG_ITEM, frozenset({EDITOR}))]
        unchanged, _refused = requirements([BACKLOG_ITEM], lambda _p: new, lambda _p: new, locator, frozenset())
        assert unchanged == []


class TestTheBatteryReadsChangeRecords:
    @staticmethod
    def changed(path: str, text: str) -> ChangedFile:
        return ChangedFile(FileChange(path, None, "added", ((1, "x"),), ()), None, text)

    def test_a_request_is_signed_when_every_change_record_carries_a_signature(self) -> None:
        signed = self.changed(CHANGE, decision(FOUNDER))
        draft = self.changed("changes/2026/12/08/another.md", decision(None))
        assert change_records_signed((signed,)) == ((CHANGE,), True)
        assert change_records_signed((signed, draft))[1] is False
        assert change_records_signed((self.changed(DECISION, decision(FOUNDER)),)) == ((), False)


def with_keys(text: str, keys: list[str]) -> str:
    start = text.index("signing_keys: [")
    end = text.index("]\n", start)
    return text[:start] + "signing_keys: [" + ", ".join(f'"{key}"' for key in keys) + text[end:]


class TestMemberDocumentsAndKeys:
    def test_a_member_adds_a_key_with_a_key_already_listed(self, repository: Repository) -> None:
        founder = repository.root / "members/founder.md"
        founder.write_text(with_keys(founder.read_text(), [repository.founder_public, repository.stranger_public]))
        assert repository.gate() == [
            "members/founder.md: a change to the member's own document, keys included needs a statement signed by member "
            f"{FOUNDER}, covering it"
        ]
        repository.sign(FOUNDER, repository.founder_key)
        assert repository.gate() == []

    def test_a_key_cannot_sign_its_own_addition(self, repository: Repository) -> None:
        founder = repository.root / "members/founder.md"
        founder.write_text(with_keys(founder.read_text(), [repository.founder_public, repository.stranger_public]))
        repository.sign(FOUNDER, repository.stranger_key)
        assert any("not signed by a key" in problem for problem in repository.gate())

    def test_a_member_retires_a_key_and_the_retired_key_stops_counting(self, repository: Repository) -> None:
        founder = repository.root / "members/founder.md"
        founder.write_text(with_keys(founder.read_text(), [repository.founder_public, repository.stranger_public]))
        repository.sign(FOUNDER, repository.founder_key)
        repository.gate()
        repository.merge()
        founder.write_text(with_keys(founder.read_text(), [repository.stranger_public]))
        repository.sign(FOUNDER, repository.stranger_key)
        assert repository.gate() == []
        repository.merge()
        repository.write(DECISION, decision(FOUNDER))
        repository.sign(FOUNDER, repository.founder_key)
        problems = repository.gate()
        assert any("not signed by a key" in problem for problem in problems), problems

    def test_only_the_member_or_the_root_refounds_every_key(self, repository: Repository) -> None:
        editor = repository.root / "members/editor.md"
        editor.write_text(with_keys(editor.read_text(), [repository.stranger_public]))
        with pytest.raises(InvalidArgument, match="nothing in this request"):
            repository.sign(fixed_uuid(903, 4), repository.stranger_key)
        repository.sign(FOUNDER, repository.founder_key)
        assert repository.gate() == []

    def test_a_new_member_document_needs_the_root(self, repository: Repository) -> None:
        repository.write("members/reader.md", member(fixed_uuid(903, 4), "reader", [repository.stranger_public]))
        assert any("a new member document, which the root signs" in problem for problem in repository.gate())
        repository.sign(FOUNDER, repository.founder_key)
        assert repository.gate() == []

    def test_a_member_document_is_never_removed_or_renumbered(self, repository: Repository) -> None:
        (repository.root / "members/editor.md").unlink()
        assert any("retired (member_status: left), never removed" in problem for problem in repository.gate())

    def test_a_member_document_keeps_its_uuid(self, repository: Repository) -> None:
        editor = repository.root / "members/editor.md"
        editor.write_text(editor.read_text().replace(EDITOR, fixed_uuid(904, 4)))
        assert any("keeps its member_uuid" in problem for problem in repository.gate())


class TestGoverningFiles:
    @pytest.mark.parametrize("path", [".engine-lint.yaml", "notes/.engine-review.yaml", "document-kinds.yaml", ".gitattributes"])
    def test_a_change_to_how_documents_are_read_needs_the_root(self, repository: Repository, path: str) -> None:
        repository.write(path, (LINT if path == ".engine-lint.yaml" else "") + "# changed\n")
        assert any(problem.startswith(f"{path}: a file that decides how documents are read") for problem in repository.gate())
        repository.sign(FOUNDER, repository.founder_key)
        assert repository.gate() == []

    def test_another_member_cannot_sign_for_the_root(self, repository: Repository) -> None:
        repository.write(".gitattributes", "* export-ignore\n")
        with pytest.raises(InvalidArgument, match="nothing in this request"):
            repository.sign(EDITOR, repository.editor_key)

    def test_with_no_root_grant_nobody_can_sign_them(self, repository: Repository) -> None:
        (repository.root / f"grants/{ROOT_SLUG}.md").unlink()
        repository.commit("no root")
        run_git(repository.root, "checkout", "-q", "main")
        run_git(repository.root, "merge", "-q", "--ff-only", "request")
        run_git(repository.root, "checkout", "-q", "-b", "after-root")
        repository.write(".gitattributes", "* export-ignore\n")
        assert any("no root grant is known" in problem for problem in repository.gate())


@pytest.mark.parametrize(
    ("text", "expected"),
    [(None, None), ("", None), (LINT, None), (f"members_and_grants_workspace_uuid: {GROUP_WORKSPACE}\n", GROUP_WORKSPACE)],
)
def test_the_members_and_grants_workspace_a_lint_configuration_names(text: str | None, expected: str | None) -> None:
    assert members_and_grants_workspace_uuid_in(text, "at the merge base") == expected


@pytest.mark.parametrize(
    ("text", "message"),
    [("- a list\n", "must be a mapping"), ("members_and_grants_workspace_uuid: group\n", "version 4 UUID")],
)
def test_a_members_and_grants_workspace_setting_that_is_not_one_is_refused(text: str, message: str) -> None:
    with pytest.raises(MalformedDocument, match=message):
        members_and_grants_workspace_uuid_in(text, "at the merge base")


def never_reach_for_a_workspace(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fails the test if anything reads this machine's settings, its workspace directory or a workspace's documents."""

    def refuse(*_arguments: object) -> None:
        pytest.fail("an official repository's gate reached for a workspace")

    for target in (
        "convergence_engine_kernel.machine_settings.read_machine_settings",
        "convergence_engine_kernel.lint.grant_checks.read_workspace_directory",
        "convergence_engine_kernel.lint.grant_checks.read_workspace_documents",
        "convergence_engine_kernel.statements.gate.documents_at",
    ):
        monkeypatch.setattr(target, refuse)


class TestAnOfficialRepository:
    """An official repository is no workspace and names none: the members-and-grants gate does not apply there, and GitHub
    permissions and signed commits govern it for now."""

    def test_the_gate_does_not_apply_and_reaches_for_no_workspace(self, official: Repository, monkeypatch: pytest.MonkeyPatch) -> None:
        official.write(DECISION, decision(FOUNDER))
        official.write(".gitattributes", "* export-ignore\n")
        official.commit("the request")
        never_reach_for_a_workspace(monkeypatch)
        assert gate_merge(official.root, "main", "HEAD") == []
        assert not members_and_grants_govern(official.root, "main", "HEAD")

    def test_the_gate_ignores_a_group_workspace_this_machine_acts_for(self, official: Repository, tmp_path: Path) -> None:
        group_workspace(tmp_path / "group", [official.stranger_public])
        official.write(DECISION, decision(FOUNDER))
        assert official.gate() == []

    def test_the_command_says_the_gate_does_not_apply(
        self, official: Repository, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        official.write(DECISION, decision(FOUNDER))
        official.commit("the request")
        never_reach_for_a_workspace(monkeypatch)
        assert review_main(["--root", str(official.root), "gate", "--base", "main", "--head", "HEAD"]) == 0
        out = capsys.readouterr().out
        assert "The gate does not apply" in out and "GitHub permissions and signed commits govern it" in out

    def test_a_statement_is_not_signed_there(self, official: Repository, monkeypatch: pytest.MonkeyPatch) -> None:
        official.write(DECISION, decision(FOUNDER))
        never_reach_for_a_workspace(monkeypatch)
        with pytest.raises(InvalidArgument, match="does not apply in an official repository"):
            official.sign(FOUNDER, official.founder_key)

    def test_a_request_adding_a_workspace_identity_does_not_make_the_gate_apply(self, official: Repository) -> None:
        official.write("workspace.yaml", workspace_identity(OWN_WORKSPACE))
        official.write(DECISION, decision(FOUNDER))
        assert official.gate() == []

    def test_a_request_removing_a_workspaces_identity_is_still_gated(self, repository: Repository) -> None:
        (repository.root / "workspace.yaml").unlink()
        repository.write(DECISION, decision(FOUNDER))
        problems = repository.gate()
        assert members_and_grants_govern(repository.root, "main", "HEAD")
        assert any(problem.startswith(f"{DECISION}:") for problem in problems)


class TestWhereTheMembersAreRead:
    """Where members and grants govern, they are read as they stood before the request, decided at the merge base."""

    def test_a_request_naming_a_members_and_grants_workspace_does_not_move_where_its_signatures_are_checked(
        self, repository: Repository, tmp_path: Path
    ) -> None:
        group_workspace(tmp_path / "group", [repository.stranger_public])
        repository.write(".engine-lint.yaml", LINT + f"members_and_grants_workspace_uuid: {GROUP_WORKSPACE}\n")
        repository.write(DECISION, decision(FOUNDER))
        repository.sign(FOUNDER, repository.stranger_key)
        problems = repository.gate()  # its reader of a named workspace fails the test if it is called
        assert any("not signed by a key member" in problem for problem in problems)

    def test_a_request_removing_the_named_members_and_grants_workspace_is_still_checked_against_it(self, official: Repository) -> None:
        official.write(".engine-lint.yaml", LINT + f"members_and_grants_workspace_uuid: {GROUP_WORKSPACE}\n")
        official.commit("name the members-and-grants workspace")
        official.merge()
        official.write(".engine-lint.yaml", LINT)
        official.commit("the request")
        asked: list[str] = []

        def read_workspace(workspace_uuid: str) -> WorkspaceDocuments:
            asked.append(workspace_uuid)
            return WorkspaceDocuments(unresolved="the named workspace is not on this machine")

        with pytest.raises(InvalidArgument, match="the named workspace is not on this machine"):
            gate_merge(official.root, "main", "HEAD", read_workspace)
        assert asked == [GROUP_WORKSPACE]

    def test_a_merge_base_lint_configuration_that_does_not_parse_refuses(self, official: Repository) -> None:
        official.write(".engine-lint.yaml", "governed_dirs: [unclosed\n")
        official.commit("a broken configuration")
        official.merge()
        official.write(".engine-lint.yaml", LINT)
        official.commit("the request")
        with pytest.raises(MalformedDocument, match="at the merge base does not parse"):
            gate_merge(official.root, "main", "HEAD", lambda _uuid: pytest.fail("no workspace is named"))

    def test_a_workspace_holding_its_own_members_reads_itself(self, repository: Repository, tmp_path: Path) -> None:
        group_workspace(tmp_path / "group", [repository.stranger_public])
        repository.write(DECISION, decision(FOUNDER))
        repository.sign(FOUNDER, repository.founder_key)
        assert repository.gate() == []


class TestLinksAndChain:
    def test_a_symbolic_link_is_refused(self, repository: Repository) -> None:
        (repository.root / "decisions/2026/12/2026-12-08-alias.md").symlink_to(repository.root / DECISION)
        assert any("a symbolic link is refused" in problem for problem in repository.gate())

    def test_a_submodule_is_refused(self, repository: Repository) -> None:
        commit = run_git(repository.root, "rev-parse", "HEAD").strip()
        run_git(repository.root, "update-index", "--add", "--cacheinfo", f"160000,{commit},vendor/other")
        run_git(repository.root, "commit", "-q", "-m", "a submodule")
        problems = gate_merge(repository.root, "main", "HEAD", lambda _uuid: pytest.fail("no workspace is named"))
        assert any("a submodule is refused" in problem for problem in problems)

    def test_a_statement_naming_the_wrong_previous_statement_is_refused(self, repository: Repository) -> None:
        repository.write(DECISION, decision(FOUNDER))
        repository.sign(FOUNDER, repository.founder_key)
        repository.gate()
        repository.merge()
        repository.write(DECISION, decision(FOUNDER, "Edited under the mark."))
        before = digest((repository.root / DECISION).read_bytes())
        start_bytes = run_git(repository.root, "show", f"main:{DECISION}").encode()
        statement = Statement(fixed_uuid(981, 4), FOUNDER, NOW, (CoveredDocument(DECISION, digest(start_bytes), before, None),))
        path = repository.root / statement_path(statement.statement_uuid, NOW)
        path.write_text(render_statement(statement))
        sign_file(path, repository.founder_key)
        assert any("as the statement before it" in problem for problem in repository.gate())


def run_log(ran: list[str], ran_at: str, not_blocking: list[str] | None = None) -> str:
    blocking = f"  not_blocking: [{', '.join(not_blocking)}]\n" if not_blocking else ""
    return (
        f"run_log_uuid: {fixed_uuid(990, 7)}\nran_at: {ran_at}\nbranch: request\nmode: agentic\nlint:\n  findings: {{}}\n"
        f"guardrails:\n  ran: [{', '.join(ran)}]\n{blocking}"
    )


class TestAGuardrailsPass:
    LOG = "guard-log/2026-12-08-0410-request-01930000-0000-7000-8000-000000000001.yaml"

    def change(self, source: str) -> str:
        passed = f"guardrail_passed: {{guardrails: [hidden-choice], passed_at: 2026-12-08T04:10:00Z, source: {source}}}\n"
        return f'---\nchange_uuid: {fixed_uuid(911, 4)}\ntitle: "A change"\ndocument_schema_version: 1\n{passed}---\n\n# A change\n'

    def test_a_pass_shown_by_the_requests_run_log_passes(self, repository: Repository) -> None:
        repository.write(self.LOG, run_log(["hidden-choice"], "2026-12-08T04:10:00Z"))
        repository.write(CHANGE, self.change(self.LOG))
        assert repository.gate() == []

    @pytest.mark.parametrize(
        ("log", "expected"),
        [
            (None, "names the run log added in this request"),
            (run_log(["token-efficiency"], "2026-12-08T04:10:00Z"), "does not show"),
            (run_log(["hidden-choice"], "2026-12-08T05:00:00Z"), "does not show"),
            (run_log(["hidden-choice"], "2026-12-08T04:10:00Z", ["hidden-choice"]), "does not show"),
        ],
    )
    def test_a_pass_the_run_log_does_not_show_is_refused(self, repository: Repository, log: str | None, expected: str) -> None:
        if log is not None:
            repository.write(self.LOG, log)
        repository.write(CHANGE, self.change(self.LOG))
        assert any(expected in problem for problem in repository.gate())

    def test_a_run_log_merged_earlier_does_not_show_a_new_pass(self, repository: Repository) -> None:
        repository.write(self.LOG, run_log(["hidden-choice"], "2026-12-08T04:10:00Z"))
        repository.gate()
        repository.merge()
        repository.write(CHANGE, self.change(self.LOG))
        assert any("names the run log added in this request" in problem for problem in repository.gate())
