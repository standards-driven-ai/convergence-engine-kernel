"""Selecting, locking, syncing and loading standard modules from a local fixture source repository, and what the kernel's tools
do with them. The source is a git repository built from `tests/fixtures/standard-modules/standards-repository` (the use-case
standard module) plus small standard modules written here; it is reached by `file://`, never the network."""

import datetime
import shutil
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.context_retrieval import relations
from convergence_engine_kernel.context_retrieval.answers import Answer
from convergence_engine_kernel.context_retrieval.index import declarations_in_force, load_catalog, open_current_index
from convergence_engine_kernel.document_kinds import kernel_kinds
from convergence_engine_kernel.documents.cli import main as document_main
from convergence_engine_kernel.documents.create import cited_documents_lines, create_waiver, find_document
from convergence_engine_kernel.documents.guardrails_in_force import guardrails_in_force
from convergence_engine_kernel.errors import (
    CheckProviderFailed,
    InvalidArgument,
    MalformedDocument,
    ModuleResolutionFailed,
    ModulesNotSynced,
)
from convergence_engine_kernel.grants.workspaces import WORKSPACE_DIRECTORY_VARIABLE
from convergence_engine_kernel.lint.cli import main as lint_main
from convergence_engine_kernel.lint.config import read_config
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.lint.runner import lint_repository, vocabularies_for
from convergence_engine_kernel.modules import git_source
from convergence_engine_kernel.modules.cache import CACHE_DIRECTORY, module_directory
from convergence_engine_kernel.modules.cli import main as module_main
from convergence_engine_kernel.modules.git_source import GitSource
from convergence_engine_kernel.modules.loading import kinds_in_force, load_selected_modules, module_standings, session_text
from convergence_engine_kernel.modules.manifest import manifest_problems
from convergence_engine_kernel.modules.operations import add_module, add_modules, list_modules, lock_modules, sync_modules
from convergence_engine_kernel.modules.selection import LOCK_FILE, SELECTION_FILE, selection_digest
from convergence_engine_kernel.procedures.operations import open_runs, procedure_set_problems, start_run
from convergence_engine_kernel.procedures.store import load_procedure_set
from convergence_engine_kernel.review.battery import gate_merge
from convergence_engine_kernel.review.guardrails import available_guardrails
from convergence_engine_kernel.statements.coverage import requirements
from tests.conftest import fixed_uuid
from tests.test_grants import (
    DELEGATE,
    DELEGATED_GRANT,
    DELEGATED_SLUG,
    GIVEN_MARK,
    ROOT_GRANT,
    ROOT_HOLDER,
    ROOT_MARK,
    ROOT_SLUG,
    WORKSPACE,
    WORKSPACE_IDENTITY,
    committed,
    git,
    grant_text,
    member_text,
    write,
)
from tests.test_grants import WORKSPACE_LINT as GROUP_LINT
from tests.test_procedures import ARTICLE_RELEASE, RELEASE, SESSION, with_procedures

FIXTURE = Path(__file__).parent / "fixtures" / "standard-modules" / "standards-repository"
USE_CASE = "standard-modules/result-kind/use-case"
USE_CASE_UUID = "fe79bf28-0019-49a1-aeef-c8c23ff08628"
LAYERED_UUID = fixed_uuid(601, 4)
INVENTORY_UUID = fixed_uuid(602, 4)
GIT = ["git", "-c", "user.name=test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false"]
WORKSPACE_LINT = """governed_dirs: [use-cases]
scanned_suffixes: [".md"]
excluded_dirs: [".git"]
"""


