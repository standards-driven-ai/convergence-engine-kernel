"""Facet types, facet instances and conditional parts: the manifest keys, the facet registry, which parts apply, the facet
instances in force and their rules, the selection, bundle and lock entries, and the lint checks over held standard modules
and a repository's own parts. Pure rules, each with its negative."""

from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.context_retrieval.index import _walk
from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.lint.module_checks import check_conditional_part_files, check_held_facets, check_held_statements
from convergence_engine_kernel.modules.facets import (
    REPOSITORY_DEFINER,
    FacetInstanceDefinition,
    FacetInstanceInForce,
    FacetRegistry,
    FacetTypeDefinition,
    PartLocation,
    SelectedFacetInstance,
    applied_markdown,
    applied_part_paths,
    applied_paths,
    core_citation_problems,
    document_with_parts,
    facet_instances_in_force,
    facet_registry_problems,
    is_core_path,
    parse_facet_registry,
    part_location,
    unapplied_statements,
)
from convergence_engine_kernel.modules.manifest import ConditionalParts, ModuleReference
from convergence_engine_kernel.modules.selection import (
    Lock,
    facet_instance_entry_problems,
    parse_facet_instance_entries,
    parse_lock,
    render_facet_instance_entries,
    render_lock,
)
from tests.conftest import fixed_uuid
from tests.test_module_dependencies import a_module
from tests.test_module_manifest import OTHER_UUID, problems_with

REGISTRY = """# Facets

## `handler-host`

Where a handler's code runs.

| Facet instance | Definition | Membership test |
| --- | --- | --- |
| `handler-host-aws-lambda` | A handler runs on AWS Lambda. | Does this handler run on Lambda? |
| `handler-host-container` | A handler runs in a long-lived container. | Does this handler run in a container? |

## `payload-format`

The format an API's request and response bodies are written in.

| Facet instance | Definition | Membership test |
| --- | --- | --- |
| `payload-format-json` | Bodies are JSON. | Is this API's body JSON? |
"""
DIGEST = "a" * 64
HTTP_UUID = fixed_uuid(701, 4)
FACETS_UUID = fixed_uuid(702, 4)
BUNDLE_UUID = fixed_uuid(703, 4)
OTHER_BUNDLE_UUID = fixed_uuid(704, 4)


def definitions(*instances: str, definer: str = "uuid-technology-facets") -> dict[str, FacetRegistry]:
    """A registry defining each instance, its facet type taken as the instance's first word."""
    types = dict.fromkeys(instance.split("-")[0] for instance in instances)
    return {
        definer: FacetRegistry(
            tuple(FacetTypeDefinition(facet_type, "d", definer) for facet_type in types),
            tuple(FacetInstanceDefinition(instance, instance.split("-")[0], "d", "t", definer) for instance in instances),
        )
    }


def parts(instance: str, cites: tuple[str, ...] = ()) -> ConditionalParts:
    return ConditionalParts(instance, tuple(ModuleReference(f"uuid-{slug}", slug) for slug in cites))


def selected(*instances: str) -> list[SelectedFacetInstance]:
    return [SelectedFacetInstance(instance) for instance in instances]


