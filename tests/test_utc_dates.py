"""Every date a tool writes or compares is the UTC date, wherever the machine's local zone puts the day
(guideline:writing-documents § Every Document). Each test runs in a local zone whose date differs from UTC's."""

import datetime
import os
import re
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from convergence_engine_kernel import clock
from convergence_engine_kernel.documents import cli as document_cli
from convergence_engine_kernel.documents.cli import main as document_main
from convergence_engine_kernel.documents.create import create_source

SOURCE = Path(clock.__file__).resolve().parent
# The westernmost zone, UTC-12: at 03:50Z its local day is still the day before.
WEST_OF_UTC = "Etc/GMT+12"
LATE_AT_NIGHT_IN_THE_WEST = datetime.datetime(2026, 12, 29, 3, 50, tzinfo=datetime.UTC)
# The source a fact made here cites, saved with a fixed time-ordered UUID.
SOURCE_UUID = "00000000-0000-7000-8000-000000000001"


def _reread_local_zone() -> None:
    """The C library rereads TZ on each local-time call; `time.tzset`, where the build has it, refreshes Python's copy too."""
    if hasattr(time, "tzset"):
        time.tzset()


def _set_local_zone(monkeypatch: pytest.MonkeyPatch, zone: str) -> None:
    monkeypatch.setenv("TZ", zone)
    _reread_local_zone()


@pytest.fixture
def restore_local_zone() -> Iterator[None]:
    yield
    _reread_local_zone()  # after monkeypatch has put TZ back


@pytest.fixture
def local_day_differs_from_utc(monkeypatch: pytest.MonkeyPatch, restore_local_zone: None) -> None:
    """A local zone whose date differs from UTC's at this real moment: UTC-12 before noon UTC, UTC+14 after it."""
    _set_local_zone(monkeypatch, "Etc/GMT+12" if datetime.datetime.now(datetime.UTC).hour < 12 else "Etc/GMT-14")
    assert datetime.date.today() != datetime.datetime.now(datetime.UTC).date()


@pytest.fixture
def pinned_late_night_in_the_west(monkeypatch: pytest.MonkeyPatch, restore_local_zone: None) -> None:
    _set_local_zone(monkeypatch, WEST_OF_UTC)
    monkeypatch.setattr(document_cli, "now", lambda: LATE_AT_NIGHT_IN_THE_WEST)


def _utc_days_around(action: object) -> set[str]:
    """The UTC dates before and after `action` runs, so a test never fails for crossing midnight UTC while it runs."""
    before = datetime.datetime.now(datetime.UTC).date().isoformat()
    assert callable(action)
    action()
    return {before, datetime.datetime.now(datetime.UTC).date().isoformat()}


class TestClock:
    def test_now_is_aware_and_in_utc(self) -> None:
        moment = clock.now()
        assert moment.utcoffset() == datetime.timedelta(0)

    def test_today_is_the_utc_date_not_the_local_one(self, local_day_differs_from_utc: None) -> None:
        days = _utc_days_around(lambda: None)
        assert clock.today().isoformat() in days
        assert datetime.date.today().isoformat() not in days


class TestNewDocumentsTakeTheUtcDay:
    def test_a_decision_made_on_the_real_clock_is_dated_by_utc(
        self, engine_repository: Path, local_day_differs_from_utc: None, capsys: pytest.CaptureFixture[str]
    ) -> None:
        arguments = ["new", "--root", str(engine_repository), "decision", "--slug", "d", "--title", "D", "--concern", "vocabulary"]
        days = _utc_days_around(lambda: document_main(arguments))
        written = capsys.readouterr().out.strip()
        day = re.search(r"(\d{4}-\d{2}-\d{2})-d\.md$", written)
        assert day is not None and day.group(1) in days
        assert f"decided_on: {day.group(1)}\n" in (engine_repository / written).read_text()

    def test_a_decision_at_0350z_is_dated_that_utc_day_in_every_part(
        self, engine_repository: Path, pinned_late_night_in_the_west: None, capsys: pytest.CaptureFixture[str]
    ) -> None:
        arguments = ["new", "--root", str(engine_repository), "decision", "--slug", "d", "--title", "D", "--concern", "vocabulary"]
        assert document_main(arguments) == 0
        written = capsys.readouterr().out.strip()
        assert written == "decisions/2026/12/2026-12-29-d.md"
        text = (engine_repository / written).read_text()
        assert "decision_slug: 2026-12-29-d\n" in text and "decided_on: 2026-12-29\n" in text

    @pytest.mark.parametrize(
        "kind_arguments, expected_path, expected_line",
        [
            (
                ["fact", "--slug", "f", "--title", "F", "--cites-source", "{source_uuid}", "--recheck-when", "it moves"],
                "facts/f.md",
                "concluded_on: 2026-12-29\n",
            ),
            (
                ["waiver", "--slug", "w", "--title", "W", "--check", "FIELD_VALUE", "--path", "README.md"],
                "waivers/2026/12/2026-12-29-w.md",
                "waived_on: 2026-12-29\n",
            ),
        ],
    )
    def test_other_dated_kinds_take_the_utc_day(
        self,
        engine_repository: Path,
        pinned_late_night_in_the_west: None,
        capsys: pytest.CaptureFixture[str],
        kind_arguments: list[str],
        expected_path: str,
        expected_line: str,
    ) -> None:
        create_source(engine_repository, "read", "Read", "statement", "a member, 2026-12-29", "Said.\n", mint=lambda: SOURCE_UUID)
        given = [argument.format(source_uuid=SOURCE_UUID) for argument in kind_arguments]
        assert document_main(["new", "--root", str(engine_repository), *given]) == 0
        written = capsys.readouterr().out.strip()
        assert written == expected_path
        assert expected_line in (engine_repository / written).read_text()

    def test_a_given_date_is_kept_whatever_the_clock_says(
        self, engine_repository: Path, pinned_late_night_in_the_west: None, capsys: pytest.CaptureFixture[str]
    ) -> None:
        arguments = ["--slug", "d", "--title", "D", "--concern", "vocabulary", "--date", "2026-11-25"]
        assert document_main(["new", "--root", str(engine_repository), "decision", *arguments]) == 0
        assert capsys.readouterr().out.strip() == "decisions/2026/11/2026-11-25-d.md"


NAIVE_CLOCK_CALL = re.compile(r"\bdate\.today\(\)|\butcnow\(\)|\bdatetime\.now\(\s*\)|\bfromtimestamp\([^,()]*\)")


class TestNoToolReadsTheLocalClock:
    def test_no_source_file_reads_a_local_or_naive_clock(self) -> None:
        offenders = [
            f"{path.relative_to(SOURCE)}:{number}"
            for path in sorted(SOURCE.rglob("*.py"))
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1)
            if NAIVE_CLOCK_CALL.search(line)
        ]
        assert offenders == []

    @pytest.mark.parametrize(
        "line", ["datetime.date.today()", "datetime.datetime.utcnow()", "datetime.datetime.now()", "datetime.datetime.fromtimestamp(x)"]
    )
    def test_the_tripwire_catches_each_local_clock_form(self, line: str) -> None:
        assert NAIVE_CLOCK_CALL.search(line)

    @pytest.mark.parametrize("line", ["datetime.datetime.now(datetime.UTC)", "datetime.datetime.fromtimestamp(x, tz=datetime.UTC)"])
    def test_the_tripwire_passes_a_utc_clock(self, line: str) -> None:
        assert not NAIVE_CLOCK_CALL.search(line)


def test_the_suite_leaves_the_local_zone_as_it_found_it() -> None:
    assert os.environ.get("TZ") != WEST_OF_UTC
