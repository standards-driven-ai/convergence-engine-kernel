"""Facets, conditional parts and handling variants: the manifest keys, the facet registry, which parts apply, the facets in
force and their rules, the selection, bundle and lock entries, and the lint checks over held standard modules and a
repository's own parts. Pure rules, each with its negative."""

from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.context_retrieval.index import _walk
from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.lint.module_checks import check_conditional_part_files, check_held_facets, check_held_statements
from convergence_engine_kernel.modules.facets import (
    REPOSITORY_DEFINER,
    FacetDefinition,
    FacetInForce,
    PartLocation,
    SelectedFacet,
    applied_markdown,
    applied_part_paths,
    applied_paths,
    core_citation_problems,
    facet_registry_problems,
    facets_in_force,
    is_core_path,
    parse_facet_registry,
    part_location,
    record_with_parts,
    unapplied_statements,
)
from convergence_engine_kernel.modules.manifest import ConditionalParts, HandlingVariant, ModuleReference
from convergence_engine_kernel.modules.selection import (
    Lock,
    facet_entry_problems,
    parse_facet_entries,
    parse_lock,
    render_facet_entries,
    render_lock,
)
from tests.conftest import fixed_uuid
from tests.test_module_dependencies import a_module
from tests.test_module_manifest import OTHER_UUID, problems_with

REGISTRY = """# Facets

| Facet | Definition | Membership test |
|---|---|---|
| `handler-host-aws-lambda` | A handler runs on AWS Lambda. | Does a handler run on Lambda? |
| `api-front-door-aws-api-gateway` | An API is fronted by API Gateway. | Does API Gateway front an API? |
"""
DIGEST = "a" * 64
HTTP_UUID = fixed_uuid(701, 4)
FACETS_UUID = fixed_uuid(702, 4)
BUNDLE_UUID = fixed_uuid(703, 4)
OTHER_BUNDLE_UUID = fixed_uuid(704, 4)


def definitions(*slugs: str, definer: str = "uuid-technology-facets") -> dict[str, list[FacetDefinition]]:
    return {definer: [FacetDefinition(slug, "d", "t", definer) for slug in slugs]}


def parts(facet: str, *variants: str, default: str | None = None, cites: tuple[str, ...] = ()) -> ConditionalParts:
    return ConditionalParts(
        facet,
        tuple(ModuleReference(f"uuid-{slug}", slug) for slug in cites),
        tuple(HandlingVariant(variant, variant == (default or variants[0])) for variant in variants),
    )


