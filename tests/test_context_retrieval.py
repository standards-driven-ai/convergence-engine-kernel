"""engine-context-retrieval over a small git repository whose answers are known."""

import json
import re
import sqlite3
import subprocess
import threading
from pathlib import Path
from typing import cast

import pytest

from convergence_engine_kernel.context_retrieval import bundles, cli, relations, store, text_budget
from convergence_engine_kernel.context_retrieval.answers import Answer
from convergence_engine_kernel.context_retrieval.catalog import catalog_from_declarations
from convergence_engine_kernel.context_retrieval.considerations import consideration_folder, considerations
from convergence_engine_kernel.context_retrieval.extraction import extract, is_literal_needle, literal_tokens
from convergence_engine_kernel.context_retrieval.index import INDEXED_COMMIT, declarations_in_force, former_id, open_current_index
from convergence_engine_kernel.context_retrieval.review_context import ChangedPath, reviewer_context_lines
from convergence_engine_kernel.context_retrieval.stems import inflections, query_words, stem_variants
from convergence_engine_kernel.declarations import check_declaration
from convergence_engine_kernel.document_kinds import DECLARATION_FILE
from convergence_engine_kernel.kernel_data import kernel_data_root
from convergence_engine_kernel.yaml_loading import load_yaml
from tests.conftest import fixed_uuid

A_UUID = "11111111-1111-4111-8111-111111111111"
B_UUID = "22222222-2222-4222-8222-222222222222"
C_UUID = "33333333-3333-4333-8333-333333333333"
D_UUID = "44444444-4444-4444-8444-444444444444"
G_UUID = "55555555-5555-4555-8555-555555555555"
R_UUID = "66666666-6666-4666-8666-666666666666"
P_UUID = "88888888-8888-4888-8888-888888888888"

RULE_KIND = """kinds:
  - name: rule
    cited_as: rule
    document_schema_version: 1
    identity_class: standing
    is_record: false
    record_reason: A living standard that is kept current, not an account written at the time.
    shape: living
    storage: markdown
    repository: engine
    homes: ["rules/{slug}.md"]
    slug_form: words
    template: templates/rule.template.md
    fields:
      rule_uuid: {type: uuid, required: true}
      rule_slug: {type: slug, required: true}
      title: {type: text, required: true}
      standing: {type: vocabulary, vocabulary: standings, required: true}
      governed_by: {type: references}
      enforced_by: {type: references}
      source_paths: {type: paths}
    sections: ["Rule"]
    signed_by: null
    governed_by:
      - "decision:2026-01-01-alpha"
      - "docs/contract.md § Rules"
"""


def decision(slug: str, document_uuid: str, title: str, relations_yaml: str = "", body: str = "") -> str:
    return (
        f'---\ndecision_uuid: {document_uuid}\ndecision_slug: {slug}\ntitle: "{title}"\ndocument_schema_version: 4\nscope: {{scope_kind: repository-wide}}\ndecided_on: 2026-01-01\n'  # noqa: E501
        f"concerns: [efficiency]\nratified: {{member_uuid: {A_UUID}}}\n{relations_yaml}---\n\n"
        f"# {title}\n\n## Decision\n\n{body}\n\n## Rationale\n\nBecause.\n"
    )


def reference(kind: str, document_uuid: str, title: str, section: str | None = None) -> str:
    return (
        f'  - {{document_kind: {kind}, document_uuid: {document_uuid}, document_title: "{title}"'
        + (f", section: {section}" if section else "")
        + "}\n"
    )


FILES = {
    "document-kinds.yaml": RULE_KIND,
    "decisions/2026/01/2026-01-01-alpha.md": decision("2026-01-01-alpha", A_UUID, "Alpha", body="Checked by `guardrail:checks-alpha`."),
    "decisions/2026/02/2026-02-01-beta.md": decision(
        "2026-02-01-beta", B_UUID, "Beta", "revises:\n" + reference("decision", A_UUID, "Alpha", "Decision")
    ),
    "decisions/2026/03/2026-03-01-gamma.md": decision(
        "2026-03-01-gamma", C_UUID, "Gamma", "supersedes:\n" + reference("decision", B_UUID, "Beta")
    ),
    "decisions/2026/04/2026-04-01-delta.md": decision("2026-04-01-delta", D_UUID, "Delta", body="Applies `rule:keep-it-short` § Rule."),
    "guardrails/checks-alpha.md": (
        f"---\nguardrail_uuid: {G_UUID}\nguardrail_slug: checks-alpha\ntitle: Checks Alpha\ndocument_schema_version: 1\nstanding: active\n---\n\n# Checks Alpha\n"  # noqa: E501
    ),
    "rules/keep-it-short.md": (
        f"---\nrule_uuid: {R_UUID}\nrule_slug: keep-it-short\ntitle: Keep every answer short\ndocument_schema_version: 1\nstanding: active\ngoverned_by:\n"  # noqa: E501
        + reference("decision", B_UUID, "Beta", "Decision")
        + "enforced_by:\n"
        + reference("guardrail", G_UUID, "Checks Alpha")
        + "source_paths: [src/tool.py]\n---\n\n# Keep every answer short\n\n## Rule\n\nAs `decision:2026-01-01-alpha` § Rationale says. "
        "See `docs/missing.md` and `decision:2026-09-09-nowhere`.\n"
    ),
    "docs/contract.md": "# Contract\n\n## Rules\n\nRules are short.\n\n## Other\n\nNothing.\n",
    "artifact-types/registry.md": "# Kinds\n\n## Rule\n\nA rule.\n\n## Decision\n\nA decision.\n",
    "templates/documents/rule.template.md": "---\nrule_uuid: $uuid\n---\n\n# $title\n",
    "src/tool.py": f'RULE = "rule:keep-it-short"\nOWNER = "{R_UUID}"\n',
    "notes/plain.txt": "see rules/keep-it-short.md and rule:keep-it-shorter; keep every answer short, always.\n",
    "docs/plans/working-papers/caching/joint.md": "# Caching joint\n\nThe cache eviction policy.\n",
    "docs/plans/working-papers/caching/results/r1.md": "# Result one\n\nNumbers.\n",
    "docs/plans/working-papers/caching-2/joint.md": "# Caching second pass\n\nRevisits eviction.\n",
    "README.md": "# Readme\n\nSee `rules/keep-it-short.md`.\n",
    "image.png": "not really an image",
}


def git(root: Path, *arguments: str) -> str:
    completed = subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, text=True, check=True)
    return completed.stdout


def write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def commit(root: Path, message: str = "change") -> None:
    git(root, "add", "-A")
    git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", message)


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    for relative, text in FILES.items():
        write(tmp_path, relative, text)
    commit(tmp_path, "start")
    return tmp_path


def reader_for(root: Path) -> tuple[relations.Reader, sqlite3.Connection]:
    index = open_current_index(root)
    return relations.Reader(index.conn, index.catalog), index.conn


def subject(reader: relations.Reader, reference_text: str) -> store.Document:
    return relations.require_subject(reader, reference_text)


def tiers(answer: Answer) -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for member in answer.members:
        found.setdefault(member.tier, set()).add(member.path + (f" § {member.section}" if member.section else ""))
    return found


# ---------- governs ----------


