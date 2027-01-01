"""What a repository selects and what the lock records: parsing, rendering and comparing."""

from typing import Any

import pytest

from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.modules.selection import (
    Lock,
    LockedModule,
    is_allowed_url,
    is_module_rev,
    is_rev,
    lock_staleness,
    parse_lock,
    parse_selection,
    render_lock,
    render_selection,
    selection_digest,
    selection_problems,
)
from convergence_engine_kernel.yaml_loading import load_yaml

USE_CASE_UUID = "fe79bf28-0019-49a1-aeef-c8c23ff08628"
URL = "https://github.com/standards-driven-ai/convergence-engine-standards.git"
COMMIT = "0123456789abcdef0123456789abcdef01234567"


def a_selection(**module_changes: Any) -> dict[str, Any]:
    module = {
        "module_slug": "use-case",
        "module_uuid": USE_CASE_UUID,
        "source_slug": "standards",
        "rev": "use-case-v0.1.0",
    }
    module.update(module_changes)
    return {"sources": [{"source_slug": "standards", "url": URL}], "modules": [module]}


def a_lock_entry(**changes: Any) -> LockedModule:
    values: dict[str, Any] = {
        "module_slug": "use-case",
        "module_uuid": USE_CASE_UUID,
        "source_slug": "standards",
        "url": URL,
        "rev": "use-case-v0.1.0",
        "commit": COMMIT,
        "path": "standard-modules/result-kind/use-case",
        "tree": "89abcdef0123456789abcdef0123456789abcdef",
        "content_sha256": "0" * 64,
    }
    values.update(changes)
    return LockedModule(**values)


class TestSelection:
    def test_parses_and_renders_back(self) -> None:
        selection = parse_selection(a_selection())
        assert selection.modules[0].reference.module_slug == "use-case"
        assert selection.source("standards").url == URL
        assert parse_selection(load_yaml(render_selection(selection))) == selection

    @pytest.mark.parametrize(
        "url",
        [URL, "https://github.com/standards-driven-ai/x.git", "git@github.com:standards-driven-ai/x.git", "file:///tmp/standards"],
    )
    def test_allowed_urls(self, url: str) -> None:
        assert is_allowed_url(url)

    @pytest.mark.parametrize(
        "url",
        ["ext::sh -c touch% /tmp/pwned", "http://example.com/x.git", "-oProxyCommand=x", "/tmp/standards", "file://relative", ""],
    )
    def test_refused_urls(self, url: str) -> None:
        assert not is_allowed_url(url)
        raw = a_selection()
        raw["sources"][0]["url"] = url
        assert any("url must be" in problem for problem in selection_problems(raw))

    @pytest.mark.parametrize("rev", ["use-case-v0.1.0", "v1", COMMIT, "release/0.1.0"])
    def test_revs(self, rev: str) -> None:
        assert is_rev(rev)

    @pytest.mark.parametrize("rev", ["--upload-pack=x", "a..b", "v1.lock", "v1/", "", "-v1", "v 1"])
    def test_refused_revs(self, rev: str) -> None:
        assert not is_rev(rev)
        assert any("rev is" in problem for problem in selection_problems(a_selection(rev=rev)))

    @pytest.mark.parametrize("rev", ["use-case-v0.1.0", "use-case-v10.2.3", COMMIT])
    def test_a_module_is_pinned_by_its_own_release_tag_or_a_commit(self, rev: str) -> None:
        assert is_module_rev("use-case", rev)
        assert selection_problems(a_selection(rev=rev)) == []

    @pytest.mark.parametrize("rev", ["v1", "naming-rules-v0.1.0", "use-case-0.1", "release/0.1.0", COMMIT[:12]])
    def test_another_modules_tag_or_any_other_tag_never_pins_it(self, rev: str) -> None:
        assert not is_module_rev("use-case", rev)
        assert any(
            "rev is a full commit or the standard module's own release tag" in problem
            for problem in selection_problems(a_selection(rev=rev))
        )

    def test_a_version_number_is_never_in_the_selection(self) -> None:
        assert any("holds exactly" in problem for problem in selection_problems(a_selection(module_version="0.1.0")))
        assert parse_selection(a_selection()).modules[0].version == "0.1.0"
        assert parse_selection(a_selection(rev=COMMIT)).modules[0].version is None

    @pytest.mark.parametrize(
        ("changes", "fragment"),
        [
            ({"module_slug": "Use Case"}, "module_slug"),
            ({"module_uuid": "fe79bf28"}, "module_uuid"),
            ({"source_slug": "elsewhere"}, "source_slug names none"),
        ],
    )
    def test_malformed_module(self, changes: dict[str, Any], fragment: str) -> None:
        assert any(fragment in problem for problem in selection_problems(a_selection(**changes)))

    def test_exact_keys(self) -> None:
        raw = a_selection()
        raw["modules"][0]["path"] = "standard-modules/use-case"
        assert any("holds exactly" in problem for problem in selection_problems(raw))
        assert any("holds modules, sources" in problem for problem in selection_problems({"modules": []}))

    def test_a_module_selected_once(self) -> None:
        raw = a_selection()
        raw["modules"].append(dict(raw["modules"][0]))
        found = selection_problems(raw)
        assert any("more than once (module_uuid" in problem for problem in found)
        assert any("more than once (module_slug" in problem for problem in found)

    def test_a_source_named_once(self) -> None:
        raw = a_selection()
        raw["sources"].append(dict(raw["sources"][0]))
        assert "sources names each source_slug once" in selection_problems(raw)

    def test_a_format_integer_from_an_older_shape_is_refused_naming_the_migrate_command(self) -> None:
        raw = a_selection()
        raw["selection_version"] = 1
        [problem] = selection_problems(raw)
        assert "uv run --frozen engine-migrate" in problem

    def test_parse_raises_naming_the_problems(self) -> None:
        with pytest.raises(MalformedDocument, match="rev is a full commit"):
            parse_selection(a_selection(rev="a..b"))


