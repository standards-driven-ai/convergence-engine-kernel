"""A ratified document's mark names each commit that corrected its text (`corrected_in`), and keeps holding only when that
commit's Change covers the document as a correction (`guideline:members-and-grants` § Ratifying a Record, 4)."""

import subprocess
from pathlib import Path

import pytest

from convergence_engine_kernel.change_trailers.git import sealing_commit
from convergence_engine_kernel.documents.ratify import record_correction
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.lint.checks import DocumentSummary, mark_problems
from convergence_engine_kernel.lint.findings import CHECK_IDS
from convergence_engine_kernel.lint.mark_corrections import (
    check_mark_corrections,
    correction_problem,
    corrections_shape_problem,
)
from convergence_engine_kernel.versions.change_records import ChangeDeclaration, CoveredDocument, change_record_folder
from convergence_engine_kernel.versions.history import HistoryUnavailable
from convergence_engine_kernel.yaml_loading import load_yaml

DECISION_UUID = "3b1a8c52-6f0e-4d3a-9c1e-7a2b5d4e6f01"
OTHER_UUID = "8d2c4e6f-1a3b-4c5d-8e7f-9a0b1c2d3e4f"
MEMBER_UUID = "d34b098e-07cd-4331-9010-6bf509f0f0dc"
CORRECTING_CHANGE = "01a2a000-0000-7000-8000-0000000000c1"
ALTERING_CHANGE = "01a2a000-0000-7000-8000-0000000000a1"
DECISION_PATH = "decisions/2026/12/2026-12-31-a-ruling.md"
MARK = f'{{member_uuid: {MEMBER_UUID}, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:54:54Z"}}'
IDENTITY = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]


def a_decision(body: str, mark: str | None = MARK) -> str:
    ratified = f"ratified: {mark}\n" if mark is not None else ""
    header = f'---\ndecision_uuid: {DECISION_UUID}\ndecision_slug: 2026-12-31-a-ruling\ntitle: "A ruling"\n{ratified}---\n'
    return f"{header}\n# A ruling\n\n{body}\n"


def a_change(change_uuid: str, effect: str) -> str:
    return (
        f'---\nchange_uuid: {change_uuid}\nchange_slug: fix\ntitle: "Fix"\n'
        f"covers_documents: [{{document_uuid: {DECISION_UUID}, effect: {effect}}}]\n---\n\n# Fix\n"
    )


def git(root: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(root), *IDENTITY, *arguments], check=True, capture_output=True, text=True).stdout.strip()


def write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def commit(root: Path, message: str, change_uuid: str | None) -> str:
    git(root, "add", "-A")
    trailer = f"\n\nChange-UUID: {change_uuid}" if change_uuid else ""
    git(root, "commit", "-q", "-m", message + trailer)
    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def marked(tmp_path: Path) -> Path:
    """A ruling on the default branch, and a request's branch opening the Changes that may edit it."""
    git(tmp_path, "init", "-q", "-b", "main")
    write(tmp_path, DECISION_PATH, a_decision("The ruling, with a typo: teh."))
    commit(tmp_path, "the ruling, marked", None)
    git(tmp_path, "checkout", "-q", "-b", "request")
    write(tmp_path, f"{change_record_folder(CORRECTING_CHANGE)}/fix.md", a_change(CORRECTING_CHANGE, "corrected"))
    write(tmp_path, f"{change_record_folder(ALTERING_CHANGE)}/alter.md", a_change(ALTERING_CHANGE, "altered"))
    commit(tmp_path, "the Changes", None)
    return tmp_path


def merge_into_main(root: Path) -> None:
    """Merge the request's branch into the default branch by merge commit, and open a later branch from there."""
    git(root, "checkout", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "-m", "merge the request", "request")
    git(root, "checkout", "-q", "-b", "later")


def correct(root: Path, change_uuid: str | None, body: str = "The ruling, with the typo fixed: the.") -> str:
    """Rewrite the ruling's body, keeping its header and mark as they stand."""
    path = root / DECISION_PATH
    header, _, _ = path.read_text(encoding="utf-8").partition("# A ruling")
    path.write_text(f"{header}# A ruling\n\n{body}\n", encoding="utf-8")
    return commit(root, "correct the ruling", change_uuid)


