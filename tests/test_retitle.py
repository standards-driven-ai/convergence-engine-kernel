"""`engine-document retitle`: the pure rewrites, what is safe to reslug, and a retitle over a small repository."""

import datetime
import subprocess
from pathlib import Path

import pytest

from convergence_engine_kernel.document_kinds import kernel_kinds
from convergence_engine_kernel.documents import retitle as retitle_module
from convergence_engine_kernel.documents.cli import main as document_main
from convergence_engine_kernel.documents.retitle import (
    Document,
    describe,
    plan_retitle,
    reslug_refusal,
    reslugged_citations,
    retitled_references,
    run_retitle,
)
from convergence_engine_kernel.documents.written_by import WrittenByContext
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.harness.known_models import KnownModels
from convergence_engine_kernel.lint.checks import DocumentReference, DocumentSummary
from convergence_engine_kernel.lint.former_titles import former_titles, titles_in_patch
from convergence_engine_kernel.lint.repository_checks import check_references
from convergence_engine_kernel.lint.written_by_checks import check_written_by
from convergence_engine_kernel.releases import before_first_release
from tests.conftest import lint

GUIDELINE = "4b0c5c8e-6f3a-4d2b-9c1e-0a1b2c3d4e5f"
OTHER = "5c1d6d9f-7a4b-4e3c-8d2f-1b2c3d4e5f60"
BACKLOG = "6d2e7e0a-8b5c-4f4d-9e3a-2c3d4e5f6071"
CHANGE = "01a27cea-dbe7-7324-a5d6-ce704d957424"


class TestReferences:
    def test_a_flow_reference_naming_the_document_takes_the_new_title(self) -> None:
        text = (
            f'cites: [{{document_kind: guideline, document_uuid: {GUIDELINE}, document_title: "Old"}}, '
            f'{{document_uuid: {OTHER}, document_title: "Old"}}]\n'
        )
        rewritten, changed = retitled_references(text, GUIDELINE, 'New "quoted"')
        assert changed == 1
        assert f'document_uuid: {GUIDELINE}, document_title: "New \\"quoted\\""' in rewritten
        assert f'document_uuid: {OTHER}, document_title: "Old"' in rewritten

    def test_a_nested_reference_is_rewritten_and_its_parent_kept(self) -> None:
        text = (
            "written_by: {engine_uuid: e, agent_definition: {document_kind: agent_definition, "
            f"document_uuid: {GUIDELINE}, document_title: Old, version: v1}}, model: m}}\n"
        )
        rewritten, changed = retitled_references(text, GUIDELINE, "New")
        assert changed == 1 and 'document_title: "New", version: v1}, model: m}' in rewritten

    def test_a_block_reference_is_rewritten_and_its_neighbour_is_not(self) -> None:
        text = (
            "cites:\n"
            f"  - document_kind: guideline\n    document_uuid: {OTHER}\n    document_title: Old\n"
            f"  - document_kind: guideline\n    document_uuid: {GUIDELINE}\n    document_title: 'Old'\n"
        )
        rewritten, changed = retitled_references(text, GUIDELINE, "New")
        assert changed == 1
        assert rewritten.splitlines()[3] == "    document_title: Old"
        assert rewritten.splitlines()[6] == '    document_title: "New"'

    def test_nothing_naming_the_document_is_left_alone(self) -> None:
        text = f'cites: [{{document_uuid: {OTHER}, document_title: "Old"}}]\n'
        assert retitled_references(text, GUIDELINE, "New") == (text, 0)

    def test_a_slug_citation_is_rewritten_only_as_a_whole_word(self) -> None:
        text = "See `backlog:a-gap`, backlog:a-gap. Not backlog:a-gap-more nor xbacklog:a-gap nor guideline:a-gap.\n"
        rewritten, changed = reslugged_citations(text, "backlog", "a-gap", "the-gap")
        assert changed == 2
        assert rewritten == "See `backlog:the-gap`, backlog:the-gap. Not backlog:a-gap-more nor xbacklog:a-gap nor guideline:a-gap.\n"


