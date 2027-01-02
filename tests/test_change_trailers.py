"""Each commit names its one Change: the rule, the commit-msg hook, the repair, and the range checks
(guideline:changes-and-commits)."""

import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from convergence_engine_kernel.change_trailers.assignment import (
    NEEDS_NO_CHANGE_REASON,
    Assigned,
    OpenChange,
    Refused,
    assign_change,
    claims,
    needs_no_change,
)
from convergence_engine_kernel.change_trailers.changed_paths import with_changed_paths, write_changed_paths
from convergence_engine_kernel.change_trailers.commit_checks import CommitRange, check_commits
from convergence_engine_kernel.change_trailers.git import carries_signature
from convergence_engine_kernel.change_trailers.repair import add_missing_change_trailers
from convergence_engine_kernel.change_trailers.selection import selected_change
from convergence_engine_kernel.documents.cli import main as document_main
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.lint.config import MergePolicy, merge_policy_in
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.migrations.steps import migrated
from tests.change_trailers_repository import DOCUMENT_UUID, OTHER_DOCUMENT_UUID, TrailerRepository, change_uuid, document_text

REQUIRED = MergePolicy(changes_required=True)
SQUASH = MergePolicy(changes_required=True, squash_merge_allowed=True)
RATIFIED = (
    "ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2026-12-15, "
    "stated_at: 2026-12-15T12:00:00Z}\n"
)
C1, C2, C3 = change_uuid(1), change_uuid(2), change_uuid(3)


def old_shape_change(number: int, slug: str, extra: str = "", body: str = "") -> str:
    """A Change record in an older shape, which the migration chain rewrites."""
    return (
        f'---\nchange_uuid: {change_uuid(number)}\nchange_slug: {slug}\ntitle: "{slug}"\nscope: repository\n{extra}---\n\n# {slug}\n{body}'
    )


RENAMED_CITATION = ("\nSee `guideline:old-name` § Old heading.\n", "\nSee `guideline:new-name` § New heading.\n")


def reshaping_branch(
    repository: TrailerRepository, beyond: str = "", effect: str = "migrated", citation: tuple[str, str] = ("", "")
) -> str:
    """Change 2's record committed in an older shape, citing `citation[0]`, beside a guideline `old-name` with the heading
    `Old heading`; then Change 1, covering a guideline as `effect`, written beside the guideline renamed `new-name` with
    the heading `New heading` and Change 2's record as the migration chain rewrites it, its citation `citation[1]`, plus
    `beyond`. The path of Change 2's record."""
    other = repository.change_path(2, "second")
    cited_before, cited_after = citation
    repository.write(other, old_shape_change(2, "second", RATIFIED, cited_before))
    repository.write("guidelines/old-name.md", document_text(OTHER_DOCUMENT_UUID, "old-name", "## Old heading\n\ntext"))
    repository.commit("second", "--trailer", f"Change-UUID: {C2}")
    repository.write_change(1, "first", covers=((DOCUMENT_UUID, effect),), extra=RATIFIED)
    repository.write("guidelines/g.md", document_text(DOCUMENT_UUID, "g", "text"))
    (repository.root / "guidelines/old-name.md").unlink()
    repository.write("guidelines/new-name.md", document_text(OTHER_DOCUMENT_UUID, "new-name", "## New heading\n\ntext"))
    reshaped = migrated(other, old_shape_change(2, "second", RATIFIED, cited_before))
    repository.write(other, (reshaped.replace(cited_before, cited_after) if cited_before else reshaped) + beyond)
    return other


def ids(findings: list[Finding]) -> list[str]:
    return [finding.check_id for finding in findings]


