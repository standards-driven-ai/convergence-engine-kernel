"""The Change record: its sign-off, a member's signature or the guardrail's pass, against what its paths require."""

import datetime
import uuid
from collections.abc import Mapping
from pathlib import Path, PurePosixPath
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.document_kinds import home_path, kernel_kinds
from convergence_engine_kernel.documents.create import ChangeLinks, create_change
from convergence_engine_kernel.documents.ratify import Ratification, ratify_record
from convergence_engine_kernel.documents.written_by import MadeByMember
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.grants.workspaces import WorkspaceDocuments
from convergence_engine_kernel.identity import minted_on
from convergence_engine_kernel.kernel_data import read_vocabulary
from convergence_engine_kernel.lint.change_checks import (
    change_sign_off_findings,
    check_change_conformance,
    check_change_coverage,
    check_change_paths_policy,
    check_change_sign_offs,
    conforms_to_problems,
    covers_documents_problems,
    guardrail_passed_problems,
    request_link_problems,
)
from convergence_engine_kernel.lint.checks import DocumentSummary
from convergence_engine_kernel.lint.config import read_config
from convergence_engine_kernel.lint.runner import kernel_vocabularies
from convergence_engine_kernel.review.sign_off import SignOffRequirement
from convergence_engine_kernel.versions.change_records import EFFECTS_VOCABULARY
from tests.test_grants import (
    DELEGATE,
    DELEGATED_GRANT,
    DELEGATED_SLUG,
    GIVEN_MARK,
    ROOT_GRANT,
    ROOT_HOLDER,
    ROOT_MARK,
    ROOT_SLUG,
    WORKSPACE_IDENTITY,
    grant_text,
    member_text,
    run_lint,
    stated_on,
    write,
)
from tests.written_by_values import MADE_BY_MEMBER, MEMBER

EFFECTS_LISTED = ", ".join(sorted(read_vocabulary(EFFECTS_VOCABULARY)))
PASSED = {"guardrails": ["hidden-choice"], "passed_at": "2026-12-07T11:36:00Z", "source": "https://example.invalid/pull/1"}
PERSON = SignOffRequirement("person", "policies/a.md", "policies/.engine-review.yaml")
NONE = SignOffRequirement("none", "notes/a.md", ".engine-review.yaml")
SIGNATURE = {"member_uuid": ROOT_HOLDER, "capability": "ratify-change"}


def ids(findings: list[Any]) -> list[str]:
    return [finding.check_id for finding in findings]


class TestGuardrailPassed:
    def test_a_well_formed_pass(self) -> None:
        assert guardrail_passed_problems(PASSED) == []
        assert guardrail_passed_problems({**PASSED, "passed_at": datetime.datetime(2026, 12, 7, 11, 36, tzinfo=datetime.UTC)}) == []

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ({"guardrails": ["hidden-choice"], "passed_at": "2026-12-07T11:36:00Z"}, "holds exactly"),
            ({**PASSED, "by": "an agent"}, "holds exactly"),
            ("passed", "holds exactly"),
            ({**PASSED, "guardrails": []}, "lists the slugs"),
            ({**PASSED, "guardrails": ["Hidden Choice"]}, "lists the slugs"),
            ({**PASSED, "passed_at": "2026-12-06T23:36:00-12:00"}, "in UTC"),
            ({**PASSED, "passed_at": "2026-12-07T11:36:00"}, "in UTC"),
            ({**PASSED, "passed_at": "2026-12-07"}, "in UTC"),
            ({**PASSED, "source": "somewhere"}, "source must be"),
        ],
    )
    def test_each_breach_is_named(self, value: Any, expected: str) -> None:
        problems = guardrail_passed_problems(value)
        assert len(problems) == 1 and expected in problems[0]