def test_governs_states_typed_and_declared_governance_and_follows_later_documents(repository: Path) -> None:
    reader, conn = reader_for(repository)
    answer = relations.governs(reader, subject(reader, "rule:keep-it-short"))
    found = tiers(answer)
    assert found[relations.STATED] == {
        "decisions/2026/02/2026-02-01-beta.md",  # governed_by § Decision, and whole as a later record of alpha
        "guardrails/checks-alpha.md",  # enforced_by
        "decisions/2026/01/2026-01-01-alpha.md",  # declared for every rule
        "docs/contract.md § Rules",  # declared for every rule, one section
        "decisions/2026/03/2026-03-01-gamma.md",  # supersedes beta: a later record of a governor
    }
    assert found[relations.BY_KIND] == {"document-kinds.yaml", "artifact-types/registry.md § Rule", "templates/documents/rule.template.md"}
    assert found[relations.NAMES_IT] == {"decisions/2026/04/2026-04-01-delta.md"}
    assert any("Unresolved document citations in the subject: 1 (decision:2026-09-09-nowhere)" in line for line in answer.coverage)
    conn.close()


def test_a_checklist_that_cites_a_document_governs_it_and_a_backlog_item_does_not(repository: Path) -> None:
    write(
        repository,
        "checklists/rule-intake.md",
        f"---\nchecklist_uuid: {fixed_uuid(903, 4)}\nchecklist_slug: rule-intake\ntitle: Rule Intake\ndocument_schema_version: 1\n"
        "scope: {scope_kind: repository-wide}\nstanding: active\n---\n\n"
        "# Rule Intake\n\n## Items\n\n1. Does it follow `rule:keep-it-short`?\n",
    )
    write(
        repository,
        "backlog/shorter-rules.md",
        f"---\nbacklog_item_uuid: {fixed_uuid(904, 4)}\nbacklog_item_slug: shorter-rules\n"
        "title: Shorter rules\ndocument_schema_version: 1\n"
        "---\n\n# Shorter rules\n\n## What\n\nRevisit `rule:keep-it-short`.\n",
    )
    reader, conn = reader_for(repository)
    found = tiers(relations.governs(reader, subject(reader, "rule:keep-it-short")))
    assert "checklists/rule-intake.md" in found[relations.NAMES_IT]
    assert "backlog/shorter-rules.md" not in found[relations.NAMES_IT]
    conn.close()


def test_a_section_hint_resolves_to_the_longest_heading_it_starts_with(repository: Path) -> None:
    reader, conn = reader_for(repository)
    alpha = subject(reader, "decision:2026-01-01-alpha")
    assert relations.resolved_section(reader, alpha, "Rationale says") == "Rationale"
    assert relations.resolved_section(reader, alpha, "Rationales") is None
    assert relations.resolved_section(reader, alpha, None) is None
    conn.close()


def test_governs_of_a_file_with_no_relations_says_so(repository: Path) -> None:
    reader, conn = reader_for(repository)
    answer = relations.governs(reader, subject(reader, "notes/plain.txt"))
    assert answer.members == []
    assert relations.STATED in answer.empty_tiers_shown
    conn.close()


def test_later_documents_follow_the_chain_to_the_end(repository: Path) -> None:
    reader, conn = reader_for(repository)
    later = relations.later_documents(reader, subject(reader, "decision:2026-01-01-alpha"))
    assert [(d.document_id, why) for d, why in later] == [
        ("decision:2026-02-01-beta", "revises decision:2026-01-01-alpha"),
        ("decision:2026-03-01-gamma", "supersedes decision:2026-02-01-beta"),
    ]
    conn.close()


def test_sealed_records_carry_their_computed_standing(repository: Path) -> None:
    reader, conn = reader_for(repository)
    assert reader.standing(subject(reader, "decision:2026-02-01-beta")).startswith("superseded by decision:2026-03-01-gamma")
    assert reader.standing(subject(reader, "decision:2026-03-01-gamma")) == "active"
    assert reader.standing(subject(reader, "rule:keep-it-short")) == "active"
    conn.close()


# ---------- cited-by: what grep -F finds, by construction ----------


def grep_files(root: Path, needle: str) -> set[str]:
    listed = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    found = set()
    for relative in filter(None, listed):
        try:
            if needle in (root / relative).read_text(encoding="utf-8"):
                found.add(relative)
        except UnicodeDecodeError:
            continue
    return found


def test_cited_by_holds_everything_grep_finds_for_the_id_uuid_and_path(repository: Path) -> None:
    reader, conn = reader_for(repository)
    document = subject(reader, "rule:keep-it-short")
    answer = relations.cited_by(reader, document)
    expected = set().union(*(grep_files(repository, n) for n in ("rule:keep-it-short", R_UUID, "rules/keep-it-short.md"))) - {document.path}
    assert expected <= set(answer.paths)
    assert "notes/plain.txt" in expected  # `rule:keep-it-shorter` holds the ID as a substring, so grep finds it
    assert {"src/tool.py", "decisions/2026/04/2026-04-01-delta.md", "README.md"} <= set(answer.paths)
    conn.close()


def test_cited_by_finds_the_title_as_a_phrase(repository: Path) -> None:
    reader, conn = reader_for(repository)
    answer = relations.cited_by(reader, subject(reader, "rule:keep-it-short"))
    assert any("holds the title" in m.why for m in answer.members if m.path == "notes/plain.txt")
    conn.close()


def test_cited_by_an_id_no_file_declares_lists_its_unresolved_citations(repository: Path) -> None:
    reader, conn = reader_for(repository)
    answer = relations.cited_by_id(reader, "decision:2026-09-09-nowhere")
    assert answer.paths == ["rules/keep-it-short.md"]
    conn.close()


def test_literal_needles_are_exact_only_with_a_mark() -> None:
    assert is_literal_needle("rule:keep-it-short")
    assert is_literal_needle("docs/contract.md")
    assert not is_literal_needle("plainword")
    assert not is_literal_needle("two words")
    assert literal_tokens("a `rule:x` and docs/a.md, plain") == {"rule:x", "docs/a.md,"} - {"docs/a.md,"} | {"docs/a.md"}


# ---------- reach and trace ----------


def test_reach_lists_what_the_subject_governs_by_kind_declaration(repository: Path) -> None:
    reader, conn = reader_for(repository)
    answer = relations.reach(reader, subject(reader, "docs/contract.md"))
    assert ("rules/keep-it-short.md", "governs") in {(m.path, m.tier) for m in answer.members}
    conn.close()


def test_reach_holds_later_documents_checks_and_citing_files(repository: Path) -> None:
    reader, conn = reader_for(repository)
    found = tiers(relations.reach(reader, subject(reader, "decision:2026-02-01-beta")))
    assert found["later record"] == {"decisions/2026/03/2026-03-01-gamma.md"}
    assert "rules/keep-it-short.md" in found["governs"]
    found = tiers(relations.reach(reader, subject(reader, "guardrail:checks-alpha")))
    assert "rules/keep-it-short.md" in found["governs"]  # its enforced_by names the guardrail
    conn.close()


def test_trace_needs_a_stopping_rule(repository: Path) -> None:
    reader, conn = reader_for(repository)
    with pytest.raises(relations.StoppingRuleMissing):
        relations.trace(reader, subject(reader, "rule:keep-it-short"), None, ())
    conn.close()


def test_trace_stops_at_the_depth_and_stays_within(repository: Path) -> None:
    reader, conn = reader_for(repository)
    rule = subject(reader, "rule:keep-it-short")
    one = relations.trace(reader, rule, 1, ())
    assert set(one.paths) == {
        "decisions/2026/02/2026-02-01-beta.md",
        "guardrails/checks-alpha.md",
        "src/tool.py",
        "decisions/2026/01/2026-01-01-alpha.md",
    }
    two = relations.trace(reader, rule, 2, ())
    assert "decisions/2026/01/2026-01-01-alpha.md" in two.paths  # beta revises alpha
    within = relations.trace(reader, rule, None, ("decisions/*",))
    assert all(path.startswith("decisions/") for path in within.paths)
    assert any("outside --within" in line for line in within.coverage)
    conn.close()