def with_corrections(root: Path, *commits: str) -> None:
    path = root / DECISION_PATH
    named = ", ".join(commits)
    path.write_text(path.read_text(encoding="utf-8").replace('01:54:54Z"}', f'01:54:54Z", corrected_in: [{named}]}}'), encoding="utf-8")


def summary_of(root: Path) -> DocumentSummary:
    text = (root / DECISION_PATH).read_text(encoding="utf-8")
    mark_text = next(line for line in text.splitlines() if line.startswith("ratified:"))
    mark = load_yaml(mark_text)["ratified"]
    return DocumentSummary(
        path=DECISION_PATH, kind_name="decision", cited_as="decision", slug="2026-12-31-a-ruling", document_uuid=DECISION_UUID, mark=mark
    )


def declarations(*entries: tuple[str, str, str]) -> dict[str, ChangeDeclaration]:
    found: dict[str, ChangeDeclaration] = {}
    for change_uuid, document_uuid, effect in entries:
        held = found.get(change_uuid, ChangeDeclaration(change_uuid, ()))
        found[change_uuid] = ChangeDeclaration(change_uuid, (*held.covered, CoveredDocument(document_uuid, effect)))
    return found


class TestTheShapeOfCorrections:
    def test_a_list_of_distinct_full_commits_is_well_formed(self) -> None:
        assert corrections_shape_problem(["a" * 40, "b" * 40]) is None

    @pytest.mark.parametrize("value", [[], "a" * 40, ["a" * 12], ["A" * 40], [40], None])
    def test_anything_else_is_refused(self, value: object) -> None:
        assert corrections_shape_problem(value) is not None

    def test_a_commit_named_twice_is_refused(self) -> None:
        assert corrections_shape_problem(["a" * 40, "a" * 40]) == "corrected_in names each commit once"

    def test_the_mark_accepts_corrected_in_and_checks_its_shape(self) -> None:
        mark = {"member_uuid": MEMBER_UUID, "capability": "ratify-decision", "ratified_on": "2027-01-01", "source": "decision:x"}
        assert mark_problems({**mark, "corrected_in": ["c" * 40]}, None) == []
        assert any("corrected_in" in problem for problem in mark_problems({**mark, "corrected_in": ["c"]}, None))


class TestWhenAFileReachedTheDefaultBranch:
    CHANGE_PATH = f"{change_record_folder(CORRECTING_CHANGE)}/fix.md"

    def test_a_file_committed_on_the_default_branch_reached_it_there(self, marked: Path) -> None:
        first = git(marked, "rev-list", "--max-parents=0", "main")
        assert sealing_commit(marked, DECISION_PATH, "main") == first

    def test_a_file_merged_in_reached_it_at_the_merge(self, marked: Path) -> None:
        merge_into_main(marked)
        assert sealing_commit(marked, self.CHANGE_PATH, "main") == git(marked, "rev-parse", "main")

    def test_a_file_only_on_a_branch_has_not_reached_it(self, marked: Path) -> None:
        assert sealing_commit(marked, self.CHANGE_PATH, "main") is None

    def test_nothing_has_reached_a_branch_that_is_not_here(self, marked: Path) -> None:
        # Today's answer; backlog:how-a-check-reading-the-default-branch-reports-it-missing may change it.
        assert sealing_commit(marked, DECISION_PATH, "no-such-branch") is None

    def test_a_history_git_cannot_read_raises_rather_than_reading_as_not_merged(self, marked: Path) -> None:
        with pytest.raises(HistoryUnavailable, match="git log failed"):
            sealing_commit(marked, ":(no-such-magic)x", "main")


