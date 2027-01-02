"""Principles defined once, tensions between them, and the Decisions that name what grounds them: the kinds, the
creators, and each lint rule with its negative."""

import datetime
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import ClassVar

import pytest

from convergence_engine_kernel.declarations import check_declaration
from convergence_engine_kernel.document_kinds import kernel_kinds
from convergence_engine_kernel.documents.create import create_decision, create_guideline, create_principle, create_tension
from convergence_engine_kernel.errors import InvalidArgument, MalformedDocument
from convergence_engine_kernel.lint.checks import DocumentReference, DocumentSummary
from convergence_engine_kernel.lint.cli import main as lint_main
from convergence_engine_kernel.lint.config import config_from_mapping
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.lint.principle_checks import (
    HeldModule,
    check_principle_placement,
    check_principles_stand_alone,
    check_tension_requirements,
)
from tests.conftest import lint

TODAY = datetime.date(2026, 12, 8)


def reference(kind: str, uuid: str, title: str) -> str:
    return f'{{document_kind: {kind}, document_uuid: {uuid}, document_title: "{title}"}}'


def uuid_of(path: Path, kind: str) -> str:
    line = next(line for line in path.read_text(encoding="utf-8").splitlines() if line.startswith(f"{kind}_uuid:"))
    return line.split(":", 1)[1].strip()


def add_fields(path: Path, *lines: str) -> None:
    """Insert front-matter lines before the closing `---`."""
    text = path.read_text(encoding="utf-8")
    head, _, body = text.partition("\n---\n")
    path.write_text(head + "\n" + "\n".join(lines) + "\n---\n" + body, encoding="utf-8")


def found(root: Path, *check_ids: str) -> list[Finding]:
    return [finding for finding in lint(root, notices=True) if finding.check_id in check_ids]


@pytest.fixture
def principled(engine_repository: Path, document_minter: Callable[[], str]) -> dict[str, Path]:
    root = engine_repository
    return {
        "loud": create_principle(root, "fail-loud", "Fail loud, never lose work silently", mint=document_minter),
        "available": create_principle(root, "stay-available", "Stay available", mint=document_minter),
        "decision": create_decision(root, TODAY, "rest-on-principles", "Rest on principles", ["vocabulary"], mint=document_minter),
    }


class TestTheKinds:
    def test_principle_and_tension_are_kernel_kinds(self) -> None:
        kinds = kernel_kinds()
        assert kinds["principle"].sections == ("Statement", "Reason")
        assert kinds["tension"].homes == ("tensions/{slug}.md",)
        principles = next(field for field in kinds["decision"].fields if field.name == "principles")
        assert principles.reference_kinds == ("principle",)

    def test_created_documents_lint_clean(self, engine_repository: Path, principled: dict[str, Path]) -> None:
        assert found(engine_repository, "FRONT_MATTER", "FIELDS_ALLOWED", "FIELD_VALUE", "SECTIONS", "TEMPLATE_GUIDANCE") == []

    def test_a_tension_names_two_principles(
        self, engine_repository: Path, principled: dict[str, Path], document_minter: Callable[[], str]
    ) -> None:
        loud, available = uuid_of(principled["loud"], "principle"), uuid_of(principled["available"], "principle")
        path = create_tension(engine_repository, "loud-or-available", "Loud or available", [loud, available], mint=document_minter)
        assert path.name == "loud-or-available.md"
        assert found(engine_repository, "TENSION_PAIR", "REFERENCE_OBJECT", "REFERENCE_RESOLVES") == []

    def test_a_tension_needs_two_different_principles(self, engine_repository: Path, principled: dict[str, Path]) -> None:
        loud = uuid_of(principled["loud"], "principle")
        with pytest.raises(InvalidArgument, match="exactly two different principles"):
            create_tension(engine_repository, "x", "X", [loud, loud])
        decision = uuid_of(principled["decision"], "decision")
        with pytest.raises(InvalidArgument, match="principles only"):
            create_tension(engine_repository, "x", "X", [loud, decision])

    def test_lint_refuses_a_tension_of_one(
        self, engine_repository: Path, principled: dict[str, Path], document_minter: Callable[[], str]
    ) -> None:
        loud, available = uuid_of(principled["loud"], "principle"), uuid_of(principled["available"], "principle")
        path = create_tension(engine_repository, "t", "T", [loud, available], mint=document_minter)
        text = path.read_text(encoding="utf-8")
        lines = [line for line in text.splitlines() if available not in line]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        assert [finding.check_id for finding in found(engine_repository, "TENSION_PAIR")] == ["TENSION_PAIR"]


