"""A standard module's closed-question guardrails: the provider API, and how each item is answered (the service where permitted,
the check's review agent otherwise, owed to a session's review agent where neither answers, never a pass)."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.errors import CheckProviderFailed
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.modules.manifest import manifest_problems, parse_manifest
from convergence_engine_kernel.procedures.operations import OpenRun, open_runs
from convergence_engine_kernel.procedures.runs import ItemsRecord
from convergence_engine_kernel.review import cli
from convergence_engine_kernel.review.battery import scope_change
from convergence_engine_kernel.review.hybrid.closed_questions import (
    ClosedQuestionError,
    ClosedQuestionRequest,
    ClosedQuestionResult,
    RetryPolicy,
    YesNoAnswer,
)
from convergence_engine_kernel.review.hybrid.module_questions import WITHHELD_FROM_SERVICE
from convergence_engine_kernel.review.module_checks import (
    ModuleCheckReport,
    check_changed_records,
    check_module_closed_questions,
    module_check_lines,
    owed_item_slugs,
)
from tests.conftest import fixed_uuid, write_as_old_file
from tests.test_modules import manifest
from tests.test_review import OPUS, base_config, begin_change, git, write_review_settings
from tests.test_review_hybrid import OWNER_RECORDS, make_workspace, set_permission

STANDINGS = frozenset({"draft", "active", "superseded", "retired"})
MODULE = "standard-modules/general/plain-words"
PROVIDER = {
    "provider_slug": "plain-words",
    "provider_api_version": 1,
    "python_path": "guardrails",
    "plan_entry_point": "plain_words.questions:plan",
    "conclude_entry_point": "plain_words.questions:conclude",
    "check_ids": ["PLAIN_WORDS"],
}
# A sample provider: one question per bullet line of each record; a record holding `UNREADABLE` is settled in code.
PROGRAM = """
from pathlib import Path

CHECK = {"check_id": "PLAIN_WORDS", "question": "Is this line in plain words?", "yes": "Plain words.", "no": "Jargon.",
         "review_agent_instructions": "Judge the line alone."}


def plan(root, module_root, record_paths):
    items, findings = [], []
    for relative in record_paths:
        text = (Path(root) / relative).read_text(encoding="utf-8")
        if "UNREADABLE" in text:
            findings.append(("PLAIN_WORDS", relative, "Sources: cannot be read"))
            continue
        lines = [line for line in text.splitlines() if line.startswith("- ")]
        items += [{"check_id": "PLAIN_WORDS", "path": relative, "at": f"line {number}", "item": line, "state": line}
                  for number, line in enumerate(lines, start=1)]
    return {"checks": [CHECK], "items": items, "findings": findings}


def conclude(root, module_root, decided):
    return [("PLAIN_WORDS", answer["path"], f"{answer['at']}: is not in plain words «{answer['passage']}»")
            for answer in decided if answer["answer"] == "no"]
"""
NO_RETRY = RetryPolicy(attempts=1, sleep=lambda seconds: None)


@dataclass
class FakeClient:
    """Stands in for the service, which keeps data indefinitely: never called for real here. Answers by the line asked."""

    model: str = "judge-1"
    requests: list[ClosedQuestionRequest] = field(default_factory=list)

    def answer(self, request: ClosedQuestionRequest) -> ClosedQuestionResult:
        self.requests.append(request)
        text = str(request.state["text"]) if isinstance(request.state, dict) else ""
        if "down" in text:
            raise ClosedQuestionError("the service is down")
        probability = 0.02 if "jargon" in text else 0.5 if "unsure" in text else 0.97
        return ClosedQuestionResult(self.model, {key: YesNoAnswer(probability) for key in request.questions}, 10, 1, 0.1, False)


def write(root: Path, relative: str, text: str) -> None:
    (root / relative).parent.mkdir(parents=True, exist_ok=True)
    (root / relative).write_text(text, encoding="utf-8")


def repository_config() -> dict[str, Any]:
    return base_config(
        agent_models={"default": OPUS},
        closed_questions={"model": "judge-1", "input_price_per_million_tokens": "0.5"},
        forbidden_strings=["Unspoken"],
    )


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    """Framework content (it has a configuration directory and no workspace identity), holding the standard module, with the
    service configured."""
    write_review_settings(tmp_path, repository_config())
    write_as_old_file(tmp_path, ".engine-lint.yaml", {"governed_dirs": ["records"]})
    write(tmp_path, f"{MODULE}/module.yaml", manifest("plain-words", fixed_uuid(77, 4), provides={"closed_question_providers": [PROVIDER]}))
    write(tmp_path, f"{MODULE}/guardrails/plain_words/__init__.py", "")
    write(tmp_path, f"{MODULE}/guardrails/plain_words/questions.py", PROGRAM)
    write(tmp_path, "records/one.md", "- plain line\n- jargon line\n")
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "start")
    return tmp_path


def configure(root: Path, **changes: Any) -> None:
    """Change the fixture's review settings on `main`, where the gates read them; a key set to None is removed."""
    raw = repository_config()
    for key, value in changes.items():
        if value is None:
            raw.pop(key, None)
        else:
            raw[key] = value
    write_review_settings(root, raw)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "configure")