class SourceRepository:
    def __init__(self, path: Path) -> None:
        self.path = path

    @property
    def url(self) -> str:
        return f"file://{self.path}"

    def git(self, *arguments: str) -> str:
        completed = subprocess.run([*GIT, *arguments], cwd=self.path, check=True, capture_output=True, text=True)
        return completed.stdout.strip()

    def write(self, relative: str, text: str) -> None:
        target = self.path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def commit(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def has_object(self, cache_repository: Path, spec: str) -> bool:
        """Whether the object is in a cache repository, asked without letting git fetch it."""
        object_id = self.git("rev-parse", spec)
        listing = subprocess.run(
            ["git", "rev-list", "--objects", "--missing=print", "--no-walk", object_id],
            cwd=cache_repository,
            capture_output=True,
            text=True,
            check=False,
        )
        return listing.returncode == 0 and f"?{object_id}" not in listing.stdout


def manifest(slug: str, module_uuid: str, standing: str = "active", **extra: Any) -> str:
    raw = {
        "module_uuid": module_uuid,
        "module_slug": slug,
        "module_name": slug.replace("-", " ").capitalize(),
        "module_purpose": f"The {slug} standard.",
        "standing": standing,
        **extra,
    }
    return yaml.safe_dump(raw, sort_keys=False)


@pytest.fixture(scope="session")
def pristine_standards(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Built once; each test copies it, so a test may change its own source freely."""
    return build_standards(tmp_path_factory.mktemp("pristine") / "standards")


def build_standards(path: Path) -> Path:
    """The fixture source: the use-case standard module and two small standard modules, each tagged at its first release."""
    shutil.copytree(FIXTURE, path)
    source = SourceRepository(path)
    source.git("init", "-q")
    source.git("config", "uploadpack.allowFilter", "true")
    source.git("config", "uploadpack.allowAnySHA1InWant", "true")
    source.write("standard-modules/general/layered-functions/module.yaml", manifest("layered-functions", LAYERED_UUID))
    source.write("standard-modules/general/layered-functions/standard.md", "# Layered functions\n\nThe layers.\n")
    requires = [{"module_uuid": LAYERED_UUID, "module_slug": "layered-functions"}]
    source.write(
        "standard-modules/general/function-inventory/module.yaml", manifest("function-inventory", INVENTORY_UUID, requires=requires)
    )
    source.write("standard-modules/general/function-inventory/standard.md", "# Function inventory\n")
    source.commit("The fixture standards")
    for slug in ("use-case", "layered-functions", "function-inventory"):
        source.git("tag", f"{slug}-v0.1.0")
    source.git("tag", "-a", "use-case-v0.1.1", "-m", "an annotated tag")
    return path


@pytest.fixture
def standards(tmp_path: Path, pristine_standards: Path) -> SourceRepository:
    path = tmp_path / "standards"
    shutil.copytree(pristine_standards, path, symlinks=True)
    return SourceRepository(path)


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    path = tmp_path / "workspace"
    path.mkdir()
    (path / ".engine-lint.yaml").write_text(WORKSPACE_LINT, encoding="utf-8")
    (path / "use-cases").mkdir()
    return path


@pytest.fixture(scope="session")
def pristine_selected(tmp_path_factory: pytest.TempPathFactory, pristine_standards: Path) -> Path:
    """A workspace that selected the use-case standard module at v1, locked and synced, built once."""
    path = tmp_path_factory.mktemp("selected") / "workspace"
    (path / "use-cases").mkdir(parents=True)
    (path / ".engine-lint.yaml").write_text(WORKSPACE_LINT, encoding="utf-8")
    add_module(path, "use-case", "standards", "use-case-v0.1.0", SourceRepository(pristine_standards).url)
    return path


@pytest.fixture
def selected(tmp_path: Path, pristine_selected: Path) -> Path:
    """A copy of that workspace, cache included, for a test that changes nothing at the source."""
    path = tmp_path / "workspace"
    shutil.copytree(pristine_selected, path, symlinks=True)
    return path


def select(workspace: Path, standards: SourceRepository, slug: str = "use-case", rev: str | None = None) -> None:
    add_module(workspace, slug, "standards", rev or f"{slug}-v0.1.0", standards.url)


def release(standards: SourceRepository, slug: str, version: str = "0.2.0") -> str:
    """Tag the source's head as the standard module's release, and return the tag."""
    tag = f"{slug}-v{version}"
    standards.git("tag", tag)
    return tag


def lint_with_modules(root: Path, notices: bool = False) -> list[Finding]:
    """What lint finds; notices only when asked, since they never fail."""
    modules = load_selected_modules(root)
    config = read_config(root, modules.kinds, modules.check_ids)
    findings = lint_repository(root, config, vocabularies_for(modules), None, modules.kinds, modules)
    return [finding for finding in findings if notices or config.severities[finding.check_id] != "notice"]


def example(name: str) -> str:
    return (FIXTURE / USE_CASE / "examples" / name / "renew-a-library-loan.md").read_text(encoding="utf-8")


class TestAdd:
    def test_fills_uuid_and_version_from_the_manifest_and_locks(self, workspace: Path, standards: SourceRepository) -> None:
        locked = add_module(workspace, "use-case", "standards", "use-case-v0.1.0", standards.url)
        assert (locked.module_uuid, locked.version, locked.path) == (USE_CASE_UUID, "0.1.0", USE_CASE)
        assert locked.commit == standards.git("rev-parse", "use-case-v0.1.0")
        assert locked.tree == standards.git("rev-parse", f"use-case-v0.1.0:{USE_CASE}")
        selection = yaml.safe_load((workspace / SELECTION_FILE).read_text(encoding="utf-8"))
        assert selection["modules"] == [
            {"module_slug": "use-case", "module_uuid": USE_CASE_UUID, "source_slug": "standards", "rev": "use-case-v0.1.0"}
        ]
        assert (workspace / LOCK_FILE).is_file()
        assert (module_directory(workspace, USE_CASE_UUID, locked.commit) / "document-kinds.yaml").is_file()

    def test_fetches_only_the_selected_module(self, workspace: Path, standards: SourceRepository) -> None:
        select(workspace, standards)
        cache_repository = GitSource(workspace / CACHE_DIRECTORY, standards.url).repository
        assert standards.has_object(cache_repository, f"use-case-v0.1.0:{USE_CASE}/definition.md")
        assert not standards.has_object(cache_repository, "use-case-v0.1.0:standard-modules/general/layered-functions/standard.md")
        assert standards.has_object(
            cache_repository, "use-case-v0.1.0:standard-modules/general/layered-functions"
        )  # its directory entry only

    def test_an_annotated_tag_resolves_to_its_commit(self, workspace: Path, standards: SourceRepository) -> None:
        locked = add_module(workspace, "use-case", "standards", "use-case-v0.1.1", standards.url)
        assert locked.commit == standards.git("rev-parse", "use-case-v0.1.0^{commit}")

    def test_a_full_commit_is_a_pin(self, workspace: Path, standards: SourceRepository) -> None:
        commit = standards.git("rev-parse", "use-case-v0.1.0")
        assert add_module(workspace, "use-case", "standards", commit, standards.url).commit == commit

    def test_a_branch_is_refused(self, workspace: Path, standards: SourceRepository) -> None:
        standards.git("branch", "use-case-v0.9.0")
        with pytest.raises(ModuleResolutionFailed, match="a branch"):
            add_module(workspace, "use-case", "standards", "use-case-v0.9.0", standards.url)
        assert not (workspace / SELECTION_FILE).exists()

    def test_an_unknown_tag(self, workspace: Path, standards: SourceRepository) -> None:
        with pytest.raises(ModuleResolutionFailed, match=r"no tag use-case-v9\.0\.0"):
            add_module(workspace, "use-case", "standards", "use-case-v9.0.0", standards.url)

    def test_an_unknown_slug(self, workspace: Path, standards: SourceRepository) -> None:
        commit = standards.git("rev-parse", "use-case-v0.1.0")
        with pytest.raises(ModuleResolutionFailed, match="no standard module use-cases"):
            add_module(workspace, "use-cases", "standards", commit, standards.url)

    def test_a_new_source_needs_its_url(self, workspace: Path, standards: SourceRepository) -> None:
        with pytest.raises(InvalidArgument, match="give its --url"):
            add_module(workspace, "use-case", "standards", "use-case-v0.1.0")

    def test_a_source_keeps_one_url(self, workspace: Path, standards: SourceRepository) -> None:
        select(workspace, standards)
        with pytest.raises(InvalidArgument, match="has one URL"):
            add_module(workspace, "layered-functions", "standards", "layered-functions-v0.1.0", "file:///elsewhere")

    def test_a_refused_url(self, workspace: Path) -> None:
        with pytest.raises(InvalidArgument, match="must be an https"):
            add_module(workspace, "use-case", "standards", "use-case-v0.1.0", "ext::sh -c id")

    def test_a_module_is_added_once(self, workspace: Path, standards: SourceRepository) -> None:
        select(workspace, standards)
        with pytest.raises(InvalidArgument, match="already selected"):
            add_module(workspace, "use-case", "standards", "use-case-v0.1.0")

    def test_what_a_module_requires_comes_with_it_at_its_newest_release(self, workspace: Path, standards: SourceRepository) -> None:
        standards.git("tag", "layered-functions-v0.0.9")
        select(workspace, standards, "function-inventory")
        selection = yaml.safe_load((workspace / SELECTION_FILE).read_text(encoding="utf-8"))
        assert [module["module_slug"] for module in selection["modules"]] == ["function-inventory"]
        by_slug = {entry.module_slug: entry for entry in lock_modules(workspace)[None].modules}
        assert by_slug["layered-functions"].rev == "layered-functions-v0.1.0"
        assert by_slug["layered-functions"].required_by == INVENTORY_UUID
        assert by_slug["function-inventory"].is_selected
        assert load_selected_modules(workspace).modules[1].manifest.module_slug == "layered-functions"

    def test_a_required_module_with_no_release_fails_and_writes_nothing(self, workspace: Path, standards: SourceRepository) -> None:
        standards.git("tag", "-d", "layered-functions-v0.1.0")
        with pytest.raises(
            ModuleResolutionFailed, match=f"function-inventory requires layered-functions \\({LAYERED_UUID}\\), which nothing selects"
        ):
            select(workspace, standards, "function-inventory")
        assert not (workspace / SELECTION_FILE).exists()

    def test_several_modules_are_added_and_locked_once(self, workspace: Path, standards: SourceRepository) -> None:
        added = add_modules(workspace, [("function-inventory", None), ("use-case", "use-case-v0.1.1")], "standards", standards.url)
        assert [(entry.module_slug, entry.rev) for entry in added] == [
            ("function-inventory", "function-inventory-v0.1.0"),
            ("use-case", "use-case-v0.1.1"),
        ]
        assert {entry.module_slug for entry in lock_modules(workspace)[None].modules} == {
            "function-inventory",
            "layered-functions",
            "use-case",
        }

    def test_a_module_named_twice_in_one_add_is_refused(self, workspace: Path, standards: SourceRepository) -> None:
        with pytest.raises(InvalidArgument, match="name each standard module to add once"):
            add_modules(workspace, [("use-case", None), ("use-case", None)], "standards", standards.url)

    def test_a_module_with_no_release_needs_its_rev(self, workspace: Path, standards: SourceRepository) -> None:
        with pytest.raises(InvalidArgument, match="no release"):
            add_modules(workspace, [("rulings", None)], "standards", standards.url)

    def test_a_met_requirement(self, workspace: Path, standards: SourceRepository) -> None:
        select(workspace, standards, "layered-functions")
        add_module(workspace, "function-inventory", "standards", "function-inventory-v0.1.0")
        assert [listing.locked.module_slug for listing in list_modules(workspace)] == ["function-inventory", "layered-functions"]


class TestLock:
    def test_a_path_is_not_identity_so_a_moved_module_is_found_again(self, workspace: Path, standards: SourceRepository) -> None:
        select(workspace, standards)
        standards.git("mv", USE_CASE, "standard-modules/use-case")
        standards.commit("Move the use-case standard module")
        set_rev(workspace, "use-case", release(standards, "use-case"))
        (locked,) = lock_modules(workspace)[None].modules
        assert locked.path == "standard-modules/use-case"

    def test_a_renamed_slug_fails_naming_the_new_one(self, workspace: Path, standards: SourceRepository) -> None:
        select(workspace, standards)
        renamed = (
            (standards.path / USE_CASE / "module.yaml")
            .read_text(encoding="utf-8")
            .replace("module_slug: use-case", "module_slug: use-cases")
        )
        standards.write(f"{USE_CASE}/module.yaml", renamed)
        standards.git("mv", USE_CASE, "standard-modules/result-kind/use-cases")
        standards.commit("Rename the standard module")
        set_rev(workspace, "use-case", release(standards, "use-case"))
        with pytest.raises(ModuleResolutionFailed, match=f"standard module {USE_CASE_UUID} is named use-cases"):
            lock_modules(workspace)

    def test_a_slug_now_naming_another_module_fails(self, workspace: Path, standards: SourceRepository) -> None:
        select(workspace, standards, "layered-functions")
        standards.write("standard-modules/general/layered-functions/module.yaml", manifest("layered-functions", fixed_uuid(777, 4)))
        standards.commit("Another publisher's layered-functions")
        set_rev(workspace, "layered-functions", release(standards, "layered-functions"))
        with pytest.raises(ModuleResolutionFailed, match="not the selected"):
            lock_modules(workspace)

    def test_a_slug_in_two_places_fails(self, workspace: Path, standards: SourceRepository) -> None:
        select(workspace, standards, "layered-functions")
        standards.write("standard-modules/technology/python/layered-functions/module.yaml", manifest("layered-functions", LAYERED_UUID))
        standards.commit("A second copy")
        set_rev(workspace, "layered-functions", release(standards, "layered-functions"))
        with pytest.raises(ModuleResolutionFailed, match="in several places"):
            lock_modules(workspace)

    def test_a_directory_not_named_for_its_slug_fails(self, workspace: Path, standards: SourceRepository) -> None:
        select(workspace, standards, "layered-functions")
        standards.write("standard-modules/general/layered-functions/module.yaml", manifest("layered-function", LAYERED_UUID))
        standards.commit("A mismatched slug")
        set_rev(workspace, "layered-functions", release(standards, "layered-functions"))
        with pytest.raises(ModuleResolutionFailed, match="not its directory's name"):
            lock_modules(workspace)

    def test_the_version_is_read_from_the_release_tag(self, workspace: Path, standards: SourceRepository) -> None:
        select(workspace, standards, "layered-functions")
        standards.write("standard-modules/general/layered-functions/standard.md", "# Layered functions\n\nThe layers, again.\n")
        standards.commit("0.2.0")
        set_rev(workspace, "layered-functions", release(standards, "layered-functions"))
        (locked,) = lock_modules(workspace)[None].modules
        assert (locked.rev, locked.version) == ("layered-functions-v0.2.0", "0.2.0")

    def test_another_modules_tag_is_never_a_pin(self, workspace: Path, standards: SourceRepository) -> None:
        with pytest.raises(InvalidArgument, match="neither a full commit nor layered-functions's own release tag"):
            add_module(workspace, "layered-functions", "standards", "use-case-v0.1.0", standards.url)
        assert not (workspace / SELECTION_FILE).exists()

    def test_a_superseded_module_names_its_successor(self, workspace: Path, standards: SourceRepository) -> None:
        select(workspace, standards, "layered-functions")
        successor = {"module_uuid": fixed_uuid(778, 4), "module_slug": "layered-functions-two"}
        standards.write(
            "standard-modules/general/layered-functions/module.yaml",
            manifest("layered-functions", LAYERED_UUID, standing="superseded", successor_module=successor),
        )
        standards.commit("Supersede it")
        set_rev(workspace, "layered-functions", release(standards, "layered-functions"))
        with pytest.raises(ModuleResolutionFailed, match=r"superseded .* by layered-functions-two"):
            lock_modules(workspace)

    def test_a_retired_module_fails(self, workspace: Path, standards: SourceRepository) -> None:
        select(workspace, standards, "layered-functions")
        standards.write(
            "standard-modules/general/layered-functions/module.yaml", manifest("layered-functions", LAYERED_UUID, standing="retired")
        )
        standards.commit("Retire it")
        set_rev(workspace, "layered-functions", release(standards, "layered-functions"))
        with pytest.raises(ModuleResolutionFailed, match="is retired"):
            lock_modules(workspace)

    def test_a_malformed_manifest_fails(self, workspace: Path, standards: SourceRepository) -> None:
        select(workspace, standards, "layered-functions")
        standards.write(
            "standard-modules/general/layered-functions/module.yaml", manifest("layered-functions", LAYERED_UUID, standing="live")
        )
        standards.commit("Break it")
        set_rev(workspace, "layered-functions", release(standards, "layered-functions"))
        with pytest.raises(ModuleResolutionFailed, match="registry:standings"):
            lock_modules(workspace)

    def test_a_provided_file_missing_fails(self, workspace: Path, standards: SourceRepository) -> None:
        select(workspace, standards)
        (standards.path / USE_CASE / "templates" / "use-case.template.md").unlink()
        standards.commit("Lose the template")
        set_rev(workspace, "use-case", release(standards, "use-case"))
        with pytest.raises(ModuleResolutionFailed, match=r"lacks files its manifest provides: templates/use-case.template.md"):
            lock_modules(workspace)

    def test_a_link_in_the_module_is_refused(self, workspace: Path, standards: SourceRepository) -> None:
        select(workspace, standards, "layered-functions")
        (standards.path / "standard-modules/general/layered-functions/escape.md").symlink_to("/etc/hosts")
        standards.commit("A link")
        set_rev(workspace, "layered-functions", release(standards, "layered-functions"))
        with pytest.raises(ModuleResolutionFailed, match="not a plain file"):
            lock_modules(workspace)

    def test_a_moved_tag_is_refused_unless_updated(self, workspace: Path, standards: SourceRepository) -> None:
        first = add_module(workspace, "use-case", "standards", "use-case-v0.1.0", standards.url).commit
        standards.write(f"{USE_CASE}/definition.md", "# Changed\n")
        second = standards.commit("Change the definition")
        standards.git("tag", "-f", "use-case-v0.1.0")
        with pytest.raises(ModuleResolutionFailed, match=f"use-case-v0.1.0 named {first} when use-case was locked and names {second} now"):
            lock_modules(workspace)
        assert lock_modules(workspace, frozenset({"use-case"}))[None].modules[0].commit == second

    def test_update_names_only_selected_modules(self, workspace: Path, standards: SourceRepository) -> None:
        select(workspace, standards)
        with pytest.raises(InvalidArgument, match="not selected: layered-functions"):
            lock_modules(workspace, frozenset({"layered-functions"}))

    def test_without_a_selection(self, workspace: Path) -> None:
        with pytest.raises(InvalidArgument, match=r"no selected-modules.yaml"):
            lock_modules(workspace)

    def test_an_unreachable_source(self, workspace: Path, tmp_path: Path) -> None:
        with pytest.raises(Exception, match="failed"):
            add_module(workspace, "use-case", "standards", "use-case-v0.1.0", f"file://{tmp_path}/nowhere")


def set_rev(workspace: Path, slug: str, rev: str) -> None:
    path = workspace / SELECTION_FILE
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    for module in raw["modules"]:
        if module["module_slug"] == slug:
            module["rev"] = rev
    path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")


class TestSyncAndLoad:
    def test_sync_fetches_what_is_missing_and_nothing_else(self, selected: Path) -> None:
        workspace = selected
        shutil.rmtree(workspace / CACHE_DIRECTORY)
        assert [fetched for _, fetched in sync_modules(workspace)] == [True]
        assert [fetched for _, fetched in sync_modules(workspace)] == [False]
        assert load_selected_modules(workspace).modules[0].manifest.module_slug == "use-case"

    def test_sync_without_a_selection_does_nothing(self, workspace: Path) -> None:
        assert sync_modules(workspace) == []

    def test_load_without_a_selection_is_the_kernel_alone(self, workspace: Path) -> None:
        loaded = load_selected_modules(workspace)
        assert loaded.modules == ()
        assert "use_case" not in loaded.kinds.names

    def test_load_reads_the_module_kinds_after_the_kernel(self, selected: Path) -> None:
        workspace = selected
        names = load_selected_modules(workspace).kinds.names
        assert names[0] == "registry"
        assert names[-1] == "use_case"

    def test_unsynced_cache_fails_naming_the_fix(self, selected: Path) -> None:
        workspace = selected
        shutil.rmtree(workspace / CACHE_DIRECTORY / "modules")
        with pytest.raises(ModulesNotSynced, match="run `engine-module sync`"):
            load_selected_modules(workspace)

    def test_a_changed_cached_file_fails_and_sync_repairs_it(self, workspace: Path, standards: SourceRepository) -> None:
        locked = add_module(workspace, "use-case", "standards", "use-case-v0.1.0", standards.url)
        cached = module_directory(workspace, USE_CASE_UUID, locked.commit) / "document-kinds.yaml"
        cached.write_text(cached.read_text(encoding="utf-8").replace("Goal", "Aim"), encoding="utf-8")
        with pytest.raises(ModulesNotSynced, match="differ from the lock"):
            load_selected_modules(workspace)
        assert [fetched for _, fetched in sync_modules(workspace)] == [True]
        load_selected_modules(workspace)

    def test_a_selection_ahead_of_its_lock_fails(self, selected: Path) -> None:
        workspace = selected
        set_rev(workspace, "use-case", "use-case-v0.1.1")
        with pytest.raises(ModuleResolutionFailed, match="run `engine-module lock`"):
            load_selected_modules(workspace)
        with pytest.raises(ModuleResolutionFailed, match="run `engine-module lock`"):
            sync_modules(workspace)

    def test_a_selection_without_a_lock_fails(self, selected: Path) -> None:
        workspace = selected
        (workspace / LOCK_FILE).unlink()
        with pytest.raises(ModulesNotSynced, match=r"has no selected-modules.lock"):
            load_selected_modules(workspace)
        with pytest.raises(ModuleResolutionFailed, match=r"has no selected-modules.lock"):
            sync_modules(workspace)

    def test_sync_refuses_files_that_differ_from_the_lock(self, selected: Path) -> None:
        workspace = selected
        lock = (workspace / LOCK_FILE).read_text(encoding="utf-8")
        digest = yaml.safe_load(lock)["modules"][0]["content_sha256"]
        (workspace / LOCK_FILE).write_text(lock.replace(digest, "f" * 64), encoding="utf-8")
        shutil.rmtree(workspace / CACHE_DIRECTORY / "modules")
        with pytest.raises(ModuleResolutionFailed, match="do not match the lock's digest"):
            sync_modules(workspace)

    def test_sync_refuses_a_tree_that_differs_from_the_lock(self, selected: Path) -> None:
        workspace = selected
        lock = (workspace / LOCK_FILE).read_text(encoding="utf-8")
        tree = yaml.safe_load(lock)["modules"][0]["tree"]
        (workspace / LOCK_FILE).write_text(lock.replace(tree, "a" * 40), encoding="utf-8")
        shutil.rmtree(workspace / CACHE_DIRECTORY / "modules")
        with pytest.raises(ModuleResolutionFailed, match="is not the tree the lock records"):
            sync_modules(workspace)

    def test_an_unmet_requirement_in_the_cache_fails_to_load(self, workspace: Path, standards: SourceRepository) -> None:
        select(workspace, standards, "layered-functions")
        add_module(workspace, "function-inventory", "standards", "function-inventory-v0.1.0")
        raw = yaml.safe_load((workspace / SELECTION_FILE).read_text(encoding="utf-8"))
        raw["modules"] = [module for module in raw["modules"] if module["module_slug"] != "layered-functions"]
        (workspace / SELECTION_FILE).write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
        lock = yaml.safe_load((workspace / LOCK_FILE).read_text(encoding="utf-8"))
        lock["modules"] = [module for module in lock["modules"] if module["module_slug"] != "layered-functions"]
        lock["selection_sha256"] = selection_digest((workspace / SELECTION_FILE).read_text(encoding="utf-8"))
        (workspace / LOCK_FILE).write_text(yaml.safe_dump(lock, sort_keys=False), encoding="utf-8")
        with pytest.raises(ModuleResolutionFailed, match="requires layered-functions"):
            load_selected_modules(workspace)

    def test_a_kind_claimed_twice_is_refused_before_the_lock_is_written(self, workspace: Path, standards: SourceRepository) -> None:
        kinds = (standards.path / USE_CASE / "document-kinds.yaml").read_text(encoding="utf-8")
        standards.write("standard-modules/general/layered-functions/document-kinds.yaml", kinds)
        template = (standards.path / USE_CASE / "templates" / "use-case.template.md").read_text(encoding="utf-8")
        standards.write("standard-modules/general/layered-functions/templates/use-case.template.md", template)
        standards.write(
            "standard-modules/general/layered-functions/module.yaml",
            manifest("layered-functions", LAYERED_UUID, provides={"document_kinds": "document-kinds.yaml"}),
        )
        standards.commit("Declare the use-case kind twice")
        select(workspace, standards, "use-case", release(standards, "use-case"))
        with pytest.raises(
            ModuleResolutionFailed, match="the kind use_case is declared by standard module use-case and standard module layered-functions"
        ):
            add_module(workspace, "layered-functions", "standards", release(standards, "layered-functions"))


NETWORK_VERBS = ("fetch", "ls-remote", "clone")


class NetworkCalls:
    """Counts the git commands that reach a source, by the source's URL: what a test of fetching asserts on."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []  # (verb, source url)

    def count(self, verb: str, url: str | None = None) -> int:
        return sum(1 for called, called_url in self.calls if called == verb and url in (None, called_url))


@pytest.fixture
def network(monkeypatch: pytest.MonkeyPatch) -> NetworkCalls:
    calls = NetworkCalls()
    real_run_git = git_source._run_git

    def counting(arguments: list[str], cwd: Path | None = None, stdin: bytes | None = None) -> bytes:
        verbs = [argument for argument in arguments if not argument.startswith("-") and "=" not in argument]
        if verbs and verbs[0] in NETWORK_VERBS and cwd is not None:
            url = subprocess.run(["git", "remote", "get-url", "origin"], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()
            calls.calls.append((verbs[0], url))
        return real_run_git(arguments, cwd, stdin)

    monkeypatch.setattr(git_source, "_run_git", counting)
    return calls


def principle_modules(standards: SourceRepository, count: int) -> list[str]:
    """`count` small standard modules, the first half released at one commit and the rest at the next; their slugs."""
    slugs = [f"principle-{index}" for index in range(count)]
    for index, slug in enumerate(slugs):
        standards.write(f"standard-modules/principles/{slug}/module.yaml", manifest(slug, fixed_uuid(700 + index, 4)))
        standards.write(f"standard-modules/principles/{slug}/standard.md", f"# {slug}\n")
        if index in (count // 2 - 1, count - 1):
            standards.commit(f"principles up to {slug}")
            for released in slugs[: index + 1]:
                if not standards.git("tag", "--list", f"{released}-v0.1.0"):
                    release(standards, released, "0.1.0")
    return slugs


class TestOneFetchPerSource:
    """However many standard modules one source serves, a run lists its tags once, fetches the commits it needs together,
    and their standard modules' files in one more fetch, so one principle or tension to a standard module costs nothing
    per module (decision:2026-12-28-principles-and-tensions-stand-alone-and-a-tension-requires-the-principles-it-names)."""

    def test_adding_many_modules_at_two_commits(self, workspace: Path, standards: SourceRepository, network: NetworkCalls) -> None:
        slugs = principle_modules(standards, 6)
        locked = add_modules(workspace, [(slug, None) for slug in slugs], "standards", standards.url)
        assert len({entry.commit for entry in locked}) == 2
        assert (network.count("ls-remote"), network.count("fetch"), network.count("clone")) == (1, 2, 0)

    def test_a_warm_lock_fetches_nothing(self, workspace: Path, standards: SourceRepository, network: NetworkCalls) -> None:
        slugs = principle_modules(standards, 6)
        add_modules(workspace, [(slug, None) for slug in slugs], "standards", standards.url)
        network.calls.clear()
        lock_modules(workspace)
        assert (network.count("ls-remote"), network.count("fetch")) == (1, 0)

    def test_a_cold_lock_and_a_cold_sync_fetch_twice(self, workspace: Path, standards: SourceRepository, network: NetworkCalls) -> None:
        slugs = principle_modules(standards, 6)
        add_modules(workspace, [(slug, None) for slug in slugs], "standards", standards.url)
        shutil.rmtree(workspace / CACHE_DIRECTORY)
        network.calls.clear()
        lock_modules(workspace)
        assert (network.count("ls-remote"), network.count("fetch")) == (1, 2)
        shutil.rmtree(workspace / CACHE_DIRECTORY)
        network.calls.clear()
        assert all(fetched for _, fetched in sync_modules(workspace))
        assert (network.count("ls-remote"), network.count("fetch")) == (0, 2)

    def test_the_count_does_not_grow_with_the_modules(self, workspace: Path, standards: SourceRepository, network: NetworkCalls) -> None:
        slugs = principle_modules(standards, 12)
        add_modules(workspace, [(slug, None) for slug in slugs], "standards", standards.url)
        assert (network.count("ls-remote"), network.count("fetch")) == (1, 2)

    def test_each_source_is_asked_on_its_own(
        self, workspace: Path, standards: SourceRepository, network: NetworkCalls, tmp_path: Path
    ) -> None:
        slugs = principle_modules(standards, 4)
        other = SourceRepository(tmp_path / "other")
        shutil.copytree(standards.path, other.path, symlinks=True)
        add_modules(workspace, [(slug, None) for slug in slugs[:2]], "standards", standards.url)
        add_modules(workspace, [(slug, None) for slug in slugs[2:]], "other", other.url)
        network.calls.clear()
        shutil.rmtree(workspace / CACHE_DIRECTORY)
        lock_modules(workspace)
        assert [(network.count("ls-remote", url), network.count("fetch", url)) for url in (standards.url, other.url)] == [(1, 2), (1, 2)]

    def test_a_required_module_costs_a_fetch_per_level(self, workspace: Path, standards: SourceRepository, network: NetworkCalls) -> None:
        select(workspace, standards, "function-inventory")
        assert (network.count("ls-remote"), network.count("fetch")) == (1, 3)  # the commit, then each level's files

    def test_a_commit_pin_lists_no_tags(self, workspace: Path, standards: SourceRepository, network: NetworkCalls) -> None:
        add_module(workspace, "use-case", "standards", standards.git("rev-parse", "use-case-v0.1.0"), standards.url)
        assert (network.count("ls-remote"), network.count("fetch")) == (0, 2)

    def test_a_commit_the_source_lacks_is_named(self, workspace: Path, standards: SourceRepository) -> None:
        source = GitSource(workspace / CACHE_DIRECTORY, standards.url)
        with pytest.raises(ModuleResolutionFailed, match=r"could not be fetched"):
            source.fetch(["0" * 40])
        with pytest.raises(ModuleResolutionFailed, match=r"is not a full commit"):
            source.fetch(["use-case-v0.1.0"])


class TestLintWithTheUseCaseModule:
    def test_a_use_case_is_unrecognized_without_the_module(self, workspace: Path) -> None:
        (workspace / "use-cases" / "renew-a-library-loan.md").write_text(example("conforming"), encoding="utf-8")
        assert [finding.check_id for finding in lint_with_modules(workspace)] == ["UNRECOGNIZED_DOCUMENT"]

    def test_the_conforming_example_lints_clean(self, selected: Path) -> None:
        workspace = selected
        (workspace / "use-cases" / "renew-a-library-loan.md").write_text(example("conforming"), encoding="utf-8")
        assert lint_with_modules(workspace) == []

    def test_the_header_is_checked_against_the_module_declaration(self, selected: Path) -> None:
        workspace = selected
        broken = example("conforming").replace("written_on: 2026-11-30\n", "written_on: 2026-11-30\nstatus: draft\n")
        (workspace / "use-cases" / "renew-a-library-loan.md").write_text(broken, encoding="utf-8")
        assert "FIELDS_ALLOWED" in [finding.check_id for finding in lint_with_modules(workspace)]

    def test_the_parts_are_checked_against_the_module_declaration(self, selected: Path) -> None:
        workspace = selected
        broken = example("conforming").replace("## Open Questions", "## Questions")
        (workspace / "use-cases" / "renew-a-library-loan.md").write_text(broken, encoding="utf-8")
        assert "SECTIONS" in [finding.check_id for finding in lint_with_modules(workspace)]

    def test_listed_provider_reports_exactly_the_near_miss_findings(self, selected: Path) -> None:
        workspace = selected
        (workspace / ".engine-lint.yaml").write_text(WORKSPACE_LINT + "extensions: [use-case]\n", encoding="utf-8")
        (workspace / "use-cases" / "renew-a-library-loan.md").write_text(example("near-miss"), encoding="utf-8")
        expected = yaml.safe_load((FIXTURE / USE_CASE / "examples/near-miss/expected-findings.yaml").read_text(encoding="utf-8"))
        found = lint_with_modules(workspace)
        assert sorted((finding.check_id, finding.message.split(":")[0]) for finding in found) == sorted(
            (entry["check"], entry["at"]) for entry in expected["rule_based"]
        )
        assert {finding.path for finding in found} == {"use-cases/renew-a-library-loan.md"}

    def test_listed_provider_passes_the_conforming_example(self, selected: Path) -> None:
        workspace = selected
        (workspace / ".engine-lint.yaml").write_text(WORKSPACE_LINT + "extensions: [use-case]\n", encoding="utf-8")
        (workspace / "use-cases" / "renew-a-library-loan.md").write_text(example("conforming"), encoding="utf-8")
        assert lint_with_modules(workspace) == []

    def test_an_unlisted_provider_does_not_run(self, selected: Path) -> None:
        workspace = selected
        (workspace / "use-cases" / "renew-a-library-loan.md").write_text(example("near-miss"), encoding="utf-8")
        assert lint_with_modules(workspace) == []

    def test_a_provider_check_takes_a_severity(self, selected: Path, capsys: pytest.CaptureFixture[str]) -> None:
        workspace = selected
        config = WORKSPACE_LINT + "extensions: [use-case]\nchecks:\n  USE_CASE_SOURCES: warning\n  USE_CASE_FLOW_LINKS: 'off'\n"
        (workspace / ".engine-lint.yaml").write_text(config, encoding="utf-8")
        (workspace / "use-cases" / "renew-a-library-loan.md").write_text(example("near-miss"), encoding="utf-8")
        assert lint_main([str(workspace), "--all-titles"]) == 1
        output = capsys.readouterr().out
        assert "WARN USE_CASE_SOURCES" in output
        assert "USE_CASE_FLOW_LINKS" not in output
        assert "FAIL USE_CASE_FLOW_COVERAGE" in output

    def test_a_listed_provider_no_module_provides(self, selected: Path) -> None:
        workspace = selected
        (workspace / ".engine-lint.yaml").write_text(WORKSPACE_LINT + "extensions: [layered-functions]\n", encoding="utf-8")
        with pytest.raises(MalformedDocument, match="no selected or held standard module provides"):
            lint_with_modules(workspace)

    def test_a_provider_severity_without_the_module_is_unknown(self, workspace: Path) -> None:
        (workspace / ".engine-lint.yaml").write_text(WORKSPACE_LINT + "checks:\n  USE_CASE_SOURCES: warning\n", encoding="utf-8")
        with pytest.raises(MalformedDocument, match=r"checks.USE_CASE_SOURCES must be a known check"):
            lint_with_modules(workspace)

    def test_lint_exits_2_when_the_cache_is_not_synced(self, selected: Path, capsys: pytest.CaptureFixture[str]) -> None:
        workspace = selected
        shutil.rmtree(workspace / CACHE_DIRECTORY)
        assert lint_main([str(workspace)]) == 2
        assert "engine-module sync" in capsys.readouterr().err

    def test_the_cache_is_never_linted(self, selected: Path) -> None:
        workspace = selected
        (workspace / ".engine-lint.yaml").write_text(
            WORKSPACE_LINT.replace("[use-cases]", "[use-cases, .engine-modules]"), encoding="utf-8"
        )
        assert lint_with_modules(workspace) == []


def provider_module(standards: SourceRepository, program: str, check_ids: list[str] | None = None) -> None:
    provider = {
        "provider_slug": "layered",
        "provider_api_version": 1,
        "python_path": "checks",
        "entry_point": "layered_checks:check_documents",
        "check_ids": check_ids or ["LAYERED_SAMPLE"],
    }
    standards.write("standard-modules/general/layered-functions/checks/layered_checks.py", program)
    standards.write(
        "standard-modules/general/layered-functions/module.yaml",
        manifest("layered-functions", LAYERED_UUID, provides={"check_providers": [provider]}),
    )
    standards.commit("A provider")
    standards.git("tag", "-f", "layered-functions-v0.2.0")


class TestProviderContract:
    @pytest.fixture
    def with_provider(self, workspace: Path, standards: SourceRepository) -> Any:
        def install(program: str, check_ids: list[str] | None = None) -> Path:
            provider_module(standards, program, check_ids)
            select(workspace, standards, "layered-functions", "layered-functions-v0.2.0")
            (workspace / ".engine-lint.yaml").write_text(WORKSPACE_LINT + "extensions: [layered]\n", encoding="utf-8")
            return workspace

        return install

    def test_receives_its_arguments(self, with_provider: Any) -> None:
        program = (
            "def check_documents(root, module_root, document_paths):\n"
            "    return [('LAYERED_SAMPLE', 'x.md', f'{len(document_paths)} {module_root.endswith(\"0\") or True}')]\n"
        )
        root = with_provider(program)
        assert lint_with_modules(root) == [Finding("LAYERED_SAMPLE", "x.md", "0 True")]

    @pytest.mark.parametrize(
        ("program", "match"),
        [
            ("def check_documents(root, module_root, document_paths):\n    return [('OTHER', 'x.md', 'm')]\n", "does not declare"),
            ("def check_documents(root, module_root, document_paths):\n    return [('LAYERED_SAMPLE', 'x.md')]\n", "not \\(check_id"),
            ("def check_documents(root, module_root, document_paths):\n    return 7\n", "not a list"),
            ("def check_documents(root, module_root, document_paths):\n    raise ValueError('boom')\n", "raised ValueError"),
            ("import not_a_package\n", "failed to load"),
            ("def other():\n    return []\n", "has no function"),
        ],
    )
    def test_outside_the_contract_fails_loudly(self, with_provider: Any, program: str, match: str) -> None:
        root = with_provider(program)
        with pytest.raises(CheckProviderFailed, match=match):
            lint_with_modules(root)

    def test_a_check_id_the_kernel_owns_is_refused(self, with_provider: Any) -> None:
        root = with_provider("def check_documents(root, module_root, document_paths):\n    return []\n", ["SECTIONS"])
        with pytest.raises(ModuleResolutionFailed, match="SECTIONS is claimed by the kernel"):
            lint_with_modules(root)

    def test_leaves_the_import_path_as_it_found_it(self, with_provider: Any) -> None:
        import sys

        before = list(sys.path)
        lint_with_modules(with_provider("def check_documents(root, module_root, document_paths):\n    return []\n"))
        assert sys.path == before
        assert "layered_checks" not in sys.modules


class TestModulesHeldInARepository:
    """Lint in the repository that holds modules: each manifest and declaration, and documents inside a standard module."""

    @pytest.fixture
    def held(self, standards: SourceRepository) -> Path:
        (standards.path / ".engine-lint.yaml").write_text(
            "governed_dirs: [standard-modules]\nscanned_suffixes: []\nexcluded_dirs: [.git]\n", encoding="utf-8"
        )
        return standards.path

    def lint_ids(self, root: Path) -> list[str]:
        return [finding.check_id for finding in lint_with_modules(root)]

    def test_the_fixture_modules_pass(self, held: Path) -> None:
        assert lint_with_modules(held) == []

    def hold_procedures(self, held: Path, *raws: dict[str, Any]) -> str:
        directory = "standard-modules/general/release-procedures"
        paths = [f"procedures/{raw['procedure_slug']}.yaml" for raw in raws]
        (held / directory / "procedures").mkdir(parents=True)
        (held / directory / "module.yaml").write_text(
            manifest("release-procedures", fixed_uuid(611, 4), provides={"procedures": paths}), encoding="utf-8"
        )
        for path, raw in zip(paths, raws, strict=True):
            (held / directory / path).write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
        return directory

    def test_held_module_procedures_that_resolve_pass(self, held: Path) -> None:
        self.hold_procedures(held, RELEASE, ARTICLE_RELEASE)
        assert lint_with_modules(held) == []

    def test_a_broken_held_module_procedure_is_reported_where_it_is_written(self, held: Path) -> None:
        directory = self.hold_procedures(held, RELEASE | {"title": ""})
        found = [finding for finding in lint_with_modules(held) if finding.check_id == "PROCEDURE"]
        assert [finding.path for finding in found] == [f"{directory}/procedures/release.yaml"]

    def test_a_held_module_procedure_that_does_not_resolve_is_reported(self, held: Path) -> None:
        directory = self.hold_procedures(held, ARTICLE_RELEASE)
        found = [finding for finding in lint_with_modules(held) if finding.check_id == "PROCEDURE"]
        assert [finding.path for finding in found] == [f"{directory}/procedures/article-release.yaml"]
        assert "release" in found[0].message

    def test_a_malformed_manifest(self, held: Path) -> None:
        (held / "standard-modules/general/layered-functions/module.yaml").write_text("module_slug: layered-functions\n", encoding="utf-8")
        assert self.lint_ids(held) == ["MODULE_MANIFEST"]

    def test_a_manifest_that_does_not_parse(self, held: Path) -> None:
        (held / "standard-modules/general/layered-functions/module.yaml").write_text("module_slug: [\n", encoding="utf-8")
        assert self.lint_ids(held) == ["MODULE_MANIFEST"]

    def test_a_directory_not_named_for_its_slug(self, held: Path) -> None:
        shutil.move(held / "standard-modules/general/layered-functions", held / "standard-modules/general/layers")
        found = lint_with_modules(held)
        assert [finding.message for finding in found] == ["a standard module's directory is named for its slug, layered-functions"]

    def test_a_provided_file_missing(self, held: Path) -> None:
        (held / USE_CASE / "templates/use-case.template.md").unlink()
        assert [finding.message for finding in lint_with_modules(held)] == [
            "kind use_case: its template `templates/use-case.template.md` does not exist",
            "provides templates/use-case.template.md, which the standard module does not hold",
        ]

    def test_a_uuid_used_twice(self, held: Path) -> None:
        (held / "standard-modules/general/function-inventory/module.yaml").write_text(
            manifest("function-inventory", LAYERED_UUID), encoding="utf-8"
        )
        assert any(f"standard module UUID {LAYERED_UUID} is also used" in finding.message for finding in lint_with_modules(held))

    def test_a_slug_used_twice(self, held: Path) -> None:
        (held / "standard-modules/technology/layered-functions").mkdir(parents=True)
        (held / "standard-modules/technology/layered-functions/module.yaml").write_text(
            manifest("layered-functions", fixed_uuid(9, 4)), encoding="utf-8"
        )
        assert any("standard module slug layered-functions is also used" in finding.message for finding in lint_with_modules(held))

    def test_a_module_inside_another(self, held: Path) -> None:
        nested = held / "standard-modules/general/layered-functions/parts/inner"
        nested.mkdir(parents=True)
        (nested / "module.yaml").write_text(manifest("inner", fixed_uuid(10, 4)), encoding="utf-8")
        assert any("does not sit inside another" in finding.message for finding in lint_with_modules(held))

    def test_a_declaration_colliding_with_the_kernel(self, held: Path) -> None:
        declaration = held / USE_CASE / "document-kinds.yaml"
        colliding = declaration.read_text(encoding="utf-8").replace(
            "ratified: {type: mark}", "ratified: {type: mark}\n      concerns: {type: text}"
        )
        declaration.write_text(colliding, encoding="utf-8")
        found = lint_with_modules(held)
        assert [finding.check_id for finding in found] == ["FIELD_COLLISION"]
        assert found[0].path == f"{USE_CASE}/document-kinds.yaml"

    def test_a_document_inside_a_module_is_scoped_to_it(self, held: Path, document_minter: Any) -> None:
        decision = held / "standard-modules/general/layered-functions/decisions/2026/12/2026-12-02-why-layers.md"
        decision.parent.mkdir(parents=True)
        text = (
            f"---\ndecision_uuid: {document_minter()}\ndecision_slug: 2026-12-02-why-layers\n"
            'title: "Why layers"\ndocument_schema_version: 4\n'
            "scope: {scope}\ndecided_on: 2026-12-02\nconcerns: [decision-records]\n---\n\n# Why layers\n\n"
            "## Challenge Statement\n\nA.\n\n## Decision\n\nB.\n\n## Rationale\n\nC.\n\n**When to revisit:** never.\n\n"
            "## Options Considered\n\n### One\n\n### Two\n\n## Consequences\n\nE.\n\n## Authors and Contributors\n\n- **Authors:** `x`\n"
        )
        layered = f"{{scope_kind: standard-module, standard_module_uuid: {LAYERED_UUID}, standard_module_slug: layered-functions}}"
        decision.write_text(text.replace("{scope}", layered), encoding="utf-8")
        # The Decision is written by hand, so no index lists it; that rule is not the subject here.
        assert [finding for finding in lint_with_modules(held) if finding.check_id != "DOCUMENT_INDEXED"] == []
        decision.write_text(text.replace("{scope}", "{scope_kind: repository-wide}"), encoding="utf-8")
        found = [finding for finding in lint_with_modules(held) if finding.check_id != "DOCUMENT_INDEXED"]
        assert [finding.check_id for finding in found] == ["FIELD_VALUE"]
        assert "the standard module the document sits in" in found[0].message

    def test_module_content_that_is_not_a_document_is_left_alone(self, held: Path) -> None:
        (held / "standard-modules/general/layered-functions/notes.md").write_text("# Notes\n", encoding="utf-8")
        assert lint_with_modules(held) == []


class TestAProviderTheRepositoryHolds:
    """An engine's own checks: a standard module in its own tree, run from the commit being linted, never a distribution."""

    PROGRAM = "def check_documents(root, module_root, document_paths):\n    return [('OWN_SAMPLE', 'x.md', 'from the tree')]\n"

    def hold(self, root: Path, provider_slug: str = "own", slug: str = "own-checks", module_uuid: str = fixed_uuid(12, 4)) -> None:
        provider = {
            "provider_slug": provider_slug,
            "provider_api_version": 1,
            "python_path": "checks",
            "entry_point": "own_checks:check_documents",
            "check_ids": ["OWN_SAMPLE"],
        }
        (root / "standard-modules" / slug / "checks").mkdir(parents=True)
        (root / "standard-modules" / slug / "checks" / "own_checks.py").write_text(self.PROGRAM, encoding="utf-8")
        (root / "standard-modules" / slug / "module.yaml").write_text(
            manifest(slug, module_uuid, provides={"check_providers": [provider]}), encoding="utf-8"
        )

    def test_a_listed_provider_runs_from_the_tree(self, workspace: Path, capsys: pytest.CaptureFixture[str]) -> None:
        self.hold(workspace)
        (workspace / ".engine-lint.yaml").write_text(
            WORKSPACE_LINT + "extensions: [own]\nchecks: {OWN_SAMPLE: warning}\n", encoding="utf-8"
        )
        assert lint_main([str(workspace)]) == 0
        assert "WARN OWN_SAMPLE x.md: from the tree" in capsys.readouterr().out

    def test_an_unlisted_provider_does_not_run(self, workspace: Path) -> None:
        self.hold(workspace)
        assert lint_with_modules(workspace) == []

    def test_one_slug_offered_twice_is_refused(self, workspace: Path, standards: SourceRepository) -> None:
        provider_module(standards, "def check_documents(root, module_root, document_paths):\n    return []\n")
        select(workspace, standards, "layered-functions", "layered-functions-v0.2.0")
        self.hold(workspace, provider_slug="layered")
        (workspace / ".engine-lint.yaml").write_text(WORKSPACE_LINT + "extensions: [layered]\n", encoding="utf-8")
        with pytest.raises(MalformedDocument, match="offered by more than one standard module"):
            lint_with_modules(workspace)


class TestReviewSeesModuleGuardrails:
    GUARDRAIL = (
        '---\nguardrail_uuid: {uuid}\nguardrail_slug: layered-calls\ntitle: "Layered Calls"\ndocument_schema_version: 3\nreview_pass: {review_pass}\n---\n\n'  # noqa: E501
        "# Layered Calls\n\nBody.\n"
    )

    def test_a_selected_module_guardrail_is_available(self, workspace: Path, standards: SourceRepository, tmp_path: Path) -> None:
        text = self.GUARDRAIL.format(uuid=fixed_uuid(11, 4), review_pass="design")
        standards.write("standard-modules/general/layered-functions/guardrails/layered-calls.md", text)
        standards.write(
            "standard-modules/general/layered-functions/module.yaml",
            manifest("layered-functions", LAYERED_UUID, provides={"guardrails": ["guardrails/layered-calls.md"]}),
        )
        standards.commit("A guardrail")
        select(workspace, standards, "layered-functions", release(standards, "layered-functions"))
        kernel_root = Path(__file__).resolve().parents[1]
        guardrails = available_guardrails(workspace, kernel_root)
        assert guardrails["layered-calls"].source == "module:layered-functions"
        (workspace / "guardrails").mkdir()
        (workspace / "guardrails" / "layered-calls.md").write_text(text, encoding="utf-8")
        with pytest.raises(MalformedDocument, match="defined by both module:layered-functions and repository"):
            available_guardrails(workspace, kernel_root)


class TestWaiversNameModuleGuardrails:
    """A waiver may name a guardrail a selected standard module provides (guideline:assumptions-objections-and-waivers § Waivers)."""

    def select_guardrail(self, workspace: Path, standards: SourceRepository) -> str:
        text = TestReviewSeesModuleGuardrails.GUARDRAIL.format(uuid=fixed_uuid(11, 4), review_pass="design")
        standards.write("standard-modules/general/layered-functions/guardrails/layered-calls.md", text)
        standards.write(
            "standard-modules/general/layered-functions/module.yaml",
            manifest("layered-functions", LAYERED_UUID, provides={"guardrails": ["guardrails/layered-calls.md"]}),
        )
        standards.commit("A guardrail")
        select(workspace, standards, "layered-functions", release(standards, "layered-functions"))
        (workspace / "notes.md").write_text("text\n", encoding="utf-8")
        lint_config = WORKSPACE_LINT.replace("[use-cases]", "[use-cases, waivers, guardrails]")
        (workspace / ".engine-lint.yaml").write_text(lint_config, encoding="utf-8")
        return text

    def test_the_creator_and_lint_accept_a_module_guardrail(self, workspace: Path, standards: SourceRepository) -> None:
        self.select_guardrail(workspace, standards)
        assert [holder.source for holder in guardrails_in_force(workspace)["layered-calls"]] == ["module:layered-functions"]
        path = create_waiver(workspace, datetime.date(2026, 12, 8), "allow-it", "Allow it", "guardrail:layered-calls", "notes.md", None)
        assert f"document_uuid: {fixed_uuid(11, 4)}" in path.read_text(encoding="utf-8")
        assert [f for f in lint_with_modules(workspace) if f.check_id == "WAIVER_TARGET"] == []

    def test_a_slug_the_module_and_the_repository_both_hold_is_refused(self, workspace: Path, standards: SourceRepository) -> None:
        text = self.select_guardrail(workspace, standards)
        path = create_waiver(workspace, datetime.date(2026, 12, 8), "allow-it", "Allow it", "guardrail:layered-calls", "notes.md", None)
        (workspace / "guardrails").mkdir()
        (workspace / "guardrails" / "layered-calls.md").write_text(text.replace(fixed_uuid(11, 4), fixed_uuid(12, 4)), encoding="utf-8")
        with pytest.raises(InvalidArgument, match="held by both module:layered-functions and repository"):
            create_waiver(workspace, datetime.date(2026, 12, 8), "allow-that", "Allow that", "guardrail:layered-calls", "notes.md", None)
        targets = [f for f in lint_with_modules(workspace) if f.check_id == "WAIVER_TARGET"]
        assert [f.path for f in targets] == [path.relative_to(workspace).as_posix()]
        assert "ambiguous" in targets[0].message


class TestCitesModuleDocuments:
    """`--cites` resolves a document a standard module in force holds, as lint's REFERENCE_RESOLVES does: a selected standard
    module's, from the cache, and a standard module the repository holds in its own tree."""

    DECISION = (
        '---\ndecision_uuid: {uuid}\ndecision_slug: 2026-12-01-calls-go-down\ntitle: "Calls go down the layers"\n'
        "document_schema_version: 2\nscope: layered-functions\ndecided_on: 2026-12-01\n---\n\n# Calls go down the layers\n"
    )
    HOME = "decisions/2026/12/2026-12-01-calls-go-down.md"
    BACKLOG = kernel_kinds()["backlog_item"]

    def cited(self, root: Path, document_uuid: str) -> dict[str, Any]:
        loaded = yaml.safe_load(cited_documents_lines(root, self.BACKLOG, [document_uuid]))
        assert isinstance(loaded, dict)
        return loaded

    def test_a_selected_modules_decision_is_cited_in_cites_decisions(self, workspace: Path, standards: SourceRepository) -> None:
        standards.write(f"standard-modules/general/layered-functions/{self.HOME}", self.DECISION.format(uuid=fixed_uuid(21, 4)))
        standards.commit("A decision")
        select(workspace, standards, "layered-functions", release(standards, "layered-functions"))
        assert self.cited(workspace, fixed_uuid(21, 4)) == {
            "cites_decisions": [
                {"document_kind": "decision", "document_uuid": fixed_uuid(21, 4), "document_title": "Calls go down the layers"}
            ]
        }

    def test_a_decision_in_a_standard_module_the_repository_holds_is_cited(self, workspace: Path) -> None:
        module_root = workspace / "standard-modules" / "general" / "layered-functions"
        (module_root / self.HOME).parent.mkdir(parents=True)
        (module_root / "module.yaml").write_text(manifest("layered-functions", LAYERED_UUID), encoding="utf-8")
        (module_root / self.HOME).write_text(self.DECISION.format(uuid=fixed_uuid(22, 4)), encoding="utf-8")
        assert self.cited(workspace, fixed_uuid(22, 4))["cites_decisions"][0]["document_title"] == "Calls go down the layers"

    def test_a_decision_in_a_module_not_in_force_is_refused(self, workspace: Path, standards: SourceRepository) -> None:
        standards.write(f"standard-modules/general/layered-functions/{self.HOME}", self.DECISION.format(uuid=fixed_uuid(23, 4)))
        standards.commit("A decision")
        release(standards, "layered-functions")
        with pytest.raises(InvalidArgument, match="names no document"):
            cited_documents_lines(workspace, self.BACKLOG, [fixed_uuid(23, 4)])

    def test_a_decision_outside_a_modules_document_homes_is_refused(self, workspace: Path) -> None:
        module_root = workspace / "standard-modules" / "general" / "layered-functions"
        (module_root / "notes").mkdir(parents=True)
        (module_root / "module.yaml").write_text(manifest("layered-functions", LAYERED_UUID), encoding="utf-8")
        (module_root / "notes" / "calls.md").write_text(self.DECISION.format(uuid=fixed_uuid(24, 4)), encoding="utf-8")
        with pytest.raises(InvalidArgument, match="names no document"):
            cited_documents_lines(workspace, self.BACKLOG, [fixed_uuid(24, 4)])

    def test_an_objection_still_names_only_this_repositorys_or_the_kernels_documents(self, workspace: Path) -> None:
        module_root = workspace / "standard-modules" / "general" / "layered-functions"
        (module_root / self.HOME).parent.mkdir(parents=True)
        (module_root / "module.yaml").write_text(manifest("layered-functions", LAYERED_UUID), encoding="utf-8")
        (module_root / self.HOME).write_text(self.DECISION.format(uuid=fixed_uuid(25, 4)), encoding="utf-8")
        assert find_document(workspace, fixed_uuid(25, 4)) is None
        assert find_document(workspace, fixed_uuid(25, 4), in_modules=True) == ("decision", "Calls go down the layers")


class TestCommandLine:
    def test_add_lock_sync_list(self, workspace: Path, standards: SourceRepository, capsys: pytest.CaptureFixture[str]) -> None:
        root = ["--root", str(workspace)]
        assert module_main([*root, "add", "use-case", "--source", "standards", "--rev", "use-case-v0.1.0", "--url", standards.url]) == 0
        assert "selected use-case v0.1.0" in capsys.readouterr().out
        assert module_main([*root, "lock"]) == 0
        assert "wrote 1 selected-modules.lock" in capsys.readouterr().out
        shutil.rmtree(workspace / CACHE_DIRECTORY / "modules")
        assert module_main([*root, "list"]) == 0
        assert "not in the cache" in capsys.readouterr().out
        assert module_main([*root, "sync"]) == 0
        assert "1 fetched" in capsys.readouterr().out
        assert module_main([*root, "list"]) == 0
        listing = capsys.readouterr().out
        assert "document kinds: document-kinds.yaml" in listing
        assert "check providers: use-case" in listing

    def test_errors_exit_2(self, workspace: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert module_main(["--root", str(workspace), "lock"]) == 2
        assert "engine-module: " in capsys.readouterr().err

    def test_list_with_nothing_locked(self, workspace: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert module_main(["--root", str(workspace), "list"]) == 0
        assert "nothing locked" in capsys.readouterr().out


RULINGS_UUID = fixed_uuid(603, 4)
RULING_KINDS = """
kinds:
  - name: ruling
    cited_as: ruling
    document_schema_version: 1
    identity_class: standing
    is_record: false
    record_reason: A living standard that is kept current, not an account written at the time.
    shape: living
    storage: markdown
    repository: engine
    homes: ["rulings/{slug}.md"]
    template: templates/ruling.template.md
    fields:
      ruling_uuid: {type: uuid, required: true}
      ruling_slug: {type: slug, required: true}
      title: {type: text, required: true}
      ruling_strength: {type: vocabulary, vocabulary: ruling-strengths, required: true}
      cites_decisions: {type: references, reference_kinds: [decision]}
    sections: [Ruling]
    signed_by: null
    governed_by: ["decision:2026-12-02-why-rulings", "definition.md"]
"""
RULING_TEMPLATE = (
    "---\nruling_uuid: $ruling_uuid\nruling_slug: $ruling_slug\ntitle: $title_yaml\ndocument_schema_version: 1\nruling_strength: $ruling_strength\n"  # noqa: E501
    "# cites_decisions: [<…>]\n---\n\n# $title\n\n## Ruling\n\n{The ruling.}\n"
)
STRENGTHS = (
    '---\nregistry_uuid: {uuid}\nregistry_slug: ruling-strengths\ntitle: "Ruling Strengths"\ndocument_schema_version: 2\nstanding: active\n---\n\n'  # noqa: E501
    "# Ruling Strengths\n\nHow firmly a ruling binds.\n\n"
    "| Value | Meaning |\n| --- | --- |\n| `firm` | Always |\n| `default` | Unless overridden |\n"
)
WHY_RULINGS = (
    '---\ndecision_uuid: {uuid}\ndecision_slug: 2026-12-02-why-rulings\ntitle: "Why rulings"\ndocument_schema_version: 4\n'
    "scope: {{scope_kind: standard-module, standard_module_uuid: " + RULINGS_UUID + ", standard_module_slug: rulings}}\n"
    "decided_on: 2026-12-02\n"
    "concerns: [decision-records]\n---\n\n# Why rulings\n\n## Challenge Statement\n\nA.\n\n## Decision\n\nB.\n\n## Rationale\n\nC.\n\n"
    "**When to revisit:** never.\n\n## Options Considered\n\n### One\n\n### Two\n\n## Consequences\n\nE.\n\n"
    "## Authors and Contributors\n\n- **Authors:** `x`\n"
)


class TestWhatAModuleBringsToLint:
    WHY_UUID = fixed_uuid(605, 4)

    @pytest.fixture
    def ruled(self, workspace: Path, standards: SourceRepository) -> Path:
        standards.write(
            "standard-modules/general/rulings/module.yaml",
            manifest("rulings", RULINGS_UUID, provides={"document_kinds": "document-kinds.yaml"}),
        )
        standards.write("standard-modules/general/rulings/document-kinds.yaml", RULING_KINDS)
        standards.write("standard-modules/general/rulings/templates/ruling.template.md", RULING_TEMPLATE)
        standards.write("standard-modules/general/rulings/registries/ruling-strengths.md", STRENGTHS.format(uuid=fixed_uuid(604, 4)))
        standards.write(
            "standard-modules/general/rulings/decisions/2026/12/2026-12-02-why-rulings.md", WHY_RULINGS.format(uuid=self.WHY_UUID)
        )
        standards.commit("A rulings standard module")
        select(workspace, standards, "rulings", release(standards, "rulings"))
        (workspace / ".engine-lint.yaml").write_text(WORKSPACE_LINT.replace("[use-cases]", "[rulings]"), encoding="utf-8")
        (workspace / "rulings").mkdir()
        return workspace

    def ruling(self, root: Path, strength: str, related_uuid: str) -> None:
        reference = f'{{document_kind: decision, document_uuid: {related_uuid}, document_title: "Why rulings"}}'
        text = (
            f'---\nruling_uuid: {fixed_uuid(606, 4)}\nruling_slug: plain-words\ntitle: "Plain Words"\ndocument_schema_version: 1\nruling_strength: {strength}\n'  # noqa: E501
            f"cites_decisions:\n  - {reference}\n---\n\n# Plain Words\n\n## Ruling\n\nUse plain words.\n"
        )
        (root / "rulings" / "plain-words.md").write_text(text, encoding="utf-8")

    def test_a_vocabulary_and_a_document_from_the_module(self, ruled: Path) -> None:
        self.ruling(ruled, "firm", self.WHY_UUID)
        assert lint_with_modules(ruled) == []

    def test_a_value_outside_the_module_vocabulary(self, ruled: Path) -> None:
        self.ruling(ruled, "soft", self.WHY_UUID)
        found = lint_with_modules(ruled)
        assert [finding.check_id for finding in found] == ["FIELD_VALUE"]
        assert "registry:ruling-strengths" in found[0].message

    def test_a_reference_to_no_document_of_the_module(self, ruled: Path) -> None:
        self.ruling(ruled, "firm", fixed_uuid(607, 4))
        assert [finding.check_id for finding in lint_with_modules(ruled)] == ["REFERENCE_RESOLVES"]


class TestOwnKindsBesideModules:
    """A repository's own `document-kinds.yaml` is read after the selected standard modules' and checked against them."""

    def own_kind(self, name: str = "brief", cited_as: str = "brief") -> str:
        kind = {
            "name": name,
            "cited_as": cited_as,
            "document_schema_version": 1,
            "identity_class": "standing",
            "is_record": False,
            "record_reason": "A living standard that is kept current, not an account written at the time.",
            "shape": "living",
            "storage": "markdown",
            "repository": "workspace",
            "homes": [f"{name}s/{{slug}}.md"],
            "fields": {
                f"{name}_uuid": {"type": "uuid", "required": True},
                f"{name}_slug": {"type": "slug", "required": True},
                "title": {"type": "text", "required": True},
            },
            "sections": ["Brief"],
            "signed_by": None,
            "template": f"templates/{name}.template.md",
            "governed_by": [f"decision:2026-12-08-{name}s-are-a-kind", f"guideline:{name}s"],
        }
        return yaml.safe_dump({"kinds": [kind]}, sort_keys=False)

    def test_own_kinds_follow_the_modules(self, selected: Path) -> None:
        (selected / "document-kinds.yaml").write_text(self.own_kind(), encoding="utf-8")
        names = load_selected_modules(selected).kinds.names
        assert names.index("use_case") < names.index("brief")

    def test_an_own_kind_colliding_with_a_module_kind_is_reported_and_left_out(self, selected: Path) -> None:
        (selected / "document-kinds.yaml").write_text(self.own_kind(cited_as="use-case"), encoding="utf-8")
        assert "brief" not in load_selected_modules(selected).kinds.names
        found = [finding for finding in lint_with_modules(selected) if finding.check_id == "EXTENSION_DECLARATION"]
        assert len(found) == 1 and "cited_as is declared more than once: use-case" in found[0].message
        assert lint_main([str(selected)]) == 1

    def test_the_context_tool_indexes_module_kinds(self, selected: Path) -> None:
        catalog = load_catalog(declarations_in_force(selected))
        assert catalog.by_cited_as("use-case") is not None


class TestPackageProcedures:
    """A selected standard module's procedures resolve after the kernel's and before the repository's own."""

    SLUG = "release-procedures"

    def publish(self, standards: SourceRepository, *raws: dict[str, Any]) -> None:
        paths = [f"procedures/{raw['procedure_slug']}.yaml" for raw in raws]
        directory = f"standard-modules/general/{self.SLUG}"
        standards.write(f"{directory}/module.yaml", manifest(self.SLUG, fixed_uuid(611, 4), provides={"procedures": paths}))
        for path, raw in zip(paths, raws, strict=True):
            standards.write(f"{directory}/{path}", yaml.safe_dump(raw, sort_keys=False))
        standards.commit("Shared procedures")
        standards.git("tag", f"{self.SLUG}-v1.0.0")

    def test_a_repository_extends_a_module_procedure(self, workspace: Path, standards: SourceRepository) -> None:
        self.publish(standards, RELEASE)
        select(workspace, standards, self.SLUG, f"{self.SLUG}-v1.0.0")
        with_procedures(workspace, ARTICLE_RELEASE)
        procedure_set = load_procedure_set(workspace)
        origins = {slug: procedure_set.origins[slug] for slug in ("release", "article-release")}
        assert origins == {"release": f"standard module {self.SLUG}", "article-release": "this repository"}
        assert procedure_set_problems(procedure_set) == []
        start_run(workspace, "article-release", SESSION)
        start_run(workspace, "release", SESSION)
        assert len(open_runs(workspace, SESSION)) == 2
        assert [finding for finding in lint_with_modules(workspace) if finding.check_id.startswith("PROCEDURE")] == []

    def test_a_repository_never_redeclares_a_module_procedure(self, workspace: Path, standards: SourceRepository) -> None:
        self.publish(standards, RELEASE)
        select(workspace, standards, self.SLUG, f"{self.SLUG}-v1.0.0")
        with_procedures(workspace, RELEASE)
        assert [(problem.path, problem.message) for problem in load_procedure_set(workspace).problems] == [
            ("procedures/release.yaml", f"standard module {self.SLUG} already declares `release`; extend it instead")
        ]

    def test_without_the_module_the_extension_does_not_resolve(self, workspace: Path) -> None:
        with_procedures(workspace, ARTICLE_RELEASE)
        found = [finding for finding in lint_with_modules(workspace) if finding.check_id == "PROCEDURE"]
        assert len(found) == 1 and "release" in found[0].message

    def test_a_broken_module_procedure_is_reported(self, workspace: Path, standards: SourceRepository) -> None:
        self.publish(standards, RELEASE | {"title": ""})
        select(workspace, standards, self.SLUG, f"{self.SLUG}-v1.0.0")
        found = [finding for finding in lint_with_modules(workspace) if finding.check_id == "PROCEDURE"]
        assert [finding.path for finding in found] == [f"standard module {self.SLUG}:procedures/release.yaml"]

    def test_a_manifest_names_procedure_files(self) -> None:
        named = yaml.safe_load(manifest(self.SLUG, fixed_uuid(611, 4), provides={"procedures": ["procedures/release.yaml"]}))
        assert manifest_problems(named, module_standings()) == []
        raw = yaml.safe_load(manifest(self.SLUG, fixed_uuid(611, 4), provides={"procedures": ["procedures/release.md"]}))
        assert any("provides.procedures" in problem for problem in manifest_problems(raw, module_standings()))


USE_CASE_SECTIONS = yaml.safe_load((FIXTURE / USE_CASE / "document-kinds.yaml").read_text(encoding="utf-8"))["kinds"][0]["sections"]


class TestNewDocumentOfAModuleKind:
    """`engine-document new` creates a document of a selected module's kind from the template the module declares."""

    TEMPLATE = (
        "---\nuse_case_uuid: $use_case_uuid\nuse_case_slug: $use_case_slug\ntitle: $title_yaml\ndocument_schema_version: 2\n"
        "written_on: $written_on\n# guidance, dropped\n# supersedes: [{…}]\n---\n\n# $title\n\n"
    ) + "".join(f"## {section}\n\n{{…}}\n\n" for section in USE_CASE_SECTIONS)

    def new(self, root: Path) -> int:
        return document_main(
            [
                "new",
                "--root",
                str(root),
                "use-case",
                "--slug",
                "renew-a-loan",
                "--title",
                "Renew a Loan",
                "--field",
                "written_on=2026-12-08",
            ]
        )

    def test_creates_it_from_the_module_template(self, workspace: Path, standards: SourceRepository) -> None:
        standards.write(f"{USE_CASE}/templates/use-case.template.md", self.TEMPLATE)
        standards.commit("The template takes its values from engine-document")
        select(workspace, standards, rev=release(standards, "use-case"))
        assert self.new(workspace) == 0
        created = (workspace / "use-cases" / "renew-a-loan.md").read_text(encoding="utf-8")
        assert 'title: "Renew a Loan"\n' in created and "use_case_slug: renew-a-loan\n" in created
        assert "written_on: $" not in created and "# guidance" not in created

    def test_a_template_that_does_not_take_its_identity_is_refused(self, selected: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert self.new(selected) == 2
        assert "use_case_uuid: $use_case_uuid" in capsys.readouterr().err
        assert not (selected / "use-cases" / "renew-a-loan.md").exists()


class TestContextOverAModuleKind:
    """The context tool indexes each selected module that declares kinds, so `governs` names the declaration that
    declares a module's kind, its template, and the paths its `governed_by` names inside the module."""

    def governs(self, root: Path, subject: str) -> Answer:
        index = open_current_index(root, find_pinned_kernel=False)
        try:
            reader = relations.Reader(index.conn, index.catalog, index.declared_by_module)
            return relations.governs(reader, relations.require_subject(reader, subject))
        finally:
            index.conn.close()

    def test_names_the_module_declaration_template_and_definition(self, selected: Path) -> None:
        (selected / "use-cases" / "renew-a-library-loan.md").write_text(example("conforming"), encoding="utf-8")
        answer = self.governs(selected, "use-cases/renew-a-library-loan.md")
        module = next(path for path in (member.path for member in answer.members) if path.endswith("/document-kinds.yaml"))
        directory = module.removesuffix("/document-kinds.yaml")
        assert directory.startswith(f"{CACHE_DIRECTORY}/modules/{USE_CASE_UUID}/")
        by_path = {member.path: member for member in answer.members}
        assert by_path[module].tier == relations.BY_KIND
        assert by_path[f"{directory}/templates/use-case.template.md"].tier == relations.BY_KIND
        assert by_path[f"{directory}/definition.md"].tier == relations.STATED
        assert not any("definition.md" in line for line in answer.coverage if "not in the index" in line)

    def test_only_the_declaring_module_is_named_as_the_declaration(self, selected: Path) -> None:
        (selected / "document-kinds.yaml").write_text("kinds: []\n", encoding="utf-8")
        (selected / "use-cases" / "renew-a-library-loan.md").write_text(example("conforming"), encoding="utf-8")
        declarations = [
            member.path
            for member in self.governs(selected, "use-cases/renew-a-library-loan.md").members
            if member.path.endswith("document-kinds.yaml")
        ]
        assert len(declarations) == 1 and declarations[0].startswith(CACHE_DIRECTORY)

    def test_the_module_cache_is_not_indexed_as_the_repository_own(self, selected: Path) -> None:
        index = open_current_index(selected, find_pinned_kernel=False)
        try:
            own = [str(path) for (path,) in index.conn.execute("SELECT path FROM main.files")]
        finally:
            index.conn.close()
        assert not any(path.startswith(CACHE_DIRECTORY) for path in own)


class TestSigningAModuleKind:
    """A selected standard module's signing capability is known where it is selected, and a grant held anywhere may name it
    qualified by the module's slug (guideline:members-and-grants § Grants); `engine-document ratify` marks the module's kinds."""

    USE_CASE_PATH = "use-cases/renew-a-library-loan.md"
    QUALIFIED = "use-case/confirm-use-case"

    def statement(self, *capabilities: str) -> str:
        return f"  - {{effect: allow, capabilities: [{', '.join(capabilities)}]}}\n"

    def group(self, tmp_path: Path, delegated_capability: str = QUALIFIED) -> Path:
        """The group's workspace, which holds the members and grants and selects no standard module, committed."""
        root = tmp_path / "group"
        write(root, ".engine-lint.yaml", GROUP_LINT)
        write(root, "workspace.yaml", WORKSPACE_IDENTITY)
        write(root, "members/founder.md", member_text(ROOT_HOLDER, "founder"))
        write(root, "members/editor.md", member_text(DELEGATE, "editor"))
        root_statement = self.statement("grant-capability", "use-case/confirm-use-case", "other-module/confirm-use-case")
        write(root, f"grants/{ROOT_SLUG}.md", grant_text(ROOT_GRANT, ROOT_SLUG, ROOT_HOLDER, "bootstrap", root_statement, ROOT_MARK))
        delegated = grant_text(DELEGATED_GRANT, DELEGATED_SLUG, DELEGATE, "granted", self.statement(delegated_capability), GIVEN_MARK)
        write(root, f"grants/{DELEGATED_SLUG}.md", delegated)
        return committed(root)

    def with_group_grants_and_a_use_case(self, root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, group: Path) -> Path:
        """`root` with the group's workspace named as the one holding its grants, and found through this machine's directory."""
        (root / ".engine-lint.yaml").write_text(WORKSPACE_LINT + f"members_and_grants_workspace_uuid: {WORKSPACE}\n", encoding="utf-8")
        (root / self.USE_CASE_PATH).write_text(example("conforming"), encoding="utf-8")
        directory = tmp_path / "workspaces.yaml"
        directory.write_text(f"workspaces:\n  - {{workspace_uuid: {WORKSPACE}, path: {group}}}\n", encoding="utf-8")
        monkeypatch.setenv(WORKSPACE_DIRECTORY_VARIABLE, str(directory))
        return root

    def ratify(self, root: Path, member_uuid: str, grant_uuid: str, document: str = USE_CASE_PATH) -> int:
        arguments = ["ratify", document, "--root", str(root), "--member-uuid", member_uuid, "--stated-at", "2026-12-08T12:00:00Z"]
        return document_main([*arguments, "--grant-uuid", grant_uuid, "--date", "2026-12-08"])

    def new_grant(self, root: Path, capability: str) -> int:
        arguments = ["new", "--root", str(root), "grant", "--slug", "confirming", "--title", "Confirm use cases"]
        return document_main([*arguments, "--member-uuid", DELEGATE, "--capability", capability, "--date", "2026-12-08"])

    def test_the_group_workspace_lints_a_qualified_capability_clean(self, tmp_path: Path) -> None:
        assert lint_with_modules(self.group(tmp_path)) == []

    def test_a_use_case_is_ratified_under_a_qualified_grant_in_the_group_workspace(
        self, selected: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        root = self.with_group_grants_and_a_use_case(selected, tmp_path, monkeypatch, self.group(tmp_path))
        assert self.ratify(root, DELEGATE, DELEGATED_GRANT) == 0
        mark = (root / self.USE_CASE_PATH).read_text(encoding="utf-8").split("ratified: ", 1)[1].splitlines()[0]
        assert f"capability: confirm-use-case, grant: {{document_kind: grant, document_uuid: {DELEGATED_GRANT}" in mark
        assert f"workspace_uuid: {WORKSPACE}" in mark
        assert "module_slug: use-case" in mark
        assert lint_with_modules(root) == []

    def test_a_mark_whose_coverage_omits_the_declaring_module_is_found_once_the_document_changes(
        self, selected: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The declaring module is a fact the mark keeps, checked against the document like its other facts."""
        root = self.with_group_grants_and_a_use_case(selected, tmp_path, monkeypatch, self.group(tmp_path))
        assert self.ratify(root, DELEGATE, DELEGATED_GRANT) == 0
        path = root / self.USE_CASE_PATH
        path.write_text(path.read_text(encoding="utf-8").replace(", module_slug: use-case", ""), encoding="utf-8")
        findings = lint_with_modules(root)
        assert any(finding.check_id == "GRANT_CHAIN" and "does not allow confirm-use-case" in finding.message for finding in findings)
        assert any(
            finding.check_id == "GRANT_CHAIN" and "covered_as must be the document's own facts" in finding.message for finding in findings
        )

    @pytest.mark.parametrize("capability", ["other-module/confirm-use-case", "use-case/confirm-everything"])
    def test_a_qualified_name_the_module_does_not_sign_with_is_refused(
        self, selected: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], capability: str
    ) -> None:
        root = self.with_group_grants_and_a_use_case(selected, tmp_path, monkeypatch, self.group(tmp_path, capability))
        assert self.ratify(root, DELEGATE, DELEGATED_GRANT) == 2
        assert "does not allow confirm-use-case" in capsys.readouterr().err
        assert "ratified:" not in (root / self.USE_CASE_PATH).read_text(encoding="utf-8")

    def test_a_use_case_is_refused_where_the_module_is_not_selected(
        self, workspace: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = self.with_group_grants_and_a_use_case(workspace, tmp_path, monkeypatch, self.group(tmp_path))
        assert self.ratify(root, DELEGATE, DELEGATED_GRANT) == 2
        assert "is not a governed document in this repository" in capsys.readouterr().err

    def test_a_bare_grant_entitles_a_mark_where_the_module_is_selected(self, selected: Path) -> None:
        lint_configuration = WORKSPACE_LINT.replace("[use-cases]", "[use-cases, members, grants]")
        (selected / ".engine-lint.yaml").write_text(lint_configuration + "workspace_identity_file: workspace.yaml\n", encoding="utf-8")
        write(selected, "workspace.yaml", WORKSPACE_IDENTITY)
        write(selected, "members/founder.md", member_text(ROOT_HOLDER, "founder"))
        root_statement = self.statement("grant-capability", "confirm-use-case")
        write(selected, f"grants/{ROOT_SLUG}.md", grant_text(ROOT_GRANT, ROOT_SLUG, ROOT_HOLDER, "bootstrap", root_statement, ROOT_MARK))
        (selected / self.USE_CASE_PATH).write_text(example("conforming"), encoding="utf-8")
        assert self.ratify(selected, ROOT_HOLDER, ROOT_GRANT) == 0
        assert lint_with_modules(selected) == []

    def test_a_grant_names_a_modules_capability_bare_where_it_is_selected(self, selected: Path) -> None:
        assert self.new_grant(selected, "confirm-use-case") == 0
        assert "capabilities: [confirm-use-case]" in (selected / "grants/2026-12-08-confirming.md").read_text(encoding="utf-8")

    def test_elsewhere_a_grant_names_it_qualified_by_the_module(self, workspace: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert self.new_grant(workspace, "confirm-use-case") == 2
        assert "not in registry:capabilities" in capsys.readouterr().err
        assert self.new_grant(workspace, self.QUALIFIED) == 0
        assert f"capabilities: [{self.QUALIFIED}]" in (workspace / "grants/2026-12-08-confirming.md").read_text(encoding="utf-8")

    def test_an_unknown_capability_is_refused(self, selected: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert self.new_grant(selected, "confirm-everything") == 2
        assert "confirm-everything" in capsys.readouterr().err
        assert not (selected / "grants").exists()

    def test_a_mark_on_a_module_kind_needs_a_statement(self, selected: Path) -> None:
        marked = example("conforming").replace(
            "written_on: 2026-11-30\n",
            f"written_on: 2026-11-30\nratified: {{member_uuid: {DELEGATE}, capability: confirm-use-case, ratified_on: 2026-12-08}}\n",
        )
        needed, _ = requirements(
            [self.USE_CASE_PATH], lambda _path: None, lambda _path: marked.encode(), kinds_in_force(selected), frozenset({ROOT_HOLDER})
        )
        assert [(requirement.path, requirement.acceptable) for requirement in needed] == [(self.USE_CASE_PATH, frozenset({DELEGATE}))]
        assert requirements([self.USE_CASE_PATH], lambda _path: None, lambda _path: marked.encode(), kernel_kinds(), frozenset())[0] == []

    def test_a_use_case_in_a_project_that_selects_the_module_is_ratified(
        self, workspace: Path, standards: SourceRepository, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Ratify reads the kinds in force where the document sits, as lint does: a project's own selection inside the project."""
        (workspace / "products").mkdir()
        add_module(workspace, "use-case", "standards", "use-case-v0.1.0", standards.url, project="products")
        root = self.with_group_grants_and_a_use_case(workspace, tmp_path, monkeypatch, self.group(tmp_path))
        (root / self.USE_CASE_PATH).unlink()
        document = f"products/{self.USE_CASE_PATH}"
        (root / document).parent.mkdir(parents=True)
        (root / document).write_text(example("conforming"), encoding="utf-8")
        assert self.ratify(root, DELEGATE, DELEGATED_GRANT, document) == 0
        assert "capability: confirm-use-case" in (root / document).read_text(encoding="utf-8")
        assert kinds_in_force(root).locate(PurePosixPath(document)) is not None
        assert kinds_in_force(root).locate(PurePosixPath(self.USE_CASE_PATH)) is None

    @pytest.mark.parametrize("path", [SELECTION_FILE, LOCK_FILE, f"products/{SELECTION_FILE}", f"products/{LOCK_FILE}"])
    def test_a_change_to_a_selection_or_its_lock_is_signed_by_the_root(self, path: str) -> None:
        """They decide the kinds whose marks need a statement, so a request cannot drop a requirement unsigned."""
        needed, _ = requirements([path], lambda _path: b"before", lambda _path: b"after", kernel_kinds(), frozenset({ROOT_HOLDER}))
        assert [(requirement.path, requirement.acceptable) for requirement in needed] == [(path, frozenset({ROOT_HOLDER}))]

    @pytest.mark.parametrize("project_names_the_group", [True, False])
    def test_ratify_in_a_project_reads_the_projects_own_lint_configuration(
        self, workspace: Path, standards: SourceRepository, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, project_names_the_group: bool
    ) -> None:
        """Only the project's own .engine-lint.yaml names where its grants are held here, so ratify finds the grant through it."""
        (workspace / "products").mkdir()
        add_module(workspace, "use-case", "standards", "use-case-v0.1.0", standards.url, project="products")
        root = self.with_group_grants_and_a_use_case(workspace, tmp_path, monkeypatch, self.group(tmp_path))
        (root / ".engine-lint.yaml").write_text(WORKSPACE_LINT, encoding="utf-8")
        if project_names_the_group:
            (root / "products/.engine-lint.yaml").write_text(
                WORKSPACE_LINT + f"members_and_grants_workspace_uuid: {WORKSPACE}\n", encoding="utf-8"
            )
        document = f"products/{self.USE_CASE_PATH}"
        (root / document).parent.mkdir(parents=True)
        (root / self.USE_CASE_PATH).rename(root / document)
        assert (self.ratify(root, DELEGATE, DELEGATED_GRANT, document) == 0) is project_names_the_group
        assert ("ratified:" in (root / document).read_text(encoding="utf-8")) is project_names_the_group

    def test_ratify_stops_where_the_selected_modules_are_not_synced(
        self, selected: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = self.with_group_grants_and_a_use_case(selected, tmp_path, monkeypatch, self.group(tmp_path))
        shutil.rmtree(root / CACHE_DIRECTORY)
        assert self.ratify(root, DELEGATE, DELEGATED_GRANT) == 2
        assert "engine-module sync" in capsys.readouterr().err
        assert "ratified:" not in (root / self.USE_CASE_PATH).read_text(encoding="utf-8")

    def test_sign_statement_stops_where_the_selected_modules_are_not_synced(
        self, selected: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        shutil.rmtree(selected / CACHE_DIRECTORY)
        arguments = ["sign-statement", "--root", str(selected), "--member-uuid", DELEGATE, "--key", str(tmp_path / "key")]
        assert document_main([*arguments, "--base", "main"]) == 2
        assert "engine-module sync" in capsys.readouterr().err
        assert not (selected / "statements").exists()

    def committed_ignoring_the_cache(self, root: Path) -> None:
        (root / ".gitignore").write_text(f"{CACHE_DIRECTORY}/\n", encoding="utf-8")
        committed(root)

    def test_the_gate_stops_where_the_selected_modules_are_not_synced(self, selected: Path) -> None:
        # The gate applies only where members and grants govern: here, a workspace.
        write(selected, "workspace.yaml", WORKSPACE_IDENTITY)
        self.committed_ignoring_the_cache(selected)
        shutil.rmtree(selected / CACHE_DIRECTORY)
        with pytest.raises(ModulesNotSynced):
            gate_merge(selected, "main", "HEAD", lambda _uuid: pytest.fail("no workspace is named"))

    def test_the_gate_needs_a_statement_for_a_mark_on_a_use_case(self, selected: Path) -> None:
        path = selected / self.USE_CASE_PATH
        path.write_text(example("conforming"), encoding="utf-8")
        write(selected, "workspace.yaml", WORKSPACE_IDENTITY)
        self.committed_ignoring_the_cache(selected)
        git(selected, "checkout", "-q", "-b", "request")
        mark = (
            f"ratified: {{member_uuid: {DELEGATE}, capability: confirm-use-case, ratified_on: 2026-12-08, "
            "stated_at: 2026-12-08T12:00:00Z}\n"
        )
        path.write_text(path.read_text(encoding="utf-8").replace("---\n", "---\n" + mark, 1), encoding="utf-8")
        git(selected, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-am", "a mark")
        problems = gate_merge(selected, "main", "HEAD", lambda _uuid: pytest.fail("no workspace is named"))
        assert any(self.USE_CASE_PATH in problem for problem in problems)


FACETS_MODULE_UUID = fixed_uuid(621, 4)
HTTP_MODULE_UUID = fixed_uuid(622, 4)
FACET_REGISTRY_TEXT = f"""---
registry_uuid: {fixed_uuid(624, 4)}
registry_slug: facets
title: "Facets"
document_schema_version: 2
standing: active
---

# Facets

The facet types a standard module may name instances of, and their facet instances.

## `handler-host`

Where a handler's code runs.

| Facet instance | Definition | Membership test |
| --- | --- | --- |
| `handler-host-aws-lambda` | A handler runs on AWS Lambda. | Does this handler run on Lambda? |

## `paging-style`

How a list endpoint hands out its pages.

| Facet instance | Definition | Membership test |
| --- | --- | --- |
| `paging-style-cursor` | Pages are reached by an opaque cursor. | Does this endpoint page by cursor? |
| `paging-style-offset` | Pages are reached by offset and limit. | Does this endpoint page by offset? |
"""
LAMBDA_PART = "## When a Handler Runs on Lambda\n\n- `http-apis#lambda-timeout` The handler's timeout is below the gateway's.\n"


class TestFacets:
    """Facet types and instances defined in one standard module, conditional parts in another: what the lock records,
    refuses and notices, what a session is handed, what `list` shows and what lint finds in the repository that holds them."""

    @pytest.fixture
    def facet_standards(self, standards: SourceRepository) -> SourceRepository:
        standards.write("standard-modules/general/technology-facets/module.yaml", manifest("technology-facets", FACETS_MODULE_UUID))
        standards.write("standard-modules/general/technology-facets/registries/facets.md", FACET_REGISTRY_TEXT)
        requires = [{"module_uuid": FACETS_MODULE_UUID, "module_slug": "technology-facets"}]
        http = manifest(
            "http-apis",
            HTTP_MODULE_UUID,
            requires=requires,
            conditional_parts=[
                {"facet_instance_slug": "handler-host-aws-lambda"},
                {"facet_instance_slug": "paging-style-cursor"},
                {"facet_instance_slug": "paging-style-offset"},
            ],
        )
        base = "standard-modules/general/http-apis"
        standards.write(f"{base}/module.yaml", http)
        standards.write(f"{base}/standard.md", "# HTTP APIs\n\n- `http-apis#versioned-paths` Every path carries its version.\n")
        standards.write(f"{base}/conditional-parts/handler-host-aws-lambda/standard.md", LAMBDA_PART)
        standards.write(
            f"{base}/conditional-parts/paging-style-cursor/standard.md", "## Paging by Cursor\n\n- `http-apis#opaque-cursor` Opaque.\n"
        )
        standards.write(
            f"{base}/conditional-parts/paging-style-offset/standard.md", "## Paging by Offset\n\n- `http-apis#offset-limit` Limit.\n"
        )
        standards.commit("Facets and conditional parts")
        for slug in ("technology-facets", "http-apis"):
            standards.git("tag", f"{slug}-v0.1.0")
        return standards

    def select_facet_instances(self, workspace: Path, *instances: str) -> None:
        path = workspace / SELECTION_FILE
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        raw["facet_instances"] = [{"facet_instance_slug": instance} for instance in instances]
        path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")

    def test_without_a_facet_instance_the_session_is_handed_the_core_alone(
        self, workspace: Path, facet_standards: SourceRepository
    ) -> None:
        select(workspace, facet_standards, "http-apis")
        assert lock_modules(workspace)[None].facet_instances == ()
        handed = load_selected_modules(workspace).session_documents("http-apis")
        assert list(handed) == ["standard.md"]
        assert "lambda-timeout" not in handed["standard.md"]

    def test_a_selected_instance_is_locked_with_its_type_and_provenance_and_its_parts_are_handed(
        self, workspace: Path, facet_standards: SourceRepository
    ) -> None:
        select(workspace, facet_standards, "http-apis")
        self.select_facet_instances(workspace, "handler-host-aws-lambda")
        (instance,) = lock_modules(workspace)[None].facet_instances
        assert (instance.facet_instance_slug, instance.facet_type_slug, instance.defined_by, instance.selected) == (
            "handler-host-aws-lambda",
            "handler-host",
            FACETS_MODULE_UUID,
            True,
        )
        handed = load_selected_modules(workspace).session_documents("http-apis")["standard.md"]
        assert "*Conditional part, in force while the facet instance `handler-host-aws-lambda` is.*" in handed
        assert "http-apis#lambda-timeout" in handed and "opaque-cursor" not in handed

    def test_two_instances_of_one_facet_type_apply_together(self, workspace: Path, facet_standards: SourceRepository) -> None:
        select(workspace, facet_standards, "http-apis")
        self.select_facet_instances(workspace, "paging-style-cursor", "paging-style-offset")
        lock_modules(workspace)
        handed = load_selected_modules(workspace).session_documents("http-apis")["standard.md"]
        assert "http-apis#opaque-cursor" in handed and "http-apis#offset-limit" in handed

    def test_an_undefined_instance_is_refused(self, workspace: Path, facet_standards: SourceRepository) -> None:
        select(workspace, facet_standards, "http-apis")
        self.select_facet_instances(workspace, "edge-network-cdn")
        with pytest.raises(
            ModuleResolutionFailed, match="the selection lists the facet instance edge-network-cdn, which no facet registry"
        ):
            lock_modules(workspace)

    def test_a_core_citing_a_part_is_refused(self, workspace: Path, facet_standards: SourceRepository) -> None:
        requires = [{"module_uuid": HTTP_MODULE_UUID, "module_slug": "http-apis"}]
        facet_standards.write("standard-modules/general/handlers/module.yaml", manifest("handlers", fixed_uuid(623, 4), requires=requires))
        facet_standards.write("standard-modules/general/handlers/standard.md", "# Handlers\n\nSee `http-apis#lambda-timeout`.\n")
        facet_standards.commit("A core that cites a part")
        facet_standards.git("tag", "handlers-v0.1.0")
        with pytest.raises(ModuleResolutionFailed, match="handlers's core cites http-apis#lambda-timeout"):
            select(workspace, facet_standards, "handlers")

    def test_list_shows_each_instance_and_what_put_it_in_force(
        self, workspace: Path, facet_standards: SourceRepository, capsys: pytest.CaptureFixture[str]
    ) -> None:
        select(workspace, facet_standards, "http-apis")
        self.select_facet_instances(workspace, "paging-style-cursor")
        lock_modules(workspace)
        capsys.readouterr()
        assert module_main(["--root", str(workspace), "list"]) == 0
        out = capsys.readouterr().out
        assert "  conditional parts for: handler-host-aws-lambda, paging-style-cursor, paging-style-offset\n" in out
        assert "facet instance paging-style-cursor (facet type paging-style)\n" in out
        assert "  defined by technology-facets; in force: selected\n" in out

    def test_read_hands_a_document_with_its_parts_in_force(self, workspace: Path, facet_standards: SourceRepository) -> None:
        select(workspace, facet_standards, "http-apis")
        (workspace / "use-cases" / "renew.md").write_text("# Renew\n\nCore.\n", encoding="utf-8")
        (workspace / "conditional-parts/handler-host-aws-lambda/use-cases").mkdir(parents=True)
        (workspace / "conditional-parts/handler-host-aws-lambda/use-cases/renew.md").write_text("## On Lambda\n\nCold starts.\n")
        assert session_text(workspace, "use-cases/renew.md") is None
        self.select_facet_instances(workspace, "handler-host-aws-lambda")
        lock_modules(workspace)
        own = session_text(workspace, "use-cases/renew.md")
        assert own is not None and own.startswith("# Renew\n\nCore.\n\n## On Lambda\n\n*Conditional part")
        cached = next(module for module in load_selected_modules(workspace).modules if module.manifest.module_slug == "http-apis")
        relative = (cached.directory / "standard.md").relative_to(workspace).as_posix()
        handed = session_text(workspace, relative)
        assert handed is not None and "http-apis#lambda-timeout" in handed

    def test_the_holding_repository_lints_clean_and_finds_a_stray_part(self, facet_standards: SourceRepository) -> None:
        held = facet_standards.path
        (held / ".engine-lint.yaml").write_text(
            "governed_dirs: [standard-modules]\nscanned_suffixes: []\nexcluded_dirs: [.git]\n", encoding="utf-8"
        )
        # The facet registry is a standard like any vocabulary, so it names its Decision, and is listed in an index; those rules
        # are not the subject here.
        assert [finding for finding in lint_with_modules(held) if finding.check_id not in {"STANDARD_BACKED", "DOCUMENT_INDEXED"}] == []
        stray = held / "standard-modules/general/http-apis/conditional-parts/edge-network-cdn/standard.md"
        stray.parent.mkdir(parents=True)
        stray.write_text("## At the edge\n")
        found = [(finding.check_id, finding.message) for finding in lint_with_modules(held)]
        assert ("FACET_MANIFEST", "conditional_parts names no entry for the facet instance edge-network-cdn") in found