class TestManifestKeys:
    def entry(self, **changes: Any) -> dict[str, Any]:
        return {"facet_slug": "handler-host-aws-lambda", **changes}

    def variants(self, *slugs: str, default: str | None = None) -> list[dict[str, Any]]:
        return [{"handling_variant_slug": slug, "default": slug == (default or slugs[0])} for slug in slugs]

    def test_facet_keys_in_shape_have_no_problems(self) -> None:
        assert (
            problems_with(
                asserts_facets=["handler-host-aws-lambda"],
                requires_facets=["api-front-door-aws-api-gateway"],
                conditional_parts=[
                    self.entry(cites_modules=[{"module_uuid": OTHER_UUID, "module_slug": "aws-lambda"}]),
                    self.entry(facet_slug="api-front-door-aws-api-gateway", handling_variants=self.variants("rest-api", "http-api")),
                ],
            )
            == []
        )

    @pytest.mark.parametrize("key", ["asserts_facets", "requires_facets"])
    @pytest.mark.parametrize("value", [[], "handler-host-aws-lambda", ["Not A Slug"], ["a", "a"]])
    def test_a_facet_list_is_distinct_slugs(self, key: str, value: Any) -> None:
        assert problems_with(**{key: value}) == [f"{key} is a non-empty list of distinct facet slugs"]

    def test_a_facet_both_asserted_and_required(self) -> None:
        assert problems_with(asserts_facets=["a"], requires_facets=["a"]) == [
            "a standard module that asserts a facet does not also require it (a)"
        ]

    def test_conditional_parts_is_a_list_of_entries(self) -> None:
        assert problems_with(conditional_parts=[]) == [
            "conditional_parts is a non-empty list of {facet_slug, cites_modules, handling_variants}, the last two optional"
        ]
        assert problems_with(conditional_parts=[{"facet": "a"}]) == [
            "conditional_parts entry 1 holds facet_slug, and optionally cites_modules and handling_variants"
        ]

    def test_each_facet_once(self) -> None:
        assert problems_with(conditional_parts=[self.entry(), self.entry()]) == ["conditional_parts names each facet once"]

    def test_a_part_never_names_its_own_module(self) -> None:
        own = problems_with()  # the use-case manifest
        assert own == []
        raw_uuid = "fe79bf28-0019-49a1-aeef-c8c23ff08628"
        found = problems_with(conditional_parts=[self.entry(cites_modules=[{"module_uuid": raw_uuid, "module_slug": "use-case"}])])
        assert found == ["conditional_parts entry 1: a conditional part cites its own standard module without naming it in cites_modules"]

    def test_handling_variants_need_two_and_exactly_one_default(self) -> None:
        one = problems_with(conditional_parts=[self.entry(handling_variants=self.variants("rest-api"))])
        assert one == ["conditional_parts entry 1: handling_variants lists at least two {handling_variant_slug, default}"]
        none_default = [{"handling_variant_slug": slug, "default": False} for slug in ("rest-api", "http-api")]
        assert problems_with(conditional_parts=[self.entry(handling_variants=none_default)]) == [
            "conditional_parts entry 1: exactly one handling variant is the default"
        ]
        twice = self.variants("rest-api", "rest-api")
        assert "conditional_parts entry 1: handling_variants names each handling variant once" in problems_with(
            conditional_parts=[self.entry(handling_variants=twice)]
        )


class TestFacetRegistry:
    def test_rows_are_read(self) -> None:
        rows, problems = facet_registry_problems(REGISTRY)
        assert problems == []
        assert [row.facet_slug for row in rows] == ["handler-host-aws-lambda", "api-front-door-aws-api-gateway"]
        assert rows[0].membership_test == "Does a handler run on Lambda?"

    def test_a_row_needs_a_definition_and_a_membership_test(self) -> None:
        assert facet_registry_problems("| `a` | A definition. | |\n")[1] == [
            "the row for a holds the facet, a definition and a membership test"
        ]

    def test_a_facet_is_a_slug(self) -> None:
        assert facet_registry_problems("| `Not_Slug` | d | t |\n")[1] == [
            "the facet `Not_Slug` is not a slug: lowercase words joined by hyphens"
        ]

    def test_a_facet_defined_twice(self) -> None:
        assert facet_registry_problems("| `a` | d | t |\n| `a` | d | t |\n")[1] == ["the facet a is defined twice"]

    def test_an_empty_registry(self) -> None:
        assert facet_registry_problems("# Facets\n")[1] == ["a facet registry defines at least one facet"]

    def test_parsing_labels_the_rows_and_refuses_problems(self) -> None:
        assert {row.defined_in for row in parse_facet_registry(REGISTRY, "here")} == {"here"}
        with pytest.raises(MalformedRecord, match="there: a facet registry defines at least one facet"):
            parse_facet_registry("", "there")


class TestPartPaths:
    @pytest.mark.parametrize(
        ("path", "expected"),
        [
            ("conditional-parts/a/standard.md", PartLocation("a", None, "standard.md")),
            ("conditional-parts/a/sub/standard.md", PartLocation("a", None, "sub/standard.md")),
            ("conditional-parts/a/handling-variants/rest-api/standard.md", PartLocation("a", "rest-api", "standard.md")),
            ("conditional-parts/a", None),
            ("conditional-parts/a/handling-variants/rest-api", None),
            ("standard.md", None),
        ],
    )
    def test_part_location(self, path: str, expected: PartLocation | None) -> None:
        assert part_location(path) == expected

    def test_core_paths(self) -> None:
        assert is_core_path("standard.md") and is_core_path("records/conditional-parts.md")
        assert not is_core_path("conditional-parts/a/standard.md")