class TestWhatCountsAsACorrection:
    def test_a_commit_that_changed_the_document_under_a_correcting_change_is_one(self) -> None:
        changes = declarations((CORRECTING_CHANGE, DECISION_UUID, "corrected"))
        assert correction_problem(DECISION_UUID, DECISION_PATH, (CORRECTING_CHANGE,), (DECISION_PATH,), changes.get) is None

    def test_an_altering_change_is_not(self) -> None:
        changes = declarations((ALTERING_CHANGE, DECISION_UUID, "altered"))
        problem = correction_problem(DECISION_UUID, DECISION_PATH, (ALTERING_CHANGE,), (DECISION_PATH,), changes.get)
        assert problem is not None and "as `corrected` alone" in problem

    def test_a_change_that_both_corrects_and_alters_the_document_is_not(self) -> None:
        changes = declarations((CORRECTING_CHANGE, DECISION_UUID, "corrected"), (CORRECTING_CHANGE, DECISION_UUID, "altered"))
        assert correction_problem(DECISION_UUID, DECISION_PATH, (CORRECTING_CHANGE,), (DECISION_PATH,), changes.get) is not None

    def test_a_change_correcting_another_document_is_not(self) -> None:
        changes = declarations((CORRECTING_CHANGE, OTHER_UUID, "corrected"))
        assert correction_problem(DECISION_UUID, DECISION_PATH, (CORRECTING_CHANGE,), (DECISION_PATH,), changes.get) is not None

    def test_a_commit_that_left_the_document_alone_is_not(self) -> None:
        changes = declarations((CORRECTING_CHANGE, DECISION_UUID, "corrected"))
        problem = correction_problem(DECISION_UUID, DECISION_PATH, (CORRECTING_CHANGE,), ("other.md",), changes.get)
        assert problem == "did not change this document"

    @pytest.mark.parametrize("trailers", [(), (CORRECTING_CHANGE, ALTERING_CHANGE)])
    def test_a_commit_naming_no_change_or_two_is_not(self, trailers: tuple[str, ...]) -> None:
        changes = declarations((CORRECTING_CHANGE, DECISION_UUID, "corrected"))
        problem = correction_problem(DECISION_UUID, DECISION_PATH, trailers, (DECISION_PATH,), changes.get)
        assert problem == "does not name exactly one Change by trailer"

    def test_a_change_with_no_record_here_is_not(self) -> None:
        problem = correction_problem(DECISION_UUID, DECISION_PATH, (CORRECTING_CHANGE,), (DECISION_PATH,), declarations().get)
        assert problem is not None and "no Change record" in problem

    def test_a_change_record_corrected_under_its_own_change_is_one(self) -> None:
        record = f"{change_record_folder(CORRECTING_CHANGE)}/fix.md"
        assert correction_problem(CORRECTING_CHANGE, record, (CORRECTING_CHANGE,), (record,), declarations().get) is None

    def test_a_change_record_edited_under_another_change_is_not(self) -> None:
        record = f"{change_record_folder(CORRECTING_CHANGE)}/fix.md"
        changes = declarations((ALTERING_CHANGE, OTHER_UUID, "corrected"))
        problem = correction_problem(CORRECTING_CHANGE, record, (ALTERING_CHANGE,), (record,), changes.get)
        assert problem is not None and "does not cover this document" in problem


class TestTheLintCheck:
    def test_a_mark_naming_its_correcting_commit_passes(self, marked: Path) -> None:
        fixed = correct(marked, CORRECTING_CHANGE)
        record_correction(marked, DECISION_PATH, fixed)
        assert check_mark_corrections(marked, [summary_of(marked)]) == []

    def test_a_mark_naming_an_altering_commit_is_reported(self, marked: Path) -> None:
        altered = correct(marked, ALTERING_CHANGE, "A different ruling.")
        with_corrections(marked, altered)
        findings = check_mark_corrections(marked, [summary_of(marked)])
        assert [finding.check_id for finding in findings] == ["MARK_CORRECTION"]
        assert "does not cover this document as `corrected` alone" in findings[0].message

    def test_a_commit_not_in_this_history_is_reported(self, marked: Path) -> None:
        with_corrections(marked, "f" * 40)
        findings = check_mark_corrections(marked, [summary_of(marked)])
        assert len(findings) == 1 and "is not a commit in this history" in findings[0].message

    def test_its_findings_carry_a_check_the_configuration_knows(self) -> None:
        assert "MARK_CORRECTION" in CHECK_IDS

    def test_a_mark_with_no_corrections_is_not_read(self, tmp_path: Path) -> None:
        summary = DocumentSummary(
            path=DECISION_PATH,
            kind_name="decision",
            cited_as="decision",
            slug="s",
            document_uuid=DECISION_UUID,
            mark={"member_uuid": MEMBER_UUID},
        )
        assert check_mark_corrections(tmp_path / "not-a-repository", [summary]) == []