class TestTheRule:
    OPEN = frozenset({C1, C2})

    def claimed(self) -> dict[str, frozenset[str]]:
        changes = [
            OpenChange(C1, "changes/a.md", frozenset({DOCUMENT_UUID}), frozenset()),
            OpenChange(C2, "changes/b.md", frozenset(), frozenset({"src/b.py"})),
        ]
        return claims(changes, {"guidelines/g.md": DOCUMENT_UUID, "guidelines/h.md": OTHER_DOCUMENT_UUID})

    def test_a_change_claims_its_document_its_covered_documents_and_its_stored_paths(self) -> None:
        assert self.claimed() == {"changes/a.md": {C1}, "changes/b.md": {C2}, "guidelines/g.md": {C1}, "src/b.py": {C2}}

    def test_an_explicit_choice_wins(self) -> None:
        found = assign_change((C2,), frozenset({"README.md", "src/b.py"}), self.claimed(), C1, self.OPEN, True)
        assert found == Assigned((C2,), "named in its message")

    def test_an_explicit_change_beside_another_changes_claimed_path_is_refused_as_a_split(self) -> None:
        found = assign_change((C2,), frozenset({"guidelines/g.md", "README.md"}), self.claimed(), None, self.OPEN, True)
        assert isinstance(found, Refused) and "guidelines/g.md" in found.message and "split this commit" in found.message

    def test_two_explicit_changes_are_refused_as_a_split(self) -> None:
        found = assign_change((C1, C2), frozenset(), {}, None, self.OPEN, True)
        assert isinstance(found, Refused) and "split this commit" in found.message

    def test_an_explicit_change_not_open_is_refused(self) -> None:
        found = assign_change((C3,), frozenset(), {}, None, self.OPEN, True)
        assert isinstance(found, Refused) and "not open" in found.message

    def test_paths_claimed_by_one_change_name_it_over_no_selection(self) -> None:
        found = assign_change((), frozenset({"guidelines/g.md", "README.md"}), self.claimed(), None, self.OPEN, True)
        assert isinstance(found, Assigned) and found.change_uuids == (C1,)

    def test_paths_claimed_by_two_changes_are_refused_as_a_split(self) -> None:
        found = assign_change((), frozenset({"guidelines/g.md", "src/b.py"}), self.claimed(), None, self.OPEN, True)
        assert isinstance(found, Refused) and "split this commit" in found.message and "src/b.py" in found.message

    def test_unclaimed_paths_beside_another_changes_claim_are_refused_when_a_third_is_selected(self) -> None:
        found = assign_change((), frozenset({"guidelines/g.md", "README.md"}), self.claimed(), C2, self.OPEN, True)
        assert isinstance(found, Refused) and "README.md" in found.message

    @pytest.mark.parametrize(
        "paths",
        [frozenset({"guidelines/g.md"}), frozenset({"guidelines/g.md", "guidelines/h.md"})],
        ids=["one claimed path", "several paths all claimed by one Change"],
    )
    def test_paths_another_change_claims_are_refused_when_a_different_change_is_selected(self, paths: frozenset[str]) -> None:
        # Root cause of the silent credit: a lone claiming Change won over the selected one whenever every path was claimed.
        claimed = {"guidelines/g.md": frozenset({C1}), "guidelines/h.md": frozenset({C1})}
        found = assign_change((), paths, claimed, C2, self.OPEN, True)
        assert isinstance(found, Refused)
        assert C1 in found.message and C2 in found.message
        assert "select-change" in found.message and "Change-UUID" in found.message

    def test_paths_the_selected_change_claims_alone_take_it(self) -> None:
        claimed = {"guidelines/g.md": frozenset({C1})}
        assert assign_change((), frozenset({"guidelines/g.md"}), claimed, C1, self.OPEN, True) == Assigned((C1,), "claimed by its paths")

    def test_a_path_claimed_alike_by_two_takes_the_selected_one(self) -> None:
        claimed = {"src/x.py": frozenset({C1, C2})}
        assert assign_change((), frozenset({"src/x.py"}), claimed, C2, self.OPEN, True) == Assigned(
            (C2,), "selected, among the Changes claiming its paths"
        )
        assert isinstance(assign_change((), frozenset({"src/x.py"}), claimed, None, self.OPEN, True), Refused)

    def test_unclaimed_paths_take_the_selected_change(self) -> None:
        assert assign_change((), frozenset({"README.md"}), self.claimed(), C2, self.OPEN, True) == Assigned(
            (C2,), "selected in this worktree"
        )

    def test_a_selected_change_no_longer_open_is_refused(self) -> None:
        found = assign_change((), frozenset({"README.md"}), {}, C3, self.OPEN, True)
        assert isinstance(found, Refused) and C3 in found.message

    @pytest.mark.parametrize(("required", "refused"), [(True, True), (False, False)])
    def test_with_nothing_to_go_on_it_is_refused_only_where_changes_are_required(self, required: bool, refused: bool) -> None:
        found = assign_change((), frozenset({"README.md"}), {}, None, self.OPEN, required)
        assert isinstance(found, Refused) is refused
        if isinstance(found, Refused):
            assert "select-change" in found.message and "--trailer" in found.message

    @pytest.mark.parametrize(
        ("paths", "needs_none"),
        [
            ({"backlog/a-gap.md"}, True),
            ({"backlog/a-gap.md", "guard-log/2026/12/16/run.yaml"}, True),
            ({"guard-log/hybrid-comparisons/experiments.jsonl"}, True),
            ({"backlog/README.md"}, False),
            ({"backlog/a-gap.md", "src/a.py"}, False),
            ({"backlog/nested/a.md"}, False),
            ({"guard-log.md"}, False),
            (set(), False),
        ],
    )
    def test_only_backlog_items_and_run_logs_need_no_change(self, paths: set[str], needs_none: bool) -> None:
        assert needs_no_change(paths) is needs_none
        found = assign_change((), frozenset(paths), {}, None, self.OPEN, True)
        assert (found == Assigned((), NEEDS_NO_CHANGE_REASON)) is needs_none
        assert isinstance(found, Refused) is not needs_none

    def test_a_backlog_only_commit_no_change_claims_names_none_though_one_is_selected(self) -> None:
        assert assign_change((), frozenset({"backlog/a-gap.md"}), {}, C2, self.OPEN, True) == Assigned((), NEEDS_NO_CHANGE_REASON)

    def test_a_backlog_item_a_change_claims_goes_with_that_change(self) -> None:
        claimed = {"backlog/a-gap.md": frozenset({C1})}
        assert assign_change((), frozenset({"backlog/a-gap.md"}), claimed, None, self.OPEN, True) == Assigned((C1,), "claimed by its paths")

    def test_a_backlog_item_a_change_claims_is_refused_while_another_is_selected(self) -> None:
        claimed = {"backlog/a-gap.md": frozenset({C1})}
        assert isinstance(assign_change((), frozenset({"backlog/a-gap.md"}), claimed, C2, self.OPEN, True), Refused)

    def test_a_backlog_item_with_other_paths_still_goes_with_the_selected_change(self) -> None:
        paths = frozenset({"backlog/a-gap.md", "src/a.py"})
        assert assign_change((), paths, {}, C2, self.OPEN, True) == Assigned((C2,), "selected in this worktree")

    def test_a_migrating_change_may_reshape_another_changes_record(self) -> None:
        paths = frozenset({"guidelines/g.md", "changes/b.md"})
        found = assign_change((C1,), paths, self.claimed(), None, self.OPEN, True, frozenset({"changes/b.md"}), frozenset({C1}))
        assert isinstance(found, Assigned) and found.change_uuids == (C1,) and "reshapes 1 other Change records" in found.reason

    def test_a_change_that_migrates_nothing_may_not_reshape_another_changes_record(self) -> None:
        paths = frozenset({"guidelines/g.md", "changes/b.md"})
        found = assign_change((C1,), paths, self.claimed(), None, self.OPEN, True, frozenset({"changes/b.md"}), frozenset({C2}))
        assert isinstance(found, Refused) and "changes/b.md" in found.message

    def test_a_record_changed_beyond_the_migration_is_still_another_changes(self) -> None:
        paths = frozenset({"guidelines/g.md", "changes/b.md"})
        found = assign_change((C1,), paths, self.claimed(), None, self.OPEN, True, frozenset(), frozenset({C1}))
        assert isinstance(found, Refused) and "changes/b.md" in found.message

    def test_a_document_another_change_covers_is_never_taken_by_a_reshape(self) -> None:
        paths = frozenset({"src/b.py", "guidelines/g.md", "changes/a.md"})
        found = assign_change((C2,), paths, self.claimed(), None, self.OPEN, True, frozenset({"changes/a.md"}), frozenset({C2}))
        assert isinstance(found, Refused) and "guidelines/g.md" in found.message

    def test_a_commit_of_reshapes_alone_is_judged_by_the_ordinary_rule(self) -> None:
        found = assign_change(
            (C1,), frozenset({"changes/b.md"}), self.claimed(), None, self.OPEN, True, frozenset({"changes/b.md"}), frozenset({C1})
        )
        assert isinstance(found, Refused)


