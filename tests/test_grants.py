"""Members, grants and the chain behind every mark: the rules, the lint checks, the ratify tool and reading a workspace."""

import datetime
import subprocess
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.configuration.sources import WorkspaceReader, workspace_directory_file
from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.grants.chain import (
    GrantRecords,
    chain_problems,
    grant_problems,
    grant_records,
    root_problems,
    validity_problem,
)
from convergence_engine_kernel.grants.coverage import record_coverage
from convergence_engine_kernel.grants.evaluation import Outcome, contains, covers, decide, holds_within, overlaps
from convergence_engine_kernel.grants.model import (
    Coverage,
    Grant,
    Mark,
    Member,
    Statement,
    Within,
    capability_names,
    covered_as_problems,
    is_qualified_capability,
    names_may_denote_one_capability,
    statement_problems,
)
from convergence_engine_kernel.grants.workspaces import (
    WorkspaceRecords,
    is_group_workspace,
    is_official_repository,
    is_workspace,
    members_and_grants_govern,
    official_identity_at,
    official_identity_in,
    parse_workspace_directory,
    read_workspace_directory,
    read_workspace_records,
    workspace_identity_problems,
)
from convergence_engine_kernel.kernel_data import read_vocabulary
from convergence_engine_kernel.lint.cli import main as lint_main
from convergence_engine_kernel.lint.config import read_config
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.lint.runner import lint_repository
from convergence_engine_kernel.record_kinds import kernel_kinds
from convergence_engine_kernel.records.cli import main as record_main
from convergence_engine_kernel.records.create import create_grant, create_member, grant_capabilities
from convergence_engine_kernel.records.ratify import Ratification, mark_line, ratify_record, with_mark, without_mark
from convergence_engine_kernel.vocabularies import kernel_vocabularies
from tests.conftest import add_configuration, configuration_path, fixed_uuid, write_as_old_file

DAY = datetime.date(2026, 12, 7)
ROOT_HOLDER, DELEGATE, OUTSIDER = fixed_uuid(501, 4), fixed_uuid(502, 4), fixed_uuid(503, 4)
ROOT_GRANT, DELEGATED_GRANT, THIRD_GRANT = fixed_uuid(601, 4), fixed_uuid(602, 4), fixed_uuid(603, 4)
ENGINE_A, ENGINE_B, PACKAGE_A = fixed_uuid(701, 4), fixed_uuid(702, 4), fixed_uuid(703, 4)
WORKSPACE = fixed_uuid(801, 4)
CAPABILITIES = frozenset({"ratify-decision", "ratify-result", "grant-capability", "raise-objection"})
EFFECTS = frozenset({"allow", "deny"})
SCOPES = frozenset({"repository", "package"})
SOURCE = "https://example.invalid/review/1"
KERNEL_CAPABILITIES = read_vocabulary("capabilities")


def allow(*capabilities: str, conditions: bool = False, **within: tuple[str, ...]) -> Statement:
    return Statement("allow", capabilities, Within(**within), conditions)


def deny(*capabilities: str, conditions: bool = False, **within: tuple[str, ...]) -> Statement:
    return Statement("deny", capabilities, Within(**within), conditions)


def mark(member: str, capability: str, grant: str | None, on: datetime.date = DAY, covered: Coverage | None = None) -> Mark:
    return Mark(member, capability, grant, None, on, covered)


def grant(
    grant_uuid: str,
    holder: str,
    statements: tuple[Statement, ...],
    signed: Mark | None,
    basis: str = "granted",
    starts_on: datetime.date = DAY,
    expires_on: datetime.date | None = None,
    ends: tuple[str, ...] = (),
) -> Grant:
    return Grant(
        f"grants/{grant_uuid}.md", grant_uuid, grant_uuid[-4:], "T", holder, basis, starts_on, expires_on, statements, signed, ends
    )


def member(member_uuid: str, status: str = "active", left_on: datetime.date | None = None) -> Member:
    return Member(f"members/{member_uuid}.md", member_uuid, member_uuid[-4:], status, left_on)


EVERYTHING = allow("ratify-decision", "ratify-result", "grant-capability", "raise-objection")
ROOT = grant(ROOT_GRANT, ROOT_HOLDER, (EVERYTHING,), mark(ROOT_HOLDER, "grant-capability", None), basis="bootstrap")
MEMBERS = [member(ROOT_HOLDER), member(DELEGATE), member(OUTSIDER)]
KERNEL_RECORD = Coverage(engine_uuid=None, package_uuid=None, concerns=("vocabulary",))


def delegated(*statements: Statement, signer: str = ROOT_HOLDER, under: str | None = ROOT_GRANT, **changes: Any) -> Grant:
    signed = mark(signer, "grant-capability", under, covered=Coverage(None, None, ()))
    return replace(grant(DELEGATED_GRANT, DELEGATE, statements or (allow("ratify-decision"),), signed), **changes)


class TestCovers:
    @pytest.mark.parametrize(
        "within, coverage, expected",
        [
            (Within(), KERNEL_RECORD, True),
            (Within(engine_uuids=(ENGINE_A,)), Coverage(ENGINE_A, None, ()), True),
            (Within(engine_uuids=(ENGINE_A,)), Coverage(ENGINE_B, None, ()), False),
            (Within(engine_uuids=("*",)), Coverage(ENGINE_B, None, ()), True),
            (Within(engine_uuids=("*",)), KERNEL_RECORD, False),
            (Within(package_uuids=(PACKAGE_A,)), Coverage(None, PACKAGE_A, ()), True),
            (Within(package_uuids=(PACKAGE_A,)), KERNEL_RECORD, False),
            (Within(scopes=("repository",)), KERNEL_RECORD, True),
            (Within(scopes=("repository",)), Coverage(None, PACKAGE_A, ()), False),
            (Within(scopes=("package",)), Coverage(None, PACKAGE_A, ()), True),
            (Within(concerns=("vocabulary", "privacy")), KERNEL_RECORD, True),
            (Within(concerns=("vocabulary",)), Coverage(None, None, ("vocabulary", "privacy")), False),
            (Within(concerns=("vocabulary",)), Coverage(None, None, ()), False),
            (Within(concerns=("*",)), Coverage(None, None, ()), False),
            (Within(concerns=("*",)), KERNEL_RECORD, True),
            (Within(result_kinds=("use-case",)), Coverage(None, None, (), "use-case"), True),
            (Within(result_kinds=("use-case",)), Coverage(None, None, (), "design"), False),
            (Within(result_kinds=("*",)), KERNEL_RECORD, False),
            (Within(engine_uuids=()), KERNEL_RECORD, True),
        ],
    )
    def test_a_record_is_covered_only_when_it_matches_every_key(self, within: Within, coverage: Coverage, expected: bool) -> None:
        assert covers(within, coverage) is expected


class TestDecide:
    def test_an_allow_statement_covering_the_record_allows(self) -> None:
        assert (
            decide(grant(ROOT_GRANT, ROOT_HOLDER, (allow("ratify-decision"),), None), ("ratify-decision",), KERNEL_RECORD)
            is Outcome.ALLOWED
        )

    def test_a_capability_not_named_is_not_allowed(self) -> None:
        assert (
            decide(grant(ROOT_GRANT, ROOT_HOLDER, (allow("raise-objection"),), None), ("ratify-decision",), KERNEL_RECORD)
            is Outcome.NOT_ALLOWED
        )

    def test_a_deny_is_checked_before_every_allow(self) -> None:
        statements = (allow("ratify-decision"), deny("ratify-decision", concerns=("vocabulary",)))
        assert decide(grant(ROOT_GRANT, ROOT_HOLDER, statements, None), ("ratify-decision",), KERNEL_RECORD) is Outcome.DENIED

    def test_a_deny_that_does_not_cover_the_record_leaves_the_allow(self) -> None:
        statements = (allow("ratify-decision"), deny("ratify-decision", concerns=("privacy",)))
        assert decide(grant(ROOT_GRANT, ROOT_HOLDER, statements, None), ("ratify-decision",), KERNEL_RECORD) is Outcome.ALLOWED

    def test_an_allow_with_conditions_covers_nothing_until_they_are_evaluated(self) -> None:
        statements = (allow("ratify-decision", conditions=True),)
        assert decide(grant(ROOT_GRANT, ROOT_HOLDER, statements, None), ("ratify-decision",), KERNEL_RECORD) is Outcome.NOT_ALLOWED

    def test_a_deny_with_conditions_denies_as_if_it_had_none(self) -> None:
        statements = (allow("ratify-decision"), deny("ratify-decision", conditions=True))
        assert decide(grant(ROOT_GRANT, ROOT_HOLDER, statements, None), ("ratify-decision",), KERNEL_RECORD) is Outcome.DENIED


