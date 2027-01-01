"""The kernel's vocabularies, read from their registries, as one value checks read values against."""

from collections.abc import Mapping
from dataclasses import dataclass

from convergence_engine_kernel.kernel_data import read_vocabulary
from convergence_engine_kernel.record_kinds import RecordKinds, kernel_kinds


@dataclass(frozen=True)
class Vocabularies:
    """The values of each vocabulary registry, by its slug."""

    values: Mapping[str, frozenset[str]]

    def of(self, registry_slug: str) -> frozenset[str]:
        return self.values.get(registry_slug, frozenset())


CAPABILITIES_VOCABULARY = "capabilities"
UNDECLARED_VOCABULARIES = ("battery-modes", CAPABILITIES_VOCABULARY, "grant-effects", "grant-scopes")


def kernel_vocabularies(kinds: RecordKinds | None = None) -> Vocabularies:
    """Every vocabulary the kinds name, the run log's battery modes, and the vocabularies a grant's statements use."""
    kinds = kinds or kernel_kinds()
    slugs = {field.vocabulary for kind in kinds.kinds for field in kind.fields if field.vocabulary} | set(UNDECLARED_VOCABULARIES)
    return Vocabularies({slug: read_vocabulary(slug) for slug in sorted(slugs)})
