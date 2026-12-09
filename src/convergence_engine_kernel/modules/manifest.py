"""A standard module's manifest (`module.yaml`): what the standard module is, how it is classified, and what it provides.

Pure: `manifest_problems` takes the parsed YAML and returns every problem; `parse_manifest` turns a manifest with none
into a `ModuleManifest`. A standard module is wherever its `module.yaml` is; its directory is named for its slug, and nothing
outside the standard module refers to it by path (`artifact-types/registry.md` § Standard Module Manifest).
"""

import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.migrations.steps import OLDER_SHAPE_HINT
from convergence_engine_kernel.record_kinds import SLUG_PATTERN

MANIFEST_FILE = "module.yaml"
SUPPORTED_PROVIDER_API_VERSIONS = frozenset({1})
SUPPORTED_CLOSED_QUESTION_API_VERSIONS = frozenset({1})
MODULE_UUID_VERSION = 4
VERSION_PATTERN = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
CHECK_ID_PATTERN = re.compile(r"^[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*$")
# A standard module that is superseded names its successor; a retired one was set aside with none.
ENDED_STANDINGS = frozenset({"superseded", "retired"})

_REQUIRED_KEYS = ("module_uuid", "module_slug", "module_name", "module_purpose", "standing")
_OPTIONAL_KEYS = (
    "module_publisher",
    "successor_module",
    "defines_result_kind",
    "supply_by_person_allowed",
    "fills_slots",
    "classifications",
    "provides_types",
    "fulfils_types",
    "requires",
    "retired_statements",
    "provides",
    "asserts_facets",
    "requires_facets",
    "conditional_parts",
)
# `classifications` holds the standard module's domains (lines of work) under this key; every other key is the
# sub-classification of one of those domains, named as the publisher's domain registry names it.
DOMAIN_KEY = "domain"
_PROVIDED_TYPE_KEYS = frozenset({"type_slug", "acting_engine_slugs"})
_FULFILMENT_KEYS = frozenset({"type_slug", "engine_slug"})
_OPTIONAL_FULFILMENT_KEYS = frozenset({"variant_slug"})
# A standard module is released at the tag `{module_slug}-{MAJOR.MINOR.PATCH}`; the version is read from the tag, never a file.
RELEASE_TAG_PATTERN = re.compile(r"^(?P<module_slug>[a-z0-9]+(?:-[a-z0-9]+)*)-(?P<version>(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*))$")
_REFERENCE_KEYS = frozenset({"module_uuid", "module_slug"})
_CONDITIONAL_PART_KEYS = frozenset({"facet_slug"})
_OPTIONAL_CONDITIONAL_PART_KEYS = frozenset({"cites_modules", "handling_variants"})
_HANDLING_VARIANT_KEYS = frozenset({"handling_variant_slug"})
_OPTIONAL_HANDLING_VARIANT_KEYS = frozenset({"default"})
_PROVIDES_KEYS = frozenset({"record_kinds", "templates", "check_providers", "closed_question_providers", "guardrails", "procedures"})
_PROVIDER_KEYS = frozenset({"provider_slug", "provider_api_version", "python_path", "entry_point", "check_ids"})
_CLOSED_QUESTION_PROVIDER_KEYS = frozenset(
    {"provider_slug", "provider_api_version", "python_path", "plan_entry_point", "conclude_entry_point", "check_ids"}
)
# `package.module:function`; the standard module is a file under the provider's python_path.
ENTRY_POINT_PATTERN = re.compile(r"^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*:[A-Za-z_]\w*$")


@dataclass(frozen=True)
class ModuleReference:
    """How anything outside a standard module names it: its UUID and its slug, never a path."""

    module_uuid: str
    module_slug: str

    def label(self) -> str:
        return f"{self.module_slug} ({self.module_uuid})"


@dataclass(frozen=True)
class CheckProviderDeclaration:
    provider_slug: str
    provider_api_version: int
    python_path: str  # module-relative directory the entry point is imported from
    entry_point: str  # `package.module:function`
    check_ids: tuple[str, ...]

    @property
    def import_name(self) -> str:
        return self.entry_point.partition(":")[0]

    @property
    def function_name(self) -> str:
        return self.entry_point.partition(":")[2]

    @property
    def program(self) -> str:
        """The module-relative file the entry point's standard module is read from."""
        return entry_point_program(self.python_path, self.entry_point)