DIGEST = "a" * 64


def a_lock(*entries: LockedModule, digest: str = DIGEST) -> Lock:
    return Lock(selection_sha256=digest, modules=entries)


class TestLock:
    def test_renders_and_parses_back(self) -> None:
        lock = a_lock(a_lock_entry())
        rendered = render_lock(lock)
        assert rendered.startswith("# Every standard module in force")
        assert parse_lock(load_yaml(rendered)) == lock

    def test_renders_in_slug_order(self) -> None:
        later = a_lock_entry(module_slug="z-module", module_uuid="9cc429e9-882f-4792-b73c-06b4232fbf3f", rev="z-module-v0.1.0")
        parsed = parse_lock(load_yaml(render_lock(a_lock(later, a_lock_entry()))))
        assert [entry.module_slug for entry in parsed.modules] == ["use-case", "z-module"]

    @pytest.mark.parametrize(
        ("key", "value"),
        [("commit", "abc123"), ("tree", "z" * 40), ("content_sha256", "0" * 63), ("path", "../use-case"), ("url", "ext::x")],
    )
    def test_malformed_entry(self, key: str, value: str) -> None:
        raw = load_yaml(render_lock(a_lock(a_lock_entry())))
        raw["modules"][0][key] = value
        with pytest.raises(MalformedDocument, match=f"{key} is malformed"):
            parse_lock(raw)

    def test_malformed_shape(self) -> None:
        with pytest.raises(MalformedDocument, match="engine-migrate"):
            parse_lock({"lock_version": 3, "selection_sha256": DIGEST, "bundles": [], "modules": []})
        with pytest.raises(MalformedDocument, match="holds selection_sha256, bundles, facet instances and standard modules"):
            parse_lock({"selection_sha256": DIGEST, "modules": []})
        with pytest.raises(MalformedDocument, match="selection_sha256 is malformed"):
            parse_lock({"selection_sha256": "abc", "bundles": [], "facet_instances": [], "modules": []})
        with pytest.raises(MalformedDocument, match="bundles, facet instances and standard modules are lists"):
            parse_lock({"selection_sha256": DIGEST, "bundles": [], "facet_instances": [], "modules": {}})

    def test_an_entry_says_which_module_required_it(self) -> None:
        required = a_lock_entry(module_slug="layered-functions", rev="layered-functions-v0.1.0", required_by=USE_CASE_UUID)
        parsed = parse_lock(load_yaml(render_lock(a_lock(a_lock_entry(), required))))
        assert parsed.modules[0].required_by == USE_CASE_UUID
        assert not parsed.modules[0].is_selected and parsed.modules[1].is_selected

    @pytest.mark.parametrize(
        ("changes", "key"),
        [
            ({"required_by": "x"}, "required_by"),
            ({"from_bundle": USE_CASE_UUID, "required_by": USE_CASE_UUID}, "from_bundle and required_by"),
            ({"rev": "v1"}, "rev"),
        ],
    )
    def test_malformed_requirement_entry(self, changes: dict[str, Any], key: str) -> None:
        raw = load_yaml(render_lock(a_lock(a_lock_entry())))
        raw["modules"][0].update(changes)
        with pytest.raises(MalformedDocument, match=f"{key} is malformed"):
            parse_lock(raw)

    def test_a_required_module_is_not_stale_for_being_unselected(self) -> None:
        required = a_lock_entry(
            module_slug="layered-functions",
            module_uuid="9cc429e9-882f-4792-b73c-06b4232fbf3f",
            rev="layered-functions-v0.1.0",
            required_by=USE_CASE_UUID,
        )
        assert lock_staleness(parse_selection(a_selection()), a_lock(a_lock_entry(), required), DIGEST) == []

    def test_matches_its_selection(self) -> None:
        assert lock_staleness(parse_selection(a_selection()), a_lock(a_lock_entry()), DIGEST) == []

    def test_a_selection_changed_since_the_lock(self) -> None:
        assert lock_staleness(parse_selection(a_selection()), a_lock(a_lock_entry()), "b" * 64) == [
            "a selection changed since the lock was written"
        ]

    def test_selected_but_not_locked(self) -> None:
        assert lock_staleness(parse_selection(a_selection()), a_lock(), DIGEST) == ["use-case is selected but not locked"]

    def test_locked_but_no_longer_selected(self) -> None:
        selection = parse_selection({**a_selection(), "modules": []})
        assert lock_staleness(selection, a_lock(a_lock_entry()), DIGEST) == ["use-case is locked but no longer selected"]

    def test_a_project_lock_also_holds_the_root_modules_in_force(self) -> None:
        selection = parse_selection({**a_selection(), "modules": []}, is_project=True)
        assert lock_staleness(selection, a_lock(a_lock_entry()), DIGEST, is_project=True) == []

    @pytest.mark.parametrize(
        "changes",
        [{"rev": "use-case-v0.2.0"}, {"rev": COMMIT}, {"module_slug": "use-cases", "rev": "use-cases-v0.1.0"}],
    )
    def test_selection_changed_since_the_lock(self, changes: dict[str, Any]) -> None:
        stale = lock_staleness(parse_selection(a_selection(**changes)), a_lock(a_lock_entry()), DIGEST)
        assert len(stale) == 1
        assert "different slug, source or rev" in stale[0]

    def test_source_url_changed_since_the_lock(self) -> None:
        raw = a_selection()
        moved_url = "https://github.com/another-group/convergence-engine-standards.git"
        assert moved_url != URL
        raw["sources"][0]["url"] = moved_url
        assert len(lock_staleness(parse_selection(raw), a_lock(a_lock_entry()), DIGEST)) == 1


