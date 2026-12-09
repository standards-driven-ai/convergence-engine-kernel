"""Cross-engine discovery: manifests, lists and catalogs as data, the cache, and the use-cases over real git repositories."""

import dataclasses
import datetime
import subprocess
from pathlib import Path

import pytest

from convergence_engine_kernel.discovery import cache, operations, sources
from convergence_engine_kernel.discovery.catalog import (
    Catalog,
    EngineList,
    ListedEngine,
    Unreadable,
    is_stale,
    parse_catalog,
    parse_engine_list,
    render_catalog,
)
from convergence_engine_kernel.discovery.cli import main as catalog_main
from convergence_engine_kernel.discovery.manifest import (
    EngineManifest,
    ProvidedStandard,
    StandardModule,
    StandardsRepository,
    engine_manifest,
    standard_of,
    standards_repository_manifest,
    tools_of,
)
from convergence_engine_kernel.engine_bounds import Bound, EngineScope, ResultKindOverlap, result_kind_overlaps
from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord, SourceUnreachable
from tests.conftest import fixed_uuid

NOW = datetime.datetime(2026, 12, 7, 12, 0, tzinfo=datetime.UTC)
IDENTITY = (
    f"engine_uuid: {fixed_uuid(7, 4)}\nengine_slug: software-design\nengine_name: Software Design\n"
    'engine_purpose: "Designs software systems."\nengine_version: "0.1.0"\nproduced_result_kinds: [system-design]\n'
)
GUIDELINE = '---\nguideline_uuid: x\nguideline_slug: release-guard\ntitle: "Guarding a release"\nrecord_schema_version: 1\nstanding: active\n---\n\n# Guarding a release\n'  # noqa: E501
PATTERN = (
    '---\npattern_uuid: x\npattern_slug: staged-rollout\ntitle: "A staged rollout"\nrecord_schema_version: 1\n---\n\n# A staged rollout\n'
)
MODULE_MANIFEST = (
    f"module_uuid: {fixed_uuid(31, 4)}\nmodule_slug: naming-rules\nmodule_name: Naming rules\n"
    'module_purpose: "How anything is named."\nstanding: draft\n'
)
PYPROJECT = '[project]\nname = "software-design-convergence-engine"\n[project.scripts]\nsoftware-design-release-guard = "x:main"\n'


def manifest(slug: str = "software-design", number: int = 7, commit: str = "a" * 40) -> EngineManifest:
    return EngineManifest(
        repository=f"https://example.invalid/{slug}.git",
        commit=commit,
        engine_uuid=fixed_uuid(number, 4),
        engine_slug=slug,
        engine_name=slug.replace("-", " ").title(),
        engine_purpose=f"Does {slug}.",
        engine_version="0.1.0",
        produced_result_kinds=(f"{slug}-result",),
        standards=(ProvidedStandard(f"guideline:{slug}-guard", "Guarding a release"),),
        tools=(f"{slug}-release-guard",),
    )


def standards_repository(repository: str = "https://example.invalid/standards.git") -> StandardsRepository:
    module = StandardModule(
        fixed_uuid(31, 4),
        "naming-rules",
        "Naming rules",
        "How anything is named.",
        (ProvidedStandard("pattern:staged-rollout", "A staged rollout"),),
    )
    return StandardsRepository(repository, "d" * 40, (module,))


def git(root: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture
def engine_checkout(tmp_path: Path) -> Path:
    root = tmp_path / "software-design-convergence-engine"
    (root / "guidelines").mkdir(parents=True)
    (root / "engine.yaml").write_text(IDENTITY)
    (root / "guidelines" / "release-guard.md").write_text(GUIDELINE)
    (root / "guidelines" / "registry.md").write_text("---\nregistry_slug: guidelines\ntitle: x\nrecord_schema_version: 1\n---\n")
    (root / "pyproject.toml").write_text(PYPROJECT)
    git(root.parent, "init", "-q", "-b", "main", str(root))
    git(root, "add", ".")
    git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "engine")
    return root


@pytest.fixture
def standards_checkout(tmp_path: Path) -> Path:
    root = tmp_path / "standards"
    module = root / "standard-modules" / "general" / "naming-rules"
    (module / "guidelines").mkdir(parents=True)
    (module / "patterns").mkdir()
    (module / "module.yaml").write_text(MODULE_MANIFEST)
    (module / "guidelines" / "release-guard.md").write_text(GUIDELINE)
    (module / "patterns" / "staged-rollout.md").write_text(PATTERN)
    (root / "guidelines").mkdir()
    (root / "guidelines" / "overall.md").write_text(GUIDELINE.replace("release-guard", "overall"))
    git(root.parent, "init", "-q", "-b", "main", str(root))
    git(root, "add", ".")
    git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "standards")
    return root


