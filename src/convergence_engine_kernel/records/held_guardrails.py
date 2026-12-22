"""The guardrails a repository holds in its own `guardrails/`, by slug: what a waiver's `guardrail:{slug}` resolves to."""

from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter, yaml_quoted
from convergence_engine_kernel.record_kinds import kernel_kinds

GUARDRAIL_KIND = "guardrail"
GUARDRAILS_DIRECTORY = str(PurePosixPath(kernel_kinds()[GUARDRAIL_KIND].homes[-1]).parent)


@dataclass(frozen=True)
class HeldGuardrail:
    guardrail_uuid: str
    title: str

    def reference_object(self) -> str:
        """The guardrail as a one-line reference object."""
        return f"{{record_kind: {GUARDRAIL_KIND}, record_uuid: {self.guardrail_uuid}, record_title: {yaml_quoted(self.title)}}}"


def held_guardrails(root: Path) -> dict[str, HeldGuardrail]:
    """Each guardrail record in the repository's `guardrails/`, by its slug; a file that is not one is skipped (lint reports it)."""
    found: dict[str, HeldGuardrail] = {}
    directory = root / GUARDRAILS_DIRECTORY
    for path in sorted(directory.glob("*.md")) if directory.is_dir() else []:
        front_matter = split_front_matter(path.read_text(encoding="utf-8")).front_matter_text
        fields = parse_front_matter(front_matter).fields if front_matter is not None else None
        if fields is None:
            continue
        slug, guardrail_uuid, title = fields.get("guardrail_slug"), fields.get("guardrail_uuid"), fields.get("title")
        if isinstance(slug, str) and isinstance(guardrail_uuid, str) and isinstance(title, str):
            found[slug] = HeldGuardrail(guardrail_uuid, title)
    return found
