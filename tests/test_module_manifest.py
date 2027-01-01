"""A standard module's manifest: the use-case fixture's passes, and every rule has its negative."""

from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.kernel_data import read_vocabulary
from convergence_engine_kernel.modules.manifest import (
    ProvidedType,
    TypeFulfilment,
    is_module_relative_path,
    manifest_problems,
    parse_manifest,
    release_version,
)
from tests.conftest import fixed_uuid

USE_CASE_MANIFEST = (
    Path(__file__).parent / "fixtures/standard-modules/standards-repository/standard-modules/result-kind/use-case/module.yaml"
)
STANDINGS = read_vocabulary("standings")
OTHER_UUID = fixed_uuid(501, 4)


def use_case_raw() -> dict[str, Any]:
    raw: dict[str, Any] = yaml.safe_load(USE_CASE_MANIFEST.read_text(encoding="utf-8"))
    return raw


def problems_with(**changes: Any) -> list[str]:
    raw = use_case_raw()
    for key, value in changes.items():
        if value is None:
            raw.pop(key, None)
        else:
            raw[key] = value
    return manifest_problems(raw, STANDINGS)


def a_provider(**changes: Any) -> dict[str, Any]:
    provider: dict[str, Any] = {
        "provider_slug": "sample",
        "provider_api_version": 1,
        "python_path": "checks",
        "entry_point": "sample_checks:check_records",
        "check_ids": ["SAMPLE_CHECK"],
    }
    provider.update(changes)
    return provider


class TestTheUseCaseManifest:
    def test_has_no_problems(self) -> None:
        assert manifest_problems(use_case_raw(), STANDINGS) == []

    def test_parses_what_it_provides(self) -> None:
        manifest = parse_manifest(use_case_raw())
        assert (manifest.module_slug, manifest.standing) == ("use-case", "draft")
        assert manifest.defines_result_kind == "use-case"
        assert manifest.record_kinds == "record-kinds.yaml"
        assert manifest.templates == ("templates/use-case.template.md",)
        (provider,) = manifest.check_providers
        assert provider.import_name == "use_case_checks.handlers.engine_lint"
        assert provider.function_name == "check_records"
        assert provider.program == "checks/src/use_case_checks/handlers/engine_lint.py"
        assert "USE_CASE_VERSIONS" in provider.check_ids
        assert manifest.provided_paths() == ("record-kinds.yaml", "templates/use-case.template.md", provider.program)


class TestIdentity:
    def test_not_a_mapping(self) -> None:
        assert manifest_problems(["module_slug"], STANDINGS) == ["a standard module manifest is a YAML mapping"]

    @pytest.mark.parametrize("key", ["module_uuid", "module_slug", "module_name", "module_purpose", "standing"])
    def test_every_identity_key_is_required(self, key: str) -> None:
        assert any("missing keys" in problem and key in problem for problem in problems_with(**{key: None}))

    def test_unknown_key(self) -> None:
        assert any("unknown keys ['status']" in problem for problem in problems_with(status="draft"))

    def test_a_format_integer_from_an_older_shape_is_refused_naming_the_migrate_command(self) -> None:
        [problem] = problems_with(manifest_version=1)
        assert "unknown keys ['manifest_version']" in problem and "uv run --frozen engine-migrate" in problem

    def test_a_version_number_is_never_in_the_manifest(self) -> None:
        assert any("unknown keys ['module_version']" in problem for problem in problems_with(module_version="0.1.0"))

    @pytest.mark.parametrize("value", ["not-a-uuid", fixed_uuid(5, 7), "FE79BF28-0019-49A1-AEEF-C8C23FF08628"])
    def test_uuid_is_a_lowercase_version_4(self, value: str) -> None:
        assert any("module_uuid" in problem for problem in problems_with(module_uuid=value))

    @pytest.mark.parametrize("value", ["Use-Case", "use_case", "-use-case", ""])
    def test_slug_is_hyphenated_words(self, value: str) -> None:
        assert any("module_slug" in problem for problem in problems_with(module_slug=value))

    def test_name_is_one_line(self) -> None:
        assert any("module_name" in problem for problem in problems_with(module_name="Use\ncase"))

    def test_standing_comes_from_the_registry(self) -> None:
        assert any("registry:standings" in problem for problem in problems_with(standing="published"))

    def test_publisher_is_reserved_null_or_a_slug(self) -> None:
        assert problems_with(module_publisher="standards-driven-ai") == []
        assert any("module_publisher" in problem for problem in problems_with(module_publisher="Standards Driven"))


