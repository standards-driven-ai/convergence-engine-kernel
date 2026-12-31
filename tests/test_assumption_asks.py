"""What a live Assumption's ask keeps and what the tools show (decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked;
decision:2026-12-28-an-ask-and-its-answer-are-kept-with-the-agents-own-text): the judgement of the six losses on every
Assumption and ask, the ask record and its answer, taking off a dropped overturn, the overturn shown wherever an Assumption
is listed, the Assumptions changed since a commit, and the measure of asks."""

import datetime
import subprocess
from pathlib import Path
from typing import Any

import pytest

from convergence_engine_kernel.context_retrieval import cli as context_cli
from convergence_engine_kernel.document_kinds import kernel_kinds
from convergence_engine_kernel.documents import cli as document_cli
from convergence_engine_kernel.documents.asks import AgentView, agent_view_problems, answer_ask, answered_problems
from convergence_engine_kernel.documents.create import AskPut, create_ask, create_assumption
from convergence_engine_kernel.documents.losses import losses_problem
from convergence_engine_kernel.documents.overturn import remove_overturn
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.grants.documents import fields_of
from convergence_engine_kernel.kernel_data import read_vocabulary
from convergence_engine_kernel.lint.checks import DocumentSummary
from convergence_engine_kernel.lint.exception_checks import check_asks_and_losses
from convergence_engine_kernel.measures.report import AskRecords, AskSummary, assumption_asks
from tests.conftest import check_ids, lint
from tests.test_assumption_overturn import ASSUMED, overturn_command, write_change
from tests.written_by_values import MADE_BY_MEMBER, MEMBER

ANSWERS = read_vocabulary("ask-answers")
ASKED = datetime.datetime(2026, 12, 28, 9, 0, 0, tzinfo=datetime.UTC)
VIEW = AgentView(belongs_to_person=True, would_have_gone_ahead=False, easily_undone=True, kept_contained=True)
COMMIT = "0123456789abcdef0123456789abcdef01234567"


def assumption(root: Path, losses: list[str] | None = None) -> Path:
    return create_assumption(root, ASSUMED, "a-limit", "A limit", "missing-requirement", MADE_BY_MEMBER, losses_if_wrong=losses or ["none"])


def ask(root: Path, put: AskPut | None = None) -> Path:
    return create_ask(
        root, ASKED, "a-shorter-limit", "A shorter limit", put or AskPut(MEMBER, "missing-requirement", ["security"], VIEW), MADE_BY_MEMBER
    )


def git(root: Path, *arguments: str) -> None:
    subprocess.run(["git", "-C", str(root), *arguments], check=True, capture_output=True)


def committed(root: Path) -> None:
    if not (root / ".git").exists():
        git(root, "init", "-q", "-b", "main")
        git(root, "config", "user.email", "test@example.com")
        git(root, "config", "user.name", "Test")
    git(root, "add", "-A")
    git(root, "commit", "-q", "--no-verify", "-m", "state")


class TestLossesIfWrong:
    @pytest.mark.parametrize("value", [["none"], ["security"], ["privacy", "money"]])
    def test_the_losses_found_or_none_alone_are_well_formed(self, value: list[str]) -> None:
        assert losses_problem(value) is None

    @pytest.mark.parametrize(("value", "expected"), [(["none", "money"], "alone"), ([], "lists the losses"), ("none", "lists the losses")])
    def test_none_beside_a_loss_or_no_judgement_is_refused(self, value: Any, expected: str) -> None:
        problem = losses_problem(value)
        assert problem is not None and expected in problem

    def test_the_tool_writes_the_judgement_in_one_order(self, tmp_path: Path) -> None:
        document = assumption(tmp_path, ["security", "money"])
        assert (fields_of(document.read_text()) or {})["losses_if_wrong"] == ["money", "security"]

    @pytest.mark.parametrize(
        ("losses", "expected"), [(["none", "money"], "alone"), (["luck"], "loss-kinds"), (["money", "money"], "more than once")]
    )
    def test_a_judgement_that_is_not_one_writes_nothing(self, tmp_path: Path, losses: list[str], expected: str) -> None:
        with pytest.raises(InvalidArgument, match=expected):
            assumption(tmp_path, losses)
        assert not (tmp_path / "assumptions").exists()

    def test_the_kernel_requires_it_on_an_assumption_and_an_ask(self) -> None:
        for kind in ("assumption", "ask"):
            (field,) = [field for field in kernel_kinds()[kind].fields if field.name == "losses_if_wrong"]
            assert field.required and field.vocabulary == "loss-kinds"

    def test_lint_reports_none_beside_a_loss_and_an_assumption_without_a_judgement(self, engine_repository: Path) -> None:
        document = assumption(engine_repository)
        assert "LOSSES_IF_WRONG" not in check_ids(lint(engine_repository))
        document.write_text(document.read_text().replace("losses_if_wrong: [none]", "losses_if_wrong: [none, money]"))
        assert "LOSSES_IF_WRONG" in check_ids(lint(engine_repository))
        document.write_text(document.read_text().replace("losses_if_wrong: [none, money]\n", ""))
        assert "LOSSES_IF_WRONG" not in check_ids(lint(engine_repository)) and check_ids(lint(engine_repository))


