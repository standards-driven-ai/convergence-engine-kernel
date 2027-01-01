"""What a repository selects (`selected-modules.yaml`) and the lock that records what each pin resolved to
(`selected-modules.lock`).

The selection at the repository's root holds for the whole repository. A project, a directory below the root with a
selection of its own, adds to it, replaces a root standard module that does the same job, or leaves one out (`without`); its lock
lists every standard module in force for that project. A selection may also name bundles (published selections, each pinned at a
tag or commit), whose standard modules join it unless a standard module line of its own or `without` settles otherwise, and the engines
that work under it, with the slots each requires.

Pure: parsing, rendering and comparing. The selection is written by people (or `engine-module add`); the lock only by
`engine-module lock`.
"""

import hashlib
import re
from dataclasses import dataclass, replace
from typing import Any

import yaml

from convergence_engine_kernel.document_kinds import SLUG_PATTERN
from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.migrations.steps import OLDER_SHAPE_HINT
from convergence_engine_kernel.modules.facets import FacetInstanceInForce, SelectedFacetInstance
from convergence_engine_kernel.modules.manifest import (
    MODULE_UUID_VERSION,
    ModuleReference,
    is_module_relative_path,
    reference_problem,
    release_version,
)

SELECTION_FILE = "selected-modules.yaml"
LOCK_FILE = "selected-modules.lock"

COMMIT_PATTERN = re.compile(r"^[0-9a-f]{40}$")
CONTENT_DIGEST_PATTERN = re.compile(r"^[0-9a-f]{64}$")
# A tag or a full commit; never an option, never `..`.
REV_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/+-]*$")
# The transports a source may use. Every other (git's `ext::` among them) is refused.
_URL_PATTERNS = (
    re.compile(r"^https://[A-Za-z0-9.-]+(:\d+)?/\S+$"),
    re.compile(r"^ssh://[A-Za-z0-9._-]+@[A-Za-z0-9.-]+(:\d+)?/\S+$"),
    re.compile(r"^[A-Za-z0-9._-]+@[A-Za-z0-9.-]+:[A-Za-z0-9._~/-]+$"),
    re.compile(r"^file:///\S+$"),
)

_SELECTION_KEYS = frozenset({"sources", "modules"})
_OPTIONAL_SELECTION_KEYS = frozenset({"bundles", "engines", "without", "facet_instances"})
_SELECTED_FACET_INSTANCE_KEYS = frozenset({"facet_instance_slug"})
_BUNDLE_KEYS = frozenset({"bundle_slug", "bundle_uuid", "source_slug", "rev"})
_ENGINE_KEYS = frozenset({"engine_slug", "engine_uuid", "required_slots"})
_SOURCE_KEYS = frozenset({"source_slug", "url"})
_SELECTED_KEYS = frozenset({"module_slug", "module_uuid", "source_slug", "rev"})
_LOCK_KEYS = frozenset({"selection_sha256", "bundles", "facet_instances", "modules"})
_LOCKED_FACET_INSTANCE_KEYS = ("facet_instance_slug", "facet_type_slug", "defined_by", "selected", "from_bundle", "asserted_by")
_LOCKED_BUNDLE_KEYS = ("bundle_slug", "bundle_uuid", "source_slug", "url", "rev", "commit", "path", "content_sha256")
_LOCKED_KEYS = (
    "module_slug",
    "module_uuid",
    "source_slug",
    "url",
    "rev",
    "commit",
    "path",
    "tree",
    "content_sha256",
    "from_bundle",
    "required_by",
)

LOCK_HEADER = (
    "# Every standard module in force here and what its pin resolved to. Written by `engine-module lock`; never edited by hand.\n"
    "# `path` is where the standard module sat at `commit`, valid only with that commit; a standard module is named by UUID and slug.\n"
    "# `selection_sha256` is the digest of the selection files it was written from, so a lock is out of date exactly\n"
    "# when one of those files changes. `from_bundle` names the bundle a standard module came from; null when selected directly.\n"
    "# `required_by` names the standard module whose `requires` brought it in; null when it was selected or came from a bundle.\n"
    "# `facet_instances` lists each facet instance in force here: its facet type, the module whose facet registry defines it\n"
    "# (`defined_by`, null for this repository's own), whether a selection lists it, the bundle that did, and the modules\n"
    "# that assert it.\n"
)


