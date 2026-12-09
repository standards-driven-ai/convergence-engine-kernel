"""Reading a source repository with git, fetching only what is asked for: a standard module source, or an engine the catalog
reads by URL.

Effect: one class of interaction, git against one source. Each source gets its own partial clone in the cache. A
commit is fetched with its trees only (`--depth=1 --filter=blob:none`), so finding a standard module reads directory entries
and no file contents; reading a manifest fetches that one file, and archiving a standard module fetches only its files, in one
batch. A server that does not support filtering sends the commit's files whole, which is slower but still correct.
"""

import hashlib
import os
import subprocess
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
        self._commits: dict[str, str] = {}
        self._listings: dict[str, tuple[str, ...]] = {}
        self._releases: dict[str, str | None] = {}

    def _git(self, *arguments: str, stdin: bytes | None = None) -> bytes:
        if not (self.repository / ".git").is_dir():
            self.repository.mkdir(parents=True, exist_ok=True)
            _run_git(["init", "--quiet"], cwd=self.repository)
            _run_git(["remote", "add", "origin", self.url], cwd=self.repository)
        return _run_git(list(arguments), cwd=self.repository, stdin=stdin)

    def resolve_rev(self, rev: str) -> str:
        """The commit a tag or full commit names, asked of the source once per run. A branch moves, so it is refused."""
        if rev not in self._commits:
            self._commits[rev] = self._resolve_rev(rev)
        return self._commits[rev]

    def _resolve_rev(self, rev: str) -> str:
        if not is_rev(rev):
            raise ModuleResolutionFailed(f"{rev} is not a tag or a full commit")
        if COMMIT_PATTERN.match(rev):
            return rev
        listing = self._git("ls-remote", "origin", f"refs/tags/{rev}", f"refs/tags/{rev}^{{}}", f"refs/heads/{rev}").decode("utf-8")
        refs = {}
        for line in listing.splitlines():
            object_id, _, ref = line.partition("\t")
            refs[ref] = object_id
        peeled = refs.get(f"refs/tags/{rev}^{{}}") or refs.get(f"refs/tags/{rev}")
        if peeled:
            return peeled
        if f"refs/heads/{rev}" in refs:
            raise ModuleResolutionFailed(f"{rev} is a branch at {self.url}; a pin names a tag or a full commit, never a branch")
        raise ModuleResolutionFailed(f"no tag {rev} at {self.url}")

    def newest_release(self, module_slug: str) -> str | None:
        """The standard module's newest release tag (`{module_slug}-{MAJOR.MINOR.PATCH}`) at the source, asked once per run."""
        if module_slug not in self._releases:
            listing = self._git("ls-remote", "--tags", "--refs", "origin", f"refs/tags/{module_slug}-*").decode("utf-8")
            tags = [line.partition("\t")[2].removeprefix("refs/tags/") for line in listing.splitlines()]
            releases = [
                (tuple(int(part) for part in version.split(".")), tag) for tag in tags if (version := release_version(module_slug, tag))
            ]
            self._releases[module_slug] = max(releases)[1] if releases else None
        return self._releases[module_slug]

    def fetch(self, commit: str) -> None:
        """The commit and its trees, unless already here."""
        if not COMMIT_PATTERN.match(commit):
            raise ModuleResolutionFailed(f"{commit} is not a full commit")
        try:
            self._git("cat-file", "-e", f"{commit}^{{tree}}")
            return
        except ModuleSourceUnavailable:
            pass
        try:
            self._git("fetch", "--quiet", "--no-tags", "--depth=1", "--filter=blob:none", "origin", commit)
        except ModuleSourceUnavailable as error:
            raise ModuleResolutionFailed(f"commit {commit} could not be fetched from {self.url} ({error})") from error
        if self._git("rev-parse", "--verify", f"{commit}^{{commit}}").decode("utf-8").strip() != commit:
            raise ModuleResolutionFailed(f"{commit} at {self.url} is not a commit")

    def prefetch(self, commit: str, paths: list[str]) -> None:
        """Every file under these directories at the commit that is not here yet, in one fetch."""
        if not paths:
            return
        listing = self._git("rev-list", "--objects", "--missing=print", *(f"{commit}:{path}" for path in paths)).decode("utf-8")
        self._fetch_objects([line[1:] for line in listing.splitlines() if line.startswith("?")])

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
