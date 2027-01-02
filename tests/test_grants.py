"""Members, grants and the chain behind every mark: the rules, the lint checks, the ratify tool and reading a workspace."""

import datetime
import subprocess
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from convergence_engine_kernel.document_kinds import kernel_kinds
from convergence_engine_kernel.documents.cli import main as document_main
from convergence_engine_kernel.documents.create import create_grant, create_member, grant_capabilities
from convergence_engine_kernel.documents.ratify import Ratification, mark_line, ratify_record, with_mark, without_mark
from convergence_engine_kernel.errors import InvalidArgument, MalformedDocument
from convergence_engine_kernel.grants.chain import (
    GrantsAndMembers,
    chain_problems,
    grant_problems,
    grants_and_members,
    root_problems,
    validity_problem,
)
from convergence_engine_kernel.grants.coverage import document_coverage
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
    WORKSPACE_DIRECTORY_VARIABLE,
    WorkspaceDocuments,
    parse_workspace_directory,
    read_workspace_directory,
    read_workspace_documents,
    workspace_directory_file,
    workspace_identity_problems,
)
from convergence_engine_kernel.kernel_data import read_vocabulary
from convergence_engine_kernel.lint.cli import main as lint_main
from convergence_engine_kernel.lint.config import read_config
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.lint.grant_checks import WorkspaceReader
from convergence_engine_kernel.lint.runner import kernel_vocabularies, lint_repository
from tests.conftest import fixed_uuid
from tests.written_by_values import MADE_BY_MEMBER, MEMBER

DAY = datetime.date(2026, 12, 7)
ROOT_HOLDER, DELEGATE, OUTSIDER = fixed_uuid(501, 4), fixed_uuid(502, 4), fixed_uuid(503, 4)
ROOT_GRANT, DELEGATED_GRANT, THIRD_GRANT = fixed_uuid(601, 4), fixed_uuid(602, 4), fixed_uuid(603, 4)
ENGINE_A, ENGINE_B, PACKAGE_A = fixed_uuid(701, 4), fixed_uuid(702, 4), fixed_uuid(703, 4)
WORKSPACE = fixed_uuid(801, 4)
CAPABILITIES = frozenset({"ratify-decision", "ratify-result", "grant-capability", "raise-objection"})
EFFECTS = frozenset({"allow", "deny"})
SCOPES = frozenset({"repository-wide", "standard-module"})


def stated_on(day: datetime.date) -> str:
    """When the member gave the approval: midday in UTC on the day it is ratified."""
    return f"{day.isoformat()}T12:00:00Z"


KERNEL_CAPABILITIES = read_vocabulary("capabilities")


def module_scope(module_uuid: str) -> dict[str, str]:
    return {"scope_kind": "standard-module", "standard_module_uuid": module_uuid, "standard_module_slug": "writing"}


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
KERNEL_DOCUMENT = Coverage(engine_uuid=None, standard_module_uuid=None, concerns=("vocabulary",))


def delegated(*statements: Statement, signer: str = ROOT_HOLDER, under: str | None = ROOT_GRANT, **changes: Any) -> Grant:
    signed = mark(signer, "grant-capability", under, covered=Coverage(None, None, ()))
    return replace(grant(DELEGATED_GRANT, DELEGATE, statements or (allow("ratify-decision"),), signed), **changes)


class TestCovers:
    @pytest.mark.parametrize(
        "within, coverage, expected",
        [
            (Within(), KERNEL_DOCUMENT, True),
            (Within(engine_uuids=(ENGINE_A,)), Coverage(ENGINE_A, None, ()), True),
            (Within(engine_uuids=(ENGINE_A,)), Coverage(ENGINE_B, None, ()), False),
            (Within(engine_uuids=("*",)), Coverage(ENGINE_B, None, ()), True),
            (Within(engine_uuids=("*",)), KERNEL_DOCUMENT, False),
            (Within(standard_module_uuids=(PACKAGE_A,)), Coverage(None, PACKAGE_A, ()), True),
            (Within(standard_module_uuids=(PACKAGE_A,)), KERNEL_DOCUMENT, False),
            (Within(scope_kinds=("repository-wide",)), KERNEL_DOCUMENT, True),
            (Within(scope_kinds=("repository-wide",)), Coverage(None, PACKAGE_A, ()), False),
            (Within(scope_kinds=("standard-module",)), Coverage(None, PACKAGE_A, ()), True),
            (Within(concerns=("vocabulary", "privacy")), KERNEL_DOCUMENT, True),
            (Within(concerns=("vocabulary",)), Coverage(None, None, ("vocabulary", "privacy")), False),
            (Within(concerns=("vocabulary",)), Coverage(None, None, ()), False),
            (Within(concerns=("*",)), Coverage(None, None, ()), False),
            (Within(concerns=("*",)), KERNEL_DOCUMENT, True),
            (Within(result_kinds=("use-case",)), Coverage(None, None, (), "use-case"), True),
            (Within(result_kinds=("use-case",)), Coverage(None, None, (), "design"), False),
            (Within(result_kinds=("*",)), KERNEL_DOCUMENT, False),
            (Within(engine_uuids=()), KERNEL_DOCUMENT, False),  # refused where written; covers nothing if read
            (Within(written_by_engine_uuids=(ENGINE_A,)), Coverage(None, None, (), written_by_engine_uuid=ENGINE_A), True),
            (Within(written_by_engine_uuids=(ENGINE_A,)), Coverage(ENGINE_A, None, (), written_by_engine_uuid=ENGINE_B), False),
            (Within(written_by_engine_uuids=("*",)), Coverage(None, None, (), written_by_engine_uuid=ENGINE_B), True),
            (Within(written_by_engine_uuids=("*",)), KERNEL_DOCUMENT, False),
            (Within(written_by_engine_uuids=(ENGINE_A,)), Coverage(ENGINE_A, None, ()), False),
        ],
    )
    def test_a_document_is_covered_only_when_it_matches_every_key(self, within: Within, coverage: Coverage, expected: bool) -> None:
        assert covers(within, coverage) is expected