class TestSelectionDigest:
    def test_differs_by_content_and_by_where_a_text_ends(self) -> None:
        assert selection_digest("a") != selection_digest("b")
        assert selection_digest("ab", "c") != selection_digest("a", "bc")
        assert selection_digest("a") == selection_digest("a")


class TestProjectSelection:
    def test_a_project_may_leave_root_modules_out(self) -> None:
        raw = {**a_selection(), "without": [{"module_uuid": USE_CASE_UUID, "module_slug": "use-case"}]}
        selection = parse_selection(raw, is_project=True)
        assert [entry.module_slug for entry in selection.without] == ["use-case"]
        assert parse_selection(load_yaml(render_selection(selection)), is_project=True) == selection

    def test_the_root_may_leave_out_a_bundle_member(self) -> None:
        raw = {**a_selection(), "without": [{"module_uuid": USE_CASE_UUID, "module_slug": "use-case"}]}
        assert selection_problems(raw) == []

    @pytest.mark.parametrize(
        ("without", "expected"),
        [
            ({}, "without is a list"),
            ([{"module_slug": "use-case"}], "without entry 1 names a standard module"),
            ([{"module_uuid": USE_CASE_UUID, "module_slug": "use-case"}] * 2, "without names each standard module once"),
        ],
    )
    def test_malformed_without(self, without: Any, expected: str) -> None:
        problems = selection_problems({**a_selection(), "without": without}, is_project=True)
        assert any(expected in problem for problem in problems)

    def test_without_is_left_out_when_empty(self) -> None:
        assert "without" not in render_selection(parse_selection(a_selection(), is_project=True))
