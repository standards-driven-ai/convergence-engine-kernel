"""The Change record: its sign-off, a member's signature or the guardrail's pass, against what its paths require."""

import datetime
import uuid
from collections.abc import Callable, Mapping
from pathlib import Path, PurePosixPath
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.configuration import ResolvedSetting, read_configuration
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.grants.workspaces import WorkspaceRecords
from convergence_engine_kernel.identity import minted_on
from convergence_engine_kernel.lint.change_checks import (
    change_sign_off_findings,
    check_change_coverage,
    check_change_sign_offs,
    covers_records_problems,
    guardrail_passed_problems,
)
from convergence_engine_kernel.lint.checks import RecordSummary
from convergence_engine_kernel.lint.config import read_config
from convergence_engine_kernel.record_kinds import home_path, kernel_kinds
from convergence_engine_kernel.records.create import create_change
from convergence_engine_kernel.records.ratify import Ratification, ratify_record
from convergence_engine_kernel.review.sign_off import CHANGE_SIGNER, OWNERS_REVIEW_SETTINGS, SignOffRequirement
from convergence_engine_kernel.vocabularies import kernel_vocabularies
from tests.conftest import write_as_old_file, write_configuration
from tests.test_grants import (
    DELEGATE,
    DELEGATED_GRANT,
    DELEGATED_SLUG,
    GIVEN_MARK,
    ROOT_GRANT,
    ROOT_HOLDER,
    ROOT_MARK,
    ROOT_SLUG,
    SOURCE,
    WORKSPACE_IDENTITY,
    grant_text,
    member_text,
    run_lint,
    write,
)

PASSED = {"guardrails": ["hidden-choice"], "passed_at": "2026-12-07T11:36:00Z", "source": "https://example.invalid/pull/1"}
PERSON = SignOffRequirement("person", "policies/a.md", f"policies/{OWNERS_REVIEW_SETTINGS}")
NONE = SignOffRequirement("none", "notes/a.md", OWNERS_REVIEW_SETTINGS)
SIGNATURE = {"member_uuid": ROOT_HOLDER, "capability": "ratify-change"}


def ids(findings: list[Any]) -> list[str]:
    return [finding.check_id for finding in findings]


class TestGuardrailPassed:
    def test_a_well_formed_pass(self) -> None:
        assert guardrail_passed_problems(PASSED) == []
        assert guardrail_passed_problems({**PASSED, "passed_at": datetime.datetime(2026, 12, 7, 11, 36, tzinfo=datetime.UTC)}) == []

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ({"guardrails": ["hidden-choice"], "passed_at": "2026-12-07T11:36:00Z"}, "holds exactly"),
            ({**PASSED, "by": "an agent"}, "holds exactly"),
            ("passed", "holds exactly"),
            ({**PASSED, "guardrails": []}, "lists the slugs"),
            ({**PASSED, "guardrails": ["Hidden Choice"]}, "lists the slugs"),
            ({**PASSED, "passed_at": "2026-12-07T03:36:00-08:00"}, "in UTC"),
            ({**PASSED, "passed_at": "2026-12-07T11:36:00"}, "in UTC"),
            ({**PASSED, "passed_at": "2026-12-07"}, "in UTC"),
            ({**PASSED, "source": "somewhere"}, "source must be"),
        ],
    )
    def test_each_breach_is_named(self, value: Any, expected: str) -> None:
        problems = guardrail_passed_problems(value)
        assert len(problems) == 1 and expected in problems[0]


class TestSignOffAgainstTheRequirement:
    def test_a_signature_satisfies_either_requirement(self) -> None:
        assert change_sign_off_findings("c.md", {"ratified": SIGNATURE}, PERSON) == []
        assert change_sign_off_findings("c.md", {"ratified": SIGNATURE}, NONE) == []

    def test_a_pass_stands_in_only_where_no_signature_is_required(self) -> None:
        assert change_sign_off_findings("c.md", {"guardrail_passed": PASSED}, NONE) == []
        findings = change_sign_off_findings("c.md", {"guardrail_passed": PASSED}, PERSON)
        assert ids(findings) == ["CHANGE_SIGN_OFF"] and f"policies/{OWNERS_REVIEW_SETTINGS}" in findings[0].message

    def test_a_change_carries_one_sign_off_never_both(self) -> None:
        findings = change_sign_off_findings("c.md", {"ratified": SIGNATURE, "guardrail_passed": PASSED}, NONE)
        assert ids(findings) == ["CHANGE_SIGN_OFF"] and "carries one" in findings[0].message

    def test_a_malformed_pass_is_reported(self) -> None:
        assert ids(change_sign_off_findings("c.md", {"guardrail_passed": {**PASSED, "passed_at": "noon"}}, NONE)) == ["CHANGE_SIGN_OFF"]

    def test_a_change_with_neither_is_a_draft_saying_what_it_needs(self) -> None:
        required = change_sign_off_findings("c.md", {}, PERSON)
        optional = change_sign_off_findings("c.md", {}, NONE)
        assert ids(required) == ids(optional) == ["CHANGE_UNSIGNED"]
        assert "carries a member's signature." in required[0].message
        assert "a member's signature or guardrail_passed" in optional[0].message