def entry_point_program(python_path: str, entry_point: str) -> str:
    """The module-relative file an entry point's standard module is read from."""
    return str(PurePosixPath(python_path, *entry_point.partition(":")[0].split("."))) + ".py"


@dataclass(frozen=True)
class ClosedQuestionProviderDeclaration:
    """A standard module's closed-question guardrails: a planner that asks one yes-or-no question per item, and a conclusion that
    turns settled answers into findings (`artifact-types/registry.md` § Standard Module Manifest, Closed-question providers)."""

    provider_slug: str
    provider_api_version: int
    python_path: str
    plan_entry_point: str  # `package.module:function`
    conclude_entry_point: str
    check_ids: tuple[str, ...]

    @property
    def programs(self) -> tuple[str, ...]:
        return tuple(
            dict.fromkeys(entry_point_program(self.python_path, point) for point in (self.plan_entry_point, self.conclude_entry_point))
        )


@dataclass(frozen=True)
class ProvidedType:
    """A type value the standard module defines, and the engines that must act on it wherever it is used."""

    type_slug: str
    acting_engine_slugs: tuple[str, ...]


@dataclass(frozen=True)
class TypeFulfilment:
    """A type value the standard module says how to build, for one engine, and for one variant where two could differ."""

    type_slug: str
    engine_slug: str
    variant_slug: str | None = None


@dataclass(frozen=True)
class HandlingVariant:
    """One of a standard module's alternative conditional parts for one facet; one per facet is the default."""

    handling_variant_slug: str
    default: bool = False


@dataclass(frozen=True)
class ConditionalParts:
    """A facet the standard module has conditional parts for (`artifact-types/registry.md` § Facets and Conditional Parts):
    the standard modules its parts cite, which must be in force with the facet, and its handling variants, if any."""

    facet_slug: str
    cites_modules: tuple[ModuleReference, ...] = ()
    handling_variants: tuple[HandlingVariant, ...] = ()

    @property
    def default_handling_variant(self) -> str | None:
        return next((variant.handling_variant_slug for variant in self.handling_variants if variant.default), None)

    @property
    def handling_variant_slugs(self) -> tuple[str, ...]:
        return tuple(variant.handling_variant_slug for variant in self.handling_variants)


@dataclass(frozen=True)
class ModuleManifest:
    module_uuid: str
    module_slug: str
    module_name: str
    module_purpose: str
    standing: str
    successor_module: ModuleReference | None
    defines_result_kind: str | None
    fills_slots: tuple[str, ...]  # the jobs this standard does; how many may fill one is the slot's cardinality
    classifications: tuple[tuple[str, tuple[str, ...]], ...]  # (`domain` or a sub-classification, its values), as written
    requires: tuple[ModuleReference, ...]
    record_kinds: str | None  # module-relative path of its record-kinds declaration
    templates: tuple[str, ...]
    check_providers: tuple[CheckProviderDeclaration, ...]
    guardrails: tuple[str, ...]
    provides_types: tuple[ProvidedType, ...] = ()
    fulfils_types: tuple[TypeFulfilment, ...] = ()
    retired_statements: tuple[str, ...] = ()  # statement identifiers' words, retired and never reused
    closed_question_providers: tuple[ClosedQuestionProviderDeclaration, ...] = ()
    procedures: tuple[str, ...] = ()  # module-relative paths of the procedures it ships, each `{procedure_slug}.yaml`
    asserts_facets: tuple[str, ...] = ()  # facets that selecting it puts in force
    requires_facets: tuple[str, ...] = ()  # facets that must be in force wherever it is
    conditional_parts: tuple[ConditionalParts, ...] = ()

    @property
    def named_facets(self) -> tuple[str, ...]:
        """Every facet the manifest names, each once, in the order written."""
        named = [*self.asserts_facets, *self.requires_facets, *(entry.facet_slug for entry in self.conditional_parts)]
        return tuple(dict.fromkeys(named))

    def conditional_parts_for(self, facet_slug: str) -> ConditionalParts | None:
        return next((entry for entry in self.conditional_parts if entry.facet_slug == facet_slug), None)

    @property
    def check_ids(self) -> tuple[str, ...]:
        """Every check ID its providers declare, lint and closed-question alike, each once."""
        declared = [provider.check_ids for provider in self.check_providers]
        declared += [provider.check_ids for provider in self.closed_question_providers]
        return tuple(dict.fromkeys(check_id for check_ids in declared for check_id in check_ids))

    @property
    def reference(self) -> ModuleReference:
        return ModuleReference(self.module_uuid, self.module_slug)

    @property
    def domains(self) -> tuple[str, ...]:
        """The lines of work the standard governs; none when it holds in every line of work."""
        return dict(self.classifications).get(DOMAIN_KEY, ())

    @property
    def variants(self) -> frozenset[str]:
        """Every value of its domains' sub-classifications (its ecosystems, say); none when it is general within them."""
        return frozenset(value for key, values in self.classifications if key != DOMAIN_KEY for value in values)

    def provided_paths(self) -> tuple[str, ...]:
        """Every file the manifest says the standard module holds."""
        kinds = (self.record_kinds,) if self.record_kinds else ()
        programs = tuple(provider.program for provider in self.check_providers) + tuple(
            program for provider in self.closed_question_providers for program in provider.programs
        )
        return (*kinds, *self.templates, *programs, *self.guardrails, *self.procedures)


