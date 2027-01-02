"""engine-document: documents are created with minted UUIDs, listed in their index, and lint clean."""

import datetime
from collections.abc import Callable
from pathlib import Path

import pytest

from convergence_engine_kernel.document_kinds import kernel_kinds
from convergence_engine_kernel.documents.cli import main as document_main
from convergence_engine_kernel.documents.create import (
    create_backlog_item,
    create_decision,
    create_fact,
    create_guardrail,
    create_guideline,
    create_principle,
    create_registry,
    create_source,
    find_document,
)
from convergence_engine_kernel.documents.render import (
    append_index_row,
    append_module_index_row,
    reference_object_lines,
    render_template,
    without_template_guidance,
)
from convergence_engine_kernel.errors import DocumentExists, InvalidArgument, MalformedDocument
from convergence_engine_kernel.identity import uuid_version
from tests.conftest import check_ids, fixed_uuid, lint
from tests.written_by_values import MADE_BY_MEMBER

DAY = datetime.date(2026, 11, 25)
CITED_UUID = fixed_uuid(4242, 4)


def lint_clean(root: Path) -> bool:
    return lint(root) == []


def back_with_a_decision(root: Path, standard: Path) -> None:
    """A new standard names the Decision behind it (STANDARD_BACKED); here, a Decision made for the purpose."""
    decision(root, "backing-ruling", "A backing ruling")
    standard.write_text(standard.read_text() + f"\nWhy: `decision:{DAY.isoformat()}-backing-ruling`.\n")


def index_uuid(root: Path) -> str:
    return (root / "decisions" / "registry.md").read_text().splitlines()[1].split(": ")[1]


def decision(root: Path, words: str = "first-ruling", title: str = "A ruling", mint: Callable[[], str] | None = None) -> Path:
    return create_decision(root, DAY, words, title, ["vocabulary"], mint)


def backlog_item(root: Path, words: str = "a-check", cited: list[str] | None = None, mint: Callable[[], str] | None = None) -> Path:
    return create_backlog_item(
        root, words, "A check", "on-request", ["gap"], ["guardrails"], MADE_BY_MEMBER, cited or [index_uuid(root)], DAY, mint
    )