class TestSignOffAgainstTheRequirement:
    def test_a_signature_satisfies_either_requirement(self) -> None:
        assert change_sign_off_findings("c.md", {"ratified": SIGNATURE}, PERSON) == []
        assert change_sign_off_findings("c.md", {"ratified": SIGNATURE}, NONE) == []

    def test_a_pass_stands_in_only_where_no_signature_is_required(self) -> None:
        assert change_sign_off_findings("c.md", {"guardrail_passed": PASSED}, NONE) == []
        findings = change_sign_off_findings("c.md", {"guardrail_passed": PASSED}, PERSON)
        assert ids(findings) == ["CHANGE_SIGN_OFF"] and "policies/.engine-review.yaml" in findings[0].message

    def test_a_change_carries_one_sign_off_never_both(self) -> None:
        findings = change_sign_off_findings("c.md", {"ratified": SIGNATURE, "guardrail_passed": PASSED}, NONE)
        assert ids(findings) == ["CHANGE_SIGN_OFF"] and "carries one" in findings[0].message

    def test_a_malformed_pass_is_reported(self) -> None:
        assert ids(change_sign_off_findings("c.md", {"guardrail_passed": {**PASSED, "passed_at": "noon"}}, NONE)) == ["CHANGE_SIGN_OFF"]

    def test_a_change_with_neither_is_a_draft_saying_what_it_needs(self) -> None:
        required = change_sign_off_findings("c.md", {}, PERSON)
        optional = change_sign_off_findings("c.md", {}, NONE)
        assert ids(required) == ids(optional) == ["CHANGE_UNSIGNED"]
        assert "carries a member's signature." in required[0].message
        assert "a member's signature or guardrail_passed" in optional[0].message


def summary(path: str) -> DocumentSummary:
    return DocumentSummary(path, "change", "change", path.rsplit("/", 1)[1][:-3], "u")


def change_text(paths: list[str], sign_off: str = "") -> str:
    return f"---\nchange_uuid: u\nchanged_paths: {yaml.safe_dump(paths, default_flow_style=True).strip()}\n{sign_off}---\n"


class TestCheckAcrossARepository:
    FILES: Mapping[str, Mapping[str, Any]] = {
        ".engine-review.yaml": {"change_signer": "none"},
        "policies/.engine-review.yaml": {"change_signer": "person"},
    }
    PASS_LINE = f"guardrail_passed: {yaml.safe_dump(PASSED, default_flow_style=True).strip()}\n"

    def findings(self, text: str, files: Mapping[str, Mapping[str, Any]] | None = None) -> list[Any]:
        configuration = self.FILES if files is None else files
        return check_change_sign_offs([summary("changes/c.md")], lambda _path: text, configuration.get, dict)

    def test_a_pass_is_enough_outside_the_signing_subtree(self) -> None:
        assert self.findings(change_text(["notes/a.md"], self.PASS_LINE)) == []

    def test_a_change_across_subtrees_needs_a_signature_for_its_paths_that_require_one(self) -> None:
        assert ids(self.findings(change_text(["notes/a.md", "policies/b.md"], self.PASS_LINE))) == ["CHANGE_SIGN_OFF"]

    def test_a_subtree_opting_out_lets_a_pass_stand_in_under_a_signing_root(self) -> None:
        files = {".engine-review.yaml": {"change_signer": "person"}, "notes/.engine-review.yaml": {"change_signer": "none"}}
        assert self.findings(change_text(["notes/a.md"], self.PASS_LINE), files) == []
        assert ids(self.findings(change_text(["src/a.py"], self.PASS_LINE), files)) == ["CHANGE_SIGN_OFF"]

    def test_a_configuration_that_cannot_be_resolved_is_reported(self) -> None:
        files = {"notes/.engine-review.yaml": {"change_signer": "robot"}}
        findings = self.findings(change_text(["notes/a.md"], self.PASS_LINE), files)
        assert ids(findings) == ["CHANGE_SIGN_OFF"] and "cannot be resolved" in findings[0].message

    def test_other_kinds_are_left_alone(self) -> None:
        other = DocumentSummary("decisions/d.md", "decision", "decision", "d", "u")
        assert check_change_sign_offs([other], lambda _path: "", self.FILES.get, dict) == []


COVERED_UUID = "0193a1b2-0000-7000-8000-000000000001"


