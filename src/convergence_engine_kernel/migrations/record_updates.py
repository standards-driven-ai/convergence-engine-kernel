"""What a template update leaves to do in the records already written to it.

When a repository's copy of a kernel record template differs from the pinned kernel's, the kernel has updated the template.
The shape steps (migrations/steps.py) already make every mechanical change to every record, whatever the setting. What is
left needs judgement: a section the template now has, which a record may or may not need; a section it no longer has, whose
content must go somewhere; a field it now offers or no longer has. With `existing_records_follow_templates: in-the-same-run`,
`engine-migrate` lists these for each living record of the template's kind, for the session to apply before the pin move
is done. A sealed record is never listed: it is never edited.

Pure: takes texts, returns what changed and what is left to do.
"""

import re
from dataclasses import dataclass

from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.markdown import headings

_FIELD = re.compile(r"^#?\s*([a-z][a-z0-9_]*):")


@dataclass(frozen=True)
class TemplateChanges:
    sections_added: tuple[str, ...] = ()
    sections_removed: tuple[str, ...] = ()
    fields_added: tuple[str, ...] = ()  # front-matter keys and fields its guidance offers, new in the kernel's template
    fields_removed: tuple[str, ...] = ()

    @property
    def any(self) -> bool:
        return bool(self.sections_added or self.sections_removed or self.fields_added or self.fields_removed)


def _fields(front_matter: str | None) -> list[str]:
    """The fields a template names: its keys, and those its `#` guidance lines offer (`# field: …`)."""
    if front_matter is None:
        return []
    return list(dict.fromkeys(match.group(1) for line in front_matter.splitlines() if (match := _FIELD.match(line))))


def _added(new: list[str], old: list[str]) -> tuple[str, ...]:
    return tuple(item for item in new if item not in old)


def template_changes(copy_text: str, kernel_text: str) -> TemplateChanges:
    """How the kernel's template differs from the repository's copy of it, in the sections and fields it names."""
    copy, kernel = split_front_matter(copy_text), split_front_matter(kernel_text)
    copy_sections, kernel_sections = headings(copy.body, 2), headings(kernel.body, 2)
    copy_fields, kernel_fields = _fields(copy.front_matter_text), _fields(kernel.front_matter_text)
    return TemplateChanges(
        _added(kernel_sections, copy_sections),
        _added(copy_sections, kernel_sections),
        _added(kernel_fields, copy_fields),
        _added(copy_fields, kernel_fields),
    )


def record_work(record_text: str, changes: TemplateChanges) -> list[str]:
    """What a record written to the older template still needs, each item one judgement for the session to make."""
    split = split_front_matter(record_text)
    sections, fields = headings(split.body, 2), _fields(split.front_matter_text)
    work = [f"add § {section} where it applies: the template now has it" for section in changes.sections_added if section not in sections]
    work += [
        f"§ {section} is no longer in the template: move what it holds where the template now puts it"
        for section in changes.sections_removed
        if section in sections
    ]
    work += [f"set `{field}` where it applies: the template now offers it" for field in changes.fields_added if field not in fields]
    work += [
        f"`{field}` is no longer in the template: move what it holds where the template now puts it"
        for field in changes.fields_removed
        if field in fields
    ]
    return work
