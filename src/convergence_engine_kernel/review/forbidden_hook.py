"""`engine-review check-forbidden-strings`, run by the pre-commit and pre-push hooks: no model, only the lines a commit or a
push adds, against the forbidden strings the review battery holds in force. A match is reported by the string's number and
location, never its text."""

import re
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.review.battery import base_disclosure_settings, forbidden_strings_in_force, read_review_config
from convergence_engine_kernel.review.config import CommittedDisclosureSettings, ForbiddenString
from convergence_engine_kernel.review.diff import FileChange, parse_diff
from convergence_engine_kernel.review.forbidden import ForbiddenStringMatch, forbidden_string_matches
from convergence_engine_kernel.review.git import git, object_exists

_NO_OBJECT = re.compile(r"^0+$")  # git's object name for a ref that does not exist on one side of a push
_DIFF_OPTIONS = ("-U0", "--no-color", "--no-ext-diff", "--find-renames")


@dataclass(frozen=True)
class PushedRef:
    """One line git gives the pre-push hook on standard input."""

    local_object: str
    remote_object: str

    @property
    def is_deletion(self) -> bool:
        return bool(_NO_OBJECT.match(self.local_object))


@dataclass(frozen=True)
class AddedForbiddenString:
    match: ForbiddenStringMatch
    commit: str | None  # the pushed commit that adds it; None for the staged changes


@dataclass(frozen=True)
class ForbiddenStringCheck:
    strings_in_force: int
    found: tuple[AddedForbiddenString, ...]


def _held_here(root: Path, git_object: str) -> bool:
    """Whether `git_object` names a commit this repository holds; git's all-zero name never does."""
    return not _NO_OBJECT.match(git_object) and object_exists(root, f"{git_object}^{{commit}}")


def pushed_refs(standard_input: str) -> tuple[PushedRef, ...]:
    """`<local ref> <local object> <remote ref> <remote object>` per line (githooks(5), pre-push)."""
    refs: list[PushedRef] = []
    for line in standard_input.splitlines():
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 4:
            raise InvalidArgument("pre-push input lines are `<local ref> <local object> <remote ref> <remote object>`")
        refs.append(PushedRef(fields[1], fields[3]))
    return tuple(refs)


def staged_changes(root: Path) -> tuple[FileChange, ...]:
    return parse_diff(git(root, "diff", "--cached", *_DIFF_OPTIONS))


def commit_changes(root: Path, commit: str) -> tuple[FileChange, ...]:
    """What `commit` adds to its first parent, or to the empty tree for a root commit."""
    parent = f"{commit}^1" if object_exists(root, f"{commit}^1^{{commit}}") else git(root, "hash-object", "-t", "tree", "/dev/null").strip()
    return parse_diff(git(root, "diff", *_DIFF_OPTIONS, parent, commit))


def pushed_commits(root: Path, ref: PushedRef) -> tuple[str, ...]:
    """The commits the push publishes: those of the local object that no remote-tracking ref and the remote's own object hold."""
    if ref.is_deletion:
        return ()
    known_remote = [ref.remote_object] if _held_here(root, ref.remote_object) else []
    return tuple(git(root, "rev-list", "--reverse", ref.local_object, "--not", "--remotes", *known_remote).split())


def strings_in_force_at(root: Path, base: str | None) -> tuple[ForbiddenString, ...]:
    """The battery's strings: those `base` commits, then the working tree's configuration's and the local files'."""
    committed = base_disclosure_settings(root, base) if base is not None else CommittedDisclosureSettings(None, ())
    return forbidden_strings_in_force(committed, read_review_config(root))


def check_staged(root: Path) -> ForbiddenStringCheck:
    """The pre-commit hook's check: the staged changes, against the strings HEAD commits plus the working tree's and local ones."""
    head = "HEAD" if object_exists(root, "HEAD^{commit}") else None
    strings = strings_in_force_at(root, head)
    found = tuple(
        AddedForbiddenString(match, None) for match in forbidden_string_matches(staged_changes(root), strings, only_added_paths=True)
    )
    return ForbiddenStringCheck(len(strings), found)


def check_pushed(root: Path, standard_input: str) -> ForbiddenStringCheck:
    """The pre-push hook's check: every pushed commit, each against its first parent, so a string a later commit removes is still
    refused; the strings are those each ref's remote object commits plus the working tree's and local ones."""
    refs = pushed_refs(standard_input)
    bases = dict.fromkeys(ref.remote_object if _held_here(root, ref.remote_object) else None for ref in refs)
    strings = tuple(dict.fromkeys(string for base in bases or (None,) for string in strings_in_force_at(root, base)))
    commits = dict.fromkeys(commit for ref in refs for commit in pushed_commits(root, ref))
    found = tuple(
        AddedForbiddenString(match, commit)
        for commit in commits
        for match in forbidden_string_matches(commit_changes(root, commit), strings, only_added_paths=True)
    )
    return ForbiddenStringCheck(len(strings), found)


def forbidden_string_report(check: ForbiddenStringCheck, what: str) -> list[str]:
    """The check's report: each match by number and location, never the string's text."""
    if not check.found:
        return [f"check-forbidden-strings: {check.strings_in_force} forbidden string(s) in force; none in {what}."]
    lines = [f"check-forbidden-strings: {check.strings_in_force} forbidden string(s) in force; {len(check.found)} match(es) in {what}:"]
    for added in check.found:
        match = added.match
        where = f"{match.path}:{match.line}" if match.line is not None else f"{match.path} (the path itself)"
        origin = "local file" if match.from_local_file else "committed configuration"
        commit = f" in commit {added.commit[:12]}" if added.commit is not None else ""
        lines.append(f"- string {match.string_number} ({origin}): {where}{commit}")
    lines.append(
        "Refused. The strings are numbered as listed in `.engine-review.yaml`, then the git-ignored `.engine-review.local.yaml` "
        "of the main checkout, then this worktree's; never repeat one's text."
    )
    return lines