class TestRecordingACorrection:
    def test_the_commit_is_added_to_the_mark(self, marked: Path) -> None:
        fixed = correct(marked, CORRECTING_CHANGE)
        record_correction(marked, DECISION_PATH, fixed[:12])
        mark = summary_of(marked).mark
        assert mark is not None and mark["corrected_in"] == [fixed]

    def test_a_second_correction_is_added_after_the_first(self, marked: Path) -> None:
        first = correct(marked, CORRECTING_CHANGE)
        record_correction(marked, DECISION_PATH, first)
        commit(marked, "name the correction", CORRECTING_CHANGE)
        second = correct(marked, CORRECTING_CHANGE, "The ruling, with the typo fixed again: the.")
        record_correction(marked, DECISION_PATH, second)
        mark = summary_of(marked).mark
        assert mark is not None and mark["corrected_in"] == [first, second]

    def test_an_altering_commit_is_refused_and_the_document_is_left_alone(self, marked: Path) -> None:
        altered = correct(marked, ALTERING_CHANGE, "A different ruling.")
        before = (marked / DECISION_PATH).read_text(encoding="utf-8")
        with pytest.raises(InvalidArgument, match="ratify the document again over its new text"):
            record_correction(marked, DECISION_PATH, altered)
        assert (marked / DECISION_PATH).read_text(encoding="utf-8") == before

    def test_a_document_with_no_mark_is_refused(self, marked: Path) -> None:
        write(marked, DECISION_PATH, a_decision("Unmarked.", mark=None))
        unmarked = commit(marked, "unmark", CORRECTING_CHANGE)
        with pytest.raises(InvalidArgument, match="carries no mark"):
            record_correction(marked, DECISION_PATH, unmarked)

    def test_a_commit_named_already_is_refused(self, marked: Path) -> None:
        fixed = correct(marked, CORRECTING_CHANGE)
        record_correction(marked, DECISION_PATH, fixed)
        with pytest.raises(InvalidArgument, match="already names"):
            record_correction(marked, DECISION_PATH, fixed)

    def test_an_unknown_commit_is_refused(self, marked: Path) -> None:
        with pytest.raises(InvalidArgument, match="is not a commit here"):
            record_correction(marked, DECISION_PATH, "0" * 40)


RESLUGGED_PATH = "decisions/2026/12/2026-12-31-a-ruling-renamed.md"


class TestASignedChangeRecord:
    RECORD = f"{change_record_folder(CORRECTING_CHANGE)}/fix.md"
    SIGNATURE = f'{{member_uuid: {MEMBER_UUID}, capability: ratify-change, ratified_on: 2027-01-02, stated_at: "2027-01-02T02:03:14.082Z"}}'

    def signed(self, root: Path, account: str) -> None:
        text = a_change(CORRECTING_CHANGE, "corrected").replace(
            "---\n\n# Fix\n", f"ratified: {self.SIGNATURE}\n---\n\n# Fix\n\n{account}\n"
        )
        write(root, self.RECORD, text)

    def test_a_correction_under_its_own_change_is_named_in_its_signature(self, marked: Path) -> None:
        self.signed(marked, "An account with a vauge word.")
        commit(marked, "sign the Change", CORRECTING_CHANGE)
        self.signed(marked, "An account with a vague word.")
        fixed = commit(marked, "correct the Change", CORRECTING_CHANGE)
        record_correction(marked, self.RECORD, fixed)
        text = (marked / self.RECORD).read_text(encoding="utf-8")
        assert f"corrected_in: [{fixed}]" in text
        summary = DocumentSummary(
            path=self.RECORD,
            kind_name="change",
            cited_as="change",
            slug="fix",
            document_uuid=CORRECTING_CHANGE,
            mark=load_yaml(next(line for line in text.splitlines() if line.startswith("ratified:")))["ratified"],
        )
        assert check_mark_corrections(marked, [summary]) == []

    def summary(self, root: Path) -> DocumentSummary:
        text = (root / self.RECORD).read_text(encoding="utf-8")
        mark = load_yaml(next(line for line in text.splitlines() if line.startswith("ratified:")))["ratified"]
        return DocumentSummary(
            path=self.RECORD, kind_name="change", cited_as="change", slug="fix", document_uuid=CORRECTING_CHANGE, mark=mark
        )

    def test_a_correction_made_before_the_change_merged_still_holds_after(self, marked: Path) -> None:
        self.signed(marked, "An account with a vauge word.")
        commit(marked, "sign the Change", CORRECTING_CHANGE)
        self.signed(marked, "An account with a vague word.")
        fixed = commit(marked, "correct the Change", CORRECTING_CHANGE)
        record_correction(marked, self.RECORD, fixed)
        commit(marked, "name the correction", CORRECTING_CHANGE)
        merge_into_main(marked)
        assert check_mark_corrections(marked, [self.summary(marked)]) == []

    def test_a_correction_made_after_the_change_merged_is_refused(self, marked: Path) -> None:
        self.signed(marked, "An account with a vauge word.")
        commit(marked, "sign the Change", CORRECTING_CHANGE)
        merge_into_main(marked)
        self.signed(marked, "An account with a vague word.")
        fixed = commit(marked, "correct the merged Change", CORRECTING_CHANGE)
        with pytest.raises(InvalidArgument, match="after this Change merged"):
            record_correction(marked, self.RECORD, fixed)

    def test_lint_reports_a_named_correction_made_after_the_change_merged(self, marked: Path) -> None:
        self.signed(marked, "An account with a vauge word.")
        commit(marked, "sign the Change", CORRECTING_CHANGE)
        merge_into_main(marked)
        self.signed(marked, "An account with a vague word.")
        fixed = commit(marked, "correct the merged Change", CORRECTING_CHANGE)
        text = (marked / self.RECORD).read_text(encoding="utf-8")
        write(marked, self.RECORD, text.replace('"2027-01-02T02:03:14.082Z"}', f'"2027-01-02T02:03:14.082Z", corrected_in: [{fixed}]}}'))
        findings = check_mark_corrections(marked, [self.summary(marked)])
        assert [finding.check_id for finding in findings] == ["MARK_CORRECTION"]
        assert "after this Change merged" in findings[0].message

    def test_an_edit_under_another_change_is_refused(self, marked: Path) -> None:
        self.signed(marked, "An account.")
        commit(marked, "sign the Change", CORRECTING_CHANGE)
        self.signed(marked, "An account, edited.")
        edited = commit(marked, "edit the Change elsewhere", ALTERING_CHANGE)
        with pytest.raises(InvalidArgument, match="does not cover this document"):
            record_correction(marked, self.RECORD, edited)