class TestCoversDocuments:
    def test_well_formed_entries_pass(self) -> None:
        entries = [{"document_uuid": COVERED_UUID, "effect": "altered"}, {"document_uuid": COVERED_UUID, "effect": "corrected"}]
        assert covers_documents_problems(entries) == []
        assert covers_documents_problems([]) == []

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ({"document_uuid": COVERED_UUID, "effect": "altered"}, "is a list"),
            (["text"], "holds exactly document_uuid and effect"),
            ([{"document_uuid": COVERED_UUID}], "holds exactly document_uuid and effect"),
            ([{"document_uuid": COVERED_UUID, "effect": "altered", "extra": 1}], "holds exactly document_uuid and effect"),
            ([{"document_uuid": "not-a-uuid", "effect": "altered"}], "document_uuid is not a UUID"),
            (
                [{"document_uuid": COVERED_UUID, "effect": "rewritten"}],
                "effect is one of " + EFFECTS_LISTED,
            ),
        ],
    )
    def test_malformed_entries_are_named(self, value: Any, expected: str) -> None:
        problems = covers_documents_problems(value)
        assert len(problems) == 1 and expected in problems[0]

    def test_only_changes_that_declare_coverage_are_checked(self) -> None:
        bad = "---\nchange_uuid: u\ncovers_documents: [{document_uuid: x, effect: altered}]\n---\n"
        found = check_change_coverage([summary("changes/c.md")], lambda _path: bad)
        assert ids(found) == ["CHANGE_COVERS"] and found[0].path == "changes/c.md"
        assert check_change_coverage([summary("changes/c.md")], lambda _path: change_text(["a.md"])) == []
        other = DocumentSummary("decisions/d.md", "decision", "decision", "d", "u")
        assert check_change_coverage([other], lambda _path: bad) == []


# A workspace whose root grant alone gives ratify-change: only its holder may sign a Change.

CHANGE_ROOT_STATEMENT = "  - {effect: allow, capabilities: [ratify-decision, ratify-change, grant-capability, raise-objection]}\n"
WORKSPACE_LINT = """governed_dirs: [members, grants, decisions, changes]
workspace_identity_file: workspace.yaml
scanned_suffixes: [".md", ".yaml"]
excluded_dirs: [".git"]
"""


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    root = tmp_path / "workspace"
    write(root, ".engine-lint.yaml", WORKSPACE_LINT)
    write(root, ".engine-review.yaml", "change_signer: person\n")
    write(root, "notes/.engine-review.yaml", "change_signer: none\n")
    write(root, "workspace.yaml", WORKSPACE_IDENTITY)
    write(root, "members/founder.md", member_text(ROOT_HOLDER, "founder"))
    write(root, "members/editor.md", member_text(DELEGATE, "editor"))
    write(root, f"grants/{ROOT_SLUG}.md", grant_text(ROOT_GRANT, ROOT_SLUG, ROOT_HOLDER, "bootstrap", CHANGE_ROOT_STATEMENT, ROOT_MARK))
    delegated = "  - {effect: allow, capabilities: [ratify-decision], within: {concerns: [vocabulary]}}\n"
    write(root, f"grants/{DELEGATED_SLUG}.md", grant_text(DELEGATED_GRANT, DELEGATED_SLUG, DELEGATE, "granted", delegated, GIVEN_MARK))
    return root


ENGINE_UUID = "0b8f2a52-6f0e-4b8e-9f63-2f1c1d6a7e10"
REQUEST_UUID = "01a2776d-9501-7000-8000-0000000000aa"


def allow_squash(root: Path) -> None:
    config = root / ".engine-lint.yaml"
    if "squash_merge_allowed" not in config.read_text():
        config.write_text(config.read_text() + "squash_merge_allowed: true\n")


def ratify(root: Path, document: str, ratification: Ratification) -> list[str]:
    kinds = kernel_kinds()
    result = ratify_record(
        root,
        document,
        ratification,
        read_config(root, kinds),
        kinds,
        kernel_vocabularies(kinds),
        lambda _uuid: WorkspaceDocuments(unresolved="none"),
        {},
        None,
    )
    return list(result.warnings)


def time_ordered_uuid(day: datetime.date, number: int) -> str:
    """A version 7 UUID minted at noon UTC on `day`, told apart by `number`."""
    milliseconds = int(datetime.datetime(day.year, day.month, day.day, 12, tzinfo=datetime.UTC).timestamp() * 1000)
    return str(uuid.UUID(int=(milliseconds << 80) | number, version=7))


