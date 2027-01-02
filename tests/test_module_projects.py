"""Projects in one workspace, each with the standard modules in force there, and an engine's default standards for its slots.

A source repository built here holds two language-toolchain standard modules that fill one slot, a decomposition standard module and the
use-case standard module; it is reached by `file://`, never the network."""

import re
import shutil
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from convergence_engine_kernel.errors import InvalidArgument, MalformedDocument, ModuleResolutionFailed
from convergence_engine_kernel.lint.checks import check_engine_identity
from convergence_engine_kernel.lint.cli import main as lint_main
from convergence_engine_kernel.modules.cache import CACHE_DIRECTORY
from convergence_engine_kernel.modules.cli import main as module_main
from convergence_engine_kernel.modules.loading import load_selected_modules
from convergence_engine_kernel.modules.manifest import ModuleManifest, ModuleReference
from convergence_engine_kernel.modules.operations import (
    add_module,
    apply_engine_defaults,
    governing_lock,
    list_modules,
    lock_modules,
    sync_modules,
)
from convergence_engine_kernel.modules.projects import in_force, project_directories
from convergence_engine_kernel.modules.selection import LOCK_FILE, SELECTION_FILE
from convergence_engine_kernel.modules.slots import EMPTY_VOCABULARY, SlotDefinition, SlotVocabulary, slot_problems
from tests.conftest import fixed_uuid
from tests.test_modules import FIXTURE, WORKSPACE_LINT, SourceRepository, example, manifest

PYTHON_UUID = fixed_uuid(701, 4)
RUST_UUID = fixed_uuid(702, 4)
LAYERED_UUID = fixed_uuid(703, 4)
INVENTORY_UUID = fixed_uuid(704, 4)
ENGINE_UUID = fixed_uuid(705, 4)


