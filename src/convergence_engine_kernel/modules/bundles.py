"""Bundles: published selections. A bundle declares itself in `bundle.yaml`, in a directory named for its slug, and
lists standard modules pinned exactly, as a selection does. A selection names a bundle at a tag or a full commit; the bundle's
standard modules join it unless the selection selects the same standard module itself (its own line settles the pin) or leaves it out
(`without`). A bundle never names another bundle.

Pure: `bundle_problems` and `parse_bundle` read a manifest; `expand` turns a selection and its resolved bundles into
the flat list of standard modules to resolve, with the bundle each came from.
"""

from dataclasses import dataclass, replace
from typing import Any

from convergence_engine_kernel.document_kinds import SLUG_PATTERN
from convergence_engine_kernel.errors import ModuleResolutionFailed
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.migrations.steps import OLDER_SHAPE_HINT
from convergence_engine_kernel.modules.manifest import MODULE_UUID_VERSION, ModuleReference
from convergence_engine_kernel.modules.selection import (
    ModuleSource,
    SelectedBundle,
    SelectedModule,
    Selection,
    parse_facet_instance_entries,
    selection_problems,
)

BUNDLE_FILE = "bundle.yaml"
_REQUIRED_KEYS = (
    "bundle_uuid",
    "bundle_slug",
    "bundle_name",
    "bundle_purpose",
    "standing",
    "sources",
    "modules",
)
_OPTIONAL_KEYS = ("successor_bundle", "facet_instances")


@dataclass(frozen=True)
class BundleManifest:
    bundle_uuid: str
    bundle_slug: str
    bundle_name: str
    bundle_purpose: str
    standing: str
    successor_bundle: tuple[str, str] | None  # (bundle_uuid, bundle_slug)
    contents: Selection  # its sources and standard modules


def _is_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and "\n" not in value


def bundle_problems(raw: Any, standings: frozenset[str]) -> list[str]:
    """Every problem with a parsed `bundle.yaml`; `standings` is registry:standings."""
    if not isinstance(raw, dict):
        return ["a bundle manifest is a YAML mapping"]
    missing = [key for key in _REQUIRED_KEYS if key not in raw]
    unknown = sorted(set(raw) - set(_REQUIRED_KEYS) - set(_OPTIONAL_KEYS))
    if missing or unknown:
        hint = " (a bundle never names another bundle)" if "bundles" in unknown else (f";{OLDER_SHAPE_HINT}" if unknown else "")
        return [f"missing keys {missing or 'none'}; unknown keys {unknown or 'none'}{hint}"]
    problems = []
    if uuid_version(raw["bundle_uuid"]) != MODULE_UUID_VERSION:
        problems.append(f"bundle_uuid must be a lowercase version {MODULE_UUID_VERSION} UUID, minted by engine-document mint-uuid standing")
    if not isinstance(raw["bundle_slug"], str) or not SLUG_PATTERN.match(raw["bundle_slug"]):
        problems.append("bundle_slug is lowercase words joined by hyphens")
    for key in ("bundle_name", "bundle_purpose"):
        if not _is_text(raw[key]):
            problems.append(f"{key} is one line of text")
    if raw["standing"] not in standings:
        problems.append(f"standing is one of registry:standings ({', '.join(sorted(standings))})")
    successor = raw.get("successor_bundle")
    if raw["standing"] == "superseded":
        if not (
            isinstance(successor, dict)
            and set(successor) == {"bundle_uuid", "bundle_slug"}
            and uuid_version(successor["bundle_uuid"]) == MODULE_UUID_VERSION
        ):
            problems.append("a superseded bundle names its successor_bundle by exactly bundle_uuid and bundle_slug")
    elif successor is not None:
        problems.append("only a superseded bundle names a successor_bundle")
    contents = {
        "sources": raw["sources"],
        "modules": raw["modules"],
        **({"facet_instances": raw["facet_instances"]} if "facet_instances" in raw else {}),
    }
    problems.extend(selection_problems(contents))
    if isinstance(raw["modules"], list) and not raw["modules"]:
        problems.append("a bundle lists at least one standard module")
    return problems