class TestCreate:
    def test_a_decision_is_written_listed_and_clean(self, engine_repository: Path, document_minter: Callable[[], str]) -> None:
        path = decision(engine_repository, title='The "first" ruling', mint=document_minter)
        assert path.name == "2026-11-25-first-ruling.md"
        text = path.read_text()
        assert "decided_on: 2026-11-25\n" in text and "concerns: [vocabulary]\n" in text and "decided_in" not in text
        assert (
            '| `decision:2026-11-25-first-ruling` | The "first" ruling |' in (engine_repository / "decisions" / "registry.md").read_text()
        )
        assert lint_clean(engine_repository)

    def test_a_backlog_item_is_written_citing_its_document_in_the_field_of_its_kind_and_clean(self, engine_repository: Path) -> None:
        path = backlog_item(engine_repository)
        assert path.name == "a-check.md"
        registry_uuid = index_uuid(engine_repository)
        cited = f'cites_registries:\n  - {{document_kind: registry, document_uuid: {registry_uuid}, document_title: "Decision Registry"}}\n'
        assert cited in path.read_text() and "related_records" not in path.read_text()
        assert lint_clean(engine_repository)

    def test_documents_of_several_kinds_are_cited_in_their_fields_in_the_kinds_order(self, engine_repository: Path) -> None:
        decision(engine_repository, "cited", "The cited ruling", lambda: CITED_UUID)
        path = backlog_item(engine_repository, cited=[index_uuid(engine_repository), CITED_UUID, index_uuid(engine_repository)])
        text = path.read_text()
        assert text.index("cites_decisions:\n") < text.index("cites_registries:\n")
        assert text.count(f"document_uuid: {index_uuid(engine_repository)}") == 1
        assert (
            f'cites_decisions:\n  - {{document_kind: decision, document_uuid: {CITED_UUID}, document_title: "The cited ruling"}}\n' in text
        )
        assert lint_clean(engine_repository)

    def test_a_document_whose_kind_a_backlog_item_does_not_cite_is_refused(self, engine_repository: Path) -> None:
        source = create_source(
            engine_repository, "read", "Read", "statement", "a member, 2026-11-25", "Said.\n", mint=lambda: fixed_uuid(1, 7)
        )
        fact = create_fact(engine_repository, "a-fact", "A fact", DAY, [fixed_uuid(1, 7)], recheck_when="never")
        assert source.exists()
        fact_uuid = fact.read_text().splitlines()[1].split(": ")[1]
        with pytest.raises(InvalidArgument, match="declares no cites_facts"):
            backlog_item(engine_repository, "b", cited=[fact_uuid])
        assert not (engine_repository / "backlog" / "b.md").exists()

    def test_a_backlog_item_may_relate_to_a_kernel_document(self, engine_repository: Path) -> None:
        kernel_decision = Path(__file__).resolve().parents[1] / "decisions/2026/11/2026-11-25-discipline-module-and-engine.md"
        kernel_uuid = kernel_decision.read_text().splitlines()[1].split(": ")[1]
        backlog_item(engine_repository, cited=[kernel_uuid])
        assert lint_clean(engine_repository)

    def test_a_registry_is_written_listed_and_clean(self, engine_repository: Path, document_minter: Callable[[], str]) -> None:
        path = create_registry(engine_repository, "result-kinds", "Result Kinds", document_minter)
        assert "`registry:result-kinds`" in (engine_repository / "registries" / "registry.md").read_text()
        assert check_ids(lint(engine_repository)) == ["STANDARD_BACKED"]
        back_with_a_decision(engine_repository, path)
        assert lint_clean(engine_repository)

    def test_a_guardrail_is_written_listed_and_clean(self, engine_repository: Path, document_minter: Callable[[], str]) -> None:
        index = engine_repository / "guardrails" / "registry.md"
        assert index.is_file()  # the scaffold writes the guardrail index registry
        create_guardrail(engine_repository, "privacy", "Privacy", "checklist", document_minter)
        assert "| `guardrail:privacy` | Privacy |" in index.read_text()
        assert lint_clean(engine_repository)

    def test_a_missing_guardrail_registry_is_created_and_lists_the_guardrail(
        self, engine_repository: Path, document_minter: Callable[[], str]
    ) -> None:
        index = engine_repository / "guardrails" / "registry.md"
        index.unlink()
        create_guardrail(engine_repository, "privacy", "Privacy", "checklist", document_minter)
        text = index.read_text()
        assert text.startswith("---\nregistry_uuid: ") and "registry_slug: guardrails\n" in text
        assert text.rstrip().endswith("| `guardrail:privacy` | Privacy |")
        assert lint_clean(engine_repository)

    def test_an_existing_guardrail_registry_is_kept(self, engine_repository: Path, document_minter: Callable[[], str]) -> None:
        index = engine_repository / "guardrails" / "registry.md"
        before = index.read_text()
        create_guardrail(engine_repository, "privacy", "Privacy", "checklist", document_minter)
        assert index.read_text() == before.rstrip("\n") + "\n| `guardrail:privacy` | Privacy |\n"

    def test_a_guideline_is_written_listed_and_clean(self, engine_repository: Path, document_minter: Callable[[], str]) -> None:
        path = create_guideline(engine_repository, "review-routing", "Review Routing", document_minter)
        assert path.relative_to(engine_repository).as_posix() == "guidelines/review-routing.md"
        assert "standing: active\n" in path.read_text()
        assert "| `guideline:review-routing` | Review Routing |" in (engine_repository / "guidelines" / "registry.md").read_text()
        assert check_ids(lint(engine_repository)) == ["STANDARD_BACKED"]
        back_with_a_decision(engine_repository, path)
        assert lint_clean(engine_repository)

    def test_an_unlisted_guideline_fails_the_index_check(self, engine_repository: Path) -> None:
        create_guideline(engine_repository, "review-routing", "Review Routing")
        index = engine_repository / "guidelines" / "registry.md"
        index.write_text(index.read_text().replace("| `guideline:review-routing` | Review Routing |\n", ""))
        assert "REGISTRY_SYNC" in check_ids(lint(engine_repository))

    def test_an_unregistered_review_pass_is_refused(self, engine_repository: Path) -> None:
        with pytest.raises(InvalidArgument, match="registry:review-passes"):
            create_guardrail(engine_repository, "privacy", "Privacy", "glance")
        assert not (engine_repository / "guardrails" / "privacy.md").exists()

    @pytest.mark.parametrize("make", ["decision", "backlog_item", "registry", "guardrail", "guideline"])
    def test_a_document_carries_no_template_guidance(self, engine_repository: Path, make: str) -> None:
        if make == "decision":
            path = decision(engine_repository)
        elif make == "backlog_item":
            path = backlog_item(engine_repository)
        elif make == "guardrail":
            path = create_guardrail(engine_repository, "privacy", "Privacy", "checklist")
        elif make == "guideline":
            path = create_guideline(engine_repository, "routing", "Routing")
        else:
            path = create_registry(engine_repository, "result-kinds", "Result Kinds")
        header = path.read_text().split("---\n")[1]
        assert header and not [line for line in header.splitlines() if line.startswith("#")]

    def test_the_default_minters_mint_version_4(self, engine_repository: Path) -> None:
        for path in (decision(engine_repository), backlog_item(engine_repository), create_registry(engine_repository, "minted", "Minted")):
            assert uuid_version(path.read_text().splitlines()[1].split(": ")[1]) == 4

    def test_an_existing_document_is_never_overwritten(self, engine_repository: Path) -> None:
        decision(engine_repository, "once")
        with pytest.raises(DocumentExists):
            decision(engine_repository, "once", "Twice")

    @pytest.mark.parametrize("words, title", [("Not Slug", "A"), ("a", ""), ("a", "A | B"), ("a", "two\nlines")])
    def test_invalid_arguments_are_refused_and_nothing_is_written(self, engine_repository: Path, words: str, title: str) -> None:
        before = (engine_repository / "decisions" / "registry.md").read_text()
        with pytest.raises(InvalidArgument):
            decision(engine_repository, words, title)
        assert (engine_repository / "decisions" / "registry.md").read_text() == before
        assert sorted(path.name for path in (engine_repository / "decisions").iterdir()) == ["registry.md"]

    @pytest.mark.parametrize(
        "concerns",
        [[], ["naming"], ["privacy", "privacy"]],
    )
    def test_a_decision_needs_registered_concerns(self, engine_repository: Path, concerns: list[str]) -> None:
        with pytest.raises(InvalidArgument):
            create_decision(engine_repository, DAY, "a", "A", concerns)

    @pytest.mark.parametrize(
        "categories, cited",
        [(["wish"], None), ([], None), (["gap"], [fixed_uuid(999, 4)]), (["gap"], ["not-a-uuid"]), (["gap"], [])],
    )
    def test_a_backlog_item_needs_registered_categories_and_a_resolvable_cited_document(
        self, engine_repository: Path, categories: list[str], cited: list[str] | None
    ) -> None:
        cited_uuids = cited if cited is not None else [index_uuid(engine_repository)]
        with pytest.raises(InvalidArgument):
            create_backlog_item(engine_repository, "a", "A", "on-request", categories, ["privacy"], MADE_BY_MEMBER, cited_uuids, DAY)
        assert not (engine_repository / "backlog" / "a.md").exists()

    def test_find_document_reads_the_repository_then_the_kernel(self, engine_repository: Path) -> None:
        assert find_document(engine_repository, index_uuid(engine_repository)) == ("registry", "Decision Registry")
        assert find_document(engine_repository, fixed_uuid(999, 4)) is None


