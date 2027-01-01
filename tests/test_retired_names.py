"""Retired names (decision:2026-12-09-retired-names-are-listed-and-lint-refuses-them): the kernel, an engine and a
standard module list each name they retired, and lint flags one in a record for 30 days after it was retired."""

import copy
import datetime
from collections.abc import Callable
from pathlib import Path
from typing import Any, ClassVar

import pytest
import yaml

from convergence_engine_kernel.declarations import check_declaration
from convergence_engine_kernel.lint.checks import RecordSummary
from convergence_engine_kernel.lint.config import read_config
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.lint.retired_name_checks import check_retired_names, retired_names_in_force
from convergence_engine_kernel.lint.runner import (
    _check_retired_names,
    _retired_names_here,
    kernel_vocabularies,
    lint_repository,
    vocabularies_for,
)
from convergence_engine_kernel.modules.loading import LoadedModules, load_selected_modules, no_modules
from convergence_engine_kernel.record_kinds import ExtensionDeclaration, RetiredName, kernel_kinds, kernel_retired_names
from convergence_engine_kernel.records.create import create_decision
from tests.test_declarations import a_kind, kernel_raw
from tests.test_engine_kinds import declare, govern, posture_kind, write_posture

RETIRED_ON = datetime.date(2026, 12, 8)
WITHIN = datetime.date(2026, 12, 10)
EXPIRED = datetime.date(2027, 1, 7)  # 30 days after RETIRED_ON
OUTWEIGHS = RetiredName(retired="outweighs", replacement="principles_set_aside", retired_on=RETIRED_ON)
IN_FORCE = {"outweighs": OUTWEIGHS}
COMPOUND = RetiredName(retired="backed_by_decisions", replacement="governed_by", retired_on=RETIRED_ON)
HYPHENATED = RetiredName(retired="one-per-sub-value", replacement="one-per-variant", retired_on=RETIRED_ON)
IN_PROSE = RetiredName(retired="outweighs", replacement="principles_set_aside", retired_on=RETIRED_ON, prose=True)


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
        compound = self.entry(retired="one-per-sub-value", replacement="one-per-variant")
        assert self.with_retired(self.entry(prose=True), compound, self.entry(retired="stance", prose=False)) == []

    @pytest.mark.parametrize(
        "entry",
        [
            {"retired": "outweighs", "replacement": "principles_set_aside"},
            {"retired": "outweighs", "replacement": "outweighs", "retired_on": RETIRED_ON},
            {"retired": "Outweighs", "replacement": "principles_set_aside", "retired_on": RETIRED_ON},
            {"retired": "outweighs", "replacement": "principles_set_aside", "retired_on": "2026-12-08"},
            {"retired": "outweighs", "replacement": "principles_set_aside", "retired_on": RETIRED_ON, "note": "x"},
            {"retired": "outweighs", "replacement": "principles_set_aside", "retired_on": RETIRED_ON, "prose": "yes"},
        ],
    )
    def test_a_malformed_entry_is_refused(self, entry: dict[str, Any]) -> None:
        assert any("a retired name holds exactly" in message for message in self.with_retired(entry))

    def test_an_empty_list_is_refused(self) -> None:
        assert self.with_retired() == ["retired_names is a non-empty list of {retired, replacement, retired_on, optionally prose}"]

    def test_prose_on_a_compound_name_is_refused(self) -> None:
        messages = self.with_retired(self.entry(retired="backed_by_decisions", replacement="governed_by", prose=True))
        assert messages == ["retired name `backed_by_decisions` is compound, so it is always checked in prose: drop `prose`"]

    def test_a_name_listed_twice_is_refused(self) -> None:
        assert any("more than once" in message for message in self.with_retired(self.entry(), self.entry()))

    def test_a_name_still_declared_as_a_field_is_refused(self) -> None:
        assert any("still declared as a field" in message for message in self.with_retired(self.entry(retired="governed_by")))

    def test_an_extension_lists_its_own_retired_names(self) -> None:
        raw = {"kinds": [a_kind()], "retired_names": [self.entry(retired="ruling_weight", replacement="ruling_strength")]}
        assert check_declaration(raw, kernel_raw()["kinds"], specialized=True) == []

    def test_an_extension_cannot_retire_a_field_still_declared(self) -> None:
        raw = {"kinds": [a_kind()], "retired_names": [self.entry(retired="governed_by")]}
        messages = [problem.message for problem in check_declaration(raw, kernel_raw()["kinds"], specialized=True)]
        assert messages == ["retired name `governed_by` is still declared as a field"]

    def test_a_declaration_holds_nothing_else(self) -> None:
        raw = {"kinds": [a_kind()], "renamed": []}
        problems = check_declaration(raw, kernel_raw()["kinds"], specialized=True)
        assert [problem.message.split(";")[0] for problem in problems] == [
            "a declaration holds kinds, and optionally retired_names, not kinds, renamed"
        ]


class TestExpiry:
    def test_in_force_within_30_days(self) -> None:
        assert retired_names_in_force([OUTWEIGHS], RETIRED_ON) == IN_FORCE
        assert retired_names_in_force([OUTWEIGHS], EXPIRED - datetime.timedelta(days=1)) == IN_FORCE

    def test_expired_30_days_after_it_was_retired(self) -> None:
        assert retired_names_in_force([OUTWEIGHS], EXPIRED) == {}

    def test_each_name_expires_on_its_own_date(self) -> None:
        later = RetiredName(retired="stack", replacement="ecosystem", retired_on=datetime.date(2026, 12, 20))
        assert retired_names_in_force([OUTWEIGHS, later], EXPIRED) == {"stack": later}

    def test_a_name_listed_twice_is_read_from_the_first(self) -> None:
        again = RetiredName(retired="outweighs", replacement="set_aside", retired_on=RETIRED_ON)
        assert retired_names_in_force([OUTWEIGHS, again], WITHIN) == IN_FORCE

    def test_an_expired_first_listing_gives_way_to_one_in_force(self) -> None:
        later = RetiredName(retired="outweighs", replacement="set_aside", retired_on=datetime.date(2026, 12, 20))
        assert retired_names_in_force([OUTWEIGHS, later], EXPIRED) == {"outweighs": later}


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


