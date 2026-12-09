"""Retired names (decision:2026-12-09-retired-names-are-listed-and-lint-refuses-them): the kernel lists each name it
retired, and lint flags one in a record for 30 days after it was retired."""

import copy
import datetime
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from convergence_engine_kernel.declarations import check_declaration
from convergence_engine_kernel.lint.checks import RecordSummary
from convergence_engine_kernel.lint.config import read_config
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.lint.retired_name_checks import check_retired_names, retired_names_in_force
from convergence_engine_kernel.lint.runner import _check_retired_names, kernel_vocabularies, lint_repository
from convergence_engine_kernel.record_kinds import RetiredName, kernel_kinds, kernel_retired_names
from convergence_engine_kernel.records.create import create_decision
from tests.test_declarations import a_kind, kernel_raw

RETIRED_ON = datetime.date(2026, 12, 8)
WITHIN = datetime.date(2026, 12, 10)
EXPIRED = datetime.date(2027, 1, 7)  # 30 days after RETIRED_ON
OUTWEIGHS = RetiredName(retired="outweighs", replacement="principles_set_aside", retired_on=RETIRED_ON)
IN_FORCE = {"outweighs": "principles_set_aside"}


def a_record(header: str = "", body: str = "") -> str:
    return f"---\nguideline_uuid: x\ntitle: T\n{header}---\n\n# T\n\n{body}"


class TestTheKernelList:
    def test_seeded_with_the_kernels_renames(self) -> None:
        retired = {name.retired: name.replacement for name in kernel_retired_names()}
        assert retired["outweighs"] == "principles_set_aside"
        assert retired["backed_by_decisions"] == "governed_by"

    def test_no_kind_still_declares_a_retired_name(self) -> None:
        declared = {field for kind in kernel_raw()["kinds"] for field in kind["fields"]}
        assert not declared & {name.retired for name in kernel_retired_names()}


class TestTheDeclaration:
    def with_retired(self, *entries: Any) -> list[str]:
        raw = copy.deepcopy(kernel_raw())
        raw["retired_names"] = list(entries)
        return [problem.message for problem in check_declaration(raw)]

    def entry(self, **changes: Any) -> dict[str, Any]:
        return {"retired": "outweighs", "replacement": "principles_set_aside", "retired_on": RETIRED_ON, **changes}

    def test_a_well_formed_list_passes(self) -> None:
        assert self.with_retired(self.entry(), self.entry(retired="one-per-sub-value", replacement="one-per-variant")) == []

    @pytest.mark.parametrize(
        "entry",
        [
            {"retired": "outweighs", "replacement": "principles_set_aside"},
            {"retired": "outweighs", "replacement": "outweighs", "retired_on": RETIRED_ON},
            {"retired": "Outweighs", "replacement": "principles_set_aside", "retired_on": RETIRED_ON},
            {"retired": "outweighs", "replacement": "principles_set_aside", "retired_on": "2026-12-08"},
            {"retired": "outweighs", "replacement": "principles_set_aside", "retired_on": RETIRED_ON, "note": "x"},
        ],
    )
    def test_a_malformed_entry_is_refused(self, entry: dict[str, Any]) -> None:
        assert any("a retired name holds exactly" in message for message in self.with_retired(entry))

    def test_an_empty_list_is_refused(self) -> None:
        assert self.with_retired() == ["retired_names is a non-empty list of {retired, replacement, retired_on}"]

    def test_a_name_listed_twice_is_refused(self) -> None:
        assert any("more than once" in message for message in self.with_retired(self.entry(), self.entry()))

    def test_a_name_still_declared_as_a_field_is_refused(self) -> None:
        assert any("still declared as a field" in message for message in self.with_retired(self.entry(retired="governed_by")))

    def test_only_the_kernel_lists_retired_names(self) -> None:
        raw = {"kinds": [a_kind()], "retired_names": [self.entry()]}
        problems = check_declaration(raw, kernel_raw()["kinds"], specialized=True)
        assert next(problem.message for problem in problems).startswith("a declaration holds exactly kinds")