class TestReach:
    @pytest.mark.parametrize(
        "outer, inner, expected",
        [
            (Within(), Within(engine_uuids=(ENGINE_A,)), True),
            (Within(engine_uuids=(ENGINE_A,)), Within(), False),
            (Within(engine_uuids=(ENGINE_A, ENGINE_B)), Within(engine_uuids=(ENGINE_A,)), True),
            (Within(engine_uuids=(ENGINE_A,)), Within(engine_uuids=(ENGINE_A, ENGINE_B)), False),
            (Within(engine_uuids=("*",)), Within(engine_uuids=(ENGINE_A,)), True),
            (Within(engine_uuids=("*",)), Within(), False),
            (Within(engine_uuids=(ENGINE_A,)), Within(engine_uuids=("*",)), False),
            (Within(scopes=("package",)), Within(package_uuids=(PACKAGE_A,)), True),
            (Within(scopes=("repository",)), Within(package_uuids=(PACKAGE_A,)), False),
        ],
    )
    def test_contains(self, outer: Within, inner: Within, expected: bool) -> None:
        assert contains(outer, inner) is expected

    @pytest.mark.parametrize(
        "first, second, expected",
        [
            (Within(), Within(concerns=("privacy",)), True),
            (Within(concerns=("vocabulary",)), Within(concerns=("privacy",)), False),
            (Within(concerns=("vocabulary", "privacy")), Within(concerns=("privacy",)), True),
            (Within(concerns=("*",)), Within(concerns=("privacy",)), True),
        ],
    )
    def test_overlaps(self, first: Within, second: Within, expected: bool) -> None:
        assert overlaps(first, second) is expected

    def test_a_deny_overlapping_the_reach_withholds_it(self) -> None:
        issuer = grant(ROOT_GRANT, ROOT_HOLDER, (allow("ratify-decision"), deny("ratify-decision", concerns=("privacy",))), None)
        assert holds_within(issuer, "ratify-decision", Within(concerns=("vocabulary",)))
        assert not holds_within(issuer, "ratify-decision", Within())
        assert not holds_within(issuer, "ratify-decision", Within(concerns=("privacy", "vocabulary")))


class TestStatementShape:
    def problems(self, raw: object) -> list[str]:
        return statement_problems(raw, CAPABILITIES, EFFECTS, SCOPES)

    def test_a_full_statement_has_no_problems(self) -> None:
        raw = [
            {
                "effect": "allow",
                "capabilities": ["ratify-result"],
                "within": {"engine_uuids": ["*"], "package_uuids": [PACKAGE_A], "scopes": ["package"], "result_kinds": ["*"]},
                "conditions": [{"attribute": "a", "operator": "equals", "values": ["b"]}],
            },
            {"effect": "deny", "capabilities": ["ratify-result"], "within": {"concerns": ["privacy"]}},
        ]
        assert self.problems(raw) == []

    @pytest.mark.parametrize(
        "raw",
        [
            "allow everything",
            [{"effect": "allow"}],
            [{"effect": "permit", "capabilities": ["ratify-decision"]}],
            [{"effect": "allow", "capabilities": []}],
            [{"effect": "allow", "capabilities": ["ratify-decision", "ratify-decision"]}],
            [{"effect": "allow", "capabilities": ["rule-everything"]}],
            [{"effect": "allow", "capabilities": ["*"]}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "within": {"paths": ["a"]}}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "within": {"package_uuids": ["*"]}}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "within": {"scopes": ["*"]}}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "within": {"engine_uuids": ["*", ENGINE_A]}}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "within": {"engine_uuids": ["not-a-uuid"]}}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "within": {"concerns": ["vocab*"]}}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "within": {"scopes": ["workspace"]}}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "within": {"concerns": "vocabulary"}}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "conditions": []}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "conditions": [{"attribute": "a", "operator": "is"}]}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "member_uuid": ROOT_HOLDER}],
        ],
    )
    def test_each_breach_is_found(self, raw: object) -> None:
        assert self.problems(raw) != []

    @pytest.mark.parametrize(
        "raw, expected",
        [
            ({"concerns": []}, []),
            ({"concerns": ["vocabulary"], "engine_uuid": ENGINE_A, "package_uuid": PACKAGE_A, "result_kind": "use-case"}, []),
            ({}, ["covered_as holds concerns"]),
            ({"concerns": [], "engine_uuid": "x"}, ["covered_as.engine_uuid"]),
            ({"concerns": ["Not A Slug"]}, ["covered_as.concerns"]),
            ({"concerns": [], "result_kind": 3}, ["covered_as.result_kind"]),
            ({"concerns": [], "module_slug": "use-case"}, []),
            ({"concerns": [], "module_slug": "use-case/confirm-use-case"}, ["covered_as.module_slug"]),
            ({"concerns": [], "module_slug": ""}, ["covered_as.module_slug"]),
        ],
    )
    def test_covered_as(self, raw: object, expected: list[str]) -> None:
        problems = covered_as_problems(raw)
        assert len(problems) == len(expected) and all(
            problem.startswith(prefix) for problem, prefix in zip(problems, expected, strict=True)
        )


class TestModuleCapabilities:
    """A standard module's capability, named bare where the module is selected, or qualified by its slug wherever the grant is
    held; either entitles only a mark on a kind that module declares."""

    QUALIFIED = "use-case/confirm-use-case"
    USE_CASE = Coverage(engine_uuid=None, package_uuid=None, concerns=())

    @pytest.mark.parametrize(
        "name, expected",
        [
            ("use-case/confirm-use-case", True),
            ("confirm-use-case", False),
            ("use-case:confirm-use-case", False),
            ("use-case/", False),
            ("/confirm-use-case", False),
            ("use-case/confirm/use-case", False),
            ("Use-Case/confirm-use-case", False),
            ("use-case/*", False),
        ],
    )
    def test_a_qualified_name_is_a_module_slug_and_a_capability(self, name: str, expected: bool) -> None:
        assert is_qualified_capability(name) is expected

    def test_a_module_kinds_capability_has_its_qualified_name_too(self) -> None:
        assert capability_names("confirm-use-case", "use-case") == ("confirm-use-case", self.QUALIFIED)
        assert capability_names("confirm-use-case", "other-module") == ("confirm-use-case", "other-module/confirm-use-case")
        assert capability_names("ratify-decision", None) == ("ratify-decision",)

    def test_a_grant_may_name_a_qualified_capability_wherever_it_is_held(self) -> None:
        assert statement_problems([{"effect": "allow", "capabilities": [self.QUALIFIED]}], CAPABILITIES, EFFECTS, SCOPES) == []

    def test_a_bare_capability_no_selected_module_signs_with_is_unknown(self) -> None:
        problems = statement_problems([{"effect": "allow", "capabilities": ["confirm-use-case"]}], CAPABILITIES, EFFECTS, SCOPES)
        assert len(problems) == 1 and "confirm-use-case" in problems[0]
        known = CAPABILITIES | {"confirm-use-case"}
        assert statement_problems([{"effect": "allow", "capabilities": ["confirm-use-case"]}], known, EFFECTS, SCOPES) == []

    def records(self, *statements: Statement) -> GrantRecords:
        root = grant(ROOT_GRANT, ROOT_HOLDER, statements, mark(ROOT_HOLDER, "grant-capability", None), basis="bootstrap")
        return grant_records([root], MEMBERS)

    def confirmation(self, module_slug: str | None = "use-case") -> Mark:
        """A mark confirming a use case, its coverage recording the standard module that declares the kind."""
        return mark(ROOT_HOLDER, "confirm-use-case", ROOT_GRANT, covered=replace(self.USE_CASE, module_slug=module_slug))

    def test_a_qualified_grant_entitles_a_mark_on_its_modules_kind(self) -> None:
        assert chain_problems(self.confirmation(), self.records(allow(self.QUALIFIED))) == []

    def test_a_qualified_grant_entitles_nothing_on_another_modules_kind_or_a_kind_no_module_declares(self) -> None:
        records = self.records(allow(self.QUALIFIED))
        assert any("does not allow" in problem for problem in chain_problems(self.confirmation("other-module"), records))
        assert any("does not allow" in problem for problem in chain_problems(self.confirmation(None), records))

    def test_a_bare_grant_entitles_a_mark_on_a_selected_modules_kind(self) -> None:
        assert chain_problems(self.confirmation(), self.records(allow("confirm-use-case"))) == []

    def test_a_deny_under_either_name_refuses(self) -> None:
        for denied in (self.QUALIFIED, "confirm-use-case"):
            records = self.records(allow("confirm-use-case", self.QUALIFIED), deny(denied))
            assert any("denies" in problem for problem in chain_problems(self.confirmation(), records))

    @pytest.mark.parametrize(
        "first, second, expected",
        [
            ("confirm-use-case", "confirm-use-case", True),
            ("confirm-use-case", "use-case/confirm-use-case", True),
            ("other-module/confirm-use-case", "confirm-use-case", True),
            ("use-case/confirm-use-case", "other-module/confirm-use-case", False),
            ("confirm-use-case", "use-case/confirm-everything", False),
            ("ratify-decision", "raise-objection", False),
        ],
    )
    def test_which_names_may_denote_one_capability(self, first: str, second: str, expected: bool) -> None:
        assert names_may_denote_one_capability(first, second) is expected
        assert names_may_denote_one_capability(second, first) is expected

    @pytest.mark.parametrize(
        "denied, given",
        [("confirm-use-case", "use-case/confirm-use-case"), ("use-case/confirm-use-case", "confirm-use-case")],
    )
    def test_a_signers_deny_under_either_name_stops_giving_the_other(self, denied: str, given: str) -> None:
        signer = self.records(allow("confirm-use-case", self.QUALIFIED, "grant-capability"), deny(denied))
        granted = delegated(allow(given))
        problems = grant_problems(granted, grant_records([*signer.grants.values(), granted], MEMBERS))
        assert any("beyond what" in problem for problem in problems)

    def test_a_deny_of_another_modules_capability_leaves_this_modules(self) -> None:
        signer = self.records(allow(self.QUALIFIED, "grant-capability"), deny("other-module/confirm-use-case"))
        granted = delegated(allow(self.QUALIFIED))
        assert grant_problems(granted, grant_records([*signer.grants.values(), granted], MEMBERS)) == []

    def test_a_qualified_capability_is_given_only_by_a_member_who_holds_it(self) -> None:
        holding = self.records(allow(self.QUALIFIED, "grant-capability"))
        given = delegated(allow(self.QUALIFIED))
        assert grant_problems(given, grant_records([*holding.grants.values(), given], MEMBERS)) == []
        lacking = self.records(allow("confirm-use-case", "grant-capability"))
        problems = grant_problems(given, grant_records([*lacking.grants.values(), given], MEMBERS))
        assert any("beyond what" in problem for problem in problems)