@dataclass(frozen=True)
class ModuleSource:
    source_slug: str
    url: str


@dataclass(frozen=True)
class SelectedModule:
    module_slug: str
    module_uuid: str
    source_slug: str
    rev: str

    @property
    def version(self) -> str | None:
        """The release its tag names; None when it is pinned by commit."""
        return release_version(self.module_slug, self.rev)

    @property
    def reference(self) -> ModuleReference:
        return ModuleReference(self.module_uuid, self.module_slug)


@dataclass(frozen=True)
class SelectedBundle:
    """A published selection, named by UUID and slug and pinned at a tag or a full commit."""

    bundle_slug: str
    bundle_uuid: str
    source_slug: str
    rev: str

    def label(self) -> str:
        return f"{self.bundle_slug} ({self.bundle_uuid})"


@dataclass(frozen=True)
class WorkingEngine:
    """An engine that works under a selection, and the slots it requires filled there."""

    engine_slug: str
    engine_uuid: str
    required_slots: tuple[str, ...]


@dataclass(frozen=True)
class Selection:
    sources: tuple[ModuleSource, ...]
    modules: tuple[SelectedModule, ...]
    without: tuple[ModuleReference, ...] = ()  # bundle members, and in a project root standard modules, it leaves out
    bundles: tuple[SelectedBundle, ...] = ()
    engines: tuple[WorkingEngine, ...] = ()
    facet_instances: tuple[SelectedFacetInstance, ...] = ()

    def source(self, source_slug: str) -> ModuleSource:
        return next(source for source in self.sources if source.source_slug == source_slug)


@dataclass(frozen=True)
class LockedModule:
    module_slug: str
    module_uuid: str
    source_slug: str
    url: str
    rev: str
    commit: str
    path: str
    tree: str
    content_sha256: str
    from_bundle: str | None = None  # the bundle_uuid it came from; None when selected directly
    required_by: str | None = None  # the module_uuid whose `requires` brought it in; None when selected or bundled

    @property
    def reference(self) -> ModuleReference:
        return ModuleReference(self.module_uuid, self.module_slug)

    @property
    def version(self) -> str | None:
        """The release its tag names; None when it is pinned by commit."""
        return release_version(self.module_slug, self.rev)

    @property
    def is_selected(self) -> bool:
        """Selected directly in a selection, not brought in by a bundle or a requirement."""
        return self.from_bundle is None and self.required_by is None


@dataclass(frozen=True)
class LockedBundle:
    bundle_slug: str
    bundle_uuid: str
    source_slug: str
    url: str
    rev: str
    commit: str
    path: str
    content_sha256: str  # of its bundle.yaml


@dataclass(frozen=True)
class Lock:
    selection_sha256: str
    modules: tuple[LockedModule, ...]
    bundles: tuple[LockedBundle, ...] = ()
    facet_instances: tuple[FacetInstanceInForce, ...] = ()


def selection_digest(*selection_texts: str) -> str:
    """The digest a lock records of the selections it was written from: the root's, then the project's, if any."""
    digest = hashlib.sha256()
    for text in selection_texts:
        encoded = text.encode("utf-8")
        digest.update(f"{len(encoded)}\0".encode())
        digest.update(encoded)
    return digest.hexdigest()


def with_root_sources(project_selection: Selection, root_selection: Selection | None, label: str) -> Selection:
    """A project's selection with the root's sources it may name added; a source slug names one URL in both, and every
    standard module names a source one of them has."""
    own = {source.source_slug: source.url for source in project_selection.sources}
    inherited = []
    for source in root_selection.sources if root_selection else ():
        if source.source_slug not in own:
            inherited.append(source)
        elif own[source.source_slug] != source.url:
            raise MalformedDocument(f"{label}: the source {source.source_slug} is {source.url} at the root; a source has one URL")
    combined = replace(project_selection, sources=(*project_selection.sources, *inherited))
    known = {source.source_slug for source in combined.sources}
    unknown = sorted(({module.source_slug for module in combined.modules} | {bundle.source_slug for bundle in combined.bundles}) - known)
    if unknown:
        raise MalformedDocument(f"{label}: source_slug {', '.join(unknown)} names none of its sources or the root's")
    return combined