class TestReferenceTitles:
    def cite(self, engine_repository: Path, document_title: str) -> list[str]:
        decision(engine_repository, "cited", "The cited ruling", lambda: CITED_UUID)
        item = backlog_item(engine_repository, "cites", cited=[CITED_UUID])
        item.write_text(item.read_text().replace('document_title: "The cited ruling"', f'document_title: "{document_title}"'))
        return [f"{finding.check_id} {finding.path}" for finding in lint(engine_repository)]

    def test_a_reference_carrying_the_cited_title_is_clean(self, engine_repository: Path) -> None:
        assert self.cite(engine_repository, "The cited ruling") == []

    def test_a_reference_carrying_another_title_is_found(self, engine_repository: Path) -> None:
        assert self.cite(engine_repository, "The ruling") == ["REFERENCE_TITLE backlog/cites.md"]


class TestRender:
    def test_a_missing_value_is_refused(self) -> None:
        with pytest.raises(MalformedDocument):
            render_template("$present $absent", {"present": "x"})

    def test_template_guidance_is_dropped_from_the_front_matter_only(self) -> None:
        text = "---\na: 1\n# guidance\n#   - an option\nb: 2\n---\n\n# Title\n\n## What\n"
        assert without_template_guidance(text) == "---\na: 1\nb: 2\n---\n\n# Title\n\n## What\n"

    def test_indented_lines_and_trailing_comments_are_kept(self) -> None:
        text = "---\na: |\n  # a line of a block scalar\nb: 2  # trailing\n---\n# T\n"
        assert without_template_guidance(text) == text

    @pytest.mark.parametrize("text", ["# No front matter\n", "---\n# unclosed\n", ""])
    def test_text_without_closed_front_matter_is_returned_unchanged(self, text: str) -> None:
        assert without_template_guidance(text) == text

    def test_a_row_is_added_after_the_last_table_line(self) -> None:
        text = "# R\n\n| A | B |\n| --- | --- |\n| `x:a` | a |\n\nAfter.\n"
        assert append_index_row(text, "| `x:b` | b |") == "# R\n\n| A | B |\n| --- | --- |\n| `x:a` | a |\n| `x:b` | b |\n\nAfter.\n"

    def test_a_registry_without_a_table_is_refused(self) -> None:
        with pytest.raises(MalformedDocument):
            append_index_row("# R\n", "| `x:b` | b |")

    def test_reference_object_lines_quote_the_title(self) -> None:
        line = reference_object_lines([("decision", fixed_uuid(1, 4), 'A "quoted": title')])
        assert line == f'  - {{document_kind: decision, document_uuid: {fixed_uuid(1, 4)}, document_title: "A \\"quoted\\": title"}}'