class TestManifestKeys:
    def entry(self, **changes: Any) -> dict[str, Any]:
        return {"facet_instance_slug": "handler-host-aws-lambda", **changes}

    def test_facet_keys_in_shape_have_no_problems(self) -> None:
        assert (
            problems_with(
                asserts_facet_instances=["handler-host-aws-lambda"],
                requires_facet_instances=["payload-format-json"],
                conditional_parts=[
                    self.entry(cites_modules=[{"module_uuid": OTHER_UUID, "module_slug": "aws-lambda"}]),
                    self.entry(facet_instance_slug="payload-format-json"),
                ],
            )
            == []
        )

    @pytest.mark.parametrize("key", ["asserts_facet_instances", "requires_facet_instances"])
    @pytest.mark.parametrize("value", [[], "handler-host-aws-lambda", ["Not A Slug"], ["a", "a"]])
    def test_a_facet_instance_list_is_distinct_slugs(self, key: str, value: Any) -> None:
        assert problems_with(**{key: value}) == [f"{key} is a non-empty list of distinct facet instance slugs"]

    def test_the_old_key_names_are_refused(self) -> None:
        assert problems_with(asserts_facets=["a"])[0].startswith("missing keys none; unknown keys ['asserts_facets']")

    def test_a_facet_instance_both_asserted_and_required(self) -> None:
        assert problems_with(asserts_facet_instances=["a"], requires_facet_instances=["a"]) == [
            "a standard module that asserts a facet instance does not also require it (a)"
        ]

    def test_conditional_parts_is_a_list_of_entries(self) -> None:
        assert problems_with(conditional_parts=[]) == [
            "conditional_parts is a non-empty list of {facet_instance_slug, cites_modules}, the last optional"
        ]
        assert problems_with(conditional_parts=[{"facet_slug": "a"}]) == [
            "conditional_parts entry 1 holds facet_instance_slug, and optionally cites_modules"
        ]
        assert problems_with(conditional_parts=[self.entry(handling_variants=[])]) == [
            "conditional_parts entry 1 holds facet_instance_slug, and optionally cites_modules"
        ]

    def test_each_facet_instance_once(self) -> None:
        assert problems_with(conditional_parts=[self.entry(), self.entry()]) == ["conditional_parts names each facet instance once"]

    def test_a_part_never_names_its_own_module(self) -> None:
        own_uuid = "fe79bf28-0019-49a1-aeef-c8c23ff08628"  # the use-case manifest's
        found = problems_with(conditional_parts=[self.entry(cites_modules=[{"module_uuid": own_uuid, "module_slug": "use-case"}])])
        assert found == ["conditional_parts entry 1: a conditional part cites its own standard module without naming it in cites_modules"]


class TestFacetRegistry:
    def test_types_and_their_instances_are_read(self) -> None:
        registry, problems = facet_registry_problems(REGISTRY)
        assert problems == []
        assert [(facet_type.facet_type_slug, facet_type.definition) for facet_type in registry.facet_types] == [
            ("handler-host", "Where a handler's code runs."),
            ("payload-format", "The format an API's request and response bodies are written in."),
        ]
        assert [(row.facet_instance_slug, row.facet_type_slug) for row in registry.facet_instances] == [
            ("handler-host-aws-lambda", "handler-host"),
            ("handler-host-container", "handler-host"),
            ("payload-format-json", "payload-format"),
        ]
        assert registry.facet_instances[0].membership_test == "Does this handler run on Lambda?"

    def test_an_instance_is_named_for_its_type(self) -> None:
        text = "## `payload-format`\n\nFormats.\n\n| `json` | d | t |\n"
        assert facet_registry_problems(text)[1] == [
            "the facet instance `json` is not `payload-format-{value}`, a slug naming its facet type"
        ]

    def test_an_instance_under_no_type(self) -> None:
        assert facet_registry_problems("| `payload-format-json` | d | t |\n")[1] == [
            "the facet instance payload-format-json is listed under no facet type: list it under its type's `## ` heading"
        ]

    def test_a_row_needs_a_definition_and_a_membership_test(self) -> None:
        text = "## `payload-format`\n\nFormats.\n\n| `payload-format-json` | Bodies are JSON. | |\n"
        assert facet_registry_problems(text)[1] == [
            "the row for payload-format-json holds the facet instance, a definition and a membership test"
        ]

    def test_a_type_needs_a_definition_and_an_instance(self) -> None:
        assert facet_registry_problems("## `payload-format`\n\n| `payload-format-json` | d | t |\n")[1] == [
            "the facet type payload-format has no definition: a paragraph below its heading"
        ]
        assert facet_registry_problems("## `payload-format`\n\nFormats.\n")[1] == ["the facet type payload-format lists no facet instance"]

    def test_a_type_is_a_slug(self) -> None:
        assert facet_registry_problems("## `Payload_Format`\n\nFormats.\n")[1] == [
            "the facet type `Payload_Format` is not a slug: lowercase words joined by hyphens"
        ]

    def test_types_and_instances_defined_twice(self) -> None:
        once = "## `payload-format`\n\nFormats.\n\n| `payload-format-json` | d | t |\n| `payload-format-json` | d | t |\n"
        assert facet_registry_problems(once)[1] == ["the facet instance payload-format-json is defined twice"]
        assert "the facet type payload-format is defined twice" in facet_registry_problems(once + once)[1]

    def test_an_empty_registry(self) -> None:
        assert facet_registry_problems("# Facets\n")[1] == ["a facet registry defines at least one facet type, with its facet instances"]

    def test_parsing_labels_the_rows_and_refuses_problems(self) -> None:
        parsed = parse_facet_registry(REGISTRY, "here")
        assert {row.defined_in for row in parsed.facet_types} | {row.defined_in for row in parsed.facet_instances} == {"here"}
        with pytest.raises(MalformedDocument, match="there: a facet registry defines at least one facet type"):
            parse_facet_registry("", "there")


