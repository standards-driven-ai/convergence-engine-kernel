"""Whether a repository is before its first release: it holds no release tag. Tags are for releases only
(`guideline:versioning` § Semver and Releases, 4), so any tag is one
(`decision:2026-12-31-until-a-repositorys-first-release-tag-the-document-tools-carry-out-the-foundation-work-allowance`).
Effect: reads the repository's tags with git.
"""

import subprocess
from pathlib import Path


def before_first_release(root: Path) -> bool:
    """Whether the repository at `root` holds no tag. False, failing closed, when git cannot list them."""
    try:
        completed = subprocess.run(["git", "tag", "--list"], cwd=root, capture_output=True, text=True, check=False, timeout=60)
    except OSError:
        return False
    return completed.returncode == 0 and not completed.stdout.strip()