def summary(path: str) -> RecordSummary:
    return RecordSummary(path, "change", "change", path.rsplit("/", 1)[1][:-3], "u")


def change_text(paths: list[str], sign_off: str = "") -> str:
    return f"---\nchange_uuid: u\nchanged_paths: {yaml.safe_dump(paths, default_flow_style=True).strip()}\n{sign_off}---\n"


def change_signer_in(root: Path, by_folder: Mapping[str, str]) -> Callable[[str], ResolvedSetting]:
    """Each path's `review.change_signer` as the settings resolve it, the owners' review settings of each folder of
    `by_folder` ("" for the root) setting it."""
    for folder, signer in by_folder.items():
        write_configuration(root, "review", {"change_signer": signer}, directory="group-managed", under=folder)
    settings = read_configuration(root)
    return lambda path: settings.get(CHANGE_SIGNER, path)


class TestCheckAcrossARepository:
    SIGNERS: Mapping[str, str] = {"": "none", "policies": "person"}
    PASS_LINE = f"guardrail_passed: {yaml.safe_dump(PASSED, default_flow_style=True).strip()}\n"

    def findings(self, root: Path, text: str, signers: Mapping[str, str] | None = None) -> list[Any]:
        change_signer = change_signer_in(root, self.SIGNERS if signers is None else signers)
        return check_change_sign_offs([summary("changes/c.md")], lambda _path: text, change_signer)

    def test_a_pass_is_enough_outside_the_signing_subtree(self, tmp_path: Path) -> None:
        assert self.findings(tmp_path, change_text(["notes/a.md"], self.PASS_LINE)) == []

    def test_a_change_across_subtrees_needs_a_signature_for_its_paths_that_require_one(self, tmp_path: Path) -> None:
        assert ids(self.findings(tmp_path, change_text(["notes/a.md", "policies/b.md"], self.PASS_LINE))) == ["CHANGE_SIGN_OFF"]

    def test_a_subtree_opting_out_lets_a_pass_stand_in_under_a_signing_root(self, tmp_path: Path) -> None:
        signers = {"": "person", "notes": "none"}
        assert self.findings(tmp_path, change_text(["notes/a.md"], self.PASS_LINE), signers) == []
        assert ids(self.findings(tmp_path, change_text(["src/a.py"], self.PASS_LINE), signers)) == ["CHANGE_SIGN_OFF"]

    def test_a_setting_that_cannot_be_resolved_is_reported(self, tmp_path: Path) -> None:
        findings = self.findings(tmp_path, change_text(["notes/a.md"], self.PASS_LINE), {"notes": "robot"})
        assert ids(findings) == ["CHANGE_SIGN_OFF"] and "cannot be resolved" in findings[0].message

    def test_other_kinds_are_left_alone(self, tmp_path: Path) -> None:
        other = RecordSummary("decisions/d.md", "decision", "decision", "d", "u")
        assert check_change_sign_offs([other], lambda _path: "", change_signer_in(tmp_path, self.SIGNERS)) == []


COVERED_UUID = "0193a1b2-0000-7000-8000-000000000001"