class TestReferenceKinds:
    def test_a_reference_field_may_limit_its_kinds(self) -> None:
        declaration = {
            "kinds": [
                {
                    "name": "rule",
                    "cited_as": "rule",
                    "document_schema_version": 1,
                    "identity_class": "standing",
                    "is_record": False,
                    "record_reason": "A living standard that is kept current, not an account written at the time.",
                    "shape": "living",
                    "storage": "markdown",
                    "repository": "engine",
                    "homes": ["rules/{slug}.md"],
                    "template": "templates/rule.template.md",
                    "fields": {
                        "rule_uuid": {"type": "uuid", "required": True},
                        "rule_slug": {"type": "slug", "required": True},
                        "title": {"type": "text", "required": True},
                        "realizes": {"type": "references", "reference_kinds": ["principle"]},
                        "wrong": {"type": "text", "reference_kinds": ["principle"]},
                    },
                    "sections": [],
                    "signed_by": None,
                }
            ],
        }
        problems = [problem.message for problem in check_declaration(declaration)]
        assert problems == [
            "kind rule, field wrong: only a reference field limits what it names, by a list of kind names in `reference_kinds`"
        ]

    def test_a_field_keeps_its_kinds_everywhere(self) -> None:
        kernel = [kind for kind in kernel_kinds().kinds]
        assert kernel  # the kernel's own declaration passes with `principles` on two kinds
        clash = {
            "kinds": [
                {
                    "name": "rule",
                    "cited_as": "rule",
                    "document_schema_version": 1,
                    "identity_class": "standing",
                    "is_record": False,
                    "record_reason": "A living standard that is kept current, not an account written at the time.",
                    "shape": "living",
                    "storage": "markdown",
                    "repository": "engine",
                    "homes": ["rules/{slug}.md"],
                    "template": "templates/rule.template.md",
                    "fields": {
                        "rule_uuid": {"type": "uuid", "required": True},
                        "rule_slug": {"type": "slug", "required": True},
                        "title": {"type": "text", "required": True},
                        "principles": {"type": "references"},
                    },
                    "sections": [],
                    "signed_by": None,
                }
            ],
        }
        from convergence_engine_kernel.document_kinds import kernel_declared_kinds

        assert any(problem.check_id == "FIELD_COLLISION" for problem in check_declaration(clash, kernel_declared_kinds()))

    def test_a_decision_names_only_principles_under_principles(self, engine_repository: Path, principled: dict[str, Path]) -> None:
        decision = principled["decision"]
        add_fields(decision, f"principles: [{reference('decision', uuid_of(decision, 'decision'), 'Rest on principles')}]")
        messages = [finding.message for finding in found(engine_repository, "REFERENCE_OBJECT")]
        assert messages == ["principles entry 1: principles names only documents of kind principle"]