class TestChain:
    def records(self, *grants: Grant, members: list[Member] | None = None) -> GrantRecords:
        return grant_records([ROOT, *grants], MEMBERS if members is None else members)

    def test_a_root_entitles_its_holder(self) -> None:
        assert chain_problems(mark(ROOT_HOLDER, "ratify-decision", ROOT_GRANT, covered=KERNEL_RECORD), self.records()) == []

    def test_a_delegated_grant_entitles_its_holder(self) -> None:
        signed = mark(DELEGATE, "ratify-decision", DELEGATED_GRANT, covered=KERNEL_RECORD)
        assert chain_problems(signed, self.records(delegated())) == []

    def test_a_mark_naming_no_grant_has_no_chain(self) -> None:
        assert chain_problems(mark(DELEGATE, "ratify-decision", None), self.records()) == []

    @pytest.mark.parametrize(
        "signed, expected",
        [
            (mark(DELEGATE, "ratify-decision", THIRD_GRANT, covered=KERNEL_RECORD), "is not a grant"),
            (mark(OUTSIDER, "ratify-decision", DELEGATED_GRANT, covered=KERNEL_RECORD), "held by another member"),
            (mark(DELEGATE, "raise-objection", DELEGATED_GRANT, covered=KERNEL_RECORD), "does not allow raise-objection"),
            (mark(DELEGATE, "ratify-decision", DELEGATED_GRANT), "covered_as"),
            (mark(DELEGATE, "ratify-decision", DELEGATED_GRANT, DAY - datetime.timedelta(days=1), KERNEL_RECORD), "not yet in force"),
        ],
    )
    def test_each_mark_breach_is_found(self, signed: Mark, expected: str) -> None:
        problems = chain_problems(signed, self.records(delegated()))
        assert any(expected in problem for problem in problems), problems

    def test_a_deny_is_reported(self) -> None:
        records = self.records(delegated(allow("ratify-decision"), deny("ratify-decision", concerns=("vocabulary",))))
        assert any(
            "denies" in problem
            for problem in chain_problems(mark(DELEGATE, "ratify-decision", DELEGATED_GRANT, covered=KERNEL_RECORD), records)
        )

    @pytest.mark.parametrize(
        "changes, expected",
        [
            ({"mark": None}, "is a draft"),
            ({"expires_on": DAY}, None),
            ({"starts_on": DAY + datetime.timedelta(days=1)}, "not yet in force"),
        ],
    )
    def test_the_grant_must_hold_on_the_day(self, changes: dict[str, Any], expected: str | None) -> None:
        problems = chain_problems(
            mark(DELEGATE, "ratify-decision", DELEGATED_GRANT, covered=KERNEL_RECORD), self.records(delegated(**changes))
        )
        assert (problems == []) if expected is None else any(expected in problem for problem in problems)

    def test_an_expired_grant_entitles_nothing(self) -> None:
        records = self.records(delegated(expires_on=DAY))
        later = mark(DELEGATE, "ratify-decision", DELEGATED_GRANT, DAY + datetime.timedelta(days=1), KERNEL_RECORD)
        assert any("expired" in problem for problem in chain_problems(later, records))

    def test_a_superseded_grant_ends_on_its_successors_day(self) -> None:
        successor = grant(
            THIRD_GRANT,
            DELEGATE,
            (allow("raise-objection"),),
            mark(ROOT_HOLDER, "grant-capability", ROOT_GRANT, DAY + datetime.timedelta(days=2)),
            ends=(DELEGATED_GRANT,),
        )
        records = self.records(delegated(), successor)
        before = mark(DELEGATE, "ratify-decision", DELEGATED_GRANT, DAY + datetime.timedelta(days=1), KERNEL_RECORD)
        after = mark(DELEGATE, "ratify-decision", DELEGATED_GRANT, DAY + datetime.timedelta(days=2), KERNEL_RECORD)
        assert chain_problems(before, records) == []
        assert any("was ended" in problem for problem in chain_problems(after, records))

    def test_a_member_who_left_ends_every_grant_beneath_theirs(self) -> None:
        third = grant(THIRD_GRANT, OUTSIDER, (allow("ratify-decision"),), mark(DELEGATE, "grant-capability", DELEGATED_GRANT))
        left = DAY + datetime.timedelta(days=3)
        members = [member(ROOT_HOLDER), member(DELEGATE, "left", left), member(OUTSIDER)]
        records = self.records(delegated(allow("ratify-decision", "grant-capability")), third, members=members)
        assert (
            chain_problems(mark(OUTSIDER, "ratify-decision", THIRD_GRANT, DAY + datetime.timedelta(days=1), KERNEL_RECORD), records) == []
        )
        late = chain_problems(mark(OUTSIDER, "ratify-decision", THIRD_GRANT, left, KERNEL_RECORD), records)
        assert any("left on" in problem for problem in late)

    def test_a_grant_to_a_non_member_is_refused(self) -> None:
        assert any(
            "not a member" in problem for problem in grant_problems(delegated(), self.records(delegated(), members=[member(ROOT_HOLDER)]))
        )

    @pytest.mark.parametrize(
        "statements, signer, under, expected",
        [
            ((allow("ratify-decision"),), DELEGATE, ROOT_GRANT, "nobody grants themselves"),
            ((allow("ratify-decision"),), ROOT_HOLDER, None, "reaches no root"),
            ((allow("ratify-decision"),), OUTSIDER, ROOT_GRANT, "another member holds"),
            ((allow("ratify-decision"),), ROOT_HOLDER, THIRD_GRANT, "not a grant here"),
        ],
    )
    def test_each_issuing_breach_is_found(self, statements: tuple[Statement, ...], signer: str, under: str | None, expected: str) -> None:
        given = delegated(*statements, signer=signer, under=under)
        assert any(expected in problem for problem in grant_problems(given, self.records(given)))

    def test_a_member_gives_only_what_they_hold(self) -> None:
        narrow_root = grant(
            ROOT_GRANT, ROOT_HOLDER, (allow("ratify-decision", "grant-capability", concerns=("vocabulary",)),), ROOT.mark, basis="bootstrap"
        )
        wider = delegated(allow("ratify-decision"))
        problems = grant_problems(wider, grant_records([narrow_root, wider], MEMBERS))
        assert any("beyond what" in problem for problem in problems)
        inside = delegated(allow("ratify-decision", concerns=("vocabulary",)))
        assert grant_problems(inside, grant_records([narrow_root, inside], MEMBERS)) == []

    def test_giving_needs_grant_capability_where_it_is_given(self) -> None:
        root = grant(
            ROOT_GRANT,
            ROOT_HOLDER,
            (allow("ratify-decision"), allow("grant-capability", engine_uuids=(ENGINE_A,))),
            ROOT.mark,
            basis="bootstrap",
        )
        given = delegated(allow("ratify-decision", engine_uuids=(ENGINE_B,)))
        assert any("holds no grant-capability" in problem for problem in grant_problems(given, grant_records([root, given], MEMBERS)))

    def test_a_cycle_of_grants_is_found(self) -> None:
        first = grant(DELEGATED_GRANT, DELEGATE, (EVERYTHING,), mark(OUTSIDER, "grant-capability", THIRD_GRANT))
        second = grant(THIRD_GRANT, OUTSIDER, (EVERYTHING,), mark(DELEGATE, "grant-capability", DELEGATED_GRANT))
        assert any("cycle" in problem for problem in grant_problems(first, grant_records([first, second], MEMBERS)))

    @pytest.mark.parametrize(
        "signed, expected",
        [
            (mark(DELEGATE, "grant-capability", None), "its holder signs it"),
            (mark(ROOT_HOLDER, "grant-capability", THIRD_GRANT), "names no grant"),
        ],
    )
    def test_a_root_is_signed_by_its_holder_under_no_grant(self, signed: Mark, expected: str) -> None:
        root = grant(ROOT_GRANT, ROOT_HOLDER, (EVERYTHING,), signed, basis="bootstrap")
        assert any(expected in problem for problem in grant_problems(root, grant_records([root], MEMBERS)))

    def test_one_root_is_in_force_per_domain(self) -> None:
        second = grant(THIRD_GRANT, ROOT_HOLDER, (EVERYTHING,), mark(ROOT_HOLDER, "grant-capability", None), basis="bootstrap")
        assert len(root_problems(grant_records([ROOT, second], MEMBERS))) == 1
        replacing = grant(THIRD_GRANT, ROOT_HOLDER, (EVERYTHING,), ROOT.mark, basis="bootstrap", ends=(ROOT_GRANT,))
        assert root_problems(grant_records([ROOT, replacing], MEMBERS)) == []

    def test_validity_needs_a_mark(self) -> None:
        assert validity_problem(grant(ROOT_GRANT, ROOT_HOLDER, (EVERYTHING,), None), DAY, self.records()) is not None