def _is_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and "\n" not in value


def _is_slug(value: Any) -> bool:
    return isinstance(value, str) and bool(SLUG_PATTERN.match(value))


def is_module_relative_path(value: Any) -> bool:
    """A path inside the module: relative, forward slashes, never leaving it."""
    if not isinstance(value, str) or not value or "\\" in value:
        return False
    path = PurePosixPath(value)
    return not path.is_absolute() and ".." not in path.parts and "." not in path.parts and value == path.as_posix()


def reference_problem(value: Any) -> str | None:
    if not isinstance(value, dict) or set(value) != _REFERENCE_KEYS:
        return "names a standard module by exactly module_uuid and module_slug"
    if uuid_version(value["module_uuid"]) != MODULE_UUID_VERSION:
        return f"module_uuid must be a lowercase version {MODULE_UUID_VERSION} UUID"
    if not _is_slug(value["module_slug"]):
        return "module_slug is lowercase words joined by hyphens"
    return None


def _path_list_problems(value: Any, where: str) -> list[str]:
    if not isinstance(value, list) or not all(is_module_relative_path(item) for item in value):
        return [f"{where} is a list of paths inside the standard module"]
    return [] if len(set(value)) == len(value) else [f"{where} lists each path once"]


def _provider_problems(
    value: Any,
    position: int,
    list_key: str = "check_providers",
    keys: frozenset[str] = _PROVIDER_KEYS,
    entry_points: tuple[str, ...] = ("entry_point",),
    api_versions: frozenset[int] = SUPPORTED_PROVIDER_API_VERSIONS,
) -> list[str]:
    where = f"provides.{list_key} entry {position}"
    if not isinstance(value, dict) or set(value) != keys:
        return [f"{where} holds exactly {', '.join(sorted(keys))}"]
    problems = []
    if not _is_slug(value["provider_slug"]):
        problems.append(f"{where}: provider_slug is lowercase words joined by hyphens")
    if value["provider_api_version"] not in api_versions:
        problems.append(f"{where}: provider_api_version must be one of {sorted(api_versions)}")
    if not is_module_relative_path(value["python_path"]):
        problems.append(f"{where}: python_path is a directory inside the standard module")
    for key in entry_points:
        if not isinstance(value[key], str) or not ENTRY_POINT_PATTERN.match(value[key]):
            problems.append(f"{where}: {key} is `package.module:function`")
    check_ids = value["check_ids"]
    if (
        not isinstance(check_ids, list)
        or not check_ids
        or not all(isinstance(item, str) and CHECK_ID_PATTERN.match(item) for item in check_ids)
    ):
        problems.append(f"{where}: check_ids is a non-empty list of upper-case check IDs")
    elif len(set(check_ids)) != len(check_ids):
        problems.append(f"{where}: check_ids lists each ID once")
    return problems