class TestPartPaths:
    @pytest.mark.parametrize(
        ("path", "expected"),
        [
            ("conditional-parts/a/standard.md", PartLocation("a", "standard.md")),
            ("conditional-parts/a/sub/standard.md", PartLocation("a", "sub/standard.md")),
            ("conditional-parts/a", None),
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
    "conditional-parts/handler-host-aws-lambda/standard.md": "## When a handler runs on Lambda\n\n- `http-apis#lambda-rule` Lambda.\n",
    "conditional-parts/paging-style-cursor/standard.md": "## When paging by cursor\n\n- `http-apis#cursor-rule` Cursor.\n",
    "conditional-parts/paging-style-offset/standard.md": "## When paging by offset\n\n- `http-apis#offset-rule` Offset.\n",
}
HTTP_APIS = a_module(
    "http-apis",
    conditional_parts=(parts("handler-host-aws-lambda"), parts("paging-style-cursor"), parts("paging-style-offset")),
)


class TestAppliedText:
    def test_no_instance_in_force_applies_no_part(self) -> None:
        assert applied_part_paths(FILES, set()) == ()
        assert applied_paths(FILES, set()) == ("standard.md",)

    def test_each_instance_in_force_applies_its_parts(self) -> None:
        assert applied_part_paths(FILES, {"handler-host-aws-lambda", "paging-style-cursor"}) == (
            "conditional-parts/handler-host-aws-lambda/standard.md",
            "conditional-parts/paging-style-cursor/standard.md",
        )

    def test_two_instances_of_one_type_apply_together(self) -> None:
        assert applied_part_paths(FILES, {"paging-style-cursor", "paging-style-offset"}) == (
            "conditional-parts/paging-style-cursor/standard.md",
            "conditional-parts/paging-style-offset/standard.md",
        )

    def test_a_part_is_appended_under_its_heading_with_a_note(self) -> None:
        text = document_with_parts("# Standard\n\nCore.\n", [(PartLocation("lambda", "standard.md"), "## When on Lambda\n\nRule.\n")])
        assert text == (
            "# Standard\n\nCore.\n\n## When on Lambda\n\n*Conditional part, in force while the facet instance `lambda` is.*\n\nRule.\n"
        )

    def test_applied_markdown_holds_only_core_paths(self) -> None:
        applied = applied_markdown(FILES, {"handler-host-aws-lambda"})
        assert list(applied) == ["standard.md"]
        assert "http-apis#lambda-rule" in applied["standard.md"] and "http-apis#cursor-rule" not in applied["standard.md"]
        assert applied_markdown(FILES, set()) == {"standard.md": FILES["standard.md"]}

    def test_unapplied_statements_name_their_facet_instance(self) -> None:
        assert unapplied_statements(HTTP_APIS, FILES, {"paging-style-cursor"}) == {
            "lambda-rule": "handler-host-aws-lambda",
            "offset-rule": "paging-style-offset",
        }


class TestFacetInstancesInForce:
    def test_nothing_selected_or_asserted_is_nothing_in_force(self) -> None:
        check = facet_instances_in_force([a_module("a")], definitions("lambda-x"))
        assert check.facet_instances == () and check.problems == () and check.notices == ()

    def test_a_selected_instance_records_its_type_and_definer(self) -> None:
        manifests = [a_module("a", conditional_parts=(parts("handler-x"),))]
        check = facet_instances_in_force(manifests, definitions("handler-x"), selected("handler-x"))
        assert check.facet_instances == (FacetInstanceInForce("handler-x", "handler", "uuid-technology-facets", selected=True),)
        assert check.problems == ()

    def test_the_repository_defines_its_own(self) -> None:
        check = facet_instances_in_force([], definitions("local-x", definer=REPOSITORY_DEFINER), selected("local-x"))
        assert check.facet_instances[0].defined_by is None and check.facet_instances[0].facet_type_slug == "local"

    def test_an_asserted_instance_names_who_asserts_it(self) -> None:
        manifests = [
            a_module("lambda-handlers", asserts_facet_instances=("handler-x",)),
            a_module("b", conditional_parts=(parts("handler-x"),)),
        ]
        (instance,) = facet_instances_in_force(manifests, definitions("handler-x")).facet_instances
        assert instance.asserted_by == ("uuid-lambda-handlers",) and not instance.selected

    def test_several_instances_of_one_type_are_in_force_together(self) -> None:
        manifests = [a_module("a", conditional_parts=(parts("paging-cursor"), parts("paging-offset")))]
        check = facet_instances_in_force(
            manifests, definitions("paging-cursor", "paging-offset"), selected("paging-cursor", "paging-offset")
        )
        assert [instance.facet_instance_slug for instance in check.facet_instances] == ["paging-cursor", "paging-offset"]
        assert check.problems == ()

    def test_an_undefined_instance_is_refused(self) -> None:
        assert facet_instances_in_force([], {}, selected("handler-x")).problems == (
            "the selection lists the facet instance handler-x, which no facet registry in force (registries/facets.md) defines",
        )
        asserted = facet_instances_in_force([a_module("a", asserts_facet_instances=("handler-x",))], {})
        assert (
            asserted.problems[0]
            == "a asserts the facet instance handler-x, which no facet registry in force (registries/facets.md) defines"
        )
        bundled = facet_instances_in_force([], {}, root_bundled=[(BUNDLE_UUID, selected("handler-x"))])
        assert bundled.problems[0].startswith("a bundle lists the facet instance handler-x")

    def test_a_facet_type_defined_twice_is_refused(self) -> None:
        both = definitions("handler-x") | definitions("handler-y", definer=REPOSITORY_DEFINER)
        assert facet_instances_in_force([], both).problems == (
            "the facet type handler is defined by the selecting repository and uuid-technology-facets; a facet type is defined once",
        )

    def test_a_facet_instance_defined_twice_is_refused_though_each_type_is_once(self) -> None:
        # `handler` + `host-aws-lambda` and `handler-host` + `aws-lambda` name one instance from two types
        module_definitions = {
            "uuid-a": FacetRegistry(
                (FacetTypeDefinition("handler", "d", "uuid-a"),),
                (FacetInstanceDefinition("handler-host-aws-lambda", "handler", "d", "t", "uuid-a"),),
            )
        }
        repository_definitions = {
            REPOSITORY_DEFINER: FacetRegistry(
                (FacetTypeDefinition("handler-host", "d", REPOSITORY_DEFINER),),
                (FacetInstanceDefinition("handler-host-aws-lambda", "handler-host", "d", "t", REPOSITORY_DEFINER),),
            )
        }
        assert facet_instances_in_force([], module_definitions | repository_definitions).problems == (
            "the facet instance handler-host-aws-lambda is defined by the selecting repository and uuid-a; "
            "a facet instance is defined once",
        )
        assert facet_instances_in_force([], module_definitions).problems == ()

    def test_a_required_instance_not_in_force_is_refused(self) -> None:
        manifests = [a_module("a", requires_facet_instances=("handler-x",))]
        assert facet_instances_in_force(manifests, definitions("handler-x")).problems == (
            "a requires the facet instance handler-x, which is not in force; select it, or a standard module that asserts it",
        )
        assert facet_instances_in_force(manifests, definitions("handler-x"), selected("handler-x")).problems == ()

    def test_a_part_in_force_needs_the_modules_it_cites(self) -> None:
        manifests = [a_module("a", conditional_parts=(parts("handler-x", cites=("aws-lambda",)),))]
        assert facet_instances_in_force(manifests, definitions("handler-x")).problems == ()  # not in force: nothing applies
        assert facet_instances_in_force(manifests, definitions("handler-x"), selected("handler-x")).problems == (
            "a's conditional parts for the facet instance handler-x cite aws-lambda (uuid-aws-lambda), which is not in force; select it",
        )
        with_cited = [*manifests, a_module("aws-lambda")]
        assert facet_instances_in_force(with_cited, definitions("handler-x"), selected("handler-x")).problems == ()

    def test_an_instance_nothing_handles_is_a_notice(self) -> None:
        check = facet_instances_in_force([a_module("a")], definitions("handler-x"), selected("handler-x"))
        assert check.notices == ("the facet instance handler-x is in force, and no standard module in force has a conditional part for it",)

    def test_a_bundle_lists_an_instance_unless_a_selection_does(self) -> None:
        bundled = [(BUNDLE_UUID, selected("handler-x")), (OTHER_BUNDLE_UUID, selected("handler-x"))]
        (instance,) = facet_instances_in_force([], definitions("handler-x"), root_bundled=bundled).facet_instances
        assert instance.from_bundle == BUNDLE_UUID and not instance.selected
        (direct,) = facet_instances_in_force(
            [], definitions("handler-x"), project_selected=selected("handler-x"), root_bundled=bundled
        ).facet_instances
        assert direct.selected and direct.from_bundle is None

    def test_a_project_bundle_is_named_before_a_root_bundle(self) -> None:
        check = facet_instances_in_force(
            [],
            definitions("handler-x"),
            root_bundled=[(BUNDLE_UUID, selected("handler-x"))],
            project_bundled=[(OTHER_BUNDLE_UUID, selected("handler-x"))],
        )
        assert check.facet_instances[0].from_bundle == OTHER_BUNDLE_UUID


class TestCoreCitations:
    def test_a_core_citing_another_modules_part_is_refused(self) -> None:
        citing = (a_module("b", "http-apis"), {"s.md": "Cites `http-apis#lambda-rule`.\n"})
        assert core_citation_problems([(HTTP_APIS, FILES), citing]) == [
            "b's core cites http-apis#lambda-rule (s.md), which http-apis defines only in a conditional part for the facet instance "
            "handler-host-aws-lambda; a core cites only core statements"
        ]

    def test_a_core_citing_core_and_a_part_citing_a_part_pass(self) -> None:
        citing = (
            a_module("b", "http-apis"),
            {
                "s.md": "Cites `http-apis#core-rule`.\n",
                "conditional-parts/handler-host-aws-lambda/s.md": "## L\n\nCites `http-apis#lambda-rule`.\n",
            },
        )
        assert core_citation_problems([(HTTP_APIS, FILES), citing]) == []

    def test_a_modules_own_core_citing_its_part_is_refused(self) -> None:
        files = {**FILES, "other.md": "See `http-apis#cursor-rule`.\n"}
        assert len(core_citation_problems([(HTTP_APIS, files)])) == 1


class TestSelectionAndLockEntries:
    def test_entries_in_shape(self) -> None:
        raw = [{"facet_instance_slug": "payload-format-json"}, {"facet_instance_slug": "handler-host-aws-lambda"}]
        assert facet_instance_entry_problems(raw) == []
        parsed = parse_facet_instance_entries(raw)
        assert parsed == (SelectedFacetInstance("payload-format-json"), SelectedFacetInstance("handler-host-aws-lambda"))
        assert render_facet_instance_entries(parsed) == raw

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ([], "facet_instances is a non-empty list of {facet_instance_slug}"),
            ([{"facet_slug": "a"}], "facet_instances entry 1 holds exactly facet_instance_slug"),
            ([{"facet_instance_slug": "a", "handling_variant_slug": "b"}], "facet_instances entry 1 holds exactly facet_instance_slug"),
            ([{"facet_instance_slug": "A"}], "facet_instances entry 1: facet_instance_slug is a slug"),
            ([{"facet_instance_slug": "a"}, {"facet_instance_slug": "a"}], "facet_instances names each facet instance once"),
        ],
    )
    def test_malformed_entries(self, raw: Any, expected: str) -> None:
        assert facet_instance_entry_problems(raw) == [expected]

    def test_the_lock_records_provenance_and_reads_it_back(self) -> None:
        instances = (
            FacetInstanceInForce("handler-host-aws-lambda", "handler-host", FACETS_UUID, asserted_by=(HTTP_UUID,)),
            FacetInstanceInForce("payload-format-json", "payload-format", None, selected=True),
            FacetInstanceInForce("edge-cdn", "edge", FACETS_UUID, from_bundle=BUNDLE_UUID),
        )
        raw = yaml.safe_load(render_lock(Lock(DIGEST, (), facet_instances=instances)))
        assert [entry["facet_instance_slug"] for entry in raw["facet_instances"]] == [
            "edge-cdn",
            "handler-host-aws-lambda",
            "payload-format-json",
        ]
        assert list(raw["facet_instances"][0]) == [
            "facet_instance_slug",
            "facet_type_slug",
            "defined_by",
            "selected",
            "from_bundle",
            "asserted_by",
        ]
        assert set(parse_lock(raw).facet_instances) == set(instances)

    def test_a_malformed_locked_instance_is_refused(self) -> None:
        raw = {"selection_sha256": DIGEST, "bundles": [], "modules": [], "facet_instances": [{"facet_instance_slug": "a"}]}
        with pytest.raises(MalformedDocument, match="facet_instances entry 1 holds exactly"):
            parse_lock(raw)
        instance = FacetInstanceInForce("edge-cdn", "edge", None, selected=True)
        entry = yaml.safe_load(render_lock(Lock(DIGEST, (), facet_instances=(instance,))))["facet_instances"][0]
        raw["facet_instances"] = [{**entry, "facet_type_slug": None}]
        with pytest.raises(MalformedDocument, match="facet_type_slug"):
            parse_lock(raw)