FILES = {
    "standard.md": "# Standard\n\n- `http-apis#core-rule` Core.\n",
    "conditional-parts/lambda/standard.md": "## When a handler runs on Lambda\n\n- `http-apis#lambda-rule` Lambda.\n",
    "conditional-parts/gateway/handling-variants/rest-api/standard.md": "## Behind a REST API\n\n- `http-apis#rest-rule` Rest.\n",
    "conditional-parts/gateway/handling-variants/http-api/standard.md": "## Behind an HTTP API\n\n- `http-apis#http-rule` Http.\n",
}
HTTP_APIS = a_module(
    "http-apis",
    conditional_parts=(parts("lambda"), parts("gateway", "rest-api", "http-api")),
)


class TestAppliedText:
    def test_no_facet_in_force_applies_no_part(self) -> None:
        assert applied_part_paths(HTTP_APIS, FILES, {}) == ()
        assert applied_paths(HTTP_APIS, FILES, {}) == ("standard.md",)

    def test_a_facet_applies_its_parts_and_the_default_handling_variant(self) -> None:
        assert applied_part_paths(HTTP_APIS, FILES, {"lambda": None, "gateway": None}) == (
            "conditional-parts/gateway/handling-variants/rest-api/standard.md",
            "conditional-parts/lambda/standard.md",
        )

    def test_a_chosen_handling_variant_replaces_the_default(self) -> None:
        assert applied_part_paths(HTTP_APIS, FILES, {"gateway": "http-api"}) == (
            "conditional-parts/gateway/handling-variants/http-api/standard.md",
        )

    def test_without_a_manifest_no_handling_variant_applies(self) -> None:
        assert applied_part_paths(None, FILES, {"gateway": "http-api", "lambda": None}) == ("conditional-parts/lambda/standard.md",)

    def test_a_part_is_appended_under_its_heading_with_a_note(self) -> None:
        text = record_with_parts("# Standard\n\nCore.\n", [(PartLocation("lambda", None, "standard.md"), "## When on Lambda\n\nRule.\n")])
        assert text == ("# Standard\n\nCore.\n\n## When on Lambda\n\n*Conditional part, in force while the facet `lambda` is.*\n\nRule.\n")

    def test_a_handling_variant_is_named_in_the_note(self) -> None:
        text = record_with_parts("# S\n", [(PartLocation("gateway", "rest-api", "s.md"), "## Rest\nRule.\n")])
        assert "*Conditional part, in force while the facet `gateway` is, handling variant `rest-api`.*" in text

    def test_applied_markdown_holds_only_core_paths(self) -> None:
        applied = applied_markdown(HTTP_APIS, FILES, {"lambda": None})
        assert list(applied) == ["standard.md"]
        assert "http-apis#lambda-rule" in applied["standard.md"]
        assert "http-apis#rest-rule" not in applied["standard.md"]
        assert applied_markdown(HTTP_APIS, FILES, {}) == {"standard.md": FILES["standard.md"]}

    def test_unapplied_statements_name_their_facet(self) -> None:
        assert unapplied_statements(HTTP_APIS, FILES, {"gateway": None}) == {"http-rule": "gateway", "lambda-rule": "lambda"}
        assert unapplied_statements(HTTP_APIS, FILES, {"gateway": "http-api", "lambda": None}) == {"rest-rule": "gateway"}


