"""Slots: the jobs standards do, defined in slot registries, and the rules every set of standard modules in force keeps.

A slot registry (`registries/slots.md`, in a standard module in force or in the selecting repository) gives each slot its
cardinality (`registry:slot-cardinalities`), a definition and a test of membership. A slot that takes one standard module per
variant holds one standard module for each value of its fillers' sub-classifications (each ecosystem, say) and one general one.
The values themselves are registered and checked where the standard module is published (`MODULE_CLASSIFICATION`).
`slot_problems` is pure: given the manifests in force, the slots defined there, and the slots the engines working
there require, it names every broken rule.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.markdown import lines_outside_fences
from convergence_engine_kernel.modules.manifest import ModuleManifest

SLOT_REGISTRY = "registries/slots.md"
ONE = "one"
ONE_PER_VARIANT = "one-per-variant"
MANY = "many"
CARDINALITIES = frozenset({ONE, ONE_PER_VARIANT, MANY})


@dataclass(frozen=True)
class SlotDefinition:
    slot_slug: str
    cardinality: str
    defined_in: str  # where the row was read, for messages


@dataclass(frozen=True)
class SlotVocabulary:
    """The slots defined where a set of standard modules is in force."""

    slots: Mapping[str, SlotDefinition]

    def cardinality(self, slot_slug: str) -> str:
        """An unregistered slot is treated as taking one standard module; `slot_problems` reports it."""
        definition = self.slots.get(slot_slug)
        return definition.cardinality if definition else ONE


EMPTY_VOCABULARY = SlotVocabulary(slots={})


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def parse_slot_registry(text: str, label: str) -> list[SlotDefinition]:
    """Each row of a slot registry: `| \\`slot\\` | \\`cardinality\\` | definition | membership test |`."""
    body = split_front_matter(text).body
    definitions = []
    for line in lines_outside_fences(body):
        if not line.startswith("|"):
            continue
        cells = _cells(line)
        if not (len(cells[0]) > 2 and cells[0].startswith("`") and cells[0].endswith("`")):
            continue
        slot = cells[0][1:-1]
        if len(cells) != 4 or not all(cells[1:]):
            raise MalformedDocument(f"{label}: the row for {slot} holds the slot, what it takes, a definition and a membership test")
        cardinality = cells[1].strip("`")
        if cardinality not in CARDINALITIES:
            raise MalformedDocument(f"{label}: {slot} takes `{cardinality}`, which is not in registry:slot-cardinalities")
        definitions.append(SlotDefinition(slot, cardinality, label))
    if not definitions:
        raise MalformedDocument(f"{label} defines no slots")
    return definitions


def slot_vocabulary(slot_registries: Iterable[tuple[str, str]]) -> SlotVocabulary:
    """The vocabulary from each `(label, text)` registry. A slot defined twice must take the same cardinality."""
    slots: dict[str, SlotDefinition] = {}
    for label, text in slot_registries:
        for definition in parse_slot_registry(text, label):
            earlier = slots.get(definition.slot_slug)
            if earlier is not None and earlier.cardinality != definition.cardinality:
                raise MalformedDocument(
                    f"the slot {definition.slot_slug} takes {earlier.cardinality} in {earlier.defined_in} "
                    f"and {definition.cardinality} in {definition.defined_in}; a slot has one cardinality"
                )
            slots.setdefault(definition.slot_slug, definition)
    return SlotVocabulary(slots=slots)


def _filler_problems(slot: str, fillers: Sequence[ModuleManifest], cardinality: str) -> list[str]:
    if cardinality == MANY:
        return []
    groups: dict[str | None, list[ModuleManifest]] = {}
    if cardinality == ONE:
        groups[None] = list(fillers)
    else:
        for manifest in fillers:
            places: list[str | None] = [*sorted(manifest.variants)] or [None]
            for place in places:
                groups.setdefault(place, []).append(manifest)
    problems = []
    for variant, modules in groups.items():
        if len(modules) > 1:
            names = " and ".join(sorted(module.module_slug for module in modules))
            for_what = "" if cardinality == ONE else (f" for {variant}" if variant else " as the general one")
            problems.append(f"the slot {slot} takes {cardinality}, and {names} fill it{for_what}; select one")
    return problems


def slot_problems(
    manifests: Sequence[ModuleManifest],
    vocabulary: SlotVocabulary,
    required: Mapping[str, Sequence[str]] | None = None,
) -> list[str]:
    """Every slot rule a set of standard modules in force breaks: a slot no registry in force defines, a slot filled by more
    standard modules than its cardinality allows, and a slot an engine working there requires that nothing fills. `required` maps
    each engine's slug to the slots it requires."""
    problems = []
    fillers: dict[str, list[ModuleManifest]] = {}
    for manifest in manifests:
        for slot in manifest.fills_slots:
            fillers.setdefault(slot, []).append(manifest)
    for slot, modules in sorted(fillers.items()):
        if slot not in vocabulary.slots:
            names = ", ".join(sorted(module.module_slug for module in modules))
            problems.append(f"the slot {slot} ({names}) is defined in no slot registry in force ({SLOT_REGISTRY})")
            continue
        problems.extend(_filler_problems(slot, modules, vocabulary.cardinality(slot)))
    for engine, slots in sorted((required or {}).items()):
        for slot in slots:
            if slot not in vocabulary.slots:
                problems.append(f"{engine} requires the slot {slot}, which no slot registry in force defines")
            elif slot not in fillers:
                problems.append(f"{engine} requires the slot {slot}, and nothing in force fills it; select a standard module for it")
    return problems


def replaces(project_module: ModuleManifest, root_module: ModuleManifest, vocabulary: SlotVocabulary) -> bool:
    """Whether a project's standard module replaces a root module: the same standard module, the same slug, or a slot they share that
    takes one standard module (or one per variant, where both have that variant or both are general)."""
    if project_module.module_uuid == root_module.module_uuid or project_module.module_slug == root_module.module_slug:
        return True
    for slot in set(project_module.fills_slots) & set(root_module.fills_slots):
        cardinality = vocabulary.cardinality(slot)
        if cardinality == ONE:
            return True
        same_place = project_module.variants & root_module.variants or not (project_module.variants or root_module.variants)
        if cardinality == ONE_PER_VARIANT and same_place:
            return True
    return False