class TestTheHook:
    def test_a_commit_with_no_change_is_refused_where_required(self, tmp_path: Path) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        refused = repository.commit("start", check=False)
        assert refused.returncode != 0 and "requires one" in refused.stderr

    def test_a_commit_with_no_change_passes_only_where_turned_off(self, tmp_path: Path) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": False})
        repository.commit("start")
        assert repository.trailers() == []

    def test_a_backlog_only_commit_passes_with_no_change_where_required(self, tmp_path: Path) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        repository.commit("start", "--no-verify")
        repository.write("backlog/a-gap.md", "a\n")
        repository.write("guard-log/run.yaml", "a\n")
        repository.commit("log a gap")
        assert repository.trailers() == []
        repository.write("src/a.py", "a\n")
        refused = repository.commit("code", check=False)
        assert refused.returncode != 0 and "requires one" in refused.stderr

    def test_a_backlog_only_commit_takes_no_trailer_from_the_selected_change(self, tmp_path: Path) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        repository.commit("start", "--no-verify", "--allow-empty")
        repository.write_change(1, "first")
        repository.commit("open", "--no-verify")
        repository.select(1)
        repository.write("backlog/a-gap.md", "a\n")
        repository.commit("log a gap")
        assert repository.trailers() == []
        repository.write("src/a.py", "a\n")
        repository.commit("code")
        assert repository.trailers() == [C1]

    def test_a_commit_with_no_change_is_refused_by_default(self, tmp_path: Path) -> None:
        repository = TrailerRepository(tmp_path)
        repository.write("src/a.py", "a\n")
        refused = repository.commit("start", check=False)
        assert refused.returncode != 0 and "requires one" in refused.stderr

    def test_the_change_record_it_adds_names_it(self, tmp_path: Path) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        repository.write_change(1, "first")
        repository.commit("start")
        assert repository.trailers() == [C1]

    def test_the_selected_change_names_a_later_commit(self, tmp_path: Path) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        repository.write_change(1, "first")
        repository.commit("start")
        repository.select(1)
        repository.write("src/a.py", "a = 1\n")
        repository.commit("code")
        assert repository.trailers() == [C1]

    def test_an_explicit_trailer_is_kept_and_not_repeated(self, tmp_path: Path) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        repository.write_change(1, "first")
        repository.write_change(2, "second")
        refused = repository.commit("both", "--trailer", f"Change-UUID: {C1}", check=False)
        assert refused.returncode != 0 and "split this commit" in refused.stderr  # whatever the message says
        repository.git("reset", "-q")
        repository.git("add", repository.change_path(1, "first"), ".engine-lint.yaml")
        repository.git("commit", "-q", "-m", "one", "--trailer", f"Change-UUID: {C1}")
        assert repository.trailers() == [C1]

    def test_two_change_records_in_one_commit_are_refused(self, tmp_path: Path) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        repository.write_change(1, "first")
        repository.write_change(2, "second")
        refused = repository.commit("both", check=False)
        assert refused.returncode != 0 and "split this commit" in refused.stderr

    def test_a_covered_document_is_refused_while_another_change_is_selected(self, tmp_path: Path) -> None:
        # Root cause of the silent credit: the covering Change won over the selected one, so the commit went to a Change
        # the session had not chosen and nothing said so.
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        repository.write_change(1, "first", covers=((DOCUMENT_UUID, "added"),))
        repository.commit("one")
        repository.write_change(2, "second")
        repository.commit("two")
        repository.select(2)
        repository.write("guidelines/g.md", document_text(DOCUMENT_UUID, "g", "text"))
        refused = repository.commit("the record", check=False)
        assert refused.returncode != 0 and C1 in refused.stderr + refused.stdout and "select-change" in refused.stderr + refused.stdout
        repository.select(1)
        repository.commit("the record")
        assert repository.trailers() == [C1]

    def _diverged(self, repository: TrailerRepository) -> None:
        """A side branch under Change 2 and main under Change 3, both changing notes.txt, so a merge conflicts."""
        repository.write_change(1, "first")
        repository.write("notes.txt", "base\n")
        repository.commit("start")
        repository.git("checkout", "-q", "-b", "side")
        repository.write_change(2, "second")
        repository.write("notes.txt", "side\n")
        repository.commit("side")
        repository.git("checkout", "-q", "main")
        repository.write_change(3, "third")
        repository.write("notes.txt", "main\n")
        repository.commit("main")

    def test_a_clean_merge_carries_no_trailer(self, tmp_path: Path) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        self._diverged(repository)
        repository.git("reset", "-q", "--hard", "HEAD~1")
        repository.write_change(3, "third")
        repository.write("other.txt", "main\n")
        repository.commit("main")
        clean = repository.git("merge", "-q", "--no-ff", "-m", "merge side", "side")
        assert clean.returncode == 0 and repository.trailers() == []

    def test_a_resolving_merge_carries_no_trailer_though_a_change_is_selected(self, tmp_path: Path) -> None:
        # A merge counts toward no Change: neither the Changes whose commits touched what it resolved nor the selected one.
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        self._diverged(repository)
        repository.select(3)
        assert repository.git("merge", "-q", "side", check=False).returncode != 0
        repository.write("notes.txt", "both\n")
        repository.git("add", "notes.txt")
        committed = repository.git("commit", "-q", "--no-edit", check=False)
        assert committed.returncode == 0 and repository.trailers() == []

    @pytest.mark.parametrize("resolving", [False, True])
    def test_a_merge_naming_a_change_is_refused(self, tmp_path: Path, resolving: bool) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        self._diverged(repository)
        if not resolving:
            repository.git("reset", "-q", "--hard", "HEAD~1")
        merged = repository.git("merge", "-q", "--no-commit", "--no-ff", "side", check=False)
        assert (merged.returncode != 0) == resolving
        repository.write("notes.txt", "both\n")
        repository.git("add", "notes.txt")
        refused = repository.git("commit", "-q", "--no-edit", "--trailer", f"Change-UUID: {C2}", check=False)
        assert refused.returncode != 0 and "counts toward no Change" in refused.stderr + refused.stdout

    def _two_change_branch(self, repository: TrailerRepository) -> None:
        repository.write("README.md", "start\n")
        repository.commit("start", "--no-verify")
        repository.git("checkout", "-q", "-b", "work")
        repository.write_change(1, "first")
        repository.commit("one")
        repository.write_change(2, "second")
        repository.commit("two")
        repository.git("checkout", "-q", "main")

    @pytest.mark.parametrize(("allowed", "trailers"), [(False, None), (True, 2)])
    def test_a_squash_of_several_changes_is_refused_unless_allowed(self, tmp_path: Path, allowed: bool, trailers: int | None) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": True, "squash_merge_allowed": allowed})
        self._two_change_branch(repository)
        repository.git("merge", "-q", "--squash", "work")
        committed = repository.git("commit", "-q", "-m", "squash", check=False)
        if trailers is None:
            assert committed.returncode != 0 and "squash merging is off" in committed.stderr
        else:
            assert sorted(repository.trailers()) == sorted([C1, C2])

    def test_a_migrating_commit_may_reshape_another_open_changes_record(self, tmp_path: Path) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        reshaping_branch(repository)
        repository.commit("migrate", "--trailer", f"Change-UUID: {C1}")
        assert repository.trailers() == [C1]

    def test_a_reshape_may_rewrite_citations_of_what_the_commit_renames(self, tmp_path: Path) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        reshaping_branch(repository, citation=RENAMED_CITATION)
        repository.commit("migrate", "--trailer", f"Change-UUID: {C1}")
        assert repository.trailers() == [C1]

    @pytest.mark.parametrize(
        "citation",
        [
            ("\nSee `guideline:old-name`.\n", "\nSee `guideline:other-name`.\n"),
            ("\nSee `guideline:old-name`.\n", "\nSee `backlog:new-name`.\n"),
            ("\nSee § Old heading.\n", "\nSee § Other heading.\n"),
            ("\nSee `guideline:old-name`.\n", "\nSee `guideline:new-name`, renamed.\n"),
        ],
        ids=["a-slug-the-commit-does-not-rename-to", "another-kind", "a-heading-the-commit-does-not-rename-to", "other-words"],
    )
    def test_a_citation_rewritten_other_than_to_the_commits_renames_is_refused(self, tmp_path: Path, citation: tuple[str, str]) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        other = reshaping_branch(repository, citation=citation)
        refused = repository.commit("migrate", "--trailer", f"Change-UUID: {C1}", check=False)
        assert refused.returncode != 0 and other in refused.stderr + refused.stdout

    @pytest.mark.parametrize(("beyond", "effect"), [("\nAn edit of its own.\n", "migrated"), ("", "added")])
    def test_a_reshape_beyond_the_migration_or_under_a_change_migrating_nothing_is_refused(
        self, tmp_path: Path, beyond: str, effect: str
    ) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        other = reshaping_branch(repository, beyond, effect)
        refused = repository.commit("migrate", "--trailer", f"Change-UUID: {C1}", check=False)
        assert refused.returncode != 0 and other in refused.stderr + refused.stdout

    def test_a_rebase_keeps_each_commits_trailer(self, tmp_path: Path) -> None:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        self._two_change_branch(repository)
        repository.write_change(3, "third")
        repository.commit("main moves")
        repository.git("checkout", "-q", "work")
        repository.git("rebase", "-q", "main")
        assert repository.trailers("HEAD") == [C2] and repository.trailers("HEAD~1") == [C1]


