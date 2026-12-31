"""The friction-disclosure notice and the registry rows it is written from (guideline:configuration § Defaults That Add
Friction)."""

from convergence_engine_kernel.friction_notices import friction_disclosure_notice, states_friction_without_risk


class TestTheNotice:
    def test_it_names_the_step_the_setting_and_the_risk(self) -> None:
        notice = friction_disclosure_notice(
            "A commit dated in another zone is refused", "other.commit_timezone", "group-configuration.yaml", "dates disclose a zone"
        )
        assert notice == (
            "A commit dated in another zone is refused. This is a default: `other.commit_timezone` in `group-configuration.yaml` "
            "changes it. The risk of turning it off: dates disclose a zone."
        )

    def test_each_part_reaches_the_notice(self) -> None:
        first = friction_disclosure_notice("step one", "a.key", "one.yaml", "risk one")
        second = friction_disclosure_notice("step two", "b.key", "two.yaml", "risk two")
        assert all(part not in first for part in ("step two", "b.key", "two.yaml", "risk two"))
        assert all(part in second for part in ("step two", "b.key", "two.yaml", "risk two"))


class TestRowsStateTheRisk:
    def test_a_row_naming_its_friction_and_its_risk_passes(self) -> None:
        assert not states_friction_without_risk("Whether X. Friction: asking each time. The risk of turning it off: Y")

    def test_a_row_naming_its_friction_alone_is_found(self) -> None:
        assert states_friction_without_risk("Whether X. Friction: asking each time")

    def test_a_row_adding_no_friction_needs_no_risk(self) -> None:
        assert not states_friction_without_risk("Whether X is shown")
