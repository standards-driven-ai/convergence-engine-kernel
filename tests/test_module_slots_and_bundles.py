"""Slot registries, slots that take several standard modules or one per variant, required slots, bundles, an engine's
default bundle, and when a lock is out of date.

A source repository built here holds a vocabulary standard module (the slot registry), language mechanics standard modules for two
ecosystems, coverage standard modules for a slot that takes many, and two bundles; it is reached by
`file://`, never the network."""

import subprocess
from pathlib import Path, PurePosixPath
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.errors import InvalidArgument, MalformedDocument, ModuleResolutionFailed
from convergence_engine_kernel.lint.checks import check_engine_identity
from convergence_engine_kernel.lint.module_checks import check_bundles
from convergence_engine_kernel.modules.cli import main as module_main
from convergence_engine_kernel.modules.loading import load_selected_modules, module_standings, read_lock
from convergence_engine_kernel.modules.operations import add_bundle, add_module, apply_engine_defaults, lock_modules
from convergence_engine_kernel.modules.selection import LOCK_FILE, SELECTION_FILE
from tests.conftest import fixed_uuid
from tests.test_modules import GIT, WORKSPACE_LINT, SourceRepository, manifest

VOCABULARY_UUID = fixed_uuid(801, 4)
PYTHON_UUID = fixed_uuid(802, 4)
RUST_UUID = fixed_uuid(803, 4)
GENERAL_UUID = fixed_uuid(804, 4)
PYTHON_2_UUID = fixed_uuid(805, 4)
UNIT_UUID = fixed_uuid(806, 4)
MUTATION_UUID = fixed_uuid(807, 4)
STACK_BUNDLE_UUID = fixed_uuid(808, 4)
OTHER_BUNDLE_UUID = fixed_uuid(809, 4)
ENGINE_UUID = fixed_uuid(810, 4)
VOICE_UUID = fixed_uuid(811, 4)

SLOTS = f"""---
registry_uuid: {fixed_uuid(812, 4)}
registry_slug: slots
title: "Slots"
document_schema_version: 2
standing: active
---

# Slots

The jobs a standard does.

| Slot | Takes | Definition | Membership test |
| --- | --- | --- | --- |
| `language-mechanics` | `one-per-variant` | How code in one language is written | Does it say how to write code in a language? |
| `test-coverage` | `many` | What tests must cover | Does it say what a test must cover? |
| `review-voice` | `one` | How a review reads | Does it say how a review is worded? |
"""


def selected(slug: str, module_uuid: str, rev: str | None = None) -> dict[str, str]:
    return {"module_slug": slug, "module_uuid": module_uuid, "source_slug": "standards", "rev": rev or f"{slug}-v0.1.0"}


def in_ecosystem(ecosystem: str) -> dict[str, list[str]]:
    return {"domain": ["technology"], "ecosystem": [ecosystem]}


def bundle(slug: str, bundle_uuid: str, url: str, modules: list[dict[str, str]], **extra: Any) -> str:
    raw = {
        "bundle_uuid": bundle_uuid,
        "bundle_slug": slug,
        "bundle_name": slug.replace("-", " ").capitalize(),
        "bundle_purpose": f"The {slug} bundle.",
        "standing": "active",
        "sources": [{"source_slug": "standards", "url": url}],
        "modules": modules,
        **extra,
    }
    return yaml.safe_dump(raw, sort_keys=False)