class TestCarriesSignature:
    @pytest.mark.parametrize(
        ("raw", "signed"),
        [
            ("tree t\nauthor a\ngpgsig -----BEGIN SSH SIGNATURE-----\n x\n\nmessage\n", True),
            ("tree t\ngpgsig-sha256 -----BEGIN PGP SIGNATURE-----\n\nmessage\n", True),
            ("tree t\nauthor a\n\nmessage naming gpgsig here\ngpgsig in the body\n", False),
        ],
    )
    def test_only_a_signature_header_counts(self, raw: str, signed: bool) -> None:
        assert carries_signature(raw) is signed


class TestTheRepair:
    def _untrailered(self, tmp_path: Path) -> TrailerRepository:
        repository = TrailerRepository(tmp_path, hook=False)
        repository.write("README.md", "start\n")
        repository.commit("start")
        remote = tmp_path.parent / f"{tmp_path.name}-remote.git"
        repository.git("init", "-q", "--bare", str(remote))
        repository.git("remote", "add", "origin", str(remote))
        repository.git("push", "-q", "origin", "main")
        repository.git("fetch", "-q", "origin")
        repository.git("remote", "set-head", "origin", "main")
        repository.git("checkout", "-q", "-b", "work")
        repository.write_change(1, "first")
        repository.commit("record")
        repository.write("src/a.py", "a = 1\n")
        repository.commit("code")
        return repository

    def test_unpushed_commits_are_trailered_without_changing_their_trees(self, tmp_path: Path) -> None:
        repository = self._untrailered(tmp_path)
        repository.select(1)
        trees = repository.git("log", "--format=%T %an %ad", "main..HEAD").stdout
        result = add_missing_change_trailers(repository.root, REQUIRED, {}, dry_run=False)
        assert result.new_head == repository.head() and len(result.rewritten) == 2
        assert repository.trailers("HEAD") == [C1] and repository.trailers("HEAD~1") == [C1]
        assert repository.git("log", "--format=%T %an %ad", "main..HEAD").stdout == trees
        assert repository.git("status", "--porcelain").stdout == ""

    def _signing(self, tmp_path: Path) -> TrailerRepository:
        """A branch of two unpushed commits, both signed with an SSH key, missing their trailers."""
        repository = TrailerRepository(tmp_path, hook=False)
        key = tmp_path.parent / f"{tmp_path.name}-key"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "tester", "-f", str(key)], check=True)
        allowed = tmp_path.parent / f"{tmp_path.name}-allowed"
        allowed.write_text("tester@example.org " + key.with_suffix(".pub").read_text())
        for name, value in (("gpg.format", "ssh"), ("user.signingkey", str(key)), ("gpg.ssh.allowedSignersFile", str(allowed))):
            repository.git("config", name, value)
        repository.write("README.md", "start\n")
        repository.commit("start")
        remote = tmp_path.parent / f"{tmp_path.name}-remote.git"
        repository.git("init", "-q", "--bare", str(remote))
        repository.git("remote", "add", "origin", str(remote))
        repository.git("push", "-q", "origin", "main")
        repository.git("fetch", "-q", "origin")
        repository.git("checkout", "-q", "-b", "work")
        repository.write_change(1, "first")
        repository.commit("record", "-S")
        repository.write("src/a.py", "a = 1\n")
        repository.commit("code", "-S")
        return repository

    @pytest.mark.skipif(shutil.which("ssh-keygen") is None, reason="needs ssh-keygen to make a signing key")
    def test_a_signed_commit_is_signed_again_with_the_configured_ssh_key(self, tmp_path: Path) -> None:
        repository = self._signing(tmp_path)
        repository.select(1)
        result = add_missing_change_trailers(repository.root, REQUIRED, {}, dry_run=False)
        assert len(result.rewritten) == 2 and repository.trailers("HEAD") == [C1]
        for revision in ("HEAD", "HEAD~1"):
            assert repository.git("verify-commit", revision, check=False).returncode == 0

    @pytest.mark.skipif(shutil.which("ssh-keygen") is None, reason="needs ssh-keygen to make a signing key")
    def test_a_signed_commit_with_no_key_to_sign_it_again_is_refused_and_nothing_moves(self, tmp_path: Path) -> None:
        repository = self._signing(tmp_path)
        repository.select(1)
        before = repository.head()
        repository.git("config", "user.signingkey", str(tmp_path.parent / "no-such-key"))
        with pytest.raises(InvalidArgument, match="is signed, and git could not sign it again") as refused:
            add_missing_change_trailers(repository.root, REQUIRED, {}, dry_run=False)
        assert "user.signingkey" in str(refused.value)
        assert repository.head() == before and repository.trailers("HEAD") == []

    @pytest.mark.skipif(shutil.which("ssh-keygen") is None, reason="needs ssh-keygen to make a signing key")
    def test_an_unsigned_commit_stays_unsigned_where_signing_is_configured(self, tmp_path: Path) -> None:
        repository = self._signing(tmp_path)
        repository.write("src/b.py", "b = 1\n")
        repository.commit("unsigned", "--no-gpg-sign")
        repository.git("config", "commit.gpgsign", "true")
        repository.select(1)
        add_missing_change_trailers(repository.root, REQUIRED, {}, dry_run=False)
        assert repository.trailers("HEAD") == [C1]
        assert "gpgsig" not in repository.git("cat-file", "commit", "HEAD").stdout
        assert repository.git("verify-commit", "HEAD~1", check=False).returncode == 0

    def test_a_dry_run_changes_nothing(self, tmp_path: Path) -> None:
        repository = self._untrailered(tmp_path)
        repository.select(1)
        head = repository.head()
        result = add_missing_change_trailers(repository.root, REQUIRED, {}, dry_run=True)
        assert len(result.plan.trailers) == 2 and repository.head() == head

    def test_a_commit_it_cannot_assign_stops_it_rewriting_anything(self, tmp_path: Path) -> None:
        repository = self._untrailered(tmp_path)
        head = repository.head()
        result = add_missing_change_trailers(repository.root, REQUIRED, {}, dry_run=False)
        assert list(result.plan.refusals) == [head] and repository.head() == head

    def test_an_explicit_assignment_settles_a_commit(self, tmp_path: Path) -> None:
        repository = self._untrailered(tmp_path)
        add_missing_change_trailers(repository.root, REQUIRED, {"HEAD": C1}, dry_run=False)
        assert repository.trailers("HEAD") == [C1]

    def test_an_assignment_naming_no_commit_is_refused(self, tmp_path: Path) -> None:
        repository = self._untrailered(tmp_path)
        with pytest.raises(InvalidArgument):
            add_missing_change_trailers(repository.root, REQUIRED, {"no-such-commit": C1}, dry_run=False)

    def test_a_pushed_commit_is_never_rewritten(self, tmp_path: Path) -> None:
        repository = self._untrailered(tmp_path)
        repository.git("push", "-q", "origin", "work")
        repository.git("fetch", "-q", "origin")
        repository.select(1)
        head = repository.head()
        result = add_missing_change_trailers(repository.root, REQUIRED, {}, dry_run=False)
        assert repository.head() == head and result.new_head is None
        assert len(result.plan.pushed_untrailered) == 2

    def test_a_clean_merge_is_left_without_a_trailer(self, tmp_path: Path) -> None:
        repository = self._untrailered(tmp_path)
        repository.select(1)
        repository.git("checkout", "-q", "-b", "side", "main")
        repository.write("side.txt", "x\n")
        repository.commit("side")
        repository.git("checkout", "-q", "work")
        repository.git("merge", "-q", "--no-ff", "-m", "merge", "side")
        result = add_missing_change_trailers(repository.root, REQUIRED, {}, dry_run=False)
        assert repository.trailers("HEAD") == [] and repository.trailers("HEAD^1") == [C1]
        assert len(result.plan.trailers) == 3  # record, code and side; the merge itself is clean

    def test_a_resolving_merge_is_left_without_a_trailer(self, tmp_path: Path) -> None:
        # A merge counts toward no Change, so the repair gives none to one that resolved a conflict.
        repository = self._untrailered(tmp_path)
        repository.select(1)
        repository.git("checkout", "-q", "-b", "side", "main")
        repository.write("src/a.py", "side\n")
        repository.commit("side")
        repository.git("checkout", "-q", "work")
        assert repository.git("merge", "-q", "--no-verify", "side", check=False).returncode != 0
        repository.write("src/a.py", "both\n")
        repository.git("add", "src/a.py")
        repository.git("commit", "-q", "--no-verify", "--no-edit")
        result = add_missing_change_trailers(repository.root, REQUIRED, {}, dry_run=False)
        assert repository.trailers("HEAD") == [] and repository.trailers("HEAD^1") == [C1]
        assert len(result.plan.trailers) == 3 and not result.plan.refusals  # record, code and side; never the merge

    def test_it_refuses_while_a_merge_is_in_progress(self, tmp_path: Path) -> None:
        repository = self._untrailered(tmp_path)
        (Path(repository.git("rev-parse", "--absolute-git-dir").stdout.strip()) / "MERGE_HEAD").write_text(repository.head())
        with pytest.raises(InvalidArgument, match="in progress"):
            add_missing_change_trailers(repository.root, REQUIRED, {}, dry_run=False)