class TestTheAsk:
    def test_it_keeps_the_member_asked_the_judgement_the_view_and_the_commit_shown(self, engine_repository: Path) -> None:
        document = ask(engine_repository, AskPut(MEMBER, "missing-requirement", ["security"], VIEW, COMMIT))
        fields = fields_of(document.read_text()) or {}
        assert document.relative_to(engine_repository).parts[0] == "asks"
        assert fields["asked_member_uuid"] == MEMBER and fields["losses_if_wrong"] == ["security"] and fields["shown_commit"] == COMMIT
        assert fields["agent_view"] == {
            "belongs_to_person": True,
            "would_have_gone_ahead": False,
            "easily_undone": True,
            "kept_contained": True,
        }
        assert "answered" not in fields and "## Ask" in document.read_text()
        assert not {"ASK_AGENT_VIEW", "ASK_ANSWERED", "LOSSES_IF_WRONG", "FIELDS_ALLOWED", "FIELD_VALUE"} & set(
            check_ids(lint(engine_repository))
        )

    @pytest.mark.parametrize(
        ("put", "expected"),
        [
            (AskPut("someone", "missing-requirement", ["none"], VIEW), "version 4 UUID"),
            (AskPut(MEMBER, "a-guess", ["none"], VIEW), "gap-kinds"),
            (AskPut(MEMBER, "missing-requirement", ["none", "data"], VIEW), "alone"),
            (AskPut(MEMBER, "missing-requirement", ["none"], VIEW, "HEAD"), "full, lowercase commit"),
        ],
    )
    def test_what_is_refused_writes_nothing(self, tmp_path: Path, put: AskPut, expected: str) -> None:
        with pytest.raises(InvalidArgument, match=expected):
            ask(tmp_path, put)
        assert not (tmp_path / "asks").exists()

    def test_the_command_takes_the_view_as_yes_or_no(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        notes = ["--belongs-to-person", "yes", "--would-have-gone-ahead", "yes", "--easily-undone", "no", "--kept-contained", "yes"]
        arguments = ["new", "--root", str(engine_repository), "ask", "--slug", "a", "--title", "A", "--asked-member-uuid", MEMBER]
        assert document_cli.main([*arguments, "--gap-kind", "missing-standard", "--loss-if-wrong", "data", *notes]) == 0
        written = engine_repository / capsys.readouterr().out.strip()
        view = (fields_of(written.read_text()) or {})["agent_view"]
        assert view == {"belongs_to_person": True, "would_have_gone_ahead": True, "easily_undone": False, "kept_contained": True}


class TestTheAnswer:
    def test_it_is_written_once_as_a_mark_and_lint_accepts_it(self, engine_repository: Path) -> None:
        document = ask(engine_repository)
        relative = document.relative_to(engine_repository).as_posix()
        answer_ask(engine_repository, relative, MEMBER, "within-range", "2026-12-28T10:30:00+01:00", ANSWERS, kernel_kinds())
        assert (fields_of(document.read_text()) or {})["answered"]["answer"] == "within-range"
        assert "answered: {member_uuid: " + MEMBER + ", answer: within-range, stated_at: 2026-12-28T09:30:00Z}" in document.read_text()
        assert "ASK_ANSWERED" not in check_ids(lint(engine_repository))
        with pytest.raises(InvalidArgument, match="already answered"):
            answer_ask(engine_repository, relative, MEMBER, "go-ahead", "2026-12-28T10:30:00Z", ANSWERS, kernel_kinds())

    @pytest.mark.parametrize(
        ("member", "answer", "stated_at", "expected"),
        [
            ("someone", "go-ahead", "2026-12-28T10:30:00Z", "version 4 UUID"),
            (MEMBER, "maybe", "2026-12-28T10:30:00Z", "ask-answers"),
            (MEMBER, "go-ahead", "2026-12-28", "with an offset"),
        ],
    )
    def test_what_is_refused_writes_nothing(self, engine_repository: Path, member: str, answer: str, stated_at: str, expected: str) -> None:
        document = ask(engine_repository)
        before = document.read_text()
        with pytest.raises(InvalidArgument, match=expected):
            answer_ask(
                engine_repository, document.relative_to(engine_repository).as_posix(), member, answer, stated_at, ANSWERS, kernel_kinds()
            )
        assert document.read_text() == before

    def test_only_an_ask_takes_it(self, engine_repository: Path) -> None:
        document = assumption(engine_repository)
        with pytest.raises(InvalidArgument, match="not an ask"):
            answer_ask(
                engine_repository,
                document.relative_to(engine_repository).as_posix(),
                MEMBER,
                "go-ahead",
                "2026-12-28T10:30:00Z",
                ANSWERS,
                kernel_kinds(),
            )

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ({"member_uuid": MEMBER, "answer": "maybe", "stated_at": "2026-12-28T10:30:00Z"}, "ask-answers"),
            ({"member_uuid": MEMBER, "answer": "go-ahead", "stated_at": "2026-12-28T10:30:00+01:00"}, "in UTC"),
            ({"answer": "go-ahead", "member_uuid": MEMBER, "stated_at": "2026-12-28T10:30:00Z"}, "in that order"),
            ("go-ahead", "in that order"),
        ],
    )
    def test_each_fault_in_a_mark_is_named(self, value: Any, expected: str) -> None:
        found = answered_problems(value, ANSWERS)
        assert len(found) == 1 and expected in found[0]

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ({"belongs_to_person": "yes", "would_have_gone_ahead": False, "easily_undone": True, "kept_contained": True}, "true or false"),
            ({"belongs_to_person": True}, "in that order"),
        ],
    )
    def test_each_fault_in_the_view_is_named(self, value: Any, expected: str) -> None:
        found = agent_view_problems(value)
        assert len(found) == 1 and expected in found[0]

    def test_lint_reads_the_answer_and_the_view_only_on_an_ask(self) -> None:
        texts = {
            "a.md": "---\nask_uuid: u\nlosses_if_wrong: [none]\nagent_view: {belongs_to_person: maybe}\nanswered: {answer: perhaps}\n---\n",
            "d.md": "---\ndecision_uuid: w\nagent_view: nonsense\nlosses_if_wrong: [none, data]\n---\n",
        }
        summaries = [
            DocumentSummary(path="a.md", kind_name="ask", cited_as="ask", slug="s", document_uuid="u"),
            DocumentSummary(path="d.md", kind_name="decision", cited_as="decision", slug="s", document_uuid="w"),
        ]
        found = check_asks_and_losses(summaries, texts.__getitem__, ANSWERS)
        assert [(finding.check_id, finding.path) for finding in found] == [("ASK_AGENT_VIEW", "a.md"), ("ASK_ANSWERED", "a.md")]