class TestSuccession:
    def test_superseded_names_its_successor(self) -> None:
        successor = {"module_uuid": OTHER_UUID, "module_slug": "use-case-two"}
        assert problems_with(standing="superseded", successor_module=successor) == []
        assert any("names its successor_module" in problem for problem in problems_with(standing="superseded"))

    def test_only_a_superseded_module_names_a_successor(self) -> None:
        successor = {"module_uuid": OTHER_UUID, "module_slug": "use-case-two"}
        assert problems_with(successor_module=successor) == ["only a superseded standard module names a successor_module"]

    def test_a_retired_module_needs_no_successor(self) -> None:
        assert problems_with(standing="retired") == []


class TestResultKind:
    def test_supply_by_person_only_beside_a_result_kind(self) -> None:
        assert any("supply_by_person_allowed" in problem for problem in problems_with(defines_result_kind=None))

    def test_supply_by_person_is_a_flag(self) -> None:
        assert any("supply_by_person_allowed" in problem for problem in problems_with(supply_by_person_allowed="yes"))

    def test_result_kind_is_a_slug(self) -> None:
        assert any("defines_result_kind" in problem for problem in problems_with(defines_result_kind="Use Case"))


class TestSlots:
    def test_the_slots_a_module_fills(self) -> None:
        raw = {**use_case_raw(), "fills_slots": ["function-decomposition", "test-coverage"]}
        assert manifest_problems(raw, STANDINGS) == []
        assert parse_manifest(raw).fills_slots == ("function-decomposition", "test-coverage")

    def test_a_module_may_fill_no_slot(self) -> None:
        assert parse_manifest(use_case_raw()).fills_slots == ()

    @pytest.mark.parametrize(
        ("value", "expected"),
        [([], "non-empty list"), ("ecosystem", "non-empty list"), (["Ecosystem"], "non-empty list"), (["a", "a"], "each slot once")],
    )
    def test_malformed_slots(self, value: Any, expected: str) -> None:
        assert any(expected in problem for problem in problems_with(fills_slots=value))


class TestRequires:
    def test_a_requirement_is_a_uuid_and_a_slug(self) -> None:
        assert problems_with(requires=[{"module_uuid": OTHER_UUID, "module_slug": "layered-functions"}]) == []
        parsed = parse_manifest({**use_case_raw(), "requires": [{"module_uuid": OTHER_UUID, "module_slug": "layered-functions"}]})
        assert parsed.requires[0].label() == f"layered-functions ({OTHER_UUID})"

    @pytest.mark.parametrize(
        "entry",
        [
            {"module_slug": "layered-functions"},
            {"module_uuid": OTHER_UUID, "module_slug": "layered-functions", "module_version": "0.1.0"},
            {"module_uuid": "x", "module_slug": "layered-functions"},
            {"module_uuid": OTHER_UUID, "module_slug": "Layered"},
            "layered-functions",
        ],
    )
    def test_malformed_requirement(self, entry: Any) -> None:
        assert any("requires entry 1" in problem for problem in problems_with(requires=[entry]))

    def test_not_itself(self) -> None:
        own = {"module_uuid": use_case_raw()["module_uuid"], "module_slug": "use-case"}
        assert "a standard module does not require itself" in problems_with(requires=[own])

    def test_each_once(self) -> None:
        entry = {"module_uuid": OTHER_UUID, "module_slug": "layered-functions"}
        assert "requires names each standard module once" in problems_with(requires=[entry, entry])

    def test_a_list(self) -> None:
        assert any("requires is a list" in problem for problem in problems_with(requires="layered-functions"))