class TestDatedFolders:
    def test_a_version_7_uuid_names_the_utc_day_it_was_minted(self) -> None:
        assert minted_on(time_ordered_uuid(datetime.date(2026, 12, 8), 1)) == datetime.date(2026, 12, 8)
        assert minted_on("01a229f1-2800-7000-8000-000000000003") == datetime.date(2026, 11, 30)

    def test_a_change_is_found_in_its_days_folders_only(self) -> None:
        kinds = kernel_kinds()
        located = kinds.locate(PurePosixPath("changes/2026/12/08/a-change.md"))
        assert located is not None and located.kind.name == "change" and located.folder_day == datetime.date(2026, 12, 8)
        assert kinds.locate(PurePosixPath("changes/2026-12-08-a-change.md")) is None
        assert kinds.locate(PurePosixPath("changes/2026/12/a-change.md")) is None
        not_a_day = kinds.locate(PurePosixPath("changes/2026/02/30/a-change.md"))
        assert not_a_day is not None and not_a_day.in_dated_folders and not_a_day.folder_day is None

    def test_a_dated_home_needs_the_day(self) -> None:
        home = kernel_kinds()["change"].homes[-1]
        assert home_path(home, "a-change", datetime.date(2026, 1, 2)) == "changes/2026/01/02/a-change.md"
        with pytest.raises(ValueError, match="dated folders"):
            home_path(home, "a-change")