@pytest.fixture(scope="session")
def pristine_source(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("slots") / "standards"
    path.mkdir()
    source = SourceRepository(path)
    source.git("init", "-q")
    source.git("config", "uploadpack.allowFilter", "true")
    source.git("config", "uploadpack.allowAnySHA1InWant", "true")
    vocabulary = "standard-modules/general/standards-vocabulary"
    source.write(f"{vocabulary}/module.yaml", manifest("standards-vocabulary", VOCABULARY_UUID))
    source.write(f"{vocabulary}/registries/slots.md", SLOTS)
    needs_vocabulary = [{"module_uuid": VOCABULARY_UUID, "module_slug": "standards-vocabulary"}]
    modules = {
        "standard-modules/technology/python/python-mechanics": manifest(
            "python-mechanics",
            PYTHON_UUID,
            fills_slots=["language-mechanics"],
            classifications=in_ecosystem("python"),
            requires=needs_vocabulary,
        ),
        "standard-modules/technology/python/python-mechanics-strict": manifest(
            "python-mechanics-strict",
            PYTHON_2_UUID,
            fills_slots=["language-mechanics"],
            classifications=in_ecosystem("python"),
            requires=needs_vocabulary,
        ),
        "standard-modules/technology/rust/rust-mechanics": manifest(
            "rust-mechanics", RUST_UUID, fills_slots=["language-mechanics"], classifications=in_ecosystem("rust"), requires=needs_vocabulary
        ),
        "standard-modules/general/general-mechanics": manifest(
            "general-mechanics", GENERAL_UUID, fills_slots=["language-mechanics"], requires=needs_vocabulary
        ),
        "standard-modules/general/unit-coverage": manifest(
            "unit-coverage", UNIT_UUID, fills_slots=["test-coverage"], requires=needs_vocabulary
        ),
        "standard-modules/general/mutation-coverage": manifest(
            "mutation-coverage", MUTATION_UUID, fills_slots=["test-coverage"], requires=needs_vocabulary
        ),
        "standard-modules/general/plain-voice": manifest(
            "plain-voice", VOICE_UUID, fills_slots=["review-voice"], requires=needs_vocabulary
        ),
    }
    for directory, text in modules.items():
        source.write(f"{directory}/module.yaml", text)
        source.write(f"{directory}/standard.md", "# A standard\n")
    url = f"file://{path}"
    stack_members = [
        selected("standards-vocabulary", VOCABULARY_UUID),
        selected("python-mechanics", PYTHON_UUID),
        selected("unit-coverage", UNIT_UUID),
        selected("plain-voice", VOICE_UUID),
    ]
    source.write("bundles/python-stack/bundle.yaml", bundle("python-stack", STACK_BUNDLE_UUID, url, stack_members))
    other_members = [selected("standards-vocabulary", VOCABULARY_UUID), selected("python-mechanics-strict", PYTHON_2_UUID)]
    source.write("bundles/strict-python/bundle.yaml", bundle("strict-python", OTHER_BUNDLE_UUID, url, other_members))
    source.commit("Standards")
    source.git("tag", "v1")
    for slug in (*(PurePosixPath(directory).name for directory in modules), "standards-vocabulary"):
        source.git("tag", f"{slug}-v0.1.0")
    moved = [
        {**member, "rev": "python-mechanics-v0.2.0"} if member["module_slug"] == "python-mechanics" else member for member in stack_members
    ]
    source.write("bundles/strict-python/bundle.yaml", bundle("strict-python", OTHER_BUNDLE_UUID, url, [*other_members, moved[1]]))
    source.commit("Strict Python also pins the general Python mechanics, at another tag")
    source.git("tag", "v2")
    source.git("tag", "python-mechanics-v0.2.0")
    return path


@pytest.fixture
def source(pristine_source: Path) -> SourceRepository:
    """The source is only read, so every test shares it; its bundles name it by its own URL."""
    return SourceRepository(pristine_source)


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    path = tmp_path / "workspace"
    (path / "platform-a").mkdir(parents=True)
    (path / ".engine-lint.yaml").write_text(WORKSPACE_LINT, encoding="utf-8")
    return path


def write_selection(path: Path, raw: dict[str, Any]) -> None:
    (path / SELECTION_FILE).write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")


def a_selection(url: str, modules: list[dict[str, str]] | None = None, **extra: Any) -> dict[str, Any]:
    return {"sources": [{"source_slug": "standards", "url": url}], "modules": modules or [], **extra}


def in_force(root: Path, project: str | None = None) -> list[str]:
    return sorted(module.manifest.module_slug for module in load_selected_modules(root, project).modules)


def stack_bundle(rev: str = "v1") -> dict[str, str]:
    return {"bundle_slug": "python-stack", "bundle_uuid": STACK_BUNDLE_UUID, "source_slug": "standards", "rev": rev}


class TestSlotRegistry:
    def test_a_module_in_force_defines_the_slots(self, workspace: Path, source: SourceRepository) -> None:
        add_module(workspace, "standards-vocabulary", "standards", "standards-vocabulary-v0.1.0", source.url)
        add_module(workspace, "python-mechanics", "standards", "python-mechanics-v0.1.0")
        assert in_force(workspace) == ["python-mechanics", "standards-vocabulary"]

    def test_what_fills_a_slot_brings_the_registry_that_defines_it(self, workspace: Path, source: SourceRepository) -> None:
        write_selection(workspace, a_selection(source.url, [selected("unit-coverage", UNIT_UUID)]))
        lock_modules(workspace)
        assert in_force(workspace) == ["standards-vocabulary", "unit-coverage"]
        lock = read_lock(workspace)
        assert lock is not None
        assert {entry.module_slug: entry.required_by for entry in lock.modules} == {
            "standards-vocabulary": UNIT_UUID,
            "unit-coverage": None,
        }

    def test_the_repository_may_define_slots_itself(self, workspace: Path, source: SourceRepository) -> None:
        (workspace / "registries").mkdir()
        (workspace / "registries" / "slots.md").write_text(SLOTS.replace("`many`", "`one`"), encoding="utf-8")
        modules = [selected("standards-vocabulary", VOCABULARY_UUID), selected("unit-coverage", UNIT_UUID)]
        write_selection(workspace, a_selection(source.url, modules))
        with pytest.raises(
            MalformedDocument, match=r"test-coverage takes one in .* this repository and many in .* standards-vocabulary; a slot has one"
        ):
            lock_modules(workspace)

    def test_a_malformed_row_is_refused(self, workspace: Path, source: SourceRepository) -> None:
        (workspace / "registries").mkdir()
        (workspace / "registries" / "slots.md").write_text(SLOTS.replace("`many`", "`several`"), encoding="utf-8")
        write_selection(workspace, a_selection(source.url, [selected("standards-vocabulary", VOCABULARY_UUID)]))
        with pytest.raises(MalformedDocument, match="test-coverage takes `several`, which is not in registry:slot-cardinalities"):
            lock_modules(workspace)


class TestCardinality:
    def test_a_slot_that_takes_many(self, workspace: Path, source: SourceRepository) -> None:
        modules = [selected(slug, uuid) for slug, uuid in (("standards-vocabulary", VOCABULARY_UUID), ("unit-coverage", UNIT_UUID))]
        modules.append(selected("mutation-coverage", MUTATION_UUID))
        write_selection(workspace, a_selection(source.url, modules))
        lock_modules(workspace)
        assert in_force(workspace) == ["mutation-coverage", "standards-vocabulary", "unit-coverage"]

    def test_one_per_variant(self, workspace: Path, source: SourceRepository) -> None:
        slugs = [("standards-vocabulary", VOCABULARY_UUID), ("python-mechanics", PYTHON_UUID), ("rust-mechanics", RUST_UUID)]
        slugs.append(("general-mechanics", GENERAL_UUID))
        write_selection(workspace, a_selection(source.url, [selected(slug, uuid) for slug, uuid in slugs]))
        lock_modules(workspace)
        assert len(in_force(workspace)) == 4
        add_strict = a_selection(
            source.url, [*(selected(slug, uuid) for slug, uuid in slugs), selected("python-mechanics-strict", PYTHON_2_UUID)]
        )
        write_selection(workspace, add_strict)
        with pytest.raises(ModuleResolutionFailed, match="python-mechanics and python-mechanics-strict fill it for python"):
            lock_modules(workspace)

    def test_a_project_replaces_only_the_same_variant(self, workspace: Path, source: SourceRepository) -> None:
        slugs = [("standards-vocabulary", VOCABULARY_UUID), ("python-mechanics", PYTHON_UUID), ("rust-mechanics", RUST_UUID)]
        write_selection(workspace, a_selection(source.url, [selected(slug, uuid) for slug, uuid in slugs]))
        write_selection(
            workspace / "platform-a",
            {"sources": [], "modules": [selected("python-mechanics-strict", PYTHON_2_UUID)]},
        )
        lock_modules(workspace)
        assert in_force(workspace, "platform-a") == ["python-mechanics-strict", "rust-mechanics", "standards-vocabulary"]


class TestRequiredSlots:
    def engines(self, *required: str) -> list[dict[str, Any]]:
        return [{"engine_slug": "software-design", "engine_uuid": ENGINE_UUID, "required_slots": list(required)}]

    def test_a_required_slot_must_be_filled(self, workspace: Path, source: SourceRepository) -> None:
        modules = [selected("standards-vocabulary", VOCABULARY_UUID), selected("plain-voice", VOICE_UUID)]
        write_selection(workspace, a_selection(source.url, modules, engines=self.engines("review-voice")))
        lock_modules(workspace)
        write_selection(workspace, a_selection(source.url, modules[:1], engines=self.engines("review-voice")))
        with pytest.raises(ModuleResolutionFailed, match="software-design requires the slot review-voice, and nothing in force fills it"):
            lock_modules(workspace)

    def test_a_project_answers_for_the_root_engines_too(self, workspace: Path, source: SourceRepository) -> None:
        modules = [selected("standards-vocabulary", VOCABULARY_UUID), selected("plain-voice", VOICE_UUID)]
        write_selection(workspace, a_selection(source.url, modules, engines=self.engines("review-voice")))
        voice = {"module_uuid": VOICE_UUID, "module_slug": "plain-voice"}
        write_selection(workspace / "platform-a", {"sources": [], "modules": [], "without": [voice]})
        with pytest.raises(ModuleResolutionFailed, match="in the project platform-a: software-design requires the slot review-voice"):
            lock_modules(workspace)

    def test_loading_checks_required_slots_too(self, workspace: Path, source: SourceRepository) -> None:
        modules = [selected("standards-vocabulary", VOCABULARY_UUID), selected("plain-voice", VOICE_UUID)]
        write_selection(workspace, a_selection(source.url, modules))
        lock_modules(workspace)
        lock = (workspace / LOCK_FILE).read_text(encoding="utf-8")
        write_selection(workspace, a_selection(source.url, modules, engines=self.engines("test-coverage")))
        (workspace / LOCK_FILE).write_text(lock, encoding="utf-8")
        with pytest.raises(ModuleResolutionFailed):
            load_selected_modules(workspace)


class TestBundles:
    def test_a_bundle_brings_its_modules(self, workspace: Path, source: SourceRepository) -> None:
        write_selection(workspace, a_selection(source.url, bundles=[stack_bundle()]))
        lock_modules(workspace)
        assert in_force(workspace) == ["plain-voice", "python-mechanics", "standards-vocabulary", "unit-coverage"]
        lock = read_lock(workspace)
        assert lock is not None
        assert {entry.from_bundle for entry in lock.modules} == {STACK_BUNDLE_UUID}
        assert [entry.bundle_slug for entry in lock.bundles] == ["python-stack"]
        assert lock.bundles[0].commit == source.git("rev-parse", "v1")

    def test_a_module_line_settles_the_pin(self, workspace: Path, source: SourceRepository) -> None:
        own = selected("python-mechanics", PYTHON_UUID, rev="python-mechanics-v0.2.0")
        write_selection(workspace, a_selection(source.url, [own], bundles=[stack_bundle()]))
        lock_modules(workspace)
        lock = read_lock(workspace)
        assert lock is not None
        python = next(entry for entry in lock.modules if entry.module_slug == "python-mechanics")
        assert (python.rev, python.from_bundle) == ("python-mechanics-v0.2.0", None)

    def test_without_leaves_a_member_out(self, workspace: Path, source: SourceRepository) -> None:
        voice = {"module_uuid": VOICE_UUID, "module_slug": "plain-voice"}
        write_selection(workspace, a_selection(source.url, bundles=[stack_bundle()], without=[voice]))
        lock_modules(workspace)
        assert "plain-voice" not in in_force(workspace)

    def test_without_that_leaves_nothing_out_is_refused(self, workspace: Path, source: SourceRepository) -> None:
        rust = {"module_uuid": RUST_UUID, "module_slug": "rust-mechanics"}
        write_selection(workspace, a_selection(source.url, bundles=[stack_bundle()], without=[rust]))
        with pytest.raises(ModuleResolutionFailed, match=r"without names rust-mechanics .* which no selected bundle holds"):
            lock_modules(workspace)

    def test_two_bundles_that_pin_one_module_differently_stop(self, workspace: Path, source: SourceRepository) -> None:
        strict = {"bundle_slug": "strict-python", "bundle_uuid": OTHER_BUNDLE_UUID, "source_slug": "standards", "rev": "v2"}
        write_selection(workspace, a_selection(source.url, bundles=[stack_bundle(), strict]))
        with pytest.raises(ModuleResolutionFailed, match="pin python-mechanics differently; select it yourself"):
            lock_modules(workspace)

    def test_a_selected_bundle_must_be_where_its_slug_says(self, workspace: Path, source: SourceRepository) -> None:
        missing = {"bundle_slug": "no-such-bundle", "bundle_uuid": OTHER_BUNDLE_UUID, "source_slug": "standards", "rev": "v1"}
        write_selection(workspace, a_selection(source.url, bundles=[missing]))
        with pytest.raises(ModuleResolutionFailed, match="is nowhere"):
            lock_modules(workspace)

    def test_a_bundle_named_with_another_uuid_is_refused(self, workspace: Path, source: SourceRepository) -> None:
        wrong = {**stack_bundle(), "bundle_uuid": OTHER_BUNDLE_UUID}
        write_selection(workspace, a_selection(source.url, bundles=[wrong]))
        with pytest.raises(ModuleResolutionFailed, match="not the selected python-stack"):
            lock_modules(workspace)

    def test_changing_the_bundle_rev_makes_the_lock_stale(self, workspace: Path, source: SourceRepository) -> None:
        write_selection(workspace, a_selection(source.url, bundles=[stack_bundle()]))
        lock_modules(workspace)
        write_selection(workspace, a_selection(source.url, bundles=[stack_bundle("v2")]))
        with pytest.raises(ModuleResolutionFailed, match="the bundle python-stack is locked with a different slug, source or rev"):
            load_selected_modules(workspace)


class TestAddingABundle:
    def test_a_bundle_is_selected_by_slug_with_its_uuid_filled_in_and_locked(self, workspace: Path, source: SourceRepository) -> None:
        locked = add_bundle(workspace, "python-stack", "v1", "standards", source.url)
        assert (locked.bundle_uuid, locked.rev, locked.commit) == (STACK_BUNDLE_UUID, "v1", source.git("rev-parse", "v1"))
        selection = yaml.safe_load((workspace / SELECTION_FILE).read_text(encoding="utf-8"))
        assert selection["bundles"] == [stack_bundle()]
        assert selection["sources"] == [{"source_slug": "standards", "url": source.url}]
        assert in_force(workspace) == ["plain-voice", "python-mechanics", "standards-vocabulary", "unit-coverage"]

    def test_the_rev_chooses_the_bundle_text(self, workspace: Path, source: SourceRepository, tmp_path: Path) -> None:
        """At v1 strict-python holds its own mechanics; at v2 it adds the general Python mechanics, which fill the same slot."""
        add_bundle(workspace, "strict-python", "v1", "standards", source.url)
        assert in_force(workspace) == ["python-mechanics-strict", "standards-vocabulary"]
        other = tmp_path / "other"
        other.mkdir()
        (other / ".engine-lint.yaml").write_text(WORKSPACE_LINT, encoding="utf-8")
        with pytest.raises(ModuleResolutionFailed, match="python-mechanics and python-mechanics-strict fill it for python"):
            add_bundle(other, "strict-python", "v2", "standards", source.url)
        assert not (other / SELECTION_FILE).exists()

    def test_a_project_selects_one_with_the_roots_source(self, workspace: Path, source: SourceRepository) -> None:
        add_module(workspace, "standards-vocabulary", "standards", "standards-vocabulary-v0.1.0", source.url)
        add_bundle(workspace, "python-stack", "v1", "standards", project="platform-a")
        assert in_force(workspace, "platform-a") == ["plain-voice", "python-mechanics", "standards-vocabulary", "unit-coverage"]
        assert in_force(workspace) == ["standards-vocabulary"]

    def test_the_command_selects_it_and_says_so(
        self, workspace: Path, source: SourceRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        argv = ["--root", str(workspace), "add-bundle", "python-stack", "--rev", "v1", "--source", "standards", "--url", source.url]
        assert module_main(argv) == 0
        assert f"selected the bundle python-stack at v1 ({STACK_BUNDLE_UUID})" in capsys.readouterr().out

    @pytest.mark.parametrize(
        ("bundle_slug", "rev", "url", "refusal"),
        [
            ("python-stack", "v1", None, "the source standards is new; give its --url"),
            ("python-stack", "v1", "http://example.invalid/standards", "must be an https://"),
            ("python-stack", "a..b", "SOURCE", "is not a tag or a full commit"),
        ],
    )
    def test_a_bad_source_or_rev_is_refused_before_anything_is_written(
        self, workspace: Path, source: SourceRepository, bundle_slug: str, rev: str, url: str | None, refusal: str
    ) -> None:
        with pytest.raises(InvalidArgument, match=refusal):
            add_bundle(workspace, bundle_slug, rev, "standards", source.url if url == "SOURCE" else url)
        assert not (workspace / SELECTION_FILE).exists()

    def test_a_bundle_already_selected_is_refused(self, workspace: Path, source: SourceRepository) -> None:
        add_bundle(workspace, "python-stack", "v1", "standards", source.url)
        with pytest.raises(InvalidArgument, match="already selected; change its rev"):
            add_bundle(workspace, "python-stack", "v2", "standards")

    def test_a_bundle_the_source_does_not_publish_is_refused(self, workspace: Path, source: SourceRepository) -> None:
        with pytest.raises(ModuleResolutionFailed, match="the bundle no-such-bundle is nowhere"):
            add_bundle(workspace, "no-such-bundle", "v1", "standards", source.url)
        assert not (workspace / SELECTION_FILE).exists()


class TestEngineDefaultBundle:
    def engine_file(self, tmp_path: Path, url: str) -> Path:
        raw = {
            "engine_uuid": ENGINE_UUID,
            "engine_slug": "software-design",
            "engine_name": "Software Design",
            "engine_purpose": "Designs software.",
            "engine_version": "0.1.0",
            "produced_result_kinds": [],
            "standards_slots": [
                {"slot_slug": "language-mechanics", "required": True},
                {"slot_slug": "review-voice", "required": True},
                {"slot_slug": "test-coverage"},
            ],
            "standards_default_bundle": {**stack_bundle(), "url": url},
        }
        path = tmp_path / "engine.yaml"
        path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
        return path

    def test_the_default_bundle_goes_in_and_the_engine_is_recorded(self, workspace: Path, source: SourceRepository, tmp_path: Path) -> None:
        applied = apply_engine_defaults(workspace, self.engine_file(tmp_path, source.url))
        assert (applied.bundle, applied.declined) == ("python-stack", ())
        selection = yaml.safe_load((workspace / SELECTION_FILE).read_text(encoding="utf-8"))
        assert selection["engines"] == [
            {"engine_slug": "software-design", "engine_uuid": ENGINE_UUID, "required_slots": ["language-mechanics", "review-voice"]}
        ]
        assert in_force(workspace) == ["plain-voice", "python-mechanics", "standards-vocabulary", "unit-coverage"]

    def test_a_member_whose_slot_is_filled_is_left_out(self, workspace: Path, source: SourceRepository, tmp_path: Path) -> None:
        add_module(workspace, "standards-vocabulary", "standards", "standards-vocabulary-v0.1.0", source.url)
        add_module(workspace, "rust-mechanics", "standards", "rust-mechanics-v0.1.0")
        applied = apply_engine_defaults(workspace, self.engine_file(tmp_path, source.url))
        assert applied.declined == ("python-mechanics",)
        assert "python-mechanics" not in in_force(workspace)

    def test_a_required_slot_left_unfilled_stops_the_defaults(self, workspace: Path, source: SourceRepository, tmp_path: Path) -> None:
        path = self.engine_file(tmp_path, source.url)
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        del raw["standards_default_bundle"]
        path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
        add_module(workspace, "standards-vocabulary", "standards", "standards-vocabulary-v0.1.0", source.url)
        before = (workspace / SELECTION_FILE).read_text(encoding="utf-8")
        with pytest.raises(ModuleResolutionFailed, match="software-design requires the slot language-mechanics"):
            apply_engine_defaults(workspace, path)
        assert (workspace / SELECTION_FILE).read_text(encoding="utf-8") == before

    def test_engine_identity_accepts_required_slots_and_a_default_bundle(self, tmp_path: Path) -> None:
        raw = yaml.safe_load(self.engine_file(tmp_path, "file:///standards").read_text(encoding="utf-8"))
        assert check_engine_identity("engine.yaml", raw) == []
        reordered = {key: raw[key] for key in [*list(raw)[:-2], "standards_default_bundle", "standards_slots"]}
        messages = [finding.message for finding in check_engine_identity("engine.yaml", reordered)]
        assert any("then optionally standards_slots, standards_default_bundle" in message for message in messages)
        raw["standards_slots"][0]["required"] = False
        raw["standards_default_bundle"] = {"bundle_slug": "x"}
        messages = [finding.message for finding in check_engine_identity("engine.yaml", raw)]
        assert any("required is true when present" in message for message in messages)
        assert any("standards_default_bundle holds exactly" in message for message in messages)


class TestBundleManifestLint:
    def check(self, files: dict[str, str]) -> list[str]:
        return [f"{finding.path}: {finding.message}" for finding in check_bundles(frozenset(files), files.__getitem__, module_standings())]

    def test_a_good_bundle_is_clean(self) -> None:
        text = bundle("python-stack", STACK_BUNDLE_UUID, "file:///standards", [selected("python-mechanics", PYTHON_UUID)])
        assert self.check({"bundles/python-stack/bundle.yaml": text}) == []

    def test_findings(self) -> None:
        good = bundle("python-stack", STACK_BUNDLE_UUID, "file:///standards", [selected("python-mechanics", PYTHON_UUID)])
        nested = yaml.safe_load(good) | {"bundles": []}
        found = self.check(
            {
                "bundles/elsewhere/bundle.yaml": good,
                "bundles/python-stack/bundle.yaml": good,
                "bundles/nested/bundle.yaml": yaml.safe_dump(nested),
                "bundles/empty/bundle.yaml": bundle("empty", OTHER_BUNDLE_UUID, "file:///standards", []),
            }
        )
        assert any("a bundle never names another bundle" in message for message in found)
        assert any("a bundle lists at least one standard module" in message for message in found)
        assert any("a bundle's directory is named for its slug, python-stack" in message for message in found)
        assert any(f"the bundle UUID {STACK_BUNDLE_UUID} is also used by" in message for message in found)


class TestWhenALockIsOutOfDate:
    """A lock is out of date only when a selection file it was written from changes."""

    def git(self, root: Path, *arguments: str) -> str:
        return subprocess.run([*GIT, *arguments], cwd=root, check=True, capture_output=True, text=True).stdout.strip()

    def test_an_unrelated_change_at_the_root_or_a_merge_leaves_it_in_force(self, workspace: Path, source: SourceRepository) -> None:
        add_module(workspace, "standards-vocabulary", "standards", "standards-vocabulary-v0.1.0", source.url)
        add_module(workspace, "plain-voice", "standards", "plain-voice-v0.1.0", project="platform-a")
        locks = {path: path.read_text(encoding="utf-8") for path in (workspace / LOCK_FILE, workspace / "platform-a" / LOCK_FILE)}
        (workspace / ".gitignore").write_text(".engine-modules/\n", encoding="utf-8")
        self.git(workspace, "init", "-q", "-b", "main")
        self.git(workspace, "add", "-A")
        self.git(workspace, "commit", "-q", "-m", "Select standards")
        self.git(workspace, "checkout", "-q", "-b", "notes")
        (workspace / "notes.txt").write_text("a note at the root\n", encoding="utf-8")
        (workspace / "platform-a" / "app.py").write_text("print('hello')\n", encoding="utf-8")
        self.git(workspace, "add", "-A")
        self.git(workspace, "commit", "-q", "-m", "Unrelated changes")
        self.git(workspace, "checkout", "-q", "main")
        (workspace / "README.md").write_text("# Workspace\n", encoding="utf-8")
        self.git(workspace, "add", "-A")
        self.git(workspace, "commit", "-q", "-m", "Another unrelated change")
        self.git(workspace, "merge", "-q", "--no-edit", "notes")
        assert in_force(workspace) == ["standards-vocabulary"]
        assert in_force(workspace, "platform-a") == ["plain-voice", "standards-vocabulary"]
        lock_modules(workspace)
        assert {path: path.read_text(encoding="utf-8") for path in locks} == locks

    def test_a_change_to_a_selection_file_makes_it_stale(self, workspace: Path, source: SourceRepository) -> None:
        add_module(workspace, "standards-vocabulary", "standards", "standards-vocabulary-v0.1.0", source.url)
        selection = workspace / SELECTION_FILE
        selection.write_text(selection.read_text(encoding="utf-8") + "# a comment changes the file\n", encoding="utf-8")
        with pytest.raises(ModuleResolutionFailed, match="a selection changed since the lock was written"):
            load_selected_modules(workspace)
