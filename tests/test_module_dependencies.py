"""What standard modules require and cite of one another, and the types that cross between engines' standards: the pure rules,
each with its negative."""

from dataclasses import replace
from typing import Any

import pytest

from convergence_engine_kernel.lint.module_checks import check_classifications, check_held_requirements, check_held_statements
from convergence_engine_kernel.modules.lock_checks import (
    InForce,
    closed_lock_check,
    kind_declarer_problems,
    principle_problems,
    principle_slugs,
)
from convergence_engine_kernel.modules.manifest import ModuleManifest, ModuleReference, ProvidedType, TypeFulfilment
from convergence_engine_kernel.modules.requirements import reaches, requirement_problems, requirement_rings
from convergence_engine_kernel.modules.statements import (
    LockedStatements,
    altered_statements,
    citation_problems,
    read_statements,
)
from convergence_engine_kernel.modules.types import type_check, unprovided_uses
from tests.conftest import fixed_uuid


def a_module(slug: str, *requires: str, **changes: Any) -> ModuleManifest:
    manifest = ModuleManifest(
        module_uuid=f"uuid-{slug}",
        module_slug=slug,
        module_name=slug,
        module_purpose=slug,
        standing="active",
        successor_module=None,
        defines_result_kind=None,
        fills_slots=(),
        classifications=(),
        requires=tuple(ModuleReference(f"uuid-{required}", required) for required in requires),
        document_kinds=None,
        templates=(),
        check_providers=(),
        guardrails=(),
    )
    return replace(manifest, **changes)


class TestRequirements:
    def test_a_requirement_met_and_unmet(self) -> None:
        assert requirement_problems([a_module("a", "b"), a_module("b")]) == []
        assert requirement_problems([a_module("a", "b")]) == ["a requires b (uuid-b), which is not in force"]

    def test_a_requirement_met_under_another_slug(self) -> None:
        assert requirement_problems([a_module("a", "b"), replace(a_module("b"), module_slug="c")]) == [
            "a requires b (uuid-b), but that standard module is in force as c"
        ]

    def test_a_ring_is_named_once_from_its_first_slug(self) -> None:
        rings = requirement_rings([a_module("c", "a"), a_module("a", "b"), a_module("b", "c"), a_module("d", "a")])
        assert rings == ["a ring of requirements: a -> b -> c -> a; a standard module never requires itself, directly or through others"]

    def test_no_ring_in_a_tree(self) -> None:
        assert requirement_rings([a_module("a", "b", "c"), a_module("b", "c"), a_module("c")]) == []

    def test_depth_and_closure_size(self) -> None:
        found = reaches([a_module("a", "b", "c"), a_module("b", "c"), a_module("c"), a_module("d", "elsewhere")])
        assert (found["uuid-a"].depth, found["uuid-a"].closure_size) == (2, 2)
        assert (found["uuid-c"].depth, found["uuid-c"].closure_size) == (0, 0)
        assert (found["uuid-d"].depth, found["uuid-d"].closure_size) == (1, 1)


