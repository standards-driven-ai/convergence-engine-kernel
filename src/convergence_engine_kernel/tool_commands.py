"""How a message names a kernel tool for a session to run, so the command works as written.

The kernel's tools are installed in the repository's uv environment, not on the shell's PATH, so a bare `engine-…`
fails with "command not found". Every message that tells a session to run one renders the command through `runnable`.
"""

TOOL_RUNNER = "uv run --frozen"  # how the Taskfiles and the stop guard's hook adapters run the tools


def runnable(tool_command: str) -> str:
    """`engine-lint .` as a command that runs from the repository root: `uv run --frozen engine-lint .`."""
    return f"{TOOL_RUNNER} {tool_command}"
