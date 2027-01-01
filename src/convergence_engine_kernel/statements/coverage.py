"""What a request must have covered by signed statements, and by whom (`guideline:members-and-grants` § Signed Statements).

Pure. Each requirement names a changed path and the members any one of whom may sign for it:
- a record whose `ratified` mark is new, changed or removed, or whose content changes under a mark: the member the mark
  names after the request, and, as a requirement of its own, the member it named before when that differs or it is removed;
- a changed member record, its keys added or retired among it: that member; a new member record, or one whose every key
  is replaced (re-founding lost keys): the root. A member record is retired, never removed;
- the files that decide how records are read and checked (the governing configuration files, by their directory, wherever they
  sit; the kinds' declaration, `.gitattributes`, and the selection of standard modules and its lock, at the root or in a
  project, which decide the kinds in force): the root, or for a configuration file a member the root delegated it to with a
  grant holding `change-governing-configuration` (`guideline:configuration` § Permissions).
"""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

from convergence_engine_kernel.configuration.resolution import CONFIGURATION_DIRECTORY
from convergence_engine_kernel.grants.records import fields_of
from convergence_engine_kernel.modules.selection import LOCK_FILE, SELECTION_FILE
from convergence_engine_kernel.record_kinds import MEMBER_KIND, RecordLocator

ReadBytes = Callable[[str], bytes | None]
UNNAMED_SIGNER = "(a mark naming no member)"
# `.engine-lint.yaml` and `.engine-review.yaml` are the configuration files before `.engine-configuration/`; removing one is governed too.
GOVERNING_FILE_NAMES = (".engine-lint.yaml", ".engine-review.yaml", ".gitattributes", "record-kinds.yaml", SELECTION_FILE, LOCK_FILE)
# The configuration files the root, or a member it delegated to, must sign: every engine-managed file but the harness's model
# names, the group-managed files that set rules for a change, measure the group or change how the engines' tools work
# (the group's own choice of a key the engines set), and every preset.
GOVERNING_ENGINE_MANAGED_EXCEPT = frozenset({"harness.yaml"})
GOVERNING_GROUP_MANAGED = frozenset({"review.yaml", "repository.yaml", "measurement.yaml", "lint.yaml", "stop-guard.yaml"})
PUBLIC_KEY_TYPES = (
    "ssh-ed25519",
    "sk-ssh-ed25519@openssh.com",
    "ecdsa-sha2-nistp256",
    "sk-ecdsa-sha2-nistp256@openssh.com",
)


@dataclass(frozen=True)
class Requirement:
    path: str
    acceptable: frozenset[str]  # any one of these members' statements satisfies it; empty when nobody can
    reason: str  # what needs the statement, for the gate's message


@dataclass(frozen=True)
class Refusal:
    path: str
    reason: str


def _fields(data: bytes | None) -> Mapping[str, Any]:
    return (fields_of(data.decode("utf-8", errors="replace")) or {}) if data is not None else {}


def mark_member(data: bytes | None) -> str | None:
    """The member a record's `ratified` mark names; None when it carries none; UNNAMED_SIGNER when it names nobody."""
    mark = _fields(data).get("ratified")
    if mark is None:
        return None
    member = mark.get("member_uuid") if isinstance(mark, Mapping) else None
    return member if isinstance(member, str) else UNNAMED_SIGNER


def public_keys(raw: Any) -> tuple[str, ...]:
    """The well-formed public keys of a member record's `signing_keys`, each as `type base64` without its comment."""
    if not isinstance(raw, list):
        return ()
    keys = []
    for entry in raw:
        parts = entry.split() if isinstance(entry, str) and "\n" not in entry else []
        if len(parts) >= 2 and parts[0] in PUBLIC_KEY_TYPES and parts[1].replace("+", "").replace("/", "").rstrip("=").isalnum():
            keys.append(f"{parts[0]} {parts[1]}")
    return tuple(keys)


def signing_key_problems(raw: Any) -> list[str]:
    """What is wrong with a member record's `signing_keys` (MEMBER_KEYS)."""
    if not isinstance(raw, list) or not raw:
        return ["signing_keys lists the member's public SSH keys, a backup among them"]
    if len(public_keys(raw)) != len(raw):
        return [f"signing_keys holds only public keys of the types {', '.join(PUBLIC_KEY_TYPES)}, one per line"]
    return []


def _mark_requirements(path: str, old: bytes | None, new: bytes | None) -> list[Requirement]:
    before, after = mark_member(old), mark_member(new)
    if before is None and after is None:
        return []
    signers = [member for member in dict.fromkeys((after, before)) if member is not None]
    return [Requirement(path, frozenset({member}), "its mark") for member in signers]


def _member_requirements(path: str, old: bytes | None, new: bytes | None, roots: frozenset[str]) -> list[Requirement | Refusal]:
    if new is None:
        return [Refusal(path, "a member record is retired (member_status: left), never removed")]
    if old is None:
        return [Requirement(path, roots, "a new member record, which the root signs")]
    before, after = _fields(old), _fields(new)
    member = before.get("member_uuid")
    if not isinstance(member, str) or after.get("member_uuid") != member:
        return [Refusal(path, "a member record keeps its member_uuid")]
    kept = set(public_keys(before.get("signing_keys"))) & set(public_keys(after.get("signing_keys")))
    if not kept and public_keys(after.get("signing_keys")) != public_keys(before.get("signing_keys")):
        return [Requirement(path, frozenset({member}) | roots, "every key replaced, which the member or the root signs")]
    return [Requirement(path, frozenset({member}), "a change to the member's own record, keys included")]


def is_governing_configuration_file(path: str) -> bool:
    """A configuration file whose change needs the root's statement, matched by its directory, wherever it sits."""
    parts = PurePosixPath(path).parts
    if CONFIGURATION_DIRECTORY not in parts:
        return False
    inside = parts[parts.index(CONFIGURATION_DIRECTORY) + 1 :]
    if len(inside) == 2 and inside[0] == "engine-managed":
        return inside[1] not in GOVERNING_ENGINE_MANAGED_EXCEPT
    if len(inside) == 2 and inside[0] == "group-managed":
        return inside[1] in GOVERNING_GROUP_MANAGED
    return len(inside) >= 2 and inside[0] == "presets"


def is_governing_file(path: str) -> bool:
    return PurePosixPath(path).name in GOVERNING_FILE_NAMES or is_governing_configuration_file(path)


def requirements(
    paths: Iterable[str],
    before: ReadBytes,
    after: ReadBytes,
    kinds: RecordLocator,
    roots: frozenset[str],
    settings_delegates: frozenset[str] = frozenset(),
) -> tuple[list[Requirement], list[Refusal]]:
    """Every statement the changed `paths` need, and every change no statement can make acceptable. `settings_delegates`
    are the members the root delegated governing configuration files to."""
    needed: list[Requirement] = []
    refused: list[Refusal] = []
    for path in paths:
        old, new = before(path), after(path)
        if old == new:
            continue
        located = kinds.locate(PurePosixPath(path))
        if located is not None and located.kind.name == MEMBER_KIND:
            for item in _member_requirements(path, old, new, roots):
                if isinstance(item, Requirement):
                    needed.append(item)
                else:
                    refused.append(item)
        elif located is not None and located.kind.signed_by is not None:
            needed += _mark_requirements(path, old, new)
        elif is_governing_configuration_file(path):
            needed.append(
                Requirement(path, roots | settings_delegates, "a governing configuration file, which the root or its delegate signs")
            )
        elif is_governing_file(path):
            needed.append(Requirement(path, roots, "a file that decides how records are read or checked, which the root signs"))
    return needed, refused