class TestManifest:
    def test_identity_standards_and_tools_come_from_the_engines_own_files(self) -> None:
        found = engine_manifest(
            "repo", "c" * 40, IDENTITY, {"guidelines/a.md": GUIDELINE, "guidelines/registry.md": "x"}, {"pyproject.toml": PYPROJECT}
        )
        assert (found.engine_slug, found.produced_result_kinds) == ("software-design", ("system-design",))
        assert found.standards == (ProvidedStandard("guideline:release-guard", "Guarding a release"),)
        assert found.tools == ("software-design-release-guard",)

    @pytest.mark.parametrize(
        ("identity", "message"),
        [("engine_slug: x\n", "lacks engine_uuid"), ("- a list\n", "not a mapping"), ("a: [\n", "does not parse")],
    )
    def test_a_malformed_identity_is_refused(self, identity: str, message: str) -> None:
        with pytest.raises(MalformedRecord, match=message):
            engine_manifest("repo", "c" * 40, identity, {}, {})

    def test_result_kinds_must_be_a_list_of_slugs(self) -> None:
        with pytest.raises(MalformedRecord, match="produced_result_kinds"):
            engine_manifest("repo", "c" * 40, IDENTITY.replace("[system-design]", "one"), {}, {})

    def test_a_pattern_is_a_standard(self) -> None:
        assert standard_of(PATTERN) == ProvidedStandard("pattern:staged-rollout", "A staged rollout")
        found = engine_manifest("repo", "c" * 40, IDENTITY, {"guidelines/a.md": GUIDELINE, "patterns/b.md": PATTERN}, {})
        assert [standard.cited_as for standard in found.standards] == ["guideline:release-guard", "pattern:staged-rollout"]

    def test_a_standard_module_holds_the_standards_in_its_own_directory(self) -> None:
        found = standards_repository_manifest(
            "repo",
            "d" * 40,
            {"standard-modules/general/naming-rules/module.yaml": MODULE_MANIFEST},
            {"standard-modules/general/naming-rules/patterns/s.md": PATTERN, "standard-modules/general/other/guidelines/g.md": GUIDELINE},
        )
        (module,) = found.standard_modules
        assert (module.module_slug, module.standards) == ("naming-rules", (ProvidedStandard("pattern:staged-rollout", "A staged rollout"),))

    def test_a_standard_module_manifest_lacking_its_identity_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="lacks module_name"):
            standards_repository_manifest("repo", "d" * 40, {"standard-modules/x/module.yaml": "module_uuid: a\nmodule_slug: x\n"}, {})

    def test_a_file_without_a_guideline_header_is_not_a_standard(self) -> None:
        assert standard_of("# No header\n") is None
        assert standard_of("---\ntitle: x\n---\n") is None

    def test_tools_are_the_installed_scripts(self) -> None:
        assert tools_of('[project]\nname = "x"\n') == ()
        with pytest.raises(MalformedRecord):
            tools_of("[project\n")


class TestEngineList:
    def test_a_list_names_each_repository_and_an_optional_ref(self) -> None:
        parsed = parse_engine_list("list_name: Official\nengines:\n  - {repository: https://h/a.git, ref: main}\n  - repository: /x\n", "l")
        assert parsed == EngineList("Official", (ListedEngine("https://h/a.git", "main"), ListedEngine("/x", None)))

    @pytest.mark.parametrize(
        "text",
        [
            "list_name: L\n",
            "list_name: L\nengines: []\n",
            "list_name: L\nengines: [{repository: a, branch: b}]\n",
            "list_name: L\nengines: [{repository: a}, {repository: a}]\n",
            "list_name: L\nengines: [{repository: a}]\nextra: 1\n",
            "list_name: ''\nengines: [{repository: a}]\n",
        ],
    )
    def test_anything_else_is_refused(self, text: str) -> None:
        with pytest.raises(MalformedRecord):
            parse_engine_list(text, "l")