class TestStatements:
    TEXT = (
        "# Layers\n\n"
        "- `layers#edges-point-down` Calls go down the layers,\n  never up.\n"
        "- `layers#one-use-case` One use-case function per feature, as `naming-rules#self-description` asks.\n\n"
        "```\n- `layers#in-a-fence` not a statement\n```\n"
    )

    def test_definitions_with_their_continuations_and_citations(self) -> None:
        statements = read_statements("layers", {"standard.md": self.TEXT, "data.yaml": "`layers#nothing`"})
        assert dict(statements.defined) == {
            "edges-point-down": "- `layers#edges-point-down` Calls go down the layers, never up.",
            "one-use-case": "- `layers#one-use-case` One use-case function per feature, as `naming-rules#self-description` asks.",
        }
        assert [citation.identifier for citation in statements.citations] == ["naming-rules#self-description"]

    def test_another_modules_identifier_at_a_line_start_is_a_citation(self) -> None:
        statements = read_statements("layers", {"part.md": "- `naming-rules#self-description` applies here.\n"})
        assert statements.defined == {}
        assert [citation.identifier for citation in statements.citations] == ["naming-rules#self-description"]

    def test_a_statement_defined_twice(self) -> None:
        text = "- `layers#a` One.\n- `layers#a` Two.\n"
        assert read_statements("layers", {"x.md": text}).defined_twice == ("a",)

    def locked(self, slug: str, text: str, retired: frozenset[str] = frozenset()) -> LockedStatements:
        return LockedStatements(read_statements(slug, {"s.md": text}), retired, f"{slug}-v0.1.0")

    def test_every_citation_resolves_inside_the_lock(self) -> None:
        cited = self.locked("naming-rules", "- `naming-rules#self-description` A name says what it names.\n")
        assert citation_problems([self.locked("layers", self.TEXT), cited]) == []

    def test_a_citation_into_a_module_not_in_the_lock(self) -> None:
        assert citation_problems([self.locked("layers", self.TEXT)]) == [
            "layers at layers-v0.1.0 cites naming-rules#self-description (s.md), but no standard module naming-rules is in the lock"
        ]

    def test_a_citation_of_an_undefined_or_retired_statement_names_both_states(self) -> None:
        empty = self.locked("naming-rules", "# Nothing\n")
        assert citation_problems([self.locked("layers", self.TEXT), empty]) == [
            "layers at layers-v0.1.0 cites naming-rules#self-description, which naming-rules at naming-rules-v0.1.0 does not define"
        ]
        retired = self.locked("naming-rules", "# Nothing\n", frozenset({"self-description"}))
        assert citation_problems([self.locked("layers", self.TEXT), retired]) == [
            "layers at layers-v0.1.0 cites naming-rules#self-description, which naming-rules at naming-rules-v0.1.0 has retired"
        ]

    def test_what_a_release_altered(self) -> None:
        before = read_statements("layers", {"s.md": "- `layers#a` One.\n- `layers#b` Two.\n- `layers#c` Three.\n"})
        after = read_statements("layers", {"s.md": "- `layers#a` One.\n- `layers#b` Two, changed.\n- `layers#d` Four.\n"})
        assert [(item.identifier, item.change) for item in altered_statements(before, after)] == [
            ("layers#b", "changed"),
            ("layers#c", "went"),
            ("layers#d", "appeared"),
        ]
        assert altered_statements(before, before) == []


class TestTypes:
    def providing(self, *engines: str) -> ModuleManifest:
        return a_module("forms", provides_types=(ProvidedType("form", engines),))

    def fulfilling(self, slug: str, engine: str, variant: str | None = None) -> ModuleManifest:
        return a_module(slug, fulfils_types=(TypeFulfilment("form", engine, variant),))

    def test_each_engine_that_acts_on_a_type_has_exactly_one_fulfilment(self) -> None:
        modules = [self.providing("design", "implementation"), self.fulfilling("d", "design"), self.fulfilling("i", "implementation")]
        assert type_check(modules, ["design", "implementation"]).problems == ()

    def test_an_engine_not_working_there_needs_nothing(self) -> None:
        assert type_check([self.providing("design", "implementation"), self.fulfilling("d", "design")], ["design"]).problems == ()

    def test_a_missing_fulfilment(self) -> None:
        assert type_check([self.providing("design")], ["design"]).problems == (
            "design must act on the type form (forms), and no standard module in force fulfils it for design",
        )

    def test_two_fulfilments_for_one_engine_and_variant(self) -> None:
        modules = [self.providing("design"), self.fulfilling("a", "design"), self.fulfilling("b", "design")]
        assert type_check(modules, ["design"]).problems == ("the type form is fulfilled for design by a and b; select one",)
        per_ecosystem = [self.providing("design"), self.fulfilling("a", "design", "react"), self.fulfilling("b", "design", "vue")]
        assert type_check(per_ecosystem, ["design"]).problems == ()

    def test_a_type_has_one_provider(self) -> None:
        other = replace(self.providing("design"), module_slug="forms-2", module_uuid="uuid-forms-2")
        assert (
            "the type form is provided by forms and forms-2; a type has one provider"
            in type_check([self.providing("design"), other, self.fulfilling("d", "design")], ["design"]).problems
        )

    def test_a_fulfilment_with_no_provider_is_a_notice(self) -> None:
        checked = type_check([self.fulfilling("d", "design")], ["design"])
        assert checked.problems == ()
        assert checked.notices == ("d fulfils the type form, which no standard module in force provides",)

    def test_a_design_uses_only_provided_values(self) -> None:
        assert unprovided_uses([self.providing("design")], ["form", "table", "form"]) == ["table"]
        assert unprovided_uses([self.providing("design")], ["form"]) == []