class TestTheRangeChecks:
    def _pull_request(self, tmp_path: Path, policy: dict[str, object] | None = None) -> TrailerRepository:
        repository = TrailerRepository(tmp_path, {"changes_required": True, **(policy or {})})
        repository.write("README.md", "start\n")
        repository.commit("start", "--no-verify")
        repository.git("checkout", "-q", "-b", "work")
        return repository

    def check(
        self, repository: TrailerRepository, policy: MergePolicy = REQUIRED, base: str = "main", landed: bool = False
    ) -> list[Finding]:
        return check_commits(repository.root, CommitRange(base, "HEAD", landed), policy, frozenset())

    def test_a_signed_change_with_its_commits_passes(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        repository.write_change(1, "first", covers=((DOCUMENT_UUID, "added"),), extra=RATIFIED)
        repository.write("guidelines/g.md", document_text(DOCUMENT_UUID, "g", "text"))
        repository.commit("work")
        assert self.check(repository) == []

    def test_a_commit_naming_no_change_is_reported_where_required(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        repository.write_change(1, "first", extra=RATIFIED)
        repository.write("src/a.py", "a\n")
        repository.commit("work")
        repository.write("src/b.py", "b\n")
        repository.commit("untrailered", "--no-verify")
        assert ids(self.check(repository)) == ["CHANGE_COMMIT_TRAILED"]
        assert self.check(repository, MergePolicy(changes_required=False)) == []

    def test_a_range_of_backlog_only_commits_needs_no_change(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        repository.write("backlog/a-gap.md", "a\n")
        repository.commit("log a gap", "--no-verify")
        repository.write("guard-log/run.yaml", "a\n")
        repository.commit("log a run", "--no-verify")
        assert self.check(repository) == []
        repository.write("backlog/README.md", "index\n")
        repository.commit("index", "--no-verify")
        assert ids(self.check(repository)) == ["CHANGE_COMMIT_TRAILED"]

    def test_a_commit_naming_two_changes_is_told_to_split(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        repository.write_change(1, "first", extra=RATIFIED)
        repository.write_change(2, "second", extra=RATIFIED)
        repository.write("src/a.py", "a\n")
        repository.commit("both", "--no-verify", "--trailer", f"Change-UUID: {C1}", "--trailer", f"Change-UUID: {C2}")
        findings = self.check(repository)
        assert "CHANGE_COMMIT_TRAILED" in ids(findings) and any("split this commit" in finding.message for finding in findings)

    def test_a_trailer_naming_no_document_or_a_merged_change_does_not_resolve(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        repository.git("checkout", "-q", "main")
        repository.write_change(1, "merged", extra=RATIFIED)
        repository.write("src/m.py", "m\n")
        repository.commit("merged earlier", "--no-verify", "--trailer", f"Change-UUID: {C1}")
        repository.git("checkout", "-q", "-b", "later")
        repository.write("src/a.py", "a\n")
        repository.commit("reuses", "--no-verify", "--trailer", f"Change-UUID: {C1}")
        repository.write("src/b.py", "b\n")
        repository.commit("names nothing real", "--no-verify", "--trailer", f"Change-UUID: {C3}")
        repository.write("src/c.py", "c\n")
        repository.commit("not a uuid", "--no-verify", "--trailer", "Change-UUID: nonsense")
        messages = [finding.message for finding in self.check(repository) if finding.check_id == "CHANGE_TRAILER_RESOLVES"]
        assert len(messages) == 3 and any("already merged" in message for message in messages)

    def test_a_change_whose_commits_change_only_change_records_is_vacuous(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        repository.write_change(1, "first", extra=RATIFIED)
        repository.commit("record only")
        assert ids(self.check(repository)) == ["CHANGE_HAS_COMMITS"]

    def test_before_it_merges_a_change_declares_what_its_document_says_at_the_head(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        repository.write_change(1, "first", covers=((OTHER_DOCUMENT_UUID, "altered"),), extra=RATIFIED)
        repository.write("guidelines/g.md", document_text(DOCUMENT_UUID, "g", "text"))
        repository.commit("work")
        assert ids(self.check(repository)) == ["CHANGE_DOCUMENTS_IN_COMMITS", "CHANGE_DOCUMENTS_IN_COMMITS"]
        repository.write_change(1, "first", covers=((DOCUMENT_UUID, "added"),), extra=RATIFIED)
        repository.commit("declare what the work touched")
        assert self.check(repository) == []

    def test_stored_paths_never_stand_in_for_commits_before_a_change_lands(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path, {"squash_merge_allowed": True})
        repository.write_change(1, "first", extra=RATIFIED + "changed_paths: [src/a.py]\nbranch_commits: []\n")
        repository.commit("record only")
        assert "CHANGE_HAS_COMMITS" in ids(self.check(repository, MergePolicy(squash_merge_allowed=True)))

    def test_a_touched_document_the_change_does_not_declare_disagrees(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        repository.write_change(1, "first", extra=RATIFIED)
        repository.write("guidelines/g.md", document_text(DOCUMENT_UUID, "g", "text"))
        repository.commit("work")
        assert ids(self.check(repository)) == ["CHANGE_DOCUMENTS_IN_COMMITS"]

    def test_a_migrating_commit_reshaping_another_changes_record_passes(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        reshaping_branch(repository)
        repository.commit("migrate", "--trailer", f"Change-UUID: {C1}")
        assert "CHANGE_COMMIT_TRAILED" not in ids(self.check(repository))

    def test_a_reshape_rewriting_citations_of_what_the_commit_renames_passes(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        reshaping_branch(repository, citation=RENAMED_CITATION)
        repository.commit("migrate", "--trailer", f"Change-UUID: {C1}")
        assert "CHANGE_COMMIT_TRAILED" not in ids(self.check(repository))

    def test_a_citation_rewritten_to_a_name_the_commit_does_not_rename_to_is_told_to_split(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        other = reshaping_branch(repository, citation=("\nSee `guideline:old-name`.\n", "\nSee `guideline:other-name`.\n"))
        repository.commit("migrate", "--no-verify", "--trailer", f"Change-UUID: {C1}")
        messages = [finding.message for finding in self.check(repository) if finding.check_id == "CHANGE_COMMIT_TRAILED"]
        assert len(messages) == 1 and other in messages[0] and "split this commit" in messages[0]

    @pytest.mark.parametrize(
        ("beyond", "effect", "why"),
        [
            ("\nAn edit of its own.\n", "migrated", "beyond what the migration chain and the commit's renames write"),
            ("", "added", "declares no document"),
        ],
    )
    def test_a_reshape_beyond_the_migration_or_under_a_change_migrating_nothing_is_told_to_split(
        self, tmp_path: Path, beyond: str, effect: str, why: str
    ) -> None:
        repository = self._pull_request(tmp_path)
        other = reshaping_branch(repository, beyond, effect)
        repository.commit("migrate", "--no-verify", "--trailer", f"Change-UUID: {C1}")
        messages = [finding.message for finding in self.check(repository) if finding.check_id == "CHANGE_COMMIT_TRAILED"]
        assert len(messages) == 1 and other in messages[0] and why in messages[0] and "split this commit" in messages[0]

    def test_an_unknown_base_fails_closed(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        assert ids(self.check(repository, base="no-such-branch")) == ["CHANGE_RANGE_UNRESOLVED"]

    def test_a_range_crossing_a_shallow_boundary_fails_closed(self, tmp_path: Path) -> None:
        source = self._pull_request(tmp_path / "source")
        source.write_change(1, "first", extra=RATIFIED)
        source.write("src/a.py", "a\n")
        source.commit("work")
        source.git("checkout", "-q", "main")
        source.write("README.md", "more\n")
        source.commit("main moves", "--no-verify")
        clone = tmp_path / "clone"
        source.git("clone", "-q", "--depth", "1", "--no-single-branch", f"file://{source.root}", str(clone))
        found = check_commits(clone, CommitRange("origin/main", "origin/work", False), REQUIRED, frozenset())
        assert ids(found) == ["CHANGE_RANGE_UNRESOLVED"]

    def test_an_unsigned_change_is_not_reviewed(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        repository.write_change(1, "first")
        repository.write("src/a.py", "a\n")
        repository.commit("work")
        findings = self.check(repository)
        assert ids(findings) == ["CHANGE_REVIEWED"] and "a member's signature." in findings[0].message

    def test_a_guardrail_pass_clears_a_change_only_where_no_signature_is_required(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        repository.write(".engine-review.yaml", yaml.safe_dump({"change_signer": "none"}))
        passed = "guardrail_passed: {guardrails: [hidden-choice], passed_at: 2026-12-15T10:00:00Z, source: guard-log/run.yaml}\n"
        repository.write_change(1, "first", extra=passed)
        repository.write(
            "guard-log/run.yaml", yaml.safe_dump({"ran_at": "2026-12-15 10:00:00+00:00", "guardrails": {"ran": ["hidden-choice"]}})
        )
        repository.write("src/a.py", "a\n")
        repository.commit("work")
        assert self.check(repository) == []
        repository.write(".engine-review.yaml", yaml.safe_dump({"change_signer": "person"}))
        repository.commit("now signing", "--trailer", f"Change-UUID: {C1}")
        assert ids(self.check(repository)) == ["CHANGE_REVIEWED"]

    def test_a_guardrail_pass_counts_only_from_a_run_log_the_range_adds(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        repository.git("checkout", "-q", "main")
        repository.write(".engine-review.yaml", yaml.safe_dump({"change_signer": "none"}))
        repository.write("guard-log/run.yaml", yaml.safe_dump({"ran_at": "2026-12-15 10:00:00+00:00", "guardrails": {"ran": ["other"]}}))
        repository.commit("an earlier run", "--no-verify")
        repository.git("checkout", "-q", "work")
        repository.git("merge", "-q", "--no-edit", "--no-verify", "main")
        start = repository.head()
        passed = "guardrail_passed: {guardrails: [hidden-choice], passed_at: 2026-12-15T10:00:00Z, source: guard-log/run.yaml}\n"
        repository.write_change(1, "first", extra=passed)
        repository.write(
            "guard-log/run.yaml", yaml.safe_dump({"ran_at": "2026-12-15 10:00:00+00:00", "guardrails": {"ran": ["hidden-choice"]}})
        )
        repository.write("src/a.py", "a\n")
        repository.commit("work, rewriting an old run log")
        findings = self.check(repository, base=start)
        assert ids(findings) == ["CHANGE_REVIEWED"] and "no run log added" in findings[0].message

    def test_the_mode_that_cleared_a_change_is_read_from_the_tree_that_merged_it(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        start = repository.head()
        repository.git("checkout", "-q", "main")
        repository.write(".engine-review.yaml", yaml.safe_dump({"change_signer": "none"}))
        passed = "guardrail_passed: {guardrails: [hidden-choice], passed_at: 2026-12-15T10:00:00Z, source: guard-log/run.yaml}\n"
        repository.write_change(1, "first", extra=passed)
        repository.write(
            "guard-log/run.yaml", yaml.safe_dump({"ran_at": "2026-12-15 10:00:00+00:00", "guardrails": {"ran": ["hidden-choice"]}})
        )
        repository.write("src/a.py", "a\n")
        repository.commit("landed under none")
        repository.write(".engine-review.yaml", yaml.safe_dump({"change_signer": "person"}))
        repository.commit("signing from now on", "--no-verify")
        findings = self.check(repository, MergePolicy(changes_required=False), base=start, landed=True)
        # Both commits land directly on main, which the landing check reports; the mode is what is asserted here.
        assert [finding for finding in findings if finding.check_id != "CHANGE_LANDED_BY_MERGE"] == []

    def _resolving_merge(self, repository: TrailerRepository) -> None:
        """Work under Change 1 and main both change README.md; the merge of main into work resolves it by hand."""
        repository.write_change(1, "first", extra=RATIFIED)
        repository.write("README.md", "work\n")
        repository.commit("work")
        repository.git("checkout", "-q", "main")
        repository.write("README.md", "main\n")
        repository.commit("main moves", "--no-verify")
        repository.git("checkout", "-q", "work")
        assert repository.git("merge", "-q", "main", check=False).returncode != 0
        repository.write("README.md", "both\n")
        repository.git("add", "README.md")

    def test_a_resolving_merge_naming_no_change_is_no_finding(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        self._resolving_merge(repository)
        repository.git("commit", "-q", "--no-verify", "--no-edit")
        assert not {"CHANGE_COMMIT_TRAILED", "CHANGE_TRAILER_RESOLVES", "CHANGE_DOCUMENTS_IN_COMMITS"} & set(ids(self.check(repository)))

    @pytest.mark.parametrize("named", [C1, change_uuid(9), "not-a-uuid"])
    def test_a_trailer_on_a_merge_is_ignored(self, tmp_path: Path, named: str) -> None:
        # A merge made under the earlier rule carries trailers and cannot be rewritten once pushed: every check ignores
        # them, whether they name an open Change, no Change record, or nothing well formed.
        repository = self._pull_request(tmp_path)
        self._resolving_merge(repository)
        repository.git("commit", "-q", "--no-verify", "-m", f"merge main\n\nChange-UUID: {named}")
        assert not {"CHANGE_COMMIT_TRAILED", "CHANGE_TRAILER_RESOLVES"} & set(ids(self.check(repository)))

    def test_a_clean_merge_with_a_trailer_is_ignored(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        repository.write_change(1, "first", extra=RATIFIED)
        repository.write("src/a.py", "a\n")
        repository.commit("work")
        repository.git("checkout", "-q", "-b", "side", "main")
        repository.write("side.txt", "s\n")
        repository.commit("side", "--no-verify")
        repository.git("checkout", "-q", "work")
        repository.git("merge", "-q", "--no-ff", "--no-verify", "-m", f"merge\n\nChange-UUID: {C2}", "side")
        assert "CHANGE_COMMIT_TRAILED" not in ids(self.check(repository, MergePolicy(changes_required=False)))
        assert "CHANGE_TRAILER_RESOLVES" not in ids(self.check(repository, MergePolicy(changes_required=False)))

    def test_an_ordinary_commit_naming_no_change_record_is_still_reported(self, tmp_path: Path) -> None:
        # The negative beside the merge cases: outside a merge, a trailer naming no Change record is still a finding.
        repository = self._pull_request(tmp_path)
        repository.write_change(1, "first", extra=RATIFIED)
        repository.write("src/a.py", "a\n")
        repository.commit("work", "--no-verify", "-m", f"work\n\nChange-UUID: {change_uuid(9)}")
        assert "CHANGE_TRAILER_RESOLVES" in ids(self.check(repository))

    def test_a_squash_of_several_changes_landing_where_squash_is_off_is_refused(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        start = repository.head()
        repository.git("checkout", "-q", "main")
        repository.write_change(1, "first", extra=RATIFIED)
        repository.write_change(2, "second", extra=RATIFIED)
        repository.write("src/a.py", "a\n")
        repository.commit("squash", "--no-verify", "--trailer", f"Change-UUID: {C1}", "--trailer", f"Change-UUID: {C2}")
        assert "CHANGE_SQUASH_ALLOWED" in ids(self.check(repository, base=start, landed=True))
        assert "CHANGE_SQUASH_ALLOWED" not in ids(self.check(repository, SQUASH, base=start, landed=True))

    def _landed(self, repository: TrailerRepository, method: str) -> str:
        """The work branch, of two commits under one Change, landed on main by `method`; main's tip before it."""
        repository.write_change(1, "first", covers=((DOCUMENT_UUID, "added"),), extra=RATIFIED)
        repository.write("guidelines/g.md", document_text(DOCUMENT_UUID, "g", "one"))
        repository.commit("one")
        repository.write("guidelines/g.md", document_text(DOCUMENT_UUID, "g", "two"))
        repository.commit("two")
        repository.git("checkout", "-q", "main")
        start = repository.head()
        if method == "merge":
            repository.git("merge", "-q", "--no-ff", "-m", "Merge work", "work")
        elif method == "squash":
            repository.git("merge", "-q", "--squash", "work")
            repository.commit("Squash work", "--no-verify")
        else:
            repository.git("merge", "-q", "--ff-only", "work")
        return start

    def test_a_pull_request_landed_by_merge_commit_passes_the_landing_check(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        start = self._landed(repository, "merge")
        assert "CHANGE_LANDED_BY_MERGE" not in ids(self.check(repository, base=start, landed=True))

    @pytest.mark.parametrize("policy", [REQUIRED, SQUASH])
    def test_a_fast_forward_or_rebase_landing_is_refused_for_each_commit_that_is_no_squash(
        self, tmp_path: Path, policy: MergePolicy
    ) -> None:
        repository = self._pull_request(tmp_path)
        start = self._landed(repository, "fast-forward")
        landed = [
            finding for finding in self.check(repository, policy, base=start, landed=True) if finding.check_id == "CHANGE_LANDED_BY_MERGE"
        ]
        # Where squash merging is on, the first commit adds the Change record, so it could be a squash; the second cannot.
        assert len(landed) == (1 if policy.squash_merge_allowed else 2)
        assert "a rebase merge, a fast-forward or a direct push" in landed[0].message

    def test_a_squash_lands_only_where_squash_merging_is_on(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        start = self._landed(repository, "squash")
        assert "CHANGE_LANDED_BY_MERGE" in ids(self.check(repository, base=start, landed=True))
        assert "CHANGE_LANDED_BY_MERGE" not in ids(self.check(repository, SQUASH, base=start, landed=True))

    def test_the_landing_check_reads_only_what_landed_on_the_default_branch(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        self._landed(repository, "merge")
        repository.git("checkout", "-q", "work")
        assert "CHANGE_LANDED_BY_MERGE" not in ids(self.check(repository))

    def test_where_squash_is_allowed_a_change_stores_the_sections_its_commits_altered(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path, {"squash_merge_allowed": True})
        path = repository.write_change(1, "first", covers=((DOCUMENT_UUID, "added"),), extra=RATIFIED)
        repository.write("guidelines/g.md", document_text(DOCUMENT_UUID, "g", "text"))
        repository.commit("add")
        repository.write("guidelines/g.md", document_text(DOCUMENT_UUID, "g", "text") + "\n## Part\n\nNew.\n")
        repository.commit("part")
        assert any("changed_sections" in finding.message for finding in self.check(repository, SQUASH))
        write_changed_paths(repository.root, "main", SQUASH)
        stored = yaml.safe_load((repository.root / path).read_text().split("---\n")[1])["changed_sections"]
        assert stored == {"guidelines/g.md": ["the whole file (added)", "§ Part (added)"]}
        repository.commit("paths", "--trailer", f"Change-UUID: {C1}")
        assert self.check(repository, SQUASH) == []
        text = (repository.root / path).read_text().replace('"§ Part (added)"', '"§ Other"')
        repository.write(path, text)
        repository.commit("tampered", "--trailer", f"Change-UUID: {C1}")
        findings = [finding for finding in self.check(repository, SQUASH) if "changed_sections" in finding.message]
        assert ids(findings) == ["CHANGE_PATHS_MATCH_SQUASH"] and "guidelines/g.md" in findings[0].message

    def test_a_squash_commits_paths_are_the_union_of_its_changes_changed_paths(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path)
        start = repository.head()
        repository.git("checkout", "-q", "main")
        first, second = repository.change_path(1, "first"), repository.change_path(2, "second")
        repository.write_change(1, "first", extra=RATIFIED + f"changed_paths: [{first}, src/a.py]\n")
        repository.write_change(2, "second", extra=RATIFIED + f"changed_paths: [{second}]\n")
        repository.write("src/a.py", "a\n")
        repository.write("src/stray.py", "s\n")
        repository.commit("squash", "--no-verify", "--trailer", f"Change-UUID: {C1}", "--trailer", f"Change-UUID: {C2}")
        findings = [
            finding
            for finding in self.check(repository, SQUASH, base=start, landed=True)
            if finding.check_id == "CHANGE_PATHS_MATCH_SQUASH"
        ]
        assert len(findings) == 1 and "src/stray.py" in findings[0].message

    def test_where_squash_is_allowed_a_change_stores_the_paths_its_commits_change(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path, {"squash_merge_allowed": True})
        path = repository.write_change(1, "first", extra=RATIFIED)
        repository.write("src/a.py", "a\n")
        repository.commit("work")
        assert ids(self.check(repository, SQUASH)) == ["CHANGE_PATHS_POLICY", "CHANGE_PATHS_POLICY"]
        work = repository.head()
        assert write_changed_paths(repository.root, "main", SQUASH) == [path]
        assert f"branch_commits: [{work}]" in (repository.root / path).read_text()
        repository.commit("paths", "--trailer", f"Change-UUID: {C1}")
        assert self.check(repository, SQUASH) == []  # the commit writing the list leaves itself out
        paths = repository.head()
        repository.write("src/b.py", "b\n")
        repository.commit("more", "--trailer", f"Change-UUID: {C1}")
        more = repository.head()
        findings = self.check(repository, SQUASH)
        assert ids(findings) == ["CHANGE_PATHS_MATCH_SQUASH", "CHANGE_PATHS_MATCH_SQUASH"]
        assert any("src/b.py" in finding.message for finding in findings)
        assert any(f"branch_commits leaves out {more}" in finding.message for finding in findings)
        write_changed_paths(repository.root, "main", SQUASH)
        assert f"branch_commits: [{work}, {paths}, {more}]" in (repository.root / path).read_text()
        repository.commit("paths again", "--trailer", f"Change-UUID: {C1}")
        assert self.check(repository, SQUASH) == []

    def test_branch_commits_that_name_no_commit_of_the_change_are_reported(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path, {"squash_merge_allowed": True})
        path = repository.change_path(1, "first")
        repository.write_change(1, "first", extra=RATIFIED + f"changed_paths: [{path}, src/a.py]\nbranch_commits: [{'f' * 40}]\n")
        repository.write("src/a.py", "a\n")
        repository.commit("work")
        findings = self.check(repository, SQUASH)
        assert ids(findings) == ["CHANGE_PATHS_MATCH_SQUASH", "CHANGE_PATHS_MATCH_SQUASH"]
        assert any(f"lists {'f' * 40}" in finding.message for finding in findings)

    def test_where_squash_is_allowed_a_change_without_branch_commits_is_reported(self, tmp_path: Path) -> None:
        repository = self._pull_request(tmp_path, {"squash_merge_allowed": True})
        path = repository.change_path(1, "first")
        repository.write_change(1, "first", extra=RATIFIED + f"changed_paths: [{path}, src/a.py]\n")
        repository.write("src/a.py", "a\n")
        repository.commit("work")
        findings = self.check(repository, SQUASH)
        assert ids(findings) == ["CHANGE_PATHS_POLICY"] and "branch_commits" in findings[0].message


class TestChangedPaths:
    def test_the_field_is_added_after_concerns_or_replaced(self) -> None:
        text = "---\nchange_uuid: x\nconcerns: [a]\n---\n\n# T\n"
        added = with_changed_paths(text, frozenset({"b.py", "a b.py"}), ("a" * 40,))
        assert f'concerns: [a]\nchanged_paths: ["a b.py", b.py]\nbranch_commits: [{"a" * 40}]\n' in added
        replaced = with_changed_paths(added, frozenset({"c.py"}), ())
        assert replaced.count("changed_paths") == 1 and replaced.count("branch_commits") == 1 and "branch_commits: []\n" in replaced

    def test_it_is_refused_where_squash_merging_is_off(self, tmp_path: Path) -> None:
        with pytest.raises(InvalidArgument, match="squash merging is off"):
            write_changed_paths(tmp_path, "main", REQUIRED)


class TestMergePolicy:
    def test_changes_are_required_and_squash_is_off_by_default(self, tmp_path: Path) -> None:
        assert merge_policy_in(tmp_path) == MergePolicy(changes_required=True, squash_merge_allowed=False)
        (tmp_path / ".engine-lint.yaml").write_text("squash_merge_allowed: true\n")
        assert merge_policy_in(tmp_path) == MergePolicy(changes_required=True, squash_merge_allowed=True)
        (tmp_path / ".engine-lint.yaml").write_text("changes_required: false\n")
        assert merge_policy_in(tmp_path) == MergePolicy(changes_required=False)

    def test_a_value_that_is_not_true_or_false_is_refused(self, tmp_path: Path) -> None:
        (tmp_path / ".engine-lint.yaml").write_text("changes_required: yes please\n")
        with pytest.raises(Exception, match="true or false"):
            merge_policy_in(tmp_path)


class TestSelectingAChange:
    def test_a_change_is_selected_by_slug_or_uuid_and_cleared(self, tmp_path: Path) -> None:
        repository = TrailerRepository(tmp_path)
        repository.write_change(1, "first")
        repository.write_change(2, "second")
        root = str(repository.root)
        assert document_main(["select-change", "first", "--root", root]) == 0
        assert selected_change(repository.root) == C1
        assert document_main(["select-change", C2, "--root", root]) == 0
        assert selected_change(repository.root) == C2
        assert document_main(["select-change", "--clear", "--root", root]) == 0
        assert selected_change(repository.root) is None

    @pytest.mark.parametrize("name", ["no-such-change", "01a2776d-95ff-7000-8000-0000000000ff"])
    def test_a_name_that_is_no_open_change_is_refused(self, tmp_path: Path, name: str) -> None:
        repository = TrailerRepository(tmp_path)
        repository.write_change(1, "first")
        assert document_main(["select-change", name, "--root", str(repository.root)]) != 0
        assert selected_change(repository.root) is None

    def test_a_change_already_on_the_default_branch_is_refused(self, tmp_path: Path) -> None:
        repository = TrailerRepository(tmp_path, hook=False)
        repository.write_change(1, "first")
        repository.commit("merged change")
        repository.git("checkout", "-q", "-b", "work")
        assert document_main(["select-change", "first", "--root", str(repository.root)]) != 0