class TestCatalogFile:
    def test_a_rendered_catalog_parses_back_to_itself(self) -> None:
        catalog = Catalog("Official", NOW, (manifest("b-engine", 2), manifest("a-engine", 1)), (Unreadable("x", "gone"),))
        parsed = parse_catalog(render_catalog(catalog), "c")
        assert parsed == Catalog("Official", NOW, (manifest("a-engine", 1), manifest("b-engine", 2)), (Unreadable("x", "gone"),))
        assert "generated_at: '2026-12-07T12:00:00Z'" in render_catalog(catalog)

    @pytest.mark.parametrize(
        ("change", "message"),
        [
            (("catalog_version: 1", "catalog_version: 2"), "not one this kernel reads"),
            (("generated_at: '2026-12-07T12:00:00Z'", "generated_at: '2026-12-07T12:00:00'"), "UTC offset"),
            (("commit: " + "a" * 40, "commit: abc"), "full commit hash"),
            (("engine_slug: a-engine", "engine_slug: A Engine"), "engine_slug"),
            (("tools:\n  - a-engine-release-guard", "tools: 3"), "list of strings"),
            (("list_name: Official", "list_name: Official\nsigned: true"), "not a catalog"),
        ],
    )
    def test_a_catalog_is_parsed_strictly(self, change: tuple[str, str], message: str) -> None:
        text = render_catalog(Catalog("Official", NOW, (manifest("a-engine", 1),)))
        assert change[0] in text
        with pytest.raises(MalformedRecord, match=message):
            parse_catalog(text.replace(*change), "c")

    def test_standards_repositories_render_and_parse_back(self) -> None:
        catalog = Catalog("Official", NOW, (manifest("a-engine", 1),), (), (standards_repository(),))
        text = render_catalog(catalog)
        assert "standard_modules:" in text and parse_catalog(text, "c") == catalog
        assert "standards_repositories" not in render_catalog(Catalog("Official", NOW, (manifest("a-engine", 1),)))

    @pytest.mark.parametrize(
        ("change", "message"),
        [
            (("module_slug: naming-rules", "module_slug: Naming Rules"), "module_slug"),
            (("commit: " + "d" * 40, "commit: abc"), "full commit hash"),
            (("    module_name: Naming rules\n", "    module_name: Naming rules\n    extra: 1\n"), "holds exactly"),
        ],
    )
    def test_a_standards_repository_is_parsed_strictly(self, change: tuple[str, str], message: str) -> None:
        text = render_catalog(Catalog("Official", NOW, (), (), (standards_repository(),)))
        assert change[0] in text
        with pytest.raises(MalformedRecord, match=message):
            parse_catalog(text.replace(*change), "c")

    def test_standard_modules_must_be_a_list(self) -> None:
        text = render_catalog(Catalog("Official", NOW, (), (), (standards_repository(),)))
        with pytest.raises(MalformedRecord, match="standard_modules is a list"):
            parse_catalog(text[: text.index("  standard_modules:")] + "  standard_modules: 3\n", "c")

    def test_a_standards_repository_listed_twice_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="standards repository twice"):
            parse_catalog(render_catalog(Catalog("L", NOW, (), (), (standards_repository("a"), standards_repository("a")))), "c")

    def test_an_engine_listed_twice_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match="twice"):
            parse_catalog(render_catalog(Catalog("L", NOW, (manifest("a", 1), manifest("b", 1)))), "c")

    def test_staleness_is_age_past_the_limit(self) -> None:
        assert not is_stale(NOW, NOW + datetime.timedelta(days=30), datetime.timedelta(days=30))
        assert is_stale(NOW, NOW + datetime.timedelta(days=31), datetime.timedelta(days=30))


class TestGenerate:
    def test_an_unreadable_engine_is_named_not_dropped(self) -> None:
        def read(listed: ListedEngine) -> EngineManifest:
            if listed.repository == "gone":
                raise SourceUnreachable("gone: not found")
            return manifest()

        catalog = operations.generate_catalog(EngineList("L", (ListedEngine("ok", None), ListedEngine("gone", None))), NOW, read)
        assert [engine.engine_slug for engine in catalog.engines] == ["software-design"]
        assert catalog.unreadable == (Unreadable("gone", "gone: not found"),)


class TestGenerateStandards:
    def test_a_standards_repository_is_kept_apart_from_the_engines(self) -> None:
        def read(listed: ListedEngine) -> EngineManifest | StandardsRepository:
            return standards_repository() if listed.repository == "s" else manifest()

        catalog = operations.generate_catalog(EngineList("L", (ListedEngine("e", None), ListedEngine("s", None))), NOW, read)
        assert [engine.engine_slug for engine in catalog.engines] == ["software-design"]
        assert catalog.standards_repositories == (standards_repository(),)