def is_allowed_url(value: Any) -> bool:
    return isinstance(value, str) and any(pattern.match(value) for pattern in _URL_PATTERNS)


def is_rev(value: Any) -> bool:
    return isinstance(value, str) and bool(REV_PATTERN.match(value)) and ".." not in value and not value.endswith((".lock", "/"))


def is_module_rev(module_slug: str, rev: Any) -> bool:
    """A standard module is pinned by a full commit, or by its own release tag `{module_slug}-v{MAJOR.MINOR.PATCH}`; another
    standard module's tag, or any other tag, never pins it."""
    return isinstance(rev, str) and (bool(COMMIT_PATTERN.match(rev)) or release_version(module_slug, rev) is not None)


def _is_slug(value: Any) -> bool:
    return isinstance(value, str) and bool(SLUG_PATTERN.match(value))


def _source_problems(raw: Any) -> list[str]:
    if not isinstance(raw, list):
        return ["sources is a list of {source_slug, url}"]
    problems = []
    for position, entry in enumerate(raw, start=1):
        if not isinstance(entry, dict) or set(entry) != _SOURCE_KEYS:
            problems.append(f"sources entry {position} holds exactly source_slug and url")
            continue
        if not _is_slug(entry["source_slug"]):
            problems.append(f"sources entry {position}: source_slug is lowercase words joined by hyphens")
        if not is_allowed_url(entry["url"]):
            problems.append(f"sources entry {position}: url must be an https://, ssh://, user@host:path or file:/// git URL")
    slugs = [entry.get("source_slug") for entry in raw if isinstance(entry, dict)]
    if len(set(slugs)) != len(slugs):
        problems.append("sources names each source_slug once")
    return problems


def _selected_problems(entry: Any, position: int, source_slugs: set[Any] | None) -> list[str]:
    """`source_slugs` is None for a project's selection, whose standard modules may also name the root's sources."""
    where = f"modules entry {position}"
    if not isinstance(entry, dict) or set(entry) != _SELECTED_KEYS:
        return [f"{where} holds exactly {', '.join(sorted(_SELECTED_KEYS))}"]
    problems = []
    if not _is_slug(entry["module_slug"]):
        problems.append(f"{where}: module_slug is lowercase words joined by hyphens")
    if uuid_version(entry["module_uuid"]) != MODULE_UUID_VERSION:
        problems.append(f"{where}: module_uuid must be a lowercase version {MODULE_UUID_VERSION} UUID")
    if source_slugs is not None and entry["source_slug"] not in source_slugs:
        problems.append(f"{where}: source_slug names none of sources")
    if not is_module_rev(str(entry["module_slug"]), entry["rev"]):
        slug = entry["module_slug"]
        problems.append(f"{where}: rev is a full commit or the standard module's own release tag, {slug}-vMAJOR.MINOR.PATCH")
    return problems


def _without_problems(raw: Any) -> list[str]:
    if not isinstance(raw, list):
        return ["without is a list of standard modules, each by module_uuid and module_slug"]
    problems = [f"without entry {position} {found}" for position, entry in enumerate(raw, start=1) if (found := reference_problem(entry))]
    uuids = [entry.get("module_uuid") for entry in raw if isinstance(entry, dict)]
    return problems if len(set(uuids)) == len(uuids) else [*problems, "without names each standard module once"]