class TestCoverage:
    def test_a_repository_record_is_covered_as_its_own_facts(self) -> None:
        fields = {"scope": "repository", "concerns": ["vocabulary"]}
        assert record_coverage("decision", fields, ENGINE_A, "ratify-decision", None) == Coverage(ENGINE_A, None, ("vocabulary",))

    def test_a_result_is_covered_as_its_kind(self) -> None:
        assert record_coverage("use_case", {}, None, "ratify-result", None) == Coverage(None, None, (), "use_case")

    def test_a_standard_modules_kind_is_covered_as_that_modules(self) -> None:
        """The declaring module is a fact the mark keeps, so a qualified grant is checked against it, not the record's place."""
        coverage = record_coverage("use-case", {}, None, "confirm-use-case", "use-case")
        assert coverage == Coverage(None, None, (), None, "use-case")
        assert isinstance(coverage, Coverage) and coverage.as_mapping() == {"concerns": [], "module_slug": "use-case"}

    @pytest.mark.parametrize("fields", [{"scope": "writing"}, {"concerns": "vocabulary"}])
    def test_what_cannot_be_covered_is_named(self, fields: dict[str, object]) -> None:
        assert isinstance(record_coverage("decision", fields, None, "ratify-decision", None), str)


# A workspace holding members and grants, written as files.

ROOT_SLUG = "2026-12-07-the-root"
DELEGATED_SLUG = "2026-12-07-vocabulary-decisions"
WORKSPACE_LINT = """governed_dirs: [members, grants, decisions]
index_registries: {}
workspace_identity_file: workspace.yaml
scanned_suffixes: [".md", ".yaml"]
excluded_dirs: [".git"]
"""
OWNERS_LINT_KEYS = ("personal_data_permitted", "grants_required_from_on", "grant_expiry_required")
WORKSPACE_IDENTITY = f'workspace_uuid: {WORKSPACE}\nworkspace_slug: the-group\nworkspace_name: "The group"\n'


def member_text(member_uuid: str, slug: str, extra: str = "") -> str:
    header = f'member_uuid: {member_uuid}\nmember_slug: {slug}\ntitle: "A member"\nrecord_schema_version: 1\nmember_status: active\n{extra}'
    return f"---\n{header}---\n\n# A member\n\n## Member\n\nA role.\n"


def grant_text(grant_uuid: str, slug: str, holder: str, basis: str, statements: str, ratified: str | None, extra: str = "") -> str:
    signed = f"ratified: {ratified}\n" if ratified else ""
    return (
        f'---\ngrant_uuid: {grant_uuid}\ngrant_slug: {slug}\ntitle: "A grant"\nrecord_schema_version: 1\nmember_uuid: {holder}\nbasis: {basis}\n'  # noqa: E501
        f"starts_on: {slug[:10]}\nstatements:\n{statements}{extra}{signed}---\n\n# A grant\n\n## Grant\n\nWhat.\n\n## Basis\n\nWhy.\n"
    )


ROOT_MARK = f"{{member_uuid: {ROOT_HOLDER}, capability: grant-capability, ratified_on: 2026-12-07, source: {SOURCE}}}"
GIVEN_MARK = (
    f"{{member_uuid: {ROOT_HOLDER}, capability: grant-capability, "
    f'grant: {{record_kind: grant, record_uuid: {ROOT_GRANT}, record_title: "A grant"}}, '
    f"covered_as: {{concerns: []}}, ratified_on: 2026-12-07, source: {SOURCE}}}"
)
ALL_STATEMENT = "  - {effect: allow, capabilities: [ratify-decision, grant-capability, raise-objection]}\n"
VOCABULARY_STATEMENT = "  - {effect: allow, capabilities: [ratify-decision], within: {concerns: [vocabulary]}}\n"


def write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_lint(root: Path, text: str) -> None:
    """Set the lint settings, and the owners' choices the old lint file held, to exactly what `text` states in that
    file's form, as `engine-migrate` would write them."""
    owners_choices = configuration_path(root, "repository", "group-managed")
    if owners_choices.is_file():
        add_configuration(root, "repository", dict.fromkeys(OWNERS_LINT_KEYS), "group-managed")
    write_as_old_file(root, ".engine-lint.yaml", yaml.safe_load(text))


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    root = tmp_path / "workspace"
    write_lint(root, WORKSPACE_LINT)
    write(root, "workspace.yaml", WORKSPACE_IDENTITY)
    write(root, "members/founder.md", member_text(ROOT_HOLDER, "founder"))
    write(root, "members/editor.md", member_text(DELEGATE, "editor"))
    write(root, f"grants/{ROOT_SLUG}.md", grant_text(ROOT_GRANT, ROOT_SLUG, ROOT_HOLDER, "bootstrap", ALL_STATEMENT, ROOT_MARK))
    write(
        root,
        f"grants/{DELEGATED_SLUG}.md",
        grant_text(DELEGATED_GRANT, DELEGATED_SLUG, DELEGATE, "granted", VOCABULARY_STATEMENT, GIVEN_MARK),
    )
    return root


def run_lint(
    root: Path, changed: frozenset[str] | None = None, reader: WorkspaceReader | None = None, with_notices: bool = False
) -> list[Finding]:
    kinds = kernel_kinds()
    read: WorkspaceReader = reader if reader is not None else (lambda _uuid: WorkspaceRecords(unresolved="no directory in this test"))
    config = read_config(root, kinds)
    findings = lint_repository(root, config, kernel_vocabularies(kinds), changed, kinds, read_workspace=read)
    return [finding for finding in findings if with_notices or config.severities[finding.check_id] != "notice"]


def ids(findings: list[Finding]) -> list[str]:
    return [finding.check_id for finding in findings]


def decision_record(slug: str, ratified: str | None = None, concerns: str = "[vocabulary]") -> str:
    signed = f"ratified: {ratified}\n" if ratified else ""
    return (
        f'---\ndecision_uuid: {fixed_uuid(901, 4)}\ndecision_slug: {slug}\ntitle: "A ruling"\nrecord_schema_version: 1\nscope: repository\n'
        f"decided_on: {slug[:10]}\nconcerns: {concerns}\n{signed}---\n\n# A ruling\n\n## Challenge Statement\n\n## Decision\n\n"
        "## Rationale\n\n**When to revisit:** never.\n\n## Options Considered\n\n### One\n\n### Two\n\n"
        "## Consequences\n\n## Authors and Contributors\n\n"
        f"- **Authors:** `{ROOT_HOLDER}`\n"
    )


def delegate_mark(grant_uuid: str = DELEGATED_GRANT, concerns: str = "[vocabulary]", workspace: str = "") -> str:
    return (
        f"{{member_uuid: {DELEGATE}, capability: ratify-decision, "
        f'grant: {{record_kind: grant, record_uuid: {grant_uuid}, record_title: "A grant"{workspace}}}, '
        f"covered_as: {{concerns: {concerns}}}, ratified_on: 2026-12-08, source: {SOURCE}}}"
    )


