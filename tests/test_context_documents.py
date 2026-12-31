"""The documents that keep the context graph whole: per-document governance, the consideration document, and the two lint checks
that a citation names its document's current name and that a relation stated in prose has its typed field."""

import datetime
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

from convergence_engine_kernel.context_retrieval import relations
from convergence_engine_kernel.context_retrieval.considerations import StatedConsideration, considerations
from convergence_engine_kernel.context_retrieval.index import open_current_index
from convergence_engine_kernel.declarations import check_declaration
from convergence_engine_kernel.document_kinds import DECLARATION_FILE, folder_document_kind, kernel_kinds
from convergence_engine_kernel.documents.create import create_consideration, create_decision, create_guardrail, create_guideline
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.kernel_data import kernel_data_root
from convergence_engine_kernel.lint.checks import DocumentReference, DocumentSummary
from convergence_engine_kernel.lint.citation_graph_checks import RelationContext, check_former_names, check_relations_in_prose
from convergence_engine_kernel.lint.text_checks import build_citation_index
from convergence_engine_kernel.yaml_loading import load_yaml
from tests.conftest import check_ids, fixed_uuid, lint

PAPERS = "working-papers"


def git(root: Path, *arguments: str) -> None:
    subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, text=True, check=True)


def commit(root: Path) -> None:
    git(root, "add", "-A")
    git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "change")


# Considerations, stated or inferred


def test_a_stated_document_sets_the_passes_and_prior_work_and_says_it_is_stated() -> None:
    folders = [f"{PAPERS}/caching", f"{PAPERS}/caching-2", f"{PAPERS}/eviction", f"{PAPERS}/storage"]
    stated = [StatedConsideration(f"{PAPERS}/eviction", f"{PAPERS}/caching-2", (f"{PAPERS}/storage",))]
    found = considerations(folders, stated)
    eviction = found[f"{PAPERS}/eviction"]
    assert eviction.stated and eviction.pass_number == 3
    assert eviction.earlier == (f"{PAPERS}/caching", f"{PAPERS}/caching-2")
    assert eviction.prior == (f"{PAPERS}/storage",)
    assert found[f"{PAPERS}/caching"].later == (f"{PAPERS}/caching-2", f"{PAPERS}/eviction")
    assert not found[f"{PAPERS}/caching-2"].stated


def test_a_document_overrides_what_the_folder_names_would_infer() -> None:
    folders = [f"{PAPERS}/caching", f"{PAPERS}/caching-2"]
    found = considerations(folders, [StatedConsideration(f"{PAPERS}/caching-2", None)])
    assert found[f"{PAPERS}/caching-2"].earlier == ()
    assert found[f"{PAPERS}/caching"].later == ()


def test_a_cycle_of_earlier_passes_stops_where_it_repeats() -> None:
    stated = [StatedConsideration(f"{PAPERS}/a", f"{PAPERS}/b"), StatedConsideration(f"{PAPERS}/b", f"{PAPERS}/a")]
    found = considerations([], stated)
    assert found[f"{PAPERS}/a"].earlier == (f"{PAPERS}/b",)


def test_the_consideration_kind_is_found_by_its_declaration_not_its_name() -> None:
    kind = folder_document_kind(kernel_kinds())
    assert kind.folder_document and all("/{slug}/" in home for home in kind.homes)


@pytest.mark.parametrize(
    ("folder_document", "homes", "accepted"),
    [
        (True, ["working-papers/{slug}/record.md"], True),
        (True, ["working-papers/{slug}.md"], False),
        (True, ["working-papers/{slug}/deeper/record.md"], False),
        ("yes", ["working-papers/{slug}/record.md"], False),
    ],
)
def test_folder_document_holds_only_for_a_file_inside_the_slug_folder(folder_document: object, homes: list[str], accepted: bool) -> None:
    raw = load_yaml((kernel_data_root() / DECLARATION_FILE).read_text(encoding="utf-8"))
    kind = next(kind for kind in raw["kinds"] if kind.get("folder_document"))
    kind["folder_document"], kind["homes"] = folder_document, homes
    assert (check_declaration(raw) == []) is accepted