def test_trace_follows_only_the_named_fields_to_their_end(repository: Path) -> None:
    reader, conn = reader_for(repository)
    rule = subject(reader, "rule:keep-it-short")
    governed = relations.trace(reader, rule, None, (), follow=("governed_by",))
    assert governed.paths == ["decisions/2026/02/2026-02-01-beta.md"]  # not its enforced_by, its paths or its prose
    assert any("following only governed_by" in line for line in governed.coverage)
    chained = relations.trace(reader, rule, None, (), follow=("governed_by", "revises"))
    assert set(chained.paths) == {"decisions/2026/02/2026-02-01-beta.md", "decisions/2026/01/2026-01-01-alpha.md"}
    enforced = relations.trace(reader, rule, None, (), follow=("enforced_by",))
    assert enforced.paths == ["guardrails/checks-alpha.md"]
    shallow = relations.trace(reader, rule, 1, (), follow=("governed_by", "revises"))
    assert shallow.paths == ["decisions/2026/02/2026-02-01-beta.md"]  # the depth still stops it
    conn.close()


def test_trace_follows_a_paths_field(repository: Path) -> None:
    reader, conn = reader_for(repository)
    answer = relations.trace(reader, subject(reader, "rule:keep-it-short"), None, (), follow=("source_paths",))
    assert answer.paths == ["src/tool.py"]
    conn.close()


def test_every_field_the_index_reads_as_a_link_can_be_followed(repository: Path) -> None:
    reader, conn = reader_for(repository)
    links = reader.catalog.followable_fields
    assert {"governed_by", "enforced_by", "source_paths", "extends_procedure_slug", "procedure_slug"} <= links
    # a document's own slug, a slug field that names no kind (a tension's posture) and plain fields are not links
    assert not {"title", "rule_slug", "decision_slug", "posture_slug", "standing"} & links
    conn.close()


def test_a_single_path_field_is_read_as_a_link_like_a_paths_field() -> None:
    reader, conn = reader_for(kernel_data_root())
    waiver = next(kind for kind in reader.catalog.kinds if kind.name == "waiver")
    assert "applies_to_path" in waiver.path_fields
    assert "applies_to_path" in reader.catalog.followable_fields
    # a hash beside it is a typed value, never a link
    assert "content_sha256" not in waiver.path_fields
    conn.close()


def test_a_guidelines_governing_decisions_are_followed_by_their_field() -> None:
    reader, conn = reader_for(kernel_data_root())
    assert "governed_by" in reader.catalog.followable_fields
    guideline = subject(reader, "guideline:finding-context")
    answer = relations.trace(reader, guideline, 1, (), follow=("governed_by",))
    # The kind's own governed_by Decisions are never repeated in the document's field.
    assert set(answer.paths) == {
        "decisions/2026/12/2026-12-06-the-context-tool-answers-document-questions-whole.md",
        "decisions/2026/12/2026-12-15-the-context-tool-shows-what-changed-in-a-living-document-since-it-was-cited.md",
        "decisions/2026/12/2026-12-22-the-context-tool-follows-files-to-their-changes-and-answers-many-subjects-at-once.md",
        "decisions/2026/12/2026-12-28-a-change-shows-the-sections-it-altered-and-a-new-decision-names-them.md",
        "decisions/2026/12/2026-12-29-a-migration-makes-a-version-and-the-tools-show-a-changes-diff-and-a-parts-ratified-text.md",
        "decisions/2026/12/2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap.md",
        "decisions/2027/01/2027-01-01-merge-commits-count-toward-no-change.md",
    }
    conn.close()


def test_trace_refuses_a_field_no_kind_declares_as_a_link(repository: Path) -> None:
    reader, conn = reader_for(repository)
    rule = subject(reader, "rule:keep-it-short")
    with pytest.raises(relations.UnknownLinkField, match="serves_screens"):
        relations.trace(reader, rule, None, (), follow=("governed_by", "serves_screens"))
    with pytest.raises(relations.UnknownLinkField, match="title"):
        relations.trace(reader, rule, None, (), follow=("title",))  # declared, but not a link
    conn.close()


def test_trace_lists_index_files_without_following_them(repository: Path) -> None:
    reader, conn = reader_for(repository)
    readme = subject(reader, "README.md")
    answer = relations.trace(reader, readme, 2, ())
    assert "rules/keep-it-short.md" in answer.paths
    conn.close()


# ---------- topic and find ----------


def test_topic_spreads_from_seeds_through_links_and_considerations(repository: Path) -> None:
    reader, conn = reader_for(repository)
    found = relations.topic(reader, "eviction policy")
    by_tier = tiers(found.answer)
    assert "docs/plans/working-papers/caching/joint.md" in by_tier["lexical"]
    assert "docs/plans/working-papers/caching-2/joint.md" in by_tier["lexical"] | by_tier.get("consideration", set())
    assert any("subfolders" in line for line in found.answer.coverage)  # results/r1.md is counted, not hidden
    assert found.answer.coverage[0].startswith("A candidate set for a topic, not a complete answer")
    deeper = relations.topic(reader, "eviction policy", deeper_siblings=True)
    assert "docs/plans/working-papers/caching/results/r1.md" in deeper.answer.paths
    conn.close()


def test_topic_adds_inflections_as_a_last_tier(repository: Path) -> None:
    reader, conn = reader_for(repository)
    found = relations.topic(reader, "revisit")
    assert "docs/plans/working-papers/caching-2/joint.md" in tiers(found.answer)["stems"]
    conn.close()


def test_topic_never_hides_ranks_below_its_depth(repository: Path) -> None:
    reader, conn = reader_for(repository)
    found = relations.topic(reader, "decision", depth=1)
    assert any("not listed: add --depth" in line for line in found.answer.coverage)
    conn.close()


def test_find_counts_every_match(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["--root", str(repository), "find", "decision"]) == 0
    assert "file(s) hold a search word" in capsys.readouterr().out


# ---------- the refresh ----------


def test_refresh_reads_only_what_changed(repository: Path) -> None:
    first = open_current_index(repository)
    assert first.report.full_comparison and first.report.reindexed > 10
    first.conn.close()
    again = open_current_index(repository)
    assert (again.report.reindexed, again.report.removed, again.report.full_comparison) == (0, 0, False)
    again.conn.close()
    write(repository, "docs/contract.md", "# Contract\n\n## Rules\n\nRules are terse.\n")
    write(repository, "docs/new.md", "# New\n\nA brand new untracked page.\n")
    (repository / "notes/plain.txt").unlink()
    changed = open_current_index(repository)
    assert (changed.report.reindexed, changed.report.removed) == (2, 1)
    reader = relations.Reader(changed.conn, changed.catalog)
    assert [d.path for d, _ in relations.find(reader, "terse")] == ["docs/contract.md"]
    assert relations.find(reader, "short") and all(d.path != "docs/contract.md" for d, _ in relations.find(reader, "short"))
    assert relations.resolve_subject(reader, "notes/plain.txt") == []
    changed.conn.close()


def test_refresh_after_a_commit_reads_the_committed_changes(repository: Path) -> None:
    open_current_index(repository).conn.close()
    write(repository, "docs/contract.md", "# Contract\n\n## Rules\n\nRules are brief.\n")
    commit(repository)
    index = open_current_index(repository)
    assert index.report.reindexed == 1 and not index.report.full_comparison
    assert store.meta(index.conn, INDEXED_COMMIT) == git(repository, "rev-parse", "HEAD").strip()
    index.conn.close()