class TestClosedLock:
    def test_principles_are_found_at_their_home(self) -> None:
        assert principle_slugs(["principles/registry.md", "principles/fail-loud.md", "notes/fail-loud.md"]) == frozenset({"fail-loud"})

    def test_a_principle_slug_twice_in_one_lock(self) -> None:
        assert principle_problems([("a", ["principles/fail-loud.md"]), ("b", ["principles/fail-loud.md"])]) == [
            "the principle fail-loud is defined by a and b; a principle is defined once in one lock"
        ]
        assert principle_problems([("a", ["principles/fail-loud.md"]), ("b", ["principles/fail-closed.md"])]) == []

    def test_one_pass_finds_rings_citations_principles_and_types(self) -> None:
        modules = [
            InForce(a_module("a", "b"), "a-v0.1.0", {"s.md": "- uses `c#x`\n", "principles/p.md": ""}),
            InForce(a_module("b", "a"), "b-v0.1.0", {"principles/p.md": ""}),
            InForce(a_module("d", fulfils_types=(TypeFulfilment("form", "design"),)), "d-v0.1.0", {}),
        ]
        checked = closed_lock_check(modules, ["design"])
        assert len(checked.problems) == 3
        assert checked.notices == ("d fulfils the type form, which no standard module in force provides",)


class TestHeldModules:
    def test_a_ring_among_held_modules(self) -> None:
        found = check_held_requirements({"standard-modules/a": a_module("a", "b"), "standard-modules/b": a_module("b", "a")})
        assert [finding.check_id for finding in found] == ["MODULE_REQUIRES"]

    def test_depth_is_a_notice_for_each_module_that_requires(self) -> None:
        found = check_held_requirements({"standard-modules/a": a_module("a", "b"), "standard-modules/b": a_module("b")})
        assert [(finding.check_id, finding.path, finding.message) for finding in found] == [
            ("MODULE_DEPTH", "standard-modules/a/module.yaml", "depth 1, bringing in 1 standard module(s)")
        ]

    def test_a_module_cites_only_itself_or_one_it_requires_directly(self) -> None:
        held = {"standard-modules/a": a_module("a", "b"), "standard-modules/b": a_module("b", "c"), "standard-modules/c": a_module("c")}
        markdown = {
            "standard-modules/a": {"s.md": "- `a#one` Uses `b#two` and `c#three`.\n"},
            "standard-modules/b": {"s.md": "- `b#two` Two.\n"},
            "standard-modules/c": {"s.md": "- `c#three` Three.\n"},
        }
        assert [finding.message for finding in check_held_statements(held, markdown)] == [
            "cites c#three; a standard module cites only itself or one it requires directly, and a conditional part also "
            "the modules its facet instance's entry names in cites_modules"
        ]

    def test_a_held_citation_resolves_and_is_not_retired(self) -> None:
        held = {"standard-modules/a": a_module("a", "b"), "standard-modules/b": a_module("b", retired_statements=("old",))}
        markdown = {"standard-modules/a": {"s.md": "Uses `b#old`, `b#missing` and `a#own`.\n"}, "standard-modules/b": {}}
        assert sorted(finding.message for finding in check_held_statements(held, markdown)) == [
            "cites a#own, which a does not define",
            "cites b#missing, which b does not define",
            "cites b#old, which is retired",
        ]

    def test_defined_twice_or_both_defined_and_retired(self) -> None:
        held = {"standard-modules/a": a_module("a", retired_statements=("x",))}
        markdown = {"standard-modules/a": {"s.md": "- `a#x` One.\n- `a#y` Two.\n- `a#y` Again.\n"}}
        assert sorted(finding.message for finding in check_held_statements(held, markdown)) == [
            "a#x is retired but still defined",
            "a#y is defined twice",
        ]


DOMAINS = """---
registry_uuid: {uuid}
registry_slug: domains
title: "Domains"
document_schema_version: 2
standing: active
---

# Domains

| Domain | Sub-classification | Its values | Definition | Membership test |
| --- | --- | --- | --- | --- |
| `technology` | `ecosystem` | `registry:ecosystems` | Building software | Would only software builders select it? |
"""

ECOSYSTEMS = """---
registry_uuid: {uuid}
registry_slug: ecosystems
title: "Ecosystems"
document_schema_version: 2
standing: active
---

# Ecosystems

| Ecosystem | Definition | Membership test |
| --- | --- | --- |
| `python` | The Python language | Is it about Python? |
| `react` | The React library | Is it about React? |
"""


