"""A blind-reading guardrail's readers: the whole reviewed diff in one task file, which each reader, a subagent of the
session, is given and nothing else."""

PROMPT = "Explain this diff per your instructions. It follows in full; nothing else about the change is given to you.\n\n"


def reader_task(diff: str) -> str:
    return PROMPT + diff