def test_refresh_compares_everything_when_the_indexed_commit_is_gone(repository: Path) -> None:
    index = open_current_index(repository)
    index.conn.close()
    conn = store.open_database(index.report.database)
    store.set_meta(conn, INDEXED_COMMIT, "0" * 40)
    conn.close()
    again = open_current_index(repository)
    assert again.report.full_comparison and again.report.reindexed == 0
    again.conn.close()


def test_a_renamed_document_keeps_its_former_id(repository: Path) -> None:
    open_current_index(repository).conn.close()
    git(repository, "mv", "rules/keep-it-short.md", "rules/keep-it-brief.md")
    text = (repository / "rules/keep-it-brief.md").read_text().replace("rule_slug: keep-it-short", "rule_slug: keep-it-brief")
    write(repository, "rules/keep-it-brief.md", text)
    commit(repository)
    reader, conn = reader_for(repository)
    renamed = relations.resolve_subject(reader, "rule:keep-it-short")
    assert [d.path for d in renamed] == ["rules/keep-it-brief.md"]
    assert "decisions/2026/04/2026-04-01-delta.md" in relations.cited_by(reader, renamed[0]).paths
    conn.close()


def test_refresh_outside_git_compares_every_file(tmp_path: Path) -> None:
    write(tmp_path, "a.md", "# A\n\nAlpha text.\n")
    first = open_current_index(tmp_path)
    assert first.report.full_comparison and first.report.reindexed == 1
    first.conn.close()
    again = open_current_index(tmp_path)
    assert again.report.reindexed == 0
    again.conn.close()


def test_skipped_files_are_named_never_silently_dropped(repository: Path) -> None:
    _, conn = reader_for(repository)
    assert ("image.png", "a lock file or binary by name") in store.skipped_files(conn)
    assert "1 a lock file or binary by name" in relations.index_coverage(conn)
    conn.close()


def test_a_file_holding_a_secret_is_skipped(repository: Path) -> None:
    write(repository, "keys.txt", "-----BEGIN RSA " + "PRIVATE KEY-----\n")
    _, conn = reader_for(repository)
    assert ("keys.txt", "holds a secret pattern") in store.skipped_files(conn)
    conn.close()