class TestLintInAWorkspace:
    def test_members_grants_and_a_mark_under_a_grant_lint_clean(self, workspace: Path) -> None:
        write(workspace, "decisions/2026/12/2026-12-08-a-ruling.md", decision_record("2026-12-08-a-ruling", delegate_mark()))
        assert run_lint(workspace) == []

    def test_a_mark_beyond_the_grant_is_found(self, workspace: Path) -> None:
        write(
            workspace,
            "decisions/2026/12/2026-12-08-a-ruling.md",
            decision_record("2026-12-08-a-ruling", delegate_mark(concerns="[privacy]"), "[privacy]"),
        )
        assert set(ids(run_lint(workspace))) == {"GRANT_CHAIN"}  # resolved and checked, not refused for naming a grant

    def test_covered_as_must_match_a_changed_record(self, workspace: Path) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling", delegate_mark(), "[vocabulary, privacy]"))
        assert ids(run_lint(workspace, frozenset({path}))) == ["GRANT_CHAIN"]
        assert ids(run_lint(workspace, frozenset())) == []

    def test_a_mark_without_a_grant_on_or_after_the_cutoff_warns(self, workspace: Path) -> None:
        ungranted_mark = f"{{member_uuid: {DELEGATE}, capability: ratify-decision, ratified_on: 2026-12-08, source: {SOURCE}}}"
        write(workspace, "decisions/2026/12/2026-12-08-a-ruling.md", decision_record("2026-12-08-a-ruling", ungranted_mark))
        assert run_lint(workspace) == []
        write_lint(workspace, WORKSPACE_LINT + "grants_required_from_on: 2026-12-08\n")
        findings = run_lint(workspace)
        assert ids(findings) == ["GRANT_MISSING"]
        assert read_config(workspace, kernel_kinds()).severities["GRANT_MISSING"] == "warning"
        write_lint(workspace, WORKSPACE_LINT + "grants_required_from_on: 2026-12-09\n")
        assert run_lint(workspace) == []

    def test_an_unregistered_capability_is_found(self, workspace: Path) -> None:
        text = (workspace / f"grants/{ROOT_SLUG}.md").read_text().replace("raise-objection]", "rule-everything]")
        write(workspace, f"grants/{ROOT_SLUG}.md", text)
        assert "GRANT_STATEMENTS" in ids(run_lint(workspace))

    def test_an_empty_statement_list_only_retires(self, workspace: Path) -> None:
        write(
            workspace,
            "grants/2026-12-09-nothing.md",
            grant_text(THIRD_GRANT, "2026-12-09-nothing", DELEGATE, "granted", "", None).replace("statements:\n", "statements: []\n"),
        )
        assert ids(run_lint(workspace)) == ["GRANT_STATEMENTS"]

    def test_a_second_root_is_found(self, workspace: Path) -> None:
        write(
            workspace,
            "grants/2026-12-08-another-root.md",
            grant_text(
                THIRD_GRANT,
                "2026-12-08-another-root",
                ROOT_HOLDER,
                "bootstrap",
                ALL_STATEMENT,
                ROOT_MARK.replace("2026-12-07", "2026-12-08"),
            ),
        )
        assert ids(run_lint(workspace)) == ["GRANT_ROOT"]

    def test_a_self_signed_grant_is_found(self, workspace: Path) -> None:
        text = (
            (workspace / f"grants/{DELEGATED_SLUG}.md")
            .read_text()
            .replace(f"ratified: {{member_uuid: {ROOT_HOLDER}", f"ratified: {{member_uuid: {DELEGATE}")
        )
        write(workspace, f"grants/{DELEGATED_SLUG}.md", text)
        assert set(ids(run_lint(workspace))) == {"GRANT_CHAIN"}  # resolved and checked, not refused for naming a grant

    def test_a_member_is_defined_once_so_a_workspace_naming_another_holds_no_copy(self, workspace: Path, tmp_path: Path) -> None:
        committed(workspace)
        personal = tmp_path / "personal"
        write_lint(personal, WORKSPACE_LINT + f"members_and_grants_workspace_uuid: {WORKSPACE}\n")
        write(personal, "workspace.yaml", WORKSPACE_IDENTITY.replace(WORKSPACE, fixed_uuid(77, 4)).replace("the-group", "personal"))
        reader = lambda uuid: read_workspace_records(uuid, {WORKSPACE: workspace})  # noqa: E731
        assert "MEMBER_DEFINED_ONCE" not in ids(run_lint(personal, reader=reader))
        write(personal, "members/founder.md", member_text(ROOT_HOLDER, "founder"))
        assert "MEMBER_DEFINED_ONCE" in ids(run_lint(personal, reader=reader))

    def test_a_member_who_left_records_the_day(self, workspace: Path) -> None:
        write(workspace, "members/editor.md", member_text(DELEGATE, "editor").replace("member_status: active", "member_status: left"))
        assert ids(run_lint(workspace)) == ["MEMBER_STATUS"]
        write(
            workspace,
            "members/editor.md",
            member_text(DELEGATE, "editor", "left_on: 2026-12-09\n").replace("member_status: active", "member_status: left"),
        )
        assert run_lint(workspace) == []

    def test_expiry_is_reported_only_where_required(self, workspace: Path) -> None:
        assert run_lint(workspace) == []
        write_lint(workspace, WORKSPACE_LINT + "grant_expiry_required: true\n")
        assert ids(run_lint(workspace)) == ["GRANT_EXPIRY"]

    def test_the_workspace_identity_is_checked(self, workspace: Path) -> None:
        write(workspace, "workspace.yaml", "workspace_uuid: x\nworkspace_slug: The Group\nworkspace_name: ''\n")
        assert ids(run_lint(workspace)) == ["WORKSPACE_IDENTITY"] * 3
        (workspace / "workspace.yaml").unlink()
        assert ids(run_lint(workspace)) == ["WORKSPACE_IDENTITY"]

    @pytest.mark.parametrize(
        "setting",
        [
            "members_and_grants_workspace_uuid: x\n",
            "grants_required_from_on: soon\n",
            "grant_expiry_required: yes please\n",
            "workspace_identity_file: 3\n",
        ],
    )
    def test_a_malformed_grant_setting_is_refused(self, workspace: Path, setting: str) -> None:
        key, value = setting.split(": ", 1)
        section, directory = ("repository", "group-managed") if key in OWNERS_LINT_KEYS else ("lint", "engine-managed")
        add_configuration(workspace, section, {key: yaml.safe_load(value)}, directory)
        with pytest.raises(MalformedRecord):
            read_config(workspace, kernel_kinds())


def git(root: Path, *arguments: str) -> None:
    subprocess.run(["git", "-C", str(root), *arguments], check=True, capture_output=True)


def committed(root: Path) -> Path:
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "records")
    return root


class TestAnOfficialRepository:
    def test_with_no_machine_setting_and_no_workspace_it_passes_lint(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """An official repository names no workspace and its marks name no grant; with no group workspace named on this
        machine and no workspace present, lint passes and reads no workspace."""
        root = tmp_path / "official"
        write_lint(root, "governed_dirs: [decisions]\nexcluded_dirs: ['.git']\n")
        stated_mark = (
            f"{{member_uuid: {ROOT_HOLDER}, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: '2026-12-08T10:00:00Z'}}"
        )
        write(root, "decisions/2026/12/2026-12-08-a-ruling.md", decision_record("2026-12-08-a-ruling", stated_mark))
        committed(root)

        def refuse(*_arguments: object) -> None:
            pytest.fail("lint in an official repository reached for a workspace")

        monkeypatch.setattr("convergence_engine_kernel.configuration.sources.read_workspace_directory", refuse)
        monkeypatch.setattr("convergence_engine_kernel.configuration.sources.read_workspace_records", refuse)
        assert lint_main([str(root)]) == 0
        out = capsys.readouterr().out
        assert "GRANT" not in out and "FAIL" not in out

    @pytest.mark.parametrize(
        "workspace_part", ["", f", workspace_uuid: {WORKSPACE}"], ids=["naming a grant", "naming a grant and its workspace"]
    )
    def test_a_mark_naming_a_grant_fails_and_reaches_for_no_workspace(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], workspace_part: str
    ) -> None:
        root = tmp_path / "official"
        write_lint(root, "governed_dirs: [decisions]\nexcluded_dirs: ['.git']\n")
        write(
            root,
            "decisions/2026/12/2026-12-08-a-ruling.md",
            decision_record("2026-12-08-a-ruling", delegate_mark(workspace=workspace_part)),
        )
        committed(root)

        def refuse(*_arguments: object) -> None:
            pytest.fail("lint in an official repository reached for a workspace")

        monkeypatch.setattr("convergence_engine_kernel.configuration.sources.read_workspace_directory", refuse)
        monkeypatch.setattr("convergence_engine_kernel.configuration.sources.read_workspace_records", refuse)
        assert lint_main([str(root)]) == 1
        out = capsys.readouterr().out
        assert "FAIL GRANT_IN_OFFICIAL_REPOSITORY decisions/2026/12/2026-12-08-a-ruling.md" in out
        assert "GRANT_UNRESOLVED" not in out and "GRANT_CHAIN" not in out

    def test_the_same_mark_in_a_workspace_resolves_its_grant(self, workspace: Path) -> None:
        write(workspace, "decisions/2026/12/2026-12-08-a-ruling.md", decision_record("2026-12-08-a-ruling", delegate_mark()))
        assert run_lint(workspace) == []
        write(
            workspace,
            "decisions/2026/12/2026-12-08-a-ruling.md",
            decision_record("2026-12-08-a-ruling", delegate_mark(concerns="[privacy]")),
        )
        assert set(ids(run_lint(workspace))) == {"GRANT_CHAIN"}  # resolved and checked, not refused for naming a grant

    def test_an_unknown_capability_is_still_found_there(self, tmp_path: Path) -> None:
        root = tmp_path / "official"
        write_lint(root, "governed_dirs: [decisions]\nexcluded_dirs: ['.git']\n")
        unknown = f"{{member_uuid: {ROOT_HOLDER}, capability: no-such-capability, ratified_on: 2026-12-08, source: {SOURCE}}}"
        write(root, "decisions/2026/12/2026-12-08-a-ruling.md", decision_record("2026-12-08-a-ruling", unknown))
        assert "RATIFICATION_MARK" in ids(run_lint(root))