class TestBeforeTheFirstRelease:
    def test_a_repository_with_no_tag_is_before_its_first_release(self, tmp_path: Path) -> None:
        subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
        assert before_first_release(tmp_path)

    def test_any_tag_is_a_release_and_ends_it(self, tmp_path: Path) -> None:
        subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run(["git", "-C", str(tmp_path), *identity, "commit", "-q", "--allow-empty", "-m", "first"], check=True)
        subprocess.run(["git", "-C", str(tmp_path), "tag", "some-module-0.1.0"], check=True)
        assert not before_first_release(tmp_path)

    def test_a_directory_git_cannot_read_fails_closed(self, tmp_path: Path) -> None:
        assert not before_first_release(tmp_path / "missing")


class TestSafeToReslug:
    def document(self, kind: str = "backlog_item", slug: str = "a-gap", path: str = "backlog/a-gap.md") -> Document:
        return Document(path, kernel_kinds()[kind], BACKLOG, slug, "A gap")

    def test_a_document_only_on_this_branch_with_a_free_slug_is_safe(self) -> None:
        assert reslug_refusal(self.document(), "the-gap", False, False) is None

    def test_a_merged_document_is_safe_only_under_the_foundation_work_allowance(self) -> None:
        assert reslug_refusal(self.document(), "the-gap", True, False, foundation_work=True) is None
        assert "reached the default branch" in (reslug_refusal(self.document(), "the-gap", True, False) or "")

    def test_the_allowance_still_keeps_a_slug_keyed_kinds_slug(self) -> None:
        refusal = reslug_refusal(self.document("guardrail", "a-gap", "guardrails/a-gap.md"), "the-gap", True, False, foundation_work=True)
        assert "key other files select" in (refusal or "")

    @pytest.mark.parametrize(
        ("document_kind", "slug", "path", "new", "merged", "taken", "why"),
        [
            ("backlog_item", "a-gap", "backlog/a-gap.md", "the-gap", True, False, "reached the default branch"),
            ("guardrail", "a-gap", "guardrails/a-gap.md", "the-gap", False, False, "key other files select"),
            ("registry", "a-gap", "registries/a-gap.md", "the-gap", False, False, "key other files select"),
            ("agent_definition", "a-gap", ".agent-definitions/agents/a-gap.md", "the-gap", False, False, "key other files select"),
            ("backlog_item", "a-gap", "backlog/a-gap.md", "The Gap", False, False, "is not a words slug"),
            ("backlog_item", "a-gap", "backlog/a-gap.md", "the-gap", False, True, "already names a document"),
            ("decision", "2026-12-28-a-gap", "decisions/2026/12/2026-12-28-a-gap.md", "2026-12-29-a-gap", False, False, "keeps its date"),
            ("consideration", "a-gap", "working-papers/a-gap/consideration.md", "the-gap", False, False, "names a folder"),
        ],
    )
    def test_an_unsafe_reslug_is_refused_saying_why(
        self, document_kind: str, slug: str, path: str, new: str, merged: bool, taken: bool, why: str
    ) -> None:
        assert why in (reslug_refusal(self.document(document_kind, slug, path), new, merged, taken) or "")


def git(root: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, text=True, check=True).stdout


def guideline_text(title: str) -> str:
    return f'---\nguideline_uuid: {GUIDELINE}\nguideline_slug: rules\ntitle: "{title}"\n---\n\n# {title}\n\nText.\n'


def backlog_text(slug: str, cited_title: str, prose: str = "") -> str:
    return (
        f'---\nbacklog_item_uuid: {BACKLOG}\nbacklog_item_slug: {slug}\ntitle: "A gap"\ncites_guidelines:\n'
        f'  - {{document_kind: guideline, document_uuid: {GUIDELINE}, document_title: "{cited_title}"}}\n---\n\n# A gap\n\n{prose}\n'
    )


def change_text(cited_title: str) -> str:
    return (
        f'---\nchange_uuid: {CHANGE}\nchange_slug: a-change\ntitle: "A change"\nconforms_to:\n'
        f'  - {{document_kind: guideline, document_uuid: {GUIDELINE}, document_title: "{cited_title}", version: v1}}\n---\n\n# A change\n'
    )


CHANGE_PATH = "changes/2026/12/15/a-change.md"


