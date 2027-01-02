"""How later sealed records relate to earlier ones: targets, order, cycles, one successor, ended targets, accounting."""

import datetime
from dataclasses import replace
from pathlib import Path
from typing import Any

from convergence_engine_kernel.lint.checks import DocumentReference, DocumentSummary
from convergence_engine_kernel.lint.relationship_checks import (
    check_acyclic,
    check_not_already_ended,
    check_one_successor,
    check_relation_targets,
    check_relationships,
    check_supersession_accounted,
)
from convergence_engine_kernel.lint.repository_checks import documents_by_uuid
from convergence_engine_kernel.standings import Relationships
from tests.conftest import check_ids, fixed_uuid, lint

DAY = datetime.date(2026, 11, 25)


def document(number: int, day: int = 25, ratified: bool = True, sealed: bool = True, **relationships: tuple[int, ...]) -> DocumentSummary:
    references = tuple(
        DocumentReference(field=name, document_kind="decision", document_uuid=fixed_uuid(target, 4), document_title=f"r{target}")
        for name, targets in relationships.items()
        for target in targets
    )
    uuids: dict[str, Any] = {name: tuple(fixed_uuid(target, 4) for target in targets) for name, targets in relationships.items()}
    return DocumentSummary(
        path=f"decisions/r{number}.md",
        kind_name="decision",
        cited_as="decision",
        slug=f"r{number}",
        document_uuid=fixed_uuid(number, 4),
        title=f"r{number}",
        references=references,
        relationships=Relationships(**uuids),
        sealed=sealed,
        ratified=ratified,
        decided_on=datetime.date(2026, 11, day),
    )


def by_uuid(*documents: DocumentSummary) -> dict[str, DocumentSummary]:
    return documents_by_uuid(list(documents), [])


class TestTargets:
    def test_a_local_sealed_earlier_target_is_clean(self) -> None:
        documents = [document(1), document(2, 26, supersedes=(1,))]
        assert check_relation_targets(documents, by_uuid(*documents)) == []

    def test_a_target_in_the_pinned_kernel_is_clean(self) -> None:
        kernel = document(1)
        local = [document(2, 26, extends=(1,))]
        assert check_relation_targets(local, documents_by_uuid(local, [kernel])) == []

    def test_a_missing_or_unsealed_target_is_found(self) -> None:
        unsealed = document(1, sealed=False)
        documents = [unsealed, document(2, 26, supersedes=(1,)), document(3, 26, extends=(9,))]
        assert check_ids(check_relation_targets(documents, by_uuid(*documents))) == ["RELATION_TARGET", "RELATION_TARGET"]

    def test_a_target_in_another_workspace_is_found(self) -> None:
        reference = DocumentReference("supersedes", "decision", fixed_uuid(1, 4), "r1", workspace_uuid=fixed_uuid(50, 4))
        later = document(2, 26)
        later = replace(later, references=(reference,))
        assert check_ids(check_relation_targets([later], by_uuid(document(1), later))) == ["RELATION_TARGET"]

    def test_a_target_decided_later_is_found(self) -> None:
        documents = [document(1, 27), document(2, 26, supersedes=(1,))]
        assert check_ids(check_relation_targets(documents, by_uuid(*documents))) == ["RELATION_ORDER"]

    def test_a_target_decided_the_same_day_is_left_to_merge_order(self) -> None:
        documents = [document(1), document(2, supersedes=(1,))]
        assert check_relation_targets(documents, by_uuid(*documents)) == []

    def test_a_relationship_carries_the_target_title(self) -> None:
        later = document(2, 26, supersedes=(1,))
        target = replace(document(1), title="Renamed")
        assert check_ids(check_relation_targets([later], by_uuid(target, later))) == ["REFERENCE_TITLE"]


