"""Release tags and whether a repository is before its first release (`guideline:versioning` § Release Tags;
`decision:2026-12-31-a-release-tag-is-the-released-slug-and-its-version`). A release tag is
`{released_slug}-v{MAJOR.MINOR.PATCH}`, whose semantic version is the part after the `v`; a repository holding none is
before its first release
(`decision:2026-12-31-until-a-repositorys-first-release-tag-the-document-tools-carry-out-the-foundation-work-allowance`).
Effect: `before_first_release` reads the repository's tags with git.
"""

import re
import subprocess
from pathlib import Path

RELEASE_TAG_PATTERN = re.compile(
    r"^(?P<released_slug>[a-z0-9]+(?:-[a-z0-9]+)*)-v(?P<version>(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*))$"
)


def displayed_version(version: str) -> str:
    """How a release version is shown to a reader: `v` and the semantic version (`guideline:versioning` § Release Tags, 7)."""
    return f"v{version}"


def before_first_release(root: Path) -> bool:
    """Whether the repository at `root` holds no release tag. False, failing closed, when git cannot list its tags."""
    try:
        completed = subprocess.run(["git", "tag", "--list"], cwd=root, capture_output=True, text=True, check=False, timeout=60)
    except OSError:
        return False
    return completed.returncode == 0 and not any(RELEASE_TAG_PATTERN.match(tag) for tag in completed.stdout.split())