class TestCoversRecords:
    def test_well_formed_entries_pass(self) -> None:
        entries = [{"record_uuid": COVERED_UUID, "effect": "altered"}, {"record_uuid": COVERED_UUID, "effect": "corrected"}]
        assert covers_records_problems(entries) == []
        assert covers_records_problems([]) == []

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ({"record_uuid": COVERED_UUID, "effect": "altered"}, "is a list"),
            (["text"], "holds exactly record_uuid and effect"),
            ([{"record_uuid": COVERED_UUID}], "holds exactly record_uuid and effect"),
            ([{"record_uuid": COVERED_UUID, "effect": "altered", "extra": 1}], "holds exactly record_uuid and effect"),
            ([{"record_uuid": "not-a-uuid", "effect": "altered"}], "record_uuid is not a UUID"),
            ([{"record_uuid": COVERED_UUID, "effect": "rewritten"}], "effect is one of altered, corrected"),
        ],
    )
    def test_malformed_entries_are_named(self, value: Any, expected: str) -> None:
        problems = covers_records_problems(value)
        assert len(problems) == 1 and expected in problems[0]

    def test_only_changes_that_declare_coverage_are_checked(self) -> None:
        bad = "---\nchange_uuid: u\ncovers_records: [{record_uuid: x, effect: altered}]\n---\n"
        found = check_change_coverage([summary("changes/c.md")], lambda _path: bad)
        assert ids(found) == ["CHANGE_COVERS"] and found[0].path == "changes/c.md"
        assert check_change_coverage([summary("changes/c.md")], lambda _path: change_text(["a.md"])) == []
        other = RecordSummary("decisions/d.md", "decision", "decision", "d", "u")
        assert check_change_coverage([other], lambda _path: bad) == []


# A workspace whose root grant alone gives ratify-change: only its holder may sign a Change.

CHANGE_ROOT_STATEMENT = "  - {effect: allow, capabilities: [ratify-decision, ratify-change, grant-capability, raise-objection]}\n"
WORKSPACE_LINT = """governed_dirs: [members, grants, decisions, changes]
index_registries: {}
workspace_identity_file: workspace.yaml
scanned_suffixes: [".md", ".yaml"]
excluded_dirs: [".git"]
"""


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    root = tmp_path / "workspace"
    write_as_old_file(root, ".engine-lint.yaml", yaml.safe_load(WORKSPACE_LINT))
    write_configuration(root, "review", {"change_signer": "person"}, directory="group-managed")
    write_configuration(root, "review", {"change_signer": "none"}, directory="group-managed", under="notes")
    write(root, "workspace.yaml", WORKSPACE_IDENTITY)
    write(root, "members/founder.md", member_text(ROOT_HOLDER, "founder"))
    write(root, "members/editor.md", member_text(DELEGATE, "editor"))
    write(root, f"grants/{ROOT_SLUG}.md", grant_text(ROOT_GRANT, ROOT_SLUG, ROOT_HOLDER, "bootstrap", CHANGE_ROOT_STATEMENT, ROOT_MARK))
    delegated = "  - {effect: allow, capabilities: [ratify-decision], within: {concerns: [vocabulary]}}\n"
    write(root, f"grants/{DELEGATED_SLUG}.md", grant_text(DELEGATED_GRANT, DELEGATED_SLUG, DELEGATE, "granted", delegated, GIVEN_MARK))
    return root


def ratify(root: Path, record: str, ratification: Ratification) -> list[str]:
    kinds = kernel_kinds()
    result = ratify_record(
        root,
        record,
        ratification,
        read_config(root, kinds),
        kinds,
        kernel_vocabularies(kinds),
        lambda _uuid: WorkspaceRecords(unresolved="none"),
        {},
        None,
    )
    return list(result.warnings)


def time_ordered_uuid(day: datetime.date, number: int) -> str:
    """A version 7 UUID minted at noon UTC on `day`, told apart by `number`."""
    milliseconds = int(datetime.datetime(day.year, day.month, day.day, 12, tzinfo=datetime.UTC).timestamp() * 1000)
    return str(uuid.UUID(int=(milliseconds << 80) | number, version=7))


class TestDatedFolders:
    def test_a_version_7_uuid_names_the_utc_day_it_was_minted(self) -> None:
        assert minted_on(time_ordered_uuid(datetime.date(2026, 12, 8), 1)) == datetime.date(2026, 12, 8)
        assert minted_on("01a229f1-2800-7000-8000-000000000003") == datetime.date(2026, 11, 30)

    def test_a_change_is_found_in_its_days_folders_only(self) -> None:
        kinds = kernel_kinds()
        located = kinds.locate(PurePosixPath("changes/2026/12/08/a-change.md"))
        assert located is not None and located.kind.name == "change" and located.folder_day == datetime.date(2026, 12, 8)
        assert kinds.locate(PurePosixPath("changes/2026-12-08-a-change.md")) is None
        assert kinds.locate(PurePosixPath("changes/2026/12/a-change.md")) is None
        not_a_day = kinds.locate(PurePosixPath("changes/2026/02/30/a-change.md"))
        assert not_a_day is not None and not_a_day.in_dated_folders and not_a_day.folder_day is None

    def test_a_dated_home_needs_the_day(self) -> None:
        home = kernel_kinds()["change"].homes[-1]
        assert home_path(home, "a-change", datetime.date(2026, 1, 2)) == "changes/2026/01/02/a-change.md"
        with pytest.raises(ValueError, match="dated folders"):
            home_path(home, "a-change")


