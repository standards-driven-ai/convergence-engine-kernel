"""A lock closed over what its standard modules require, and checked in one pass when it is written: rings, cited statements,
principles defined once, and the types that cross between engines' standards. Also what a holding repository lints in
its own standard modules, and that a selecting repository never ends a document in a standard module it selects. Sources are local git
repositories reached by `file://`."""

import re
import shutil
from pathlib import Path, PurePosixPath
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.document_scopes import StandardModuleIdentity, module_scope
from convergence_engine_kernel.documents.create import create_pattern
from convergence_engine_kernel.errors import ModuleResolutionFailed
from convergence_engine_kernel.modules.cli import main as module_main
from convergence_engine_kernel.modules.loading import load_selected_modules
from convergence_engine_kernel.modules.operations import add_modules, lock_report, type_report
from convergence_engine_kernel.modules.selection import SELECTION_FILE
from tests.conftest import fixed_uuid
from tests.test_modules import (
    INVENTORY_UUID,
    LAYERED_UUID,
    USE_CASE,
    WORKSPACE_LINT,
    SourceRepository,
    build_standards,
    lint_with_modules,
    manifest,
    release,
    select,
    set_rev,
)

FORMS_UUID = fixed_uuid(901, 4)
REACT_FORMS_UUID = fixed_uuid(902, 4)
PRINCIPLES_UUID = fixed_uuid(903, 4)
LAYERED_SCOPE = "{scope_kind: standard-module, standard_module_uuid: " + LAYERED_UUID + ", standard_module_slug: layered-functions}"
NEEDS_LAYERED = [{"module_uuid": LAYERED_UUID, "module_slug": "layered-functions"}]