def test_the_index_uses_wal_and_two_sessions_refresh_safely(repository: Path) -> None:
    errors: list[BaseException] = []

    def refresh() -> None:
        try:
            open_current_index(repository).conn.close()
        except BaseException as error:  # pragma: no cover - reported below
            errors.append(error)

    threads = [threading.Thread(target=refresh) for _ in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert errors == []
    _, conn = reader_for(repository)
    assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    assert conn.execute("SELECT count(*) FROM files WHERE path = 'docs/contract.md'").fetchone()[0] == 1
    conn.close()


class _LockedThenFree:
    """A connection whose switch to WAL is refused as locked a given number of times, as SQLite refuses it to one of
    several sessions opening a new index together, without calling its busy handler."""

    def __init__(self, refusals: int) -> None:
        self.refusals = refusals
        self.attempts = 0

    def execute(self, statement: str) -> _LockedThenFree:
        assert statement == "PRAGMA journal_mode = WAL"
        self.attempts += 1
        if self.attempts <= self.refusals:
            raise sqlite3.OperationalError("database is locked")
        return self

    def fetchone(self) -> tuple[str]:
        return ("wal",)


def test_the_switch_to_wal_is_retried_while_another_session_holds_the_lock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("time.sleep", lambda seconds: None)
    conn = _LockedThenFree(refusals=3)
    store.use_wal(cast(sqlite3.Connection, conn))
    assert conn.attempts == 4


def test_an_error_other_than_a_lock_is_not_retried(monkeypatch: pytest.MonkeyPatch) -> None:
    class Broken:
        def execute(self, statement: str) -> None:
            raise sqlite3.OperationalError("disk I/O error")

    with pytest.raises(sqlite3.OperationalError, match="disk I/O"):
        store.use_wal(cast(sqlite3.Connection, Broken()))


def test_opening_gives_up_once_the_busy_timeout_passes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "index.sqlite"
    holder = sqlite3.connect(path, isolation_level=None)
    holder.execute("CREATE TABLE t (x)")
    holder.execute("BEGIN EXCLUSIVE")
    monkeypatch.setattr(store, "BUSY_TIMEOUT_MILLISECONDS", 100)
    try:
        with pytest.raises(sqlite3.OperationalError, match="locked"):
            store.open_database(path)
    finally:
        holder.execute("COMMIT")
        holder.close()


def test_a_changed_declaration_rebuilds_the_index(repository: Path) -> None:
    open_current_index(repository).conn.close()
    write(repository, "document-kinds.yaml", RULE_KIND.replace('      - "docs/contract.md § Rules"\n', ""))
    index = open_current_index(repository)
    assert index.report.full_comparison
    index.conn.close()


def test_sqlite_older_than_contentless_delete_is_refused() -> None:
    with pytest.raises(store.SQLiteTooOld):
        store.check_sqlite_version((3, 42, 0))
    store.check_sqlite_version((3, 43, 0))


# ---------- recipes, the CLI and the miss log ----------


def manifest_items(out: str) -> dict[str, str]:
    """Each item of a normalized answer's Items table, with what `--text` gives for it."""
    rows = out.split("## Items", 1)[1].split("Coverage:", 1)[0].splitlines()
    cells = [row.split("|") for row in rows if row.startswith("| `")]
    return {cell[1].strip().strip("`"): cell[6].strip() for cell in cells}


def test_edit_document_gathers_the_document_its_governors_and_its_kind(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["--root", str(repository), "gather", "edit-document", "rule:keep-it-short"]) == 0
    out = capsys.readouterr().out
    included = manifest_items(out)
    assert included["rule:keep-it-short"] == "whole"
    assert included["decision:2026-02-01-beta"] == "whole"  # a later record of alpha, so the whole file
    assert included["docs/contract.md § Rules"] == "§ Rules"
    assert included["artifact-types/registry.md § Rule"] == "§ Rule"
    assert included["decision:2026-04-01-delta"] == "listed"


def budgeted(monkeypatch: pytest.MonkeyPatch, budget_tokens: int) -> None:
    """The group's text budget, as the group's configuration would give it."""
    monkeypatch.setattr(text_budget, "read_text_budget", lambda _root: text_budget.TextBudget(budget_tokens, "test"))


def text_keys(out: str) -> set[str]:
    return set(re.findall(r'<context-item key="([^"]+)"', out))


def test_a_decided_set_gives_every_text_within_the_budget(
    repository: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    budgeted(monkeypatch, 100_000)
    assert cli.main(["--root", str(repository), "gather", "edit-document", "rule:keep-it-short"]) == 0
    out = capsys.readouterr().out
    assert {"rule:keep-it-short", "decision:2026-02-01-beta", "docs/contract.md § Rules"} <= text_keys(out)
    assert "decision:2026-04-01-delta" not in text_keys(out)  # listed by its step, so never given
    assert "is a decided set: every text its steps take is below, within the budget of 100,000 tokens" in out


def test_over_the_budget_a_decided_set_gives_its_first_tiers_and_lists_the_rest(
    repository: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    subject_tokens = bundles.tokens(len((repository / "rules/keep-it-short.md").read_text(encoding="utf-8")))
    budgeted(monkeypatch, subject_tokens)
    assert cli.main(["--root", str(repository), "gather", "edit-document", "rule:keep-it-short"]) == 0
    out = capsys.readouterr().out
    assert text_keys(out) == {"rule:keep-it-short"}
    assert "the texts of its first 1 of 3 steps that take texts are below" in out
    assert "the rest listed: `read <item…>` gives them" in out


def test_a_budget_smaller_than_the_first_tier_gives_the_manifest(
    repository: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    budgeted(monkeypatch, 1)
    assert cli.main(["--root", str(repository), "gather", "edit-document", "rule:keep-it-short"]) == 0
    out = capsys.readouterr().out
    assert text_keys(out) == set() and "its first step's texts exceed the budget of 1 tokens" in out


def test_manifest_and_text_override_the_budget(
    repository: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    budgeted(monkeypatch, 1)
    assert cli.main(["--root", str(repository), "gather", "edit-document", "rule:keep-it-short", "--text"]) == 0
    with_text = capsys.readouterr().out
    assert "decision:2026-02-01-beta" in text_keys(with_text) and "decided set" not in with_text
    budgeted(monkeypatch, 100_000)
    assert cli.main(["--root", str(repository), "gather", "edit-document", "rule:keep-it-short", "--manifest"]) == 0
    manifest = capsys.readouterr().out
    assert "<context-item" not in manifest and "decided set" not in manifest


def test_text_and_manifest_cannot_be_asked_together(repository: Path) -> None:
    with pytest.raises(SystemExit):
        cli.main(["--root", str(repository), "gather", "edit-document", "rule:keep-it-short", "--text", "--manifest"])


def test_an_exploratory_set_gives_the_manifest_and_never_reads_the_budget(
    repository: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(_root: Path) -> text_budget.TextBudget:
        raise AssertionError("an exploratory set reads no budget")

    monkeypatch.setattr(text_budget, "read_text_budget", refuse)
    assert cli.main(["--root", str(repository), "gather", "change-impact", "decision:2026-02-01-beta"]) == 0
    assert "<context-item" not in capsys.readouterr().out


def test_without_group_settings_the_budget_is_the_registrys_default(repository: Path) -> None:
    budget = text_budget.read_text_budget(repository)
    assert (budget.tokens, budget.defined_in) == (4000, "the registry's default")
    assert budget.unresolved  # no group workspace here, and it says so


def test_the_call_log_records_how_the_budget_was_used(
    repository: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    subject_tokens = bundles.tokens(len((repository / "rules/keep-it-short.md").read_text(encoding="utf-8")))
    budgeted(monkeypatch, subject_tokens)
    assert cli.main(["--root", str(repository), "gather", "edit-document", "rule:keep-it-short"]) == 0
    assert cli.main(["--root", str(repository), "gather", "edit-document", "rule:keep-it-short", "--manifest"]) == 0
    capsys.readouterr()
    lines = (repository / ".engine-context-retrieval" / "calls.jsonl").read_text(encoding="utf-8").splitlines()
    budgeted_call, manifest_call = (json.loads(line) for line in lines[-2:])
    use = budgeted_call["budget"]
    assert (use["item_set"], use["budget_tokens"], use["given_tokens"]) == ("decided", subject_tokens, subject_tokens)
    assert use["texts_tokens"] > subject_tokens
    assert "decision:2026-02-01-beta" in use["withheld"] and "rule:keep-it-short" not in use["withheld"]
    assert "budget" not in manifest_call


def test_edit_document_with_text_gives_each_item_once(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["--root", str(repository), "gather", "edit-document", "rule:keep-it-short", "--text"]) == 0
    out = capsys.readouterr().out
    assert f'<context-item key="rule:keep-it-short" uuid="{R_UUID}" path="rules/keep-it-short.md">' in out
    assert "Rules are short." in out and "Nothing." not in out  # one section, not the whole contract
    assert out.count('<context-item key="decision:2026-02-01-beta"') == 1


def test_cites_lists_what_a_document_cites_in_fields_and_in_its_text(repository: Path) -> None:
    reader, conn = reader_for(repository)
    answer = relations.cites(reader, relations.require_subject(reader, "rule:keep-it-short"))
    tiers = {member.path: member.tier for member in answer.members}
    assert tiers["decisions/2026/02/2026-02-01-beta.md"] == relations.IN_FRONT_MATTER
    assert tiers["decisions/2026/01/2026-01-01-alpha.md"] == relations.IN_BODY
    assert "rules/keep-it-short.md" not in tiers
    conn.close()


def test_change_impact_lists_without_contents(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["--root", str(repository), "gather", "change-impact", "decision:2026-02-01-beta", "--text"]) == 0
    out = capsys.readouterr().out
    assert "<context-item" not in out and manifest_items(out)["decision:2026-03-01-gamma"] == "listed"


@pytest.mark.parametrize(
    ("arguments", "exit_code"),
    [
        (["governs", "rule:keep-it-short"], 0),
        (["cited-by", "rule:keep-it-short"], 0),
        (["cited-by", "decision:2026-09-09-nowhere"], 0),
        (["reach", R_UUID], 0),
        (["trace", "rule:keep-it-short", "--depth", "1"], 0),
        (["trace", "rule:keep-it-short"], cli.EXIT_ERROR),
        (["trace", "rule:keep-it-short", "--follow", "governed_by"], 0),
        (["trace", "rule:keep-it-short", "--follow", "serves_screens"], cli.EXIT_ERROR),
        (["show", "rule:keep-it-short"], 0),
        (["read", "docs/contract.md", "--section", "Rules"], 0),
        (["read", "docs/contract.md", "--section", "Missing"], cli.EXIT_NOT_FOUND),
        (["governs", "rule:nothing-here"], cli.EXIT_NOT_FOUND),
        (["gather", "no-such-recipe", "rule:keep-it-short"], cli.EXIT_ERROR),
        (["recipes"], 0),
        (["run-sql", "SELECT count(*) FROM documents"], 0),
        (["run-sql", "DELETE FROM documents"], cli.EXIT_ERROR),
    ],
)
def test_cli_commands(repository: Path, arguments: list[str], exit_code: int) -> None:
    assert cli.main(["--root", str(repository), *arguments]) == exit_code


def test_a_long_topic_goes_to_a_file(repository: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "LONG_OUTPUT_LINES", 3)
    assert cli.main(["--root", str(repository), "topic", "decision rule"]) == 0
    out = capsys.readouterr().out
    assert "the whole set is in" in out and "Coverage" in out
    assert list((repository / ".engine-context-retrieval/answers").glob("topic-*.md"))


def test_misses_set_what_changed_beside_what_the_tool_gave(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    cli.main(["--root", str(repository), "governs", "rule:keep-it-short"])
    write(repository, "rules/keep-it-short.md", FILES["rules/keep-it-short.md"] + "\nMore.\n")
    write(repository, "docs/other.md", "# Other\n")
    capsys.readouterr()
    assert cli.main(["--root", str(repository), "misses", "--since", "2000-01-01T00:00:00"]) == 0
    out = capsys.readouterr().out
    assert "given by no call: 1" in out and "- docs/other.md" in out


# ---------- the review context ----------


def test_reviewers_get_governance_new_citations_and_citing_files(repository: Path) -> None:
    changed = [
        ChangedPath("rules/keep-it-short.md", None, False, ("Also `decision:2026-04-01-delta`.", "`decision:2026-09-09-nowhere`"), ()),
        ChangedPath("src/tool.py", None, False, ('X = "decision:2026-01-01-alpha"',), ()),
        ChangedPath("decisions/2026/05/2026-05-01-removed.md", None, True, (), ("gone",)),
    ]
    text = "\n".join(reviewer_context_lines(repository, changed))
    assert "`decisions/2026/02/2026-02-01-beta.md` governs `rules/keep-it-short.md`" in text
    assert "`docs/contract.md` § Rules governs `rules/keep-it-short.md`" in text
    assert "decision:2026-04-01-delta is `decisions/2026/04/2026-04-01-delta.md`" in text
    assert "decision:2026-09-09-nowhere names no document here" in text
    assert "decision:2026-01-01-alpha is" not in text  # an ID in code is not a citation
    assert "rule:keep-it-short is cited by:" in text


def rule_governed_by(slug: str, rule_uuid: str, governor: str) -> str:
    return (
        f"---\nrule_uuid: {rule_uuid}\nrule_slug: {slug}\ntitle: {slug}\ndocument_schema_version: 1\nstanding: active\ngoverned_by:\n"
        + governor
        + f"---\n\n# {slug}\n\n## Rule\n\nShort.\n"
    )


def test_a_document_governing_one_changed_file_whole_and_another_at_a_section_is_listed_both_ways(repository: Path) -> None:
    """Comparing a section with none, for one governing path, used to stop the review context."""
    at_a_section_rule = rule_governed_by("at-a-section", fixed_uuid(901, 4), reference("decision", D_UUID, "Delta", "Decision"))
    write(repository, "rules/at-a-section.md", at_a_section_rule)
    write(repository, "rules/whole.md", rule_governed_by("whole", fixed_uuid(902, 4), reference("decision", D_UUID, "Delta")))
    changed = [ChangedPath(path, None, False, ("Short.",), ()) for path in ("rules/at-a-section.md", "rules/whole.md")]
    text = "\n".join(reviewer_context_lines(repository, changed))
    whole = "- `decisions/2026/04/2026-04-01-delta.md` governs `rules/whole.md`"
    at_section = "- `decisions/2026/04/2026-04-01-delta.md` § Decision governs `rules/at-a-section.md`"
    assert whole in text and at_section in text
    assert text.index(whole) < text.index(at_section)


def test_a_file_governed_whole_for_one_change_and_by_section_for_another_is_listed_both_ways(repository: Path) -> None:
    # Root cause of a TypeError in write-context: governance is keyed by (path, section), and a section of None for one
    # changed file beside a named section for another could not be sorted.
    memo_kind = (
        RULE_KIND.removeprefix("kinds:\n")
        .replace("rule", "memo")
        .replace("rules/", "memos/")
        .replace('"docs/contract.md § Rules"', '"docs/contract.md"')
        .replace('sections: ["Rule"]', 'sections: ["Memo"]')
    )
    write(repository, "document-kinds.yaml", RULE_KIND + memo_kind)
    memo = (
        f"---\nmemo_uuid: {C_UUID.replace('3333-4333', '3333-4334')}\nmemo_slug: note\ntitle: Note\ndocument_schema_version: 1\n"
        "standing: active\n---\n\n# Note\n\n## Memo\n\nA note.\n"
    )
    write(repository, "memos/note.md", memo)
    commit(repository)
    changed = [ChangedPath(path, None, False, (), ()) for path in ("rules/keep-it-short.md", "memos/note.md")]
    lines = reviewer_context_lines(repository, changed)
    contract = [line for line in lines if line.startswith("- `docs/contract.md`")]
    assert contract == [
        "- `docs/contract.md` governs `memos/note.md` (stated: declared for every document of its kind (document-kinds.yaml))",
        "- `docs/contract.md` § Rules governs `rules/keep-it-short.md` (stated: "
        "declared for every document of its kind (document-kinds.yaml))",
    ]


def test_one_file_governing_a_section_of_one_change_and_all_of_another_is_listed_both_ways(repository: Path) -> None:
    whole_contract_kind = (
        RULE_KIND.replace("name: rule", "name: memo")
        .replace("cited_as: rule", "cited_as: memo")
        .replace("rules/{slug}.md", "memos/{slug}.md")
        .replace("rule_", "memo_")
        .replace('"docs/contract.md § Rules"', '"docs/contract.md"')
    )
    write(repository, "document-kinds.yaml", RULE_KIND + whole_contract_kind.removeprefix("kinds:\n"))
    write(
        repository,
        "memos/be-plain.md",
        f"---\nmemo_uuid: {P_UUID}\nmemo_slug: be-plain\ntitle: Be plain\ndocument_schema_version: 1\nstanding: active\n---\n\n"
        "# Be plain\n\n## Rule\n\nPlain.\n",
    )
    commit(repository, "a memo kind governed by the whole contract")
    changed = [ChangedPath(path, None, False, (), ()) for path in ("rules/keep-it-short.md", "memos/be-plain.md")]
    text = "\n".join(reviewer_context_lines(repository, changed))
    assert "- `docs/contract.md` governs `memos/be-plain.md`" in text
    assert "- `docs/contract.md` § Rules governs `rules/keep-it-short.md`" in text
    assert text.index("- `docs/contract.md` governs") < text.index("- `docs/contract.md` § Rules governs")


# ---------- pure parts ----------


def test_extraction_reads_link_fields_by_declared_type() -> None:
    catalog = catalog_from_declarations([load_yaml((kernel_data_root() / DECLARATION_FILE).read_text()), load_yaml(RULE_KIND)])
    extracted = extract("rules/keep-it-short.md", FILES["rules/keep-it-short.md"], catalog)
    by_relation = {(link.relation, link.cited_uuid or link.cited_id or link.cited_path, link.target_section) for link in extracted.links}
    assert ("governed_by", B_UUID, "Decision") in by_relation
    assert ("enforced_by", G_UUID, None) in by_relation
    assert ("source_paths", "src/tool.py", None) in by_relation
    assert ("cites", "decision:2026-01-01-alpha", "Rationale says") in by_relation  # resolved against headings when read
    assert ("mentions path", "docs/missing.md", None) in by_relation
    assert extracted.document.document_id == "rule:keep-it-short" and extracted.document.status == "active"


def test_extraction_places_sections_by_line_in_the_whole_file() -> None:
    text = "---\ntitle: T\n---\n\n# T\n\n## One\n\nx\n\n```\n## not a heading\n```\n## Two\n"
    extracted = extract("a.md", text, catalog_from_declarations([]))
    assert [(s.heading, s.start_line, s.end_line) for s in extracted.sections] == [("T", 5, 7), ("One", 7, 14), ("Two", 14, 15)]


def test_template_placeholders_and_own_ids_are_not_links() -> None:
    catalog = catalog_from_declarations([load_yaml(RULE_KIND)])
    text = "---\nrule_uuid: $uuid\nrule_slug: x\ntitle: X\ndocument_schema_version: 1\n---\n\n# X\n\n`rule:{slug}` and `rule:x` and `rule:$name`.\n"  # noqa: E501
    assert extract("rules/x.md", text, catalog).links == []


def test_the_kernels_typed_links_are_all_read() -> None:
    """Every reference object and path the kernel's own documents hold in a declared link field becomes a link."""
    root = kernel_data_root()
    reader, conn = reader_for(root)
    catalog = reader.catalog
    expected = 0
    # A template's fields hold placeholders, not links: `concerns: $concerns_yaml` in a template.
    for record in store.documents_where(conn, "d.kind IS NOT NULL AND f.path LIKE '%.md' AND f.path NOT LIKE '%.template.md'"):
        kind = catalog.by_cited_as(record.kind or "")
        assert kind is not None
        front = load_yaml((root / record.path).read_text(encoding="utf-8").split("---\n")[1])
        for field in kind.reference_fields | kind.path_fields:
            value = front.get(field)
            expected += len(value) if isinstance(value, list) else int(value is not None)
    typed = conn.execute(
        "SELECT count(*) FROM links l JOIN documents d ON d.file_id = l.file_id WHERE l.section = 'front matter' AND d.kind IS NOT NULL"
    ).fetchone()[0]
    assert expected > 50 and typed >= expected
    conn.close()


def test_catalog_reads_status_fields_and_declared_governance() -> None:
    catalog = catalog_from_declarations([load_yaml((kernel_data_root() / DECLARATION_FILE).read_text()), load_yaml(RULE_KIND)])
    backlog, decision_kind, guardrail = (catalog.by_name(name) for name in ("backlog_item", "decision", "guardrail"))
    run = catalog.kind_of({"procedure_run_uuid": "x", "procedure_slug": "y"})
    assert backlog is not None and decision_kind is not None and guardrail is not None and run is not None
    assert backlog.status_field == "backlog_item_status"
    assert decision_kind.status_field is None
    assert "guideline:review-battery" in guardrail.governed_by
    assert run.name == "procedure_run"
    assert former_id(catalog, "rules/old.md") == "rule:old"


def test_the_declaration_accepts_governed_by_only_as_a_list_of_names() -> None:
    raw = load_yaml(RULE_KIND)
    assert check_declaration(raw) == []
    raw["kinds"][0]["governed_by"] = "decision:x"
    assert check_declaration(raw)


def test_considerations_are_inferred_from_folder_names() -> None:
    assert consideration_folder("docs/plans/working-papers/caching/results/r1.md") == "docs/plans/working-papers/caching"
    assert consideration_folder("docs/plans/loose.md") is None
    found = considerations(["p/working-papers/caching", "p/working-papers/caching-2", "p/working-papers/caching-3"])
    assert found["p/working-papers/caching-2"].earlier == ("p/working-papers/caching",)
    assert found["p/working-papers/caching-2"].later == ("p/working-papers/caching-3",)


def test_query_words_drop_stop_words_and_inflections_are_a_separate_tier() -> None:
    assert query_words("What is the cache policy?") == ["cache", "policy"]
    assert {"policies", "policy"} <= inflections("policies")
    assert "revisits" in stem_variants(["revisit"]) and "revisit" not in stem_variants(["revisit"])
    assert stem_variants(["knowledge-and-efficiency"]) == []


# ---------- reading a Decision whole ----------


def test_read_gives_a_long_decision_whole_and_another_long_file_its_outline(
    repository: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cli, "WHOLE_FILE_LIMIT", 40)
    assert cli.main(["--root", str(repository), "read", "decision:2026-01-01-alpha"]) == 0
    decision_text = capsys.readouterr().out
    assert "## Rationale\n\nBecause." in decision_text and "the outline" not in decision_text
    assert cli.main(["--root", str(repository), "read", "docs/contract.md"]) == 0
    outline = capsys.readouterr().out
    assert "the outline" in outline and "Rules are short." not in outline


def test_the_declaration_accepts_read_whole_only_as_true() -> None:
    raw = load_yaml(RULE_KIND)
    raw["kinds"][0]["read_whole"] = True
    assert check_declaration(raw) == []
    raw["kinds"][0]["read_whole"] = "yes"
    assert [problem.message for problem in check_declaration(raw)] == ["kind rule: read_whole is `true` when present, left out otherwise"]


def test_the_kernel_reads_decisions_whole_and_nothing_else() -> None:
    catalog = catalog_from_declarations([load_yaml((kernel_data_root() / DECLARATION_FILE).read_text())])
    assert {kind.name for kind in catalog.kinds if kind.read_whole} == {"decision"}


# ---------- the pinned kernel's documents, and ranking across several indexes ----------

PINNED_UUID = "77777777-7777-4777-8777-777777777777"
PINNED_FILES = {
    "decisions/2026/05/2026-05-01-pinned-caching.md": decision(
        "2026-05-01-pinned-caching", PINNED_UUID, "Pinned caching", body="The cache keeps every eviction for a day."
    ),
    "guidelines/caching.md": "# Caching\n\n## Eviction\n\nEviction runs nightly; the cache never grows past its limit.\n",
    "notes/other.md": "# Other\n\nNothing about it at all.\n",
}
ENGINE_FILES = {
    "decisions/2026/06/2026-06-01-engine-caching.md": decision(
        "2026-06-01-engine-caching",
        B_UUID,
        "Engine caching",
        "cites_decisions:\n" + reference("decision", PINNED_UUID, "Pinned caching"),
        body="Follows `decision:2026-05-01-pinned-caching`: the cache evicts nightly.",
    ),
    "docs/cache.md": "# Cache\n\nThe cache eviction policy, cache sizes, and cache warming.\n",
    "docs/unrelated.md": "# Unrelated\n\nWords about nothing else.\n",
}


@pytest.fixture
def engine_and_pinned_kernel(tmp_path: Path) -> tuple[Path, Path]:
    engine, kernel = tmp_path / "engine", tmp_path / "installed" / "kernel_data"
    git(tmp_path, "init", "-q", "-b", "main", str(engine))
    for relative, text in ENGINE_FILES.items():
        write(engine, relative, text)
    commit(engine)
    for relative, text in PINNED_FILES.items():
        write(kernel, relative, text)
    return engine, kernel


def pinned_reader(engine: Path, kernel: Path) -> relations.Reader:
    index = open_current_index(engine, pinned_kernel=kernel)
    return relations.Reader(index.conn, index.catalog)


def test_an_engine_answers_over_its_pinned_kernels_documents(engine_and_pinned_kernel: tuple[Path, Path]) -> None:
    engine, kernel = engine_and_pinned_kernel
    reader = pinned_reader(engine, kernel)
    pinned = subject(reader, "decision:2026-05-01-pinned-caching")
    assert pinned.path == "../installed/kernel_data/decisions/2026/05/2026-05-01-pinned-caching.md"
    assert (engine / pinned.path).is_file()
    citing = tiers(relations.cited_by(reader, pinned))
    assert citing[relations.LINKED] == {"decisions/2026/06/2026-06-01-engine-caching.md"}
    engine_document = subject(reader, "decision:2026-06-01-engine-caching")
    assert [e.relation for e in store.outbound(reader.conn, engine_document.file_id) if e.target == pinned.file_id]
    reader.conn.close()


def test_without_a_pinned_kernel_its_documents_are_not_answered(engine_and_pinned_kernel: tuple[Path, Path]) -> None:
    engine, _ = engine_and_pinned_kernel
    index = open_current_index(engine, find_pinned_kernel=False)
    reader = relations.Reader(index.conn, index.catalog)
    assert relations.resolve_subject(reader, "decision:2026-05-01-pinned-caching") == []
    assert store.index_sources(index.conn) == [("main", 0)]
    index.conn.close()


def test_a_document_id_both_declare_names_the_repositorys_own(engine_and_pinned_kernel: tuple[Path, Path]) -> None:
    engine, kernel = engine_and_pinned_kernel
    write(kernel, "decisions/2026/06/2026-06-01-engine-caching.md", decision("2026-06-01-engine-caching", C_UUID, "Kernel's copy"))
    reader = pinned_reader(engine, kernel)
    found = relations.resolve_subject(reader, "decision:2026-06-01-engine-caching")
    assert [document.path for document in found] == ["decisions/2026/06/2026-06-01-engine-caching.md"]
    assert subject(reader, C_UUID).path.endswith("kernel_data/decisions/2026/06/2026-06-01-engine-caching.md")
    reader.conn.close()


def test_the_pinned_kernels_index_follows_its_files(engine_and_pinned_kernel: tuple[Path, Path]) -> None:
    engine, kernel = engine_and_pinned_kernel
    pinned_reader(engine, kernel).conn.close()
    write(kernel, "guidelines/warming.md", "# Warming\n\nPrewarm the cache.\n")
    (kernel / "notes" / "other.md").unlink()
    reader = pinned_reader(engine, kernel)
    paths = {document.path for document in store.documents_where(reader.conn, "1 = 1")}
    assert "../installed/kernel_data/guidelines/warming.md" in paths
    assert "../installed/kernel_data/notes/other.md" not in paths
    reader.conn.close()


def test_ranking_across_indexes_equals_one_index_holding_every_file(engine_and_pinned_kernel: tuple[Path, Path], tmp_path: Path) -> None:
    engine, kernel = engine_and_pinned_kernel
    combined = tmp_path / "combined"
    git(tmp_path, "init", "-q", "-b", "main", str(combined))
    for relative, text in ENGINE_FILES.items():
        write(combined, relative, text)
    for relative, text in PINNED_FILES.items():
        write(combined, f"pinned/{relative}", text)
    commit(combined)
    words = ["cache", "eviction", "nightly"]
    across = pinned_reader(engine, kernel)
    one = open_current_index(combined, find_pinned_kernel=False)
    across_documents = across.documents(hit.file_id for hit in store.search(across.conn, words))
    ranked_across = [
        (across_documents[hit.file_id].path.replace("../installed/kernel_data/", "pinned/"), round(hit.score, 9))
        for hit in store.search(across.conn, words)
    ]
    one_documents = store.documents_by_ids(one.conn, (hit.file_id for hit in store.search(one.conn, words)))
    ranked_one = [(one_documents[hit.file_id].path, round(hit.score, 9)) for hit in store.search(one.conn, words)]
    assert ranked_across == ranked_one
    assert {path for path, _ in ranked_across} >= {"docs/cache.md", "pinned/guidelines/caching.md"}
    across.conn.close()
    one.conn.close()


def test_each_indexs_own_scores_would_rank_differently(engine_and_pinned_kernel: tuple[Path, Path]) -> None:
    """The recovery matters: an index's own BM25 differs from the score over both, so a raw merge would misrank."""
    engine, kernel = engine_and_pinned_kernel
    alone = open_current_index(kernel.parent.parent / "engine", find_pinned_kernel=False)
    across = pinned_reader(engine, kernel)
    own = {hit.file_id: hit.score for hit in store.search(alone.conn, ["cache"])}
    joint = {hit.file_id: hit.score for hit in store.search(across.conn, ["cache"]) if hit.file_id > 0}
    assert own.keys() == joint.keys() and any(abs(own[key] - joint[key]) > 1e-9 for key in own)
    alone.conn.close()
    across.conn.close()


def test_topic_and_literal_search_reach_the_pinned_kernel(engine_and_pinned_kernel: tuple[Path, Path]) -> None:
    engine, kernel = engine_and_pinned_kernel
    reader = pinned_reader(engine, kernel)
    found = tiers(relations.topic(reader, "eviction nightly").answer)
    assert "../installed/kernel_data/guidelines/caching.md" in found["lexical"]
    holders = reader.documents(store.literal_files(reader.conn, PINNED_UUID))
    assert {document.path for document in holders.values()} == {
        "decisions/2026/06/2026-06-01-engine-caching.md",
        "../installed/kernel_data/decisions/2026/05/2026-05-01-pinned-caching.md",
    }
    reader.conn.close()


def test_attached_indexes_are_named_safely_and_bounded(tmp_path: Path) -> None:
    conn = sqlite3.connect(":memory:")
    with pytest.raises(ValueError, match="lowercase letters"):
        store.attach_indexes(conn, [store.AttachedIndex("kernel; DROP", tmp_path / "x.sqlite", "x")])
    with pytest.raises(ValueError, match="at most"):
        store.attach_indexes(conn, [store.AttachedIndex(f"k{chr(97 + n)}", tmp_path / "x.sqlite", "x") for n in range(16)])
    assert store.global_file_id(0, 7) == 7 and store.global_file_id(1, 7) != store.global_file_id(2, 7) < 0


# ---------- a project's own kinds ----------

PROJECT_KIND = RULE_KIND.replace("name: rule", "name: posture").replace("cited_as: rule", "cited_as: posture")
PROJECT_KIND = PROJECT_KIND.replace("rule_", "posture_").replace("rules/{slug}.md", "postures/{slug}.md")


def test_a_projects_own_kinds_are_read_in_the_project_only(repository: Path) -> None:
    from convergence_engine_kernel.modules.operations import lock_modules

    posture = f"---\nposture_uuid: {C_UUID}\nposture_slug: careful\ntitle: Careful\ndocument_schema_version: 1\nstanding: active\n---\n\n# Careful\n\n## Rule\n\nGo slow.\n"  # noqa: E501
    write(repository, "app/selected-modules.yaml", "sources: []\nmodules: []\n")
    write(repository, "app/document-kinds.yaml", PROJECT_KIND)
    write(repository, "app/postures/careful.md", posture)
    write(repository, "postures/careful.md", posture.replace(C_UUID, D_UUID).replace("careful", "outside"))
    lock_modules(repository)
    commit(repository, "a project")
    reader, conn = reader_for(repository)
    inside = subject(reader, "app/postures/careful.md")
    outside = subject(reader, "postures/careful.md")
    assert (inside.kind, inside.document_id) == ("posture", "posture:careful")
    assert outside.kind is None
    assert reader.catalog.by_name("posture") is not None
    conn.close()


def test_a_projects_declaration_lint_refuses_is_not_read(repository: Path) -> None:
    """The context tool reads kinds through the loader lint uses: a project's declaration that breaks a header rule
    (a date field not named `_on`) is left out, so none of its documents is read as a document."""
    from convergence_engine_kernel.modules.operations import lock_modules

    posture = f"---\nposture_uuid: {C_UUID}\nposture_slug: careful\ntitle: Careful\ndocument_schema_version: 1\nstanding: active\n---\n\n# Careful\n\n## Rule\n\nGo slow.\n"  # noqa: E501
    broken = PROJECT_KIND.replace("source_paths: {type: paths}", "source_paths: {type: paths}\n      reviewed: {type: date}")
    write(repository, "app/selected-modules.yaml", "sources: []\nmodules: []\n")
    write(repository, "app/document-kinds.yaml", broken)
    write(repository, "app/postures/careful.md", posture)
    lock_modules(repository)
    commit(repository, "a project with a broken declaration")
    assert all(raw.get("kinds", [{}])[0].get("name") != "posture" for raw in declarations_in_force(repository, "app"))
    reader, conn = reader_for(repository)
    assert subject(reader, "app/postures/careful.md").kind is None
    assert reader.catalog.by_name("posture") is None
    conn.close()


def test_a_document_named_by_its_bare_uuid_in_a_field_is_a_link() -> None:
    member = "0b1c2d3e-4f50-4a6b-8c7d-8e9fa0b1c2d3"
    text = f"---\ntitle: G\nmember_uuid: {member}\nnote_uuid: not-a-uuid\nsummary: {member}\n---\n\n# G\n"
    links = extract("grants/g.md", text, catalog_from_declarations([])).links
    assert [(link.relation, link.cited_uuid) for link in links if link.cited_uuid] == [("member_uuid", member)]


def test_cited_by_lists_a_document_naming_it_by_bare_uuid_as_a_link(repository: Path) -> None:
    write(repository, "grants/g.md", f"---\ntitle: G\nowner_uuid: {R_UUID}\n---\n\n# G\n")
    commit(repository)
    reader, conn = reader_for(repository)
    answer = relations.cited_by(reader, subject(reader, "rule:keep-it-short"))
    assert any(member.path == "grants/g.md" and "owner_uuid" in member.why for member in answer.members)
    conn.close()
