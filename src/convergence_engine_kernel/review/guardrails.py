"""The guardrails a repository can select: the kernel's own, and the repository's own in its `guardrails/`."""

from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.document_kinds import kernel_kinds
from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.markdown import text_after_title
from convergence_engine_kernel.modules.loading import LoadedModules, load_selected_modules

GUARDRAILS_DIRECTORY = str(PurePosixPath(kernel_kinds()["guardrail"].homes[-1]).parent)
INDEX_FILE = "registry.md"


@dataclass(frozen=True)
class Guardrail:
    slug: str
    title: str
    review_pass: str
    body: str  # everything after the H1: its question, checklist, findings and any further sections
    source: str  # "kernel", "repository", or "module:{module_slug}"
    unsigned_changes_only: bool = False  # gates only unsigned Changes; beside a signed one only during a signing trial, never blocking
    guardrail_uuid: str | None = None  # what its reviewers' agent definitions cite in applies_guardrail


def parse_guardrail(path_label: str, text: str, source: str) -> Guardrail:
    split = split_front_matter(text)
    fields = parse_front_matter(split.front_matter_text).fields if split.front_matter_text is not None else None
    if fields is None or not all(isinstance(fields.get(name), str) for name in ("guardrail_slug", "title", "review_pass")):
        raise MalformedDocument(f"{path_label} is not a guardrail document (run engine-lint)")
    return Guardrail(
        fields["guardrail_slug"],
        fields["title"],
        fields["review_pass"],
        text_after_title(split.body),
        source,
        fields.get("unsigned_changes_only") is True,
        fields["guardrail_uuid"] if isinstance(fields.get("guardrail_uuid"), str) else None,
    )


def guardrails_in(directory: Path, source: str) -> list[Guardrail]:
    if not directory.is_dir():
        return []
    return [
        parse_guardrail(str(path), path.read_text(encoding="utf-8"), source)
        for path in sorted(directory.glob("*.md"))
        if path.name != INDEX_FILE
    ]


def module_guardrails(modules: LoadedModules) -> list[Guardrail]:
    """The guardrails each selected standard module provides, read from the cache."""
    return [
        parse_guardrail(
            f"{module.manifest.module_slug}/{relative}",
            module.file(relative).read_text(encoding="utf-8"),
            f"module:{module.manifest.module_slug}",
        )
        for module in modules.modules
        for relative in module.manifest.guardrails
    ]


def merge_guardrails(kernel: list[Guardrail], *others: list[Guardrail]) -> dict[str, Guardrail]:
    """One guardrail per slug; a later source never silently replaces an earlier one."""
    merged = {guardrail.slug: guardrail for guardrail in kernel}
    for guardrail in (guardrail for other in others for guardrail in other):
        if guardrail.slug in merged:
            raise MalformedDocument(
                f"guardrail:{guardrail.slug} is defined by both {merged[guardrail.slug].source} and {guardrail.source}; rename one"
            )
        merged[guardrail.slug] = guardrail
    return merged


def available_guardrails(root: Path, kernel_root: Path) -> dict[str, Guardrail]:
    """The kernel's guardrails and, unless `root` is the kernel itself, the selected standard modules' and the repository's own."""
    kernel = guardrails_in(kernel_root / GUARDRAILS_DIRECTORY, "kernel")
    if root.resolve() == kernel_root.resolve():
        return {guardrail.slug: guardrail for guardrail in kernel}
    return merge_guardrails(
        kernel, module_guardrails(load_selected_modules(root)), guardrails_in(root / GUARDRAILS_DIRECTORY, "repository")
    )
