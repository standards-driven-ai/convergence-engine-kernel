"""How a relationship field is named, and how a document cites another without changing it
(pattern:relationship-field-names; decision:2026-12-15-a-document-cites-another-in-a-field-named-for-its-kind)."""

from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.declarations import check_declaration, relationship_field_name_problems
from convergence_engine_kernel.document_kinds import kernel_declared_kinds
from convergence_engine_kernel.lint.findings import CHECK_IDS
from convergence_engine_kernel.lint.module_checks import _declaration_findings
from convergence_engine_kernel.migrations.cli import main as migrate_main
from convergence_engine_kernel.relationship_fields import (
    IRREGULAR_PLURALS,
    cites_field,
    english_plural,
    kept_relationship_field_names,
    kind_plural,
    relationship_field_name_problem,
)
from tests.test_declarations import with_field
from tests.test_engine_kinds import declare, findings, govern, posture_kind, write_posture
from tests.test_lint import BACKLOG_HEADER, check_backlog

CITES_DECISIONS = {"type": "references", "reference_kinds": ["decision"]}


class TestKindPlural:
    @pytest.mark.parametrize(
        ("kind_name", "plural"),
        [
            ("decision", "decisions"),
            ("backlog_item", "backlog_items"),
            ("registry", "registries"),
            ("day", "days"),
            ("box", "boxes"),
            ("branch", "branches"),
            ("wish", "wishes"),
            ("status", "statuses"),
            ("brief", "briefs"),
        ],
    )
    def test_the_last_word_takes_the_regular_plural(self, kind_name: str, plural: str) -> None:
        assert kind_plural(kind_name) == plural

    @pytest.mark.parametrize(
        ("kind_name", "plural"),
        [
            ("acceptance_criterion", "acceptance_criteria"),
            ("risk_analysis", "risk_analyses"),
            ("hypothesis", "hypotheses"),
            ("data_matrix", "data_matrices"),
            ("leaf", "leaves"),
            ("life", "lives"),
            ("person", "people"),
            ("child", "children"),
            ("hero", "heroes"),
            ("series", "series"),
            ("quiz", "quizzes"),
            ("datum", "data"),
            ("cactus", "cacti"),
        ],
    )
    def test_the_last_word_takes_its_irregular_plural(self, kind_name: str, plural: str) -> None:
        assert kind_plural(kind_name) == plural

    def test_the_irregular_forms_are_read_before_the_rules(self) -> None:
        assert all(english_plural(word) == plural for word, plural in IRREGULAR_PLURALS.items())
        assert english_plural("analysis") != "analysises" and english_plural("criterion") != "criterions"

    def test_every_kernel_kind_has_the_plural_its_cites_fields_use(self) -> None:
        names = {kind["name"] for kind in kernel_declared_kinds()}
        expected = {name: name + "s" for name in names} | {"registry": "registries", "use_case": "use_cases"}
        assert {name: kind_plural(name) for name in names} == {name: expected[name] for name in names}
        declared = {field for kind in kernel_declared_kinds() for field in kind["fields"] if field.startswith("cites_")}
        assert declared <= {cites_field(name) for name in names}

    def test_a_declared_plural_overrides_the_derived_one(self) -> None:
        assert kind_plural("octopus", {"octopus": "octopodes"}) == "octopodes"
        assert kind_plural("octopus", {}) == "octopuses"
        assert cites_field("octopus", {"octopus": "octopodes"}) == "cites_octopodes"

    def test_a_declared_plural_is_read_by_the_naming_check_and_checked_for_form(self) -> None:
        kind = {**with_field("cites_rulings_made", {"type": "references", "reference_kinds": ["ruling"]}), "plural": "rulings_made"}
        assert relationship_field_name_problems({"kinds": [kind]}) == []
        assert relationship_field_name_problems({"kinds": [{**kind, "plural": "rulings"}]}) != []
        assert check_declaration({"kinds": [kind]}) == []
        assert [problem.message for problem in check_declaration({"kinds": [{**kind, "plural": "Rulings!"}]})] == [
            "kind ruling: plural is the kind name in the plural, lowercase words joined by underscores"
        ]

    def test_a_document_cites_a_kind_in_the_field_named_for_its_plural(self) -> None:
        assert cites_field("registry") == "cites_registries"
        assert cites_field("backlog_item") == "cites_backlog_items"