class TestRemovingADroppedOverturn:
    def test_an_overturn_not_yet_merged_is_taken_off(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        write_change(engine_repository)
        document = assumption(engine_repository)
        before = document.read_text()
        assert overturn_command(engine_repository, document) == 0
        relative = document.relative_to(engine_repository).as_posix()
        assert document_cli.main(["overturn-assumption", relative, "--root", str(engine_repository), "--remove"]) == 0
        assert document.read_text() == before

    def test_one_with_no_overturn_is_refused(self, engine_repository: Path) -> None:
        document = assumption(engine_repository)
        with pytest.raises(InvalidArgument, match="no overturn"):
            remove_overturn(engine_repository, document.relative_to(engine_repository).as_posix(), kernel_kinds())

    def test_one_merged_with_its_overturn_is_sealed(self, engine_repository: Path) -> None:
        write_change(engine_repository)
        document = assumption(engine_repository)
        assert overturn_command(engine_repository, document) == 0
        committed(engine_repository)
        with pytest.raises(InvalidArgument, match="sealed"):
            remove_overturn(engine_repository, document.relative_to(engine_repository).as_posix(), kernel_kinds())
        assert "overturned:" in document.read_text()

    @pytest.mark.parametrize("extra", [["--member-uuid", MEMBER], []])
    def test_remove_takes_no_other_option_and_writing_takes_all_three(
        self, engine_repository: Path, capsys: pytest.CaptureFixture[str], extra: list[str]
    ) -> None:
        document = assumption(engine_repository)
        relative = document.relative_to(engine_repository).as_posix()
        flags = ["--remove", *extra] if extra else ["--member-uuid", MEMBER]
        assert document_cli.main(["overturn-assumption", relative, "--root", str(engine_repository), *flags]) == 2
        assert "--remove alone" in capsys.readouterr().err


class TestTheContextTool:
    def test_an_overturned_assumption_is_shown_overturned_and_others_are_not(
        self, engine_repository: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        write_change(engine_repository)
        committed(engine_repository)
        start = subprocess.run(["git", "-C", str(engine_repository), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        document = assumption(engine_repository)
        other = create_assumption(
            engine_repository, ASSUMED, "a-name", "A name", "missing-requirement", MADE_BY_MEMBER, losses_if_wrong=["none"]
        )
        assert overturn_command(engine_repository, document) == 0
        committed(engine_repository)
        relative, other_relative = (path.relative_to(engine_repository).as_posix() for path in (document, other))
        assert context_cli.main(["--root", str(engine_repository), "assumptions-since", start]) == 0
        out = capsys.readouterr().out
        assert "Assumptions changed since" in out and ": 2." in out
        (line,) = [line for line in out.splitlines() if line.startswith(f"added | {relative}")]
        assert line.endswith("draft, overturned")
        (plain,) = [line for line in out.splitlines() if other_relative in line]
        assert "overturned" not in plain
        assert context_cli.main(["--root", str(engine_repository), "show", relative]) == 0
        assert "Standing: draft, overturned" in capsys.readouterr().out

    def test_a_removed_assumption_is_listed_and_an_unknown_commit_is_refused(
        self, engine_repository: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        document = assumption(engine_repository)
        committed(engine_repository)
        start = subprocess.run(["git", "-C", str(engine_repository), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        document.unlink()
        committed(engine_repository)
        assert context_cli.main(["--root", str(engine_repository), "assumptions-since", start]) == 0
        assert f"removed | {document.relative_to(engine_repository).as_posix()}" in capsys.readouterr().out
        assert context_cli.main(["--root", str(engine_repository), "assumptions-since", "0" * 40]) != 0


class TestTheMeasure:
    def test_it_counts_repeat_asks_answers_first_fill_losses_and_overruled_views(self) -> None:
        later = ASKED + datetime.timedelta(hours=1)
        documents = AskRecords(
            (
                AskSummary(ASKED, ("a",), False, True, "keep-it"),
                AskSummary(later, ("a",), False, False, "within-range"),
                AskSummary(later, (), True, True, "go-ahead"),
                AskSummary(later, ("b",), True, False, None),
            ),
            (True, False, False),
        )
        lines = assumption_asks(documents, None)
        assert lines[:5] == [
            "asks put: 4; answered: 3",
            "asks an Assumption, median: 1.5, most: 2",
            "asks before a gap was first filled whose fill names a loss: 1",
            "answered where the agent would have gone ahead and the answer changed the outcome: 1",
            "Assumptions: 3; naming a loss: 1",
        ]
        assert set(lines[5:]) == {"  keep-it: 1", "  within-range: 1", "  go-ahead: 1"}
        assert assumption_asks(documents, later)[0] == "asks put: 3; answered: 2"