@pytest.fixture(scope="session")
def pristine_source(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return build_standards(tmp_path_factory.mktemp("closure") / "standards")


@pytest.fixture
def standards(tmp_path: Path, pristine_source: Path) -> SourceRepository:
    path = tmp_path / "standards"
    shutil.copytree(pristine_source, path, symlinks=True)
    return SourceRepository(path)


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    path = tmp_path / "workspace"
    (path / "use-cases").mkdir(parents=True)
    (path / ".engine-lint.yaml").write_text(WORKSPACE_LINT, encoding="utf-8")
    return path


def publish(standards: SourceRepository, directory: str, text: str, files: dict[str, str] | None = None, message: str = "Publish") -> None:
    standards.write(f"{directory}/module.yaml", text)
    for relative, content in (files or {}).items():
        standards.write(f"{directory}/{relative}", content)
    standards.commit(message)


def engines(*slugs: str) -> list[dict[str, Any]]:
    return [
        {"engine_slug": slug, "engine_uuid": fixed_uuid(950 + position, 4), "required_slots": []} for position, slug in enumerate(slugs)
    ]


def with_engines(workspace: Path, *slugs: str) -> None:
    path = workspace / SELECTION_FILE
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    raw["engines"] = engines(*slugs)
    path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")


class TestRingsAndCitations:
    def test_a_ring_is_refused_at_lock(self, workspace: Path, standards: SourceRepository) -> None:
        needs_inventory = [{"module_uuid": INVENTORY_UUID, "module_slug": "function-inventory"}]
        publish(
            standards, "standard-modules/general/layered-functions", manifest("layered-functions", LAYERED_UUID, requires=needs_inventory)
        )
        release(standards, "layered-functions")
        release(standards, "function-inventory")
        with pytest.raises(
            ModuleResolutionFailed, match="a ring of requirements: function-inventory -> layered-functions -> function-inventory"
        ):
            select(workspace, standards, "function-inventory", "function-inventory-v0.2.0")
        assert not (workspace / SELECTION_FILE).exists()

    def test_cited_statements_resolve_inside_the_lock(self, workspace: Path, standards: SourceRepository) -> None:
        standards.write(
            "standard-modules/general/layered-functions/standard.md", "# Layers\n\n- `layered-functions#edges-point-down` Calls go down.\n"
        )
        publish(
            standards,
            "standard-modules/general/function-inventory",
            manifest("function-inventory", INVENTORY_UUID, requires=NEEDS_LAYERED),
            {"standard.md": "# Inventory\n\nEvery unit keeps `layered-functions#edges-point-down`.\n"},
        )
        release(standards, "layered-functions")
        select(workspace, standards, "function-inventory", release(standards, "function-inventory"))
        assert len(load_selected_modules(workspace).modules) == 2

    def test_a_citation_that_does_not_resolve_names_both_states(self, workspace: Path, standards: SourceRepository) -> None:
        publish(
            standards,
            "standard-modules/general/function-inventory",
            manifest("function-inventory", INVENTORY_UUID, requires=NEEDS_LAYERED),
            {"standard.md": "Every unit keeps `layered-functions#edges-point-down`.\n"},
        )
        with pytest.raises(
            ModuleResolutionFailed,
            match=re.escape(
                "function-inventory at function-inventory-v0.2.0 cites layered-functions#edges-point-down, which "
                "layered-functions at layered-functions-v0.1.0 does not define"
            ),
        ):
            select(workspace, standards, "function-inventory", release(standards, "function-inventory"))

    def test_a_citation_of_a_retired_statement(self, workspace: Path, standards: SourceRepository) -> None:
        publish(
            standards,
            "standard-modules/general/layered-functions",
            manifest("layered-functions", LAYERED_UUID, retired_statements=["old-rule"]),
        )
        publish(
            standards,
            "standard-modules/general/function-inventory",
            manifest("function-inventory", INVENTORY_UUID, requires=NEEDS_LAYERED),
            {"standard.md": "Keeps `layered-functions#old-rule`.\n"},
        )
        release(standards, "layered-functions")
        with pytest.raises(ModuleResolutionFailed, match="has retired"):
            select(workspace, standards, "function-inventory", release(standards, "function-inventory"))

    def test_a_principle_defined_twice_in_one_lock(self, workspace: Path, standards: SourceRepository) -> None:
        principle = "---\nprinciple_uuid: x\n---\n# Fail loud\n"
        standards.write("standard-modules/general/layered-functions/principles/fail-loud.md", principle)
        publish(
            standards,
            "standard-modules/general/principles",
            manifest("principles", PRINCIPLES_UUID),
            {"principles/fail-loud.md": principle},
        )
        layered = release(standards, "layered-functions")
        with pytest.raises(ModuleResolutionFailed, match="the principle fail-loud is defined by layered-functions and principles"):
            add_modules(
                workspace, [("layered-functions", layered), ("principles", release(standards, "principles"))], "standards", standards.url
            )

    def test_a_kind_declared_by_two_modules_is_refused_at_lock_naming_both(self, workspace: Path, standards: SourceRepository) -> None:
        kinds = (standards.path / USE_CASE / "document-kinds.yaml").read_text(encoding="utf-8")
        publish(
            standards,
            "standard-modules/general/layered-functions",
            manifest("layered-functions", LAYERED_UUID, provides={"document_kinds": "document-kinds.yaml"}),
            {"document-kinds.yaml": kinds},
        )
        layered = release(standards, "layered-functions")
        use_case = release(standards, PurePosixPath(USE_CASE).name)
        with pytest.raises(
            ModuleResolutionFailed, match="the kind use_case is declared by standard module layered-functions and standard module "
        ):
            add_modules(workspace, [("layered-functions", layered), (PurePosixPath(USE_CASE).name, use_case)], "standards", standards.url)
        assert not (workspace / "selected-modules.lock").exists()


class TestWhatAReleaseAltered:
    def test_a_moved_pin_lists_the_statements_that_changed_appeared_or_went(self, workspace: Path, standards: SourceRepository) -> None:
        standards.write(
            "standard-modules/general/layered-functions/standard.md", "- `layered-functions#a` One.\n- `layered-functions#b` Two.\n"
        )
        standards.commit("Statements")
        select(workspace, standards, "layered-functions", release(standards, "layered-functions", "0.2.0"))
        standards.write(
            "standard-modules/general/layered-functions/standard.md",
            "- `layered-functions#a` One, changed.\n- `layered-functions#c` Three.\n",
        )
        standards.commit("Change them")
        set_rev(workspace, "layered-functions", release(standards, "layered-functions", "0.3.0"))
        report = lock_report(workspace)
        assert [(item.identifier, item.change) for item in report.altered["layered-functions"]] == [
            ("layered-functions#a", "changed"),
            ("layered-functions#b", "went"),
            ("layered-functions#c", "appeared"),
        ]
        assert lock_report(workspace).altered == {}


class TestTypes:
    def publish_types(self, standards: SourceRepository, fulfil_for: list[str]) -> None:
        provided = [{"type_slug": "form", "acting_engine_slugs": ["software-design", "software-implementation"]}]
        publish(standards, "standard-modules/technology/general/forms", manifest("forms", FORMS_UUID, provides_types=provided))
        fulfils = [{"type_slug": "form", "engine_slug": engine} for engine in fulfil_for]
        publish(
            standards,
            "standard-modules/technology/react/react-forms",
            manifest(
                "react-forms",
                REACT_FORMS_UUID,
                requires=[{"module_uuid": FORMS_UUID, "module_slug": "forms"}],
                fulfils_types=fulfils,
            ),
        )
        release(standards, "forms")
        release(standards, "react-forms")

    def test_every_engine_that_acts_on_a_provided_type_has_a_fulfilment(self, workspace: Path, standards: SourceRepository) -> None:
        self.publish_types(standards, ["software-design", "software-implementation"])
        select(workspace, standards, "react-forms", "react-forms-v0.2.0")
        with_engines(workspace, "software-design", "software-implementation")
        lock_report(workspace)
        report = type_report(workspace, uses=["form"])
        assert report.provided == {"form": "forms"}
        assert report.unprovided == ()

    def test_a_missing_fulfilment_stops_the_lock(self, workspace: Path, standards: SourceRepository) -> None:
        self.publish_types(standards, ["software-design"])
        select(workspace, standards, "react-forms", "react-forms-v0.2.0")
        with_engines(workspace, "software-design", "software-implementation")
        with pytest.raises(ModuleResolutionFailed, match="software-implementation must act on the type form"):
            lock_report(workspace)

    def test_a_design_using_an_unprovided_type(
        self, workspace: Path, standards: SourceRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        self.publish_types(standards, ["software-design"])
        select(workspace, standards, "react-forms", "react-forms-v0.2.0")
        assert type_report(workspace, uses=["form", "table"]).unprovided == ("table",)
        assert module_main(["--root", str(workspace), "types", "--uses", "form", "table"]) == 1
        assert "uses the type table, which no standard module in force provides" in capsys.readouterr().out
        assert module_main(["--root", str(workspace), "types", "--uses", "form"]) == 0

    def test_a_fulfilment_with_no_provider_is_a_notice_at_lock(
        self, workspace: Path, standards: SourceRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        fulfils = [{"type_slug": "chart", "engine_slug": "software-design"}]
        publish(standards, "standard-modules/general/layered-functions", manifest("layered-functions", LAYERED_UUID, fulfils_types=fulfils))
        select(workspace, standards, "layered-functions", release(standards, "layered-functions"))
        assert lock_report(workspace).notices == (
            "at the root: layered-functions fulfils the type chart, which no standard module in force provides",
        )
        assert module_main(["--root", str(workspace), "lock"]) == 0
        assert "notice: at the root: layered-functions fulfils the type chart" in capsys.readouterr().out


class TestTheCommandLine:
    def test_add_takes_several_modules_and_newest_releases(
        self, workspace: Path, standards: SourceRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert (
            module_main(
                [
                    "--root",
                    str(workspace),
                    "add",
                    "function-inventory",
                    "use-case@use-case-v0.1.1",
                    "--source",
                    "standards",
                    "--url",
                    standards.url,
                ]
            )
            == 0
        )
        out = capsys.readouterr().out
        assert "selected function-inventory v0.1.0" in out and "selected use-case v0.1.1" in out
        assert module_main(["--root", str(workspace), "lock"]) == 0
        assert "required by function-inventory" in capsys.readouterr().out

    def test_add_refuses_a_bare_at(self, workspace: Path, standards: SourceRepository) -> None:
        assert module_main(["--root", str(workspace), "add", "@x", "--source", "standards", "--url", standards.url]) == 2


class TestHoldingRepository:
    @pytest.fixture
    def held(self, standards: SourceRepository) -> Path:
        (standards.path / ".engine-lint.yaml").write_text(
            "governed_dirs: [standard-modules]\nscanned_suffixes: []\nexcluded_dirs: [.git]\n", encoding="utf-8"
        )
        return standards.path

    def test_a_modules_own_kinds_are_linted_where_it_is_written(self, held: Path) -> None:
        use_case = held / "use-cases-holder"
        assert not use_case.exists()
        document = held / USE_CASE / "use-cases" / "broken.md"
        document.parent.mkdir(parents=True)
        document.write_text("---\nuse_case_slug: broken\n---\n# Broken\n", encoding="utf-8")
        found = {finding.check_id for finding in lint_with_modules(held)}
        assert "IDENTITY_FIRST" in found or "FIELDS_ALLOWED" in found

    def test_two_held_modules_declaring_one_kind(self, held: Path) -> None:
        kinds = (held / USE_CASE / "document-kinds.yaml").read_text(encoding="utf-8")
        (held / "standard-modules/general/layered-functions/document-kinds.yaml").write_text(kinds, encoding="utf-8")
        (held / "standard-modules/general/layered-functions/module.yaml").write_text(
            manifest("layered-functions", LAYERED_UUID, provides={"document_kinds": "document-kinds.yaml"}), encoding="utf-8"
        )
        found = [finding for finding in lint_with_modules(held) if finding.check_id == "EXTENSION_DECLARATION"]
        assert len(found) == 1
        assert "declared more than once: use_case" in found[0].message

    def test_a_held_module_holds_patterns_of_a_type_it_declares(self, held: Path) -> None:
        module = held / "standard-modules/general/layered-functions"
        (module / "registries").mkdir(exist_ok=True)
        (module / "registries/pattern-types.md").write_text(
            f'---\nregistry_uuid: {fixed_uuid(904, 4)}\nregistry_slug: pattern-types\ntitle: "Pattern Types"\n'
            "document_schema_version: 2\nstanding: active\n---\n\n# Pattern Types\n\nThis standard module's own.\n\n"
            "| Value | Meaning |\n| --- | --- |\n| `http-response` | An HTTP response's shape |\n",
            encoding="utf-8",
        )
        types = frozenset({"http-response", "question-set", "repeatable-procedure"})
        for slug, pattern_type in (
            ("error-body", "http-response"),
            ("intake-questions", "question-set"),
            ("release-steps", "repeatable-procedure"),
        ):
            create_pattern(
                module,
                slug,
                slug.replace("-", " ").title(),
                pattern_type,
                types,
                scope=module_scope(StandardModuleIdentity(LAYERED_UUID, "layered-functions")),
            )
        found = [finding for finding in lint_with_modules(held) if "/patterns/" in finding.path or "pattern-types" in finding.path]
        # Each pattern and the standard module's types registry is placed, typed, read and, but for the registry written by hand,
        # listed; what is left is that each names its Decision.
        assert {finding.check_id for finding in found} == {"STANDARD_BACKED", "DOCUMENT_INDEXED"}
        assert [finding.path for finding in found if finding.check_id == "DOCUMENT_INDEXED"] == [
            f"{module.relative_to(held)}/registries/pattern-types.md"
        ]
        assert len(found) == 5  # three patterns and the types registry, which is also unlisted

    def test_held_statements_and_rings(self, held: Path) -> None:
        (held / "standard-modules/general/function-inventory/standard.md").write_text("Uses `use-case#anything`.\n", encoding="utf-8")
        assert [finding.check_id for finding in lint_with_modules(held)] == ["STATEMENT_CITATION"]
        needs_inventory = [{"module_uuid": INVENTORY_UUID, "module_slug": "function-inventory"}]
        (held / "standard-modules/general/layered-functions/module.yaml").write_text(
            manifest("layered-functions", LAYERED_UUID, requires=needs_inventory), encoding="utf-8"
        )
        assert "MODULE_REQUIRES" in [finding.check_id for finding in lint_with_modules(held)]

    def test_depth_is_a_notice(self, held: Path) -> None:
        notices = [finding for finding in lint_with_modules(held, notices=True) if finding.check_id == "MODULE_DEPTH"]
        assert [(finding.path, finding.message) for finding in notices] == [
            ("standard-modules/general/function-inventory/module.yaml", "depth 1, bringing in 1 standard module(s)")
        ]


RULE_DECISION = """---
decision_uuid: {uuid}
decision_slug: 2026-12-08-{words}
title: "{title}"
document_schema_version: 4
scope: {scope}
decided_on: 2026-12-08
concerns: [decision-records]
{extra}---

# {title}

## Challenge Statement

A.

## Decision

B.

## Rationale

C.

**When to revisit:** never.

## Options Considered

### One

### Two

## Consequences

E.

## Authors and Contributors

- **Authors:** `x`
"""


class TestNeverEndingASelectedModulesDocument:
    def test_a_repository_writes_an_override_instead(self, workspace: Path, standards: SourceRepository) -> None:
        module_decision = RULE_DECISION.format(
            uuid=fixed_uuid(910, 4), words="why-layers", title="Why layers", scope=LAYERED_SCOPE, extra=""
        )
        publish(
            standards,
            "standard-modules/general/layered-functions",
            manifest("layered-functions", LAYERED_UUID),
            {"decisions/2026/12/2026-12-08-why-layers.md": module_decision},
        )
        select(workspace, standards, "layered-functions", release(standards, "layered-functions"))
        (workspace / ".engine-lint.yaml").write_text(
            "governed_dirs: [decisions]\nscanned_suffixes: []\nexcluded_dirs: [.git, .engine-modules]\n", encoding="utf-8"
        )
        (workspace / "decisions/2026/12").mkdir(parents=True)
        target = f'{{document_kind: decision, document_uuid: {fixed_uuid(910, 4)}, document_title: "Why layers"}}'
        own = workspace / "decisions/2026/12/2026-12-08-our-layers.md"
        for field, fails in (("supersedes", True), ("retires", True), ("cites_decisions", False), ("extends", False)):
            extra = f"{field}: [{target}]\n"
            own.write_text(
                RULE_DECISION.format(
                    uuid=fixed_uuid(911, 4), words="our-layers", title="Our layers", scope="{scope_kind: repository-wide}", extra=extra
                ),
                encoding="utf-8",
            )
            messages = [finding.message for finding in lint_with_modules(workspace) if finding.check_id == "RELATION_TARGET"]
            assert bool(messages) == fails, (field, messages)
            if fails:
                assert "sits in the selected standard module layered-functions" in messages[0]