def check(root: Path, *paths: str, client: FakeClient | None = None, session: str | None = None) -> ModuleCheckReport:
    client = client or FakeClient()
    return check_module_closed_questions(
        root, "plain-words", paths or ("records/one.md",), session, lambda checkout, model: client, NO_RETRY
    )


def places(findings: list[Finding]) -> list[tuple[str, str]]:
    return [(finding.check_id, finding.message.split(":")[0]) for finding in findings]


class TestManifest:
    def raw(self, **provider: Any) -> dict[str, Any]:
        raw: dict[str, Any] = yaml.safe_load(
            manifest("plain-words", fixed_uuid(77, 4), provides={"closed_question_providers": [PROVIDER | provider]})
        )
        return raw

    def test_a_valid_closed_question_provider(self) -> None:
        raw = self.raw()
        assert manifest_problems(raw, STANDINGS) == []
        (declared,) = parse_manifest(raw).closed_question_providers
        assert declared.check_ids == ("PLAIN_WORDS",) and declared.programs == ("guardrails/plain_words/questions.py",)
        assert "guardrails/plain_words/questions.py" in parse_manifest(raw).provided_paths()

    @pytest.mark.parametrize(
        ("change", "fragment"),
        [
            ({"conclude_entry_point": "no-colon"}, "conclude_entry_point is `package.module:function`"),
            ({"provider_api_version": 2}, "provider_api_version must be one of [1]"),
            ({"check_ids": []}, "non-empty list"),
            ({"entry_point": "a:b"}, "holds exactly"),
        ],
    )
    def test_malformed(self, change: dict[str, Any], fragment: str) -> None:
        assert any(fragment in problem for problem in manifest_problems(self.raw(**change), STANDINGS))

    def test_a_check_id_is_declared_by_one_provider(self) -> None:
        lint_provider = {
            "provider_slug": "plain",
            "provider_api_version": 1,
            "python_path": "guardrails",
            "entry_point": "a:b",
            "check_ids": ["PLAIN_WORDS"],
        }
        raw = yaml.safe_load(
            manifest(
                "plain-words", fixed_uuid(77, 4), provides={"check_providers": [lint_provider], "closed_question_providers": [PROVIDER]}
            )
        )
        assert "a check ID is declared by one provider of the standard module" in manifest_problems(raw, STANDINGS)


class TestService:
    def test_a_confident_answer_is_a_finding_or_a_pass(self, repository: Path) -> None:
        report = check(repository)
        assert places(report.findings) == [("PLAIN_WORDS", "line 2")]
        assert report.findings[0].message.endswith("«- jargon line»")  # the passage the service judged
        assert (report.run.by_service, report.run.owed) == (2, [])

    def test_a_finding_settled_in_code_needs_no_question(self, repository: Path) -> None:
        write(repository, "records/two.md", "UNREADABLE\n")
        report = check(repository, "records/two.md")
        assert report.findings == [Finding("PLAIN_WORDS", "records/two.md", "Sources: cannot be read")] and report.plan.items == ()

    def test_items_asked_against_the_same_text_share_a_request(self, repository: Path) -> None:
        write(repository, "records/one.md", "- plain line\n- plain line\n")
        client = FakeClient()
        check(repository, client=client)
        assert len(client.requests) == 1 and len(client.requests[0].questions) == 2


def owed_reasons(report: ModuleCheckReport) -> list[tuple[str, str]]:
    return [(entry.item.at, entry.reason) for entry in report.run.owed]