class TestAChangeInAWorkspace:
    DAY = datetime.date(2026, 12, 8)

    def create(self, root: Path, *paths: str, day: datetime.date = DAY) -> str:
        """A Change storing its paths, as one does where squash merging is allowed."""
        allow_squash(root)
        change = create_change(
            root,
            "a-change",
            "A change",
            ["vocabulary"],
            MADE_BY_MEMBER,
            ChangeLinks(changed_paths=paths),
            mint=lambda: time_ordered_uuid(day, 1),
        )
        return change.relative_to(root).as_posix()

    def test_a_new_change_lives_in_the_folders_of_the_day_its_uuid_was_minted(self, workspace: Path) -> None:
        assert self.create(workspace, "a.md", day=datetime.date(2027, 1, 31)) == "changes/2027/01/31/a-change.md"

    def test_a_change_in_another_days_folders_is_found(self, workspace: Path) -> None:
        path = self.create(workspace, "policies/a.md")
        moved = workspace / "changes/2026/12/09/a-change.md"
        moved.parent.mkdir(parents=True)
        (workspace / path).rename(moved)
        findings = run_lint(workspace)
        assert "DATED_FOLDER" in ids(findings) and "2026/12/08" in next(f.message for f in findings if f.check_id == "DATED_FOLDER")

    def test_a_change_with_a_standing_uuid_is_refused(self, workspace: Path) -> None:
        path = self.create(workspace, "policies/a.md")
        text = (workspace / path).read_text()
        (workspace / path).write_text(text.replace(time_ordered_uuid(self.DAY, 1), "6d4f6a0e-0000-4000-8000-000000000001"))
        assert "UUID_FORM" in ids(run_lint(workspace))

    def test_a_new_change_is_a_draft_saying_what_it_needs(self, workspace: Path) -> None:
        path = self.create(workspace, "policies/a.md")
        assert path == "changes/2026/12/08/a-change.md"
        findings = run_lint(workspace)
        assert ids(findings) == ["CHANGE_UNSIGNED"] and "carries a member's signature." in findings[0].message

    def test_the_holder_of_ratify_change_signs_it_and_it_lints_clean(self, workspace: Path) -> None:
        path = self.create(workspace, "policies/a.md")
        assert ratify(workspace, path, Ratification(ROOT_HOLDER, self.DAY, stated_on(self.DAY), ROOT_GRANT)) == []
        assert "capability: ratify-change" in (workspace / path).read_text()
        assert run_lint(workspace) == []

    def test_a_member_without_ratify_change_cannot_sign_it(self, workspace: Path) -> None:
        path = self.create(workspace, "policies/a.md")
        before = (workspace / path).read_text()
        with pytest.raises(InvalidArgument, match="does not allow"):
            ratify(workspace, path, Ratification(DELEGATE, self.DAY, stated_on(self.DAY), DELEGATED_GRANT))
        assert (workspace / path).read_text() == before

    def test_a_pass_stands_in_only_in_the_subtree_that_opted_out(self, workspace: Path) -> None:
        pass_line = f"guardrail_passed: {yaml.safe_dump(PASSED, default_flow_style=True).strip()}\n"
        path = self.create(workspace, "notes/a.md")
        text = (workspace / path).read_text()
        (workspace / path).write_text(text.replace("---\n\n#", pass_line + "---\n\n#", 1))
        assert run_lint(workspace) == []
        mixed = (workspace / path).read_text().replace("changed_paths: [notes/a.md]", "changed_paths: [notes/a.md, policies/b.md]")
        (workspace / path).write_text(mixed)
        assert ids(run_lint(workspace)) == ["CHANGE_SIGN_OFF"]

    def test_where_squash_merging_is_off_a_change_storing_its_paths_is_reported(self, workspace: Path) -> None:
        path = self.create(workspace, "policies/a.md")
        config = workspace / ".engine-lint.yaml"
        config.write_text(config.read_text().replace("squash_merge_allowed: true\n", ""))
        assert "CHANGE_PATHS_POLICY" in ids(run_lint(workspace))
        text = (workspace / path).read_text()
        (workspace / path).write_text(text.replace("changed_paths: [policies/a.md]\n", ""))
        assert "CHANGE_PATHS_POLICY" not in ids(run_lint(workspace))

    def test_a_change_names_a_member_request_and_the_engine_that_wrote_it(self, workspace: Path) -> None:
        links = ChangeLinks(
            covers_documents=((ROOT_GRANT, "altered"),),
            requested_in="member-request",
            request_uuid=time_ordered_uuid(self.DAY, 9),
        )
        made_by = MadeByMember(ENGINE_UUID, MEMBER)
        path = create_change(workspace, "asked", "Asked for", ["vocabulary"], made_by, links, mint=lambda: time_ordered_uuid(self.DAY, 2))
        text = path.read_text()
        assert f"request_uuid: {time_ordered_uuid(self.DAY, 9)}" in text
        assert f"written_by: {{engine_uuid: {ENGINE_UUID}, member_uuid: {MEMBER}}}" in text
        assert "requested_in: member-request" in text and "changed_paths" not in text and "\n\n\n" not in text
        assert "CHANGE_REQUEST_LINK" not in ids(run_lint(workspace))

    @pytest.mark.parametrize(
        "links, message",
        [
            (ChangeLinks(requested_in="a-whim"), "change-origins"),
            (ChangeLinks(requested_in="correction", request_uuid=REQUEST_UUID), "--request-uuid"),
            (ChangeLinks(requested_in="member-request", request_uuid=ENGINE_UUID), "--request-uuid"),
            (ChangeLinks(covers_documents=(("not-a-uuid", "altered"),)), "--covers-document"),
            (ChangeLinks(covers_documents=((ENGINE_UUID, "rewrote"),)), "the effect is one of"),
        ],
    )
    def test_malformed_links_are_refused_before_anything_is_written(self, workspace: Path, links: ChangeLinks, message: str) -> None:
        with pytest.raises(InvalidArgument, match=message):
            create_change(
                workspace, "asked", "Asked for", ["vocabulary"], MADE_BY_MEMBER, links, mint=lambda: time_ordered_uuid(self.DAY, 3)
            )
        assert not (workspace / "changes").exists()

    def test_the_template_offers_both_sign_offs(self) -> None:
        template = (Path(__file__).resolve().parents[1] / "templates" / "documents" / "change.template.md").read_text()
        assert "# ratified: {member_uuid:" in template and "capability: ratify-change" in template
        assert "# guardrail_passed: {guardrails: [hidden-choice], passed_at: YYYY-MM-DDTHH:MM:SSZ" in template


class TestRequestLinks:
    ORIGINS = frozenset({"member-request", "correction"})

    def problems(self, **fields: Any) -> list[str]:
        return request_link_problems(
            fields, self.ORIGINS, lambda reference: None if reference.get("document_uuid") else "names no document"
        )

    def test_a_member_request_with_its_uuid_and_engine_passes(self) -> None:
        assert self.problems(requested_in="member-request", request_uuid=REQUEST_UUID) == []

    def test_a_reference_object_passes_when_it_resolves(self) -> None:
        assert self.problems(requested_in={"document_uuid": ENGINE_UUID}) == []
        assert self.problems(requested_in={"document_kind": "decision"}) == ["requested_in, a reference object, names no document"]

    def test_nothing_given_is_nothing_wrong(self) -> None:
        assert self.problems() == []

    @pytest.mark.parametrize(
        "fields, phrase",
        [
            ({"requested_in": "a-whim"}, "correction, member-request"),
            ({"requested_in": 7}, "registry:change-origins"),
            ({"requested_in": "member-request", "request_uuid": ENGINE_UUID}, "version 7"),
            ({"requested_in": "correction", "request_uuid": REQUEST_UUID}, "only with requested_in: member-request"),
            ({"request_uuid": REQUEST_UUID}, "only with requested_in: member-request"),
        ],
    )
    def test_each_malformed_link_is_named(self, fields: dict[str, Any], phrase: str) -> None:
        problems = self.problems(**fields)
        assert len(problems) == 1 and phrase in problems[0]