def _provides_problems(value: Any) -> list[str]:
    if not isinstance(value, dict) or not set(value) <= _PROVIDES_KEYS:
        return [f"provides holds only {', '.join(sorted(_PROVIDES_KEYS))}"]
    problems = []
    if "record_kinds" in value and not is_module_relative_path(value["record_kinds"]):
        problems.append("provides.record_kinds is the path of the standard module's record-kinds declaration")
    for key in ("templates", "guardrails", "procedures"):
        if key in value:
            problems.extend(_path_list_problems(value[key], f"provides.{key}"))
    if isinstance(value.get("procedures"), list) and not all(str(item).endswith(".yaml") for item in value["procedures"]):
        problems.append("provides.procedures names each procedure's YAML file, `{procedure_slug}.yaml`")
    providers = value.get("check_providers", [])
    closed_question_providers = value.get("closed_question_providers", [])
    for key, listed in (("check_providers", providers), ("closed_question_providers", closed_question_providers)):
        if not isinstance(listed, list):
            return [*problems, f"provides.{key} is a list"]
    for position, provider in enumerate(providers, start=1):
        problems.extend(_provider_problems(provider, position))
    for position, provider in enumerate(closed_question_providers, start=1):
        problems.extend(
            _provider_problems(
                provider,
                position,
                "closed_question_providers",
                _CLOSED_QUESTION_PROVIDER_KEYS,
                ("plan_entry_point", "conclude_entry_point"),
                SUPPORTED_CLOSED_QUESTION_API_VERSIONS,
            )
        )
    for key, listed in (("check_providers", providers), ("closed_question_providers", closed_question_providers)):
        slugs = [provider.get("provider_slug") for provider in listed if isinstance(provider, dict)]
        if len(set(slugs)) != len(slugs):
            problems.append(f"provides.{key} names each provider_slug once")
    check_ids = [
        check_id
        for provider in [*providers, *closed_question_providers]
        if isinstance(provider, dict) and isinstance(provider.get("check_ids"), list)
        for check_id in dict.fromkeys(item for item in provider["check_ids"] if isinstance(item, str))
    ]
    if len(set(check_ids)) != len(check_ids):
        problems.append("a check ID is declared by one provider of the standard module")
    return problems


def _identity_problems(raw: dict[str, Any], standings: frozenset[str]) -> list[str]:
    problems = []
    if uuid_version(raw["module_uuid"]) != MODULE_UUID_VERSION:
        problems.append(f"module_uuid must be a lowercase version {MODULE_UUID_VERSION} UUID, minted by engine-record mint-uuid standing")
    if not _is_slug(raw["module_slug"]):
        problems.append("module_slug is lowercase words joined by hyphens")
    for key in ("module_name", "module_purpose"):
        if not _is_text(raw[key]):
            problems.append(f"{key} is one line of text")
    if raw["standing"] not in standings:
        problems.append(f"standing is one of registry:standings ({', '.join(sorted(standings))})")
    return problems


def _succession_problems(raw: dict[str, Any]) -> list[str]:
    successor = raw.get("successor_module")
    if raw["standing"] == "superseded":
        found = reference_problem(successor)
        return [f"a superseded standard module names its successor_module, which {found}"] if found else []
    return ["only a superseded standard module names a successor_module"] if successor is not None else []


def _slot_problems(slots: Any) -> list[str]:
    if not isinstance(slots, list) or not slots or not all(_is_slug(slot) for slot in slots):
        return ["fills_slots is a non-empty list of slot slugs"]
    return [] if len(set(slots)) == len(slots) else ["fills_slots names each slot once"]


def _distinct_slugs(value: Any) -> bool:
    return isinstance(value, list) and bool(value) and all(_is_slug(item) for item in value) and len(set(value)) == len(value)


