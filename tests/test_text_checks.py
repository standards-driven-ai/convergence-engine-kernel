"""Checks on the text of any file: prose citations, dates beside them, links, secrets and forbidden terms."""

from pathlib import Path

import pytest

from convergence_engine_kernel.lint.checks import ForbiddenTerm, RecordSummary
from convergence_engine_kernel.lint.config import ENGINE_LINT_SETTINGS
from convergence_engine_kernel.lint.runner import STRUCTURE_KEYS, RepositoryFiles, ordinary_words
from convergence_engine_kernel.lint.text_checks import (
    build_citation_index,
    build_slug_index,
    check_bare_slugs,
    check_dates_beside_references,
    check_forbidden_terms,
    check_links,
    check_prose_citations,
    check_secrets,
    check_stale_pending,
)
from convergence_engine_kernel.record_kinds import kernel_kinds
from convergence_engine_kernel.vocabularies import kernel_vocabularies
from convergence_engine_kernel.yaml_loading import C_LOADER, PURE_PYTHON_LOADER, SAFE_LOADER, load_yaml
from tests.conftest import add_configuration, check_ids, fixed_uuid, lint

RECORDS = [
    RecordSummary("d.md", "decision", "decision", "2026-11-25-a", fixed_uuid(1, 4)),
    RecordSummary("b.md", "backlog_item", "backlog", "a-gap", fixed_uuid(2, 4)),
]
INDEX = build_citation_index(["decision", "backlog", "registry"], RECORDS, retired=[("backlog", "done")], pending=[("registry", "roles")])


def cited(text: str) -> list[str]:
    return check_ids(check_prose_citations("a.md", text, INDEX))


class TestProseCitations:
    @pytest.mark.parametrize(
        "text",
        [
            "See `decision:2026-11-25-a` § Decision.",
            "See `backlog:a-gap`, `backlog:done` and `registry:roles`.",
            "Unknown kinds are not checked: `guideline:anything`.",
            "Placeholders are not citations: `decision:{slug}`, `backlog:`.",
            "```\n`decision:in-a-fence`\n```\n",
        ],
    )
    def test_resolving_and_unchecked_citations_are_clean(self, text: str) -> None:
        assert cited(text) == []

    def test_an_unknown_slug_is_found_with_its_line(self) -> None:
        findings = check_prose_citations("a.md", "fine\nSee `decision:2026-11-25-b`.\n", INDEX)
        assert [(finding.check_id, finding.path) for finding in findings] == [("REF_RESOLVES", "a.md:2")]

    def test_an_earlier_slug_names_no_record(self) -> None:
        findings = check_prose_citations("a.md", "See `decision:framework-2026-11-25-a`.", INDEX)
        assert check_ids(findings) == ["REF_RESOLVES"]

    def test_with_no_kinds_nothing_is_checked(self) -> None:
        assert check_prose_citations("a.md", "`decision:x`", build_citation_index([], RECORDS)) == []

    def test_a_pending_citation_that_now_resolves_is_found(self) -> None:
        index = build_citation_index(["backlog"], RECORDS, pending=[("backlog", "a-gap"), ("backlog", "later")])
        assert [finding.message.split("`")[1] for finding in check_stale_pending(index.pending, index, ENGINE_LINT_SETTINGS)] == [
            "backlog:a-gap"
        ]


REFERENCE_OBJECT = '{record_kind: decision, record_uuid: 00000000-0000-4000-8000-000000000001, record_title: "A"}'


class TestDatesBesideReferences:
    @pytest.mark.parametrize(
        "text",
        [
            "See `decision:2026-11-25-a` (2026-11-25).",
            "See `decision:2026-11-25-a`(read 2026-11-25).",
            "See `backlog:a-gap`, read 2026-11-25.",
            "See `backlog:a-gap` read 2026-11-25.",
            "As ruled (`decision:2026-11-25-a`, 2026-11-25).",
            "See `decision:2026-11-25-a` § Decision (2026-11-25).",
            "See `decision:2026-11-25-a` § When to revisit, read 2026-11-25.",
            "An unresolved citation is still dated: `decision:2026-11-25-missing` (2026-11-25).",
            f"Ruled in {REFERENCE_OBJECT} (2026-11-25).",
            f"Ruled in {REFERENCE_OBJECT}, read 2026-11-25.",
        ],
    )
    def test_a_date_right_after_a_citation_is_found(self, text: str) -> None:
        assert check_ids(check_dates_beside_references("a.md", f"fine\n{text}\n", INDEX)) == ["DATE_BESIDE_REFERENCE"]
        assert check_dates_beside_references("a.md", f"fine\n{text}\n", INDEX)[0].path == "a.md:2"

    @pytest.mark.parametrize(
        "text",
        [
            "The slug's own date is not beside it: `decision:2026-11-25-a`.",
            "A later sentence may date an event: `decision:2026-11-25-a` was ruled. On 2026-11-26 it changed.",
            "A range is not a citation's date: `backlog:a-gap` (2026-11-25 to 2026-11-27).",
            "An outside source keeps its read date: PyPI (https://pypi.org/x, read 2026-11-25).",
            "Unknown kinds are not citations: `guideline:anything` (2026-11-25).",
            "| `decision:2026-11-25-a` | 2026-11-25 |",
            "```\n`decision:2026-11-25-a` (2026-11-25)\n```\n",
            "A version is fine: `decision:2026-11-25-a` (v2).",
        ],
    )
    def test_other_dates_and_citations_are_clean(self, text: str) -> None:
        assert check_dates_beside_references("a.md", text, INDEX) == []

    def test_with_no_kinds_nothing_is_checked(self) -> None:
        assert check_dates_beside_references("a.md", "`decision:x` (2026-11-25)", build_citation_index([], RECORDS)) == []