class TestOwedToTheSessionsReviewAgent:
    """What the service does not answer is owed to the check's review agent, run as the session's subagent; never a pass."""

    def test_an_uncertain_answer_is_owed(self, repository: Path) -> None:
        write(repository, "records/one.md", "- plain line\n- unsure line\n")
        report = check(repository)
        assert report.run.by_service == 1 and report.findings == []
        assert [at for at, _ in owed_reasons(report)] == ["line 2"] and owed_reasons(report)[0][1].startswith("uncertain (0.50 < 0.8)")

    def test_a_failed_request_is_owed(self, repository: Path) -> None:
        write(repository, "records/one.md", "- down line\n- plain line\n")
        report = check(repository)
        assert report.run.failed_requests == 1 and [at for at, _ in owed_reasons(report)] == ["line 1"]
        assert report.findings == []

    def test_a_withheld_request_is_owed_and_never_sent(self, repository: Path) -> None:
        write(repository, "records/one.md", "- Unspoken line\n- plain line\n")
        client = FakeClient()
        report = check(repository, client=client)
        assert report.run.withheld_requests == 1 and all("Unspoken" not in str(request.state) for request in client.requests)
        assert owed_reasons(report) == [("line 1", WITHHELD_FROM_SERVICE)]

    def test_content_that_may_not_be_sent_is_owed(self, repository: Path) -> None:
        make_workspace(repository)
        git(repository, "add", "-A")
        git(repository, "commit", "-q", "-m", "a workspace, its owner's permission not given")
        client = FakeClient()
        report = check(repository, client=client)
        assert client.requests == [] and len(report.run.owed) == 2 and report.findings == []
        assert report.run.owed[0].reason.startswith("this repository's content may not go to the closed-question service")

    def test_a_permitted_workspace_is_sent(self, repository: Path) -> None:
        make_workspace(repository)
        for relative, text in OWNER_RECORDS.items():
            write(repository, relative, text)
        set_permission(repository)
        git(repository, "add", "-A")
        git(repository, "commit", "-q", "-m", "a workspace whose owner permits sending its content")
        report = check(repository)
        assert report.run.by_service == 2

    def test_no_service_configured_leaves_every_item_owed(self, repository: Path) -> None:
        configure(repository, closed_questions=None)
        report = check(repository)
        assert report.run.by_service == 0 and len(report.run.owed) == 2
        assert owed_reasons(report)[0][1].startswith("no closed-question service is configured")

    def test_a_client_that_cannot_be_made_leaves_every_item_owed(self, repository: Path) -> None:
        def no_client(checkout: Path, model: str) -> FakeClient:
            raise CheckProviderFailed("no key")

        report = check_module_closed_questions(repository, "plain-words", ("records/one.md",), None, no_client, NO_RETRY)
        assert len(report.run.owed) == 2 and "no key" in report.run.owed[0].reason

    def test_given_a_session_what_is_owed_is_recorded_as_work_the_session_owes(self, repository: Path) -> None:
        write(repository, "records/one.md", "- unsure line\n- unsure line\n")
        report = check(repository, session="session-1")
        assert report.owed_run_path is not None
        (owed,) = open_runs(repository, "session-1")
        assert isinstance(owed, OpenRun) and owed.run.procedure_slug == "answer-owed-closed-questions"
        recorded = owed.run.recorded_steps["answer-each"]
        assert isinstance(recorded, ItemsRecord) and set(recorded.items) == {"one-plain-words-line-1", "one-plain-words-line-2"}
        assert open_runs(repository, "another-session") == []

    def test_owed_item_slugs_are_unique(self, repository: Path) -> None:
        configure(repository, closed_questions=None)
        write(repository, "records/one.md", "- a\n")
        report = check(repository)
        assert owed_item_slugs(report.run.owed + report.run.owed) == ["one-plain-words-line-1", "one-plain-words-line-1-2"]


class TestProviderContract:
    @pytest.mark.parametrize(
        ("program", "match"),
        [
            ("def plan(root, module_root, record_paths):\n    return []\n", "not \\{checks, items, findings\\}"),
            (
                "def plan(root, module_root, record_paths):\n    return {'checks': [{'check_id': 'OTHER', 'question': 'q', 'yes': 'y', "
                "'no': 'n', 'review_agent_instructions': 'r'}], 'items': [], 'findings': []}\n",
                "does not declare",
            ),
            (
                "def plan(root, module_root, record_paths):\n"
                "    return {'checks': [{'check_id': 'PLAIN_WORDS'}], 'items': [], 'findings': []}\n",
                "not \\{check_id",
            ),
            (
                "def plan(root, module_root, record_paths):\n    return {'checks': [], 'items': [{'check_id': 'PLAIN_WORDS', 'path': 'p', "
                "'at': 'a', 'item': '', 'state': 's'}], 'findings': []}\n",
                "declares no question for",
            ),
            ("def plan(root, module_root, record_paths):\n    return {'checks': 1, 'items': [], 'findings': []}\n", "not lists"),
            ("def plan(root, module_root, record_paths):\n    raise ValueError('boom')\n", "raised ValueError"),
        ],
    )
    def test_outside_the_contract_fails_loudly(self, repository: Path, program: str, match: str) -> None:
        write(repository, f"{MODULE}/guardrails/plain_words/questions.py", program)
        with pytest.raises(CheckProviderFailed, match=match):
            check(repository)

    def test_a_provider_no_module_offers(self, repository: Path) -> None:
        with pytest.raises(Exception, match="no selected or held standard module provides"):
            check_module_closed_questions(repository, "missing", ("records/one.md",), None, lambda c, m: FakeClient())