def test_a_consideration_is_created_in_its_folder_and_names_its_earlier_pass(tmp_path: Path, document_minter: Callable[[], str]) -> None:
    first = create_consideration(tmp_path, "caching", "Caching", ["efficiency"], mint=document_minter)
    first_uuid = fixed_uuid(1, 4)
    second = create_consideration(tmp_path, "caching-2", "Caching again", ["efficiency"], first_uuid, [first_uuid], document_minter)
    assert first == tmp_path / PAPERS / "caching" / f"{folder_document_kind(kernel_kinds()).cited_as}.md"
    text = second.read_text(encoding="utf-8")
    assert f"earlier_pass: {{document_kind: consideration, document_uuid: {first_uuid}" in text
    assert "prior_work:\n  - {document_kind: consideration" in text
    assert "#" not in text.split("---")[1]


def test_an_earlier_pass_must_be_a_consideration(tmp_path: Path, document_minter: Callable[[], str]) -> None:
    create_decision(tmp_path, datetime.date(2026, 12, 8), "d", "D", ["efficiency"], document_minter)
    with pytest.raises(InvalidArgument, match="not an earlier pass"):
        create_consideration(tmp_path, "caching", "Caching", ["efficiency"], fixed_uuid(1, 4), mint=document_minter)


def test_topic_spreads_through_a_stated_document_and_says_so(tmp_path: Path, document_minter: Callable[[], str]) -> None:
    git(tmp_path, "init", "-q", "-b", "main")
    create_consideration(tmp_path, "storage", "Storage", ["efficiency"], mint=document_minter)
    (tmp_path / PAPERS / "storage" / "notes.md").write_text("# Storage notes\n\nBlocks.\n", encoding="utf-8")
    create_consideration(tmp_path, "eviction", "Eviction", ["efficiency"], prior_work_uuids=[fixed_uuid(1, 4)], mint=document_minter)
    (tmp_path / PAPERS / "eviction" / "joint.md").write_text("# Eviction joint\n\nThe eviction policy, measured.\n", encoding="utf-8")
    commit(tmp_path)
    index = open_current_index(tmp_path)
    try:
        found = relations.topic(relations.Reader(index.conn, index.catalog), "eviction policy", 200, 10, False)
    finally:
        index.conn.close()
    why = {member.path: member.why for member in found.answer.members if member.tier == "consideration"}
    assert why[f"{PAPERS}/storage/notes.md"].startswith("prior work, stated by its document")


# Per-document governance


def test_governs_reads_a_guardrails_enforces_and_a_documents_own_governed_by(tmp_path: Path, document_minter: Callable[[], str]) -> None:
    git(tmp_path, "init", "-q", "-b", "main")
    create_decision(tmp_path, datetime.date(2026, 12, 8), "rule", "Rule", ["efficiency"], document_minter)
    guardrail = create_guardrail(tmp_path, "checks-rule", "Checks Rule", "checklist", document_minter)
    reference = f'  - {{document_kind: decision, document_uuid: {fixed_uuid(1, 4)}, document_title: "Rule"}}\n'
    text = guardrail.read_text(encoding="utf-8")
    guardrail.write_text(text.replace("review_pass: checklist\n", "review_pass: checklist\nenforces:\n" + reference), encoding="utf-8")
    commit(tmp_path)
    index = open_current_index(tmp_path)
    try:
        reader = relations.Reader(index.conn, index.catalog)
        governs = relations.governs(reader, relations.require_subject(reader, "decision:2026-12-08-rule"))
        reach = relations.reach(reader, relations.require_subject(reader, "decision:2026-12-08-rule"))
    finally:
        index.conn.close()
    stated = {member.path for member in governs.members if member.tier == relations.STATED}
    assert "guardrails/checks-rule.md" in stated
    assert "guardrails/checks-rule.md" in {member.path for member in reach.members if member.tier == "checks it"}


