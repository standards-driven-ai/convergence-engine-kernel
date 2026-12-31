"""The pattern kind and the standard every document kind meets: a Markdown kind names a template that matches it, a
specialized kind carries sections and its admitting Decision and standard, a home may name a directory after a field,
pattern types are one vocabulary that standard modules and engines extend, and the standard-form check asks one question of
each changed guideline and pattern."""

from pathlib import Path, PurePosixPath
from typing import Any

import pytest

from convergence_engine_kernel.declarations import check_declaration, declared_template_problems, template_problems
from convergence_engine_kernel.document_kinds import DECLARATION_FILE, home_path, kernel_kinds, read_declaration
from convergence_engine_kernel.documents.create import create_pattern
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.kernel_data import read_vocabulary
from convergence_engine_kernel.review.diff import FileChange
from convergence_engine_kernel.review.hybrid.guardrails import GuardrailContext, kernel_hybrid_guardrails
from convergence_engine_kernel.review.hybrid.standard_form import GUIDELINE_QUESTION, PATTERN_QUESTION, StandardFormGuardrail
from convergence_engine_kernel.review.selection import ChangedFile, ChangeSet
from convergence_engine_kernel.vocabulary_extensions import VocabularyAddition, merged_vocabulary
from tests.conftest import check_ids, fixed_uuid, lint

KERNEL_ROOT = Path(__file__).resolve().parents[1]


def a_kind(**changes: Any) -> dict[str, Any]:
    kind: dict[str, Any] = {
        "name": "schema_note",
        "cited_as": "schema-note",
        "document_schema_version": 1,
        "identity_class": "standing",
        "is_record": False,
        "record_reason": "A living standard that is kept current, not an account written at the time.",
        "shape": "living",
        "storage": "markdown",
        "repository": "engine",
        "homes": ["schema-notes/{slug}.md"],
        "slug_form": "words",
        "template": "templates/schema-note.template.md",
        "fields": {
            "schema_note_uuid": {"type": "uuid", "required": True},
            "schema_note_slug": {"type": "slug", "required": True},
            "title": {"type": "text", "required": True},
            "standing": {"type": "vocabulary", "vocabulary": "standings", "required": True},
            "cites_decisions": {"type": "references", "reference_kinds": ["decision"]},
        },
        "sections": ["Store", "Items"],
        "optional_sections": ["Open Questions"],
        "signed_by": None,
        "governed_by": ["decision:2026-12-08-schema-notes-are-a-kind", "guideline:schema-notes"],
    }
    kind.update(changes)
    return kind


GOOD_TEMPLATE = """---
schema_note_uuid: $schema_note_uuid
schema_note_slug: $schema_note_slug
title: $title_yaml
document_schema_version: 1
standing: draft
# Template guidance, never copied into a document.
# cites_decisions: [{document_kind: decision, document_uuid: <…>, document_title: "<…>"}]
---

# $title

## Store

{The store.}

## Items

{The items.}

## Open Questions

{Optional.}
"""


def problem_messages(kind: dict[str, Any], specialized: bool = True) -> list[str]:
    return [problem.message for problem in check_declaration({"kinds": [kind]}, specialized=specialized)]


class TestTheTemplateKey:
    def test_a_markdown_kind_without_a_template_is_refused(self) -> None:
        kind = a_kind()
        del kind["template"]
        assert any("names its template" in message for message in problem_messages(kind, specialized=False))

    def test_a_template_outside_the_declaring_root_or_not_markdown_is_refused(self) -> None:
        assert any("inside the declaring" in message for message in problem_messages(a_kind(template="../elsewhere.md")))
        assert any("Markdown file" in message for message in problem_messages(a_kind(template="templates/note.yaml")))

    def test_a_yaml_kind_needs_no_template_but_only_the_kernel_may_declare_one(self) -> None:
        kind = a_kind(storage="yaml", homes=["schema-notes/{slug}.yaml"], sections=[], optional_sections=[])
        del kind["template"]
        assert problem_messages(kind, specialized=False) == []
        assert problem_messages(kind) == [
            "kind schema_note: a kind a standard module or an engine declares is stored as Markdown; no tool reads its YAML documents"
        ]

    def test_a_well_formed_kind_passes(self) -> None:
        assert problem_messages(a_kind()) == []