class TestProvides:
    def test_only_known_keys(self) -> None:
        assert any("provides holds only" in problem for problem in problems_with(provides={"programs": []}))

    def test_a_configuration_folder_is_declared_and_parsed(self) -> None:
        raw = use_case_raw()
        raw["provides"] = {**raw["provides"], "configuration": "configuration"}
        assert manifest_problems(raw, STANDINGS) == []
        assert parse_manifest(raw).configuration == "configuration"
        assert parse_manifest(use_case_raw()).configuration is None

    @pytest.mark.parametrize("path", ["../configuration", "/etc", ""])
    def test_a_configuration_folder_stays_inside_the_module(self, path: str) -> None:
        assert any("provides.configuration is the path" in problem for problem in problems_with(provides={"configuration": path}))

    @pytest.mark.parametrize("path", ["../outside.md", "/etc/passwd", "templates\\use-case.md", "./templates/x.md", ""])
    def test_paths_stay_inside_the_module(self, path: str) -> None:
        assert not is_module_relative_path(path)
        assert any("provides.templates" in problem for problem in problems_with(provides={"templates": [path]}))

    def test_record_kinds_is_a_path(self) -> None:
        assert any("provides.record_kinds" in problem for problem in problems_with(provides={"record_kinds": "../kinds.yaml"}))

    def test_paths_listed_once(self) -> None:
        assert any("each path once" in problem for problem in problems_with(provides={"guardrails": ["g.md", "g.md"]}))

    def test_a_valid_provider(self) -> None:
        assert problems_with(provides={"check_providers": [a_provider()]}) == []

    @pytest.mark.parametrize(
        ("changes", "fragment"),
        [
            ({"provider_slug": "Sample"}, "provider_slug"),
            ({"provider_api_version": 2}, "provider_api_version"),
            ({"python_path": "../checks"}, "python_path"),
            ({"entry_point": "sample_checks.check_records"}, "entry_point"),
            ({"entry_point": "sample-checks:check"}, "entry_point"),
            ({"check_ids": []}, "check_ids"),
            ({"check_ids": ["sample_check"]}, "check_ids"),
            ({"check_ids": ["SAMPLE", "SAMPLE"]}, "each ID once"),
            ({"program": "x.py"}, "holds exactly"),
        ],
    )
    def test_malformed_provider(self, changes: dict[str, Any], fragment: str) -> None:
        found = problems_with(provides={"check_providers": [a_provider(**changes)]})
        assert any(fragment in problem for problem in found), found

    def test_provider_slugs_once(self) -> None:
        found = problems_with(provides={"check_providers": [a_provider(), a_provider(check_ids=["OTHER"])]})
        assert "provides.check_providers names each provider_slug once" in found

    def test_providers_are_a_list(self) -> None:
        assert problems_with(provides={"check_providers": a_provider()}) == ["provides.check_providers is a list"]


class TestReleaseTags:
    def test_the_version_is_read_from_the_modules_own_tag(self) -> None:
        assert release_version("use-case", "use-case-0.1.0") == "0.1.0"
        assert release_version("naming-rules", "naming-rules-12.0.3") == "12.0.3"

    @pytest.mark.parametrize("rev", ["v1", "naming-rules-0.1.0", "use-case-0.1", "use-case-01.0.0", "use-case-0.1.0-rc1", "a" * 40])
    def test_anything_else_carries_no_version(self, rev: str) -> None:
        assert release_version("use-case", rev) is None


