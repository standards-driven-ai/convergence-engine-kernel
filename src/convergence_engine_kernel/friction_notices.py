"""The friction-disclosure notice a default that adds a step gives where the step is met (`guideline:configuration` §
Defaults That Add Friction). Pure."""


def friction_disclosure_notice(step: str, key: str, file: str, risk: str) -> str:
    """The notice: the step the default adds, the setting that changes it, and the risk of turning it off. `step` and
    `risk` are sentences without their closing full stop."""
    return f"{step}. This is a default: `{key}` in `{file}` changes it. The risk of turning it off: {risk}."


def states_friction_without_risk(description: str) -> bool:
    """Whether a configuration key's description names the step it adds (`Friction:`) but not the risk of turning it off
    (`The risk of`), from which the notice could not be written."""
    return "Friction:" in description and "The risk of" not in description