LAMBDA_PART = "standard-modules/http-apis/conditional-parts/handler-host-aws-lambda/standard.md"
HTTP_PARTS = "standard-modules/http-apis/conditional-parts"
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
        definer = replace(TECHNOLOGY_FACETS, asserts_facet_instances=("handler-host-aws-lambda",))
        assert held_facets(HELD_FILES, **{"standard-modules/technology-facets": definer}) == [
            "FACET_MANIFEST standard-modules/technology-facets/module.yaml: a standard module that defines facets asserts no facet "
            "instance (asserts_facet_instances)"
        ]

    def test_an_instance_named_but_not_defined_where_it_may_be(self) -> None:
        unrelated = replace(HELD_HTTP, requires=(), module_uuid=fixed_uuid(705, 4))
        assert held_facets(HELD_FILES, **{"standard-modules/http-apis": unrelated}) == [
            "FACET_MANIFEST standard-modules/http-apis/module.yaml: names the facet instance handler-host-aws-lambda, which neither "
            "its own registries/facets.md nor that of a standard module it requires defines"
        ]

    def test_the_repositorys_own_registry_defines_instances_too(self) -> None:
        held = {"standard-modules/http-apis": replace(HELD_HTTP, requires=())}
        files = {key: value for key, value in HELD_FILES.items() if "technology-facets" not in key}
        assert check_held_facets(held, files.__getitem__, frozenset(files), frozenset({"handler-host-aws-lambda"})) == []

    def test_types_and_instances_defined_by_two_held_modules(self) -> None:
        files = {**HELD_FILES, "standard-modules/other/module.yaml": "", "standard-modules/other/registries/facets.md": REGISTRY}
        found = held_facets(files, **{"standard-modules/other": replace(a_module("other"), module_uuid=fixed_uuid(706, 4))})
        registry = "FACET_REGISTRY standard-modules/other/registries/facets.md"
        assert f"{registry}: the facet type handler-host is also defined in standard-modules/technology-facets" in found
        assert f"{registry}: the facet instance handler-host-aws-lambda is also defined in standard-modules/technology-facets" in found

    def test_a_malformed_registry(self) -> None:
        files = {**HELD_FILES, "standard-modules/technology-facets/registries/facets.md": "## `a`\n\nA.\n"}
        assert any(line.startswith("FACET_REGISTRY") for line in held_facets(files))