class TestAResluggedDocument:
    def test_a_correction_made_before_the_reslug_is_found_at_the_earlier_path(self, marked: Path) -> None:
        fixed = correct(marked, CORRECTING_CHANGE)
        git(marked, "mv", DECISION_PATH, RESLUGGED_PATH)
        commit(marked, "reslug the ruling", CORRECTING_CHANGE)
        record_correction(marked, RESLUGGED_PATH, fixed)
        summary = DocumentSummary(
            path=RESLUGGED_PATH, kind_name="decision", cited_as="decision", slug="s", document_uuid=DECISION_UUID, mark=None
        )
        text = (marked / RESLUGGED_PATH).read_text(encoding="utf-8")
        mark = load_yaml(next(line for line in text.splitlines() if line.startswith("ratified:")))["ratified"]
        assert mark["corrected_in"] == [fixed]
        assert check_mark_corrections(marked, [DocumentSummary(**{**summary.__dict__, "mark": mark})]) == []

    def test_another_document_the_commit_changed_is_not_taken_for_it(self, marked: Path) -> None:
        write(marked, "decisions/2026/12/2026-12-31-another.md", a_decision("Another.").replace(DECISION_UUID, OTHER_UUID))
        other = commit(marked, "another document", CORRECTING_CHANGE)
        git(marked, "mv", DECISION_PATH, RESLUGGED_PATH)
        commit(marked, "reslug the ruling", CORRECTING_CHANGE)
        with pytest.raises(InvalidArgument, match="did not change this document"):
            record_correction(marked, RESLUGGED_PATH, other)

    def test_a_document_naming_it_in_another_header_field_is_not_taken_for_it(self, marked: Path) -> None:
        citing = a_decision("Cites it.").replace(
            f"decision_uuid: {DECISION_UUID}", f"decision_uuid: {OTHER_UUID}\nsupersedes_uuid: {DECISION_UUID}"
        )
        write(marked, "decisions/2026/12/2026-12-31-another.md", citing)
        other = commit(marked, "a document naming the ruling", CORRECTING_CHANGE)
        git(marked, "mv", DECISION_PATH, RESLUGGED_PATH)
        commit(marked, "reslug the ruling", CORRECTING_CHANGE)
        with pytest.raises(InvalidArgument, match="did not change this document"):
            record_correction(marked, RESLUGGED_PATH, other)