class TestAChangeInAWorkspace:
    DAY = datetime.date(2026, 12, 8)

    def create(self, root: Path, *paths: str, day: datetime.date = DAY) -> str:
        change = create_change(root, "a-change", "A change", ["vocabulary"], list(paths), mint=lambda: time_ordered_uuid(day, 1))
        return change.relative_to(root).as_posix()

    def test_a_new_change_lives_in_the_folders_of_the_day_its_uuid_was_minted(self, workspace: Path) -> None:
        assert self.create(workspace, "a.md", day=datetime.date(2027, 1, 31)) == "changes/2027/01/31/a-change.md"

    def test_a_change_in_another_days_folders_is_found(self, workspace: Path) -> None:
        path = self.create(workspace, "policies/a.md")
        moved = workspace / "changes/2026/12/09/a-change.md"
        moved.parent.mkdir(parents=True)
        (workspace / path).rename(moved)
        findings = run_lint(workspace)
        assert "DATED_FOLDER" in ids(findings) and "2026/12/08" in next(f.message for f in findings if f.check_id == "DATED_FOLDER")

    def test_a_change_with_a_standing_uuid_is_refused(self, workspace: Path) -> None:
        path = self.create(workspace, "policies/a.md")
        text = (workspace / path).read_text()
        (workspace / path).write_text(text.replace(time_ordered_uuid(self.DAY, 1), "6d4f6a0e-0000-4000-8000-000000000001"))
        assert "UUID_FORM" in ids(run_lint(workspace))

    def test_a_new_change_is_a_draft_saying_what_it_needs(self, workspace: Path) -> None:
        path = self.create(workspace, "policies/a.md")
        assert path == "changes/2026/12/08/a-change.md"
        findings = run_lint(workspace)
        assert ids(findings) == ["CHANGE_UNSIGNED"] and "carries a member's signature." in findings[0].message

    def test_the_holder_of_ratify_change_signs_it_and_it_lints_clean(self, workspace: Path) -> None:
        path = self.create(workspace, "policies/a.md")
        assert ratify(workspace, path, Ratification(ROOT_HOLDER, self.DAY, SOURCE, ROOT_GRANT)) == []
        assert "capability: ratify-change" in (workspace / path).read_text()
        assert run_lint(workspace) == []

    def test_a_member_without_ratify_change_cannot_sign_it(self, workspace: Path) -> None:
        path = self.create(workspace, "policies/a.md")
        before = (workspace / path).read_text()
        with pytest.raises(InvalidArgument, match="does not allow"):
            ratify(workspace, path, Ratification(DELEGATE, self.DAY, SOURCE, DELEGATED_GRANT))
        assert (workspace / path).read_text() == before

    def test_a_pass_stands_in_only_in_the_subtree_that_opted_out(self, workspace: Path) -> None:
        pass_line = f"guardrail_passed: {yaml.safe_dump(PASSED, default_flow_style=True).strip()}\n"
        path = self.create(workspace, "notes/a.md")
        text = (workspace / path).read_text()
        (workspace / path).write_text(text.replace("---\n\n#", pass_line + "---\n\n#", 1))
        assert run_lint(workspace) == []
        mixed = (workspace / path).read_text().replace("changed_paths: [notes/a.md]", "changed_paths: [notes/a.md, policies/b.md]")
        (workspace / path).write_text(mixed)
        assert ids(run_lint(workspace)) == ["CHANGE_SIGN_OFF"]

    def test_the_template_offers_both_sign_offs(self) -> None:
        template = (Path(__file__).resolve().parents[1] / "templates" / "records" / "change.template.md").read_text()
        assert "# ratified: {member_uuid:" in template and "capability: ratify-change" in template
        assert "# guardrail_passed: {guardrails: [hidden-choice], passed_at: YYYY-MM-DDTHH:MM:SSZ" in template
