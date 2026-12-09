"""Type values that cross between engines' standards: provided by one standard module, fulfilled for each engine that acts on them.

Pure. A standard module that defines a type value says so in `provides_types`, naming the engines that must act on it; a standard module
that says how to build a value for one engine says so in `fulfils_types`, with the variant (an ecosystem, say) where two
fulfilments could differ. The rule has the shape of "one per slot", with a type value as the slot: for every value the
standard modules in force provide, and every engine working there that must act on it, exactly one standard module in force fulfils it
(one per variant where fulfilments name one). A design may use only values the standard modules in force provide. Nothing is
written by hand between engines' standards: the selection already lists every engine and gives them one lock.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from convergence_engine_kernel.modules.manifest import ModuleManifest


@dataclass(frozen=True)
class TypeCheck:
    problems: tuple[str, ...]  # rules broken; they stop the lock and the tools
    notices: tuple[str, ...]  # reported, never stopping anything


def type_check(manifests: Sequence[ModuleManifest], working_engines: Iterable[str]) -> TypeCheck:
    """The type rules over the standard modules in force, for the engines working there."""
    engines = frozenset(working_engines)
    providers: dict[str, list[ModuleManifest]] = {}
    acting_by_type: dict[str, frozenset[str]] = {}
    for manifest in manifests:
        for provided in manifest.provides_types:
            providers.setdefault(provided.type_slug, []).append(manifest)
            acting_by_type.setdefault(provided.type_slug, frozenset(provided.acting_engine_slugs))
    problems = [
        f"the type {type_slug} is provided by {' and '.join(sorted(module.module_slug for module in modules))}; a type has one provider"
        for type_slug, modules in sorted(providers.items())
        if len(modules) > 1
    ]
    fulfilled: dict[tuple[str, str], dict[str | None, list[str]]] = {}
    notices = []
    for manifest in sorted(manifests, key=lambda manifest: manifest.module_slug):
        for fulfilment in manifest.fulfils_types:
            if fulfilment.type_slug not in providers:
                notices.append(
                    f"{manifest.module_slug} fulfils the type {fulfilment.type_slug}, which no standard module in force provides"
                )
            places = fulfilled.setdefault((fulfilment.type_slug, fulfilment.engine_slug), {})
            places.setdefault(fulfilment.variant_slug, []).append(manifest.module_slug)
    for type_slug, modules in sorted(providers.items()):
        for engine in sorted(acting_by_type[type_slug] & engines):
            places = fulfilled.get((type_slug, engine), {})
            if not places:
                provider = modules[0].module_slug
                problems.append(
                    f"{engine} must act on the type {type_slug} ({provider}), and no standard module in force fulfils it for {engine}"
                )
            for variant, fulfillers in sorted(places.items(), key=lambda item: item[0] or ""):
                if len(fulfillers) > 1:
                    where = f" for {variant}" if variant else ""
                    problems.append(
                        f"the type {type_slug} is fulfilled for {engine}{where} by {' and '.join(sorted(fulfillers))}; select one"
                    )
    return TypeCheck(tuple(problems), tuple(notices))


def provided_types(manifests: Iterable[ModuleManifest]) -> frozenset[str]:
    return frozenset(provided.type_slug for manifest in manifests for provided in manifest.provides_types)


def unprovided_uses(manifests: Iterable[ModuleManifest], used: Iterable[str]) -> list[str]:
    """The type values a design uses that no standard module in force provides. A design changing can make a valid lock
    insufficient, so this runs whenever a design changes, as well as when the lock does."""
    provided = provided_types(manifests)
    return sorted(set(used) - provided)