class TestProse:
    """A compound retired name cannot be an ordinary word, so it fails in prose; a single word fails there only when its
    entry says `prose: true`."""

    def messages(self, body: str, *retired: RetiredName) -> list[str]:
        in_force = {name.retired: name for name in retired}
        return [finding.message for finding in check_retired_names("g.md", a_record(body=body), in_force)]

    def test_a_compound_name_in_prose_fails(self) -> None:
        assert self.messages("A standard names them in backed_by_decisions.\n", COMPOUND) == [
            "line 8, in prose, names `backed_by_decisions`, a retired name; use `governed_by`"
        ]

    def test_a_hyphenated_name_in_prose_fails(self) -> None:
        assert len(self.messages("Each one-per-sub-value row.\n", HYPHENATED)) == 1

    def test_a_compound_name_fails_whatever_its_case(self) -> None:
        assert len(self.messages("Backed_By_Decisions is gone.\n", COMPOUND)) == 1

    def test_each_use_in_prose_is_a_finding(self) -> None:
        assert len(self.messages("backed_by_decisions, then backed_by_decisions.\n", COMPOUND)) == 2

    def test_an_ordinary_word_in_prose_passes(self) -> None:
        assert self.messages("A benefit that outweighs its cost.\n", OUTWEIGHS) == []

    def test_prose_true_makes_a_single_word_fail_in_prose(self) -> None:
        assert self.messages("A benefit that Outweighs its cost.\n", IN_PROSE) == [
            "line 8, in prose, names `outweighs`, a retired name; use `principles_set_aside`"
        ]

    @pytest.mark.parametrize(
        "body",
        [
            "The not_backed_by_decisions field is another name.\n",
            "The backed_by_decisions_list field is another name.\n",
            "Each one-per-sub-value-set row.\n",
            "```\nbacked_by_decisions: []\n```\n",
            "Name it in governed_by.\n",
        ],
    )
    def test_a_longer_name_a_fence_and_the_replacement_pass(self, body: str) -> None:
        assert self.messages(body, COMPOUND, HYPHENATED) == []

    def test_a_code_span_is_one_finding_not_two(self) -> None:
        assert self.messages("Name it in `backed_by_decisions`.\n", COMPOUND) == [
            "line 8 names `backed_by_decisions`, a retired name; use `governed_by`"
        ]

    def test_a_code_span_that_holds_more_than_the_name_passes(self) -> None:
        assert self.messages("Run `grep backed_by_decisions`.\n", COMPOUND) == []


class TestExtensions:
    """An engine's or a standard module's declaration lists its own retired names, which lint reads beside the kernel's
    wherever that declaration is in force."""

    RULING_WEIGHT: ClassVar[dict[str, Any]] = {"retired": "ruling_weight", "replacement": "ruling_strength", "retired_on": RETIRED_ON}

    def test_the_kernels_names_come_first_then_each_declaration_in_force(self) -> None:
        selected = ExtensionDeclaration(label="standard module rulings", raw={"kinds": [], "retired_names": [self.RULING_WEIGHT]})
        own = ExtensionDeclaration(label="record-kinds.yaml", raw={"kinds": []})
        held = {"kinds": [], "retired_names": [{**self.RULING_WEIGHT, "retired": "held_name"}]}
        modules = LoadedModules(modules=(), kinds=kernel_kinds(), declarations=(selected, own))
        names = [name.retired for name in _retired_names_here(modules, [held])]
        assert names == [*(name.retired for name in kernel_retired_names()), "ruling_weight", "held_name"]

    def test_with_no_extension_only_the_kernels_names(self) -> None:
        assert _retired_names_here(no_modules(), []) == list(kernel_retired_names())

    @pytest.fixture
    def engine_retiring_a_name(self, engine_repository: Path) -> Path:
        declare(engine_repository, posture_kind())
        raw = yaml.safe_load((engine_repository / "record-kinds.yaml").read_text(encoding="utf-8"))
        raw["retired_names"] = [{"retired": "posture_level", "replacement": "standing", "retired_on": RETIRED_ON}]
        (engine_repository / "record-kinds.yaml").write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
        govern(engine_repository, "postures")
        write_posture(engine_repository, body="## Posture\n\nSet its posture_level.\n")
        return engine_repository

    def retired(self, root: Path) -> list[Finding]:
        modules = load_selected_modules(root)
        config = read_config(root, modules.kinds, modules.check_ids)
        findings = lint_repository(root, config, vocabularies_for(modules, [root]), None, modules.kinds, modules, today=WITHIN)
        return [finding for finding in findings if finding.check_id == "RETIRED_NAME"]

    def test_an_engines_retired_name_is_refused_in_its_own_records(self, engine_retiring_a_name: Path) -> None:
        assert [(finding.path, finding.message) for finding in self.retired(engine_retiring_a_name)] == [
            ("postures/careful.md", "line 13, in prose, names `posture_level`, a retired name; use `standing`")
        ]

    def test_without_the_engines_list_the_name_passes(self, engine_retiring_a_name: Path) -> None:
        declare(engine_retiring_a_name, posture_kind())
        assert self.retired(engine_retiring_a_name) == []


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
        assert [finding.path for finding in _check_retired_names(texts, summaries, WITHIN, [OUTWEIGHS])] == ["draft.md", "living.md"]
