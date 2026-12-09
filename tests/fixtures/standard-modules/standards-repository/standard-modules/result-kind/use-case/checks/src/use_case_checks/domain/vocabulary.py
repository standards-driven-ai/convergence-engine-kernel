"""The definition's fixed vocabulary: part names and order, forms, field labels (definition.md § Parts to § Sources)."""

import re
from enum import StrEnum, auto


class PartForm(StrEnum):
    PARAGRAPH = auto()
    BULLETS = auto()
    TRIGGERS = auto()
    STEPS = auto()
    ENTRIES = auto()
    SOURCES = auto()


GOAL = "Goal"
ACTOR = "Actor"
ASSUMPTIONS = "Assumptions"
PRECONDITIONS = "Preconditions"
TRIGGERS = "Triggers"
MAIN_FLOW = "Main Flow"
ALTERNATIVE_FLOWS = "Alternative Flows"
ERROR_FLOWS = "Error Flows"
ACCEPTANCE_CRITERIA = "Acceptance Criteria"
QUALITY_CRITERIA = "Quality Criteria"
CONSTRAINTS = "Constraints"
OUT_OF_SCOPE = "Out of Scope"
OPEN_QUESTIONS = "Open Questions"
SOURCES = "Sources"

PART_FORMS: dict[str, PartForm] = {
    GOAL: PartForm.PARAGRAPH,
    ACTOR: PartForm.PARAGRAPH,
    ASSUMPTIONS: PartForm.BULLETS,
    PRECONDITIONS: PartForm.BULLETS,
    TRIGGERS: PartForm.TRIGGERS,
    MAIN_FLOW: PartForm.STEPS,
    ALTERNATIVE_FLOWS: PartForm.ENTRIES,
    ERROR_FLOWS: PartForm.ENTRIES,
    ACCEPTANCE_CRITERIA: PartForm.ENTRIES,
    QUALITY_CRITERIA: PartForm.ENTRIES,
    CONSTRAINTS: PartForm.ENTRIES,
    OUT_OF_SCOPE: PartForm.ENTRIES,
    OPEN_QUESTIONS: PartForm.ENTRIES,
    SOURCES: PartForm.SOURCES,
}
PART_ORDER: tuple[str, ...] = tuple(PART_FORMS)
PARTS_NEVER_NONE = frozenset({GOAL, ACTOR, TRIGGERS, MAIN_FLOW, ACCEPTANCE_CRITERIA, SOURCES})
NONE_MARKER = "None."

# Each part made of `###` entries: the pattern of its heading, capturing the identifier and the name, and the form as the
# definition writes it.
_NUMBER = r"[1-9]\d*"
ENTRY_HEADINGS: dict[str, tuple[re.Pattern[str], str]] = {
    ALTERNATIVE_FLOWS: (re.compile(rf"^(A{_NUMBER})\. (\S.*)$"), "### A{n}. {name}"),
    ERROR_FLOWS: (re.compile(rf"^(E{_NUMBER})\. (\S.*)$"), "### E{n}. {name}"),
    ACCEPTANCE_CRITERIA: (re.compile(rf"^(AC-{_NUMBER}): (\S.*)$"), "### AC-{n}: {short name}"),
    QUALITY_CRITERIA: (re.compile(rf"^(QC-{_NUMBER}): (\S.*)$"), "### QC-{n}: {short name}"),
    CONSTRAINTS: (re.compile(rf"^(C-{_NUMBER}): (\S.*)$"), "### C-{n}: {short name}"),
    OUT_OF_SCOPE: (re.compile(rf"^(OS-{_NUMBER}): (\S.*)$"), "### OS-{n}: {name}"),
    OPEN_QUESTIONS: (re.compile(rf"^(Q-{_NUMBER}): (\S.*)$"), "### Q-{n}: {question}"),
}

# A statement's closing source tags, such as ` [S1]` or ` [S1, S3]`.
_TAGS = rf"(?: \[(?P<tags>S{_NUMBER}(?:, S{_NUMBER})*)\])?"
TAGGED_TEXT = re.compile(rf"^(?P<text>.*?){_TAGS}$")
STEP_LINE = re.compile(rf"^(?P<number>\d+)\. (?P<text>\S.*?){_TAGS}$")
BULLET_LINE = re.compile(rf"^- (?P<text>\S.*?){_TAGS}$")
TRIGGER_LINE = re.compile(rf"^- \*\*(?P<identifier>T{_NUMBER})\*\* (?P<text>\S.*?){_TAGS}$")
SOURCE_LINE = re.compile(rf"^- \*\*(?P<identifier>S{_NUMBER})\*\* (?P<text>\S.*)$")
FIELD_LINE = re.compile(r"^- \*\*(?P<label>[^*]+?):?\*\*(?: (?P<value>\S.*))?$")
SOURCE_TAG = re.compile(rf"^S{_NUMBER}$")

FLOW_PARTS = (ALTERNATIVE_FLOWS, ERROR_FLOWS)
CRITERION_PARTS = (ACCEPTANCE_CRITERIA, QUALITY_CRITERIA)
MAIN = "Main"

BRANCHES_FROM = "Branches from"
REJOINS_AT = "Rejoins at"
ENDS = "Ends"
ENDS_VALUES = ("goal met", "goal not met")

GIVEN = "Given"
WHEN = "When"
THEN = "Then"
NOT = "Not"
COVERS = "Covers"
SOURCES_FIELD = "Sources"
ACCEPTANCE_FIELD_ORDER = (GIVEN, WHEN, THEN, NOT, COVERS, SOURCES_FIELD)
ACCEPTANCE_REQUIRED_FIELDS = (GIVEN, WHEN, THEN, COVERS, SOURCES_FIELD)
QUALITY_REQUIRED_FIELDS = (GIVEN, WHEN, THEN, SOURCES_FIELD)

CONSTRAINT_FIELDS = ("Constraint", "Reason", SOURCES_FIELD)
DEFERRAL_FIELDS = ("Target", "Reopens when", "Gap meanwhile", SOURCES_FIELD)

AFFECTS = "Affects"
SETTLES_IT = "Settles it"
QUESTION_FIELDS = (AFFECTS, SETTLES_IT)
AFFECTS_NOTHING = "None"
AFFECTABLE_PARTS = (GOAL, ACTOR, ASSUMPTIONS, PRECONDITIONS)

SOURCE_TYPES = ("request", "supplied-result", "ruling")