def _bundle_entry_problems(raw: Any, source_slugs: set[Any] | None) -> list[str]:
    if not isinstance(raw, list):
        return ["bundles is a list of {bundle_slug, bundle_uuid, source_slug, rev}"]
    problems = []
    for position, entry in enumerate(raw, start=1):
        where = f"bundles entry {position}"
        if not isinstance(entry, dict) or set(entry) != _BUNDLE_KEYS:
            problems.append(f"{where} holds exactly {', '.join(sorted(_BUNDLE_KEYS))}")
            continue
        if not _is_slug(entry["bundle_slug"]):
            problems.append(f"{where}: bundle_slug is lowercase words joined by hyphens")
        if uuid_version(entry["bundle_uuid"]) != MODULE_UUID_VERSION:
            problems.append(f"{where}: bundle_uuid must be a lowercase version {MODULE_UUID_VERSION} UUID")
        if source_slugs is not None and entry["source_slug"] not in source_slugs:
            problems.append(f"{where}: source_slug names none of sources")
        if not is_rev(entry["rev"]):
            problems.append(f"{where}: rev is a tag or a full commit")
    uuids = [entry.get("bundle_uuid") for entry in raw if isinstance(entry, dict)]
    return problems if len(set(uuids)) == len(uuids) else [*problems, "bundles names each bundle once"]


def _engine_entry_problems(raw: Any) -> list[str]:
    if not isinstance(raw, list):
        return ["engines is a list of {engine_slug, engine_uuid, required_slots}"]
    problems = []
    for position, entry in enumerate(raw, start=1):
        where = f"engines entry {position}"
        if not isinstance(entry, dict) or set(entry) != _ENGINE_KEYS:
            problems.append(f"{where} holds exactly {', '.join(sorted(_ENGINE_KEYS))}")
            continue
        if not _is_slug(entry["engine_slug"]):
            problems.append(f"{where}: engine_slug is lowercase words joined by hyphens")
        if uuid_version(entry["engine_uuid"]) != MODULE_UUID_VERSION:
            problems.append(f"{where}: engine_uuid must be a lowercase version {MODULE_UUID_VERSION} UUID")
        slots = entry["required_slots"]
        if not isinstance(slots, list) or not all(_is_slug(slot) for slot in slots) or len(set(slots)) != len(slots):
            problems.append(f"{where}: required_slots is a list of distinct slot slugs")
    slugs = [entry.get("engine_slug") for entry in raw if isinstance(entry, dict)]
    return problems if len(set(slugs)) == len(slugs) else [*problems, "engines names each engine once"]


def facet_instance_entry_problems(raw: Any) -> list[str]:
    """A selection's or a bundle's `facet_instances`: each `{facet_instance_slug}`."""
    if not isinstance(raw, list) or not raw:
        return ["facet_instances is a non-empty list of {facet_instance_slug}"]
    problems = []
    for position, entry in enumerate(raw, start=1):
        if not isinstance(entry, dict) or set(entry) != _SELECTED_FACET_INSTANCE_KEYS:
            problems.append(f"facet_instances entry {position} holds exactly facet_instance_slug")
        elif not _is_slug(entry["facet_instance_slug"]):
            problems.append(f"facet_instances entry {position}: facet_instance_slug is a slug")
    slugs = [entry.get("facet_instance_slug") for entry in raw if isinstance(entry, dict)]
    return problems if len(set(slugs)) == len(slugs) else [*problems, "facet_instances names each facet instance once"]


def parse_facet_instance_entries(raw: Any) -> tuple[SelectedFacetInstance, ...]:
    """Entries `facet_instance_entry_problems` has passed."""
    return tuple(SelectedFacetInstance(entry["facet_instance_slug"]) for entry in raw or [])


def render_facet_instance_entries(facet_instances: tuple[SelectedFacetInstance, ...]) -> list[dict[str, str]]:
    return [{"facet_instance_slug": instance.facet_instance_slug} for instance in facet_instances]