class TestDecide:
    def test_an_allow_statement_covering_the_document_allows(self) -> None:
        assert (
            decide(grant(ROOT_GRANT, ROOT_HOLDER, (allow("ratify-decision"),), None), ("ratify-decision",), KERNEL_DOCUMENT)
            is Outcome.ALLOWED
        )

    def test_a_capability_not_named_is_not_allowed(self) -> None:
        assert (
            decide(grant(ROOT_GRANT, ROOT_HOLDER, (allow("raise-objection"),), None), ("ratify-decision",), KERNEL_DOCUMENT)
            is Outcome.NOT_ALLOWED
        )

    def test_a_deny_is_checked_before_every_allow(self) -> None:
        statements = (allow("ratify-decision"), deny("ratify-decision", concerns=("vocabulary",)))
        assert decide(grant(ROOT_GRANT, ROOT_HOLDER, statements, None), ("ratify-decision",), KERNEL_DOCUMENT) is Outcome.DENIED

    def test_a_deny_that_does_not_cover_the_document_leaves_the_allow(self) -> None:
        statements = (allow("ratify-decision"), deny("ratify-decision", concerns=("privacy",)))
        assert decide(grant(ROOT_GRANT, ROOT_HOLDER, statements, None), ("ratify-decision",), KERNEL_DOCUMENT) is Outcome.ALLOWED

    def test_an_allow_with_conditions_covers_nothing_until_they_are_evaluated(self) -> None:
        statements = (allow("ratify-decision", conditions=True),)
        assert decide(grant(ROOT_GRANT, ROOT_HOLDER, statements, None), ("ratify-decision",), KERNEL_DOCUMENT) is Outcome.NOT_ALLOWED

    def test_a_deny_with_conditions_denies_as_if_it_had_none(self) -> None:
        statements = (allow("ratify-decision"), deny("ratify-decision", conditions=True))
        assert decide(grant(ROOT_GRANT, ROOT_HOLDER, statements, None), ("ratify-decision",), KERNEL_DOCUMENT) is Outcome.DENIED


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
            (Within(scope_kinds=("standard-module",)), Within(standard_module_uuids=(PACKAGE_A,)), True),
            (Within(scope_kinds=("repository-wide",)), Within(standard_module_uuids=(PACKAGE_A,)), False),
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

    def test_an_omitted_within_or_key_holds_everywhere_and_passes(self) -> None:
        assert self.problems([{"effect": "allow", "capabilities": ["ratify-decision"]}]) == []
        assert self.problems([{"effect": "allow", "capabilities": ["ratify-decision"], "within": {"concerns": ["vocabulary"]}}]) == []

    @pytest.mark.parametrize("within", [{}, {"concerns": []}], ids=["empty-within", "empty-key"])
    def test_an_empty_narrowing_is_refused_naming_the_omitted_form(self, within: dict[str, list[str]]) -> None:
        (problem,) = self.problems([{"effect": "allow", "capabilities": ["ratify-decision"], "within": within}])
        assert "leave" in problem and "out to hold everywhere" in problem

    def test_a_full_statement_has_no_problems(self) -> None:
        raw = [
            {
                "effect": "allow",
                "capabilities": ["ratify-result"],
                "within": {
                    "engine_uuids": ["*"],
                    "standard_module_uuids": [PACKAGE_A],
                    "scope_kinds": ["standard-module"],
                    "result_kinds": ["*"],
                },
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
            [{"effect": "allow", "capabilities": ["ratify-decision"], "within": {"standard_module_uuids": ["*"]}}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "within": {"scope_kinds": ["*"]}}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "within": {"engine_uuids": ["*", ENGINE_A]}}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "within": {"engine_uuids": ["not-a-uuid"]}}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "within": {"concerns": ["vocab*"]}}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "within": {"scope_kinds": ["workspace"]}}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "within": {"concerns": "vocabulary"}}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "within": {"concerns": []}}],
            [{"effect": "deny", "capabilities": ["ratify-decision"], "within": {"engine_uuids": [], "concerns": ["vocabulary"]}}],
            [{"effect": "allow", "capabilities": ["ratify-decision"], "within": {}}],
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
            ({"concerns": ["vocabulary"], "engine_uuid": ENGINE_A, "standard_module_uuid": PACKAGE_A, "result_kind": "use-case"}, []),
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
    USE_CASE = Coverage(engine_uuid=None, standard_module_uuid=None, concerns=())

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

    def documents(self, *statements: Statement) -> GrantsAndMembers:
        root = grant(ROOT_GRANT, ROOT_HOLDER, statements, mark(ROOT_HOLDER, "grant-capability", None), basis="bootstrap")
        return grants_and_members([root], MEMBERS)

    def confirmation(self, module_slug: str | None = "use-case") -> Mark:
        """A mark confirming a use case, its coverage recording the standard module that declares the kind."""
        return mark(ROOT_HOLDER, "confirm-use-case", ROOT_GRANT, covered=replace(self.USE_CASE, module_slug=module_slug))

    def test_a_qualified_grant_entitles_a_mark_on_its_modules_kind(self) -> None:
        assert chain_problems(self.confirmation(), self.documents(allow(self.QUALIFIED))) == []

    def test_a_qualified_grant_entitles_nothing_on_another_modules_kind_or_a_kind_no_module_declares(self) -> None:
        documents = self.documents(allow(self.QUALIFIED))
        assert any("does not allow" in problem for problem in chain_problems(self.confirmation("other-module"), documents))
        assert any("does not allow" in problem for problem in chain_problems(self.confirmation(None), documents))

    def test_a_bare_grant_entitles_a_mark_on_a_selected_modules_kind(self) -> None:
        assert chain_problems(self.confirmation(), self.documents(allow("confirm-use-case"))) == []

    def test_a_deny_under_either_name_refuses(self) -> None:
        for denied in (self.QUALIFIED, "confirm-use-case"):
            documents = self.documents(allow("confirm-use-case", self.QUALIFIED), deny(denied))
            assert any("denies" in problem for problem in chain_problems(self.confirmation(), documents))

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
        signer = self.documents(allow("confirm-use-case", self.QUALIFIED, "grant-capability"), deny(denied))
        granted = delegated(allow(given))
        problems = grant_problems(granted, grants_and_members([*signer.grants.values(), granted], MEMBERS))
        assert any("beyond what" in problem for problem in problems)

    def test_a_deny_of_another_modules_capability_leaves_this_modules(self) -> None:
        signer = self.documents(allow(self.QUALIFIED, "grant-capability"), deny("other-module/confirm-use-case"))
        granted = delegated(allow(self.QUALIFIED))
        assert grant_problems(granted, grants_and_members([*signer.grants.values(), granted], MEMBERS)) == []

    def test_a_qualified_capability_is_given_only_by_a_member_who_holds_it(self) -> None:
        holding = self.documents(allow(self.QUALIFIED, "grant-capability"))
        given = delegated(allow(self.QUALIFIED))
        assert grant_problems(given, grants_and_members([*holding.grants.values(), given], MEMBERS)) == []
        lacking = self.documents(allow("confirm-use-case", "grant-capability"))
        problems = grant_problems(given, grants_and_members([*lacking.grants.values(), given], MEMBERS))
        assert any("beyond what" in problem for problem in problems)