class TestCache:
    def test_find_matches_every_word_in_a_name_or_title(self, tmp_path: Path) -> None:
        conn = cache.open_cache(tmp_path / "c.sqlite")
        cache.store_catalog(conn, "https://l/c.yaml", Catalog("L", NOW, (manifest("software-design", 1), manifest("writing", 2))), NOW)
        assert [(hit.provided_kind, hit.name) for hit in cache.find(conn, ["RELEASE", "guard"])] == [
            ("standard", "guideline:software-design-guard"),
            ("tool", "software-design-release-guard"),
            ("standard", "guideline:writing-guard"),
            ("tool", "writing-release-guard"),
        ]
        assert [hit.name for hit in cache.find(conn, ["writing", "result"])] == ["writing-result"]
        assert [hit.provided_kind for hit in cache.find(conn, ["does", "writing"])] == ["engine"]
        assert cache.find(conn, ["nothing-like-this"]) == []

    def test_find_covers_standard_modules_and_the_standards_they_hold(self, tmp_path: Path) -> None:
        conn = cache.open_cache(tmp_path / "c.sqlite")
        cache.store_catalog(conn, "s", Catalog("L", NOW, (manifest(),), (), (standards_repository(),)), NOW)
        assert [(hit.provided_kind, hit.name) for hit in cache.find(conn, ["staged"])] == [("standard", "pattern:staged-rollout")]
        assert [(hit.provided_kind, hit.name) for hit in cache.find(conn, ["named"])] == [
            ("standard-module", "standard-module:naming-rules")
        ]
        assert [module.module_slug for module in cache.latest_standard_modules(conn)] == ["naming-rules"]
        cache.store_catalog(conn, "s", Catalog("L", NOW, (manifest(),)), NOW)
        assert cache.find(conn, ["staged"]) == []

    def test_fetching_a_source_again_replaces_what_it_held(self, tmp_path: Path) -> None:
        conn = cache.open_cache(tmp_path / "c.sqlite")
        cache.store_catalog(conn, "s", Catalog("L", NOW, (manifest("writing", 2),)), NOW)
        cache.store_catalog(conn, "s", Catalog("L", NOW, (manifest("software-design", 1),)), NOW)
        assert [engine.engine_slug for engine in cache.latest_engines(conn)] == ["software-design"]

    def test_the_newest_source_of_an_engine_wins(self, tmp_path: Path) -> None:
        conn = cache.open_cache(tmp_path / "c.sqlite")
        cache.store_catalog(conn, "s", Catalog("L", NOW, (manifest(commit="a" * 40),)), NOW)
        cache.store_direct_read(conn, manifest(commit="b" * 40), NOW + datetime.timedelta(days=1))
        assert [(engine.engine_commit[0], engine.list_name) for engine in cache.latest_engines(conn)] == [("b", None)]
        cache.store_catalog(conn, "s", Catalog("L", NOW + datetime.timedelta(days=2), (manifest(commit="c" * 40),)), NOW)
        assert [engine.engine_commit[0] for engine in cache.latest_engines(conn)] == ["c"]
        assert cache.catalog_sources(conn) == ["s"]

    def test_a_cache_of_another_schema_is_rebuilt_empty(self, tmp_path: Path) -> None:
        path = tmp_path / "c.sqlite"
        conn = cache.open_cache(path)
        cache.store_catalog(conn, "s", Catalog("L", NOW, (manifest(),)), NOW)
        conn.execute("UPDATE meta SET value = '0'")
        conn.close()
        assert cache.latest_engines(cache.open_cache(path)) == []

    def test_the_default_path_follows_the_cache_home(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
        assert cache.default_cache_path() == tmp_path / "convergence-engine" / "catalogs.sqlite"
        monkeypatch.delenv("XDG_CACHE_HOME")
        assert cache.default_cache_path() == Path.home() / ".cache" / "convergence-engine" / "catalogs.sqlite"


class TestFindAndFallback:
    def test_a_hit_is_stale_when_its_source_is_old_or_its_repository_moved(self, tmp_path: Path) -> None:
        conn = cache.open_cache(tmp_path / "c.sqlite")
        cache.store_catalog(conn, "s", Catalog("L", NOW, (manifest("writing", 2, "a" * 40), manifest("software-design", 1, "b" * 40))), NOW)
        later = NOW + datetime.timedelta(days=40)
        found = operations.find_provided(conn, ["release-guard"], later, current=lambda listed: "b" * 40)
        assert [(item.hit.provider.repository.split("/")[-1], item.staleness.old, item.staleness.moved) for item in found] == [
            ("software-design.git", True, False),
            ("writing.git", True, True),
        ]
        fresh = operations.find_provided(conn, ["release-guard"], NOW)
        assert {(item.staleness.old, item.staleness.moved) for item in fresh} == {(False, None)}

    def test_an_unreachable_repository_leaves_moved_unknown(self, tmp_path: Path) -> None:
        conn = cache.open_cache(tmp_path / "c.sqlite")
        cache.store_catalog(conn, "s", Catalog("L", NOW, (manifest(),)), NOW)

        def unreachable(listed: ListedEngine) -> str:
            raise SourceUnreachable("down")

        assert {item.staleness.moved for item in operations.find_provided(conn, ["guard"], NOW, current=unreachable)} == {None}

    def test_refresh_keeps_a_cached_copy_when_its_source_fails(self, tmp_path: Path) -> None:
        conn = cache.open_cache(tmp_path / "c.sqlite")
        good = tmp_path / "good.yaml"
        good.write_text(render_catalog(Catalog("Good", NOW, (manifest(),))))
        operations.fetch_catalog(conn, str(good), NOW)
        cache.store_catalog(conn, "https://gone.invalid/c.yaml", Catalog("Gone", NOW, (manifest("writing", 2),)), NOW)

        def fetch(source: str) -> str:
            if source.startswith("https://"):
                raise SourceUnreachable("down")
            return Path(source).read_text()

        outcomes = operations.refresh_catalogs(conn, NOW, fetch)
        assert [(source.startswith("https"), isinstance(outcome, SourceUnreachable)) for source, outcome in outcomes] == [
            (False, False),
            (True, True),
        ]
        assert [engine.engine_slug for engine in cache.latest_engines(conn)] == ["software-design", "writing"]


class TestSources:
    def test_an_engine_is_read_from_git_objects_at_its_head(self, engine_checkout: Path) -> None:
        (engine_checkout / "engine.yaml").write_text("uncommitted: true\n")
        read = sources.read_engine(ListedEngine(str(engine_checkout), None))
        assert (read.engine_slug, read.commit, read.tools) == (
            "software-design",
            git(engine_checkout, "rev-parse", "HEAD"),
            ("software-design-release-guard",),
        )
        assert sources.current_commit(ListedEngine(str(engine_checkout), "main")) == read.commit

    @pytest.fixture
    def remote(self, engine_checkout: Path, monkeypatch: pytest.MonkeyPatch) -> str:
        """The engine served as a remote that supports partial clones, as a hosted repository does."""
        monkeypatch.setattr(sources, "is_remote", lambda repository: True)
        monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
        git(engine_checkout, "config", "uploadpack.allowFilter", "true")
        git(engine_checkout, "config", "uploadpack.allowAnySHA1InWant", "true")
        return f"file://{engine_checkout}"

    def test_an_engine_never_cloned_is_read_from_its_remote(self, remote: str, tmp_path: Path) -> None:
        read = sources.read_engine(ListedEngine(remote, "main"), cache_root=tmp_path / "cache")
        assert read.standards == (ProvidedStandard("guideline:release-guard", "Guarding a release"),)
        assert read.tools == ("software-design-release-guard",)
        assert sources.current_commit(ListedEngine(remote, None)) == read.commit

    def test_a_remote_read_fetches_only_the_files_the_manifest_needs(self, remote: str, engine_checkout: Path, tmp_path: Path) -> None:
        (engine_checkout / "docs").mkdir()
        (engine_checkout / "docs" / "large.md").write_text("x" * 100_000)
        git(engine_checkout, "add", ".")
        git(engine_checkout, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "docs")
        read = sources.read_engine(ListedEngine(remote, None), cache_root=tmp_path / "cache")
        (clone,) = (tmp_path / "cache" / "repositories").iterdir()
        unneeded = git(engine_checkout, "rev-parse", "HEAD:docs/large.md")
        needed = git(engine_checkout, "rev-parse", "HEAD:engine.yaml")
        listing = git(clone, "rev-list", "--objects", "--missing=print", f"{read.commit}^{{tree}}")  # never fetches lazily
        missing = {line[1:] for line in listing.splitlines() if line.startswith("?")}
        assert (unneeded in missing, needed in missing, read.engine_slug) == (True, False, "software-design")

    def test_a_second_remote_read_reuses_the_cached_clone(self, remote: str, engine_checkout: Path, tmp_path: Path) -> None:
        first = sources.read_engine(ListedEngine(remote, None), cache_root=tmp_path / "cache")
        (engine_checkout / "guidelines" / "second.md").write_text(GUIDELINE.replace("release-guard", "second-guard"))
        git(engine_checkout, "add", ".")
        git(engine_checkout, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "more")
        second = sources.read_engine(ListedEngine(remote, None), cache_root=tmp_path / "cache")
        assert len(list((tmp_path / "cache" / "repositories").iterdir())) == 1
        assert second.commit != first.commit and len(second.standards) == 2

    def test_a_remote_that_is_not_an_engine_is_reported(self, remote: str, engine_checkout: Path, tmp_path: Path) -> None:
        git(engine_checkout, "rm", "-q", "engine.yaml")
        git(engine_checkout, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "gone")
        with pytest.raises(SourceUnreachable, match="not an engine"):
            sources.read_engine(ListedEngine(remote, None), cache_root=tmp_path / "cache")

    def test_an_unreachable_remote_is_reported(self, remote: str, tmp_path: Path) -> None:
        with pytest.raises(SourceUnreachable):
            sources.read_engine(ListedEngine(f"file://{tmp_path}/nowhere", None), cache_root=tmp_path / "cache")

    def test_a_repository_without_an_identity_is_not_an_engine(self, engine_checkout: Path) -> None:
        git(engine_checkout, "rm", "-q", "engine.yaml")
        git(engine_checkout, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "gone")
        with pytest.raises(SourceUnreachable, match="not an engine"):
            sources.read_engine(ListedEngine(str(engine_checkout), None))

    def test_a_standards_repository_is_read_with_its_standard_modules(self, standards_checkout: Path) -> None:
        read = sources.read_repository(ListedEngine(str(standards_checkout), None))
        assert isinstance(read, StandardsRepository)
        (module,) = read.standard_modules
        assert [standard.cited_as for standard in module.standards] == ["guideline:release-guard", "pattern:staged-rollout"]
        with pytest.raises(SourceUnreachable, match="not an engine"):
            sources.read_engine(ListedEngine(str(standards_checkout), None))

    @pytest.mark.parametrize("repository", ["ext::sh -c touch% /tmp/x", "file:///nowhere", "http://h/a.git", "/does/not/exist"])
    def test_other_transports_and_missing_paths_are_refused(self, repository: str) -> None:
        with pytest.raises(InvalidArgument):
            sources.read_engine(ListedEngine(repository, None))

    def test_a_catalog_is_fetched_over_https_or_from_a_file_and_size_limited(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        with pytest.raises(InvalidArgument):
            sources.fetch_catalog_text("http://h/c.yaml")
        with pytest.raises(SourceUnreachable):
            sources.fetch_catalog_text(str(tmp_path / "missing.yaml"))
        big = tmp_path / "big.yaml"
        monkeypatch.setattr(sources, "CATALOG_SIZE_LIMIT", 4)
        big.write_text("12345")
        with pytest.raises(SourceUnreachable, match="larger"):
            sources.fetch_catalog_text(str(big))
        big.write_bytes(b"\xff")
        with pytest.raises(SourceUnreachable, match="UTF-8"):
            sources.fetch_catalog_text(str(big))


class TestCommandLine:
    def test_generate_fetch_find_and_read_an_engine(
        self, engine_checkout: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        listed = tmp_path / "list.yaml"
        listed.write_text(f"list_name: Trial\nengines:\n  - repository: {engine_checkout}\n")
        catalog, store = tmp_path / "catalog.yaml", ["--cache", str(tmp_path / "c.sqlite")]
        assert catalog_main(["generate", "--list", str(listed), "--out", str(catalog)]) == 0
        assert catalog_main([*store, "find", "guard"]) == 1
        assert catalog_main([*store, "fetch", str(catalog)]) == 0
        assert catalog_main([*store, "find", "release", "guard", "--check-current"]) == 0
        out = capsys.readouterr().out
        assert "standard guideline:release-guard: Guarding a release" in out
        assert "tool software-design-release-guard" in out
        assert "STALE" not in out
        assert catalog_main([*store, "find", "guard", "--stale-after-days", "-1"]) == 0
        assert "STALE (source old): engine-catalog read-engine" in capsys.readouterr().out
        assert catalog_main([*store, "read-engine", str(engine_checkout)]) == 0
        assert catalog_main([*store, "list"]) == 0
        assert "read directly" in capsys.readouterr().out
        assert catalog_main([*store, "refresh"]) == 0

    def test_generate_and_find_cover_a_standards_repository(
        self, engine_checkout: Path, standards_checkout: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        listed = tmp_path / "list.yaml"
        listed.write_text(f"list_name: Trial\nengines:\n  - repository: {engine_checkout}\n  - repository: {standards_checkout}\n")
        catalog, store = tmp_path / "catalog.yaml", ["--cache", str(tmp_path / "c.sqlite")]
        assert catalog_main(["generate", "--list", str(listed), "--out", str(catalog)]) == 0
        assert catalog_main([*store, "fetch", str(catalog)]) == 0
        assert catalog_main([*store, "find", "staged", "--check-current"]) == 0
        out = capsys.readouterr().out
        assert "standard pattern:staged-rollout: A staged rollout" in out
        assert f"from standard-module:naming-rules (standards repository {standards_checkout} at" in out
        assert "STALE" not in out
        assert catalog_main([*store, "read-engine", str(standards_checkout)]) == 0
        assert catalog_main([*store, "list"]) == 0
        assert "standard-module:naming-rules  Naming rules  (read directly" in capsys.readouterr().out

    def test_an_unreadable_engine_fails_generate_but_the_catalog_is_written(self, tmp_path: Path) -> None:
        (tmp_path / "empty").mkdir()
        git(tmp_path, "init", "-q", str(tmp_path / "empty"))
        listed = tmp_path / "list.yaml"
        listed.write_text(f"list_name: Trial\nengines:\n  - repository: {tmp_path / 'empty'}\n")
        assert catalog_main(["generate", "--list", str(listed), "--out", str(tmp_path / "c.yaml")]) == 2
        assert "unreadable:" in (tmp_path / "c.yaml").read_text()


BOUNDS = (Bound("technical-design", "Technical design and feasibility"), Bound("rollout", "Rollout and running experiments"))
BOUNDS_YAML = (
    "bounds:\n"
    "  - {bound_slug: technical-design, statement: Technical design and feasibility}\n"
    "  - {bound_slug: rollout, statement: Rollout and running experiments}\n"
)


def bounded(slug: str = "software-product", number: int = 8, kinds: tuple[str, ...] = ("use-case",)) -> EngineManifest:
    return dataclasses.replace(manifest(slug, number), produced_result_kinds=kinds, bounds=BOUNDS)


def scope(slug: str, number: int, kinds: tuple[str, ...]) -> EngineScope:
    return EngineScope(fixed_uuid(number, 4), slug, kinds, ())


class TestBounds:
    def test_the_manifest_reads_the_engines_bounds_in_order(self) -> None:
        found = engine_manifest("repo", "c" * 40, IDENTITY + BOUNDS_YAML, {}, {})
        assert found.bounds == BOUNDS
        assert found.scope == EngineScope(fixed_uuid(7, 4), "software-design", ("system-design",), BOUNDS)

    def test_an_engine_stating_none_has_none(self) -> None:
        assert engine_manifest("repo", "c" * 40, IDENTITY, {}, {}).bounds == ()

    @pytest.mark.parametrize(
        ("text", "message"),
        [
            ("bounds: []\n", "non-empty list"),
            ("bounds:\n", "non-empty list"),
            ("bounds:\n  - {bound_slug: Roll Out, statement: x}\n", "bound_slug is lowercase words"),
            ("bounds:\n  - {bound_slug: rollout}\n", "holds exactly bound_slug and statement"),
        ],
    )
    def test_malformed_bounds_are_refused(self, text: str, message: str) -> None:
        with pytest.raises(MalformedRecord, match=message):
            engine_manifest("repo", "c" * 40, IDENTITY + text, {}, {})

    def test_bounds_render_and_parse_back(self) -> None:
        catalog = Catalog("Official", NOW, (bounded(), manifest("a-engine", 1)))
        text = render_catalog(catalog)
        assert parse_catalog(text, "c") == Catalog("Official", NOW, (manifest("a-engine", 1), bounded()))
        assert text.count("bounds:") == 1  # an engine stating none is written as before, so older readers still read it

    @pytest.mark.parametrize(
        ("change", "message"),
        [
            (("bound_slug: rollout", "bound_slug: Roll Out"), "bound_slug is lowercase words"),
            (("statement: Rollout and running experiments", "statement: ''"), "statement is one line"),
        ],
    )
    def test_bounds_in_a_catalog_are_parsed_strictly(self, change: tuple[str, str], message: str) -> None:
        text = render_catalog(Catalog("Official", NOW, (bounded(),)))
        assert change[0] in text
        with pytest.raises(MalformedRecord, match=message):
            parse_catalog(text.replace(*change), "c")

    def test_explicit_empty_bounds_in_a_catalog_are_refused(self) -> None:
        text = render_catalog(Catalog("Official", NOW, (manifest("a-engine", 1),))).replace("  tools:", "  bounds: null\n  tools:")
        with pytest.raises(MalformedRecord, match="non-empty list"):
            parse_catalog(text, "c")


class TestOverlap:
    def test_engines_producing_different_kinds_do_not_overlap(self) -> None:
        assert result_kind_overlaps([scope("a", 1, ("use-case",)), scope("b", 2, ("system-design",))]) == []

    def test_two_engines_producing_one_kind_overlap(self) -> None:
        overlaps = result_kind_overlaps(
            [scope("product", 1, ("use-case", "price")), scope("design", 2, ("system-design", "use-case")), scope("c", 3, ("price",))]
        )
        assert overlaps == [ResultKindOverlap("price", ("c", "product")), ResultKindOverlap("use-case", ("design", "product"))]
        assert overlaps[1].describe() == "result kind `use-case` is produced by more than one engine: design, product"

    def test_an_engine_listed_twice_does_not_overlap_itself(self) -> None:
        assert result_kind_overlaps([scope("product", 1, ("use-case",)), scope("product", 1, ("use-case",))]) == []

    def test_engines_with_one_slug_are_still_told_apart(self) -> None:
        assert result_kind_overlaps([scope("product", 1, ("use-case",)), scope("product", 2, ("use-case",))]) == [
            ResultKindOverlap("use-case", ("product", "product"))
        ]


class TestCachedScope:
    def test_a_cached_engine_gives_its_result_kinds_and_bounds(self, tmp_path: Path) -> None:
        conn = cache.open_cache(tmp_path / "c.sqlite")
        cache.store_catalog(conn, "s", Catalog("L", NOW, (bounded(kinds=("use-case", "price")), manifest("writing", 2))), NOW)
        assert cache.latest_engine_scopes(conn) == [
            EngineScope(fixed_uuid(8, 4), "software-product", ("price", "use-case"), BOUNDS),
            EngineScope(fixed_uuid(2, 4), "writing", ("writing-result",), ()),
        ]

    def test_the_scope_comes_from_the_engines_newest_source(self, tmp_path: Path) -> None:
        conn = cache.open_cache(tmp_path / "c.sqlite")
        cache.store_catalog(conn, "s", Catalog("L", NOW, (bounded(),)), NOW)
        cache.store_direct_read(conn, dataclasses.replace(bounded(), bounds=(), produced_result_kinds=()), NOW + datetime.timedelta(days=1))
        (engine,) = cache.latest_engines(conn)
        assert cache.engine_scope(conn, engine) == EngineScope(fixed_uuid(8, 4), "software-product", (), ())

    def test_result_kind_hits_carry_the_public_kind_name(self, tmp_path: Path) -> None:
        conn = cache.open_cache(tmp_path / "c.sqlite")
        cache.store_catalog(conn, "s", Catalog("L", NOW, (bounded(),)), NOW)
        assert [(hit.provided_kind, hit.name) for hit in cache.find(conn, ["use-case"])] == [(cache.PROVIDED_RESULT_KIND, "use-case")]

    def test_bounds_are_not_offered_as_provided(self, tmp_path: Path) -> None:
        conn = cache.open_cache(tmp_path / "c.sqlite")
        cache.store_catalog(conn, "s", Catalog("L", NOW, (bounded(),)), NOW)
        assert cache.find(conn, ["rollout"]) == []


class TestGenerateRefusesOverlap:
    def test_two_engines_of_one_list_producing_one_kind_write_no_catalog(
        self, engine_checkout: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        twin = tmp_path / "twin-convergence-engine"
        twin.mkdir()
        (twin / "engine.yaml").write_text(IDENTITY.replace(fixed_uuid(7, 4), fixed_uuid(17, 4)).replace("software-design", "twin"))
        git(tmp_path, "init", "-q", "-b", "main", str(twin))
        git(twin, "add", ".")
        git(twin, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "twin")
        listed = tmp_path / "list.yaml"
        listed.write_text(f"list_name: Trial\nengines:\n  - repository: {engine_checkout}\n  - repository: {twin}\n")
        out = tmp_path / "catalog.yaml"
        assert catalog_main(["generate", "--list", str(listed), "--out", str(out)]) == 2
        assert not out.exists()
        assert "overlap: result kind `system-design` is produced by more than one engine: software-design, twin" in capsys.readouterr().err
