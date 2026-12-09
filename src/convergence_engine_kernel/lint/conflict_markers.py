"""Leftover git conflict markers in a file: a merge left unresolved. Pure."""

from convergence_engine_kernel.lint.findings import Finding

CONFLICT_MARKER_CHECK = "CONFLICT_MARKER"
_OPENING = "<<<<<<< "
_CLOSING = ">>>>>>> "
_SEPARATOR = "======="
_FENCES = ("```", "~~~")


def conflict_marker_lines(text: str) -> list[int]:
    """The 1-based number of each line that is a conflict marker: one starting `<<<<<<< ` or `>>>>>>> ` anywhere, or
    `=======` alone on its line outside a fenced code block."""
    found = []
    fence: str | None = None
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        opener = next((marker for marker in _FENCES if stripped.startswith(marker)), None)
        if opener is not None:
            fence = None if fence == opener else fence or opener
            continue
        if line.startswith((_OPENING, _CLOSING)) or (fence is None and line.rstrip("\r") == _SEPARATOR):
            found.append(number)
    return found


def check_conflict_markers(path: str, text: str) -> list[Finding]:
    return [
        Finding(CONFLICT_MARKER_CHECK, path, f"line {number} is a git conflict marker: resolve the merge and remove it")
        for number in conflict_marker_lines(text)
    ]