class TestExpiry:
    def test_in_force_within_30_days(self) -> None:
        assert retired_names_in_force([OUTWEIGHS], RETIRED_ON) == IN_FORCE
        assert retired_names_in_force([OUTWEIGHS], EXPIRED - datetime.timedelta(days=1)) == IN_FORCE

    def test_expired_30_days_after_it_was_retired(self) -> None:
        assert retired_names_in_force([OUTWEIGHS], EXPIRED) == {}

    def test_each_name_expires_on_its_own_date(self) -> None:
        later = RetiredName(retired="stack", replacement="ecosystem", retired_on=datetime.date(2026, 12, 20))
        assert retired_names_in_force([OUTWEIGHS, later], EXPIRED) == {"stack": "ecosystem"}


class TestOneRecord:
    def test_a_header_key_is_flagged_with_its_replacement(self) -> None:
        assert check_retired_names("g.md", a_record(header="outweighs: []\n"), IN_FORCE) == [
            Finding("RETIRED_NAME", "g.md", "the header names `outweighs`, a retired name; use `principles_set_aside`")
        ]

    def test_a_nested_header_key_is_flagged(self) -> None:
        assert len(check_retired_names("g.md", a_record(header="extra: [{outweighs: x}]\n"), IN_FORCE)) == 1

    def test_a_code_span_is_flagged_at_its_line(self) -> None:
        findings = check_retired_names("g.md", a_record(body="A Decision names it in `outweighs`.\n"), IN_FORCE)
        assert [finding.message for finding in findings] == ["line 8 names `outweighs`, a retired name; use `principles_set_aside`"]

    def test_a_code_span_with_a_value_is_flagged(self) -> None:
        assert len(check_retired_names("g.md", a_record(body="Write `outweighs: [x]`.\n"), IN_FORCE)) == 1

    @pytest.mark.parametrize(
        "body",
        [
            "A benefit that outweighs its cost is the plain word.\n",
            "Name it in `principles_set_aside`.\n",
            "```\noutweighs: []\n```\n",
            "The `outweighs_more` field is another name.\n",
        ],
    )
    def test_the_word_its_replacement_a_fence_and_a_longer_name_pass(self, body: str) -> None:
        assert check_retired_names("g.md", a_record(body=body), IN_FORCE) == []

    def test_an_expired_or_unlisted_name_passes(self) -> None:
        assert check_retired_names("g.md", a_record(header="outweighs: []\n", body="`outweighs`\n"), {}) == []


class TestLint:
    @pytest.fixture
    def decision(self, engine_repository: Path, record_minter: Callable[[], str]) -> Path:
        path = create_decision(engine_repository, RETIRED_ON, "set-aside", "Set aside", ["vocabulary"], mint=record_minter)
        path.write_text(path.read_text(encoding="utf-8") + "\nIt names the principle in `outweighs`.\n", encoding="utf-8")
        return path

    def retired(self, root: Path, today: datetime.date) -> list[Finding]:
        kinds = kernel_kinds()
        findings = lint_repository(root, read_config(root, kinds), kernel_vocabularies(kinds), kinds=kinds, today=today)
        return [finding for finding in findings if finding.check_id == "RETIRED_NAME"]

    def test_an_unratified_record_is_flagged_while_the_name_is_in_force(self, engine_repository: Path, decision: Path) -> None:
        findings = self.retired(engine_repository, WITHIN)
        assert [finding.path for finding in findings] == [decision.relative_to(engine_repository).as_posix()]

    def test_an_expired_name_is_no_longer_flagged(self, engine_repository: Path, decision: Path) -> None:
        assert self.retired(engine_repository, EXPIRED) == []

    def test_a_ratified_sealed_record_is_history(self) -> None:
        text = a_record(body="`outweighs`\n")
        summaries = [
            RecordSummary(
                path=path, kind_name="decision", cited_as="decision", slug=path, record_uuid=path, sealed=sealed, ratified=ratified
            )
            for path, sealed, ratified in (("signed.md", True, True), ("draft.md", True, False), ("living.md", False, False))
        ]
        texts = {summary.path: text for summary in summaries}
        assert [finding.path for finding in _check_retired_names(texts, summaries, WITHIN)] == ["draft.md", "living.md"]
