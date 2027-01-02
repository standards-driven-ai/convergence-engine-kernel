"""What a push sends, as the ranges `engine-lint commits` reads before it leaves (guideline:changes-and-commits § The Checks).

Pure. git gives the `pre-push` hook one line per ref it pushes: `<local ref> <local sha> <remote ref> <remote sha>`, the
remote sha all zeros for a new branch and the local sha all zeros for a deletion (githooks Documentation, Git project,
https://git-scm.com/docs/githooks, § pre-push, read 2026-12-16).
"""

from dataclasses import dataclass

from convergence_engine_kernel.change_trailers.commit_checks import CommitRange
from convergence_engine_kernel.errors import InvalidArgument

_BRANCH_PREFIXES = ("refs/remotes/origin/", "refs/heads/")


def _names_no_commit(object_name: str) -> bool:
    """The all-zeros object name git gives for a ref that does not exist, whatever the repository's hash length."""
    return set(object_name) == {"0"}


@dataclass(frozen=True)
class PushedRange:
    commit_range: CommitRange
    to_default_branch: bool  # a push straight to the default branch, where a Change must already be signed


def default_branch_name(default_ref: str) -> str:
    """The branch name a default-branch ref names: `refs/remotes/origin/main` and `refs/heads/main` both name `main`."""
    for prefix in _BRANCH_PREFIXES:
        if default_ref.startswith(prefix):
            return default_ref.removeprefix(prefix)
    return default_ref


def pushed_ranges(lines: list[str], default_ref: str) -> list[PushedRange]:
    """Each pushed ref's range. A push to the default branch is read from what the remote holds, as the check after a push
    is; any other branch from the default branch, as CI reads a pull request, since a Change already pushed on the branch
    is still open. A deletion sends nothing. InvalidArgument for a line that is not four fields."""
    default_remote_ref = "refs/heads/" + default_branch_name(default_ref)
    ranges = []
    for line in lines:
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 4:
            raise InvalidArgument(f"a pre-push line holds four fields, not `{line.strip()}`")
        _, local_sha, remote_ref, remote_sha = fields
        if _names_no_commit(local_sha):
            continue
        to_default = remote_ref == default_remote_ref
        base = remote_sha if to_default and not _names_no_commit(remote_sha) else default_ref
        ranges.append(PushedRange(CommitRange(base, local_sha, to_default), to_default))
    return ranges