def selection_problems(raw: Any, is_project: bool = False) -> list[str]:
    """`is_project`: a project's selection, whose standard modules and bundles may also name the root's sources."""
    allowed = _SELECTION_KEYS | _OPTIONAL_SELECTION_KEYS
    if not isinstance(raw, dict) or not _SELECTION_KEYS <= set(raw) <= allowed:
        return [
            f"{SELECTION_FILE} holds {', '.join(sorted(_SELECTION_KEYS))}, and optionally {', '.join(sorted(_OPTIONAL_SELECTION_KEYS))};"
            f"{OLDER_SHAPE_HINT}"
        ]
    problems = _source_problems(raw["sources"])
    if problems:
        return problems
    modules = raw["modules"]
    if not isinstance(modules, list):
        return ["standard modules is a list"]
    source_slugs = None if is_project else {entry["source_slug"] for entry in raw["sources"]}
    for position, entry in enumerate(modules, start=1):
        problems.extend(_selected_problems(entry, position, source_slugs))
    for key in ("module_uuid", "module_slug"):
        values = [entry.get(key) for entry in modules if isinstance(entry, dict)]
        repeated = sorted({str(value) for value in values if values.count(value) > 1})
        if repeated:
            problems.append(f"a standard module is selected more than once ({key} {', '.join(repeated)})")
    if "without" in raw:
        problems.extend(_without_problems(raw["without"]))
    if "bundles" in raw:
        problems.extend(_bundle_entry_problems(raw["bundles"], source_slugs))
    if "engines" in raw:
        problems.extend(_engine_entry_problems(raw["engines"]))
    if "facet_instances" in raw:
        problems.extend(facet_instance_entry_problems(raw["facet_instances"]))
    return problems


def parse_selection(raw: Any, is_project: bool = False, label: str = SELECTION_FILE) -> Selection:
    """The selection; MalformedRecord, naming every problem, if it is not in shape."""
    problems = selection_problems(raw, is_project)
    if problems:
        raise MalformedDocument(f"{label}: " + "; ".join(problems))
    return Selection(
        sources=tuple(ModuleSource(entry["source_slug"], entry["url"]) for entry in raw["sources"]),
        modules=tuple(SelectedModule(**{key: entry[key] for key in sorted(_SELECTED_KEYS)}) for entry in raw["modules"]),
        without=tuple(ModuleReference(entry["module_uuid"], entry["module_slug"]) for entry in raw.get("without", [])),
        bundles=tuple(SelectedBundle(**{key: entry[key] for key in sorted(_BUNDLE_KEYS)}) for entry in raw.get("bundles", [])),
        engines=tuple(
            WorkingEngine(entry["engine_slug"], entry["engine_uuid"], tuple(entry["required_slots"])) for entry in raw.get("engines", [])
        ),
        facet_instances=parse_facet_instance_entries(raw.get("facet_instances")),
    )


def render_selection(selection: Selection) -> str:
    document: dict[str, Any] = {
        "sources": [{"source_slug": source.source_slug, "url": source.url} for source in selection.sources],
        "modules": [
            {
                "module_slug": module.module_slug,
                "module_uuid": module.module_uuid,
                "source_slug": module.source_slug,
                "rev": module.rev,
            }
            for module in selection.modules
        ],
    }
    if selection.bundles:
        document["bundles"] = [
            {"bundle_slug": bundle.bundle_slug, "bundle_uuid": bundle.bundle_uuid, "source_slug": bundle.source_slug, "rev": bundle.rev}
            for bundle in selection.bundles
        ]
    if selection.engines:
        document["engines"] = [
            {"engine_slug": engine.engine_slug, "engine_uuid": engine.engine_uuid, "required_slots": list(engine.required_slots)}
            for engine in selection.engines
        ]
    if selection.facet_instances:
        document["facet_instances"] = render_facet_instance_entries(selection.facet_instances)
    if selection.without:
        document["without"] = [{"module_uuid": module.module_uuid, "module_slug": module.module_slug} for module in selection.without]
    header = "# The standard modules selected here, each pinned at a tag or commit (the kernel's artifact-types/registry.md).\n"
    return header + yaml.safe_dump(document, sort_keys=False, allow_unicode=True, width=1000)