def test_a_mechanism_path_must_exist(engine_repository: Path, document_minter: Callable[[], str]) -> None:
    config = engine_repository / ".engine-lint.yaml"
    config.write_text(config.read_text(encoding="utf-8").replace("governed_dirs:\n", "governed_dirs:\n  - guardrails\n"), encoding="utf-8")
    guardrail = create_guardrail(engine_repository, "checks-rule", "Checks Rule", "checklist", document_minter)
    text = guardrail.read_text(encoding="utf-8")
    guardrail.write_text(
        text.replace("review_pass: checklist\n", "review_pass: checklist\nmechanism: [src/missing.py]\n"), encoding="utf-8"
    )
    assert check_ids(lint(engine_repository)) == ["REF_RESOLVES"]
    (engine_repository / "src").mkdir(exist_ok=True)
    (engine_repository / "src" / "missing.py").write_text("", encoding="utf-8")
    assert check_ids(lint(engine_repository)) == []


# The citation graph checks, pure


def summary(references: tuple[DocumentReference, ...] = (), kind_name: str = "guideline") -> DocumentSummary:
    return DocumentSummary("guidelines/g.md", kind_name, "guideline", "g", fixed_uuid(9, 4), references=references)


INDEX = build_citation_index(["decision", "guideline"], [summary()], retired=[("decision", "2026-01-01-old")])
CONTEXT = RelationContext(
    uuid_of={("decision", "2026-01-01-rule"): fixed_uuid(1, 4), ("guideline", "g"): fixed_uuid(9, 4)},
    kind_governed_by={"guideline": frozenset({"decision:2026-01-02-kind-wide"})},
)


def prose(body: str) -> str:
    return f"---\nguideline_uuid: x\n---\n\n# G\n\n{body}\n"


@pytest.mark.parametrize(
    ("body", "flagged"),
    [
        ("This guideline revises `decision:2026-01-01-rule`.", True),
        ("It is governed by `decision:2026-01-01-rule` § Decision.", True),
        ("It enforces the rule in `decision:2026-01-01-rule`.", True),
        ("Read `decision:2026-01-01-rule` before anything else.", False),
        ("Nothing is retired here; the layout, the order and the last word are described elsewhere (`decision:2026-01-01-rule`).", False),
        ("See `decision:2026-01-01-rule`, which revises nothing.", False),
        ("| `decision:2026-01-01-rule` | revises the rule |", False),
        ("## It revises `decision:2026-01-01-rule`", False),
        ("Described in `decision:2026-01-01-records-are-extended-by-declaration`.", False),
        ("It is governed by `decision:2026-01-02-kind-wide`.", False),
        ("It extends `guideline:g`.", False),
    ],
)
def test_a_relation_in_prose_needs_its_typed_field(body: str, flagged: bool) -> None:
    uuid_of = {**CONTEXT.uuid_of, ("decision", "2026-01-02-kind-wide"): fixed_uuid(2, 4)}
    uuid_of[("decision", "2026-01-01-records-are-extended-by-declaration")] = fixed_uuid(3, 4)
    context = RelationContext(uuid_of, CONTEXT.kind_governed_by)
    findings = check_relations_in_prose(summary(), prose(body), INDEX, context)
    assert check_ids(findings) == (["RELATION_IN_PROSE"] if flagged else [])
    if flagged:
        assert findings[0].path == "guidelines/g.md:7"


def test_a_typed_field_carrying_the_pair_satisfies_the_relation() -> None:
    typed = (DocumentReference("cites_decisions", "decision", fixed_uuid(1, 4), "Rule"),)
    assert check_relations_in_prose(summary(typed), prose("This revises `decision:2026-01-01-rule`."), INDEX, CONTEXT) == []


