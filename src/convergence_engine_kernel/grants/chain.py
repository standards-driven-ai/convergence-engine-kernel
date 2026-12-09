"""The grant chain behind a mark: each link valid on the day it is relied on, ending at a root, never in a cycle.

Pure. `GrantRecords` holds every member and grant of the location that holds them; the checks read nothing else.
"""

import datetime
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from convergence_engine_kernel.grants.evaluation import Outcome, decide, holds_within
from convergence_engine_kernel.grants.model import BOOTSTRAP_BASIS, GRANT_CAPABILITY, LEFT_STATUS, Grant, Mark, Member, capability_names


@dataclass(frozen=True)
class GrantRecords:
    grants: Mapping[str, Grant]
    members: Mapping[str, Member]
    ended_on: Mapping[str, datetime.date]


def _effective_on(grant: Grant) -> datetime.date | None:
    """The day a signed grant comes into force: its start, or its signing if later."""
    return max(grant.starts_on, grant.mark.ratified_on) if grant.mark is not None else None


def grant_records(grants: Iterable[Grant], members: Iterable[Member]) -> GrantRecords:
    """The records, with the day each grant was ended by a signed grant that supersedes or retires it."""
    by_uuid = {grant.grant_uuid: grant for grant in grants}
    ended_on: dict[str, datetime.date] = {}
    for grant in by_uuid.values():
        effective = _effective_on(grant)
        if effective is None:
            continue
        for target in grant.ends:
            ended_on[target] = min(ended_on.get(target, effective), effective)
    return GrantRecords(grants=by_uuid, members={member.member_uuid: member for member in members}, ended_on=ended_on)


def validity_problem(grant: Grant, on: datetime.date, records: GrantRecords) -> str | None:
    """Why the grant does not hold on that day, or None when it does."""
    label = f"grant:{grant.slug}"
    if grant.mark is None:
        return f"{label} is a draft: it has no mark"
    if grant.mark.ratified_on > on or grant.starts_on > on:
        return f"{label} is not yet in force on {on}"
    if grant.expires_on is not None and on > grant.expires_on:
        return f"{label} expired on {grant.expires_on}"
    ended = records.ended_on.get(grant.grant_uuid)
    if ended is not None and ended <= on:
        return f"{label} was ended on {ended}"
    member = records.members.get(grant.member_uuid)
    if member is None:
        return f"{label} is held by {grant.member_uuid}, which is not a member"
    if member.status == LEFT_STATUS and member.left_on is not None and member.left_on <= on:
        return f"{label} is held by member:{member.slug}, who left on {member.left_on}"
    return None


def _delegation_problems(grant: Grant, issuer: Grant) -> list[str]:
    """A member gives only what they hold: every allowed capability, within its reach, and the right to give it."""
    problems = []
    for position, statement in enumerate(grant.statements, start=1):
        if statement.effect != "allow":
            continue
        beyond = [capability for capability in statement.capabilities if not holds_within(issuer, capability, statement.within)]
        where = f"grant:{grant.slug} statement {position}"
        if beyond:
            problems.append(f"{where} gives {', '.join(beyond)} beyond what grant:{issuer.slug} holds there")
        elif not holds_within(issuer, GRANT_CAPABILITY, statement.within):
            problems.append(f"{where} gives capabilities where grant:{issuer.slug} holds no {GRANT_CAPABILITY}")
    return problems


def _issuance_problems(grant: Grant, relied_on: datetime.date, records: GrantRecords, visited: set[str]) -> list[str]:
    """The links from this grant to its root, each valid when it signed the next and on the day the chain is relied on."""
    if grant.grant_uuid in visited:
        return [f"grant:{grant.slug} is on a cycle of grants"]
    visited.add(grant.grant_uuid)
    issued = grant.mark
    if issued is None:
        return []  # reported as a draft by validity_problem
    if grant.basis == BOOTSTRAP_BASIS:
        problems = []
        if issued.member_uuid != grant.member_uuid:
            problems.append(f"grant:{grant.slug} is a root, so its holder signs it")
        if issued.grant_uuid is not None:
            problems.append(f"grant:{grant.slug} is a root, so its mark names no grant")
        return problems
    if issued.member_uuid == grant.member_uuid:
        return [f"grant:{grant.slug} is signed by its own holder: nobody grants themselves a capability"]
    if issued.grant_uuid is None:
        return [f"grant:{grant.slug} names no grant behind its mark, so its chain reaches no root"]
    issuer = records.grants.get(issued.grant_uuid)
    if issuer is None:
        return [f"grant:{grant.slug} is signed under {issued.grant_uuid}, which is not a grant here"]
    if issuer.member_uuid != issued.member_uuid:
        return [f"grant:{grant.slug} is signed under grant:{issuer.slug}, which another member holds"]
    problems = [
        problem for day in dict.fromkeys((issued.ratified_on, relied_on)) if (problem := validity_problem(issuer, day, records)) is not None
    ]
    problems.extend(_delegation_problems(grant, issuer))
    return problems + _issuance_problems(issuer, relied_on, records, visited)


def chain_problems(mark: Mark, records: GrantRecords, declaring_module_slug: str | None = None) -> list[str]:
    """Everything wrong with the grant a mark names and the chain behind it (GRANT_CHAIN). `declaring_module_slug` is the selected
    standard module that declares the signed record's kind, None for a kind the kernel or the repository declares: a grant may
    then name the capability qualified by that module's slug."""
    if mark.grant_uuid is None:
        return []
    grant = records.grants.get(mark.grant_uuid)
    if grant is None:
        return [f"grant {mark.grant_uuid} is not a grant in the location that holds members and grants"]
    problems = []
    if grant.member_uuid != mark.member_uuid:
        problems.append(f"grant:{grant.slug} is held by another member")
    validity = validity_problem(grant, mark.ratified_on, records)
    if validity is not None:
        problems.append(validity)
    if mark.covered_as is None:
        problems.append("a mark naming a grant records what it was covered as (covered_as)")
    else:
        outcome = decide(grant, capability_names(mark.capability, declaring_module_slug), mark.covered_as)
        if outcome is Outcome.DENIED:
            problems.append(f"grant:{grant.slug} denies {mark.capability} for this record")
        elif outcome is Outcome.NOT_ALLOWED:
            problems.append(f"grant:{grant.slug} does not allow {mark.capability} for this record")
    return problems + _issuance_problems(grant, mark.ratified_on, records, set())


def grant_problems(grant: Grant, records: GrantRecords) -> list[str]:
    """A signed grant's own chain: its holder is a member, and the links above it hold (GRANT_CHAIN)."""
    problems = [] if grant.member_uuid in records.members else [f"grant:{grant.slug} is held by {grant.member_uuid}, which is not a member"]
    if grant.mark is None:
        return problems
    return problems + _issuance_problems(grant, grant.mark.ratified_on, records, set())


def root_problems(records: GrantRecords) -> list[tuple[str, str]]:
    """One root is in force per authority domain (GRANT_ROOT): each extra root's path, with the problem."""
    roots = sorted(
        (grant.path, grant.slug)
        for grant in records.grants.values()
        if grant.basis == BOOTSTRAP_BASIS and grant.mark is not None and grant.grant_uuid not in records.ended_on
    )
    names = ", ".join(f"grant:{slug}" for _, slug in roots)
    return [(path, f"more than one root grant is in force ({names}); a later root supersedes the earlier") for path, _ in roots[1:]]