class TestFacetsInForce:
    def test_nothing_selected_or_asserted_is_nothing_in_force(self) -> None:
        check = facets_in_force([a_module("a")], definitions("lambda"))
        assert check.facets == () and check.problems == () and check.notices == ()

    def test_a_selected_facet_records_its_definer(self) -> None:
        check = facets_in_force([a_module("a", conditional_parts=(parts("lambda"),))], definitions("lambda"), [SelectedFacet("lambda")])
        assert check.facets == (FacetInForce("lambda", "uuid-technology-facets", selected=True),)
        assert check.problems == ()

    def test_the_repository_defines_its_own_facets(self) -> None:
        check = facets_in_force([], definitions("local", definer=REPOSITORY_DEFINER), [SelectedFacet("local")])
        assert check.facets[0].defined_by is None

    def test_an_asserted_facet_names_who_asserts_it(self) -> None:
        manifests = [a_module("lambda-handlers", asserts_facets=("lambda",)), a_module("b", conditional_parts=(parts("lambda"),))]
        (facet,) = facets_in_force(manifests, definitions("lambda")).facets
        assert facet.asserted_by == ("uuid-lambda-handlers",) and not facet.selected

    def test_an_undefined_facet_is_refused(self) -> None:
        assert facets_in_force([], {}, [SelectedFacet("lambda")]).problems == (
            "the selection lists the facet lambda, which no facet registry in force (registries/facets.md) defines",
        )
        asserted = facets_in_force([a_module("a", asserts_facets=("lambda",))], {})
        assert asserted.problems[0] == "a asserts the facet lambda, which no facet registry in force (registries/facets.md) defines"

    def test_a_facet_defined_twice_is_refused(self) -> None:
        both = definitions("lambda") | definitions("lambda", definer=REPOSITORY_DEFINER)
        assert facets_in_force([], both).problems == (
            "the facet lambda is defined by the selecting repository and uuid-technology-facets; a facet is defined once",
        )

    def test_a_required_facet_not_in_force_is_refused(self) -> None:
        manifests = [a_module("a", requires_facets=("lambda",))]
        assert facets_in_force(manifests, definitions("lambda")).problems == (
            "a requires the facet lambda, which is not in force; select it, or a standard module that asserts it",
        )
        assert facets_in_force(manifests, definitions("lambda"), [SelectedFacet("lambda")]).problems == ()

    def test_a_part_in_force_needs_the_modules_it_cites(self) -> None:
        manifests = [a_module("a", conditional_parts=(parts("lambda", cites=("aws-lambda",)),))]
        assert facets_in_force(manifests, definitions("lambda")).problems == ()  # not in force: nothing applies
        assert facets_in_force(manifests, definitions("lambda"), [SelectedFacet("lambda")]).problems == (
            "a's conditional parts for the facet lambda cite aws-lambda (uuid-aws-lambda), which is not in force; select it",
        )
        with_cited = [*manifests, a_module("aws-lambda")]
        assert facets_in_force(with_cited, definitions("lambda"), [SelectedFacet("lambda")]).problems == ()

    def test_a_handling_variant_must_be_offered(self) -> None:
        offering = [a_module("a", conditional_parts=(parts("gateway", "rest-api", "http-api"),))]
        assert facets_in_force(offering, definitions("gateway"), [SelectedFacet("gateway", "http-api")]).problems == ()
        assert facets_in_force(offering, definitions("gateway"), [SelectedFacet("gateway", "grpc")]).problems == (
            "the handling variant grpc is chosen for the facet gateway, which a does not offer (it offers rest-api, http-api)",
        )
        plain = [a_module("a", conditional_parts=(parts("gateway"),))]
        assert facets_in_force(plain, definitions("gateway"), [SelectedFacet("gateway", "grpc")]).problems == (
            "the handling variant grpc is chosen for the facet gateway, but no standard module in force offers handling variants for it",
        )

    def test_a_facet_nothing_handles_is_a_notice(self) -> None:
        check = facets_in_force([a_module("a")], definitions("lambda"), [SelectedFacet("lambda")])
        assert check.notices == ("the facet lambda is in force, and no standard module in force has a conditional part for it",)

    def test_a_bundle_lists_a_facet(self) -> None:
        check = facets_in_force([], definitions("gateway"), root_bundled=[(BUNDLE_UUID, "aws", [SelectedFacet("gateway", "rest-api")])])
        (facet,) = check.facets
        assert facet.from_bundle == BUNDLE_UUID and not facet.selected and facet.handling_variant_slug == "rest-api"

    def test_precedence_project_direct_then_root_direct_then_project_bundles_then_root_bundles(self) -> None:
        def choice(**lists: Any) -> str | None:
            check = facets_in_force([], definitions("gateway"), **lists)
            return check.facets[0].handling_variant_slug

        root_bundle = [(BUNDLE_UUID, "aws", [SelectedFacet("gateway", "root-bundle")])]
        project_bundle = [(OTHER_BUNDLE_UUID, "aws-http", [SelectedFacet("gateway", "project-bundle")])]
        assert choice(root_bundled=root_bundle) == "root-bundle"
        assert choice(root_bundled=root_bundle, project_bundled=project_bundle) == "project-bundle"
        assert choice(root_bundled=root_bundle, project_bundled=project_bundle, root_selected=[SelectedFacet("gateway", "root")]) == "root"
        assert (
            choice(
                root_bundled=root_bundle,
                project_bundled=project_bundle,
                root_selected=[SelectedFacet("gateway", "root")],
                project_selected=[SelectedFacet("gateway", "project")],
            )
            == "project"
        )

    def test_two_bundles_choosing_differently_are_refused(self) -> None:
        bundled = [
            (BUNDLE_UUID, "aws", [SelectedFacet("gateway", "rest-api")]),
            (OTHER_BUNDLE_UUID, "aws-http", [SelectedFacet("gateway", "http-api")]),
        ]
        assert (
            facets_in_force([], definitions("gateway"), root_bundled=bundled)
            .problems[0]
            .startswith("the bundles aws and aws-http choose different handling variants for the facet gateway")
        )