class TestBareSlugs:
    SLUGS = build_slug_index(
        [*RECORDS, RecordSummary("r.md", "registry", "registry", "a-gap", fixed_uuid(3, 4))], ordinary=["draft", "2026-11-25-a-value"]
    )

    def bare(self, text: str) -> list[tuple[str, str]]:
        return [(finding.path, finding.message) for finding in check_bare_slugs("a.md", text, self.SLUGS)]

    def test_a_backticked_slug_without_its_kind_is_found_with_its_citation_form(self) -> None:
        assert self.bare("fine\nAs `2026-11-25-a` rules.\n") == [
            ("a.md:2", "`2026-11-25-a` is a record's slug without its kind; cite it as `decision:2026-11-25-a`")
        ]

    def test_a_slug_two_kinds_share_names_both_forms(self) -> None:
        assert "`backlog:a-gap` or `registry:a-gap`" in self.bare("`a-gap`")[0][1]

    @pytest.mark.parametrize(
        "text",
        [
            "Cited: `decision:2026-11-25-a`.",
            "Unquoted 2026-11-25-a in prose is not a citation.",
            "```\n`2026-11-25-a`\n```\n",
            "A path `decisions/2026-11-25-a.md` and a longer word `2026-11-25-ab`.",
            "An ordinary word `draft`, not a slug here.",
        ],
    )
    def test_citations_fences_paths_and_other_words_are_clean(self, text: str) -> None:
        assert self.bare(text) == []

    def test_a_slug_that_is_also_an_ordinary_word_is_skipped(self) -> None:
        index = build_slug_index(RECORDS, ordinary=["a-gap"])
        assert check_bare_slugs("a.md", "`a-gap`", index) == []


class TestLinks:
    def test_relative_links_resolve_from_the_file(self) -> None:
        existing = {"docs/b.md", "README.md"}
        text = "[b](b.md) [up](../README.md) [web](https://x.invalid) [anchor](#top) [b section](b.md#part)\n[gone](c.md)\n"
        findings = check_links("docs/a.md", text, existing.__contains__)
        assert [(finding.check_id, finding.path) for finding in findings] == [("LINK_RESOLVES", "docs/a.md:2")]


class TestSecrets:
    @pytest.mark.parametrize(
        "text",
        [
            "-----BEGIN OPENSSH " + "PRIVATE KEY-----",
            "key AKIA" + "ABCDEFGHIJKLMNOP",
            "ghp_" + "a" * 36,
            "xoxb-" + "1234567890-abc",
            "sk-" + "a" * 32,
        ],
    )
    def test_each_secret_shape_is_found(self, text: str) -> None:
        assert check_ids(check_secrets("a.md", f"line one\n{text}\n")) == ["SECRET_SHAPE"]
        assert check_secrets("a.md", f"line one\n{text}\n")[0].path == "a.md:2"

    def test_ordinary_text_is_clean(self) -> None:
        assert check_secrets("a.md", "a sk-short key and an AKIA mention\n") == []


class TestForbiddenTerms:
    TERMS = (ForbiddenTerm("plan-word", "the right term"),)

    def test_each_use_is_found_with_its_line(self) -> None:
        assert [finding.path for finding in check_forbidden_terms("a.md", "fine\nA Plan-Word here\n", list(self.TERMS))] == ["a.md:2"]

    def test_clean_text_has_no_findings(self) -> None:
        assert check_forbidden_terms("a.md", "a plan, a word\n", list(self.TERMS)) == []