def _locked_problems(entry: Any, position: int) -> list[str]:
    where = f"modules entry {position}"
    if not isinstance(entry, dict) or set(entry) != set(_LOCKED_KEYS):
        return [f"{where} holds exactly {', '.join(_LOCKED_KEYS)}"]
    checks = (
        (_is_slug(entry["module_slug"]), "module_slug"),
        (uuid_version(entry["module_uuid"]) == MODULE_UUID_VERSION, "module_uuid"),
        (_is_slug(entry["source_slug"]), "source_slug"),
        (is_allowed_url(entry["url"]), "url"),
        (is_module_rev(str(entry["module_slug"]), entry["rev"]), "rev"),
        (isinstance(entry["commit"], str) and COMMIT_PATTERN.match(entry["commit"]), "commit"),
        (is_module_relative_path(entry["path"]), "path"),
        (isinstance(entry["tree"], str) and COMMIT_PATTERN.match(entry["tree"]), "tree"),
        (isinstance(entry["content_sha256"], str) and CONTENT_DIGEST_PATTERN.match(entry["content_sha256"]), "content_sha256"),
        (entry["from_bundle"] is None or uuid_version(entry["from_bundle"]) == MODULE_UUID_VERSION, "from_bundle"),
        (entry["required_by"] is None or uuid_version(entry["required_by"]) == MODULE_UUID_VERSION, "required_by"),
        (entry["from_bundle"] is None or entry["required_by"] is None, "from_bundle and required_by"),
    )
    return [f"{where}: {key} is malformed" for passes, key in checks if not passes]


def _locked_bundle_problems(entry: Any, position: int) -> list[str]:
    where = f"bundles entry {position}"
    if not isinstance(entry, dict) or set(entry) != set(_LOCKED_BUNDLE_KEYS):
        return [f"{where} holds exactly {', '.join(_LOCKED_BUNDLE_KEYS)}"]
    checks = (
        (_is_slug(entry["bundle_slug"]), "bundle_slug"),
        (uuid_version(entry["bundle_uuid"]) == MODULE_UUID_VERSION, "bundle_uuid"),
        (_is_slug(entry["source_slug"]), "source_slug"),
        (is_allowed_url(entry["url"]), "url"),
        (is_rev(entry["rev"]), "rev"),
        (isinstance(entry["commit"], str) and COMMIT_PATTERN.match(entry["commit"]), "commit"),
        (is_module_relative_path(entry["path"]), "path"),
        (isinstance(entry["content_sha256"], str) and CONTENT_DIGEST_PATTERN.match(entry["content_sha256"]), "content_sha256"),
    )
    return [f"{where}: {key} is malformed" for passes, key in checks if not passes]


def _locked_facet_instance_problems(entry: Any, position: int) -> list[str]:
    where = f"facet_instances entry {position}"
    if not isinstance(entry, dict) or set(entry) != set(_LOCKED_FACET_INSTANCE_KEYS):
        return [f"{where} holds exactly {', '.join(_LOCKED_FACET_INSTANCE_KEYS)}"]
    asserted = entry["asserted_by"]
    checks = (
        (_is_slug(entry["facet_instance_slug"]), "facet_instance_slug"),
        (_is_slug(entry["facet_type_slug"]), "facet_type_slug"),
        (entry["defined_by"] is None or uuid_version(entry["defined_by"]) == MODULE_UUID_VERSION, "defined_by"),
        (isinstance(entry["selected"], bool), "selected"),
        (entry["from_bundle"] is None or uuid_version(entry["from_bundle"]) == MODULE_UUID_VERSION, "from_bundle"),
        (isinstance(asserted, list) and all(uuid_version(item) == MODULE_UUID_VERSION for item in asserted), "asserted_by"),
    )
    return [f"{where}: {key} is malformed" for passes, key in checks if not passes]