def parse_bundle(raw: dict[str, Any]) -> BundleManifest:
    """A bundle manifest from YAML that `bundle_problems` has passed."""
    successor = raw.get("successor_bundle")
    return BundleManifest(
        bundle_uuid=raw["bundle_uuid"],
        bundle_slug=raw["bundle_slug"],
        bundle_name=raw["bundle_name"],
        bundle_purpose=raw["bundle_purpose"],
        standing=raw["standing"],
        successor_bundle=(successor["bundle_uuid"], successor["bundle_slug"]) if successor else None,
        contents=Selection(
            sources=tuple(ModuleSource(entry["source_slug"], entry["url"]) for entry in raw["sources"]),
            modules=tuple(SelectedModule(**entry) for entry in raw["modules"]),
            facet_instances=parse_facet_instance_entries(raw.get("facet_instances")),
        ),
    )


@dataclass(frozen=True)
class Expanded:
    """A selection with its bundles' standard modules added: what to resolve, where each standard module came from, and which of the
    selection's `without` entries a bundle member used."""

    selection: Selection
    from_bundle: dict[str, str]  # module_uuid -> bundle_uuid
    declined: frozenset[str]  # module_uuids of `without` entries that left a bundle member out


def _source_slug_for(selection: Selection, added: list[ModuleSource], bundle: SelectedBundle, source: ModuleSource) -> str:
    """The selection's slug for a bundle's source: the one with the same URL, else the bundle's own slug if free."""
    for known in (*selection.sources, *added):
        if known.url == source.url:
            return known.source_slug
        if known.source_slug == source.source_slug:
            raise ModuleResolutionFailed(
                f"the bundle {bundle.bundle_slug} names the source {source.source_slug} as {source.url}, but the selection has it as "
                f"{known.url}; a source has one URL"
            )
    added.append(source)
    return source.source_slug


def expand(selection: Selection, bundles: list[tuple[SelectedBundle, BundleManifest]]) -> Expanded:
    """The selection's own standard modules, then each bundle's in order. A standard module the selection selects itself (same UUID or
    slug) keeps the selection's pin; one in `without` is left out; one two bundles pin differently stops expansion
    unless the selection selects it itself."""
    own_uuids = {module.module_uuid for module in selection.modules}
    own_slugs = {module.module_slug for module in selection.modules}
    declined = {reference.module_uuid for reference in selection.without}
    added_sources: list[ModuleSource] = []
    joined: dict[str, tuple[SelectedModule, str, str]] = {}  # uuid -> (standard module, url, bundle slug)
    from_bundle: dict[str, str] = {}
    used_without: set[str] = set()
    for wanted, manifest in bundles:
        for member in manifest.contents.modules:
            if member.module_uuid in own_uuids or member.module_slug in own_slugs:
                continue
            if member.module_uuid in declined:
                used_without.add(member.module_uuid)
                continue
            source = manifest.contents.source(member.source_slug)
            earlier = joined.get(member.module_uuid)
            if earlier is not None:
                earlier_module, earlier_url, earlier_bundle = earlier
                if (earlier_url, earlier_module.rev) != (source.url, member.rev):
                    raise ModuleResolutionFailed(
                        f"the bundles {earlier_bundle} and {wanted.bundle_slug} pin {member.module_slug} differently; "
                        "select it yourself to settle which pin holds"
                    )
                continue
            slug = _source_slug_for(selection, added_sources, wanted, source)
            joined[member.module_uuid] = (replace(member, source_slug=slug), source.url, wanted.bundle_slug)
            from_bundle[member.module_uuid] = wanted.bundle_uuid
    modules = (*selection.modules, *(module for module, _, _ in joined.values()))
    return Expanded(
        selection=replace(selection, sources=(*selection.sources, *added_sources), modules=modules),
        from_bundle=from_bundle,
        declined=frozenset(used_without),
    )


def unused_without(without: tuple[ModuleReference, ...], used: frozenset[str], root_uuids: frozenset[str]) -> list[str]:
    """`without` entries that leave nothing out: neither a bundle member nor, in a project, a root standard module."""
    return [reference.label() for reference in without if reference.module_uuid not in used | root_uuids]