class TestCoreCitations:
    def test_a_core_citing_another_modules_part_is_refused(self) -> None:
        citing = (a_module("b", "http-apis"), {"s.md": "Cites `http-apis#lambda-rule`.\n"})
        assert core_citation_problems([(HTTP_APIS, FILES), citing]) == [
            "b's core cites http-apis#lambda-rule (s.md), which http-apis defines only in a conditional part for the facet lambda; "
            "a core cites only core statements"
        ]

    def test_a_core_citing_core_and_a_part_citing_a_part_pass(self) -> None:
        citing = (
            a_module("b", "http-apis"),
            {"s.md": "Cites `http-apis#core-rule`.\n", "conditional-parts/lambda/s.md": "## L\n\nCites `http-apis#lambda-rule`.\n"},
        )
        assert core_citation_problems([(HTTP_APIS, FILES), citing]) == []

    def test_a_modules_own_core_citing_its_part_is_refused(self) -> None:
        files = {**FILES, "other.md": "See `http-apis#rest-rule`.\n"}
        assert len(core_citation_problems([(HTTP_APIS, files)])) == 1


class TestSelectionAndLockEntries:
    def test_entries_in_shape(self) -> None:
        raw = [{"facet_slug": "gateway", "handling_variant_slug": "rest-api"}, {"facet_slug": "lambda"}]
        assert facet_entry_problems(raw) == []
        parsed = parse_facet_entries(raw)
        assert parsed == (SelectedFacet("gateway", "rest-api"), SelectedFacet("lambda"))
        assert render_facet_entries(parsed) == raw

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ([], "facets is a non-empty list of {facet_slug, handling_variant_slug}, the last optional"),
            ([{"slug": "a"}], "facets entry 1 holds facet_slug, and optionally handling_variant_slug"),
            ([{"facet_slug": "A"}], "facets entry 1: facet_slug and handling_variant_slug are slugs"),
            ([{"facet_slug": "a", "handling_variant_slug": "B"}], "facets entry 1: facet_slug and handling_variant_slug are slugs"),
            ([{"facet_slug": "a"}, {"facet_slug": "a"}], "facets names each facet once"),
        ],
    )
    def test_malformed_entries(self, raw: Any, expected: str) -> None:
        assert facet_entry_problems(raw) == [expected]

    def test_the_lock_records_facet_provenance_and_reads_it_back(self) -> None:
        facets = (
            FacetInForce("lambda", FACETS_UUID, asserted_by=(HTTP_UUID,)),
            FacetInForce("gateway", None, selected=True, handling_variant_slug="rest-api"),
            FacetInForce("edge", FACETS_UUID, from_bundle=BUNDLE_UUID),
        )
        lock = Lock(DIGEST, (), facets=facets)
        rendered = render_lock(lock)
        raw = yaml.safe_load(rendered)
        assert [entry["facet_slug"] for entry in raw["facets"]] == ["edge", "gateway", "lambda"]
        assert set(parse_lock(raw).facets) == set(facets)

    def test_a_malformed_locked_facet_is_refused(self) -> None:
        raw = {"selection_sha256": DIGEST, "bundles": [], "modules": [], "facets": [{"facet_slug": "a"}]}
        with pytest.raises(MalformedRecord, match="facets entry 1 holds exactly"):
            parse_lock(raw)


