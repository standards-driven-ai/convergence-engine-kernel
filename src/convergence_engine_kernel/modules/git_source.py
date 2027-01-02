"""Reading a source repository with git, fetching only what is asked for: a standard module source, or an engine the catalog
reads by URL.

Effect: one class of interaction, git against one source. Each source gets its own partial clone in the cache. A
commit is fetched with its trees only (`--depth=1 --filter=blob:none`), so finding a standard module reads directory entries
and no file contents; reading a manifest fetches that one file, and archiving a standard module fetches only its files, in one
batch. A server that does not support filtering sends the commit's files whole, which is slower but still correct.

A source is asked over the network as few times as the work allows, however many standard modules it serves: its tags and
branches are listed once per run, the commits a step needs are fetched together, and their standard modules' files follow in
one more fetch.
"""

import hashlib
import os
import subprocess
from collections.abc import Iterable, Mapping
from pathlib import Path

from convergence_engine_kernel.errors import ModuleResolutionFailed, ModuleSourceUnavailable
from convergence_engine_kernel.modules.manifest import MANIFEST_FILE, release_version
from convergence_engine_kernel.modules.selection import COMMIT_PATTERN, is_allowed_url, is_rev

REPOSITORIES_DIRECTORY = "repositories"
_ENVIRONMENT = {"GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "", "SSH_ASKPASS": "", "LC_ALL": "C"}
# A cache clone is small and written only by this module: no background maintenance after each fetch.
_SETTINGS = ["-c", "maintenance.auto=false", "-c", "gc.auto=0"]


def _run_git(arguments: list[str], cwd: Path | None = None, stdin: bytes | None = None) -> bytes:
    environment = {**os.environ, **_ENVIRONMENT}
    try:
        completed = subprocess.run(["git", *_SETTINGS, *arguments], cwd=cwd, input=stdin, capture_output=True, check=False, env=environment)
    except FileNotFoundError as error:
        raise ModuleSourceUnavailable("git is not installed; standard modules are fetched with git") from error
    if completed.returncode != 0:
        detail = completed.stderr.decode("utf-8", errors="replace").strip().splitlines()
        raise ModuleSourceUnavailable(f"git {arguments[0]} failed: {detail[-1] if detail else 'no message'}")
    return completed.stdout


class GitSource:
    """One source repository, read through its own partial clone under `{cache}/repositories/`."""

    def __init__(self, cache_root: Path, url: str) -> None:
        if not is_allowed_url(url):
            raise ModuleSourceUnavailable(f"{url} is not an allowed source URL")
        self.url = url
        self.repository = cache_root / REPOSITORIES_DIRECTORY / hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
        self._refs: dict[str, str] | None = None
        self._listings: dict[str, tuple[str, ...]] = {}

    def _git(self, *arguments: str, stdin: bytes | None = None) -> bytes:
        if not (self.repository / ".git").is_dir():
            self.repository.mkdir(parents=True, exist_ok=True)
            _run_git(["init", "--quiet"], cwd=self.repository)
            _run_git(["remote", "add", "origin", self.url], cwd=self.repository)
        return _run_git(list(arguments), cwd=self.repository, stdin=stdin)

    def _remote_refs(self) -> dict[str, str]:
        """Every tag and branch at the source, with each annotated tag's commit under `{tag}^{}`, listed once per run."""
        if self._refs is None:
            listing = self._git("ls-remote", "--tags", "--heads", "origin").decode("utf-8")
            refs = {}
            for line in listing.splitlines():
                object_id, _, ref = line.partition("\t")
                refs[ref] = object_id
            self._refs = refs
        return self._refs

    def resolve_rev(self, rev: str) -> str:
        """The commit a tag or full commit names. A branch moves, so it is refused."""
        if not is_rev(rev):
            raise ModuleResolutionFailed(f"{rev} is not a tag or a full commit")
        if COMMIT_PATTERN.match(rev):
            return rev
        refs = self._remote_refs()
        peeled = refs.get(f"refs/tags/{rev}^{{}}") or refs.get(f"refs/tags/{rev}")
        if peeled:
            return peeled
        if f"refs/heads/{rev}" in refs:
            raise ModuleResolutionFailed(f"{rev} is a branch at {self.url}; a pin names a tag or a full commit, never a branch")
        raise ModuleResolutionFailed(f"no tag {rev} at {self.url}")

    def newest_release(self, module_slug: str) -> str | None:
        """The standard module's newest release tag (`{module_slug}-v{MAJOR.MINOR.PATCH}`) at the source."""
        tags = [ref.removeprefix("refs/tags/") for ref in self._remote_refs() if ref.startswith("refs/tags/") and not ref.endswith("^{}")]
        releases = [
            (tuple(int(part) for part in version.split(".")), tag) for tag in tags if (version := release_version(module_slug, tag))
        ]
        return max(releases)[1] if releases else None

    def fetch(self, commits: Iterable[str]) -> None:
        """The commits and their trees, those not here yet in one fetch."""
        wanted = sorted(set(commits))
        malformed = [commit for commit in wanted if not COMMIT_PATTERN.match(commit)]
        if malformed:
            raise ModuleResolutionFailed(f"{malformed[0]} is not a full commit")
        missing = [commit for commit in wanted if not self._has_tree(commit)]
        if not missing:
            return
        try:
            self._git("fetch", "--quiet", "--no-tags", "--depth=1", "--filter=blob:none", "origin", *missing)
        except ModuleSourceUnavailable as error:
            raise ModuleResolutionFailed(f"{', '.join(missing)} could not be fetched from {self.url} ({error})") from error
        for commit in missing:
            if self._git("rev-parse", "--verify", f"{commit}^{{commit}}").decode("utf-8").strip() != commit:
                raise ModuleResolutionFailed(f"{commit} at {self.url} is not a commit")

    def _has_tree(self, commit: str) -> bool:
        try:
            self._git("cat-file", "-e", f"{commit}^{{tree}}")
        except ModuleSourceUnavailable:
            return False
        return True

    def prefetch(self, directories: Mapping[str, Iterable[str]]) -> None:
        """Every file under these directories, by commit, that is not here yet, in one fetch."""
        specs = [f"{commit}:{path}" for commit, paths in directories.items() for path in paths]
        if not specs:
            return
        listing = self._git("rev-list", "--objects", "--missing=print", *specs).decode("utf-8")
        self._fetch_objects(sorted({line[1:] for line in listing.splitlines() if line.startswith("?")}))

    def prefetch_files(self, commit: str, paths: list[str]) -> None:
        """These files at the commit that are not here yet, in one fetch; their IDs come from directory entries."""
        if not paths:
            return
        entries = self._git("ls-tree", "-z", commit, "--", *paths).decode("utf-8").split("\0")
        wanted = {entry.split("\t", 1)[0].split()[2] for entry in entries if entry}
        listing = self._git("rev-list", "--objects", "--missing=print", f"{commit}^{{tree}}").decode("utf-8")
        self._fetch_objects([line[1:] for line in listing.splitlines() if line.startswith("?") and line[1:] in wanted])

    def _fetch_objects(self, object_ids: list[str]) -> None:
        if object_ids:
            fetch = ["-c", "fetch.negotiationAlgorithm=noop", "fetch", "--quiet", "--no-tags", "--no-write-fetch-head"]
            self._git(
                *fetch, "--recurse-submodules=no", "--filter=blob:none", "--stdin", "origin", stdin="\n".join(object_ids).encode() + b"\n"
            )

    def file_paths(self, commit: str) -> tuple[str, ...]:
        """Every file path at the commit, from directory entries alone."""
        return self._paths(commit)

    def _paths(self, commit: str) -> tuple[str, ...]:
        """Every file path at the commit, read from directory entries alone, once per run."""
        if commit not in self._listings:
            listing = self._git("ls-tree", "-r", "-z", "--name-only", commit).decode("utf-8")
            self._listings[commit] = tuple(sorted(path for path in listing.split("\0") if path))
        return self._listings[commit]

    def manifest_paths(self, commit: str) -> tuple[str, ...]:
        """Every `module.yaml` in a directory at the commit."""
        return self.named_paths(commit, MANIFEST_FILE)

    def named_paths(self, commit: str, file_name: str) -> tuple[str, ...]:
        """Every file of this name in a directory at the commit (`module.yaml`, `bundle.yaml`)."""
        return tuple(path for path in self._paths(commit) if path.endswith(f"/{file_name}"))

    def read(self, commit: str, path: str) -> bytes:
        return self._git("cat-file", "blob", f"{commit}:{path}")

    def tree(self, commit: str, path: str) -> str:
        return self._git("rev-parse", "--verify", "--quiet", f"{commit}:{path}").decode("utf-8").strip()

    def archive(self, commit: str, path: str) -> bytes:
        """The standard module directory at the commit as a tar stream, its paths relative to the directory."""
        return self._git("archive", "--format=tar", f"{commit}:{path}")
