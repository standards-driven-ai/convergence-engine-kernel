"""The guardrails in force in a repository, by slug: what a waiver's `guardrail:{slug}` may name
(guideline:assumptions-objections-and-waivers § Waivers). They are the pinned kernel's, the selected standard modules' and
the repository's own, the same sources the review battery selects from (`review.guardrails.available_guardrails`). A slug
two sources hold names neither: as the battery refuses such a pair (`merge_guardrails`), a waiver naming it is refused as
ambiguous. A file that is not a guardrail document is skipped; lint reports it.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.document_kinds import kernel_kinds
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter, yaml_quoted
from convergence_engine_kernel.kernel_data import kernel_data_root
from convergence_engine_kernel.modules.loading import LoadedModules, load_selected_modules

GUARDRAIL_KIND = "guardrail"
GUARDRAILS_DIRECTORY = str(PurePosixPath(kernel_kinds()[GUARDRAIL_KIND].homes[-1]).parent)
INDEX_FILE = "registry.md"
KERNEL_SOURCE = "kernel"
REPOSITORY_SOURCE = "repository"
MODULE_SOURCE_PREFIX = "module:"


@dataclass(frozen=True)
class GuardrailInForce:
    guardrail_slug: str
    guardrail_uuid: str
    title: str
    source: str  # "kernel", "repository", or "module:{module_slug}", as `review.guardrails.Guardrail.source`

    def reference_object(self) -> str:
        """The guardrail as a one-line reference object."""
        return f"{{document_kind: {GUARDRAIL_KIND}, document_uuid: {self.guardrail_uuid}, document_title: {yaml_quoted(self.title)}}}"


GuardrailsBySlug = Mapping[str, tuple[GuardrailInForce, ...]]


def _guardrail_in(text: str, source: str) -> GuardrailInForce | None:
    front_matter = split_front_matter(text).front_matter_text
    fields = parse_front_matter(front_matter).fields if front_matter is not None else None
    if fields is None:
        return None
    slug, guardrail_uuid, title = fields.get("guardrail_slug"), fields.get("guardrail_uuid"), fields.get("title")
    if isinstance(slug, str) and isinstance(guardrail_uuid, str) and isinstance(title, str):
        return GuardrailInForce(slug, guardrail_uuid, title, source)
    return None


def _directory_guardrails(directory: Path, source: str) -> list[GuardrailInForce]:
    paths = sorted(path for path in directory.glob("*.md") if path.name != INDEX_FILE) if directory.is_dir() else []
    return [guardrail for path in paths if (guardrail := _guardrail_in(path.read_text(encoding="utf-8"), source)) is not None]


def _module_guardrails(modules: LoadedModules) -> list[GuardrailInForce]:
    found = []
    for module in modules.modules:
        source = f"{MODULE_SOURCE_PREFIX}{module.manifest.module_slug}"
        for relative in module.manifest.guardrails:
            path = module.file(relative)
            guardrail = _guardrail_in(path.read_text(encoding="utf-8"), source) if path.is_file() else None
            if guardrail is not None:
                found.append(guardrail)
    return found


def by_slug(guardrails: Iterable[GuardrailInForce]) -> dict[str, tuple[GuardrailInForce, ...]]:
    found: dict[str, tuple[GuardrailInForce, ...]] = {}
    for guardrail in guardrails:
        found[guardrail.guardrail_slug] = (*found.get(guardrail.guardrail_slug, ()), guardrail)
    return found


def guardrails_in_force(
    root: Path, modules: LoadedModules | None = None, kernel_root: Path | None = None
) -> dict[str, tuple[GuardrailInForce, ...]]:
    """Every guardrail in force at `root`, by slug, each slug with every guardrail that holds it: the pinned kernel's and,
    unless `root` is the kernel itself, the selected standard modules' (`modules`, loaded from `root` when not given) and
    the repository's own."""
    kernel_root = kernel_root or kernel_data_root()
    kernel = _directory_guardrails(kernel_root / GUARDRAILS_DIRECTORY, KERNEL_SOURCE)
    if root.resolve() == kernel_root.resolve():
        return by_slug(kernel)
    modules = modules if modules is not None else load_selected_modules(root)
    return by_slug([*kernel, *_module_guardrails(modules), *_directory_guardrails(root / GUARDRAILS_DIRECTORY, REPOSITORY_SOURCE)])


def ambiguity(guardrail_slug: str, holders: tuple[GuardrailInForce, ...]) -> str:
    sources = " and ".join(holder.source for holder in holders)
    return f"guardrail:{guardrail_slug} is held by both {sources}, so which one it names is ambiguous; rename one"


def guardrail_slug_problem(guardrail_slug: str, guardrails: GuardrailsBySlug) -> str | None:
    """Why `guardrail:{slug}` names no one guardrail in force, or None when it does."""
    holders = guardrails.get(guardrail_slug, ())
    if not holders:
        return (
            f"guardrail:{guardrail_slug} is not a guardrail in force here "
            "(the pinned kernel's, a selected standard module's or this repository's own)"
        )
    return ambiguity(guardrail_slug, holders) if len(holders) > 1 else None