def _classification_problems(value: Any) -> list[str]:
    if not isinstance(value, dict) or not value or not all(_is_slug(key) for key in value):
        return ["classifications maps `domain`, and each of its domains' sub-classifications, to its values"]
    problems = [
        f"classifications.{key} is a non-empty list of distinct slugs" for key, values in value.items() if not _distinct_slugs(values)
    ]
    if DOMAIN_KEY not in value:
        problems.append("classifications names a sub-classification only beside the `domain` it belongs to")
    return problems


def _provided_type_problems(value: Any) -> list[str]:
    if not isinstance(value, list) or not value:
        return ["provides_types is a non-empty list of {type_slug, acting_engine_slugs}"]
    problems = []
    for position, entry in enumerate(value, start=1):
        where = f"provides_types entry {position}"
        if not isinstance(entry, dict) or set(entry) != _PROVIDED_TYPE_KEYS:
            problems.append(f"{where} holds exactly type_slug and acting_engine_slugs")
        elif not _is_slug(entry["type_slug"]) or not _distinct_slugs(entry["acting_engine_slugs"]):
            problems.append(f"{where}: type_slug is a slug, and acting_engine_slugs a non-empty list of distinct engine slugs")
    slugs = [entry.get("type_slug") for entry in value if isinstance(entry, dict)]
    return problems if len(set(slugs)) == len(slugs) else [*problems, "provides_types names each type once"]


def _fulfilment_problems(value: Any, variants: frozenset[str]) -> list[str]:
    if not isinstance(value, list) or not value:
        return ["fulfils_types is a non-empty list of {type_slug, engine_slug, variant_slug}, the last optional"]
    problems = []
    keys = []
    for position, entry in enumerate(value, start=1):
        where = f"fulfils_types entry {position}"
        if not isinstance(entry, dict) or not _FULFILMENT_KEYS <= set(entry) <= _FULFILMENT_KEYS | _OPTIONAL_FULFILMENT_KEYS:
            problems.append(f"{where} holds type_slug and engine_slug, and optionally variant_slug")
            continue
        if not _is_slug(entry["type_slug"]) or not _is_slug(entry["engine_slug"]):
            problems.append(f"{where}: type_slug and engine_slug are slugs")
        variant = entry.get("variant_slug")
        if variant is not None and variant not in variants:
            problems.append(f"{where}: variant_slug {variant} is not one of the standard module's own classifications")
        keys.append((entry["type_slug"], entry["engine_slug"], variant))
    return problems if len(set(keys)) == len(keys) else [*problems, "fulfils_types names each type, engine and variant once"]


def _facet_list_problems(value: Any, key: str) -> list[str]:
    return [] if _distinct_slugs(value) else [f"{key} is a non-empty list of distinct facet slugs"]


def _handling_variant_problems(value: Any, where: str) -> list[str]:
    if not isinstance(value, list) or len(value) < 2:
        return [f"{where}: handling_variants lists at least two {{handling_variant_slug, default}}"]
    problems = []
    for position, variant in enumerate(value, start=1):
        keys = set(variant) if isinstance(variant, dict) else set()
        if not isinstance(variant, dict) or not _HANDLING_VARIANT_KEYS <= keys <= _HANDLING_VARIANT_KEYS | _OPTIONAL_HANDLING_VARIANT_KEYS:
            problems.append(f"{where}: handling variant {position} holds handling_variant_slug, and optionally default")
        elif not _is_slug(variant["handling_variant_slug"]) or not isinstance(variant.get("default", False), bool):
            problems.append(f"{where}: handling variant {position}: handling_variant_slug is a slug and default is true or false")
    slugs = [variant.get("handling_variant_slug") for variant in value if isinstance(variant, dict)]
    if len(set(slugs)) != len(slugs):
        problems.append(f"{where}: handling_variants names each handling variant once")
    defaults = [variant for variant in value if isinstance(variant, dict) and variant.get("default") is True]
    if len(defaults) != 1:
        problems.append(f"{where}: exactly one handling variant is the default")
    return problems