LAMBDA_PART = "standard-modules/http-apis/conditional-parts/handler-host-aws-lambda/standard.md"
HTTP_LAMBDA = "standard-modules/http-apis/conditional-parts/lambda"
HTTP_GATEWAY = "standard-modules/http-apis/conditional-parts/gateway"
HELD_FILES = {
    "standard-modules/technology-facets/module.yaml": "",
    "standard-modules/technology-facets/registries/facets.md": REGISTRY,
    "standard-modules/http-apis/module.yaml": "",
    "standard-modules/http-apis/standard.md": "# Standard\n\n- `http-apis#core-rule` Core.\n",
    LAMBDA_PART: "## When on Lambda\n\n- `http-apis#lambda-rule` L.\n",
}
TECHNOLOGY_FACETS = replace(a_module("technology-facets"), module_uuid=FACETS_UUID)
HELD_HTTP = replace(
    a_module("http-apis"),
    module_uuid=HTTP_UUID,
    requires=(ModuleReference(FACETS_UUID, "technology-facets"),),
    conditional_parts=(parts("handler-host-aws-lambda"),),
)


def held_facets(files: dict[str, str], **manifests: Any) -> list[str]:
    held = {"standard-modules/technology-facets": TECHNOLOGY_FACETS, "standard-modules/http-apis": HELD_HTTP, **manifests}
    return [
        f"{finding.check_id} {finding.path}: {finding.message}" for finding in check_held_facets(held, files.__getitem__, frozenset(files))
    ]


class TestHeldFacetChecks:
    def test_conforming_modules_pass(self) -> None:
        assert held_facets(HELD_FILES) == []

    def test_a_definer_asserts_nothing(self) -> None:
        definer = replace(TECHNOLOGY_FACETS, asserts_facets=("handler-host-aws-lambda",))
        assert held_facets(HELD_FILES, **{"standard-modules/technology-facets": definer}) == [
            "FACET_MANIFEST standard-modules/technology-facets/module.yaml: a standard module that defines facets asserts none "
            "(asserts_facets)"
        ]

    def test_a_facet_named_but_not_defined_where_it_may_be(self) -> None:
        unrelated = replace(HELD_HTTP, requires=(), module_uuid=fixed_uuid(705, 4))
        found = held_facets(HELD_FILES, **{"standard-modules/http-apis": unrelated})
        assert found == [
            "FACET_MANIFEST standard-modules/http-apis/module.yaml: names the facet handler-host-aws-lambda, which neither its own "
            "registries/facets.md nor that of a standard module it requires defines"
        ]

    def test_the_repositorys_own_registry_defines_facets_too(self) -> None:
        unrelated = replace(HELD_HTTP, requires=())
        held = {"standard-modules/http-apis": unrelated}
        files = {key: value for key, value in HELD_FILES.items() if "technology-facets" not in key}
        found = check_held_facets(held, files.__getitem__, frozenset(files), frozenset({"handler-host-aws-lambda"}))
        assert found == []

    def test_a_facet_defined_by_two_held_modules(self) -> None:
        files = {**HELD_FILES, "standard-modules/other/module.yaml": "", "standard-modules/other/registries/facets.md": REGISTRY}
        other = replace(a_module("other"), module_uuid=fixed_uuid(706, 4))
        found = held_facets(files, **{"standard-modules/other": other})
        registry = "FACET_REGISTRY standard-modules/other/registries/facets.md"
        assert f"{registry}: the facet handler-host-aws-lambda is also defined in standard-modules/technology-facets" in found

    def test_a_malformed_registry(self) -> None:
        files = {**HELD_FILES, "standard-modules/technology-facets/registries/facets.md": "| `a` | d | |\n"}
        assert any(line.startswith("FACET_REGISTRY") for line in held_facets(files))