GUIDELINE_ENTRY = {"document_kind": "guideline", "document_uuid": "92f9f085-c420-4398-acd4-f473bccdba67", "document_title": "G"}
DECISION_ENTRY = {"document_kind": "decision", "document_uuid": "234bd9d4-7beb-4f52-9fde-dd41eeb15579", "document_title": "D"}


class TestConformsTo:
    def test_standards_and_a_decision_with_its_reason_pass(self) -> None:
        reasoned = {**DECISION_ENTRY, "no_standard_reason": "the Change creates the standard that will carry it"}
        assert conforms_to_problems({"conforms_to": [GUIDELINE_ENTRY, reasoned]}) == []
        assert conforms_to_problems({}) == []

    @pytest.mark.parametrize("reason", [None, "", "  ", "two\nlines", 3])
    def test_a_decision_without_a_one_line_reason_is_reported(self, reason: Any) -> None:
        entry = DECISION_ENTRY if reason is None else {**DECISION_ENTRY, "no_standard_reason": reason}
        problems = conforms_to_problems({"conforms_to": [GUIDELINE_ENTRY, entry]})
        assert len(problems) == 1 and problems[0].startswith("conforms_to entry 2 names a Decision")

    def test_only_a_decision_carries_a_reason(self) -> None:
        problems = conforms_to_problems({"conforms_to": [{**GUIDELINE_ENTRY, "no_standard_reason": "none"}]})
        assert problems == ["conforms_to entry 1: only a Decision carries no_standard_reason"]

    def test_a_reason_outside_conforms_to_is_reported(self) -> None:
        fields = {"resolves_objections": [{**DECISION_ENTRY, "no_standard_reason": "x"}]}
        assert conforms_to_problems(fields) == ["resolves_objections: no_standard_reason belongs only to a Decision in conforms_to"]

    def test_only_changes_are_checked(self) -> None:
        text = "---\nchange_uuid: x\nconforms_to:\n  - {document_kind: decision, document_uuid: y, document_title: D}\n---\n"
        summaries = [
            DocumentSummary(path, kind, kind, "a", "x") for path, kind in (("changes/a.md", "change"), ("decisions/a.md", "decision"))
        ]
        assert ids(check_change_conformance(summaries, lambda path: text)) == ["CHANGE_CONFORMS_TO"]


class TestStoredCommits:
    def _findings(self, header: str, squash: bool) -> list[str]:
        text = f"---\nchange_uuid: u\n{header}---\n"
        return [finding.message for finding in check_change_paths_policy([summary("changes/a.md")], lambda path: text, squash)]

    def test_where_squash_is_off_neither_stored_field_is_allowed(self) -> None:
        messages = self._findings(f"changed_paths: [a.py]\nbranch_commits: [{'a' * 40}]\n", squash=False)
        assert [message.split(",")[0] for message in messages] == ["stores changed_paths", "stores branch_commits"]

    def test_where_squash_is_on_full_hashes_pass(self) -> None:
        assert self._findings(f"changed_paths: [a.py]\nbranch_commits: [{'a' * 40}, {'b' * 64}]\n", squash=True) == []
        assert self._findings("branch_commits: []\n", squash=True) == []

    @pytest.mark.parametrize("value", ["abc1234", "[abc1234]", f"[{'A' * 40}]", "{a: b}"])
    def test_branch_commits_must_be_full_hashes(self, value: str) -> None:
        assert self._findings(f"branch_commits: {value}\n", squash=True) == ["branch_commits is a list of full, lowercase commit hashes"]