def part_findings(files: dict[str, str], manifest: Any = HELD_HTTP, prefix: str = "standard-modules/http-apis") -> list[str]:
    return [finding.message for finding in check_conditional_part_files(prefix, frozenset(files), files.__getitem__, manifest)]


class TestConditionalPartFiles:
    def test_a_part_extends_a_document_that_exists(self) -> None:
        files = {**HELD_FILES, f"{HTTP_PARTS}/handler-host-aws-lambda/missing.md": "## When\n"}
        assert part_findings(files) == ["extends missing.md, which is not a document here"]

    def test_a_part_has_no_front_matter_and_starts_with_a_level_2_heading(self) -> None:
        assert part_findings({**HELD_FILES, LAMBDA_PART: "---\na: b\n---\n## When\n"}) == [
            "a conditional part is never a governed document: it has no front matter"
        ]
        assert part_findings({**HELD_FILES, LAMBDA_PART: "# When\n"}) == [
            "a conditional part starts with a level-2 heading naming its condition"
        ]

    def test_a_file_that_is_not_a_part(self) -> None:
        files = {**HELD_FILES, f"{HTTP_PARTS}/notes.txt": "x"}
        assert part_findings(files) == ["a file under conditional-parts/ is a Markdown part at {facet_instance_slug}/{document path}"]

    def test_the_tree_and_the_manifest_agree_both_ways(self) -> None:
        files = {**HELD_FILES, f"{HTTP_PARTS}/edge-cdn/standard.md": "## At the edge\n"}
        assert part_findings(files) == ["conditional_parts names no entry for the facet instance edge-cdn"]
        no_parts = {key: value for key, value in HELD_FILES.items() if "conditional-parts" not in key}
        assert part_findings(no_parts) == [
            "conditional_parts names handler-host-aws-lambda, which has no part under standard-modules/http-apis/conditional-parts/"
        ]

    def test_a_repository_takes_parts_of_its_own_documents(self) -> None:
        files = {"use-cases/renew.md": "---\na: b\n---\n# Renew\n", "conditional-parts/handler-x/use-cases/renew.md": "## On Lambda\n"}
        assert part_findings(files, None, "") == []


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
            f"{HTTP_PARTS}/handler-host-aws-lambda/standard.md": "## L\n\n- `http-apis#lambda-rule` L.\n",
        }
        assert self.statements(files, HTTP_APIS) == [
            "standard-modules/http-apis/standard.md: cites http-apis#lambda-rule from the core, but it is defined in a conditional part "
            "that does not always apply with it; a core cites only core statements, and a part only the core and the parts for its "
            "facet instance"
        ]

    def test_a_part_cites_the_core_and_its_own_instances_parts(self) -> None:
        files = {
            "standard-modules/http-apis/standard.md": "- `http-apis#core-rule` Core.\n",
            f"{HTTP_PARTS}/handler-host-aws-lambda/standard.md": "## L\n\n- `http-apis#lambda-rule` L. `http-apis#core-rule`\n",
            f"{HTTP_PARTS}/handler-host-aws-lambda/other.md": "## L\n\nSee `http-apis#lambda-rule`.\n",
            "standard-modules/http-apis/other.md": "# Other\n",
        }
        assert self.statements(files, HTTP_APIS) == []

    def test_a_part_never_cites_another_instances_part(self) -> None:
        files = {
            "standard-modules/http-apis/standard.md": "- `http-apis#core-rule` Core.\n",
            f"{HTTP_PARTS}/paging-style-cursor/standard.md": "## C\n\n- `http-apis#cursor-rule` C. `http-apis#offset-rule`\n",
            f"{HTTP_PARTS}/paging-style-offset/standard.md": "## O\n\n- `http-apis#offset-rule` O.\n",
        }
        found = self.statements(files, HTTP_APIS)
        assert len(found) == 1 and "from a conditional part for the facet instance paging-style-cursor" in found[0]

    def test_a_part_cites_the_modules_its_entry_names(self) -> None:
        citing = a_module("b", conditional_parts=(parts("handler-host-aws-lambda", cites=("http-apis",)),))
        files = {
            "standard-modules/http-apis/standard.md": "- `http-apis#core-rule` Core.\n",
            f"{HTTP_PARTS}/handler-host-aws-lambda/standard.md": "## L\n\n- `http-apis#lambda-rule` L.\n",
            "standard-modules/b/standard.md": "# B\n",
            "standard-modules/b/conditional-parts/handler-host-aws-lambda/standard.md": "## L\n\nSee `http-apis#lambda-rule`.\n",
        }
        assert self.statements(files, HTTP_APIS, citing) == []
        files["standard-modules/b/standard.md"] = "# B\n\nSee `http-apis#core-rule`.\n"
        assert self.statements(files, HTTP_APIS, citing) == [
            "standard-modules/b/standard.md: cites http-apis#core-rule; a standard module cites only itself or one it requires "
            "directly, and a conditional part also the modules its facet instance's entry names in cites_modules"
        ]


class TestModuleIndexLeavesPartsOut:
    def test_a_walk_skips_only_the_named_top_level_directory(self, tmp_path: Path) -> None:
        for relative in ("standard.md", "conditional-parts/handler-x/standard.md", "records/conditional-parts/note.md"):
            (tmp_path / relative).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / relative).write_text("x", encoding="utf-8")
        assert _walk(tmp_path, ("conditional-parts",)) == {"standard.md", "records/conditional-parts/note.md"}
        assert "conditional-parts/handler-x/standard.md" in _walk(tmp_path)