class TestFieldName:
    @pytest.mark.parametrize(
        ("name", "field_type", "kinds"),
        [
            ("cites_decisions", "references", ("decision",)),
            ("serves_screens", "references", ("screen",)),
            ("realizes_use_cases", "references", ("use_case",)),
            ("reads_item_schemas", "references", ("item_schema",)),
            ("answers_question", "reference", ("question",)),
            ("cites_registries", "references", ("registry",)),
        ],
    )
    def test_a_verb_phrase_and_the_kind_it_points_to_passes(self, name: str, field_type: str, kinds: tuple[str, ...]) -> None:
        assert relationship_field_name_problem(name, field_type, kinds) is None

    @pytest.mark.parametrize("name", sorted(kept_relationship_field_names()))
    def test_a_name_that_predates_the_form_is_kept(self, name: str) -> None:
        assert relationship_field_name_problem(name, "references", ()) is None

    @pytest.mark.parametrize(
        ("name", "field_type", "kinds", "says"),
        [
            ("related_records", "references", (), "names the one kind"),
            ("links", "references", ("decision",), "verb phrase and `decisions`"),
            ("decisions", "references", ("decision",), "verb phrase and `decisions`"),
            ("cites_decision", "references", ("decision",), "verb phrase and `decisions`"),
            ("cites_records", "references", ("decision",), "verb phrase and `decisions`"),
            ("cites_decisions", "reference", ("decision",), "verb phrase and `decision`"),
            ("cites_registrys", "references", ("registry",), "`registries`"),
            ("cites_decisions_or_changes", "references", ("decision", "change"), "names the one kind"),
            ("Cites_Decisions", "references", ("decision",), "verb phrase"),
        ],
    )
    def test_any_other_reference_field_name_is_refused(self, name: str, field_type: str, kinds: tuple[str, ...], says: str) -> None:
        problem = relationship_field_name_problem(name, field_type, kinds)
        assert problem is not None and says in problem and "pattern:relationship-field-names" in problem

    @pytest.mark.parametrize("field_type", ["paths", "text", "uuid", "structure"])
    def test_a_field_that_is_no_reference_is_not_checked(self, field_type: str) -> None:
        assert relationship_field_name_problem("related_records", field_type, ()) is None


class TestDeclarations:
    def test_each_misnamed_field_is_named_with_its_kind(self) -> None:
        raw = {"kinds": [with_field("related_records", {"type": "references"}), with_field("cites_decisions", CITES_DECISIONS)]}
        found = relationship_field_name_problems(raw)
        assert len(found) == 1 and found[0].startswith("kind ruling, field related_records:")

    def test_the_kernels_kinds_follow_the_form(self) -> None:
        assert relationship_field_name_problems({"kinds": kernel_declared_kinds()}) == []

    def test_every_kept_name_is_one_the_kernel_declares(self) -> None:
        declared = {name for kind in kernel_declared_kinds() for name in kind["fields"]}
        assert declared >= kept_relationship_field_names()

    def test_no_kernel_kind_declares_related_records(self) -> None:
        assert all("related_records" not in kind["fields"] for kind in kernel_declared_kinds())

    def test_the_check_is_registered(self) -> None:
        assert "RELATIONSHIP_FIELD_NAME" in CHECK_IDS and "STANDARD_DECISION_FIELD" not in CHECK_IDS

    def test_a_misnamed_field_does_not_stop_the_declaration_being_read(self) -> None:
        assert check_declaration({"kinds": [with_field("related_records", {"type": "references"})]}) == []

    def test_a_required_any_of_group_names_declared_fields(self) -> None:
        kind = with_field("cites_decisions", CITES_DECISIONS)
        assert check_declaration({"kinds": [{**kind, "required_any_of": [["cites_decisions", "ruled_on"]]}]}) == []
        groups_tried: tuple[object, ...] = ([["cites_decisions", "cites_changes"]], [], "cites_decisions", [[]])
        for groups in groups_tried:
            found = check_declaration({"kinds": [{**kind, "required_any_of": groups}]})
            assert [problem.message for problem in found] == (
                [] if groups == [] else ["kind ruling: required_any_of lists groups of declared field names"]
            )