def part_findings(files: dict[str, str], manifest: Any = HELD_HTTP, prefix: str = "standard-modules/http-apis") -> list[str]:
    return [finding.message for finding in check_conditional_part_files(prefix, frozenset(files), files.__getitem__, manifest)]


class TestConditionalPartFiles:
    def test_a_part_extends_a_record_that_exists(self) -> None:
        files = {**HELD_FILES, "standard-modules/http-apis/conditional-parts/handler-host-aws-lambda/missing.md": "## When\n"}
        assert part_findings(files) == ["extends missing.md, which is not a record here"]

    def test_a_part_has_no_front_matter_and_starts_with_a_level_2_heading(self) -> None:
        path = "standard-modules/http-apis/conditional-parts/handler-host-aws-lambda/standard.md"
        assert part_findings({**HELD_FILES, path: "---\na: b\n---\n## When\n"}) == [
            "a conditional part is never a record: it has no front matter"
        ]
        assert part_findings({**HELD_FILES, path: "# When\n"}) == ["a conditional part starts with a level-2 heading naming its condition"]

    def test_a_file_that_is_not_a_part(self) -> None:
        files = {**HELD_FILES, "standard-modules/http-apis/conditional-parts/notes.txt": "x"}
        assert part_findings(files) == ["a file under conditional-parts/ is a Markdown part at {facet}/{record path}"]

    def test_the_tree_and_the_manifest_agree_both_ways(self) -> None:
        files = {**HELD_FILES, "standard-modules/http-apis/conditional-parts/edge/standard.md": "## At the edge\n"}
        assert part_findings(files) == ["conditional_parts names no entry for the facet edge"]
        no_parts = {key: value for key, value in HELD_FILES.items() if "conditional-parts" not in key}
        assert part_findings(no_parts) == [
            "conditional_parts names handler-host-aws-lambda, which has no part under standard-modules/http-apis/conditional-parts/"
        ]

    def test_handling_variants_agree_with_the_manifest(self) -> None:
        manifest = replace(HELD_HTTP, conditional_parts=(parts("handler-host-aws-lambda", "zip", "container"),))
        base = "standard-modules/http-apis/conditional-parts/handler-host-aws-lambda/handling-variants"
        files = {**HELD_FILES, f"{base}/zip/standard.md": "## Zip\n", f"{base}/image/standard.md": "## Image\n"}
        assert part_findings(files, manifest) == [
            "the facet handler-host-aws-lambda lists no handling variant image",
            "the handling variant container of handler-host-aws-lambda has no part",
        ]

    def test_a_repository_takes_parts_but_no_handling_variants(self) -> None:
        files = {
            "use-cases/renew.md": "---\na: b\n---\n# Renew\n",
            "conditional-parts/lambda/use-cases/renew.md": "## On Lambda\n",
            "conditional-parts/lambda/handling-variants/zip/use-cases/renew.md": "## Zip\n",
        }
        assert part_findings(files, None, "") == ["handling variants are offered only in a standard module"]


