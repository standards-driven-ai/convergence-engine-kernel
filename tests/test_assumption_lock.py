"""The Assumptions lock: its settings (the fill setting, the two danger settings turned on only under a member's mark,
proposing standards gaps) and its checks over the documents and over a range
(decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked)."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from convergence_engine_kernel.change_trailers.commit_checks import CommitRange, check_commits
from convergence_engine_kernel.documents.assumption_lock import (
    LOCK_DECISION_UUID,
    AssumptionState,
    RangeAssumptions,
    owner_findings,
    range_findings,
    superseded_accepted_findings,
)
from convergence_engine_kernel.group_configuration.assumption_settings import (
    GAP_FILLING_KEY,
    SETTLED_OVERTURNS_TOLD_KEY,
    UNASKED_OVERTURNS_KEY,
    UNASKED_OVERTURNS_OF_ACCEPTED_KEY,
    AssumptionSettings,
)
from convergence_engine_kernel.group_configuration.reading import kernel_options
from convergence_engine_kernel.group_configuration.settings import GroupConfiguration, group_configuration_problems
from convergence_engine_kernel.lint.config import MergePolicy
from tests.change_trailers_repository import TrailerRepository
from tests.conftest import fixed_uuid
from tests.test_assumption_links import RATIFIED, with_assumption

OWNER = fixed_uuid(51, 4)
OTHER = fixed_uuid(52, 4)
OLD = fixed_uuid(61, 4)
NEW = fixed_uuid(62, 4)
MARK = {"member_uuid": OWNER, "capability": "allow-unasked-overturns", "ratified_on": "2026-12-31", "stated_at": "2026-12-31T12:00:00Z"}
ACCEPTED = {"member_uuid": OWNER, "capability": "accept-assumption", "ratified_on": "2026-12-31", "stated_at": "2026-12-31T12:00:00Z"}
OPTIONS = kernel_options()


def configuration(files: Mapping[str, Any]) -> GroupConfiguration:
    return GroupConfiguration(OPTIONS, lambda relative: files.get(relative))


def settings(root: Mapping[str, Any] | None = None, *, mark_ok: bool = True, files: Mapping[str, Any] | None = None) -> AssumptionSettings:
    every = {"group-configuration.yaml": root or {}, **(files or {})}
    return AssumptionSettings(configuration(every), lambda _mark: [] if mark_ok else ["its grant is retired"])


def assumptions_setting(**values: Any) -> dict[str, Any]:
    return {"advanced": {"assumptions": values}}


def state(uuid: str, **fields: Any) -> AssumptionState:
    return AssumptionState(uuid, f"assumptions/2026/12/{uuid[:8]}.md", fields)


class TestTheSettings:
    def test_each_lock_setting_is_described_with_its_default(self) -> None:
        assert OPTIONS[GAP_FILLING_KEY].values == ("ask", "record") and OPTIONS[GAP_FILLING_KEY].default == "ask"
        for key in (UNASKED_OVERTURNS_KEY, UNASKED_OVERTURNS_OF_ACCEPTED_KEY):
            assert OPTIONS[key].default is False and OPTIONS[key].cascades
            assert OPTIONS[key].enabled_by_capability == "allow-unasked-overturns"
        assert OPTIONS[GAP_FILLING_KEY].enabled_by_capability is None and not OPTIONS[GAP_FILLING_KEY].cascades

    def test_a_danger_setting_turned_on_bare_is_refused(self) -> None:
        problems = group_configuration_problems(assumptions_setting(unasked_overturns=True), OPTIONS, "g.yaml", at_root=True)
        assert len(problems) == 1 and "only under a member's mark holding allow-unasked-overturns" in problems[0].message

    def test_a_danger_setting_turned_on_under_a_mark_is_accepted(self) -> None:
        value = {"value": True, "enabled_by": MARK}
        assert group_configuration_problems(assumptions_setting(unasked_overturns=value), OPTIONS, "g.yaml", at_root=True) == []

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ({"value": True, "enabled_by": {**MARK, "capability": "accept-assumption"}}, "capability must be `allow-unasked-overturns`"),
            ({"enabled_by": MARK}, "is a value, or {value, enabled_by}"),
            ({"value": True, "enabled_by": MARK, "extra": 1}, "is a value, or {value, enabled_by}"),
            ({"value": "yes", "enabled_by": MARK}, "is one of `true`, `false`"),
        ],
    )
    def test_a_malformed_turned_on_value_is_refused(self, value: Any, expected: str) -> None:
        problems = group_configuration_problems(assumptions_setting(unasked_overturns=value), OPTIONS, "g.yaml", at_root=True)
        assert len(problems) == 1 and expected in problems[0].message

    def test_off_needs_no_mark_and_an_ordinary_option_takes_no_mapping(self) -> None:
        assert group_configuration_problems(assumptions_setting(unasked_overturns=False), OPTIONS, "g.yaml", at_root=True) == []
        problems = group_configuration_problems(assumptions_setting(gap_filling={"value": "record"}), OPTIONS, "g.yaml", at_root=True)
        assert len(problems) == 1

    def test_a_subdirectory_may_set_a_danger_setting(self) -> None:
        sub = assumptions_setting(unasked_overturns={"value": True, "enabled_by": MARK})
        assert group_configuration_problems(sub, OPTIONS, "p/group-configuration.yaml", at_root=False) == []

    def test_the_fill_setting_records_only_when_set_to_record(self) -> None:
        assert not settings().records_fills()
        assert settings(assumptions_setting(gap_filling="record")).records_fills()

    def test_proposing_standards_gaps_is_read_for_the_owner_else_the_group(self) -> None:
        member_on = {"members": {OWNER: assumptions_setting(gaps_proposed_as_standard_changes=True)}}
        assert settings(member_on).proposes_standards_gaps(OWNER)
        assert not settings(member_on).proposes_standards_gaps(OTHER)
        assert settings(assumptions_setting(gaps_proposed_as_standard_changes=True)).proposes_standards_gaps(None)

    def test_a_danger_setting_is_on_only_with_an_entitled_mark_on_every_path(self) -> None:
        on = assumptions_setting(unasked_overturns={"value": True, "enabled_by": MARK})
        assert settings(on).overturns_unasked(False, ["a.md", "p/b.md"])
        assert not settings(on, mark_ok=False).overturns_unasked(False, ["a.md"])
        assert not settings(on).overturns_unasked(True, ["a.md"])  # the one for accepted Assumptions is another setting
        off_here = {"p/group-configuration.yaml": assumptions_setting(unasked_overturns=False)}
        assert not settings(on, files=off_here).overturns_unasked(False, ["a.md", "p/b.md"])  # the stricter value applies
        assert settings(on, files=off_here).overturns_unasked(False, ["a.md"])

    def test_a_members_own_danger_setting_never_counts(self) -> None:
        member_on = {"members": {OWNER: assumptions_setting(unasked_overturns={"value": True, "enabled_by": MARK})}}
        assert not settings(member_on).overturns_unasked(False, [])

    def test_unreadable_settings_take_every_default(self) -> None:
        unread = AssumptionSettings(None, lambda _mark: [])
        assert not unread.records_fills() and not unread.overturns_unasked(False, []) and not unread.tells_settled_overturns()


class TestTheDocumentChecks:
    def test_an_accepting_mark_must_be_the_owners(self) -> None:
        assert owner_findings([state(OLD, answer_owned_by_member_uuid=OWNER, ratified=ACCEPTED)]) == []
        found = owner_findings([state(OLD, answer_owned_by_member_uuid=OTHER, ratified=ACCEPTED)])
        assert [finding.check_id for finding in found] == ["ASSUMPTION_OWNER_MATCH"]

    def test_no_owner_or_no_mark_has_nothing_to_match(self) -> None:
        assert owner_findings([state(OLD, ratified=ACCEPTED), state(NEW, answer_owned_by_member_uuid=OTHER)]) == []

    def supersedes(self) -> list[dict[str, str]]:
        return [{"document_kind": "assumption", "document_uuid": OLD, "document_title": "Old"}]

    def test_an_accepted_assumptions_replacement_must_be_accepted(self) -> None:
        documents = {OLD: state(OLD, ratified=ACCEPTED), NEW: state(NEW, supersedes=self.supersedes())}
        found = superseded_accepted_findings(documents, lambda _uuid: False)
        assert [(finding.check_id, finding.path) for finding in found] == [("ASSUMPTION_SUPERSEDED_ACCEPTED", documents[NEW].path)]

    def test_an_accepted_replacement_or_the_danger_setting_passes(self) -> None:
        documents = {OLD: state(OLD, ratified=ACCEPTED), NEW: state(NEW, supersedes=self.supersedes(), ratified=ACCEPTED)}
        assert superseded_accepted_findings(documents, lambda _uuid: False) == []
        documents[NEW] = state(NEW, supersedes=self.supersedes())
        assert superseded_accepted_findings(documents, lambda uuid: uuid == OLD) == []

    def test_replacing_one_nobody_accepted_is_not_this_checks(self) -> None:
        documents = {OLD: state(OLD), NEW: state(NEW, supersedes=self.supersedes())}
        assert superseded_accepted_findings(documents, lambda _uuid: False) == []


SUPERSEDES_OLD = [{"document_kind": "assumption", "document_uuid": OLD, "document_title": "Old"}]
ADOPTING = [{"document_kind": "decision", "document_uuid": fixed_uuid(70, 7)}]
SETTLED_TEXT = (
    "## Assumption\n\n`dynamodb-item-design#split-by-update-rate` gives one answer on "
    "`docs/design/rates.md`: the two parts change five times apart, so the schema is split.\n"
)


def checked(
    base: dict[str, AssumptionState],
    head: dict[str, AssumptionState],
    setting: AssumptionSettings | None = None,
    asks: tuple[dict[str, Any], ...] = (),
    altered: dict[str, tuple[str, ...]] | None = None,
    paths: dict[str, list[str]] | None = None,
) -> list[tuple[str, str]]:
    asked: list[list[str]] = []

    def danger_paths(uuids: list[str]) -> dict[str, list[str]]:
        asked.append(uuids)
        return paths or {}

    findings = range_findings(RangeAssumptions(base, head, asks, altered or {}), setting or settings(), danger_paths)
    return [(finding.check_id, finding.path.split("/")[-1]) for finding in findings]


class TestTheRangeChecks:
    def test_a_live_assumption_deleted_is_reported(self) -> None:
        assert checked({OLD: state(OLD)}, {}) == [("ASSUMPTION_LIVE_KEPT", f"{OLD[:8]}.md")]

    def test_one_added_and_removed_in_flight_is_free(self) -> None:
        assert checked({}, {}) == [] and checked({}, {NEW: state(NEW)}) == []

    def test_a_replacement_without_the_owners_agreement_is_reported(self) -> None:
        head = {OLD: state(OLD), NEW: state(NEW, supersedes=SUPERSEDES_OLD)}
        assert checked({OLD: state(OLD)}, head) == [("ASSUMPTION_OVERTURN_ASKED", f"{OLD[:8]}.md")]

    def test_an_altering_change_is_an_overturn_too(self) -> None:
        assert checked({OLD: state(OLD)}, {OLD: state(OLD)}, altered={OLD: ("c",)}) == [("ASSUMPTION_OVERTURN_ASKED", f"{OLD[:8]}.md")]

    def test_the_owners_agreement_passes(self) -> None:
        head = {OLD: state(OLD, overturned={"agreed": True}), NEW: state(NEW, supersedes=SUPERSEDES_OLD)}
        assert checked({OLD: state(OLD)}, head) == []

    def test_dont_ask_again_on_it_or_one_it_replaced_lets_it_be_told(self) -> None:
        older = fixed_uuid(60, 4)
        base = {older: state(older), OLD: state(OLD, supersedes=[{"document_kind": "assumption", "document_uuid": older}])}
        head = {**base, NEW: state(NEW, supersedes=SUPERSEDES_OLD)}
        ask = {"answered": {"answer": "do-not-ask-again"}, "cites_assumptions": [{"document_kind": "assumption", "document_uuid": older}]}
        assert checked(base, head, asks=(ask,)) == []
        other_answer = {**ask, "answered": {"answer": "no-view"}}
        assert checked(base, head, asks=(other_answer,)) == [("ASSUMPTION_OVERTURN_ASKED", f"{OLD[:8]}.md")]

    def test_the_danger_setting_lets_it_be_told_read_on_its_files(self) -> None:
        head = {OLD: state(OLD), NEW: state(NEW, supersedes=SUPERSEDES_OLD)}
        on = settings(files={"p/group-configuration.yaml": assumptions_setting(unasked_overturns={"value": True, "enabled_by": MARK})})
        assert checked({OLD: state(OLD)}, head, on, paths={OLD: ["p/a.md"]}) == []
        assert checked({OLD: state(OLD)}, head, on, paths={OLD: ["p/a.md", "q/b.md"]}) == [("ASSUMPTION_OVERTURN_ASKED", f"{OLD[:8]}.md")]

    def test_the_setting_for_unaccepted_never_reaches_an_accepted_one(self) -> None:
        unasked = settings(assumptions_setting(unasked_overturns={"value": True, "enabled_by": MARK}))
        base = {OLD: state(OLD, ratified=ACCEPTED)}
        head = {**base, NEW: state(NEW, supersedes=SUPERSEDES_OLD)}
        assert checked(base, head, unasked) == [("ASSUMPTION_OVERTURN_ASKED", f"{OLD[:8]}.md")]
        accepted_on = settings(assumptions_setting(unasked_overturns_of_accepted={"value": True, "enabled_by": MARK}))
        assert checked(base, head, accepted_on) == []

    def told_replacement(self, permitted_by: list[dict[str, Any]] | None = None, body: str | None = None) -> AssumptionState:
        fields = {"supersedes": SUPERSEDES_OLD, "permitted_by": ADOPTING if permitted_by is None else permitted_by}
        return AssumptionState(NEW, f"assumptions/2026/12/{NEW[:8]}.md", fields, SETTLED_TEXT if body is None else body)

    def test_a_settled_overturn_is_told_only_where_the_group_turns_it_on_and_never_for_an_accepted_one(self) -> None:
        told = settings(assumptions_setting(settled_overturns_told=True))
        head = {OLD: state(OLD), NEW: self.told_replacement()}
        assert checked({OLD: state(OLD)}, head, told) == []
        assert checked({OLD: state(OLD)}, head) == [("ASSUMPTION_OVERTURN_ASKED", f"{OLD[:8]}.md")]
        accepted = {OLD: state(OLD, ratified=ACCEPTED)}
        assert checked(accepted, {**accepted, NEW: head[NEW]}, told) == [("ASSUMPTION_OVERTURN_ASKED", f"{OLD[:8]}.md")]
        assert SETTLED_OVERTURNS_TOLD_KEY in OPTIONS

    @pytest.mark.parametrize(
        ("permitted_by", "body"),
        [
            ([], None),
            ([{"document_kind": "decision", "document_uuid": LOCK_DECISION_UUID}], None),
            ([{"document_kind": "backlog_item", "document_uuid": fixed_uuid(71, 7)}], None),
            (None, "## Assumption\n\nThe rates on `docs/design/rates.md` are five times apart, so the schema is split.\n"),
            (None, "## Assumption\n\n`dynamodb-item-design#split-by-update-rate` says to split at five times apart.\n"),
        ],
        ids=["no-decision", "the-lock-decision", "not-a-decision", "no-statement", "no-fact"],
    )
    def test_a_told_overturn_under_a_standard_must_show_its_decision_statement_and_fact(
        self, permitted_by: list[dict[str, Any]] | None, body: str | None
    ) -> None:
        told = settings(assumptions_setting(settled_overturns_told=True))
        head = {OLD: state(OLD), NEW: self.told_replacement(permitted_by, body)}
        assert ("ASSUMPTION_OVERTURN_ASKED", f"{OLD[:8]}.md") in checked({OLD: state(OLD)}, head, told)

    def test_a_fact_may_be_cited_to_a_document(self) -> None:
        told = settings(assumptions_setting(settled_overturns_told=True))
        body = "`dynamodb-item-design#split-by-update-rate` on the rates `decision:2026-12-30-member-rates`: split.\n"
        head = {OLD: state(OLD), NEW: self.told_replacement(body=body)}
        assert checked({OLD: state(OLD)}, head, told) == []

    def test_a_fill_recorded_without_asking_needs_document_and_no_loss(self) -> None:
        lock = [{"document_kind": "decision", "document_uuid": LOCK_DECISION_UUID}]
        head = {NEW: state(NEW, permitted_by=lock, losses_if_wrong=["none"])}
        assert checked({}, head) == [("ASSUMPTION_FILL", f"{NEW[:8]}.md")]
        recording = settings(assumptions_setting(gap_filling="record"))
        assert checked({}, head, recording) == []
        lossy = {NEW: state(NEW, permitted_by=lock, losses_if_wrong=["privacy"])}
        assert checked({}, lossy, recording) == [("ASSUMPTION_FILL", f"{NEW[:8]}.md")]

    def test_a_standards_gap_is_refused_where_its_owner_proposes_standard_changes(self) -> None:
        proposing = settings({"members": {OWNER: assumptions_setting(gaps_proposed_as_standard_changes=True)}})
        gap = {NEW: state(NEW, gap_kind="missing-standard", answer_owned_by_member_uuid=OWNER)}
        assert checked({}, gap, proposing) == [("ASSUMPTION_STANDARDS_GAP", f"{NEW[:8]}.md")]
        assert checked({}, gap) == []
        request_gap = {NEW: state(NEW, gap_kind="missing-requirement", answer_owned_by_member_uuid=OWNER)}
        assert checked({}, request_gap, proposing) == []
        assert checked({NEW: gap[NEW]}, gap, proposing) == []  # a live one predating the setting is not reopened


class TestEngineLintCommits:
    def _branch(self, tmp_path: Path) -> TrailerRepository:
        repository = TrailerRepository(tmp_path, {"changes_required": True})
        with_assumption(repository)
        repository.commit("start", "--no-verify")
        repository.git("checkout", "-q", "-b", "work")
        repository.write_change(1, "first", extra=RATIFIED)
        repository.commit("record")
        repository.select(1)
        return repository

    def check(self, repository: TrailerRepository) -> list[str]:
        policy = MergePolicy(changes_required=True)
        return [finding.check_id for finding in check_commits(repository.root, CommitRange("main", "HEAD", False), policy, frozenset())]

    def test_deleting_a_live_assumption_is_reported(self, tmp_path: Path) -> None:
        repository = self._branch(tmp_path)
        repository.git("rm", "-q", "-r", "assumptions")
        repository.commit("drop it", "--no-verify")
        assert "ASSUMPTION_LIVE_KEPT" in self.check(repository)

    def test_a_branch_leaving_live_assumptions_alone_is_not(self, tmp_path: Path) -> None:
        repository = self._branch(tmp_path)
        repository.write("src/a.py", "LIMIT = 5\n")
        repository.commit("code")
        assert not {"ASSUMPTION_LIVE_KEPT", "ASSUMPTION_OVERTURN_ASKED"} & set(self.check(repository))

    def _told_replacement(self, repository: TrailerRepository, cites: str, monkeypatch: pytest.MonkeyPatch) -> None:
        from convergence_engine_kernel.group_configuration import assumption_settings
        from tests.test_assumption_links import ASSUMPTION, assumption_text

        told = settings(assumptions_setting(settled_overturns_told=True))
        monkeypatch.setattr(assumption_settings, "group_assumption_settings", lambda _root: told)
        header = assumption_text(NEW, "a-split").split("\n---\n", 1)[0]
        repository.write(
            "assumptions/2026/12/2026-12-31-a-split.md",
            header
            + f"\nsupersedes: [{{document_kind: assumption, document_uuid: {ASSUMPTION}}}]\n"
            + f"permitted_by: [{{document_kind: decision, document_uuid: {fixed_uuid(70, 7)}}}]\n---\n\n# a-split\n\n{cites}\n",
        )
        repository.commit("replace it", "--no-verify")

    def test_a_told_overturn_is_read_from_the_replacements_text(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        repository = self._branch(tmp_path)
        self._told_replacement(repository, "`dynamodb-item-design#split-by-update-rate` on `docs/design/rates.md`: split.", monkeypatch)
        assert "ASSUMPTION_OVERTURN_ASKED" not in self.check(repository)

    def test_a_told_overturn_citing_no_statement_is_reported(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        repository = self._branch(tmp_path)
        self._told_replacement(repository, "The rates on `docs/design/rates.md` are five times apart: split.", monkeypatch)
        assert "ASSUMPTION_OVERTURN_ASKED" in self.check(repository)