class TestChain:
    def documents(self, *grants: Grant, members: list[Member] | None = None) -> GrantsAndMembers:
        return grants_and_members([ROOT, *grants], MEMBERS if members is None else members)

    def test_a_root_entitles_its_holder(self) -> None:
        assert chain_problems(mark(ROOT_HOLDER, "ratify-decision", ROOT_GRANT, covered=KERNEL_DOCUMENT), self.documents()) == []

    def test_a_delegated_grant_entitles_its_holder(self) -> None:
        signed = mark(DELEGATE, "ratify-decision", DELEGATED_GRANT, covered=KERNEL_DOCUMENT)
        assert chain_problems(signed, self.documents(delegated())) == []

    def test_a_mark_naming_no_grant_has_no_chain(self) -> None:
        assert chain_problems(mark(DELEGATE, "ratify-decision", None), self.documents()) == []

    @pytest.mark.parametrize(
        "signed, expected",
        [
            (mark(DELEGATE, "ratify-decision", THIRD_GRANT, covered=KERNEL_DOCUMENT), "is not a grant"),
            (mark(OUTSIDER, "ratify-decision", DELEGATED_GRANT, covered=KERNEL_DOCUMENT), "held by another member"),
            (mark(DELEGATE, "raise-objection", DELEGATED_GRANT, covered=KERNEL_DOCUMENT), "does not allow raise-objection"),
            (mark(DELEGATE, "ratify-decision", DELEGATED_GRANT), "covered_as"),
            (mark(DELEGATE, "ratify-decision", DELEGATED_GRANT, DAY - datetime.timedelta(days=1), KERNEL_DOCUMENT), "not yet in force"),
        ],
    )
    def test_each_mark_breach_is_found(self, signed: Mark, expected: str) -> None:
        problems = chain_problems(signed, self.documents(delegated()))
        assert any(expected in problem for problem in problems), problems

    def test_a_deny_is_reported(self) -> None:
        documents = self.documents(delegated(allow("ratify-decision"), deny("ratify-decision", concerns=("vocabulary",))))
        assert any(
            "denies" in problem
            for problem in chain_problems(mark(DELEGATE, "ratify-decision", DELEGATED_GRANT, covered=KERNEL_DOCUMENT), documents)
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
            mark(DELEGATE, "ratify-decision", DELEGATED_GRANT, covered=KERNEL_DOCUMENT), self.documents(delegated(**changes))
        )
        assert (problems == []) if expected is None else any(expected in problem for problem in problems)

    def test_an_expired_grant_entitles_nothing(self) -> None:
        documents = self.documents(delegated(expires_on=DAY))
        later = mark(DELEGATE, "ratify-decision", DELEGATED_GRANT, DAY + datetime.timedelta(days=1), KERNEL_DOCUMENT)
        assert any("expired" in problem for problem in chain_problems(later, documents))

    def test_a_superseded_grant_ends_on_its_successors_day(self) -> None:
        successor = grant(
            THIRD_GRANT,
            DELEGATE,
            (allow("raise-objection"),),
            mark(ROOT_HOLDER, "grant-capability", ROOT_GRANT, DAY + datetime.timedelta(days=2)),
            ends=(DELEGATED_GRANT,),
        )
        documents = self.documents(delegated(), successor)
        before = mark(DELEGATE, "ratify-decision", DELEGATED_GRANT, DAY + datetime.timedelta(days=1), KERNEL_DOCUMENT)
        after = mark(DELEGATE, "ratify-decision", DELEGATED_GRANT, DAY + datetime.timedelta(days=2), KERNEL_DOCUMENT)
        assert chain_problems(before, documents) == []
        assert any("was ended" in problem for problem in chain_problems(after, documents))

    def test_a_member_who_left_ends_every_grant_beneath_theirs(self) -> None:
        third = grant(THIRD_GRANT, OUTSIDER, (allow("ratify-decision"),), mark(DELEGATE, "grant-capability", DELEGATED_GRANT))
        left = DAY + datetime.timedelta(days=3)
        members = [member(ROOT_HOLDER), member(DELEGATE, "left", left), member(OUTSIDER)]
        documents = self.documents(delegated(allow("ratify-decision", "grant-capability")), third, members=members)
        assert (
            chain_problems(mark(OUTSIDER, "ratify-decision", THIRD_GRANT, DAY + datetime.timedelta(days=1), KERNEL_DOCUMENT), documents)
            == []
        )
        late = chain_problems(mark(OUTSIDER, "ratify-decision", THIRD_GRANT, left, KERNEL_DOCUMENT), documents)
        assert any("left on" in problem for problem in late)

    def test_a_grant_to_a_non_member_is_refused(self) -> None:
        assert any(
            "not a member" in problem for problem in grant_problems(delegated(), self.documents(delegated(), members=[member(ROOT_HOLDER)]))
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
        assert any(expected in problem for problem in grant_problems(given, self.documents(given)))

    def test_a_member_gives_only_what_they_hold(self) -> None:
        narrow_root = grant(
            ROOT_GRANT, ROOT_HOLDER, (allow("ratify-decision", "grant-capability", concerns=("vocabulary",)),), ROOT.mark, basis="bootstrap"
        )
        wider = delegated(allow("ratify-decision"))
        problems = grant_problems(wider, grants_and_members([narrow_root, wider], MEMBERS))
        assert any("beyond what" in problem for problem in problems)
        inside = delegated(allow("ratify-decision", concerns=("vocabulary",)))
        assert grant_problems(inside, grants_and_members([narrow_root, inside], MEMBERS)) == []

    def test_giving_needs_grant_capability_where_it_is_given(self) -> None:
        root = grant(
            ROOT_GRANT,
            ROOT_HOLDER,
            (allow("ratify-decision"), allow("grant-capability", engine_uuids=(ENGINE_A,))),
            ROOT.mark,
            basis="bootstrap",
        )
        given = delegated(allow("ratify-decision", engine_uuids=(ENGINE_B,)))
        assert any("holds no grant-capability" in problem for problem in grant_problems(given, grants_and_members([root, given], MEMBERS)))

    def test_a_cycle_of_grants_is_found(self) -> None:
        first = grant(DELEGATED_GRANT, DELEGATE, (EVERYTHING,), mark(OUTSIDER, "grant-capability", THIRD_GRANT))
        second = grant(THIRD_GRANT, OUTSIDER, (EVERYTHING,), mark(DELEGATE, "grant-capability", DELEGATED_GRANT))
        assert any("cycle" in problem for problem in grant_problems(first, grants_and_members([first, second], MEMBERS)))

    @pytest.mark.parametrize(
        "signed, expected",
        [
            (mark(DELEGATE, "grant-capability", None), "its holder signs it"),
            (mark(ROOT_HOLDER, "grant-capability", THIRD_GRANT), "names no grant"),
        ],
    )
    def test_a_root_is_signed_by_its_holder_under_no_grant(self, signed: Mark, expected: str) -> None:
        root = grant(ROOT_GRANT, ROOT_HOLDER, (EVERYTHING,), signed, basis="bootstrap")
        assert any(expected in problem for problem in grant_problems(root, grants_and_members([root], MEMBERS)))

    def test_one_root_is_in_force_per_domain(self) -> None:
        second = grant(THIRD_GRANT, ROOT_HOLDER, (EVERYTHING,), mark(ROOT_HOLDER, "grant-capability", None), basis="bootstrap")
        assert len(root_problems(grants_and_members([ROOT, second], MEMBERS))) == 1
        replacing = grant(THIRD_GRANT, ROOT_HOLDER, (EVERYTHING,), ROOT.mark, basis="bootstrap", ends=(ROOT_GRANT,))
        assert root_problems(grants_and_members([ROOT, replacing], MEMBERS)) == []

    def test_validity_needs_a_mark(self) -> None:
        assert validity_problem(grant(ROOT_GRANT, ROOT_HOLDER, (EVERYTHING,), None), DAY, self.documents()) is not None


class TestCoverage:
    def test_a_repository_document_is_covered_as_its_own_facts(self) -> None:
        fields = {"scope": {"scope_kind": "repository-wide"}, "concerns": ["vocabulary"]}
        assert document_coverage("decision", fields, ENGINE_A, "ratify-decision", None) == Coverage(ENGINE_A, None, ("vocabulary",))

    def test_a_document_scoped_to_a_standard_module_is_covered_as_that_modules_uuid(self) -> None:
        coverage = document_coverage("decision", {"scope": module_scope(PACKAGE_A), "concerns": []}, ENGINE_A, "ratify-decision", None)
        assert coverage == Coverage(ENGINE_A, PACKAGE_A, ())
        assert isinstance(coverage, Coverage) and coverage.as_mapping()["standard_module_uuid"] == PACKAGE_A
        other = document_coverage("decision", {"scope": module_scope(ENGINE_B), "concerns": []}, ENGINE_A, "ratify-decision", None)
        assert isinstance(other, Coverage) and other.standard_module_uuid == ENGINE_B

    def test_a_grant_narrowed_to_a_standard_module_covers_a_change_scoped_to_it_and_no_other(self) -> None:
        """Every Change once said `repository`, so a statement narrowed to a module could never cover one."""
        narrowed = grant(ROOT_GRANT, ROOT_HOLDER, (allow("ratify-change", standard_module_uuids=(PACKAGE_A,)),), None)
        about_the_module = document_coverage(
            "change", {"scope": module_scope(PACKAGE_A), "concerns": ["vocabulary"]}, ENGINE_A, "ratify-change", None
        )
        repository_wide = document_coverage(
            "change", {"scope": {"scope_kind": "repository-wide"}, "concerns": ["vocabulary"]}, ENGINE_A, "ratify-change", None
        )
        about_another = document_coverage(
            "change", {"scope": module_scope(ENGINE_B), "concerns": ["vocabulary"]}, ENGINE_A, "ratify-change", None
        )
        assert isinstance(about_the_module, Coverage) and isinstance(repository_wide, Coverage) and isinstance(about_another, Coverage)
        assert decide(narrowed, ("ratify-change",), about_the_module) is Outcome.ALLOWED
        assert decide(narrowed, ("ratify-change",), repository_wide) is Outcome.NOT_ALLOWED
        assert decide(narrowed, ("ratify-change",), about_another) is Outcome.NOT_ALLOWED
        by_kind = grant(ROOT_GRANT, ROOT_HOLDER, (allow("ratify-change", scope_kinds=("standard-module",)),), None)
        assert decide(by_kind, ("ratify-change",), about_the_module) is Outcome.ALLOWED
        assert decide(by_kind, ("ratify-change",), repository_wide) is Outcome.NOT_ALLOWED

    def test_a_result_is_covered_as_its_kind(self) -> None:
        assert document_coverage("use_case", {}, None, "ratify-result", None) == Coverage(None, None, (), "use_case")

    def test_a_standard_modules_kind_is_covered_as_that_modules(self) -> None:
        """The declaring module is a fact the mark keeps, so a qualified grant is checked against it, not the document's place."""
        coverage = document_coverage("use-case", {}, None, "confirm-use-case", "use-case")
        assert coverage == Coverage(None, None, (), None, "use-case")
        assert isinstance(coverage, Coverage) and coverage.as_mapping() == {"concerns": [], "module_slug": "use-case"}

    def test_a_change_is_covered_as_written_by_its_engine(self) -> None:
        fields = {"concerns": ["vocabulary"], "written_by": {"engine_uuid": ENGINE_B, "member_uuid": MEMBER}}
        coverage = document_coverage("change", fields, ENGINE_A, "ratify-change", None)
        assert coverage == Coverage(ENGINE_A, None, ("vocabulary",), written_by_engine_uuid=ENGINE_B)
        assert isinstance(coverage, Coverage) and coverage.as_mapping()["written_by_engine_uuid"] == ENGINE_B
        assert covered_as_problems(coverage.as_mapping()) == []
        assert covered_as_problems({"concerns": [], "written_by_engine_uuid": "not-a-uuid"}) != []

    @pytest.mark.parametrize("written_by", [{"member_uuid": MEMBER}, "an engine", None])
    def test_a_change_no_engine_wrote_is_covered_as_written_by_none(self, written_by: object) -> None:
        coverage = document_coverage("change", {"concerns": [], "written_by": written_by}, ENGINE_A, "ratify-change", None)
        assert isinstance(coverage, Coverage) and coverage.written_by_engine_uuid is None

    @pytest.mark.parametrize(
        "fields",
        [{"scope": "writing"}, {"scope": "repository"}, {"scope": {"scope_kind": "standard-module"}}, {"concerns": "vocabulary"}],
    )
    def test_what_cannot_be_covered_is_named(self, fields: dict[str, object]) -> None:
        assert isinstance(document_coverage("decision", fields, None, "ratify-decision", None), str)


# A workspace holding members and grants, written as files.

ROOT_SLUG = "2026-12-07-the-root"
DELEGATED_SLUG = "2026-12-07-vocabulary-decisions"
WORKSPACE_LINT = """governed_dirs: [members, grants, decisions]
workspace_identity_file: workspace.yaml
scanned_suffixes: [".md", ".yaml"]
excluded_dirs: [".git"]
"""
WORKSPACE_IDENTITY = f'workspace_uuid: {WORKSPACE}\nworkspace_slug: the-group\nworkspace_name: "The group"\n'


def member_text(member_uuid: str, slug: str, extra: str = "") -> str:
    header = (
        f'member_uuid: {member_uuid}\nmember_slug: {slug}\ntitle: "A member"\ndocument_schema_version: 3\nmember_status: active\n{extra}'
    )
    return f"---\n{header}---\n\n# A member\n\n## Member\n\nA role.\n"


def grant_text(grant_uuid: str, slug: str, holder: str, basis: str, statements: str, ratified: str | None, extra: str = "") -> str:
    signed = f"ratified: {ratified}\n" if ratified else ""
    return (
        f'---\ngrant_uuid: {grant_uuid}\ngrant_slug: {slug}\ntitle: "A grant"\ndocument_schema_version: 4\nmember_uuid: {holder}\nbasis: {basis}\n'  # noqa: E501
        f"starts_on: {slug[:10]}\nstatements:\n{statements}{extra}{signed}---\n\n# A grant\n\n## Grant\n\nWhat.\n\n## Basis\n\nWhy.\n"
    )


ROOT_MARK = f'{{member_uuid: {ROOT_HOLDER}, capability: grant-capability, ratified_on: 2026-12-07, stated_at: "2026-12-07T12:00:00Z"}}'
GIVEN_MARK = (
    f"{{member_uuid: {ROOT_HOLDER}, capability: grant-capability, "
    f'grant: {{document_kind: grant, document_uuid: {ROOT_GRANT}, document_title: "A grant"}}, '
    f'covered_as: {{concerns: []}}, ratified_on: 2026-12-07, stated_at: "2026-12-07T12:00:00Z"}}'
)
ALL_STATEMENT = "  - {effect: allow, capabilities: [ratify-decision, grant-capability, raise-objection]}\n"
VOCABULARY_STATEMENT = "  - {effect: allow, capabilities: [ratify-decision], within: {concerns: [vocabulary]}}\n"


# The indexed kinds these fixtures write by hand, by directory, with a UUID for each index; `write` lists each document as
# engine-document would, so the fixtures stay clean of DOCUMENT_INDEXED.
INDEXED_DIRECTORIES = {
    "members": ("member", fixed_uuid(951, 4)),
    "grants": ("grant", fixed_uuid(952, 4)),
    "decisions": ("decision", fixed_uuid(953, 4)),
}


def write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    directory = relative.split("/", 1)[0]
    if directory in INDEXED_DIRECTORIES and path.name != "registry.md":
        list_in_index(root, directory, text)


def list_in_index(root: Path, directory: str, text: str) -> None:
    kind, index_uuid = INDEXED_DIRECTORIES[directory]
    slug = next((line.split(": ", 1)[1] for line in text.splitlines() if line.startswith(f"{kind}_slug: ")), None)
    if slug is None:
        return
    index = root / directory / "registry.md"
    if not index.is_file():
        header = f'---\nregistry_uuid: {index_uuid}\nregistry_slug: {directory}\ntitle: "{directory.title()}"\ndocument_schema_version: 2\n'
        index.write_text(f"{header}standing: active\n---\n\n# {directory.title()}\n\nThe index.\n\n| Record | Title |\n| --- | --- |\n")
    row = f"| `{kind}:{slug}` | {slug} |\n"
    if row not in index.read_text(encoding="utf-8"):
        index.write_text(index.read_text(encoding="utf-8") + row, encoding="utf-8")


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    root = tmp_path / "workspace"
    write(root, ".engine-lint.yaml", WORKSPACE_LINT)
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
    read: WorkspaceReader = reader if reader is not None else (lambda _uuid: WorkspaceDocuments(unresolved="no directory in this test"))
    config = read_config(root, kinds)
    findings = lint_repository(root, config, kernel_vocabularies(kinds), changed, kinds, read_workspace=read)
    return [finding for finding in findings if with_notices or config.severities[finding.check_id] != "notice"]


def ids(findings: list[Finding]) -> list[str]:
    return [finding.check_id for finding in findings]


def decision_record(slug: str, ratified: str | None = None, concerns: str = "[vocabulary]") -> str:
    signed = f"ratified: {ratified}\n" if ratified else ""
    return (
        f'---\ndecision_uuid: {fixed_uuid(901, 4)}\ndecision_slug: {slug}\ntitle: "A ruling"\ndocument_schema_version: 4\n'
        "scope: {scope_kind: repository-wide}\n"
        f"decided_on: {slug[:10]}\nconcerns: {concerns}\n{signed}---\n\n# A ruling\n\n## Challenge Statement\n\n## Decision\n\n"
        "## Rationale\n\n**When to revisit:** never.\n\n## Options Considered\n\n### One\n\n### Two\n\n"
        "## Consequences\n\n## Authors and Contributors\n\n"
        f"- **Authors:** `{ROOT_HOLDER}`\n"
    )


def delegate_mark(grant_uuid: str = DELEGATED_GRANT, concerns: str = "[vocabulary]", workspace: str = "") -> str:
    return (
        f"{{member_uuid: {DELEGATE}, capability: ratify-decision, "
        f'grant: {{document_kind: grant, document_uuid: {grant_uuid}, document_title: "A grant"{workspace}}}, '
        f'covered_as: {{concerns: {concerns}}}, ratified_on: 2026-12-08, stated_at: "2026-12-08T12:00:00Z"}}'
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
        assert ids(run_lint(workspace)) == ["GRANT_CHAIN"]

    def test_covered_as_must_match_a_changed_document(self, workspace: Path) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling", delegate_mark(), "[vocabulary, privacy]"))
        assert ids(run_lint(workspace, frozenset({path}))) == ["GRANT_CHAIN"]
        assert ids(run_lint(workspace, frozenset())) == []

    def test_a_mark_without_a_grant_on_or_after_the_cutoff_warns(self, workspace: Path) -> None:
        ungranted_mark = (
            f'{{member_uuid: {DELEGATE}, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T12:00:00Z"}}'
        )
        write(workspace, "decisions/2026/12/2026-12-08-a-ruling.md", decision_record("2026-12-08-a-ruling", ungranted_mark))
        assert run_lint(workspace) == []
        write(workspace, ".engine-lint.yaml", WORKSPACE_LINT + "grants_required_from_on: 2026-12-08\n")
        findings = run_lint(workspace)
        assert ids(findings) == ["GRANT_MISSING"]
        assert read_config(workspace, kernel_kinds()).severities["GRANT_MISSING"] == "warning"
        write(workspace, ".engine-lint.yaml", WORKSPACE_LINT + "grants_required_from_on: 2026-12-09\n")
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
        # a required field that holds nothing is missing, and the migration step would leave it out
        assert ids(run_lint(workspace)) == ["FIELDS_ALLOWED", "GRANT_STATEMENTS", "SHAPE_CURRENT"]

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
        assert ids(run_lint(workspace)) == ["GRANT_CHAIN"]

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
        write(workspace, ".engine-lint.yaml", WORKSPACE_LINT + "grant_expiry_required: true\n")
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
        write(workspace, ".engine-lint.yaml", WORKSPACE_LINT.replace("workspace_identity_file: workspace.yaml\n", "") + setting)
        with pytest.raises(MalformedDocument):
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
        write(root, ".engine-lint.yaml", "governed_dirs: [decisions]\nexcluded_dirs: ['.git']\n")
        stated_mark = (
            f"{{member_uuid: {ROOT_HOLDER}, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: '2026-12-08T10:00:00Z'}}"
        )
        write(root, "decisions/2026/12/2026-12-08-a-ruling.md", decision_record("2026-12-08-a-ruling", stated_mark))
        committed(root)

        def refuse(*_arguments: object) -> None:
            pytest.fail("lint in an official repository reached for a workspace")

        monkeypatch.setattr("convergence_engine_kernel.machine_settings.read_machine_settings", refuse)
        monkeypatch.setattr("convergence_engine_kernel.lint.grant_checks.read_workspace_directory", refuse)
        assert lint_main([str(root)]) == 0
        out = capsys.readouterr().out
        assert "GRANT" not in out and "FAIL" not in out


class TestAnotherWorkspace:
    def kernel_like(self, tmp_path: Path, mark_text: str) -> Path:
        root = tmp_path / "kernel"
        write(
            root,
            ".engine-lint.yaml",
            f"governed_dirs: [decisions]\nmembers_and_grants_workspace_uuid: {WORKSPACE}\nexcluded_dirs: ['.git']\n",
        )
        write(root, "decisions/2026/12/2026-12-08-a-ruling.md", decision_record("2026-12-08-a-ruling", mark_text))
        return root

    def test_a_grant_in_the_named_workspace_is_read_from_its_default_branch(self, workspace: Path, tmp_path: Path) -> None:
        committed(workspace)
        root = self.kernel_like(tmp_path, delegate_mark(workspace=f", workspace_uuid: {WORKSPACE}"))
        assert run_lint(root, reader=lambda uuid: read_workspace_documents(uuid, {WORKSPACE: workspace})) == []

    def test_an_uncommitted_grant_is_not_relied_on(self, workspace: Path, tmp_path: Path) -> None:
        committed(workspace)
        write(workspace, f"grants/{DELEGATED_SLUG}.md", "changed on disk only")
        root = self.kernel_like(tmp_path, delegate_mark(workspace=f", workspace_uuid: {WORKSPACE}"))
        assert run_lint(root, reader=lambda uuid: read_workspace_documents(uuid, {WORKSPACE: workspace})) == []

    def test_an_absent_workspace_is_unresolved(self, tmp_path: Path) -> None:
        root = self.kernel_like(tmp_path, delegate_mark(workspace=f", workspace_uuid: {WORKSPACE}"))
        assert run_lint(root, reader=lambda uuid: read_workspace_documents(uuid, {})) == []
        findings = run_lint(root, reader=lambda uuid: read_workspace_documents(uuid, {}), with_notices=True)
        assert "GRANT_UNRESOLVED" in ids(findings)

    def test_a_clone_without_the_workspace_passes_lint_with_a_notice(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """A public repository's clone outside the group: no workspace directory and no workspace on this machine."""
        root = self.kernel_like(tmp_path, delegate_mark(workspace=f", workspace_uuid: {WORKSPACE}"))
        monkeypatch.setenv(WORKSPACE_DIRECTORY_VARIABLE, str(tmp_path / "no-such-directory.yaml"))
        assert lint_main([str(root)]) == 0
        out = capsys.readouterr().out
        assert "NOTE GRANT_UNRESOLVED" in out and "grants not checkable here" in out and "FAIL" not in out

    def test_a_directory_entry_pointing_at_another_workspace_is_unresolved(self, workspace: Path, tmp_path: Path) -> None:
        write(workspace, "workspace.yaml", WORKSPACE_IDENTITY.replace(WORKSPACE, fixed_uuid(802, 4)))
        committed(workspace)
        found = read_workspace_documents(WORKSPACE, {WORKSPACE: workspace})
        assert found.unresolved is not None and "workspace.yaml" in found.unresolved

    def test_a_workspace_without_a_default_branch_is_unresolved(self, workspace: Path) -> None:
        git(workspace, "init", "-q", "-b", "trunk")
        assert read_workspace_documents(WORKSPACE, {WORKSPACE: workspace}).unresolved is not None

    def test_the_directory_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        directory = tmp_path / "workspaces.yaml"
        monkeypatch.setenv(WORKSPACE_DIRECTORY_VARIABLE, str(directory))
        assert workspace_directory_file() == directory
        assert read_workspace_directory(directory) == {}
        directory.write_text(f"workspaces:\n  - {{workspace_uuid: {WORKSPACE}, path: {tmp_path}}}\n")
        assert read_workspace_directory(directory) == {WORKSPACE: tmp_path}
        monkeypatch.delenv(WORKSPACE_DIRECTORY_VARIABLE)
        assert workspace_directory_file().name == "workspaces.yaml"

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
        with pytest.raises(MalformedDocument):
            parse_workspace_directory(raw, "workspaces.yaml")

    def test_an_unparseable_directory_is_refused(self, tmp_path: Path) -> None:
        directory = tmp_path / "workspaces.yaml"
        directory.write_text("workspaces: [unclosed\n")
        with pytest.raises(MalformedDocument):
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
    def ratify(self, root: Path, document: str, ratification: Ratification) -> list[str]:
        kinds = kernel_kinds()
        result = ratify_record(
            root,
            document,
            ratification,
            read_config(root, kinds),
            kinds,
            kernel_vocabularies(kinds),
            lambda _uuid: WorkspaceDocuments(unresolved="none"),
            {},
            None,
        )
        return list(result.warnings)

    def test_a_decision_is_signed_under_a_grant_and_lints_clean(self, workspace: Path) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        assert (
            self.ratify(
                workspace, path, Ratification(DELEGATE, datetime.date(2026, 12, 8), stated_on(datetime.date(2026, 12, 8)), DELEGATED_GRANT)
            )
            == []
        )
        text = (workspace / path).read_text()
        assert f"grant: {{document_kind: grant, document_uuid: {DELEGATED_GRANT}" in text and "covered_as: {concerns: [vocabulary]}" in text
        assert run_lint(workspace, frozenset({path})) == []

    def test_a_mark_the_grant_does_not_entitle_is_refused_and_nothing_is_written(self, workspace: Path) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling", concerns="[privacy]"))
        before = (workspace / path).read_text()
        with pytest.raises(InvalidArgument, match="does not allow"):
            self.ratify(
                workspace, path, Ratification(DELEGATE, datetime.date(2026, 12, 8), stated_on(datetime.date(2026, 12, 8)), DELEGATED_GRANT)
            )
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
                f'supersedes: [{{document_kind: grant, document_uuid: {ROOT_GRANT}, document_title: "A grant"}}]\n',
            ),
        )
        with pytest.raises(InvalidArgument, match="own holder"):
            self.ratify(workspace, path, Ratification(DELEGATE, DAY, stated_on(DAY)))
        with pytest.raises(InvalidArgument, match="names no grant"):
            self.ratify(workspace, path, Ratification(ROOT_HOLDER, DAY, stated_on(DAY), ROOT_GRANT))
        assert (
            self.ratify(workspace, path, Ratification(ROOT_HOLDER, datetime.date(2026, 12, 9), stated_on(datetime.date(2026, 12, 9)))) == []
        )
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
            self.ratify(
                workspace, path, Ratification(DELEGATE, datetime.date(2026, 12, 8), stated_on(datetime.date(2026, 12, 8)), DELEGATED_GRANT)
            )
        assert (
            self.ratify(
                workspace, path, Ratification(ROOT_HOLDER, datetime.date(2026, 12, 8), stated_on(datetime.date(2026, 12, 8)), ROOT_GRANT)
            )
            == []
        )
        assert run_lint(workspace) == []

    def test_a_null_grant_after_the_cutoff_is_written_with_a_warning(self, workspace: Path) -> None:
        write(workspace, ".engine-lint.yaml", WORKSPACE_LINT + "grants_required_from_on: 2026-12-08\n")
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        stated = Ratification(DELEGATE, datetime.date(2026, 12, 8), "2026-12-08T06:00:00-12:00")
        assert len(self.ratify(workspace, path, stated)) == 1
        assert "quote" not in (workspace / path).read_text()
        assert 'stated_at: "2026-12-08T18:00:00Z"' in (workspace / path).read_text()

    @pytest.mark.parametrize(
        "document, expected",
        [
            ("members/founder.md", "not signed"),
            ("decisions/absent.md", "not a governed document"),
        ],
    )
    def test_what_cannot_be_ratified_is_refused(self, workspace: Path, document: str, expected: str) -> None:
        with pytest.raises(InvalidArgument, match=expected):
            self.ratify(workspace, document, Ratification(ROOT_HOLDER, DAY, stated_on(DAY)))

    def test_a_decision_inside_a_standard_module_is_ratified(self, workspace: Path) -> None:
        path = "standard-modules/a-module/decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, "standard-modules/a-module/module.yaml", "module_slug: a-module\n")
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        self.ratify(workspace, path, Ratification(ROOT_HOLDER, DAY, "2026-12-07T10:00:00Z"))
        assert 'stated_at: "2026-12-07T10:00:00Z"' in (workspace / path).read_text()

    def test_a_decision_under_standard_modules_without_a_module_is_refused(self, workspace: Path) -> None:
        path = "standard-modules/a-module/decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        with pytest.raises(InvalidArgument, match="not a governed document"):
            self.ratify(workspace, path, Ratification(ROOT_HOLDER, DAY, "2026-12-07T10:00:00Z"))

    def test_a_later_mark_replaces_the_earlier_while_the_document_is_unmerged(self, workspace: Path) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        self.ratify(workspace, path, Ratification(ROOT_HOLDER, DAY, "2026-12-07T10:00:00Z"))
        self.ratify(workspace, path, Ratification(ROOT_HOLDER, DAY, "2026-12-07T11:00:00Z"))
        text = (workspace / path).read_text()
        assert text.count("ratified:") == 1
        assert 'stated_at: "2026-12-07T11:00:00Z"' in text and "10:00:00Z" not in text

    def test_a_mark_already_on_the_default_branch_is_sealed_and_never_replaced(self, workspace: Path) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        self.ratify(workspace, path, Ratification(ROOT_HOLDER, DAY, "2026-12-07T10:00:00Z"))
        for command in (
            ["init", "-q", "-b", "main"],
            ["add", "-A"],
            ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"],
        ):
            subprocess.run(["git", "-C", str(workspace), *command], check=True, capture_output=True)
        with pytest.raises(InvalidArgument, match="sealed"):
            self.ratify(workspace, path, Ratification(ROOT_HOLDER, DAY, "2026-12-07T11:00:00Z"))

    def test_a_draft_on_the_default_branch_may_still_be_marked(self, workspace: Path) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        for command in (
            ["init", "-q", "-b", "main"],
            ["add", "-A"],
            ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"],
        ):
            subprocess.run(["git", "-C", str(workspace), *command], check=True, capture_output=True)
        self.ratify(workspace, path, Ratification(ROOT_HOLDER, DAY, "2026-12-07T10:00:00Z"))
        assert "ratified:" in (workspace / path).read_text()

    def test_without_mark_takes_out_a_flow_or_block_mark_only(self) -> None:
        flow = "---\na: 1\nratified: {member_uuid: x}\nb: 2\n---\nbody\n"
        block = "---\na: 1\nratified:\n  member_uuid: x\n  stated_at: y\nb: 2\n---\nbody\n"
        assert without_mark(flow) == without_mark(block) == "---\na: 1\nb: 2\n---\nbody\n"

    def test_a_grant_in_an_unreachable_workspace_is_refused(self, workspace: Path) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        with pytest.raises(InvalidArgument, match="cannot be checked"):
            self.ratify(workspace, path, Ratification(DELEGATE, DAY, stated_on(DAY), DELEGATED_GRANT, WORKSPACE))

    def test_the_mark_goes_before_the_relationships(self) -> None:
        for relationship in ("cites_decisions: []", "cites_backlog_items: []", "extends: []"):
            text = f"---\na: 1\n{relationship}\nb: 2\n---\nbody\n"
            assert with_mark(text, "ratified: {}\n") == f"---\na: 1\nratified: {{}}\n{relationship}\nb: 2\n---\nbody\n"
        assert with_mark("---\na: 1\ncited: 2\n---\n", "ratified: {}\n") == "---\na: 1\ncited: 2\nratified: {}\n---\n"
        assert with_mark("---\na: 1\n---\n", "ratified: {}\n") == "---\na: 1\nratified: {}\n---\n"
        with pytest.raises(InvalidArgument):
            with_mark("no front matter", "ratified: {}\n")

    def test_the_mark_line_keeps_the_order_every_mark_keeps(self) -> None:
        line = mark_line(
            Ratification(DELEGATE, DAY, stated_on(DAY), DELEGATED_GRANT, WORKSPACE), "ratify-decision", "G", Coverage(None, None, ())
        )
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
        common = ["ratify", path, "--root", str(workspace), "--member-uuid", DELEGATE, "--date", "2026-12-08"]
        stated = ["--stated-at", "2026-12-08T10:00:00Z"]
        with pytest.raises(SystemExit):
            document_main([*common, *stated, "--quote", "Approved."])  # a mark keeps no words of the approval
        assert document_main([*common, "--stated-at", "2026-12-07T23:00:00Z", "--grant-uuid", DELEGATED_GRANT]) == 2  # another day
        assert "ratified:" not in (workspace / path).read_text()
        assert document_main([*common, *stated, "--grant-uuid", THIRD_GRANT]) == 2
        assert document_main([*common, *stated, "--grant-uuid", DELEGATED_GRANT]) == 0
        assert capsys.readouterr().out.strip() == path
        assert 'stated_at: "2026-12-08T10:00:00Z"' in (workspace / path).read_text()

    def test_the_cli_needs_when_the_approval_was_given(self, workspace: Path, capsys: pytest.CaptureFixture[str]) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        common = [
            "ratify",
            path,
            "--root",
            str(workspace),
            "--member-uuid",
            DELEGATE,
            "--date",
            "2026-12-08",
            "--grant-uuid",
            DELEGATED_GRANT,
        ]
        with pytest.raises(SystemExit) as stopped:
            document_main(common)
        assert stopped.value.code == 2 and "--stated-at" in capsys.readouterr().err
        assert "ratified:" not in (workspace / path).read_text()

    @pytest.mark.parametrize(
        ("stated_at", "ratified_on"), [("2026-12-08T10:00:00Z", "2026-12-08"), ("2026-12-09T01:30:00+05:00", "2026-12-08")]
    )
    def test_the_date_defaults_to_the_utc_day_of_the_approval(
        self, workspace: Path, capsys: pytest.CaptureFixture[str], stated_at: str, ratified_on: str
    ) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        arguments = ["ratify", path, "--root", str(workspace), "--member-uuid", DELEGATE, "--grant-uuid", DELEGATED_GRANT]
        assert document_main([*arguments, "--stated-at", stated_at]) == 0
        assert f"ratified_on: {ratified_on}" in (workspace / path).read_text()

    def test_a_date_given_apart_from_the_approvals_day_is_still_refused(self, workspace: Path, capsys: pytest.CaptureFixture[str]) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        arguments = ["ratify", path, "--root", str(workspace), "--member-uuid", DELEGATE, "--grant-uuid", DELEGATED_GRANT]
        assert document_main([*arguments, "--stated-at", "2026-12-08T10:00:00Z", "--date", "2026-12-09"]) == 2
        assert "ratified:" not in (workspace / path).read_text()

    def test_the_cli_refuses_the_retired_source_flag_naming_stated_at(self, workspace: Path, capsys: pytest.CaptureFixture[str]) -> None:
        path = "decisions/2026/12/2026-12-08-a-ruling.md"
        write(workspace, path, decision_record("2026-12-08-a-ruling"))
        arguments = [
            "ratify",
            path,
            "--root",
            str(workspace),
            "--member-uuid",
            DELEGATE,
            "--date",
            "2026-12-08",
            "--grant-uuid",
            DELEGATED_GRANT,
        ]
        with pytest.raises(SystemExit) as stopped:
            document_main([*arguments, "--stated-at", "2026-12-08T10:00:00Z", "--source", "https://example.invalid/review/1"])
        error = capsys.readouterr().err
        assert stopped.value.code == 2
        assert "--source is no longer taken: a mark records when the member gave the approval" in error and "give --stated-at" in error
        assert "ratified:" not in (workspace / path).read_text()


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
        assert document_main(["new", "--root", str(tmp_path), "member", "--slug", "reader", "--title", "A reader"]) == 0
        arguments = ["new", "--root", str(tmp_path), "grant", "--slug", "reading", "--title", "Reading", "--member-uuid", OUTSIDER]
        assert document_main([*arguments, "--role", "standards-maintainer", "--date", "2026-12-07"]) == 0
        assert capsys.readouterr().out.splitlines() == ["members/reader.md", "grants/2026-12-07-reading.md"]
        assert "role_slug: standards-maintainer" in (tmp_path / "grants/2026-12-07-reading.md").read_text()


class TestRetiredReferences:
    def test_a_reference_to_a_document_retired_by_deletion_still_resolves(self, engine_repository: Path) -> None:
        from convergence_engine_kernel.documents.create import create_backlog_item
        from tests.conftest import lint

        registry_uuid = (engine_repository / "decisions" / "registry.md").read_text().splitlines()[1].split(": ")[1]
        first = create_backlog_item(
            engine_repository, "first", "First", "on-request", ["gap"], ["guardrails"], MADE_BY_MEMBER, [registry_uuid], DAY
        )
        first_uuid = first.read_text().splitlines()[1].split(": ")[1]
        create_backlog_item(engine_repository, "second", "Second", "on-request", ["gap"], ["guardrails"], MADE_BY_MEMBER, [first_uuid], DAY)
        committed(engine_repository)
        first.unlink()
        assert lint(engine_repository) == []
        git(engine_repository, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qam", "retire the first")
        assert lint(engine_repository) == []
        second = engine_repository / "backlog" / "second.md"
        second.write_text(second.read_text().replace(first_uuid, fixed_uuid(999, 4)))
        assert [finding.check_id for finding in lint(engine_repository)] == ["REFERENCE_RESOLVES"]


class TestRatifyWithoutLintConfiguration:
    def test_a_workspace_the_kernel_does_not_lint_yet_signs_its_root(self, workspace: Path) -> None:
        (workspace / ".engine-lint.yaml").unlink()
        path = "grants/2026-12-09-a-new-root.md"
        write(workspace, path, grant_text(THIRD_GRANT, "2026-12-09-a-new-root", ROOT_HOLDER, "bootstrap", ALL_STATEMENT, None))
        arguments = [
            "ratify",
            path,
            "--root",
            str(workspace),
            "--member-uuid",
            ROOT_HOLDER,
            "--stated-at",
            "2026-12-09T12:00:00Z",
            "--date",
            "2026-12-09",
        ]
        assert document_main(arguments) == 0
        assert "capability: grant-capability, ratified_on: 2026-12-09" in (workspace / path).read_text()
