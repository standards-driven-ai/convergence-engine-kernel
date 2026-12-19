"""What each setting means, from `registry:configuration-keys`: one table per section, under a heading naming it. Pure,
apart from reading the kernel's registry.

The registry is the one home of a key's description; `settings-keys.yaml` holds only what the resolver needs.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.kernel_data import read_kernel_file
from convergence_engine_kernel.markdown import headings, lines_outside_fences, section_text

CONFIGURATION_KEYS_REGISTRY = "registries/configuration-keys.md"
_COLUMNS = ("key", "values", "default", "description")


@dataclass(frozen=True)
class KeyDescription:
    values: str
    default: str
    description: str


def parse_descriptions(registry_text: str) -> dict[str, dict[str, KeyDescription]]:
    """Each section's keys, as its table describes them: a key written `parent.child` sits inside `parent`'s mapping."""
    body = split_front_matter(registry_text).body
    described: dict[str, dict[str, KeyDescription]] = {}
    for section in headings(body, 2):
        if section.endswith(".yaml"):
            continue  # a file that is not settings, such as `selected-modules.yaml`
        rows: dict[str, KeyDescription] = {}
        for line in lines_outside_fences(section_text(body, section, 2) or ""):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")] if line.startswith("|") else []
            if len(cells) == len(_COLUMNS) and len(cells[0]) > 2 and cells[0].startswith("`") and cells[0].endswith("`"):
                rows[cells[0][1:-1]] = KeyDescription(cells[1], cells[2], cells[3])
        described[section] = rows
    return described


def kernel_descriptions() -> Mapping[str, Mapping[str, KeyDescription]]:
    return parse_descriptions(read_kernel_file(CONFIGURATION_KEYS_REGISTRY))