class TestInARepository:
    def test_citations_links_and_secrets_are_checked_in_every_scanned_file(self, engine_repository: Path) -> None:
        (engine_repository / "notes").mkdir()
        (engine_repository / "notes" / "README.md").write_text("`decision:2026-11-25-missing` (2026-11-25) and [x](missing.md)\n")
        (engine_repository / "settings.yaml").write_text("token: ghp_" + "b" * 36 + "\n")
        assert sorted(check_ids(lint(engine_repository))) == ["DATE_BESIDE_REFERENCE", "LINK_RESOLVES", "REF_RESOLVES", "SECRET_SHAPE"]

    def test_exempt_directories_skip_citations_and_links_only(self, engine_repository: Path) -> None:
        add_configuration(engine_repository, "lint", {"prose_citation_exempt_dirs": ["papers"], "content_exempt_paths": ["papers"]})
        (engine_repository / "papers").mkdir()
        (engine_repository / "papers" / "old.md").write_text(
            "`decision:framework-2026-11-20-gone` (2026-11-20) [x](gone.md) sk-" + "c" * 32 + "\n"
        )
        assert check_ids(lint(engine_repository)) == ["SECRET_SHAPE"]

    def test_a_pending_citation_resolves_until_its_record_exists(self, engine_repository: Path) -> None:
        (engine_repository / "notes").mkdir()
        (engine_repository / "notes" / "README.md").write_text("`registry:pending-vocabulary`\n")
        assert check_ids(lint(engine_repository)) == ["REF_RESOLVES"]
        add_configuration(engine_repository, "lint", {"pending_citations": ["registry:pending-vocabulary", "registry:registries"]})
        assert [finding.path for finding in lint(engine_repository)] == [ENGINE_LINT_SETTINGS]

    def test_a_bare_slug_is_found_in_prose_but_not_where_it_is_a_configuration_key_or_tool(self, engine_repository: Path) -> None:
        (engine_repository / "notes").mkdir()
        (engine_repository / "notes" / "README.md").write_text("The `guidelines` index.\n")
        assert [(finding.check_id, finding.path) for finding in lint(engine_repository)] == [("BARE_SLUG", "notes/README.md:1")]
        (engine_repository / "notes" / "README.md").write_text("Run `engine-lint`; `governed_dirs` lists `guidelines/`.\n")
        assert lint(engine_repository) == []

    def test_a_record_slug_that_is_a_configuration_key_is_not_a_bare_slug(self, engine_repository: Path) -> None:
        (engine_repository / "context-recipes.yaml").write_text("guidelines: {}\n")
        (engine_repository / "notes").mkdir()
        (engine_repository / "notes" / "README.md").write_text("The `guidelines` key.\n")
        assert "BARE_SLUG" not in check_ids(lint(engine_repository))

    def test_only_the_lint_and_review_settings_keys_are_ordinary_words(self, engine_repository: Path) -> None:
        (engine_repository / "notes").mkdir()
        (engine_repository / "notes" / "README.md").write_text("The `guidelines` key.\n")
        add_configuration(engine_repository, "stop-guard", {"guidelines": True})
        assert "BARE_SLUG" in check_ids(lint(engine_repository)), "a key of another section is still a bare slug"
        add_configuration(engine_repository, "review", {"guidelines": True})
        assert "BARE_SLUG" not in check_ids(lint(engine_repository))

    def test_the_kernels_keys_of_other_sections_are_not_ordinary_words(self, engine_repository: Path) -> None:
        words = ordinary_words(RepositoryFiles(engine_repository, frozenset()), kernel_kinds(), kernel_vocabularies(kernel_kinds()))
        assert "default_mode" in words and "governed_dirs" in words
        assert "battery_costs" not in words, "a measurement key is no lint or review key"

    def test_a_record_slug_that_is_a_skill_name_is_not_a_bare_slug(self, engine_repository: Path) -> None:
        (engine_repository / "notes").mkdir(exist_ok=True)
        (engine_repository / "notes" / "README.md").write_text("Run the `guidelines` skill.\n")
        assert "BARE_SLUG" in check_ids(lint(engine_repository))
        (engine_repository / ".agent-definitions" / "skills").mkdir(parents=True, exist_ok=True)
        (engine_repository / ".agent-definitions" / "skills" / "guidelines.md").write_text("---\nname: guidelines\n---\n")
        assert "BARE_SLUG" not in check_ids(lint(engine_repository))

    def test_a_record_slug_that_is_a_key_inside_a_structured_field_is_not_a_bare_slug(self) -> None:
        assert {"capabilities", "effect", "within", "concerns"} <= STRUCTURE_KEYS


class TestYamlLoading:
    def test_the_c_loader_is_used_when_present(self) -> None:
        assert SAFE_LOADER is (C_LOADER or PURE_PYTHON_LOADER)

    @pytest.mark.parametrize("loader", [PURE_PYTHON_LOADER, *([C_LOADER] if C_LOADER else [])])
    def test_both_loaders_read_the_same_values(self, loader: object) -> None:
        assert load_yaml("a: 2026-11-25\nb: [1, two]\n", loader) == load_yaml("a: 2026-11-25\nb: [1, two]\n", PURE_PYTHON_LOADER)

    def test_only_safe_loaders_are_accepted(self) -> None:
        import yaml

        with pytest.raises(ValueError, match="safe loaders"):
            load_yaml("a: 1", yaml.UnsafeLoader)

    def test_a_safe_loader_refuses_python_objects(self) -> None:
        import yaml

        with pytest.raises(yaml.YAMLError):
            load_yaml("!!python/object/apply:os.system ['true']")