class TestCli:
    def test_new_decision_prints_its_path(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        arguments = ["--slug", "cli", "--title", "Cli", "--date", "2026-11-25", "--concern", "vocabulary"]
        assert document_main(["new", "--root", str(engine_repository), "decision", *arguments]) == 0
        assert capsys.readouterr().out.strip() == "decisions/2026/11/2026-11-25-cli.md"

    def test_new_backlog_and_registry(self, engine_repository: Path) -> None:
        root = str(engine_repository)
        backlog = ["--slug", "b", "--title", "B", "--trigger", "on-request", "--category", "idea", "--category", "gap"]
        backlog += ["--concern", "privacy", "--cites", index_uuid(engine_repository)]
        assert document_main(["new", "--root", root, "backlog", *backlog]) == 0
        assert "categories: [idea, gap]\n" in (engine_repository / "backlog" / "b.md").read_text()
        assert document_main(["new", "--root", root, "registry", "--slug", "r", "--title", "R"]) == 0
        back_with_a_decision(engine_repository, engine_repository / "registries" / "r.md")
        assert lint_clean(engine_repository)

    def test_a_backlog_item_citing_no_document_is_refused_by_the_parser(self, engine_repository: Path) -> None:
        with pytest.raises(SystemExit):
            document_main(["new", "backlog", "--slug", "b", "--title", "B", "--trigger", "t", "--category", "gap", "--concern", "privacy"])

    def test_new_guardrail(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        arguments = ["new", "--root", str(engine_repository), "guardrail", "--slug", "g", "--title", "G", "--review-pass", "checklist"]
        assert document_main(arguments) == 0
        assert capsys.readouterr().out.strip() == "guardrails/g.md"

    def test_new_guideline(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert document_main(["new", "--root", str(engine_repository), "guideline", "--slug", "g", "--title", "G"]) == 0
        assert capsys.readouterr().out.strip() == "guidelines/g.md"

    @pytest.mark.parametrize("identity_class, version", [("standing", 4), ("time-ordered", 7)])
    def test_mint_uuid(self, identity_class: str, version: int, capsys: pytest.CaptureFixture[str]) -> None:
        assert document_main(["mint-uuid", identity_class]) == 0
        assert uuid_version(capsys.readouterr().out.strip()) == version

    def test_an_unknown_identity_class_is_refused(self) -> None:
        with pytest.raises(SystemExit):
            document_main(["mint-uuid", "record"])

    def test_errors_exit_2_with_a_message(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert document_main(["new", "--root", str(tmp_path / "missing"), "registry", "--slug", "r", "--title", "R"]) == 2
        assert "is not a directory" in capsys.readouterr().err

    def test_a_bad_date_is_refused_by_the_parser(self) -> None:
        with pytest.raises(SystemExit):
            document_main(["new", "decision", "--slug", "a", "--title", "A", "--concern", "privacy", "--date", "x"])

    def test_findings_name_their_check(self, engine_repository: Path) -> None:
        item = backlog_item(engine_repository)
        item.write_text(item.read_text().replace("categories: [gap]", "categories: [wish]"))
        assert check_ids(lint(engine_repository)) == ["FIELD_VALUE"]


MODULE_UUID = fixed_uuid(7001, 4)
MODULE_HEADING = "## In the `writing` Module"
SECTIONED_REGISTRY = (
    "---\ntitle: Decisions\n---\n\n# Decisions\n\n## About the Repository\n\n| Decision | Title |\n| --- | --- |\n"
    "| `decision:2026-11-01-a` | A |\n\n"
    f"{MODULE_HEADING}\n\n`standard-modules/writing/decisions/`.\n\n| Decision | Title |\n| --- | --- |\n"
    "| `decision:2026-11-02-b` | B |\n\n"
    "## In the `naming` Module\n\n`standard-modules/naming/decisions/`.\n\n| Decision | Title |\n| --- | --- |\n"
    "| `decision:2026-11-03-c` | C |\n"
)


def held_module(repository: Path, registry_text: str | None = SECTIONED_REGISTRY, registry: str = "decisions/registry.md") -> Path:
    """A repository holding the `writing` module, its index registry for one kind at its root (absent when None)."""
    (repository / ".git").mkdir(parents=True, exist_ok=True)
    module = repository / "standard-modules" / "writing"
    module.mkdir(parents=True)
    (module / "module.yaml").write_text(f"module_uuid: {MODULE_UUID}\nmodule_slug: writing\n", encoding="utf-8")
    if registry_text is not None:
        (repository / registry).parent.mkdir(parents=True, exist_ok=True)
        (repository / registry).write_text(registry_text, encoding="utf-8")
    return module


def section_of(text: str, heading: str) -> str:
    after = text.split(heading + "\n", 1)[1]
    return after.split("\n## ", 1)[0]


class TestModuleIndexRows:
    """A document made inside a standard module is listed where the repository indexes that module's documents: the module's own
    index, else a section for the module in the repository's index; never dropped while either exists."""

    def test_a_modules_decision_is_listed_in_its_section_of_the_repositorys_index(self, tmp_path: Path) -> None:
        module = held_module(tmp_path)
        create_decision(module, DAY, "inside", "Inside", ["vocabulary"])
        text = (tmp_path / "decisions" / "registry.md").read_text()
        assert section_of(text, MODULE_HEADING).endswith("| `decision:2026-11-02-b` | B |\n| `decision:2026-11-25-inside` | Inside |\n")
        assert text.count("2026-11-25-inside") == 1
        assert "2026-11-25-inside" not in section_of(text, "## In the `naming` Module")

    def test_the_cli_lists_a_modules_decision_too(self, tmp_path: Path) -> None:
        module = held_module(tmp_path)
        arguments = ["--slug", "inside", "--title", "Inside", "--concern", "vocabulary", "--date", "2026-11-25"]
        assert document_main(["new", "--root", str(module), "decision", *arguments]) == 0
        assert "`decision:2026-11-25-inside`" in section_of((tmp_path / "decisions" / "registry.md").read_text(), MODULE_HEADING)

    def test_a_module_with_no_section_gets_one_in_the_repositorys_layout(self, tmp_path: Path) -> None:
        held_module(tmp_path, SECTIONED_REGISTRY.replace("writing", "other"))
        create_decision(tmp_path / "standard-modules" / "writing", DAY, "inside", "Inside", ["vocabulary"])
        text = (tmp_path / "decisions" / "registry.md").read_text()
        assert text.endswith(
            f"\n\n{MODULE_HEADING}\n\n`standard-modules/writing/decisions/`.\n\n"
            "| Decision | Title |\n| --- | --- |\n| `decision:2026-11-25-inside` | Inside |\n"
        )

    def test_a_modules_own_index_takes_the_row_before_the_repositorys(self, tmp_path: Path) -> None:
        module = held_module(tmp_path)
        (module / "decisions").mkdir()
        (module / "decisions" / "registry.md").write_text("# Own\n\n| Decision | Title |\n| --- | --- |\n", encoding="utf-8")
        create_decision(module, DAY, "inside", "Inside", ["vocabulary"])
        assert "2026-11-25-inside" in (module / "decisions" / "registry.md").read_text()
        assert (tmp_path / "decisions" / "registry.md").read_text() == SECTIONED_REGISTRY

    def test_another_kind_is_listed_in_its_modules_section_the_same_way(self, tmp_path: Path) -> None:
        registry = "# Principles\n\n| Principle | Title |\n| --- | --- |\n| `principle:shared` | Shared |\n"
        module = held_module(tmp_path, registry, "principles/registry.md")
        create_principle(module, "plain-words", "Plain words")
        text = (tmp_path / "principles" / "registry.md").read_text()
        assert section_of(text, MODULE_HEADING) == (
            "\n`standard-modules/writing/principles/`.\n\n| Principle | Title |\n| --- | --- |\n| `principle:plain-words` | Plain words |\n"
        )

    def test_an_index_that_cannot_take_the_row_is_refused_and_nothing_is_written(self, tmp_path: Path) -> None:
        module = held_module(tmp_path, "# Decisions\n\nNo table yet.\n")
        with pytest.raises(MalformedDocument, match=r"decisions/registry\.md"):
            create_decision(module, DAY, "inside", "Inside", ["vocabulary"])
        assert not list(module.rglob("*-inside.md"))

    def test_a_section_with_no_table_is_refused(self, tmp_path: Path) -> None:
        module = held_module(
            tmp_path, SECTIONED_REGISTRY.replace("| Decision | Title |\n| --- | --- |\n| `decision:2026-11-02-b` | B |\n", "")
        )
        with pytest.raises(MalformedDocument, match="writing"):
            create_decision(module, DAY, "inside", "Inside", ["vocabulary"])
        assert not list(module.rglob("*-inside.md"))

    def test_with_no_index_anywhere_the_repositorys_index_is_created_with_the_modules_section(self, tmp_path: Path) -> None:
        module = held_module(tmp_path, None)
        path = create_decision(module, DAY, "inside", "Inside", ["vocabulary"])
        text = (tmp_path / "decisions" / "registry.md").read_text()
        assert path.is_file() and text.startswith("---\nregistry_uuid: ") and "registry_slug: decisions\n" in text
        assert section_of(text, MODULE_HEADING) == (
            "\n`standard-modules/writing/decisions/`.\n\n| Decision | Title |\n| --- | --- |\n| `decision:2026-11-25-inside` | Inside |\n"
        )
        assert not (module / "decisions" / "registry.md").exists()

    def test_a_module_that_is_its_own_repository_gets_its_own_index(self, tmp_path: Path) -> None:
        module = held_module(tmp_path / "outer", None)
        (module / ".git").mkdir()
        create_principle(module, "plain-words", "Plain words")
        text = (module / "principles" / "registry.md").read_text()
        assert text.rstrip().endswith("| Principle | Title |\n| --- | --- |\n| `principle:plain-words` | Plain words |")
        assert "## In the" not in text and not (tmp_path / "outer" / "principles").exists()

    def test_a_repositorys_own_document_goes_to_its_table_before_the_modules_sections(self, tmp_path: Path) -> None:
        held_module(tmp_path)
        create_decision(tmp_path, DAY, "outside", "Outside", ["vocabulary"])
        text = (tmp_path / "decisions" / "registry.md").read_text()
        assert "| `decision:2026-11-01-a` | A |\n| `decision:2026-11-25-outside` | Outside |\n\n" + MODULE_HEADING in text
        assert text.count("2026-11-25-outside") == 1

    def test_an_index_above_the_repository_is_never_written(self, tmp_path: Path) -> None:
        (tmp_path / "decisions").mkdir()
        (tmp_path / "decisions" / "registry.md").write_text(SECTIONED_REGISTRY, encoding="utf-8")
        module = held_module(tmp_path / "repository", None)
        create_decision(module, DAY, "inside", "Inside", ["vocabulary"])
        assert (tmp_path / "decisions" / "registry.md").read_text() == SECTIONED_REGISTRY


def governed_module(root: Path) -> Path:
    """The `writing` module held by the engine at `root`, whose documents lint governs."""
    config = root / ".engine-lint.yaml"
    config.write_text(config.read_text(encoding="utf-8").replace("governed_dirs:\n", "governed_dirs:\n  - standard-modules\n", 1))
    return held_module(root, None)


def index_findings(root: Path) -> list[tuple[str, str, str]]:
    return [
        (finding.check_id, finding.path, finding.message)
        for finding in lint(root)
        if finding.check_id in {"REGISTRY_SYNC", "DOCUMENT_INDEXED"}
    ]


class TestModuleIndexLint:
    """Lint reads the module-section layout: a module's documents listed in its section of the repository's index, or in the
    module's own index, are listed; one no index lists is reported."""

    def test_a_modules_rows_in_its_section_of_a_configured_index_are_in_step(self, engine_repository: Path) -> None:
        module = governed_module(engine_repository)
        create_decision(module, DAY, "inside", "Inside", ["vocabulary"])
        assert "## In the `writing` Module" in (engine_repository / "decisions" / "registry.md").read_text()
        assert index_findings(engine_repository) == []

    def test_a_modules_document_missing_from_a_configured_index_is_registry_sync(self, engine_repository: Path) -> None:
        module = governed_module(engine_repository)
        create_decision(module, DAY, "inside", "Inside", ["vocabulary"])
        index = engine_repository / "decisions" / "registry.md"
        index.write_text(index.read_text().replace("| `decision:2026-11-25-inside` | Inside |\n", ""))
        assert index_findings(engine_repository) == [("REGISTRY_SYNC", "decisions/registry.md", "not listed: decision:2026-11-25-inside")]

    def test_a_document_its_modules_own_index_lists_is_listed(self, engine_repository: Path) -> None:
        module = governed_module(engine_repository)
        (module / "principles").mkdir()
        (module / "principles" / "registry.md").write_text("# Own\n\n| Principle | Title |\n| --- | --- |\n", encoding="utf-8")
        create_principle(module, "plain-words", "Plain words")
        assert index_findings(engine_repository) == []
        own = module / "principles" / "registry.md"
        own.write_text(own.read_text().replace("| `principle:plain-words` | Plain words |\n", ""))
        assert index_findings(engine_repository) == [
            (
                "DOCUMENT_INDEXED",
                "standard-modules/writing/principles/plain-words.md",
                "no index lists principle:plain-words; its row belongs in `standard-modules/writing/principles/registry.md`",
            )
        ]

    def test_a_document_whose_index_is_missing_is_reported(self, engine_repository: Path) -> None:
        module = governed_module(engine_repository)
        create_principle(module, "plain-words", "Plain words")
        assert index_findings(engine_repository) == []
        (engine_repository / "principles" / "registry.md").unlink()
        assert index_findings(engine_repository) == [
            (
                "DOCUMENT_INDEXED",
                "standard-modules/writing/principles/plain-words.md",
                "no index lists principle:plain-words; its row belongs in `principles/registry.md`, which is missing",
            )
        ]

    def test_a_created_index_is_an_index_not_a_standard(self, engine_repository: Path) -> None:
        create_principle(engine_repository, "plain-words", "Plain words")
        assert not [finding for finding in lint(engine_repository) if finding.path == "principles/registry.md"]


class TestIndexesFromKindDeclarations:
    """The index registries are the indexed kinds' own, from their declarations; the lint configuration names none."""

    def test_each_indexed_kind_names_its_index_and_no_other_kind_has_one(self) -> None:
        indexes = kernel_kinds().index_registries
        assert indexes["decisions/registry.md"] == "decision" and indexes["principles/registry.md"] == "principle"
        assert set(indexes.values()) == {kind.name for kind in kernel_kinds().kinds if kind.indexed}

    def test_an_index_held_at_the_root_is_kept_in_step_with_no_configuration(self, engine_repository: Path) -> None:
        create_principle(engine_repository, "plain-words", "Plain words")
        assert index_findings(engine_repository) == []
        index = engine_repository / "principles" / "registry.md"
        index.write_text(index.read_text() + "| `principle:gone` | Gone |\n")
        assert [(check, path) for check, path, _ in index_findings(engine_repository)] == [("REGISTRY_SYNC", "principles/registry.md")]

    def test_a_missing_root_index_leaves_its_documents_to_document_indexed(self, engine_repository: Path) -> None:
        create_principle(engine_repository, "plain-words", "Plain words")
        (engine_repository / "principles" / "registry.md").unlink()
        assert index_findings(engine_repository) == [
            (
                "DOCUMENT_INDEXED",
                "principles/plain-words.md",
                "no index lists principle:plain-words; its row belongs in `principles/registry.md`, which is missing",
            )
        ]


class TestMissingIndexes:
    """No document of an indexed kind is left unlisted: where its index is missing, engine-document creates it with the row."""

    def test_a_missing_index_the_scaffold_writes_is_created_from_the_scaffolds_template(self, tmp_path: Path) -> None:
        create_decision(tmp_path, DAY, "first", "First", ["vocabulary"])
        text = (tmp_path / "decisions" / "registry.md").read_text()
        assert 'title: "Decision Registry"\n' in text and "registry_slug: decisions\n" in text
        assert text.endswith("| Decision | Title |\n| --- | --- |\n| `decision:2026-11-25-first` | First |\n")

    @pytest.mark.parametrize(
        ("make", "index", "heading"),
        [
            (lambda root: create_principle(root, "plain-words", "Plain words"), "principles/registry.md", "Principle"),
            (lambda root: create_guideline(root, "plain-words", "Plain words"), "guidelines/registry.md", "Guideline"),
        ],
    )
    def test_each_indexed_kind_gets_its_own_index(self, tmp_path: Path, make: Callable[[Path], Path], index: str, heading: str) -> None:
        make(tmp_path)
        text = (tmp_path / index).read_text()
        assert f"| {heading} | Title |\n| --- | --- |\n" in text and "Plain words |\n" in text

    def test_a_kind_the_scaffold_has_no_index_for_gets_the_kernels_index_template(
        self, tmp_path: Path, document_minter: Callable[[], str]
    ) -> None:
        create_principle(tmp_path, "plain-words", "Plain words", mint=document_minter)
        text = (tmp_path / "principles" / "registry.md").read_text()
        assert text.startswith("---\nregistry_uuid: ") and "registry_slug: principles\n" in text
        assert 'title: "Principle Registry"\n' in text and "\n# Principle Registry\n" in text and "#  " not in text
        assert "`engine-document new principle`" in text and "Template guidance" not in text
        assert text.endswith("| Principle | Title |\n| --- | --- |\n| `principle:plain-words` | Plain words |\n")

    def test_the_created_index_lints_clean(self, engine_repository: Path) -> None:
        index = engine_repository / "decisions" / "registry.md"
        index.unlink()
        decision(engine_repository)
        assert index.is_file() and lint_clean(engine_repository)

    def test_a_kind_that_is_not_indexed_gets_no_index(self, engine_repository: Path) -> None:
        backlog_item(engine_repository)
        assert not (engine_repository / "backlog" / "registry.md").exists()

    def test_an_existing_index_is_never_replaced(self, tmp_path: Path) -> None:
        (tmp_path / "principles").mkdir()
        (tmp_path / "principles" / "registry.md").write_text("# Mine\n\n| P | T |\n| --- | --- |\n", encoding="utf-8")
        create_principle(tmp_path, "plain-words", "Plain words")
        assert (
            tmp_path / "principles" / "registry.md"
        ).read_text() == "# Mine\n\n| P | T |\n| --- | --- |\n| `principle:plain-words` | Plain words |\n"


class TestAppendIndexRow:
    def test_the_row_closes_the_last_table_before_the_first_modules_section(self) -> None:
        text = append_index_row(SECTIONED_REGISTRY, "| `decision:x` | X |")
        assert "| `decision:2026-11-01-a` | A |\n| `decision:x` | X |\n\n" + MODULE_HEADING in text
        assert text.count("decision:x") == 1

    def test_a_registry_with_only_module_sections_is_refused(self) -> None:
        only_sections = f"# R\n\n{MODULE_HEADING}\n\n`m/`.\n\n| Decision | Title |\n| --- | --- |\n"
        with pytest.raises(MalformedDocument, match="repository's own documents"):
            append_index_row(only_sections, "| `decision:x` | X |")

    def test_another_heading_does_not_end_the_repositorys_tables(self) -> None:
        text = append_index_row("# R\n\n## Notes\n\n| D | T |\n| --- | --- |\n| `d:a` | A |\n", "| `d:b` | B |")
        assert text.endswith("| `d:a` | A |\n| `d:b` | B |\n")


class TestAppendModuleIndexRow:
    LOCATION = "`standard-modules/writing/decisions/`."

    def test_the_row_closes_the_modules_table_before_the_next_section(self) -> None:
        text = append_module_index_row(SECTIONED_REGISTRY, MODULE_HEADING, self.LOCATION, "| `decision:x` | X |")
        assert "| `decision:2026-11-02-b` | B |\n| `decision:x` | X |\n\n## In the `naming` Module" in text

    def test_parameters_choose_the_section(self) -> None:
        heading = "## In the `naming` Module"
        text = append_module_index_row(SECTIONED_REGISTRY, heading, "`standard-modules/naming/decisions/`.", "| `decision:x` | X |")
        assert text.endswith("| `decision:2026-11-03-c` | C |\n| `decision:x` | X |\n")

    def test_a_missing_section_is_added_with_the_first_tables_header(self) -> None:
        table = "| Kind | Name |\n| :-- | :-- |\n"
        text = append_module_index_row(f"# R\n\n{table}| `k:a` | a |\n", MODULE_HEADING, self.LOCATION, "| `k:b` | b |")
        assert text == f"# R\n\n{table}| `k:a` | a |\n\n{MODULE_HEADING}\n\n{self.LOCATION}\n\n{table}| `k:b` | b |\n"

    def test_a_registry_with_no_table_is_refused(self) -> None:
        with pytest.raises(MalformedDocument):
            append_module_index_row("# R\n", MODULE_HEADING, self.LOCATION, "| `k:b` | b |")