class TestClassifications:
    def check(self, held: dict[str, ModuleManifest], domains: str = DOMAINS) -> list[str]:
        files = {
            "registries/domains.md": domains.format(uuid=fixed_uuid(1, 4)),
            "registries/ecosystems.md": ECOSYSTEMS.format(uuid=fixed_uuid(2, 4)),
        }
        return [finding.message for finding in check_classifications(held, "standard-modules", files.__getitem__, frozenset(files))]

    def on(self, slug: str, *ecosystems: str, domains: tuple[str, ...] = ("technology",)) -> ModuleManifest:
        values: tuple[tuple[str, tuple[str, ...]], ...] = (("domain", domains),)
        return a_module(slug, classifications=(*values, ("ecosystem", ecosystems)) if ecosystems else values)

    def test_each_place_the_rule_gives(self) -> None:
        held = {
            "standard-modules/technology/python/python-mechanics": self.on("python-mechanics", "python"),
            "standard-modules/technology/general/layers": self.on("layers"),
            "standard-modules/technology/general/two-ecosystems": self.on("two-ecosystems", "python", "react"),
            "standard-modules/general/principles": a_module("principles"),
            "standard-modules/result-kind/use-case": a_module("use-case", defines_result_kind="use-case"),
            "standard-modules/technology/python/p/y/pytest-use": self.on("pytest-use", "python"),
        }
        assert self.check(held) == []

    def test_a_misplaced_module_names_where_it_belongs(self) -> None:
        assert self.check({"standard-modules/general/layers": self.on("layers")}) == [
            "its classifications place it at standard-modules/technology/general/layers"
        ]
        assert self.check({"standard-modules/technology/general/python-mechanics": self.on("python-mechanics", "python")}) == [
            "its classifications place it at standard-modules/technology/python/python-mechanics"
        ]
        assert self.check({"elsewhere/layers": self.on("layers")}) == ["a classified standard module sits under standard-modules/"]
        assert self.check({"standard-modules/technology/python/x/layers": self.on("layers", "python")}) == [
            "its classifications place it at standard-modules/technology/python/layers"
        ]

    def test_values_are_registered(self) -> None:
        assert self.check({"standard-modules/legal/general/licences": self.on("licences", domains=("legal",))}) == [
            "the domain legal is not in registries/domains.md"
        ]
        assert self.check({"standard-modules/technology/cobol/c": self.on("c", "cobol")}) == ["cobol is not a registered ecosystem"]
        wrong_key = a_module("c", classifications=(("domain", ("technology",)), ("language", ("python",))))
        assert self.check({"standard-modules/technology/python/c": wrong_key}) == [
            "language is the sub-classification of none of its domains"
        ]

    def test_a_standard_spanning_two_lines_of_work_sits_under_either(self) -> None:
        spanning = self.on("licence-compliance", domains=("technology", "legal"))
        assert self.check({"standard-modules/technology/general/licence-compliance": spanning}) == [
            "the domain legal is not in registries/domains.md"
        ]

    def test_a_malformed_domain_row(self) -> None:
        broken = DOMAINS.replace("`registry:ecosystems`", "ecosystems")
        assert any("holds the domain, its sub-classification" in message for message in self.check({}, broken))


@pytest.mark.parametrize("words", ["a", "edges-point-down"])
def test_a_statement_identifier_is_words(words: str) -> None:
    assert dict(read_statements("m", {"s.md": f"- `m#{words}` A.\n"}).defined) == {words: f"- `m#{words}` A."}


BOTH = "standard module publication and standard module release-calendar"
ONE_DECLARER = "a kind has one declarer in a lock"


class TestKindDeclarers:
    def test_a_kind_two_modules_declare_names_both(self) -> None:
        declaration = {"kinds": [{"name": "release_plan", "cited_as": "release-plan"}]}
        assert kind_declarer_problems([("publication", declaration), ("release-calendar", declaration)]) == [
            f"the citation prefix release-plan is declared by {BOTH}; {ONE_DECLARER}",
            f"the kind release_plan is declared by {BOTH}; {ONE_DECLARER}",
        ]

    def test_a_module_redeclaring_a_kernel_kind_names_the_kernel(self) -> None:
        problems = kind_declarer_problems([("publication", {"kinds": [{"name": "decision", "cited_as": "ruling"}]})])
        assert problems == [
            "the kind decision is declared by the kernel and standard module publication; a kind has one declarer in a lock"
        ]

    def test_distinct_kinds_and_no_declaration_pass(self) -> None:
        one = {"kinds": [{"name": "release_plan", "cited_as": "release-plan"}]}
        other = {"kinds": [{"name": "channel_inventory", "cited_as": "channel-inventory"}]}
        assert kind_declarer_problems([("a", one), ("b", other), ("c", None), ("d", {"kinds": "not a list"})]) == []