class TestCli:
    def run(self, repository: Path, monkeypatch: pytest.MonkeyPatch, *arguments: str) -> int:
        monkeypatch.setattr("convergence_engine_kernel.review.module_checks.closed_question_client", lambda checkout, model: FakeClient())
        monkeypatch.chdir(repository)
        return cli.main(["--root", str(repository), "closed-questions", "--provider", "plain-words", *arguments])

    def test_a_finding_exits_one(self, repository: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
        assert self.run(repository, monkeypatch, "records/one.md") == 1
        assert "records/one.md: PLAIN_WORDS line 2: is not in plain words" in capsys.readouterr().out

    def test_a_pass_exits_zero(self, repository: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        write(repository, "records/one.md", "- plain line\n")
        assert self.run(repository, monkeypatch, "records/one.md") == 0

    def test_owed_exits_three_never_a_pass(
        self, repository: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        write(repository, "records/one.md", "- plain line\n- unsure line\n")
        assert self.run(repository, monkeypatch, "--session-id", "s-1", "records/one.md") == 3
        out = capsys.readouterr().out
        assert "line 2: owed to a review agent" in out and "procedure-runs/" in out
        (brief,) = (repository / ".claude" / "guard-reports").glob("*closed-questions-plain-words.md")
        assert "Question: Is this line in plain words?" in brief.read_text() and "`one-plain-words-line-2`" in brief.read_text()

    def test_a_file_outside_the_repository_is_refused(
        self, repository: Path, monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory
    ) -> None:
        outside = tmp_path_factory.mktemp("elsewhere") / "x.md"
        outside.write_text("- x\n")
        assert self.run(repository, monkeypatch, str(outside)) == 2


def test_withheld_reasons_say_why() -> None:
    assert "personal detail" in WITHHELD_FROM_SERVICE


KIND_DECLARATION = """
kinds:
  - name: plain_note
    cited_as: plain-note
    record_schema_version: 1
    identity_class: standing
    shape: sealed
    storage: markdown
    repository: engine
    homes: ["records/{slug}.md"]
    slug_form: words
    fields:
      plain_note_uuid: {type: uuid, required: true}
      plain_note_slug: {type: slug, required: true}
      title: {type: text, required: true}
"""
NOTE = '---\nplain_note_uuid: {uuid}\nplain_note_slug: {slug}\ntitle: "A note"\nrecord_schema_version: 1\n---\n\n'


class TestInTheBattery:
    @pytest.fixture
    def change(self, repository: Path) -> Path:
        """The standard module declares the kind `plain_note`; the change, on its own branch, adds one note and one other file."""
        manifest_path = repository / MODULE / "module.yaml"
        raw = yaml.safe_load(manifest_path.read_text())
        raw["provides"]["record_kinds"] = "record-kinds.yaml"
        write(repository, f"{MODULE}/module.yaml", yaml.safe_dump(raw, sort_keys=False))
        write(repository, f"{MODULE}/record-kinds.yaml", KIND_DECLARATION)
        git(repository, "add", "-A")
        git(repository, "commit", "-q", "-m", "the standard module declares its kind")
        begin_change(repository)
        write(
            repository, "records/note.md", NOTE.format(uuid=fixed_uuid(78, 4), slug="note") + "- plain line\n- jargon line\n- unsure line\n"
        )
        write(repository, "records/other.md", "- jargon line, but not a note\n")
        git(repository, "add", "-A")
        git(repository, "commit", "-q", "-m", "the change")
        return repository

    def test_only_changed_records_of_the_modules_kinds_are_asked(self, change: Path) -> None:
        (report,) = check_changed_records(change, scope_change(change, None).change_set, None, lambda c, m: FakeClient(), NO_RETRY)
        assert {item.path for item in report.plan.items} == {"records/note.md"}
        assert places(report.findings) == [("PLAIN_WORDS", "line 2")] and [entry.item.at for entry in report.run.owed] == ["line 3"]

    def test_write_context_runs_them_and_writes_what_they_found(self, change: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr("convergence_engine_kernel.review.module_checks.closed_question_client", lambda checkout, model: FakeClient())
        monkeypatch.chdir(change)
        assert cli.main(["--root", str(change), "write-context", "--session-id", "s-9"]) == 0
        (context,) = (change / ".claude" / "guard-reports").glob("*.context.md")
        text = context.read_text()
        assert "## Standard module closed-question guardrails" in text
        assert "`records/note.md` PLAIN_WORDS line 2: is not in plain words «- jargon line»" in text
        assert "line 3: owed to a review agent" in text and "closed-questions-plain-words.md" in text
        (owed,) = open_runs(change, "s-9")
        assert isinstance(owed, OpenRun)

    def test_a_change_with_no_such_record_says_so(self) -> None:
        assert "No changed record is of a kind" in "\n".join(module_check_lines([], {}))
