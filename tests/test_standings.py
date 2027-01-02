"""compute_standings: each rule, in order, and the notes beside a standing."""

import datetime

from convergence_engine_kernel.standings import Relationships, SealedRecord, Standing, compute_standings
from tests.conftest import fixed_uuid

A, B, C, D, E = (fixed_uuid(number, 4) for number in range(1, 6))
TODAY = datetime.date(2026, 11, 27)


def marked(document_uuid: str, **relationships: tuple[str, ...]) -> SealedRecord:
    return SealedRecord(document_uuid=document_uuid, ratified=True, relationships=Relationships(**relationships))


def standing_of(documents: list[SealedRecord], document_uuid: str, today: datetime.date | None = None) -> Standing:
    return compute_standings(documents, today)[document_uuid].standing


class TestRules:
    def test_an_unmarked_document_is_a_draft(self) -> None:
        assert standing_of([SealedRecord(A, ratified=False)], A) is Standing.DRAFT

    def test_a_marked_document_not_on_the_default_branch_is_a_draft(self) -> None:
        assert standing_of([SealedRecord(A, ratified=True, on_default_branch=False)], A) is Standing.DRAFT

    def test_a_marked_document_nothing_ends_is_active(self) -> None:
        assert standing_of([marked(A)], A) is Standing.ACTIVE

    def test_a_document_retired_by_a_document_in_force_is_retired(self) -> None:
        assert standing_of([marked(A), marked(B, retires=(A,))], A) is Standing.RETIRED

    def test_a_document_superseded_by_a_document_in_force_is_superseded(self) -> None:
        assert standing_of([marked(A), marked(B, supersedes=(A,))], A) is Standing.SUPERSEDED

    def test_retirement_wins_over_supersession(self) -> None:
        assert standing_of([marked(A), marked(B, supersedes=(A,)), marked(C, retires=(A,))], A) is Standing.RETIRED

    def test_a_draft_successor_ends_nothing(self) -> None:
        draft = SealedRecord(B, ratified=False, relationships=Relationships(supersedes=(A,)))
        assert standing_of([marked(A), draft], A) is Standing.ACTIVE

    def test_a_draft_successor_is_noted_as_a_replacement_pending(self) -> None:
        draft = SealedRecord(B, ratified=False, relationships=Relationships(supersedes=(A,)))
        assert compute_standings([marked(A), draft])[A].replacements_pending == (B,)

    def test_a_successor_in_force_is_no_replacement_pending(self) -> None:
        reports = compute_standings([marked(A), marked(B, supersedes=(A,))])
        assert reports[A].replacements_pending == () and reports[A].ended_by == (B,)

    def test_a_draft_stays_a_draft_even_when_superseded(self) -> None:
        assert standing_of([SealedRecord(A, ratified=False), marked(B, supersedes=(A,))], A) is Standing.DRAFT

    def test_expiry_is_computed_only_when_today_is_given(self) -> None:
        document = SealedRecord(A, ratified=True, expires_on=datetime.date(2026, 11, 26))
        assert standing_of([document], A) is Standing.ACTIVE
        assert standing_of([document], A, TODAY) is Standing.EXPIRED
        assert standing_of([document], A, datetime.date(2026, 11, 26)) is Standing.ACTIVE

    def test_ending_a_successor_never_revives_what_it_replaced(self) -> None:
        documents = [marked(A), marked(B, supersedes=(A,)), marked(C, retires=(B,))]
        assert standing_of(documents, A) is Standing.SUPERSEDED
        assert standing_of(documents, B) is Standing.RETIRED


class TestNotes:
    def test_revisers_extenders_and_enders_are_listed(self) -> None:
        documents = [marked(A), marked(B, revises=(A,)), marked(C, extends=(A,)), SealedRecord(D, False, Relationships(revises=(A,)))]
        report = compute_standings(documents)[A]
        assert report.revised_by == (B,) and report.extended_by == (C,) and report.ended_by == ()

    def test_the_head_of_a_supersession_chain_is_shown(self) -> None:
        documents = [marked(A), marked(B, supersedes=(A,)), marked(C, supersedes=(B,))]
        reports = compute_standings(documents)
        assert reports[A].chain_head == C and reports[B].chain_head == C and reports[C].chain_head is None
        assert reports[A].ended_by == (B,)

    def test_a_cycle_does_not_loop(self) -> None:
        reports = compute_standings([marked(A, supersedes=(B,)), marked(B, supersedes=(A,))])
        assert reports[A].chain_head in (A, B)

    def test_a_reviser_of_a_superseded_document_is_marked_target_superseded(self) -> None:
        documents = [marked(A), marked(B, revises=(A,)), marked(C, supersedes=(A,))]
        assert compute_standings(documents)[B].target_superseded

    def test_a_carried_forward_reviser_is_not_target_superseded(self) -> None:
        documents = [marked(A), marked(B, revises=(A,)), marked(C, supersedes=(A,), carries_forward=(B,))]
        report = compute_standings(documents)[B]
        assert not report.target_superseded and report.carried_forward_by == C
        assert report.standing is Standing.ACTIVE

    def test_a_reviser_of_an_active_document_is_not_target_superseded(self) -> None:
        assert not compute_standings([marked(A), marked(B, extends=(A,))])[B].target_superseded

    def test_relationships_list_every_target(self) -> None:
        relationships = Relationships(supersedes=(A,), revises=(B,), extends=(C,), retires=(D,), carries_forward=(E,))
        assert relationships.targets() == (A, B, C, D, E)