def test_a_former_name_is_reported_with_the_current_one() -> None:
    renamed = {("decision", "2026-01-01-old"): ("decision", "2026-01-01-rule")}
    findings = check_former_names("guidelines/g.md", "Cites `decision:2026-01-01-old`.\n", INDEX, renamed)
    assert check_ids(findings) == ["REF_FORMER_NAME"] and "`decision:2026-01-01-rule`" in findings[0].message
    assert check_former_names("guidelines/g.md", "Cites `decision:2026-01-01-old`.\n", INDEX, {}) == []


# The citation graph checks, through lint over a repository's history


def test_a_document_citing_a_renamed_documents_former_name_is_blocked(engine_repository: Path, document_minter: Callable[[], str]) -> None:
    git(engine_repository, "init", "-q", "-b", "main")
    old = create_decision(engine_repository, datetime.date(2026, 12, 8), "old-name", "Kept", ["vocabulary"], document_minter)
    citing = create_decision(engine_repository, datetime.date(2026, 12, 8), "citing", "Citing", ["vocabulary"], document_minter)
    citing.write_text(
        citing.read_text(encoding="utf-8").replace("## Decision\n", "## Decision\n\nAs `decision:2026-12-08-old-name` says.\n")
    )
    commit(engine_repository)
    assert "REF_FORMER_NAME" not in check_ids(lint(engine_repository))
    new = old.with_name("2026-12-08-new-name.md")
    old.rename(new)
    new.write_text(new.read_text(encoding="utf-8").replace("2026-12-08-old-name", "2026-12-08-new-name"), encoding="utf-8")
    registry = engine_repository / "decisions" / "registry.md"
    registry.write_text(registry.read_text(encoding="utf-8").replace("2026-12-08-old-name", "2026-12-08-new-name"), encoding="utf-8")
    commit(engine_repository)
    findings = [finding for finding in lint(engine_repository) if finding.check_id == "REF_FORMER_NAME"]
    assert [finding.path.split(":")[0] for finding in findings] == ["decisions/2026/12/2026-12-08-citing.md"]
    assert "`decision:2026-12-08-new-name`" in findings[0].message


def test_a_document_retired_by_deletion_still_resolves(engine_repository: Path, document_minter: Callable[[], str]) -> None:
    git(engine_repository, "init", "-q", "-b", "main")
    gone = create_decision(engine_repository, datetime.date(2026, 12, 8), "gone", "Gone", ["vocabulary"], document_minter)
    citing = create_decision(engine_repository, datetime.date(2026, 12, 8), "citing", "Citing", ["vocabulary"], document_minter)
    citing.write_text(citing.read_text(encoding="utf-8").replace("## Decision\n", "## Decision\n\nAs `decision:2026-12-08-gone` said.\n"))
    commit(engine_repository)
    gone.unlink()
    registry = engine_repository / "decisions" / "registry.md"
    registry.write_text("".join(line for line in registry.read_text(encoding="utf-8").splitlines(True) if "gone" not in line))
    commit(engine_repository)
    assert not {"REF_FORMER_NAME", "REF_RESOLVES"} & set(check_ids(lint(engine_repository)))


def test_a_kind_name_in_backticks_is_not_a_bare_slug(engine_repository: Path, document_minter: Callable[[], str]) -> None:
    create_guideline(engine_repository, "consideration", "How to consider", document_minter)
    create_guideline(engine_repository, "conduct", "How to conduct", document_minter)
    citing = create_decision(engine_repository, datetime.date(2026, 12, 8), "citing", "Citing", ["vocabulary"], document_minter)
    text = citing.read_text(encoding="utf-8")
    citing.write_text(text.replace("## Decision\n", "## Decision\n\nA `consideration` document sits in its folder.\n"), encoding="utf-8")
    assert "BARE_SLUG" not in check_ids(lint(engine_repository))
    citing.write_text(text.replace("## Decision\n", "## Decision\n\nSee `conduct`.\n"), encoding="utf-8")
    assert "BARE_SLUG" in check_ids(lint(engine_repository))