class TestShape:
    def test_a_cycle_is_found_on_each_document_in_it(self) -> None:
        documents = [document(1, retires=(3,)), document(2, supersedes=(1,)), document(3, extends=(2,)), document(4, extends=(1,))]
        assert [finding.path for finding in check_acyclic(documents)] == ["decisions/r1.md", "decisions/r2.md", "decisions/r3.md"]

    def test_a_document_relating_to_itself_is_a_cycle(self) -> None:
        assert check_ids(check_acyclic([document(1, revises=(1,))])) == ["RELATION_ACYCLIC"]

    def test_a_chain_is_not_a_cycle(self) -> None:
        assert check_acyclic([document(1), document(2, supersedes=(1,)), document(3, supersedes=(2,), extends=(1,))]) == []

    def test_two_successors_are_found(self) -> None:
        documents = [document(1), document(2, 26, supersedes=(1,)), document(3, 26, retires=(1,))]
        assert check_ids(check_one_successor(documents, by_uuid(*documents))) == ["ONE_SUCCESSOR"]
        assert check_one_successor(documents[:2], by_uuid(*documents)) == []


class TestEndedTargets:
    def test_relating_to_a_document_ended_earlier_is_found(self) -> None:
        documents = [document(1), document(2, 26, supersedes=(1,)), document(3, 27, extends=(1,))]
        assert check_ids(check_not_already_ended(documents, documents)) == ["RELATION_ENDED"]

    def test_a_draft_ender_or_a_same_day_ender_ends_nothing_yet(self) -> None:
        assert (
            check_not_already_ended(*[[document(1), document(2, 26, ratified=False, supersedes=(1,)), document(3, 27, extends=(1,))]] * 2)
            == []
        )
        assert check_not_already_ended(*[[document(1), document(2, 26, supersedes=(1,)), document(3, 26, extends=(1,))]] * 2) == []

    def test_carrying_forward_a_reviser_of_an_ended_document_is_allowed(self) -> None:
        documents = [document(1), document(2, 26, revises=(1,)), document(3, 27, supersedes=(1,), carries_forward=(2,))]
        assert check_not_already_ended(documents, documents) == []


class TestSupersessionAccounting:
    def test_every_in_force_reviser_and_extender_must_be_accounted_for(self) -> None:
        documents = [document(1), document(2, 26, revises=(1,)), document(3, 26, extends=(1,)), document(4, 27, supersedes=(1,))]
        assert check_ids(check_supersession_accounted(documents, documents)) == ["SUPERSESSION_ACCOUNTED", "SUPERSESSION_ACCOUNTED"]

    def test_absorbing_or_carrying_forward_accounts_for_them(self) -> None:
        documents = [
            document(1),
            document(2, 26, revises=(1,)),
            document(3, 26, extends=(1,)),
            document(4, 27, supersedes=(1, 2), carries_forward=(3,)),
        ]
        assert check_supersession_accounted(documents, documents) == []

    def test_drafts_and_ended_revisers_need_no_accounting(self) -> None:
        documents = [
            document(1),
            document(2, 26, ratified=False, revises=(1,)),
            document(3, 26, extends=(1,)),
            document(5, 26, retires=(3,)),
            document(4, 27, supersedes=(1,)),
        ]
        assert check_supersession_accounted(documents, documents) == []

    def test_carrying_forward_something_unrelated_is_found(self) -> None:
        documents = [document(1), document(2), document(4, 27, supersedes=(1,), carries_forward=(2,))]
        assert check_ids(check_supersession_accounted(documents, documents)) == ["SUPERSESSION_ACCOUNTED"]

    def test_all_relationship_checks_run_together_and_report_only_local_documents(self) -> None:
        kernel = [document(1, retires=(2,)), document(2, retires=(1,))]
        local = [document(3, 27, extends=(1,))]
        findings = check_relationships(local, kernel, documents_by_uuid(local, kernel))
        assert all(finding.path == "decisions/r3.md" for finding in findings)
        assert check_ids(findings) == ["RELATION_ENDED"]