def repository(root: Path) -> Path:
    """A repository whose default branch holds the guideline and a merged Change citing it, on a branch adding a backlog item."""
    git(root.parent, "init", "-q", "-b", "main", str(root))
    for key, value in (("user.email", "tester@example.org"), ("user.name", "Tester"), ("commit.gpgsign", "false")):
        git(root, "config", key, value)
    files = {
        "guidelines/rules.md": guideline_text("Old rules"),
        CHANGE_PATH: change_text("Old rules"),
        "guidelines/registry.md": "# Guidelines\n\n| Guideline | Title |\n| --- | --- |\n| `guideline:rules` | Old rules |\n",
    }
    for path, text in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "start")
    git(root, "checkout", "-q", "-b", "work")
    (root / "backlog").mkdir()
    (root / "backlog/a-gap.md").write_text(backlog_text("a-gap", "Old rules", "See `guideline:rules`."), encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "gap")
    return root


class TestRetitle:
    def test_a_retitle_rewrites_every_copy_and_keeps_a_merged_sealed_records(self, tmp_path: Path) -> None:
        root = repository(tmp_path / "repository")
        plan = run_retitle(root, GUIDELINE, "New rules", None, False, False, lambda _: None)
        assert sorted(plan.texts) == ["backlog/a-gap.md", "guidelines/registry.md", "guidelines/rules.md"]
        assert plan.kept_sealed == (CHANGE_PATH,)
        assert (root / "guidelines/rules.md").read_text(encoding="utf-8") == guideline_text("New rules")
        assert 'document_title: "New rules"' in (root / "backlog/a-gap.md").read_text(encoding="utf-8")
        assert "| `guideline:rules` | New rules |" in (root / "guidelines/registry.md").read_text(encoding="utf-8")
        assert 'document_title: "Old rules"' in (root / CHANGE_PATH).read_text(encoding="utf-8")

    def test_a_dry_run_lists_every_file_and_writes_none(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = repository(tmp_path / "repository")
        assert document_main(["retitle", "guideline:rules", "--title", "New rules", "--dry-run", "--root", str(root)]) == 0
        printed = capsys.readouterr().out.splitlines()
        assert printed[:3] == ["rewrite backlog/a-gap.md", "rewrite guidelines/registry.md", "rewrite guidelines/rules.md"]
        assert printed[3].startswith(f"keep {CHANGE_PATH}")
        assert git(root, "status", "--porcelain") == ""

    def test_a_reslug_of_a_document_only_on_this_branch_moves_it_and_its_citations(self, tmp_path: Path) -> None:
        root = repository(tmp_path / "repository")
        (root / "guidelines/rules.md").write_text(guideline_text("Old rules").replace("Text.", "See `backlog:a-gap`."), encoding="utf-8")
        plan = run_retitle(root, "backlog:a-gap", None, "the-gap", False, False, lambda _: None)
        assert describe(plan)[-1] == "move backlog/a-gap.md -> backlog/the-gap.md"
        assert not (root / "backlog/a-gap.md").exists()
        assert "backlog_item_slug: the-gap" in (root / "backlog/the-gap.md").read_text(encoding="utf-8")
        assert "`backlog:the-gap`" in (root / "guidelines/rules.md").read_text(encoding="utf-8")

    def test_a_reslug_of_a_merged_document_is_refused_and_writes_nothing(self, tmp_path: Path) -> None:
        root = repository(tmp_path / "repository")
        with pytest.raises(InvalidArgument, match="reached the default branch"):
            plan_retitle(root, "guideline:rules", None, "laws", False)
        assert document_main(["retitle", "guideline:rules", "--slug", "laws", "--root", str(root)]) == 2
        assert git(root, "status", "--porcelain") == ""

    def test_a_merged_sealed_record_is_refused(self, tmp_path: Path) -> None:
        root = repository(tmp_path / "repository")
        with pytest.raises(InvalidArgument, match="sealed record"):
            plan_retitle(root, CHANGE, "Another", None, False)

    def test_a_document_held_nowhere_here_is_refused(self, tmp_path: Path) -> None:
        root = repository(tmp_path / "repository")
        with pytest.raises(InvalidArgument, match="names no document"):
            plan_retitle(root, OTHER, "Another", None, False)

    def test_copies_only_sets_each_copy_to_the_documents_current_title(self, tmp_path: Path) -> None:
        root = repository(tmp_path / "repository")
        (root / "guidelines/rules.md").write_text(guideline_text("Renamed rules"), encoding="utf-8")
        plan = plan_retitle(root, GUIDELINE, None, None, True)
        assert sorted(plan.texts) == ["backlog/a-gap.md", "guidelines/registry.md"]
        assert 'document_title: "Renamed rules"' in plan.texts["backlog/a-gap.md"]


DECISION = "7e3f8f1b-9c6d-4a5e-8f4b-3d4e5f607182"
CITING_DECISION = "8f4a9a2c-ad7e-4b6f-9a5c-4e5f60718293"
DECISION_PATH = "decisions/2026/12/2026-12-01-old-rules-hold.md"
CITING_DECISION_PATH = "decisions/2026/12/2026-12-02-rules-are-cited.md"


def decision_text(title: str) -> str:
    return f'---\ndecision_uuid: {DECISION}\ndecision_slug: 2026-12-01-old-rules-hold\ntitle: "{title}"\n---\n\n# {title}\n\nText.\n'


def citing_decision_text(cited_title: str) -> str:
    return (
        f'---\ndecision_uuid: {CITING_DECISION}\ndecision_slug: 2026-12-02-rules-are-cited\ntitle: "Rules are cited"\n'
        f'cites_decisions:\n  - {{document_kind: decision, document_uuid: {DECISION}, document_title: "{cited_title}"}}\n---\n\n'
        "# Rules are cited\n\nSee `decision:2026-12-01-old-rules-hold`.\n"
    )


def repository_with_sealed_decisions(root: Path) -> Path:
    """The repository of `repository`, whose default branch also holds a sealed Decision, another citing it, and a
    merged Change citing it."""
    repository(root)
    git(root, "checkout", "-q", "main")
    for path, text in (
        (DECISION_PATH, decision_text("Old rules hold")),
        (CITING_DECISION_PATH, citing_decision_text("Old rules hold")),
        (
            CHANGE_PATH,
            change_text("Old rules").replace(
                "version: v1}",
                f'version: v1}}\n  - {{document_kind: decision, document_uuid: {DECISION}, document_title: "Old rules hold"}}',
            ),
        ),
    ):
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "decisions")
    git(root, "checkout", "-q", "work")
    git(root, "merge", "-q", "main", "-m", "bring main")
    return root