def _conditional_part_problems(value: Any, module_uuid: Any) -> list[str]:
    if not isinstance(value, list) or not value:
        return ["conditional_parts is a non-empty list of {facet_slug, cites_modules, handling_variants}, the last two optional"]
    problems = []
    for position, entry in enumerate(value, start=1):
        where = f"conditional_parts entry {position}"
        keys = set(entry) if isinstance(entry, dict) else set()
        if not isinstance(entry, dict) or not _CONDITIONAL_PART_KEYS <= keys <= _CONDITIONAL_PART_KEYS | _OPTIONAL_CONDITIONAL_PART_KEYS:
            problems.append(f"{where} holds facet_slug, and optionally cites_modules and handling_variants")
            continue
        if not _is_slug(entry["facet_slug"]):
            problems.append(f"{where}: facet_slug is a slug")
        if "cites_modules" in entry:
            cited = entry["cites_modules"]
            if not isinstance(cited, list) or not cited:
                problems.append(f"{where}: cites_modules is a non-empty list of standard modules, each by module_uuid and module_slug")
            else:
                problems += [
                    f"{where}: cites_modules entry {number} {found}"
                    for number, item in enumerate(cited, 1)
                    if (found := reference_problem(item))
                ]
                uuids = [item.get("module_uuid") for item in cited if isinstance(item, dict)]
                if module_uuid in uuids:
                    problems.append(f"{where}: a conditional part cites its own standard module without naming it in cites_modules")
                if len(set(uuids)) != len(uuids):
                    problems.append(f"{where}: cites_modules names each standard module once")
        if "handling_variants" in entry:
            problems.extend(_handling_variant_problems(entry["handling_variants"], where))
    facets = [entry.get("facet_slug") for entry in value if isinstance(entry, dict)]
    return problems if len(set(facets)) == len(facets) else [*problems, "conditional_parts names each facet once"]


def _facet_problems(raw: dict[str, Any]) -> list[str]:
    problems = []
    for key in ("asserts_facets", "requires_facets"):
        if key in raw:
            problems.extend(_facet_list_problems(raw[key], key))
    if "conditional_parts" in raw:
        problems.extend(_conditional_part_problems(raw["conditional_parts"], raw.get("module_uuid")))
    asserted, required = raw.get("asserts_facets", []), raw.get("requires_facets", [])
    if isinstance(asserted, list) and isinstance(required, list):
        both = sorted(set(map(str, asserted)) & set(map(str, required)))
        if both:
            problems.append(f"a standard module that asserts a facet does not also require it ({', '.join(both)})")
    return problems


def manifest_problems(raw: Any, standings: frozenset[str]) -> list[str]:
    """Every problem with a parsed `module.yaml`; `standings` is registry:standings."""
    if not isinstance(raw, dict):
        return ["a standard module manifest is a YAML mapping"]
    missing = [key for key in _REQUIRED_KEYS if key not in raw]
    unknown = sorted(set(raw) - set(_REQUIRED_KEYS) - set(_OPTIONAL_KEYS))
    if missing or unknown:
        hint = f";{OLDER_SHAPE_HINT}" if unknown else ""
        return [f"missing keys {missing or 'none'}; unknown keys {unknown or 'none'}{hint}"]
    problems = [*_identity_problems(raw, standings), *_succession_problems(raw)]
    publisher = raw.get("module_publisher")
    if publisher is not None and not _is_slug(publisher):
        problems.append("module_publisher is reserved: null, or the publisher's slug")
    if "defines_result_kind" in raw and not _is_slug(raw["defines_result_kind"]):
        problems.append("defines_result_kind is the result kind's slug")
    if "supply_by_person_allowed" in raw and ("defines_result_kind" not in raw or not isinstance(raw["supply_by_person_allowed"], bool)):
        problems.append("supply_by_person_allowed is true or false, and only beside defines_result_kind")
    if "fills_slots" in raw:
        problems.extend(_slot_problems(raw["fills_slots"]))
    variants: frozenset[str] = frozenset()
    if "classifications" in raw:
        classification_problems = _classification_problems(raw["classifications"])
        problems.extend(classification_problems)
        if not classification_problems:
            variants = frozenset(value for key, values in raw["classifications"].items() if key != DOMAIN_KEY for value in values)
    if "provides_types" in raw:
        problems.extend(_provided_type_problems(raw["provides_types"]))
    if "fulfils_types" in raw:
        problems.extend(_fulfilment_problems(raw["fulfils_types"], variants))
    if "retired_statements" in raw and not _distinct_slugs(raw["retired_statements"]):
        problems.append("retired_statements is a non-empty list of distinct statement words")
    requires = raw.get("requires", [])
    if not isinstance(requires, list):
        problems.append("requires is a list of standard modules, each by module_uuid and module_slug")
    else:
        for position, entry in enumerate(requires, start=1):
            found = reference_problem(entry)
            if found:
                problems.append(f"requires entry {position} {found}")
        uuids = [entry.get("module_uuid") for entry in requires if isinstance(entry, dict)]
        if raw["module_uuid"] in uuids:
            problems.append("a standard module does not require itself")
        if len(set(uuids)) != len(uuids):
            problems.append("requires names each standard module once")
    if "provides" in raw:
        problems.extend(_provides_problems(raw["provides"]))
    problems.extend(_facet_problems(raw))
    return problems