class TestClassifications:
    def test_a_domain_and_its_sub_classification(self) -> None:
        raw = {**use_case_raw(), "classifications": {"domain": ["technology"], "ecosystem": ["python", "typescript"]}}
        assert manifest_problems(raw, STANDINGS) == []
        manifest = parse_manifest(raw)
        assert manifest.domains == ("technology",)
        assert manifest.variants == frozenset({"python", "typescript"})

    def test_a_module_with_no_classifications_is_general(self) -> None:
        manifest = parse_manifest(use_case_raw())
        assert (manifest.domains, manifest.variants) == ((), frozenset())

    def test_a_standard_may_span_two_lines_of_work(self) -> None:
        assert problems_with(classifications={"domain": ["technology", "legal"]}) == []

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ({}, "classifications maps"),
            ("technology", "classifications maps"),
            ({"domain": []}, "non-empty list of distinct slugs"),
            ({"domain": ["technology", "technology"]}, "non-empty list of distinct slugs"),
            ({"domain": ["Technology"]}, "non-empty list of distinct slugs"),
            ({"ecosystem": ["python"]}, "only beside the `domain`"),
            ({"Domain": ["technology"]}, "classifications maps"),
        ],
    )
    def test_malformed_classifications(self, value: Any, expected: str) -> None:
        found = problems_with(classifications=value)
        assert any(expected in problem for problem in found), found


class TestTypes:
    def test_provided_and_fulfilled_types(self) -> None:
        raw = {
            **use_case_raw(),
            "classifications": {"domain": ["technology"], "ecosystem": ["react"]},
            "provides_types": [{"type_slug": "form", "acting_engine_slugs": ["design", "implementation"]}],
            "fulfils_types": [
                {"type_slug": "form", "engine_slug": "implementation", "variant_slug": "react"},
                {"type_slug": "form", "engine_slug": "design"},
            ],
        }
        assert manifest_problems(raw, STANDINGS) == []
        manifest = parse_manifest(raw)
        assert manifest.provides_types == (ProvidedType("form", ("design", "implementation")),)
        assert manifest.fulfils_types == (TypeFulfilment("form", "implementation", "react"), TypeFulfilment("form", "design", None))

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ([], "non-empty list"),
            ([{"type_slug": "form"}], "holds exactly"),
            ([{"type_slug": "form", "acting_engine_slugs": []}], "acting_engine_slugs"),
            ([{"type_slug": "Form", "acting_engine_slugs": ["design"]}], "type_slug is a slug"),
            ([{"type_slug": "form", "acting_engine_slugs": ["design"]}] * 2, "each type once"),
        ],
    )
    def test_malformed_provided_types(self, value: Any, expected: str) -> None:
        found = problems_with(provides_types=value)
        assert any(expected in problem for problem in found), found

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ([], "non-empty list"),
            ([{"type_slug": "form"}], "holds type_slug and engine_slug"),
            ([{"type_slug": "form", "engine_slug": "design", "ecosystem": "react"}], "holds type_slug and engine_slug"),
            ([{"type_slug": "form", "engine_slug": "Design"}], "are slugs"),
            ([{"type_slug": "form", "engine_slug": "design", "variant_slug": "react"}], "not one of the standard module's own"),
            ([{"type_slug": "form", "engine_slug": "design"}] * 2, "each type, engine and variant once"),
        ],
    )
    def test_malformed_fulfilments(self, value: Any, expected: str) -> None:
        found = problems_with(fulfils_types=value)
        assert any(expected in problem for problem in found), found


class TestRetiredStatements:
    def test_retired_statements_are_words(self) -> None:
        assert problems_with(retired_statements=["edges-point-down"]) == []
        assert parse_manifest({**use_case_raw(), "retired_statements": ["edges-point-down"]}).retired_statements == ("edges-point-down",)

    @pytest.mark.parametrize("value", [[], ["Edges"], ["a", "a"], "edges"])
    def test_malformed_retired_statements(self, value: Any) -> None:
        assert any("retired_statements" in problem for problem in problems_with(retired_statements=value))
