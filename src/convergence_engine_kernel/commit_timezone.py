"""The zone commits are dated in: the group's `other.commit_timezone`, UTC by default (`guideline:changes-and-commits` §
Commit Dates).

Pure: reading an identity's moment and offset, the offset a zone has at a moment, and the refusal for a commit whose
author or committer offset is not it. Effects: the zone for a repository (an official repository always UTC, a
workspace its group's setting), and the identities git will write on the commit being made.
"""

import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from convergence_engine_kernel.errors import InvalidArgument, MalformedDocument
from convergence_engine_kernel.friction_notices import friction_disclosure_notice
from convergence_engine_kernel.group_configuration.options import GROUP_CONFIGURATION_FILE

COMMIT_TIMEZONE_KEY = "other.commit_timezone"
DEFAULT_COMMIT_TIMEZONE = "UTC"
_IDENT_DATE = re.compile(r" (?P<seconds>-?\d+) (?P<offset>[+-]\d{4})$")
ROLES = ("author", "committer")


def ident_date(ident: str) -> tuple[int, str]:
    """The moment, in seconds since the epoch, and the `+HHMM` offset an identity line ends with, as `git var` prints it."""
    match = _IDENT_DATE.search(ident.strip())
    if match is None:
        raise MalformedDocument(f"`{ident.strip()}` does not end with a git date and offset")
    return int(match["seconds"]), match["offset"]


def zone_offset(zone: str, seconds: int) -> str:
    """The `+HHMM` offset `zone` has at the moment, daylight saving included."""
    try:
        delta = datetime.fromtimestamp(seconds, UTC).astimezone(ZoneInfo(zone)).utcoffset()
    except ZoneInfoNotFoundError as error:
        raise InvalidArgument(f"{COMMIT_TIMEZONE_KEY} names `{zone}`, which is no IANA time zone") from error
    minutes = int(delta.total_seconds() // 60) if delta is not None else 0
    sign = "-" if minutes < 0 else "+"
    return f"{sign}{abs(minutes) // 60:02d}{abs(minutes) % 60:02d}"


def offset_mismatches(identities: dict[str, str], zone: str) -> list[str]:
    """Each role (`author`, `committer`) whose identity's offset is not the one `zone` has at its moment, described."""
    mismatches = []
    for role in ROLES:
        seconds, offset = ident_date(identities[role])
        expected = zone_offset(zone, seconds)
        if offset != expected:
            mismatches.append(f"the {role} date carries {offset}, where {zone} is {expected}")
    return mismatches


def refusal(mismatches: list[str], zone: str) -> str:
    """Why the commit is refused, how to make it again, and the friction-disclosure notice."""
    notice = friction_disclosure_notice(
        f"A commit dated in another zone than {zone} is refused",
        COMMIT_TIMEZONE_KEY,
        GROUP_CONFIGURATION_FILE,
        "commit dates carry each committer's own offset, which tells where they are and leaves one history read in several zones",
    )
    return (
        f"commits here are dated in {zone}: {'; '.join(mismatches)}. Commit with the zone set, `TZ={zone} git commit …`; "
        f"an amended commit keeps its author date, so add `--reset-author`, and a rebase takes `TZ={zone} git rebase "
        f"--reset-author-date …`. {notice}"
    )


def commit_timezone_for(root: Path) -> str:
    """The zone commits here are dated in: UTC in an official repository, whose history no one group's zone governs; in a
    workspace, its group's `other.commit_timezone`."""
    from convergence_engine_kernel.group_configuration.reading import is_workspace_repository, read_group_settings

    if not is_workspace_repository(root):
        return DEFAULT_COMMIT_TIMEZONE
    return str(read_group_settings(root).configuration.setting(COMMIT_TIMEZONE_KEY).value)


def pending_commit_identities(root: Path) -> dict[str, str]:
    """The author and committer identities git will write on the commit being made, read in a hook: `git var` gives the
    dates and offsets the commit takes, an amended commit's kept author date included."""
    identities = {}
    for role in ROLES:
        completed = subprocess.run(
            ["git", "var", f"GIT_{role.upper()}_IDENT"], cwd=root, capture_output=True, text=True, check=False, timeout=60
        )
        if completed.returncode != 0:
            raise InvalidArgument(f"git var GIT_{role.upper()}_IDENT failed: {completed.stderr.strip() or 'no message'}")
        identities[role] = completed.stdout
    return identities
