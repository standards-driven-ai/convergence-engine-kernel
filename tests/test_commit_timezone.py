"""Commit dates in the zone commits are dated in (guideline:changes-and-commits § Commit Dates)."""

import subprocess
from pathlib import Path

import pytest

from convergence_engine_kernel import commit_timezone
from convergence_engine_kernel.commit_timezone import (
    commit_timezone_for,
    ident_date,
    offset_mismatches,
    pending_commit_identities,
    refusal,
    zone_offset,
)
from convergence_engine_kernel.errors import InvalidArgument, MalformedDocument
from convergence_engine_kernel.lint.cli import main as lint_main

WINTER = 1798707611  # 2026-12-31T09:00:11Z
SUMMER = 1783328400  # 2026-07-06T09:00:00Z


def identity(seconds: int, offset: str) -> str:
    return f"Someone <someone@example.invalid> {seconds} {offset}\n"


class TestReadingADate:
    def test_an_identity_gives_its_moment_and_offset(self) -> None:
        assert ident_date(identity(WINTER, "-0500")) == (WINTER, "-0500")

    def test_an_identity_without_a_date_is_refused(self) -> None:
        with pytest.raises(MalformedDocument, match="does not end with a git date"):
            ident_date("Someone <someone@example.invalid>")


class TestAZonesOffset:
    @pytest.mark.parametrize(
        ("zone", "seconds", "offset"),
        [
            ("UTC", WINTER, "+0000"),
            ("America/New_York", WINTER, "-0500"),
            ("America/New_York", SUMMER, "-0400"),
            ("Asia/Kolkata", WINTER, "+0530"),
        ],
    )
    def test_the_offset_follows_the_zone_and_the_moment(self, zone: str, seconds: int, offset: str) -> None:
        assert zone_offset(zone, seconds) == offset

    def test_an_unknown_zone_is_refused(self) -> None:
        with pytest.raises(InvalidArgument, match="no IANA time zone"):
            zone_offset("Nowhere/Here", WINTER)


class TestMismatches:
    def test_both_dates_in_the_zone_pass(self) -> None:
        assert offset_mismatches({"author": identity(WINTER, "+0000"), "committer": identity(WINTER, "+0000")}, "UTC") == []

    def test_each_date_in_another_zone_is_named(self) -> None:
        found = offset_mismatches({"author": identity(WINTER, "-0500"), "committer": identity(WINTER, "+0100")}, "UTC")
        assert found == ["the author date carries -0500, where UTC is +0000", "the committer date carries +0100, where UTC is +0000"]

    def test_a_kept_author_date_is_checked_beside_a_fresh_committer_date(self) -> None:
        found = offset_mismatches({"author": identity(WINTER, "-0500"), "committer": identity(WINTER, "+0000")}, "UTC")
        assert found == ["the author date carries -0500, where UTC is +0000"]

    def test_a_group_zone_is_checked_at_each_dates_moment(self) -> None:
        identities = {"author": identity(SUMMER, "-0400"), "committer": identity(WINTER, "-0500")}
        assert offset_mismatches(identities, "America/New_York") == []
        assert offset_mismatches(identities, "UTC") != []

    def test_the_refusal_says_how_to_commit_again_and_gives_the_notice(self) -> None:
        message = refusal(["the author date carries -0500, where UTC is +0000"], "UTC")
        assert "`TZ=UTC git commit …`" in message and "--reset-author" in message
        assert "This is a default: `other.commit_timezone` in `group-configuration.yaml` changes it." in message
        assert "`TZ=Europe/Paris git commit …`" in refusal(["x"], "Europe/Paris")


class TestTheZoneForARepository:
    def test_an_official_repository_dates_its_commits_in_utc(self, tmp_path: Path) -> None:
        (tmp_path / ".engine-lint.yaml").write_text("governed_dirs: []\n")
        assert commit_timezone_for(tmp_path) == "UTC"

    def test_a_workspace_takes_its_groups_setting(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        (tmp_path / ".engine-lint.yaml").write_text("workspace_identity_file: workspace.yaml\n")

        class Settings:
            class configuration:
                @staticmethod
                def setting(key: str) -> object:
                    return type("Resolved", (), {"value": "Europe/Paris" if key == "other.commit_timezone" else None})

        monkeypatch.setattr("convergence_engine_kernel.group_configuration.reading.read_group_settings", lambda _root: Settings)
        assert commit_timezone_for(tmp_path) == "Europe/Paris"


def repository(root: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / ".engine-lint.yaml").write_text("governed_dirs: []\n")
    return root


class TestTheHookCheck:
    def test_git_gives_the_dates_the_commit_will_take(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("GIT_AUTHOR_DATE", f"@{WINTER} -0500")
        monkeypatch.setenv("GIT_COMMITTER_DATE", f"@{WINTER} +0000")
        identities = pending_commit_identities(repository(tmp_path))
        assert ident_date(identities["author"]) == (WINTER, "-0500")
        assert ident_date(identities["committer"]) == (WINTER, "+0000")

    def test_a_commit_dated_in_utc_passes(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("GIT_AUTHOR_DATE", f"@{WINTER} +0000")
        monkeypatch.setenv("GIT_COMMITTER_DATE", f"@{WINTER} +0000")
        assert lint_main(["commit-timezone", "--root", str(repository(tmp_path))]) == 0

    def test_a_commit_dated_in_another_zone_is_refused(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setenv("GIT_AUTHOR_DATE", f"@{WINTER} -0500")
        monkeypatch.setenv("GIT_COMMITTER_DATE", f"@{WINTER} +0000")
        assert lint_main(["commit-timezone", "--root", str(repository(tmp_path))]) == 1
        assert "the author date carries -0500, where UTC is +0000" in capsys.readouterr().err

    def test_git_failing_is_reported(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(commit_timezone, "ROLES", ("nobody",))
        with pytest.raises(InvalidArgument, match="git var GIT_NOBODY_IDENT failed"):
            pending_commit_identities(repository(tmp_path))