class TestFoundationWork:
    @pytest.fixture(autouse=True)
    def before_the_first_release(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(retitle_module, "before_first_release", lambda _root: True)

    def test_a_merged_sealed_decision_is_refused_without_it_naming_the_allowance(self, tmp_path: Path) -> None:
        root = repository_with_sealed_decisions(tmp_path / "repository")
        with pytest.raises(InvalidArgument, match="--foundation-work"):
            plan_retitle(root, DECISION, "New rules hold", None, False)

    def test_it_retitles_a_merged_sealed_decision_and_the_copies_sealed_decisions_hold(self, tmp_path: Path) -> None:
        root = repository_with_sealed_decisions(tmp_path / "repository")
        plan = run_retitle(root, DECISION, "New rules hold", None, False, False, lambda _: None, foundation_work=True)
        assert sorted(plan.texts) == [DECISION_PATH, CITING_DECISION_PATH]
        assert (root / DECISION_PATH).read_text(encoding="utf-8") == decision_text("New rules hold")
        assert (root / CITING_DECISION_PATH).read_text(encoding="utf-8") == citing_decision_text("New rules hold")

    def test_a_merged_change_keeps_its_copy(self, tmp_path: Path) -> None:
        root = repository_with_sealed_decisions(tmp_path / "repository")
        plan = run_retitle(root, DECISION, "New rules hold", None, False, False, lambda _: None, foundation_work=True)
        assert plan.kept_sealed == (CHANGE_PATH,)
        assert 'document_title: "Old rules hold"' in (root / CHANGE_PATH).read_text(encoding="utf-8")

    def test_a_merged_sealed_record_of_another_kind_is_still_refused(self, tmp_path: Path) -> None:
        root = repository_with_sealed_decisions(tmp_path / "repository")
        with pytest.raises(InvalidArgument, match="sealed record"):
            plan_retitle(root, CHANGE, "Another", None, False, foundation_work=True)

    def test_it_reslugs_a_merged_sealed_decision_and_every_citation_of_it(self, tmp_path: Path) -> None:
        root = repository_with_sealed_decisions(tmp_path / "repository")
        plan = run_retitle(root, DECISION, None, "2026-12-01-new-rules-hold", False, False, lambda _: None, foundation_work=True)
        moved = "decisions/2026/12/2026-12-01-new-rules-hold.md"
        assert f"move {DECISION_PATH} -> {moved}" in describe(plan)
        assert not (root / DECISION_PATH).exists()
        assert "decision_slug: 2026-12-01-new-rules-hold" in (root / moved).read_text(encoding="utf-8")
        assert "`decision:2026-12-01-new-rules-hold`" in (root / CITING_DECISION_PATH).read_text(encoding="utf-8")
        assert any("other repositories" in note for note in plan.notes)

    def test_it_reslugs_a_merged_living_document_and_its_index_row(self, tmp_path: Path) -> None:
        root = repository_with_sealed_decisions(tmp_path / "repository")
        run_retitle(root, "guideline:rules", None, "laws", False, False, lambda _: None, foundation_work=True)
        assert (root / "guidelines/laws.md").is_file()
        assert "`guideline:laws`" in (root / "guidelines/registry.md").read_text(encoding="utf-8")
        assert "`guideline:laws`" in (root / "backlog/a-gap.md").read_text(encoding="utf-8")

    def test_a_reslug_a_sealed_change_cites_by_slug_is_refused_and_writes_nothing(self, tmp_path: Path) -> None:
        root = repository_with_sealed_decisions(tmp_path / "repository")
        git(root, "checkout", "-q", "main")
        (root / CHANGE_PATH).write_text((root / CHANGE_PATH).read_text(encoding="utf-8") + "\nSee `decision:2026-12-01-old-rules-hold`.\n")
        git(root, "commit", "-q", "-am", "cite by slug")
        git(root, "checkout", "-q", "work")
        git(root, "merge", "-q", "main", "-m", "bring main")
        with pytest.raises(InvalidArgument, match=f"may not edit cite it by slug \\({CHANGE_PATH}\\)"):
            plan_retitle(root, DECISION, None, "2026-12-01-new-rules-hold", False, foundation_work=True)
        assert git(root, "status", "--porcelain") == ""

    def test_a_reslug_still_keeps_a_dated_slugs_date(self, tmp_path: Path) -> None:
        root = repository_with_sealed_decisions(tmp_path / "repository")
        with pytest.raises(InvalidArgument, match="keeps its date"):
            plan_retitle(root, DECISION, None, "2026-12-09-new-rules-hold", False, foundation_work=True)

    def test_after_the_first_release_it_is_refused(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = repository_with_sealed_decisions(tmp_path / "repository")
        monkeypatch.setattr(retitle_module, "before_first_release", lambda _root: False)
        for title, slug, copies_only in (("New rules hold", None, False), (None, "2026-12-01-new-rules-hold", False), (None, None, True)):
            with pytest.raises(InvalidArgument, match="ended at this repository's first release tag"):
                plan_retitle(root, DECISION, title, slug, copies_only, foundation_work=True)

    def test_after_the_first_release_a_retitle_without_it_still_runs(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = repository_with_sealed_decisions(tmp_path / "repository")
        monkeypatch.setattr(retitle_module, "before_first_release", lambda _root: False)
        assert "guidelines/rules.md" in plan_retitle(root, GUIDELINE, "New rules", None, False).texts

    def test_copies_only_rewrites_sealed_decisions_copies_too(self, tmp_path: Path) -> None:
        root = repository_with_sealed_decisions(tmp_path / "repository")
        (root / "guidelines/rules.md").write_text(guideline_text("Renamed rules"), encoding="utf-8")
        cites_guideline = f'cites_guidelines:\n  - {{document_kind: guideline, document_uuid: {GUIDELINE}, document_title: "Old rules"}}\n'
        citing = citing_decision_text("Old rules hold").replace("cites_decisions:\n", cites_guideline + "cites_decisions:\n")
        (root / CITING_DECISION_PATH).write_text(citing, encoding="utf-8")
        without = plan_retitle(root, GUIDELINE, None, None, True)
        with_allowance = plan_retitle(root, GUIDELINE, None, None, True, foundation_work=True)
        assert CITING_DECISION_PATH not in without.texts
        assert 'document_title: "Renamed rules"' in with_allowance.texts[CITING_DECISION_PATH]

    def test_the_command_line_takes_the_flag(self, tmp_path: Path) -> None:
        root = repository_with_sealed_decisions(tmp_path / "repository")
        arguments = ["retitle", DECISION, "--title", "New rules hold", "--root", str(root)]
        assert document_main(arguments) == 2
        assert document_main([*arguments, "--foundation-work"]) == 0
        assert (root / DECISION_PATH).read_text(encoding="utf-8") == decision_text("New rules hold")


class TestFormerTitles:
    def test_a_patchs_title_lines_are_read(self) -> None:
        patch = '@@ -3 +3 @@\n-title: "Old rules"\n+title: "New rules"\n context\n+titles: x\n'
        assert titles_in_patch(patch) == frozenset({"Old rules", "New rules"})

    def test_every_title_in_a_files_history_is_found(self, tmp_path: Path) -> None:
        root = repository(tmp_path / "repository")
        run_retitle(root, GUIDELINE, "New rules", None, False, False, lambda _: None)
        git(root, "commit", "-q", "-am", "retitle")
        assert former_titles(root, "guidelines/rules.md") == frozenset({"Old rules", "New rules"})
        assert former_titles(root, "guidelines/missing.md") == frozenset()

    @pytest.mark.parametrize(("sealed", "found"), [(True, []), (False, ["REFERENCE_TITLE"])])
    def test_only_a_sealed_record_keeps_a_former_title(self, sealed: bool, found: list[str]) -> None:
        target = DocumentSummary("guidelines/rules.md", "guideline", "guideline", "rules", GUIDELINE, title="New rules")
        reference = DocumentReference("conforms_to", "guideline", GUIDELINE, "Old rules")
        citer = DocumentSummary(CHANGE_PATH, "change", "change", "a-change", CHANGE, references=(reference,), sealed=sealed)
        findings = check_references([citer], {GUIDELINE: target}, None, lambda _: frozenset({"Old rules", "New rules"}))
        assert [finding.check_id for finding in findings] == found

    def test_a_sealed_record_with_a_title_the_document_never_held_is_refused(self) -> None:
        target = DocumentSummary("guidelines/rules.md", "guideline", "guideline", "rules", GUIDELINE, title="New rules")
        reference = DocumentReference("conforms_to", "guideline", GUIDELINE, "Wrong")
        citer = DocumentSummary(CHANGE_PATH, "change", "change", "a-change", CHANGE, references=(reference,), sealed=True)
        findings = check_references([citer], {GUIDELINE: target}, None, lambda _: frozenset({"Old rules", "New rules"}))
        assert [finding.check_id for finding in findings] == ["REFERENCE_TITLE"]


class TestARetitledAgentDefinition:
    DEFINITION = "945d12dd-eac2-4201-bdf7-7b4642cb93d1"

    def findings(self, kind: str, sealed: bool, cited_title: str, definitions: dict[str, tuple[str, str]]) -> list[str]:
        text = (
            f"---\nwritten_by: {{engine_uuid: {OTHER}, agent_definition: {{document_kind: agent_definition, "
            f'document_uuid: {self.DEFINITION}, document_title: "{cited_title}", version: v1}}, model: claude-opus-5-5, '
            "harness: claude-code, effort: high}\n---\n"
        )
        summary = DocumentSummary("a.md", kind, kind, "a", CHANGE, sealed=sealed)
        known = KnownModels({"claude-opus-5-5": datetime.date(2026, 12, 9)}, frozenset())
        context = WrittenByContext(known, True, lambda _: None, lambda _: None, lambda _: None, lambda _: False)
        found = check_written_by(
            [summary], lambda _: text, kernel_kinds(), context, definitions, lambda _, __: frozenset({"Lead", "Engine Lead"})
        )
        return [finding.message for finding in found]

    def test_a_sealed_record_keeps_the_title_the_definition_had(self) -> None:
        assert self.findings("change", True, "Lead", {self.DEFINITION: ("Engine Lead", "x.md")}) == []

    def test_a_living_document_takes_the_definitions_current_title(self) -> None:
        assert "document_title is the definition's title" in "".join(
            self.findings("backlog_item", False, "Lead", {self.DEFINITION: ("Engine Lead", "x.md")})
        )

    def test_a_title_the_definition_never_held_is_refused(self) -> None:
        assert self.findings("change", True, "Nobody", {self.DEFINITION: ("Engine Lead", "x.md")})

    def test_a_definition_known_nowhere_is_refused(self) -> None:
        assert "names no agent definition" in "".join(self.findings("change", True, "Lead", {}))


HELPER = "7e3f8f1b-9c6d-4a5e-8f4b-3d4e5f607182"
HELPER_PATH = ".agent-definitions/agents/helper.md"


def helper_text(title: str) -> str:
    return (
        f'---\nagent_definition_uuid: {HELPER}\nagent_definition_slug: helper\ntitle: "{title}"\ndocument_schema_version: 2\n'
        f'description: "Helps."\n---\n\n# {title}\n\nHelp.\n'
    )


class TestLintAfterARetitleOrDeletion:
    """A merged Change naming an agent definition the repository later retitles or deletes still passes lint."""

    def committed(self, root: Path) -> Path:
        git(root, "init", "-q", "-b", "main")
        for key, value in (("user.email", "tester@example.org"), ("user.name", "Tester"), ("commit.gpgsign", "false")):
            git(root, "config", key, value)
        (root / HELPER_PATH).parent.mkdir(parents=True, exist_ok=True)
        (root / HELPER_PATH).write_text(helper_text("Helper"), encoding="utf-8")
        TestLintChange().write(root)
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "start")
        return root

    def written_by(self, root: Path) -> list[str]:
        return [finding.message for finding in lint(root) if finding.check_id == "WRITTEN_BY"]

    def test_a_retitled_definition_keeps_a_merged_changes_copy_valid(self, engine_repository: Path) -> None:
        root = self.committed(engine_repository)
        assert self.written_by(root) == []
        (root / HELPER_PATH).write_text(helper_text("Assistant"), encoding="utf-8")
        git(root, "commit", "-q", "-am", "retitle")
        assert self.written_by(root) == []

    def test_a_deleted_definition_still_resolves_from_history(self, engine_repository: Path) -> None:
        root = self.committed(engine_repository)
        git(root, "rm", "-q", HELPER_PATH)
        git(root, "commit", "-q", "-m", "delete")
        assert self.written_by(root) == []

    def test_a_title_the_definition_never_held_is_still_refused(self, engine_repository: Path) -> None:
        root = self.committed(engine_repository)
        path = root / TestLintChange.PATH
        path.write_text(path.read_text(encoding="utf-8").replace('"Helper"', '"Nobody"'), encoding="utf-8")
        assert self.written_by(root)


class TestLintChange:
    PATH = "changes/2026/12/08/a-change.md"

    def write(self, root: Path) -> None:
        cited = f'{{document_kind: agent_definition, document_uuid: {HELPER}, document_title: "Helper", version: v1}}'
        path = root / self.PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            '---\nchange_uuid: 01a2a000-0000-7000-8000-000000000001\nchange_slug: a-change\ntitle: "A change"\n'
            "document_schema_version: 2\nscope: {scope_kind: repository-wide}\nconcerns: [privacy]\n"
            f"written_by: {{agent_definition: {cited}, model: claude-opus-5-5, harness: claude-code, effort: high}}\n---\n\n"
            "# A change\n\n## Change\n\nA.\n\n## Rationale\n\nB.\n\n## Consequences\n\nC.\n",
            encoding="utf-8",
        )