class TestDecisionsNameTheirPrinciples:
    def name_principle(self, principled: dict[str, Path], field: str = "principles", key: str = "loud") -> None:
        principle = principled[key]
        title = "Fail loud, never lose work silently" if key == "loud" else "Stay available"
        add_fields(principled["decision"], f"{field}: [{reference('principle', uuid_of(principle, 'principle'), title)}]")

    def test_elsewhere_one_notice_counts_those_without(self, engine_repository: Path, principled: dict[str, Path]) -> None:
        notices = found(engine_repository, "DECISION_PRINCIPLES")
        assert [(finding.path, finding.message) for finding in notices] == [
            ("decisions/registry.md", "1 of 1 Decisions name no principle that grounds them")
        ]
        self.name_principle(principled)
        assert found(engine_repository, "DECISION_PRINCIPLES", "REFERENCE_OBJECT", "REFERENCE_RESOLVES") == []

    def test_required_where_configured(self, engine_repository: Path, principled: dict[str, Path]) -> None:
        config = engine_repository / ".engine-lint.yaml"
        config.write_text(config.read_text(encoding="utf-8") + "decisions_require_principles: true\n", encoding="utf-8")
        assert [finding.path for finding in found(engine_repository, "DECISION_PRINCIPLES")] == [
            "decisions/2026/12/2026-12-08-rest-on-principles.md"
        ]
        assert lint_main([str(engine_repository)]) == 1
        self.name_principle(principled)
        assert found(engine_repository, "DECISION_PRINCIPLES") == []

    def test_a_notice_never_fails_even_strictly(
        self, engine_repository: Path, principled: dict[str, Path], capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert lint_main([str(engine_repository), "--strict"]) == 0
        assert "NOTE DECISION_PRINCIPLES" in capsys.readouterr().out

    def test_setting_aside_with_no_tension_is_a_notice(
        self, engine_repository: Path, principled: dict[str, Path], document_minter: Callable[[], str]
    ) -> None:
        self.name_principle(principled, "principles_set_aside", "available")
        assert [finding.message for finding in found(engine_repository, "TENSION_UNDECLARED")] == [
            "it names principles it sets aside, but no principle that leads, under principles"
        ]
        self.name_principle(principled)
        assert len(found(engine_repository, "TENSION_UNDECLARED")) == 1
        loud, available = uuid_of(principled["loud"], "principle"), uuid_of(principled["available"], "principle")
        create_tension(engine_repository, "loud-or-available", "Loud or available", [loud, available], mint=document_minter)
        assert found(engine_repository, "TENSION_UNDECLARED") == []

    def test_resting_on_an_ended_principle_is_a_notice(self, engine_repository: Path, principled: dict[str, Path]) -> None:
        self.name_principle(principled)
        assert found(engine_repository, "PRINCIPLE_ENDED") == []
        loud = principled["loud"]
        loud.write_text(loud.read_text(encoding="utf-8").replace("standing: active", "standing: retired"), encoding="utf-8")
        assert [finding.message for finding in found(engine_repository, "PRINCIPLE_ENDED")] == [
            "it rests on principle:fail-loud, which is retired; re-check it"
        ]


class TestConfiguration:
    def test_the_new_keys(self) -> None:
        kinds = kernel_kinds()
        config = config_from_mapping({"decisions_require_principles": True, "module_placement_root": "standard-modules/"}, kinds)
        assert (config.decisions_require_principles, config.module_placement_root) == (True, "standard-modules")
        assert config.severities["MODULE_DEPTH"] == "notice"
        assert config.severities["MODULE_REQUIRES"] == "blocking"

    @pytest.mark.parametrize(
        ("raw", "fragment"),
        [({"decisions_require_principles": "yes"}, "true or false"), ({"module_placement_root": "/abs"}, "relative to the root")],
    )
    def test_malformed_keys(self, raw: dict[str, object], fragment: str) -> None:
        with pytest.raises(MalformedDocument, match=fragment):
            config_from_mapping(raw, kernel_kinds())

    def test_a_check_may_be_set_to_notice(self) -> None:
        config = config_from_mapping({"checks": {"MODULE_REQUIRES": "notice"}}, kernel_kinds())
        assert config.severities["MODULE_REQUIRES"] == "notice"


class TestPrinciplePlacement:
    """PRINCIPLE_PLACEMENT (decision:2026-12-08-principles-are-defined-once-and-decisions-name-what-grounds-them, point 1)."""

    PRINCIPLE_UUID = "00000000-0000-4000-8000-000000000501"

    def summary(self, kind: str, path: str, *principles: str, set_aside: tuple[str, ...] = ()) -> DocumentSummary:
        references = tuple(DocumentReference("principles", "principle", uuid, "P") for uuid in principles) + tuple(
            DocumentReference("principles_set_aside", "principle", uuid, "P") for uuid in set_aside
        )
        slug = Path(path).stem
        return DocumentSummary(path, kind, kind, slug, f"00000000-0000-4000-8000-{sum(map(ord, path)):012d}", references=references)

    @staticmethod
    def inside_a_module(path: str) -> bool:
        return path.startswith("standard-modules/")

    def principle(self, path: str) -> DocumentSummary:
        return replace(self.summary("principle", path), document_uuid=self.PRINCIPLE_UUID)

    @pytest.mark.parametrize("kind", ["principle", "tension"])
    def test_the_kernel_holds_no_principle_or_tension(self, kind: str) -> None:
        document = self.summary(kind, f"{kind}s/x.md")
        (finding,) = check_principle_placement([document], True, self.inside_a_module)
        assert (finding.check_id, finding.path) == ("PRINCIPLE_PLACEMENT", f"{kind}s/x.md")

    def test_the_kernel_may_hold_other_kinds(self) -> None:
        assert check_principle_placement([self.summary("decision", "decisions/d.md")], True, self.inside_a_module) == []

    def test_an_engine_may_hold_principles_only_its_own_conduct_rests_on(self) -> None:
        documents = [self.principle("principles/p.md"), self.summary("decision", "decisions/d.md", self.PRINCIPLE_UUID)]
        assert check_principle_placement(documents, False, self.inside_a_module) == []

    @pytest.mark.parametrize("set_aside", [False, True], ids=["rests-on", "sets-aside"])
    def test_a_home_principle_a_standard_module_names_is_reported_at_the_principle(self, set_aside: bool) -> None:
        names = {"set_aside": (self.PRINCIPLE_UUID,)} if set_aside else {}
        leading = () if set_aside else (self.PRINCIPLE_UUID,)
        citing = self.summary("decision", "standard-modules/m/decisions/d.md", *leading, **names)
        (finding,) = check_principle_placement([self.principle("principles/p.md"), citing], False, self.inside_a_module)
        assert (finding.check_id, finding.path) == ("PRINCIPLE_PLACEMENT", "principles/p.md")
        assert "decision:d" in finding.message

    def test_a_principle_inside_a_standard_module_may_be_named_from_any_module(self) -> None:
        documents = [
            self.principle("standard-modules/principles/principles/p.md"),
            self.summary("decision", "standard-modules/m/decisions/d.md", self.PRINCIPLE_UUID),
        ]
        assert check_principle_placement(documents, False, self.inside_a_module) == []


class TestPrinciplesStandAlone:
    """PRINCIPLES_STAND_ALONE and TENSION_REQUIRES
    (decision:2026-12-28-principles-and-tensions-stand-alone-and-a-tension-requires-the-principles-it-names)."""

    HELD: ClassVar[dict[str, HeldModule]] = {
        "standard-modules/values": HeldModule("standard-modules/values/module.yaml", "values", frozenset()),
        "standard-modules/tensions": HeldModule("standard-modules/tensions/module.yaml", "tensions", frozenset({"values"})),
        "standard-modules/loose": HeldModule("standard-modules/loose/module.yaml", "loose", frozenset()),
    }

    @staticmethod
    def module_root_of(path: str) -> str | None:
        parts = path.split("/")
        return "/".join(parts[:2]) if parts[0] == "standard-modules" else None

    @staticmethod
    def document(kind: str, path: str, number: int, *principles: int, module: str | None = None) -> DocumentSummary:
        references = tuple(DocumentReference("principles", "principle", f"00000000-0000-4000-8000-{n:012d}", "P") for n in principles)
        return DocumentSummary(
            path, kind, kind, Path(path).stem, f"00000000-0000-4000-8000-{number:012d}", references=references, selected_module_slug=module
        )

    def test_a_principles_module_may_hold_one_principle_or_tension_and_its_decisions(self) -> None:
        documents = [
            self.document("principle", "standard-modules/values/principles/a.md", 1),
            self.document("decision", "standard-modules/values/decisions/d.md", 3),
            self.document("tension", "standard-modules/tensions/tensions/t.md", 2, 1, 1),
            self.document("decision", "standard-modules/tensions/decisions/e.md", 6),
            self.document("guideline", "standard-modules/other/guidelines/g.md", 4),
            self.document("guideline", "standard-modules/other/guidelines/h.md", 7),
            self.document("guideline", "guidelines/g.md", 5),
        ]
        assert check_principles_stand_alone(documents, self.module_root_of, self.HELD) == []

    @pytest.mark.parametrize("second", ["principle", "tension"])
    def test_a_second_principle_or_tension_in_one_module_is_refused_at_the_manifest(self, second: str) -> None:
        documents = [
            self.document("principle", "standard-modules/values/principles/a.md", 1),
            self.document(second, f"standard-modules/values/{second}s/b.md", 2),
            self.document("decision", "standard-modules/values/decisions/d.md", 3),
        ]
        (finding,) = check_principles_stand_alone(documents, self.module_root_of, self.HELD)
        assert (finding.check_id, finding.path) == ("PRINCIPLES_STAND_ALONE", "standard-modules/values/module.yaml")
        assert f"it holds principle:a, {second}:b; a principles standard module holds one principle or one tension" in finding.message

    @pytest.mark.parametrize("kind", ["principle", "tension"])
    def test_a_principle_or_tension_beside_a_standard_is_refused_at_the_manifest(self, kind: str) -> None:
        documents = [
            self.document(kind, f"standard-modules/values/{kind}s/a.md", 1),
            self.document("guideline", "standard-modules/values/guidelines/naming.md", 2),
            self.document("pattern", "standard-modules/values/patterns/shape.md", 3),
        ]
        (finding,) = check_principles_stand_alone(documents, self.module_root_of, self.HELD)
        assert (finding.check_id, finding.path) == ("PRINCIPLES_STAND_ALONE", "standard-modules/values/module.yaml")
        assert "guideline:naming, pattern:shape" in finding.message

    def test_a_module_whose_manifest_does_not_parse_is_reported_at_its_directory(self) -> None:
        documents = [
            self.document("principle", "standard-modules/broken/principles/a.md", 1),
            self.document("guideline", "standard-modules/broken/g.md", 2),
        ]
        (finding,) = check_principles_stand_alone(documents, self.module_root_of, self.HELD)
        assert finding.path == "standard-modules/broken"

    def test_a_tension_may_name_principles_of_its_own_module_or_one_it_requires(self) -> None:
        documents = [
            self.document("principle", "standard-modules/values/principles/a.md", 1),
            self.document("principle", "standard-modules/tensions/principles/b.md", 2),
            self.document("tension", "standard-modules/tensions/tensions/t.md", 3, 1, 2),
        ]
        installed = [self.document("principle", "principles/c.md", 4, module="values")]
        documents.append(self.document("tension", "standard-modules/tensions/tensions/u.md", 5, 2, 4))
        assert check_tension_requirements(documents, installed, self.module_root_of, self.HELD) == []

    def test_a_tension_naming_a_principle_of_a_module_it_does_not_require_is_refused(self) -> None:
        documents = [
            self.document("principle", "standard-modules/loose/principles/a.md", 1),
            self.document("principle", "standard-modules/tensions/principles/b.md", 2),
            self.document("tension", "standard-modules/tensions/tensions/t.md", 3, 1, 2),
        ]
        (finding,) = check_tension_requirements(documents, [], self.module_root_of, self.HELD)
        assert (finding.check_id, finding.path) == ("TENSION_REQUIRES", "standard-modules/tensions/tensions/t.md")
        assert "principle:a is defined in loose, which tensions does not require" in finding.message

    def test_a_tension_naming_a_selected_modules_principle_it_does_not_require_is_refused(self) -> None:
        documents = [
            self.document("principle", "standard-modules/tensions/principles/b.md", 2),
            self.document("tension", "standard-modules/tensions/tensions/t.md", 3, 4, 2),
        ]
        installed = [self.document("principle", "principles/c.md", 4, module="elsewhere")]
        (finding,) = check_tension_requirements(documents, installed, self.module_root_of, self.HELD)
        assert "principle:c is defined in elsewhere" in finding.message

    def test_a_tension_in_a_module_naming_a_home_principle_is_refused(self) -> None:
        documents = [
            self.document("principle", "principles/a.md", 1),
            self.document("principle", "standard-modules/tensions/principles/b.md", 2),
            self.document("tension", "standard-modules/tensions/tensions/t.md", 3, 1, 2),
        ]
        (finding,) = check_tension_requirements(documents, [], self.module_root_of, self.HELD)
        assert "principle:a is defined at the repository's home" in finding.message

    def test_a_tension_at_the_home_and_an_unknown_principle_are_left_to_other_checks(self) -> None:
        documents = [
            self.document("principle", "standard-modules/loose/principles/a.md", 1),
            self.document("tension", "tensions/t.md", 3, 1, 9),
            self.document("tension", "standard-modules/tensions/tensions/u.md", 4, 9, 8),
        ]
        assert check_tension_requirements(documents, [], self.module_root_of, self.HELD) == []

    def test_lint_runs_both_checks_over_a_held_module(self, engine_repository: Path, document_minter: Callable[[], str]) -> None:
        config = engine_repository / ".engine-lint.yaml"
        config.write_text(config.read_text().replace("governed_dirs:\n", "governed_dirs:\n  - standard-modules\n", 1))
        module = engine_repository / "standard-modules" / "values"
        module.mkdir(parents=True)
        (module / "module.yaml").write_text(
            'module_uuid: 00000000-0000-4000-8000-000000000777\nmodule_slug: values\nmodule_name: "Values"\n'
            'module_purpose: "What is valued."\nstanding: active\n'
        )
        loud = create_principle(engine_repository, "fail-loud", "Fail loud", mint=document_minter)
        home = create_principle(engine_repository, "stay-available", "Stay available", mint=document_minter)
        tension = create_tension(
            engine_repository,
            "loud-or-available",
            "Loud or available",
            [uuid_of(loud, "principle"), uuid_of(home, "principle")],
            mint=document_minter,
        )
        for document, folder in ((loud, "principles"), (tension, "tensions")):
            (module / folder).mkdir(exist_ok=True)
            document.rename(module / folder / document.name)
        assert sorted(finding.check_id for finding in found(engine_repository, "PRINCIPLES_STAND_ALONE", "TENSION_REQUIRES")) == [
            "PRINCIPLES_STAND_ALONE",
            "TENSION_REQUIRES",
        ]
        create_guideline(module, "beside", "Beside", mint=document_minter)
        stand_alone = found(engine_repository, "PRINCIPLES_STAND_ALONE")
        assert [(finding.check_id, finding.path) for finding in stand_alone] == [
            ("PRINCIPLES_STAND_ALONE", "standard-modules/values/module.yaml")
        ] * 2
        messages = " | ".join(finding.message for finding in stand_alone)
        assert "and also guideline:beside" in messages and "holds one principle or one tension" in messages