class TestInARepository:
    def test_an_engine_declaration_with_a_generic_field_is_reported_and_migrated(self, engine_repository: Path) -> None:
        declare(engine_repository, posture_kind(fields={**posture_kind()["fields"], "related_records": {"type": "references"}}))
        template = engine_repository / "templates/posture.template.md"
        template.write_text(template.read_text().replace("document_schema_version", "record_schema_version"))  # an older template
        govern(engine_repository, "postures")
        write_posture(engine_repository)
        found = sorted((finding.check_id, finding.path) for finding in findings(engine_repository))
        assert found == [
            ("KIND_TEMPLATE", "document-kinds.yaml"),  # the template's version key, before its rename
            ("KIND_TEMPLATE", "document-kinds.yaml"),
            ("RELATIONSHIP_FIELD_NAME", "document-kinds.yaml"),
            ("SHAPE_CURRENT", "document-kinds.yaml"),
            ("SHAPE_CURRENT", "templates/posture.template.md"),
        ]
        assert migrate_main([str(engine_repository)]) == 0
        assert findings(engine_repository) == []
        assert "related_records" not in (engine_repository / "document-kinds.yaml").read_text()

    def test_an_engine_declaration_with_a_typed_field_passes(self, engine_repository: Path) -> None:
        declare(engine_repository, posture_kind(fields={**posture_kind()["fields"], "cites_decisions": CITES_DECISIONS}))
        govern(engine_repository, "postures")
        write_posture(engine_repository)
        assert findings(engine_repository) == []

    @pytest.mark.parametrize(
        ("field", "spec", "expected"), [("related_records", {"type": "references"}, 1), ("cites_decisions", CITES_DECISIONS, 0)]
    )
    def test_a_standard_modules_declaration_is_checked(self, field: str, spec: dict[str, Any], expected: int) -> None:
        kind = with_field(field, spec)
        files = {
            "m/document-kinds.yaml": yaml.safe_dump({"kinds": [kind]}, sort_keys=False),
            "m/templates/ruling.template.md": (
                "---\nruling_uuid: $u\nruling_slug: $s\ntitle: $t\ndocument_schema_version: 1\nruled_on: $d\n"
                f"# concerns: [<…>]\n# {field}: [<…>]\n---\n\n# $title\n\n## Ruling\n\n{{…}}\n"
            ),
        }
        found = _declaration_findings("m", "m/document-kinds.yaml", files.__getitem__, files.__contains__, kernel_declared_kinds())
        assert [finding.check_id for finding in found] == ["RELATIONSHIP_FIELD_NAME"] * expected


class TestBacklogCites:
    def test_a_backlog_item_citing_one_kind_passes(self) -> None:
        assert check_backlog(BACKLOG_HEADER) == []

    def test_a_backlog_item_citing_nothing_is_refused(self) -> None:
        bare = "".join(line + "\n" for line in BACKLOG_HEADER.splitlines() if not line.startswith("cites_"))
        assert check_backlog(bare) == ["FIELDS_ALLOWED"]

    def test_a_backlog_item_may_cite_several_kinds(self) -> None:
        guideline = (
            "cites_guidelines: [{document_kind: guideline, document_uuid: 00000000-0000-4000-8000-000000000005, document_title: G}]\n"
        )
        assert check_backlog(BACKLOG_HEADER + guideline) == []