@pytest.fixture(scope="session")
def pristine_toolchains(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("toolchains") / "standards"
    shutil.copytree(FIXTURE, path)
    source = SourceRepository(path)
    source.git("init", "-q")
    source.git("config", "uploadpack.allowFilter", "true")
    source.git("config", "uploadpack.allowAnySHA1InWant", "true")
    modules = {
        "standard-modules/technology/python/python-toolchain": manifest(
            "python-toolchain", PYTHON_UUID, fills_slots=["language-toolchain"]
        ),
        "standard-modules/technology/rust/rust-toolchain": manifest("rust-toolchain", RUST_UUID, fills_slots=["language-toolchain"]),
        "standard-modules/general/layered-functions": manifest("layered-functions", LAYERED_UUID, fills_slots=["function-decomposition"]),
        "standard-modules/general/function-inventory": manifest(
            "function-inventory", INVENTORY_UUID, requires=[{"module_uuid": LAYERED_UUID, "module_slug": "layered-functions"}]
        ),
    }
    for directory, text in modules.items():
        source.write(f"{directory}/module.yaml", text)
        source.write(f"{directory}/standard.md", "# A standard\n")
    source.commit("Toolchains")
    for slug in ("python-toolchain", "rust-toolchain", "layered-functions", "function-inventory", "use-case"):
        source.git("tag", f"{slug}-v0.1.0")
    source.write("standard-modules/technology/python/python-toolchain/standard.md", "# A standard, revised\n")
    source.commit("Python toolchain 0.2.0")
    source.git("tag", "python-toolchain-v0.2.0")
    return path


@pytest.fixture
def toolchains(tmp_path: Path, pristine_toolchains: Path) -> SourceRepository:
    path = tmp_path / "standards"
    shutil.copytree(pristine_toolchains, path, symlinks=True)
    return SourceRepository(path)


SLOT_REGISTRY_TEXT = f"""---
registry_uuid: {fixed_uuid(790, 4)}
registry_slug: slots
title: "Slots"
document_schema_version: 2
standing: active
---

# Slots

The jobs a standard does here.

| Slot | Takes | Definition | Membership test |
| --- | --- | --- | --- |
| `language-toolchain` | `one` | The language and tools a platform is built with | Does it say which language and tools to build with? |
| `function-decomposition` | `one` | How work is split into functions | Does it say how to split work into functions? |
| `review-voice` | `one` | How reviews are worded | Does it say how a review reads? |
"""


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    path = tmp_path / "workspace"
    for project in ("platform-a", "platform-b", "use-cases"):
        (path / project).mkdir(parents=True)
    (path / ".engine-lint.yaml").write_text(WORKSPACE_LINT, encoding="utf-8")
    (path / "registries").mkdir()
    (path / "registries" / "slots.md").write_text(SLOT_REGISTRY_TEXT, encoding="utf-8")
    return path


def in_force_slugs(root: Path, project: str | None = None) -> list[str]:
    return sorted(module.manifest.module_slug for module in load_selected_modules(root, project).modules)


def write_selection(path: Path, raw: dict[str, object]) -> None:
    (path / SELECTION_FILE).write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")


def selected(slug: str, module_uuid: str, rev: str | None = None) -> dict[str, str]:
    return {"module_slug": slug, "module_uuid": module_uuid, "source_slug": "standards", "rev": rev or f"{slug}-v0.1.0"}


class TestPerProjectSelection:
    def test_a_project_adds_to_the_root(self, workspace: Path, toolchains: SourceRepository) -> None:
        add_module(workspace, "layered-functions", "standards", "layered-functions-v0.1.0", toolchains.url)
        add_module(workspace, "python-toolchain", "standards", "python-toolchain-v0.1.0", project="platform-a")
        assert project_directories(workspace) == ("platform-a",)
        assert in_force_slugs(workspace) == ["layered-functions"]
        assert in_force_slugs(workspace, "platform-a") == ["layered-functions", "python-toolchain"]
        assert (workspace / "platform-a" / LOCK_FILE).is_file()
        assert "sources" in (workspace / "platform-a" / SELECTION_FILE).read_text(encoding="utf-8")

    def test_three_platforms_on_three_toolchains(self, workspace: Path, toolchains: SourceRepository) -> None:
        add_module(workspace, "python-toolchain", "standards", "python-toolchain-v0.1.0", toolchains.url)
        add_module(workspace, "rust-toolchain", "standards", "rust-toolchain-v0.1.0", project="platform-b")
        add_module(workspace, "python-toolchain", "standards", "python-toolchain-v0.2.0", project="platform-a")
        assert in_force_slugs(workspace) == ["python-toolchain"]
        assert in_force_slugs(workspace, "platform-b") == ["rust-toolchain"]
        python = load_selected_modules(workspace, "platform-a").modules[0]
        assert python.locked.version == "0.2.0"

    def test_two_modules_for_one_slot_in_one_selection_are_refused(self, workspace: Path, toolchains: SourceRepository) -> None:
        add_module(workspace, "python-toolchain", "standards", "python-toolchain-v0.1.0", toolchains.url)
        before = (workspace / SELECTION_FILE).read_text(encoding="utf-8")
        with pytest.raises(
            ModuleResolutionFailed, match="the slot language-toolchain takes one, and python-toolchain and rust-toolchain fill it"
        ):
            add_module(workspace, "rust-toolchain", "standards", "rust-toolchain-v0.1.0")
        assert (workspace / SELECTION_FILE).read_text(encoding="utf-8") == before

    def test_two_modules_for_one_slot_in_one_project_are_refused(self, workspace: Path, toolchains: SourceRepository) -> None:
        add_module(workspace, "python-toolchain", "standards", "python-toolchain-v0.1.0", toolchains.url, project="platform-a")
        with pytest.raises(ModuleResolutionFailed, match="in the project platform-a: the slot language-toolchain"):
            add_module(workspace, "rust-toolchain", "standards", "rust-toolchain-v0.1.0", project="platform-a")
        assert in_force_slugs(workspace, "platform-a") == ["python-toolchain"]

    def test_a_project_leaves_a_root_module_out(self, workspace: Path, toolchains: SourceRepository) -> None:
        add_module(workspace, "python-toolchain", "standards", "python-toolchain-v0.1.0", toolchains.url)
        add_module(workspace, "layered-functions", "standards", "layered-functions-v0.1.0")
        write_selection(
            workspace / "platform-a",
            {
                "sources": [],
                "modules": [],
                "without": [{"module_uuid": PYTHON_UUID, "module_slug": "python-toolchain"}],
            },
        )
        lock_modules(workspace)
        assert in_force_slugs(workspace, "platform-a") == ["layered-functions"]
        assert in_force_slugs(workspace) == ["layered-functions", "python-toolchain"]

    def test_without_names_only_root_modules(self, workspace: Path, toolchains: SourceRepository) -> None:
        add_module(workspace, "layered-functions", "standards", "layered-functions-v0.1.0", toolchains.url)
        write_selection(
            workspace / "platform-a",
            {"sources": [], "modules": [], "without": [{"module_uuid": RUST_UUID, "module_slug": "rust-toolchain"}]},
        )
        with pytest.raises(ModuleResolutionFailed, match="without names rust-toolchain"):
            lock_modules(workspace)

    def test_a_requirement_may_be_met_by_a_root_module(self, workspace: Path, toolchains: SourceRepository) -> None:
        add_module(workspace, "layered-functions", "standards", "layered-functions-v0.1.0", toolchains.url)
        add_module(workspace, "function-inventory", "standards", "function-inventory-v0.1.0", project="platform-a")
        assert in_force_slugs(workspace, "platform-a") == ["function-inventory", "layered-functions"]

    def test_a_requirement_the_project_left_out_is_refused(self, workspace: Path, toolchains: SourceRepository) -> None:
        add_module(workspace, "layered-functions", "standards", "layered-functions-v0.1.0", toolchains.url)
        write_selection(
            workspace / "platform-a",
            {
                "sources": [],
                "modules": [selected("function-inventory", INVENTORY_UUID)],
                "without": [{"module_uuid": LAYERED_UUID, "module_slug": "layered-functions"}],
            },
        )
        with pytest.raises(ModuleResolutionFailed, match="in the project platform-a: function-inventory requires layered-functions"):
            lock_modules(workspace)

    def test_a_change_at_the_root_makes_every_project_lock_stale(self, workspace: Path, toolchains: SourceRepository) -> None:
        add_module(workspace, "python-toolchain", "standards", "python-toolchain-v0.1.0", toolchains.url)
        add_module(workspace, "layered-functions", "standards", "layered-functions-v0.1.0", project="platform-a")
        raw = yaml.safe_load((workspace / SELECTION_FILE).read_text(encoding="utf-8"))
        raw["modules"][0].update(rev="python-toolchain-v0.2.0")
        write_selection(workspace, raw)
        with pytest.raises(ModuleResolutionFailed, match=re.escape("platform-a/selected-modules.lock does not match the selections")):
            load_selected_modules(workspace, "platform-a")
        lock_modules(workspace)
        assert load_selected_modules(workspace, "platform-a").modules[1].locked.version == "0.2.0"

    def test_a_project_source_keeps_the_root_url(self, workspace: Path, toolchains: SourceRepository) -> None:
        add_module(workspace, "layered-functions", "standards", "layered-functions-v0.1.0", toolchains.url)
        with pytest.raises(InvalidArgument, match="a source has one URL"):
            add_module(workspace, "python-toolchain", "standards", "python-toolchain-v0.1.0", "file:///elsewhere", project="platform-a")

    def test_sync_fetches_every_project_module(self, workspace: Path, toolchains: SourceRepository) -> None:
        add_module(workspace, "layered-functions", "standards", "layered-functions-v0.1.0", toolchains.url)
        add_module(workspace, "rust-toolchain", "standards", "rust-toolchain-v0.1.0", project="platform-b")
        shutil.rmtree(workspace / CACHE_DIRECTORY / "modules")
        fetched = sorted(entry.module_slug for entry, was_fetched in sync_modules(workspace) if was_fetched)
        assert fetched == ["layered-functions", "rust-toolchain"]

    def test_listing_a_project(self, workspace: Path, toolchains: SourceRepository) -> None:
        add_module(workspace, "rust-toolchain", "standards", "rust-toolchain-v0.1.0", toolchains.url, project="platform-b")
        assert [listing.locked.module_slug for listing in list_modules(workspace, "platform-b")] == ["rust-toolchain"]
        assert list_modules(workspace) == []

    @pytest.mark.parametrize("project", ["../outside", "/tmp", ".hidden", "missing"])
    def test_a_project_is_a_directory_below_the_root(self, workspace: Path, toolchains: SourceRepository, project: str) -> None:
        with pytest.raises(InvalidArgument, match="--project"):
            add_module(workspace, "rust-toolchain", "standards", "rust-toolchain-v0.1.0", toolchains.url, project=project)

    def test_a_project_never_sits_inside_another(self, workspace: Path, toolchains: SourceRepository) -> None:
        add_module(workspace, "rust-toolchain", "standards", "rust-toolchain-v0.1.0", toolchains.url, project="platform-b")
        (workspace / "platform-b" / "web").mkdir()
        with pytest.raises(InvalidArgument, match="sits inside the project platform-b"):
            add_module(workspace, "python-toolchain", "standards", "python-toolchain-v0.1.0", project="platform-b/web")
        write_selection(workspace / "platform-b" / "web", {"sources": [], "modules": []})
        with pytest.raises(MalformedDocument, match="a project never sits inside another"):
            project_directories(workspace)

    def test_the_lock_that_governs_a_path(self, workspace: Path, toolchains: SourceRepository) -> None:
        add_module(workspace, "rust-toolchain", "standards", "rust-toolchain-v0.1.0", toolchains.url, project="platform-b")
        assert governing_lock(workspace, Path("platform-b/src/main.rs")) == workspace / "platform-b" / LOCK_FILE
        assert governing_lock(workspace, Path("platform-a/app.py")) == workspace / LOCK_FILE
        with pytest.raises(InvalidArgument, match="is not inside"):
            governing_lock(workspace, Path("/elsewhere"))


class TestLintPerProject:
    def test_a_project_document_is_linted_with_the_project_modules(
        self, workspace: Path, toolchains: SourceRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        add_module(workspace, "use-case", "standards", "use-case-v0.1.0", toolchains.url, project="platform-a")
        (workspace / "platform-a" / "use-cases").mkdir()
        (workspace / "platform-a" / "use-cases" / "renew-a-library-loan.md").write_text(example("conforming"), encoding="utf-8")
        assert lint_main([str(workspace), "--all-titles"]) == 0
        capsys.readouterr()
        (workspace / "use-cases" / "renew-a-library-loan.md").write_text(example("conforming"), encoding="utf-8")
        assert lint_main([str(workspace), "--all-titles"]) == 1
        out = capsys.readouterr().out
        assert "UNRECOGNIZED_DOCUMENT use-cases/renew-a-library-loan.md" in out
        assert "platform-a/" not in out

    def test_a_project_finding_names_the_project_path(
        self, workspace: Path, toolchains: SourceRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        add_module(workspace, "rust-toolchain", "standards", "rust-toolchain-v0.1.0", toolchains.url, project="platform-b")
        (workspace / "platform-b" / "use-cases").mkdir()
        (workspace / "platform-b" / "use-cases" / "a.md").write_text("# Not a document\n", encoding="utf-8")
        assert lint_main([str(workspace), "--all-titles"]) == 1
        assert "UNRECOGNIZED_DOCUMENT platform-b/use-cases/a.md" in capsys.readouterr().out


ENGINE_IDENTITY = {
    "engine_uuid": ENGINE_UUID,
    "engine_slug": "software-design",
    "engine_name": "Software Design",
    "engine_purpose": "Designs software.",
    "engine_version": "0.1.0",
    "produced_result_kinds": [],
}


def engine_file(tmp_path: Path, url: str, **default_changes: str) -> Path:
    default = {
        "module_slug": "layered-functions",
        "module_uuid": LAYERED_UUID,
        "source_slug": "standards",
        "url": url,
        "rev": "layered-functions-v0.1.0",
    }
    default.update(default_changes)
    python = {**default, "module_slug": "python-toolchain", "module_uuid": PYTHON_UUID, "rev": "python-toolchain-v0.1.0"}
    raw = {
        **ENGINE_IDENTITY,
        "standards_slots": [
            {"slot_slug": "function-decomposition", "default_module": default},
            {"slot_slug": "language-toolchain", "default_module": python},
            {"slot_slug": "review-voice"},
        ],
    }
    path = tmp_path / "engine.yaml"
    path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    return path


class TestEngineDefaults:
    def test_defaults_fill_the_slots_nothing_selected_fills(self, workspace: Path, toolchains: SourceRepository, tmp_path: Path) -> None:
        applied = apply_engine_defaults(workspace, engine_file(tmp_path, toolchains.url))
        assert (applied.added, applied.kept, applied.without_default) == (
            ("function-decomposition", "language-toolchain"),
            (),
            ("review-voice",),
        )
        assert in_force_slugs(workspace) == ["layered-functions", "python-toolchain"]

    def test_a_workspace_choice_overrides_the_default(self, workspace: Path, toolchains: SourceRepository, tmp_path: Path) -> None:
        add_module(workspace, "rust-toolchain", "standards", "rust-toolchain-v0.1.0", toolchains.url)
        applied = apply_engine_defaults(workspace, engine_file(tmp_path, toolchains.url))
        assert applied.kept == ("language-toolchain",)
        assert in_force_slugs(workspace) == ["layered-functions", "rust-toolchain"]

    def test_a_project_choice_overrides_the_default(self, workspace: Path, toolchains: SourceRepository, tmp_path: Path) -> None:
        apply_engine_defaults(workspace, engine_file(tmp_path, toolchains.url))
        add_module(workspace, "rust-toolchain", "standards", "rust-toolchain-v0.1.0", project="platform-b")
        applied = apply_engine_defaults(workspace, engine_file(tmp_path, toolchains.url), project="platform-b")
        assert applied.added == ()
        assert in_force_slugs(workspace, "platform-b") == ["layered-functions", "rust-toolchain"]

    def test_defaults_applied_twice_add_nothing(self, workspace: Path, toolchains: SourceRepository, tmp_path: Path) -> None:
        apply_engine_defaults(workspace, engine_file(tmp_path, toolchains.url))
        before = (workspace / SELECTION_FILE).read_text(encoding="utf-8")
        assert apply_engine_defaults(workspace, engine_file(tmp_path, toolchains.url)).added == ()
        assert (workspace / SELECTION_FILE).read_text(encoding="utf-8") == before

    def test_a_default_that_does_not_fill_its_slot_is_refused(self, workspace: Path, toolchains: SourceRepository, tmp_path: Path) -> None:
        wrong = engine_file(
            tmp_path, toolchains.url, module_slug="function-inventory", module_uuid=INVENTORY_UUID, rev="function-inventory-v0.1.0"
        )
        with pytest.raises(ModuleResolutionFailed):
            apply_engine_defaults(workspace, wrong)
        assert not (workspace / SELECTION_FILE).exists()

    def test_an_engine_without_slots_has_no_defaults(self, workspace: Path, tmp_path: Path) -> None:
        path = tmp_path / "engine.yaml"
        path.write_text(yaml.safe_dump(ENGINE_IDENTITY, sort_keys=False), encoding="utf-8")
        with pytest.raises(InvalidArgument, match="declares no standards_slots"):
            apply_engine_defaults(workspace, path)

    def test_the_command(self, workspace: Path, toolchains: SourceRepository, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert module_main(["--root", str(workspace), "defaults", str(engine_file(tmp_path, toolchains.url))]) == 0
        out = capsys.readouterr().out
        assert "added the default for language-toolchain" in out
        assert "review-voice has no default" in out
        assert module_main(["--root", str(workspace), "which", "platform-a/x"]) == 0
        assert capsys.readouterr().out.strip() == str(workspace / LOCK_FILE)


class TestEngineIdentityWithSlots:
    def test_slots_are_accepted_last(self) -> None:
        identity = {**ENGINE_IDENTITY, "standards_slots": [{"slot_slug": "review-voice"}]}
        assert check_engine_identity("engine.yaml", identity) == []

    @pytest.mark.parametrize(
        ("slots", "expected"),
        [
            ([], "non-empty list"),
            ([{"slot": "x"}], "holds slot_slug"),
            ([{"slot_slug": "Bad"}], "slot_slug is lowercase"),
            ([{"slot_slug": "a"}, {"slot_slug": "a"}], "names each slot once"),
            ([{"slot_slug": "a", "default_module": {"module_slug": "x"}}], "default_module holds exactly"),
        ],
    )
    def test_malformed_slots(self, slots: object, expected: str) -> None:
        identity = {**ENGINE_IDENTITY, "standards_slots": slots}
        messages = [finding.message for finding in check_engine_identity("engine.yaml", identity)]
        assert any(expected in message for message in messages)

    def test_slots_come_last(self) -> None:
        identity = {"standards_slots": [{"slot_slug": "a"}], **ENGINE_IDENTITY}
        messages = [finding.message for finding in check_engine_identity("engine.yaml", identity)]
        assert any("then optionally standards_slots" in message for message in messages)

    def test_a_malformed_default_names_each_problem(self) -> None:
        default = {"module_slug": "X", "module_uuid": "nope", "source_slug": "S", "url": "ext::x", "rev": "a..b"}
        identity = {**ENGINE_IDENTITY, "standards_slots": [{"slot_slug": "a", "default_module": default}]}
        messages = [finding.message for finding in check_engine_identity("engine.yaml", identity)]
        assert len(messages) == 5

    def test_a_default_is_pinned_by_its_own_release_tag_or_a_commit(self) -> None:
        default = {"module_slug": "x", "module_uuid": LAYERED_UUID, "source_slug": "s", "url": "file:///s", "rev": "y-v0.1.0"}
        identity = {**ENGINE_IDENTITY, "standards_slots": [{"slot_slug": "a", "default_module": default}]}
        messages = [finding.message for finding in check_engine_identity("engine.yaml", identity)]
        assert any("the standard module's own release tag" in message for message in messages)
        default["rev"] = "x-v0.1.0"
        assert check_engine_identity("engine.yaml", identity) == []


def a_manifest(slug: str, slots: tuple[str, ...] = (), *ecosystems: str) -> ModuleManifest:
    return ModuleManifest(
        module_uuid=f"uuid-{slug}",
        module_slug=slug,
        module_name=slug,
        module_purpose=slug,
        standing="active",
        successor_module=None,
        defines_result_kind=None,
        fills_slots=slots,
        classifications=(("domain", ("technology",)), ("ecosystem", ecosystems)) if ecosystems else (),
        requires=(),
        document_kinds=None,
        templates=(),
        check_providers=(),
        guardrails=(),
    )


def vocabulary(**slots: str) -> SlotVocabulary:
    return SlotVocabulary(
        slots={slot.replace("_", "-"): SlotDefinition(slot.replace("_", "-"), takes, "test") for slot, takes in slots.items()}
    )


class TestInForce:
    def slugs(self, modules: list[ModuleManifest]) -> list[str]:
        return [module.module_slug for module in modules]

    def test_a_project_module_replaces_by_uuid_slug_or_slot(self) -> None:
        root = [a_manifest("a"), a_manifest("b", ("toolchain",)), a_manifest("c")]
        renamed_c = replace(a_manifest("c"), module_uuid="uuid-other")
        project = [a_manifest("rust", ("toolchain",)), renamed_c]
        assert self.slugs(in_force(root, project, (), lambda manifest: manifest, vocabulary(toolchain="one"))) == ["a", "rust", "c"]

    def test_a_slot_that_takes_many_replaces_nothing(self) -> None:
        root = [a_manifest("a", ("coverage",))]
        project = [a_manifest("b", ("coverage",))]
        assert self.slugs(in_force(root, project, (), lambda manifest: manifest, vocabulary(coverage="many"))) == ["a", "b"]

    def test_one_per_variant_replaces_only_the_same_variant(self) -> None:
        root = [a_manifest("py", ("mechanics",), "python"), a_manifest("rs", ("mechanics",), "rust"), a_manifest("any", ("mechanics",))]
        project = [a_manifest("py-2", ("mechanics",), "python")]
        kept = in_force(root, project, (), lambda manifest: manifest, vocabulary(mechanics="one-per-variant"))
        assert self.slugs(kept) == ["rs", "any", "py-2"]

    def test_one_per_variant_replaces_the_general_one_with_a_general_one(self) -> None:
        root = [a_manifest("py", ("mechanics",), "python"), a_manifest("any", ("mechanics",))]
        project = [a_manifest("any-2", ("mechanics",))]
        kept = in_force(root, project, (), lambda manifest: manifest, vocabulary(mechanics="one-per-variant"))
        assert self.slugs(kept) == ["py", "any-2"]

    def test_left_out_modules_go(self) -> None:
        root = [a_manifest("a"), a_manifest("b")]
        kept = in_force(root, [], (ModuleReference("uuid-a", "a"),), lambda manifest: manifest, EMPTY_VOCABULARY)
        assert self.slugs(kept) == ["b"]


class TestSlotRules:
    def test_a_slot_that_takes_one_names_every_filler(self) -> None:
        manifests = [a_manifest("a", ("x",)), a_manifest("b", ("x", "y")), a_manifest("c", ("y",))]
        assert slot_problems(manifests, vocabulary(x="one", y="one")) == [
            "the slot x takes one, and a and b fill it; select one",
            "the slot y takes one, and b and c fill it; select one",
        ]
        assert slot_problems([a_manifest("a", ("x",)), a_manifest("b")], vocabulary(x="one")) == []

    def test_a_slot_that_takes_many_takes_any_number(self) -> None:
        assert slot_problems([a_manifest("a", ("x",)), a_manifest("b", ("x",))], vocabulary(x="many")) == []

    def test_one_per_variant(self) -> None:
        rules = vocabulary(x="one-per-variant")
        assert slot_problems([a_manifest("a", ("x",), "python"), a_manifest("b", ("x",), "rust"), a_manifest("c", ("x",))], rules) == []
        assert slot_problems([a_manifest("a", ("x",), "python"), a_manifest("b", ("x",), "python")], rules) == [
            "the slot x takes one-per-variant, and a and b fill it for python; select one"
        ]
        assert slot_problems([a_manifest("a", ("x",)), a_manifest("b", ("x",))], rules) == [
            "the slot x takes one-per-variant, and a and b fill it as the general one; select one"
        ]

    def test_a_module_with_several_variants_fills_each(self) -> None:
        rules = vocabulary(x="one-per-variant")
        assert slot_problems([a_manifest("a", ("x",), "python", "rust"), a_manifest("b", ("x",), "rust")], rules) == [
            "the slot x takes one-per-variant, and a and b fill it for rust; select one"
        ]

    def test_an_unregistered_slot_is_refused(self) -> None:
        problems = slot_problems([a_manifest("a", ("x",), "cobol")], vocabulary())
        assert problems == ["the slot x (a) is defined in no slot registry in force (registries/slots.md)"]

    def test_a_required_slot_must_be_registered_and_filled(self) -> None:
        rules = vocabulary(x="one", y="one")
        assert slot_problems([a_manifest("a", ("x",))], rules, {"design": ["x", "y", "z"]}) == [
            "design requires the slot y, and nothing in force fills it; select a standard module for it",
            "design requires the slot z, which no slot registry in force defines",
        ]
        assert slot_problems([a_manifest("a", ("x",))], rules, {"design": ["x"]}) == []