class TestHeldStatementScopes:
    def statements(self, files: dict[str, str], *manifests: Any) -> list[str]:
        held = {f"standard-modules/{manifest.module_slug}": manifest for manifest in manifests}
        markdown: dict[str, dict[str, str]] = {}
        for path, text in files.items():
            root, _, relative = path.partition("/")[2].partition("/")
            markdown.setdefault(f"standard-modules/{root}", {})[relative] = text
        return [f"{finding.path}: {finding.message}" for finding in check_held_statements(held, markdown)]

    def test_a_core_cites_only_core(self) -> None:
        files = {
            "standard-modules/http-apis/standard.md": "- `http-apis#core-rule` Core. See `http-apis#lambda-rule`.\n",
            f"{HTTP_LAMBDA}/standard.md": "## L\n\n- `http-apis#lambda-rule` L.\n",
        }
        found = self.statements(files, HTTP_APIS)
        assert found == [
            "standard-modules/http-apis/standard.md: cites http-apis#lambda-rule from the core, but it is defined in a conditional part "
            "that does not always apply with it; a core cites only core statements, and a part only the core and the parts for its facet"
        ]

    def test_a_part_cites_the_core_and_its_own_facets_parts(self) -> None:
        files = {
            "standard-modules/http-apis/standard.md": "- `http-apis#core-rule` Core.\n",
            f"{HTTP_LAMBDA}/standard.md": "## L\n\n- `http-apis#lambda-rule` L. `http-apis#core-rule`\n",
            f"{HTTP_LAMBDA}/other.md": "## L\n\nSee `http-apis#lambda-rule`.\n",
            "standard-modules/http-apis/other.md": "# Other\n",
        }
        assert self.statements(files, HTTP_APIS) == []

    def test_a_part_never_cites_another_facets_part(self) -> None:
        files = {
            "standard-modules/http-apis/standard.md": "- `http-apis#core-rule` Core.\n",
            f"{HTTP_LAMBDA}/standard.md": "## L\n\n- `http-apis#lambda-rule` L. `http-apis#rest-rule`\n",
            f"{HTTP_GATEWAY}/handling-variants/rest-api/standard.md": "## R\n\n- `http-apis#rest-rule` R.\n",
        }
        found = self.statements(files, HTTP_APIS)
        assert len(found) == 1 and "from a conditional part for the facet lambda" in found[0]

    def test_a_part_cites_the_modules_its_entry_names(self) -> None:
        citing = a_module("b", conditional_parts=(parts("lambda", cites=("http-apis",)),))
        files = {
            "standard-modules/http-apis/standard.md": "- `http-apis#core-rule` Core.\n",
            f"{HTTP_LAMBDA}/standard.md": "## L\n\n- `http-apis#lambda-rule` L.\n",
            "standard-modules/b/standard.md": "# B\n",
            "standard-modules/b/conditional-parts/lambda/standard.md": "## L\n\nSee `http-apis#lambda-rule`.\n",
        }
        assert self.statements(files, HTTP_APIS, citing) == []
        files["standard-modules/b/standard.md"] = "# B\n\nSee `http-apis#core-rule`.\n"
        found = self.statements(files, HTTP_APIS, citing)
        assert found == [
            "standard-modules/b/standard.md: cites http-apis#core-rule; a standard module cites only itself or one it requires "
            "directly, and a conditional part also the modules its facet's entry names in cites_modules"
        ]


class TestModuleIndexLeavesPartsOut:
    def test_a_walk_skips_only_the_named_top_level_directory(self, tmp_path: Path) -> None:
        for relative in ("standard.md", "conditional-parts/lambda/standard.md", "records/conditional-parts/note.md"):
            (tmp_path / relative).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / relative).write_text("x", encoding="utf-8")
        assert _walk(tmp_path, ("conditional-parts",)) == {"standard.md", "records/conditional-parts/note.md"}
        assert "conditional-parts/lambda/standard.md" in _walk(tmp_path)
