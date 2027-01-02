"""What a request must have covered by signed statements, and by whom (`guideline:members-and-grants` § Signed Statements).

Pure. Each requirement names a changed path and the members any one of whom may sign for it:
- a document whose `ratified` mark is new, changed or removed, or whose content changes under a mark: the member the mark
  names after the request, and, as a requirement of its own, the member it named before when that differs or it is removed;
- a document whose field naming a member as the one who did or supplied something (declared `attested_by_named_member`,
  such as `written_by` in its member form) is new, changed or removed: the member it names after the request, and, as a
  requirement of its own, the member it named before when that differs or the field is removed;
- a changed member document, its keys added or retired among it: that member; a new member document, or one whose every key
  is replaced (re-founding lost keys): the root. A member document is retired, never removed;
- the files that decide how documents are read and checked (the review and lint configuration, wherever they sit, the
  kinds' declaration, `.gitattributes`, and the selection of standard modules and its lock, at the root or in a project,
  which decide the kinds in force): the root.
"""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

from convergence_engine_kernel.document_kinds import MEMBER_KIND, DocumentKind, DocumentLocator
from convergence_engine_kernel.grants.documents import fields_of
from convergence_engine_kernel.modules.selection import LOCK_FILE, SELECTION_FILE

ReadBytes = Callable[[str], bytes | None]
UNNAMED_SIGNER = "(a mark naming no member)"
NAMED_MEMBER_KEY = "member_uuid"
GOVERNING_FILE_NAMES = (".engine-lint.yaml", ".engine-review.yaml", ".gitattributes", "document-kinds.yaml", SELECTION_FILE, LOCK_FILE)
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
    """The member a document's `ratified` mark names; None when it carries none; UNNAMED_SIGNER when it names nobody."""
    mark = _fields(data).get("ratified")
    if mark is None:
        return None
    member = mark.get("member_uuid") if isinstance(mark, Mapping) else None
    return member if isinstance(member, str) else UNNAMED_SIGNER


def public_keys(raw: Any) -> tuple[str, ...]:
    """The well-formed public keys of a member document's `signing_keys`, each as `type base64` without its comment."""
    if not isinstance(raw, list):
        return ()
    keys = []
    for entry in raw:
        parts = entry.split() if isinstance(entry, str) and "\n" not in entry else []
        if len(parts) >= 2 and parts[0] in PUBLIC_KEY_TYPES and parts[1].replace("+", "").replace("/", "").rstrip("=").isalnum():
            keys.append(f"{parts[0]} {parts[1]}")
    return tuple(keys)


def signing_key_problems(raw: Any) -> list[str]:
    """What is wrong with a member document's `signing_keys` (MEMBER_KEYS)."""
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


def named_member(value: Any) -> str | None:
    """The member an attested field names: a uuid field's value, or a structure's `member_uuid`; None when it names none
    (absent, or a form naming no member, such as `written_by`'s agent form); UNNAMED_SIGNER when malformed."""
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, Mapping):
        member = value.get(NAMED_MEMBER_KEY)
        return None if member is None else member if isinstance(member, str) else UNNAMED_SIGNER
    return UNNAMED_SIGNER


def _attested_requirements(path: str, kind: DocumentKind, old: bytes | None, new: bytes | None) -> list[Requirement]:
    before, after = _fields(old), _fields(new)
    needed = []
    for field in kind.attested_fields:
        old_value, new_value = before.get(field.name), after.get(field.name)
        if old_value == new_value:
            continue
        signers = [member for member in dict.fromkeys((named_member(new_value), named_member(old_value))) if member is not None]
        needed += [Requirement(path, frozenset({member}), f"its {field.name}, which names the member as acting") for member in signers]
    return needed


def _member_requirements(path: str, old: bytes | None, new: bytes | None, roots: frozenset[str]) -> list[Requirement | Refusal]:
    if new is None:
        return [Refusal(path, "a member document is retired (member_status: left), never removed")]
    if old is None:
        return [Requirement(path, roots, "a new member document, which the root signs")]
    before, after = _fields(old), _fields(new)
    member = before.get("member_uuid")
    if not isinstance(member, str) or after.get("member_uuid") != member:
        return [Refusal(path, "a member document keeps its member_uuid")]
    kept = set(public_keys(before.get("signing_keys"))) & set(public_keys(after.get("signing_keys")))
    if not kept and public_keys(after.get("signing_keys")) != public_keys(before.get("signing_keys")):
        return [Requirement(path, frozenset({member}) | roots, "every key replaced, which the member or the root signs")]
    return [Requirement(path, frozenset({member}), "a change to the member's own document, keys included")]


def is_governing_file(path: str) -> bool:
    return PurePosixPath(path).name in GOVERNING_FILE_NAMES


def requirements(
    paths: Iterable[str], before: ReadBytes, after: ReadBytes, kinds: DocumentLocator, roots: frozenset[str]
) -> tuple[list[Requirement], list[Refusal]]:
    """Every statement the changed `paths` need, and every change no statement can make acceptable."""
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
        elif located is not None:
            if located.kind.signed_by is not None:
                needed += _mark_requirements(path, old, new)
            needed += _attested_requirements(path, located.kind, old, new)
        elif is_governing_file(path):
            needed.append(Requirement(path, roots, "a file that decides how documents are read or checked, which the root signs"))
    return needed, refused