class TestTheSpecializedKindStandard:
    def test_a_specialized_markdown_kind_without_sections_is_refused(self) -> None:
        kind = a_kind(sections=[], optional_sections=[])
        assert any("names its sections" in message for message in problem_messages(kind))
        assert problem_messages(kind, specialized=False) == []

    @pytest.mark.parametrize(
        "governed_by",
        [[], ["decision:2026-12-08-schema-notes-are-a-kind"], ["guideline:schema-notes"]],
        ids=["none", "decision", "standard"],
    )
    def test_a_specialized_kind_names_its_decision_and_its_standard(self, governed_by: list[str]) -> None:
        messages = problem_messages(a_kind(governed_by=governed_by))
        assert any("the Decision that admitted it and the standard" in message for message in messages)

    def test_the_kernel_declaration_meets_the_rules_it_holds_itself_to(self) -> None:
        raw = read_declaration((KERNEL_ROOT / DECLARATION_FILE).read_text(encoding="utf-8"), DECLARATION_FILE)
        assert check_declaration(raw) == []

        def read(path: str) -> str | None:
            file = KERNEL_ROOT / path
            return file.read_text(encoding="utf-8") if file.is_file() else None

        assert declared_template_problems(raw, read) == []


class TestTemplateProblems:
    def test_a_matching_template_has_none(self) -> None:
        assert template_problems(a_kind(), GOOD_TEMPLATE) == []

    def test_a_missing_required_field_is_named(self) -> None:
        text = GOOD_TEMPLATE.replace("standing: draft\n", "")
        assert template_problems(a_kind(), text) == ["the template's front matter lacks the required fields standing"]

    def test_an_undeclared_field_or_guidance_field_is_named(self) -> None:
        text = GOOD_TEMPLATE.replace("standing: draft\n", "standing: draft\nowner: someone\n# audience: who\n")
        (problem,) = template_problems(a_kind(), text)
        assert "owner" in problem and "audience" in problem

    def test_a_line_placeholder_before_a_key_still_keys_it(self) -> None:
        text = GOOD_TEMPLATE.replace("standing: draft\n", "${standing_line}standing: draft\n")
        assert template_problems(a_kind(), text) == []

    @pytest.mark.parametrize(
        "body",
        ["## Items\n\n## Store\n", "## Store\n", "## Store\n\n## Items\n\n## Extra\n"],
        ids=["out-of-order", "missing", "undeclared"],
    )
    def test_headings_that_are_not_the_sections_are_named(self, body: str) -> None:
        text = GOOD_TEMPLATE[: GOOD_TEMPLATE.index("## Store")] + body
        (problem,) = template_problems(a_kind(), text)
        assert "headings" in problem

    def test_a_kind_without_sections_leaves_headings_free(self) -> None:
        text = GOOD_TEMPLATE.replace("## Store", "## Anything")
        assert template_problems(a_kind(sections=[], optional_sections=[]), text) == []

    def test_a_template_without_front_matter_is_named(self) -> None:
        assert template_problems(a_kind(), "# Title\n") == ["the template opens with front matter between `---` lines"]

    def test_a_declared_template_that_does_not_exist_is_named(self) -> None:
        (problem,) = declared_template_problems({"kinds": [a_kind()]}, lambda path: None)
        assert "does not exist" in problem


class TestHomesNamedAfterAField:
    def test_the_field_must_be_a_required_slug_or_vocabulary_field(self) -> None:
        kind = a_kind(homes=["schema-notes/{store_kind}/{slug}.md"])
        kind["fields"] = {**kind["fields"], "store_kind": {"type": "text"}}
        assert any("store_kind" in message for message in problem_messages(kind))
        kind["fields"]["store_kind"] = {"type": "vocabulary", "vocabulary": "standings", "required": True}
        assert problem_messages(kind) == []

    def test_a_pattern_is_located_with_the_directory_its_type_names(self) -> None:
        located = kernel_kinds().locate(PurePosixPath("patterns/data-shape/engine-message.md"))
        assert located is not None and located.kind.name == "pattern"
        assert located.home_fields == (("pattern_type", "data-shape"),)
        assert kernel_kinds().locate(PurePosixPath("patterns/engine-message.md")) is None

    def test_the_path_of_a_home_needs_its_field_value(self) -> None:
        home = kernel_kinds()["pattern"].homes[0]
        assert home_path(home, "x", field_values={"pattern_type": "interface"}) == "patterns/interface/x.md"
        with pytest.raises(ValueError, match="pattern_type"):
            home_path(home, "x")