class TestAnotherWorkspace:
    def kernel_like(self, tmp_path: Path, mark_text: str) -> Path:
        root = tmp_path / "kernel"
        write_lint(
            root,
            f"governed_dirs: [decisions]\nmembers_and_grants_workspace_uuid: {WORKSPACE}\nexcluded_dirs: ['.git']\n",
        )
        write(root, "decisions/2026/12/2026-12-08-a-ruling.md", decision_record("2026-12-08-a-ruling", mark_text))
        return root

    def test_a_grant_in_the_named_workspace_is_read_from_its_default_branch(self, workspace: Path, tmp_path: Path) -> None:
        committed(workspace)
        root = self.kernel_like(tmp_path, delegate_mark(workspace=f", workspace_uuid: {WORKSPACE}"))
        assert run_lint(root, reader=lambda uuid: read_workspace_records(uuid, {WORKSPACE: workspace})) == []

    def test_an_uncommitted_grant_is_not_relied_on(self, workspace: Path, tmp_path: Path) -> None:
        committed(workspace)
        write(workspace, f"grants/{DELEGATED_SLUG}.md", "changed on disk only")
        root = self.kernel_like(tmp_path, delegate_mark(workspace=f", workspace_uuid: {WORKSPACE}"))
        assert run_lint(root, reader=lambda uuid: read_workspace_records(uuid, {WORKSPACE: workspace})) == []

    def test_an_absent_workspace_is_unresolved(self, tmp_path: Path) -> None:
        root = self.kernel_like(tmp_path, delegate_mark(workspace=f", workspace_uuid: {WORKSPACE}"))
        assert run_lint(root, reader=lambda uuid: read_workspace_records(uuid, {})) == []
        findings = run_lint(root, reader=lambda uuid: read_workspace_records(uuid, {}), with_notices=True)
        assert "GRANT_UNRESOLVED" in ids(findings)

    def test_a_clone_without_the_workspace_passes_lint_with_a_notice(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """A public repository's clone outside the group: no workspace directory and no workspace on this machine."""
        root = self.kernel_like(tmp_path, delegate_mark(workspace=f", workspace_uuid: {WORKSPACE}"))
        assert lint_main([str(root)]) == 0
        out = capsys.readouterr().out
        assert "NOTE GRANT_UNRESOLVED" in out and "grants not checkable here" in out and "FAIL" not in out

    def test_a_directory_entry_pointing_at_another_workspace_is_unresolved(self, workspace: Path, tmp_path: Path) -> None:
        write(workspace, "workspace.yaml", WORKSPACE_IDENTITY.replace(WORKSPACE, fixed_uuid(802, 4)))
        committed(workspace)
        found = read_workspace_records(WORKSPACE, {WORKSPACE: workspace})
        assert found.unresolved is not None and "workspace.yaml" in found.unresolved

    def test_a_workspace_without_a_default_branch_is_unresolved(self, workspace: Path) -> None:
        git(workspace, "init", "-q", "-b", "trunk")
        assert read_workspace_records(WORKSPACE, {WORKSPACE: workspace}).unresolved is not None

    def test_the_directory_file(self, tmp_path: Path, workspace_directory: Path) -> None:
        assert workspace_directory_file(None) == workspace_directory
        directory = tmp_path / "workspaces.yaml"
        (tmp_path / ".engine-configuration" / "local").mkdir(parents=True)
        (tmp_path / ".engine-configuration" / "local" / "local.yaml").write_text(f"workspace_directory: {directory}\n")
        assert workspace_directory_file(tmp_path) == directory
        assert read_workspace_directory(directory) == {}
        directory.write_text(f"workspaces:\n  - {{workspace_uuid: {WORKSPACE}, path: {tmp_path}}}\n")
        assert read_workspace_directory(directory) == {WORKSPACE: tmp_path}

    @pytest.mark.parametrize(
        "raw",
        [
            [],
            {"workspaces": "x"},
            {"workspaces": [{"workspace_uuid": WORKSPACE}]},
            {"workspaces": [{"workspace_uuid": "x", "path": "/a"}]},
            {"workspaces": [{"workspace_uuid": WORKSPACE, "path": "relative"}]},
            {"workspaces": [{"workspace_uuid": WORKSPACE, "path": "/a"}, {"workspace_uuid": WORKSPACE, "path": "/b"}]},
        ],
    )
    def test_a_malformed_directory_is_refused(self, raw: object) -> None:
        with pytest.raises(MalformedRecord):
            parse_workspace_directory(raw, "workspaces.yaml")

    def test_an_unparseable_directory_is_refused(self, tmp_path: Path) -> None:
        directory = tmp_path / "workspaces.yaml"
        directory.write_text("workspaces: [unclosed\n")
        with pytest.raises(MalformedRecord):
            read_workspace_directory(directory)

    @pytest.mark.parametrize(
        "identity, count",
        [
            ({"workspace_uuid": WORKSPACE, "workspace_slug": "a", "workspace_name": "A"}, 0),
            ({"workspace_slug": "a", "workspace_uuid": WORKSPACE, "workspace_name": "A"}, 1),
            ({"workspace_uuid": "x", "workspace_slug": "A b", "workspace_name": ""}, 3),
        ],
    )
    def test_workspace_identity(self, identity: dict[str, str], count: int) -> None:
        assert len(workspace_identity_problems(identity)) == count


class TestRatify:
    def ratify(self, root: Path, record: str, ratification: Ratification) -> list[str]:
        kinds = kernel_kinds()
        result = ratify_record(
            root,
            record,
            ratification,
            read_config(root, kinds),
            kinds,
            kernel_vocabularies(kinds),
            lambda _uuid: WorkspaceRecords(unresolved="none"),
            {},
            None,
        )
        return list(result.warnings)

    def test_a_decision_is_signed_under_a_grant_and_lints_clean(self, workspace: Path) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        assert self.ratify(workspace, path, Ratification(DELEGATE, datetime.date(2026, 12, 8), SOURCE, DELEGATED_GRANT)) == []
        text = (workspace / path).read_text()
        assert f"grant: {{record_kind: grant, record_uuid: {DELEGATED_GRANT}" in text and "covered_as: {concerns: [vocabulary]}" in text
        assert run_lint(workspace, frozenset({path})) == []

    def test_an_official_repositorys_mark_names_no_grant_so_one_given_is_refused(self, workspace: Path) -> None:
        configuration_path(workspace, "lint").unlink()
        (workspace / "workspace.yaml").unlink()  # neither a workspace nor naming one: an official repository
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        before = (workspace / path).read_text()
        with pytest.raises(InvalidArgument, match="official repository's marks name no grant"):
            self.ratify(workspace, path, Ratification(DELEGATE, datetime.date(2026, 12, 8), SOURCE, DELEGATED_GRANT))
        assert (workspace / path).read_text() == before
        assert self.ratify(workspace, path, Ratification(DELEGATE, datetime.date(2026, 12, 8), SOURCE)) == []
        text = (workspace / path).read_text()
        assert "capability: ratify-decision, ratified_on: 2026-12-08" in text and "grant:" not in text

    def test_a_mark_the_grant_does_not_entitle_is_refused_and_nothing_is_written(self, workspace: Path) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling", concerns="[privacy]"))
        before = (workspace / path).read_text()
        with pytest.raises(InvalidArgument, match="does not allow"):
            self.ratify(workspace, path, Ratification(DELEGATE, datetime.date(2026, 12, 8), SOURCE, DELEGATED_GRANT))
        assert (workspace / path).read_text() == before

    def test_a_root_is_signed_by_its_holder_under_no_grant(self, workspace: Path) -> None:
        path = "grants/2026-12-09-a-new-root.md"
        write(
            workspace,
            path,
            grant_text(
                THIRD_GRANT,
                "2026-12-09-a-new-root",
                ROOT_HOLDER,
                "bootstrap",
                ALL_STATEMENT,
                None,
                f'supersedes: [{{record_kind: grant, record_uuid: {ROOT_GRANT}, record_title: "A grant"}}]\n',
            ),
        )
        with pytest.raises(InvalidArgument, match="own holder"):
            self.ratify(workspace, path, Ratification(DELEGATE, DAY, SOURCE))
        with pytest.raises(InvalidArgument, match="names no grant"):
            self.ratify(workspace, path, Ratification(ROOT_HOLDER, DAY, SOURCE, ROOT_GRANT))
        assert self.ratify(workspace, path, Ratification(ROOT_HOLDER, datetime.date(2026, 12, 9), SOURCE)) == []
        assert run_lint(workspace) == []

    def test_a_grant_to_another_member_is_signed_under_the_signers_grant(self, workspace: Path) -> None:
        path = "grants/2026-12-08-objections.md"
        write(workspace, "members/reader.md", member_text(OUTSIDER, "reader"))
        write(
            workspace,
            path,
            grant_text(
                THIRD_GRANT, "2026-12-08-objections", OUTSIDER, "granted", "  - {effect: allow, capabilities: [raise-objection]}\n", None
            ),
        )
        with pytest.raises(InvalidArgument, match="beyond what"):
            self.ratify(workspace, path, Ratification(DELEGATE, datetime.date(2026, 12, 8), SOURCE, DELEGATED_GRANT))
        assert self.ratify(workspace, path, Ratification(ROOT_HOLDER, datetime.date(2026, 12, 8), SOURCE, ROOT_GRANT)) == []
        assert run_lint(workspace) == []

    def test_a_null_grant_after_the_cutoff_is_written_with_a_warning(self, workspace: Path) -> None:
        write_lint(workspace, WORKSPACE_LINT + "grants_required_from_on: 2026-12-08\n")
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        stated = Ratification(DELEGATE, datetime.date(2026, 12, 8), None, stated_at="2026-12-08T10:00:00-08:00")
        assert len(self.ratify(workspace, path, stated)) == 1
        assert "source" not in (workspace / path).read_text().split("ratified:", 1)[1].splitlines()[0]
        assert "quote" not in (workspace / path).read_text()
        assert 'stated_at: "2026-12-08T18:00:00Z"' in (workspace / path).read_text()

    @pytest.mark.parametrize(
        "record, expected",
        [
            ("members/founder.md", "not signed"),
            ("decisions/absent.md", "not a record"),
        ],
    )
    def test_what_cannot_be_ratified_is_refused(self, workspace: Path, record: str, expected: str) -> None:
        with pytest.raises(InvalidArgument, match=expected):
            self.ratify(workspace, record, Ratification(ROOT_HOLDER, DAY, SOURCE))

    def test_a_decision_inside_a_standard_module_is_ratified(self, workspace: Path) -> None:
        path = "standard-modules/a-module/decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, "standard-modules/a-module/module.yaml", "module_slug: a-module\n")
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        self.ratify(workspace, path, Ratification(ROOT_HOLDER, DAY, None, stated_at="2026-12-07T10:00:00Z"))
        assert 'stated_at: "2026-12-07T10:00:00Z"' in (workspace / path).read_text()

    def test_a_decision_under_standard_modules_without_a_module_is_refused(self, workspace: Path) -> None:
        path = "standard-modules/a-module/decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        with pytest.raises(InvalidArgument, match="not a record"):
            self.ratify(workspace, path, Ratification(ROOT_HOLDER, DAY, None, stated_at="2026-12-07T10:00:00Z"))

    def test_a_later_mark_replaces_the_earlier_while_the_record_is_unmerged(self, workspace: Path) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        self.ratify(workspace, path, Ratification(ROOT_HOLDER, DAY, None, stated_at="2026-12-07T10:00:00Z"))
        self.ratify(workspace, path, Ratification(ROOT_HOLDER, DAY, None, stated_at="2026-12-07T11:00:00Z"))
        text = (workspace / path).read_text()
        assert text.count("ratified:") == 1
        assert 'stated_at: "2026-12-07T11:00:00Z"' in text and "10:00:00Z" not in text

    def test_a_mark_already_on_the_default_branch_is_sealed_and_never_replaced(self, workspace: Path) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        self.ratify(workspace, path, Ratification(ROOT_HOLDER, DAY, None, stated_at="2026-12-07T10:00:00Z"))
        for command in (
            ["init", "-q", "-b", "main"],
            ["add", "-A"],
            ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"],
        ):
            subprocess.run(["git", "-C", str(workspace), *command], check=True, capture_output=True)
        with pytest.raises(InvalidArgument, match="sealed"):
            self.ratify(workspace, path, Ratification(ROOT_HOLDER, DAY, None, stated_at="2026-12-07T11:00:00Z"))

    def test_a_draft_on_the_default_branch_may_still_be_marked(self, workspace: Path) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        for command in (
            ["init", "-q", "-b", "main"],
            ["add", "-A"],
            ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"],
        ):
            subprocess.run(["git", "-C", str(workspace), *command], check=True, capture_output=True)
        self.ratify(workspace, path, Ratification(ROOT_HOLDER, DAY, None, stated_at="2026-12-07T10:00:00Z"))
        assert "ratified:" in (workspace / path).read_text()

    def test_without_mark_takes_out_a_flow_or_block_mark_only(self) -> None:
        flow = "---\na: 1\nratified: {member_uuid: x}\nb: 2\n---\nbody\n"
        block = "---\na: 1\nratified:\n  member_uuid: x\n  stated_at: y\nb: 2\n---\nbody\n"
        assert without_mark(flow) == without_mark(block) == "---\na: 1\nb: 2\n---\nbody\n"

    def test_a_grant_in_an_unreachable_workspace_is_refused(self, workspace: Path) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        with pytest.raises(InvalidArgument, match="cannot be checked"):
            self.ratify(workspace, path, Ratification(DELEGATE, DAY, SOURCE, DELEGATED_GRANT, WORKSPACE))

    def test_the_mark_goes_before_the_relationships(self) -> None:
        text = "---\na: 1\nrelated_records: []\n---\nbody\n"
        assert with_mark(text, "ratified: {}\n") == "---\na: 1\nratified: {}\nrelated_records: []\n---\nbody\n"
        assert with_mark("---\na: 1\n---\n", "ratified: {}\n") == "---\na: 1\nratified: {}\n---\n"
        with pytest.raises(InvalidArgument):
            with_mark("no front matter", "ratified: {}\n")

    def test_the_mark_line_keeps_the_order_every_mark_keeps(self) -> None:
        line = mark_line(Ratification(DELEGATE, DAY, SOURCE, DELEGATED_GRANT, WORKSPACE), "ratify-decision", "G", Coverage(None, None, ()))
        assert (
            line.index("member_uuid")
            < line.index("capability")
            < line.index("grant:")
            < line.index("covered_as")
            < line.index("ratified_on")
        )
        assert f"workspace_uuid: {WORKSPACE}" in line

    def test_the_cli_ratifies_and_reports(self, workspace: Path, capsys: pytest.CaptureFixture[str]) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        common = ["ratify", path, "--root", str(workspace), "--member-uuid", DELEGATE, "--source", SOURCE, "--date", "2026-12-08"]
        assert record_main([*common, "--stated-at", "2026-12-08T10:00:00-08:00"]) == 2
        stated = ["--stated-at", "2026-12-08T10:00:00Z"]
        with pytest.raises(SystemExit):
            record_main([*common, *stated, "--quote", "Approved."])  # a mark keeps no words of the approval
        assert record_main([*common, *stated, "--grant-uuid", DELEGATED_GRANT]) == 2  # a stated approval records no source
        without_source = [entry for entry in common if entry not in ("--source", SOURCE)]
        assert record_main([*without_source, "--grant-uuid", DELEGATED_GRANT]) == 2  # a signature names where it was made
        session = [*without_source, "--source", "https://host.invalid/code/session_01ABCDEF", "--grant-uuid", DELEGATED_GRANT]
        assert record_main(session) == 2
        assert "ratified:" not in (workspace / path).read_text()
        assert record_main([*common, "--grant-uuid", THIRD_GRANT]) == 2
        assert record_main([*common, "--grant-uuid", DELEGATED_GRANT]) == 0
        assert capsys.readouterr().out.strip() == path


class TestCreate:
    def test_a_member_and_a_grant_are_written_and_lint_clean(self, workspace: Path) -> None:
        member_path = create_member(workspace, "reader", "A reader of the group's work", lambda: OUTSIDER)
        grant_path = create_grant(
            workspace,
            DAY,
            "reading",
            "Raise objections",
            OUTSIDER,
            "granted",
            None,
            ["raise-objection"],
            KERNEL_CAPABILITIES,
            lambda: THIRD_GRANT,
        )
        assert member_path.name == "reader.md" and grant_path.name == "2026-12-07-reading.md"
        findings = run_lint(workspace)
        assert ids(findings) == ["SECTIONS", "SECTIONS"] or all(finding.check_id != "GRANT_STATEMENTS" for finding in findings)

    def test_a_role_lists_its_capabilities_in_full(self) -> None:
        assert grant_capabilities("standards-maintainer", ["ratify-result", "grant-capability"], KERNEL_CAPABILITIES) == [
            "ratify-decision",
            "ratify-standard",
            "grant-capability",
            "raise-objection",
            "ratify-result",
        ]

    def test_accepting_assumptions_and_waiving_checks_can_be_granted(self) -> None:
        assert grant_capabilities(None, ["accept-assumption", "waive-check"], KERNEL_CAPABILITIES) == ["accept-assumption", "waive-check"]
        assert grant_capabilities(None, ["waive-check"], KERNEL_CAPABILITIES) == ["waive-check"]

    @pytest.mark.parametrize(
        "role, capabilities",
        [(None, []), ("owner", []), (None, ["rule-everything"]), (None, ["waive-checks"]), (None, ["waive-check", "waive-check"])],
    )
    def test_a_grant_needs_registered_capabilities(self, role: str | None, capabilities: list[str]) -> None:
        with pytest.raises(InvalidArgument):
            grant_capabilities(role, capabilities, KERNEL_CAPABILITIES)

    @pytest.mark.parametrize("member_uuid, basis", [("not-a-uuid", "granted"), (OUTSIDER, "inherited")])
    def test_a_grant_needs_a_member_and_a_basis(self, tmp_path: Path, member_uuid: str, basis: str) -> None:
        with pytest.raises(InvalidArgument):
            create_grant(tmp_path, DAY, "reading", "Raise objections", member_uuid, basis, None, ["raise-objection"], KERNEL_CAPABILITIES)

    def test_the_cli_creates_a_member_and_a_grant(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert record_main(["new", "--root", str(tmp_path), "member", "--slug", "reader", "--title", "A reader"]) == 0
        arguments = ["new", "--root", str(tmp_path), "grant", "--slug", "reading", "--title", "Reading", "--member-uuid", OUTSIDER]
        assert record_main([*arguments, "--role", "standards-maintainer", "--date", "2026-12-07"]) == 0
        assert capsys.readouterr().out.splitlines() == ["members/reader.md", "grants/2026-12-07-reading.md"]
        assert "role_slug: standards-maintainer" in (tmp_path / "grants/2026-12-07-reading.md").read_text()


class TestRetiredReferences:
    def test_a_reference_to_a_record_retired_by_deletion_still_resolves(self, engine_repository: Path) -> None:
        from convergence_engine_kernel.records.create import create_backlog_item
        from tests.conftest import lint

        registry_uuid = (engine_repository / "decisions" / "registry.md").read_text().splitlines()[1].split(": ")[1]
        first = create_backlog_item(
            engine_repository, "first", "First", "on-request", ["gap"], ["guardrails"], "a test", [registry_uuid], DAY
        )
        first_uuid = first.read_text().splitlines()[1].split(": ")[1]
        create_backlog_item(engine_repository, "second", "Second", "on-request", ["gap"], ["guardrails"], "a test", [first_uuid], DAY)
        committed(engine_repository)
        first.unlink()
        assert lint(engine_repository) == []
        git(engine_repository, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qam", "retire the first")
        assert lint(engine_repository) == []
        second = engine_repository / "backlog" / "second.md"
        second.write_text(second.read_text().replace(first_uuid, fixed_uuid(999, 4)))
        assert [finding.check_id for finding in lint(engine_repository)] == ["REFERENCE_RESOLVES"]


class TestRatifyWithoutLintSettings:
    def test_a_workspace_the_kernel_does_not_lint_yet_signs_its_root(self, workspace: Path) -> None:
        configuration_path(workspace, "lint").unlink()
        path = "grants/2026-12-09-a-new-root.md"
        write(workspace, path, grant_text(THIRD_GRANT, "2026-12-09-a-new-root", ROOT_HOLDER, "bootstrap", ALL_STATEMENT, None))
        arguments = ["ratify", path, "--root", str(workspace), "--member-uuid", ROOT_HOLDER, "--source", SOURCE, "--date", "2026-12-09"]
        assert record_main(arguments) == 0
        assert "capability: grant-capability, ratified_on: 2026-12-09" in (workspace / path).read_text()


class TestWhetherMembersAndGrantsGovern:
    """Whether members and grants govern a repository, the half of the one test of an official repository that a
    workspace fails (`guideline:members-and-grants` § Where Members and Grants Are Read, 1)."""

    @pytest.mark.parametrize(
        ("holds_identity", "identity_file", "named", "workspace", "govern", "group"),
        [
            (False, None, None, False, False, False),
            (True, None, None, True, True, True),
            (False, "workspace.yaml", None, True, True, True),
            (False, None, fixed_uuid(90, 4), False, True, False),
            (True, None, fixed_uuid(90, 4), True, True, False),
        ],
    )
    def test_each_input_decides(
        self, holds_identity: bool, identity_file: str | None, named: str | None, workspace: bool, govern: bool, group: bool
    ) -> None:
        assert is_workspace(holds_workspace_identity=holds_identity, workspace_identity_file=identity_file) is workspace
        governs = members_and_grants_govern(
            holds_workspace_identity=holds_identity, workspace_identity_file=identity_file, members_and_grants_workspace_uuid=named
        )
        group_workspace = is_group_workspace(
            holds_workspace_identity=holds_identity, workspace_identity_file=identity_file, members_and_grants_workspace_uuid=named
        )
        assert (governs, group_workspace) == (govern, group)
        official = is_official_repository(
            holds_official_identity=True,
            holds_workspace_identity=holds_identity,
            workspace_identity_file=identity_file,
            members_and_grants_workspace_uuid=named,
        )
        assert official is not govern, "declaring an official identity never lifts members and grants"


KERNEL_PROJECT = '[project]\nname = "convergence-engine-kernel"\n'


class TestTheOneTestOfAnOfficialRepository:
    """An official repository declares itself the kernel, an engine or a standards repository, by the file each carries,
    and members and grants do not govern it (`guideline:members-and-grants` § Where Members and Grants Are Read, 1)."""

    @pytest.mark.parametrize(
        ("paths", "project", "declared"),
        [
            (["engine.yaml"], None, True),
            (["standard-modules/general/core/module.yaml"], None, True),
            ([], KERNEL_PROJECT, True),
            ([], '[project]\nname = "an-engine"\n', False),
            ([], "[project\n", False),
            ([], None, False),
            (["docs/engine.yaml", "modules/core/module.yaml"], None, False),
        ],
    )
    def test_the_identity_each_carries_declares_it(self, paths: list[str], project: str | None, declared: bool) -> None:
        assert official_identity_in(paths, project) is declared

    def test_a_repository_declaring_nothing_is_no_official_one_though_nothing_governs_it(self) -> None:
        assert not is_official_repository(
            holds_official_identity=False,
            holds_workspace_identity=False,
            workspace_identity_file=None,
            members_and_grants_workspace_uuid=None,
        )

    def test_it_is_read_at_a_revision_and_in_the_working_tree(self, tmp_path: Path) -> None:
        git(tmp_path, "init", "-q", "-b", "main")
        (tmp_path / "standard-modules" / "general" / "core").mkdir(parents=True)
        (tmp_path / "standard-modules" / "general" / "core" / "module.yaml").write_text("module_slug: core\n")
        assert official_identity_at(tmp_path, "WORKTREE")
        (tmp_path / "README.md").write_text("A repository.\n")
        git(tmp_path, "add", "README.md")
        git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "start")
        assert not official_identity_at(tmp_path, "HEAD"), "the manifest is not committed"
        (tmp_path / "pyproject.toml").write_text(KERNEL_PROJECT)
        git(tmp_path, "add", "pyproject.toml")
        git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "the kernel")
        assert official_identity_at(tmp_path, "HEAD")