def _reference(raw: dict[str, Any]) -> ModuleReference:
    return ModuleReference(raw["module_uuid"], raw["module_slug"])


def parse_manifest(raw: dict[str, Any]) -> ModuleManifest:
    """A manifest from YAML that `manifest_problems` has passed."""
    provides = raw.get("provides", {})
    return ModuleManifest(
        module_uuid=raw["module_uuid"],
        module_slug=raw["module_slug"],
        module_name=raw["module_name"],
        module_purpose=raw["module_purpose"],
        standing=raw["standing"],
        successor_module=_reference(raw["successor_module"]) if raw.get("successor_module") else None,
        defines_result_kind=raw.get("defines_result_kind"),
        fills_slots=tuple(raw.get("fills_slots", [])),
        classifications=tuple((key, tuple(values)) for key, values in raw.get("classifications", {}).items()),
        requires=tuple(_reference(entry) for entry in raw.get("requires", [])),
        record_kinds=provides.get("record_kinds"),
        templates=tuple(provides.get("templates", [])),
        check_providers=tuple(
            CheckProviderDeclaration(
                provider_slug=entry["provider_slug"],
                provider_api_version=entry["provider_api_version"],
                python_path=entry["python_path"],
                entry_point=entry["entry_point"],
                check_ids=tuple(entry["check_ids"]),
            )
            for entry in provides.get("check_providers", [])
        ),
        guardrails=tuple(provides.get("guardrails", [])),
        closed_question_providers=tuple(
            ClosedQuestionProviderDeclaration(
                provider_slug=entry["provider_slug"],
                provider_api_version=entry["provider_api_version"],
                python_path=entry["python_path"],
                plan_entry_point=entry["plan_entry_point"],
                conclude_entry_point=entry["conclude_entry_point"],
                check_ids=tuple(entry["check_ids"]),
            )
            for entry in provides.get("closed_question_providers", [])
        ),
        provides_types=tuple(
            ProvidedType(entry["type_slug"], tuple(entry["acting_engine_slugs"])) for entry in raw.get("provides_types", [])
        ),
        fulfils_types=tuple(
            TypeFulfilment(entry["type_slug"], entry["engine_slug"], entry.get("variant_slug")) for entry in raw.get("fulfils_types", [])
        ),
        retired_statements=tuple(raw.get("retired_statements", [])),
        procedures=tuple(provides.get("procedures", [])),
        asserts_facets=tuple(raw.get("asserts_facets", [])),
        requires_facets=tuple(raw.get("requires_facets", [])),
        conditional_parts=tuple(
            ConditionalParts(
                facet_slug=entry["facet_slug"],
                cites_modules=tuple(_reference(item) for item in entry.get("cites_modules", [])),
                handling_variants=tuple(
                    HandlingVariant(variant["handling_variant_slug"], variant.get("default", False))
                    for variant in entry.get("handling_variants", [])
                ),
            )
            for entry in raw.get("conditional_parts", [])
        ),
    )


def release_version(module_slug: str, rev: str) -> str | None:
    """The version a standard module's release tag carries; None for a commit, or a tag that is not this standard module's release."""
    match = RELEASE_TAG_PATTERN.match(rev)
    return match.group("version") if match and match.group("module_slug") == module_slug else None