def parse_lock(raw: Any, label: str = LOCK_FILE) -> Lock:
    """The lock; MalformedRecord if it is not in shape (it is never edited by hand)."""
    if not isinstance(raw, dict) or set(raw) != _LOCK_KEYS:
        raise MalformedDocument(
            f"{label} holds selection_sha256, bundles, facet instances and standard modules; run `engine-module lock`;{OLDER_SHAPE_HINT}"
        )
    if not isinstance(raw["selection_sha256"], str) or not CONTENT_DIGEST_PATTERN.match(raw["selection_sha256"]):
        raise MalformedDocument(f"{label}: selection_sha256 is malformed; run `engine-module lock`")
    if not all(isinstance(raw[key], list) for key in ("modules", "bundles", "facet_instances")):
        raise MalformedDocument(f"{label}: bundles, facet instances and standard modules are lists; run `engine-module lock`")
    problems = [problem for position, entry in enumerate(raw["modules"], start=1) for problem in _locked_problems(entry, position)]
    problems += [problem for position, entry in enumerate(raw["bundles"], start=1) for problem in _locked_bundle_problems(entry, position)]
    problems += [
        problem
        for position, entry in enumerate(raw["facet_instances"], start=1)
        for problem in _locked_facet_instance_problems(entry, position)
    ]
    if problems:
        raise MalformedDocument(f"{label}: " + "; ".join(problems) + "; run `engine-module lock`")
    modules = tuple(LockedModule(**{key: entry[key] for key in _LOCKED_KEYS}) for entry in raw["modules"])
    bundles = tuple(LockedBundle(**{key: entry[key] for key in _LOCKED_BUNDLE_KEYS}) for entry in raw["bundles"])
    facet_instances = tuple(
        FacetInstanceInForce(
            facet_instance_slug=entry["facet_instance_slug"],
            facet_type_slug=entry["facet_type_slug"],
            defined_by=entry["defined_by"],
            selected=entry["selected"],
            from_bundle=entry["from_bundle"],
            asserted_by=tuple(entry["asserted_by"]),
        )
        for entry in raw["facet_instances"]
    )
    return Lock(selection_sha256=raw["selection_sha256"], modules=modules, bundles=bundles, facet_instances=facet_instances)


def render_lock(lock: Lock) -> str:
    document: dict[str, Any] = {
        "selection_sha256": lock.selection_sha256,
        "bundles": [
            {key: getattr(bundle, key) for key in _LOCKED_BUNDLE_KEYS}
            for bundle in sorted(lock.bundles, key=lambda bundle: bundle.bundle_slug)
        ],
        "facet_instances": [
            {key: list(getattr(instance, key)) if key == "asserted_by" else getattr(instance, key) for key in _LOCKED_FACET_INSTANCE_KEYS}
            for instance in sorted(lock.facet_instances, key=lambda instance: instance.facet_instance_slug)
        ],
        "modules": [
            {key: getattr(module, key) for key in _LOCKED_KEYS} for module in sorted(lock.modules, key=lambda module: module.module_slug)
        ],
    }
    return LOCK_HEADER + yaml.safe_dump(document, sort_keys=False, allow_unicode=True, width=1000)


def lock_staleness(selection: Selection, lock: Lock, digest: str, is_project: bool = False) -> list[str]:
    """Where the lock no longer matches the selection files it was written from (`digest`); empty when every pin is
    locked exactly as selected. Only those files decide: any other change in the repository, or a merge that leaves
    them as they were, leaves the lock in force. A project's lock also holds the root standard modules and bundles in force
    there, so only the root's lock must hold nothing else."""
    problems = []
    locked_bundles = {bundle.bundle_uuid: bundle for bundle in lock.bundles}
    for wanted in selection.bundles:
        bundle = locked_bundles.pop(wanted.bundle_uuid, None)
        expected_bundle = (wanted.bundle_slug, wanted.source_slug, selection.source(wanted.source_slug).url, wanted.rev)
        if bundle is None:
            problems.append(f"the bundle {wanted.bundle_slug} is selected but not locked")
        elif (bundle.bundle_slug, bundle.source_slug, bundle.url, bundle.rev) != expected_bundle:
            problems.append(f"the bundle {wanted.bundle_slug} is locked with a different slug, source or rev than selected")
    if not is_project:
        problems.extend(f"the bundle {bundle.bundle_slug} is locked but no longer selected" for bundle in locked_bundles.values())
    locked_by_uuid = {module.module_uuid: module for module in lock.modules}
    for selected in selection.modules:
        entry = locked_by_uuid.pop(selected.module_uuid, None)
        if entry is None:
            problems.append(f"{selected.module_slug} is selected but not locked")
            continue
        expected = (selected.module_slug, selected.source_slug, selection.source(selected.source_slug).url, selected.rev)
        if (entry.module_slug, entry.source_slug, entry.url, entry.rev) != expected:
            problems.append(f"{selected.module_slug} is locked with a different slug, source or rev than selected")
    if not is_project:
        problems.extend(
            f"{module.module_slug} is locked but no longer selected" for module in locked_by_uuid.values() if module.is_selected
        )
    if not problems and lock.selection_sha256 != digest:
        problems.append("a selection changed since the lock was written")
    return problems
