"""The review context: one short file every reviewer reads first, so no reviewer re-derives the change."""

import re
import shlex
from collections.abc import Mapping

from convergence_engine_kernel.review.forbidden import ForbiddenStringMatch
from convergence_engine_kernel.review.git import WORKING_TREE
from convergence_engine_kernel.review.selection import ChangedFile, ChangeSet, Selection
from convergence_engine_kernel.review.sign_off import sign_off_line
from convergence_engine_kernel.review.surfaces import path_surfaces

_FENCE = re.compile(r"^\s*(```|~~~)")
_HEADING = re.compile(r"^#{1,6} +(.+?)\s*$")
TOP_OF_FILE = "(top of file)"


def touched_headings(text: str | None, line_numbers: set[int]) -> list[str]:
    """The headings of the Markdown sections holding any of these lines, in file order."""
    if text is None or not line_numbers:
        return []
    found: list[str] = []
    current = TOP_OF_FILE
    in_fence = False
    for number, line in enumerate(text.splitlines(), start=1):
        if _FENCE.match(line):
            in_fence = not in_fence
        heading = None if in_fence else _HEADING.match(line)
        if heading:
            current = heading.group(1)
        if number in line_numbers and current not in found:
            found.append(current)
    return found


def changed_sections(changed: ChangedFile) -> list[str]:
    if not changed.path.endswith(".md"):
        return []
    after = touched_headings(changed.after_text, {line for line, _ in changed.change.added})
    before = touched_headings(changed.before_text, {line for line, _ in changed.change.removed})
    return after + [heading for heading in before if heading not in after]


def diff_command(change_set: ChangeSet) -> str:
    """The reviewed diff, run from the repository root; generated, version-bump-only and workspace-source files are left out."""
    head = "" if change_set.head == WORKING_TREE else f" {shlex.quote(change_set.head)}"
    excluded = "".join(f" {shlex.quote(f':(exclude){path}')}" for path in change_set.withheld_from_the_diff)
    return f"git diff {change_set.diff_start[:12]}{head} -- .{excluded}"


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def _forbidden_lines(matches: list[ForbiddenStringMatch], configured: int) -> list[str]:
    lines = [
        f"{configured} forbidden string(s) configured (`.engine-review.yaml` and the git-ignored `.engine-review.local.yaml`). "
        "Matches are listed by the string's number; never repeat a string's text in a finding.",
        "",
    ]
    if not matches:
        return [*lines, "No matches in the added lines or changed paths."]
    for match in matches:
        where = f"`{match.path}:{match.line}`" if match.line is not None else f"`{match.path}` (the path itself)"
        origin = "local file" if match.from_local_file else "committed configuration"
        lines.append(f"- String {match.string_number} ({origin}): {where}")
    return lines


def review_context(
    change_set: ChangeSet,
    surfaces: Mapping[str, tuple[str, ...]],
    selection: Selection,
    matches: list[ForbiddenStringMatch],
    forbidden_string_count: int,
    lint_lines: list[str],
    touched_lines: list[str] | None = None,
) -> str:
    head = "the files on disk" if change_set.head == WORKING_TREE else f"`{change_set.head}`"
    lines = [
        "# Review context",
        "",
        f"Base `{change_set.base}` (merge base `{change_set.start[:12]}`), head {head}"
        + (
            f", re-reviewed since `{change_set.since_reviewed_head[:12]}`: only what changed after it. "
            if change_set.since_reviewed_head
            else ". "
        )
        + "Written by `engine-review write-context`; read it before anything else, then only the hunks your checklist needs.",
        "",
        "## Diff",
        "",
        f"From the repository root: `{diff_command(change_set)}`; add a path after `--` for one file's hunks.",
        "",
        "## Changed files",
        "",
        "| File | Change | Lines | Surfaces | Changed sections |",
        "| --- | --- | --- | --- | --- |",
    ]
    for changed in change_set.files:
        change = changed.change
        status = f"renamed from `{change.old_path}`" if change.old_path else change.status
        lines.append(
            f"| `{_cell(changed.path)}` | {status} | +{len(change.added)}/-{len(change.removed)} "
            f"| {', '.join(path_surfaces(changed.path, surfaces)) or 'none'} | {_cell('; '.join(changed_sections(changed)) or '-')} |"
        )
    lines += ["", "## Generated files", "", "Changed, but generated (`generated_files`); the diff command leaves them out.", ""]
    lines += [f"- `{path}`" for path in change_set.generated] or ["None"]
    lines += [
        "",
        "## Workspace Sources",
        "",
        "Changed sources no reviewer reads: a source in a workspace, or one marked for a workspace. The diff command leaves them "
        "out; never open, read or quote them. Lint and the forbidden strings check them.",
        "",
    ]
    lines += [f"- `{changed.path}`" for changed in change_set.workspace_sources] or ["None"]
    lines += [
        "",
        "## Version Bump Only",
        "",
        "Changed only in a version line; the diff command leaves them out. Versioning checks them here.",
        "",
    ]
    lines += [f"- `{path}`" for path in change_set.version_bump_only] or ["None"]
    lines += ["", "## Guardrails", "", "| Guardrail | Review pass | Paths it covers |", "| --- | --- | --- |"]
    for slug, (guardrail, paths) in selection.selected.items():
        lines.append(f"| `guardrail:{slug}` | {guardrail.review_pass} | {len(paths)} |")
    lines += ["", f"Not applicable: {', '.join(selection.not_applicable) or 'none'}.", "", sign_off_line(change_set.sign_off) + ".", ""]
    if selection.held_by_sign_off:
        lines += [
            f"Of those, held because a member signs the Change, outside a signing trial: {', '.join(selection.held_by_sign_off)}.",
            "",
        ]
    if selection.not_blocking:
        lines += [
            "Run beside a member's signature during the signing trial; their findings are recorded and never block: "
            f"{', '.join(selection.not_blocking)}.",
            "",
        ]
    if touched_lines is not None:
        lines += ["## What the Change Touches", "", *touched_lines, ""]
    lines += ["## Forbidden Strings", "", *_forbidden_lines(matches, forbidden_string_count), ""]
    lines += ["## Lint", "", "Already reported by `engine-lint`; do not re-check these.", "", "```", *lint_lines, "```", ""]
    return "\n".join(lines)