class TestInARepository:
    def test_a_supersession_in_files_is_checked_end_to_end(self, engine_repository: Path) -> None:
        header = "scope: {scope_kind: repository-wide}\nconcerns: [vocabulary]\n"
        mark = (
            f"ratified: {{member_uuid: {fixed_uuid(70, 4)}, capability: ratify-decision, ratified_on: 2026-11-26, "
            "stated_at: 2026-11-26T12:00:00Z}"
        )
        sections = "\n## Challenge Statement\n\n## Decision\n\n## Rationale\n\n**When to revisit:** x\n\n## Options Considered\n"
        sections += "\n### One\n\n### Two\n"
        sections += "\n## Consequences\n\n## Authors and Contributors\n\n- **Authors:** `x`\n"
        registry = engine_repository / "decisions" / "registry.md"

        def write(number: int, day: int, extra: str = "") -> None:
            slug = f"2026-11-{day}-r{number}"
            identity = f"decision_uuid: {fixed_uuid(number, 4)}\ndecision_slug: {slug}\ntitle: R{number}\ndocument_schema_version: 4\n"
            front = f"{identity}{header}decided_on: 2026-11-{day}\n{mark}\n{extra}"
            (engine_repository / "decisions/2026/11").mkdir(parents=True, exist_ok=True)
            (engine_repository / "decisions/2026/11" / f"{slug}.md").write_text(f"---\n{front}---\n\n# R{number}\n{sections}")
            registry.write_text(registry.read_text() + f"| `decision:{slug}` | R{number} |\n")

        def cite(number: int, **extra: str) -> str:
            more = "".join(f", {key}: {value}" for key, value in extra.items())
            return f"{{document_kind: decision, document_uuid: {fixed_uuid(number, 4)}, document_title: R{number}{more}}}"

        write(1, 25)
        write(2, 26, f"revises: [{cite(1, section='Decision')}]\n")
        write(3, 27, f"supersedes: [{cite(1)}]\n")
        assert check_ids(lint(engine_repository)) == ["SUPERSESSION_ACCOUNTED"]
        (engine_repository / "decisions/2026/11/2026-11-27-r3.md").unlink()
        registry.write_text(registry.read_text().replace("| `decision:2026-11-27-r3` | R3 |\n", ""))
        write(3, 27, f"supersedes: [{cite(1)}]\ncarries_forward: [{cite(2)}]\n")
        assert lint(engine_repository) == []

    def test_a_decision_that_supersedes_a_document_of_another_kind_is_refused(self, engine_repository: Path) -> None:
        mark = (
            f"ratified: {{member_uuid: {fixed_uuid(70, 4)}, capability: ratify-decision, ratified_on: 2026-11-26, "
            "stated_at: 2026-11-26T12:00:00Z}"
        )
        sections = "\n## Challenge Statement\n\n## Decision\n\n## Rationale\n\n**When to revisit:** x\n\n## Options Considered\n"
        sections += "\n### One\n\n### Two\n\n## Consequences\n\n## Authors and Contributors\n\n- **Authors:** `x`\n"
        other_kind = f"{{document_kind: fact, document_uuid: {fixed_uuid(2, 4)}, document_title: F}}"
        identity = f"decision_uuid: {fixed_uuid(1, 4)}\ndecision_slug: 2026-11-25-r1\ntitle: R1\ndocument_schema_version: 4\n"
        front = f"{identity}scope: {{scope_kind: repository-wide}}\nconcerns: [vocabulary]\ndecided_on: 2026-11-25\n{mark}\n"
        (engine_repository / "decisions/2026/11").mkdir(parents=True, exist_ok=True)
        path = engine_repository / "decisions/2026/11/2026-11-25-r1.md"
        path.write_text(f"---\n{front}supersedes: [{other_kind}]\n---\n\n# R1\n{sections}")
        registry = engine_repository / "decisions" / "registry.md"
        registry.write_text(registry.read_text() + "| `decision:2026-11-25-r1` | R1 |\n")
        assert "REFERENCE_OBJECT" in check_ids(lint(engine_repository))