class TestPatternDocuments:
    def test_a_pattern_is_created_under_its_type_and_listed(self, engine_repository: Path) -> None:
        index = engine_repository / "patterns" / "registry.md"
        index.parent.mkdir()
        index.write_text(
            f'---\nregistry_uuid: {fixed_uuid(801, 4)}\nregistry_slug: patterns\ntitle: "Pattern Registry"\ndocument_schema_version: 2\nstanding: active\n---\n\n'  # noqa: E501
            "# Pattern Registry\n\nThe patterns.\n\n| Pattern | Title |\n| --- | --- |\n"
        )
        path = create_pattern(engine_repository, "event-name", "An Event's Name", "naming-format", read_vocabulary("pattern-types"))
        assert path == engine_repository / "patterns" / "naming-format" / "event-name.md"
        text = path.read_text(encoding="utf-8")
        assert "pattern_type: naming-format\n" in text and "## Conformance Question" in text
        assert "`pattern:event-name`" in index.read_text(encoding="utf-8")

    def test_an_unknown_pattern_type_is_refused(self, engine_repository: Path) -> None:
        with pytest.raises(InvalidArgument, match="pattern-types"):
            create_pattern(engine_repository, "event-name", "An Event's Name", "event-schema", read_vocabulary("pattern-types"))

    def test_a_pattern_in_another_types_directory_is_reported(self, engine_repository: Path) -> None:
        config = engine_repository / ".engine-lint.yaml"
        config.write_text(config.read_text(encoding="utf-8").replace("governed_dirs:\n", "governed_dirs:\n  - patterns\n", 1))
        path = create_pattern(engine_repository, "event-name", "An Event's Name", "naming-format", read_vocabulary("pattern-types"))
        moved = engine_repository / "patterns" / "interface" / "event-name.md"
        moved.parent.mkdir()
        path.rename(moved)
        assert "HOME_FIELD" in check_ids(lint(engine_repository))


class TestPatternTypes:
    def test_sources_merge_and_a_value_declared_twice_is_reported_against_the_second(self) -> None:
        values, repeated = merged_vocabulary(
            "pattern-types",
            [
                VocabularyAddition("the kernel", frozenset({"data-shape"})),
                VocabularyAddition("standard module http", frozenset({"http-response", "data-shape"})),
            ],
        )
        assert values == {"data-shape", "http-response"}
        assert [problem.label for problem in repeated] == ["standard module http"]
        assert "data-shape" in repeated[0].message

    def test_the_kernel_lists_the_question_set_and_the_repeatable_procedure(self) -> None:
        assert {"question-set", "repeatable-procedure"} <= read_vocabulary("pattern-types")

    def test_an_engine_adds_its_own_types(self, engine_repository: Path) -> None:
        registry = engine_repository / "registries" / "pattern-types.md"
        registry.write_text(
            f'---\nregistry_uuid: {fixed_uuid(802, 4)}\nregistry_slug: pattern-types\ntitle: "Pattern Types"\ndocument_schema_version: 2\nstanding: active\n---\n\n'  # noqa: E501
            "# Pattern Types\n\nThe engine's own (`decision:2026-11-25-discipline-module-and-engine`).\n\n"
            "| Value | Meaning |\n| --- | --- |\n| `item-schema` | A store's item |\n| `data-shape` | Again |\n"
        )
        found = lint(engine_repository)
        assert "VOCABULARY_EXTENSION" in check_ids(found)


def changed(path: str, after: str | None = "text") -> ChangedFile:
    return ChangedFile(FileChange(path, None, "modified", ((1, "new"),), ((1, "old"),)), "before", after)


class TestStandardFormCheck:
    def test_it_is_a_kernel_hybrid_check(self) -> None:
        assert isinstance(kernel_hybrid_guardrails()["standard-form"], StandardFormGuardrail)

    def test_each_changed_guideline_and_pattern_gets_its_own_question_and_nothing_else_is_asked(self) -> None:
        paths = (
            "guidelines/writing-records.md",
            "patterns/data-shape/engine-message.md",
            "standard-modules/http/patterns/data-shape/response.md",
            "decisions/2026/12/2026-12-08-x.md",
            "README.md",
        )
        files = (*[changed(path) for path in paths], changed("guidelines/gone.md", after=None))
        change_set = ChangeSet("main", "a" * 40, "WORKTREE", files, ())
        out = StandardFormGuardrail().plan(change_set, GuardrailContext(frozenset([*paths, "guidelines/gone.md"])))
        asked = {subject.state["file"]: subject.probes[0].question for subject in out.subjects}
        assert asked == {
            "guidelines/writing-records.md": GUIDELINE_QUESTION,
            "patterns/data-shape/engine-message.md": PATTERN_QUESTION,
            "standard-modules/http/patterns/data-shape/response.md": PATTERN_QUESTION,
        }

    def test_only_paths_on_the_guardrails_surfaces_are_asked(self) -> None:
        change_set = ChangeSet("main", "a" * 40, "WORKTREE", (changed("guidelines/writing-records.md"),), ())
        assert StandardFormGuardrail().plan(change_set, GuardrailContext(frozenset())).subjects == []
