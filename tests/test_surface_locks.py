"""engine-surface-lock: what a record's `locks:` states, and taking, releasing and listing its locks all or none
(pattern:exclusive-surface-lock)."""

import datetime
import subprocess
from pathlib import Path

import pytest
import yaml

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.surface_locks.cli import main, run
from convergence_engine_kernel.surface_locks.locks import (
    LOCKS_DIRECTORY,
    HeldLock,
    Holder,
    LocksNotStated,
    holder_from,
    is_stale,
    lock_directory,
    lock_text,
    locks_are_stated,
    record_citation,
    stated_surfaces,
)

NOW = datetime.datetime(2026, 12, 28, 10, 0, tzinfo=datetime.UTC)


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    root = tmp_path / "repository"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    return root


def record_file(root: Path, locks: str, slug: str = "update-profile", kind: str = "process") -> Path:
    path = root / f"{slug}.md"
    path.write_text(
        f"---\n{kind}_uuid: 00000000-0000-4000-8000-000000000001\n{kind}_slug: {slug}\nlocks: {locks}\n---\n\n# P\n", encoding="utf-8"
    )
    return path


def locks_of(root: Path) -> Path:
    return root / ".git" / LOCKS_DIRECTORY


def take(
    root: Path, record: Path, session: str = "s1", now: datetime.datetime = NOW, minutes: int = 60, mode: str | None = "quiet"
) -> tuple[int, list[str]]:
    argv = ["--root", str(root), "take", "--record", str(record), "--session-id", session, "--max-duration-minutes", str(minutes)]
    return run(argv + (["--mode", mode] if mode is not None else []), now=now)


def release(root: Path, record: Path, session: str = "s1") -> tuple[int, list[str]]:
    return run(["--root", str(root), "release", "--record", str(record), "--session-id", session], now=NOW)


def listed(root: Path, now: datetime.datetime = NOW) -> list[str]:
    return run(["--root", str(root), "list"], now=now)[1]


# What `locks:` states


@pytest.mark.parametrize("value", ["none", ["profile"], ["profile", "site-bio"], ["a1"]])
def test_locks_are_stated_as_none_or_distinct_surface_names(value: object) -> None:
    assert locks_are_stated(value)


@pytest.mark.parametrize(
    "value",
    [None, [], "", "profile", ["profile", "profile"], ["none"], ["Profile"], ["../x"], ["a b"], ["-a"], [1], {"a": 1}, "None", True],
)
def test_anything_else_does_not_state_the_locks(value: object) -> None:
    assert not locks_are_stated(value)


def test_the_surfaces_are_read_in_order_and_none_names_no_surface() -> None:
    assert stated_surfaces({"locks": ["b", "a"]}) == ("b", "a")
    assert stated_surfaces({"locks": "none"}) == ()


@pytest.mark.parametrize("front_matter", [None, {}, {"locks": []}, {"locks": "everything"}])
def test_a_record_that_does_not_state_its_locks_is_refused(front_matter: dict[str, object] | None) -> None:
    with pytest.raises(LocksNotStated, match="`locks:` holds `none`"):
        stated_surfaces(front_matter)


def test_a_record_is_cited_by_its_kind_and_slug_else_by_the_fallback() -> None:
    assert record_citation({"process_uuid": "x", "process_slug": "edit"}, "f.md") == "process:edit"
    assert record_citation({"interview_module_slug": "stage"}, "f.md") == "interview-module:stage"
    assert record_citation({"title": "T"}, "f.md") == "f.md"
    assert record_citation({"pattern_slug": ""}, "f.md") == "f.md"


# The lock file


def test_a_lock_file_round_trips_its_holder_in_utc() -> None:
    holder = Holder("s1", "process:edit", NOW, 30, "quiet")
    text = lock_text(holder)
    assert "acquired_at: 2026-12-28T10:00:00Z" in text
    assert holder_from(yaml.safe_load(text)) == holder


def test_a_holder_without_a_mode_leaves_the_field_out() -> None:
    text = lock_text(Holder("s1", "process:edit", NOW, 30))
    assert "mode" not in text


@pytest.mark.parametrize(
    "data",
    [
        None,
        "text",
        {},
        {"session_id": "s", "record": "r", "acquired_at": "2026-12-28T10:00:00", "max_duration_minutes": 5},
        {"session_id": "s", "record": "r", "acquired_at": "2026-12-28T10:00:00Z", "max_duration_minutes": 0},
        {"session_id": "s", "record": "r", "acquired_at": "2026-12-28T10:00:00Z", "max_duration_minutes": True},
        {"session_id": "s", "record": "r", "acquired_at": "2026-12-28T10:00:00Z", "max_duration_minutes": "5"},
        {"session_id": 1, "record": "r", "acquired_at": "2026-12-28T10:00:00Z", "max_duration_minutes": 5},
        {"session_id": "s", "record": None, "acquired_at": "2026-12-28T10:00:00Z", "max_duration_minutes": 5},
        {"session_id": "s", "record": "r", "acquired_at": "2026-12-28T10:00:00Z", "max_duration_minutes": 5, "mode": 3},
    ],
)
def test_a_file_not_in_a_locks_shape_has_no_holder(data: object) -> None:
    assert holder_from(data) is None


def test_a_lock_is_stale_only_once_past_its_limit_and_an_unreadable_one_always_is() -> None:
    held = HeldLock("profile", Holder("s1", "process:edit", NOW, 30))
    assert not is_stale(held, NOW + datetime.timedelta(minutes=30))
    assert is_stale(held, NOW + datetime.timedelta(minutes=31))
    assert is_stale(HeldLock("profile", None), NOW)


# Where the locks live


def test_the_locks_live_in_the_git_common_directory_every_worktree_shares(repository: Path, tmp_path: Path) -> None:
    subprocess.run(
        [
            "git",
            "-C",
            str(repository),
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.invalid",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            "x",
        ],
        check=True,
    )
    other = tmp_path / "other"
    subprocess.run(["git", "-C", str(repository), "worktree", "add", "-q", str(other)], check=True)
    assert lock_directory(other) == lock_directory(repository) == locks_of(repository).resolve()


def test_a_root_outside_git_is_refused(tmp_path: Path) -> None:
    with pytest.raises(InvalidArgument):
        lock_directory(tmp_path)


# take, release, list


def test_take_creates_one_lock_per_surface_recording_the_holder(repository: Path) -> None:
    code, lines = take(repository, record_file(repository, "[profile, site-bio]"))
    assert (code, lines) == (0, ["process:update-profile: took profile, site-bio"])
    for surface in ("profile", "site-bio"):
        text = (locks_of(repository) / f"{surface}.lock").read_text(encoding="utf-8")
        assert "session_id: s1" in text
        assert "record: process:update-profile" in text
        assert "acquired_at: 2026-12-28T10:00:00Z" in text
        assert "max_duration_minutes: 60" in text
        assert "mode: quiet" in text


def test_a_record_stating_none_takes_and_releases_nothing(repository: Path) -> None:
    record = record_file(repository, "none")
    assert take(repository, record) == (0, ["process:update-profile takes no surface locks"])
    assert release(repository, record) == (0, ["process:update-profile takes no surface locks"])
    assert not locks_of(repository).exists()


def test_a_record_that_does_not_state_its_locks_is_refused_by_the_tool(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    record = record_file(repository, "[]")
    argv = ["--root", str(repository), "take", "--record", str(record), "--session-id", "s1"]
    assert main(argv) == 2
    assert "`locks:` holds `none`" in capsys.readouterr().err
    assert not locks_of(repository).exists()


@pytest.mark.parametrize("contents", ["no front matter\n", "---\n: [\n---\n"])
def test_a_record_without_readable_front_matter_is_refused(repository: Path, contents: str) -> None:
    record = repository / "r.md"
    record.write_text(contents, encoding="utf-8")
    with pytest.raises(InvalidArgument, match="no readable front matter"):
        take(repository, record)


def test_a_missing_record_is_refused(repository: Path) -> None:
    with pytest.raises(InvalidArgument, match="cannot be read"):
        take(repository, repository / "absent.md")


@pytest.mark.parametrize(
    ("session", "minutes", "mode", "message"),
    [(" ", 60, None, "--session-id"), ("s1", 0, None, "--max-duration-minutes"), ("s1", 60, "a\nb", "--mode")],
)
def test_bad_arguments_are_refused_and_nothing_is_taken(
    repository: Path, session: str, minutes: int, mode: str | None, message: str
) -> None:
    with pytest.raises(InvalidArgument, match=message):
        take(repository, record_file(repository, "[profile]"), session=session, minutes=minutes, mode=mode)
    assert not (locks_of(repository) / "profile.lock").exists()


def test_a_fresh_lock_another_session_holds_is_busy_and_nothing_is_taken(repository: Path) -> None:
    take(repository, record_file(repository, "[site-bio]", slug="edit-bio"), session="other", mode=None)
    code, lines = take(repository, record_file(repository, "[profile, site-bio]"), now=NOW + datetime.timedelta(minutes=5))
    assert code == 1
    assert "took no locks" in lines[0]
    assert lines[1] == "site-bio: busy, held by session 'other' for process:edit-bio since 2026-12-28T10:00:00Z, at most 60 min"
    assert not (locks_of(repository) / "profile.lock").exists(), "the lock taken first is released again"


def test_every_lock_in_the_way_is_reported(repository: Path) -> None:
    take(repository, record_file(repository, "[a, b]", slug="first"), session="other")
    code, lines = take(repository, record_file(repository, "[a, b, c]"))
    assert code == 1
    assert [line.split(":")[0] for line in lines[1:]] == ["a", "b"]
    assert not (locks_of(repository) / "c.lock").exists()


def test_a_stale_lock_is_reported_and_never_deleted(repository: Path) -> None:
    take(repository, record_file(repository, "[profile]", slug="edit"), session="other", minutes=30)
    code, lines = take(repository, record_file(repository, "[profile]"), now=NOW + datetime.timedelta(minutes=31))
    assert code == 1
    assert lines[1].startswith("profile: stale")
    assert (locks_of(repository) / "profile.lock").exists()


def test_an_unreadable_lock_file_is_reported_not_used(repository: Path) -> None:
    locks_of(repository).mkdir()
    (locks_of(repository) / "profile.lock").write_text("not: [a lock", encoding="utf-8")
    code, lines = take(repository, record_file(repository, "[profile]"))
    assert code == 1
    assert lines[1] == "profile: unreadable lock file; ask a member before removing it"


def test_release_deletes_only_this_sessions_locks(repository: Path) -> None:
    take(repository, record_file(repository, "[site-bio]", slug="edit-bio"), session="other")
    take(repository, record_file(repository, "[profile]", slug="edit-profile"), session="s1")
    code, lines = release(repository, record_file(repository, "[profile, site-bio]"))
    assert code == 1
    assert lines[1].startswith("site-bio: busy, held by session 'other'")
    assert not (locks_of(repository) / "profile.lock").exists()
    assert (locks_of(repository) / "site-bio.lock").exists()


def test_release_leaves_an_unreadable_lock_in_place(repository: Path) -> None:
    locks_of(repository).mkdir()
    (locks_of(repository) / "profile.lock").write_text("[]", encoding="utf-8")
    code, lines = release(repository, record_file(repository, "[profile]"))
    assert code == 1
    assert lines[1].startswith("profile: unreadable")
    assert (locks_of(repository) / "profile.lock").exists()


def test_release_then_take_again_succeeds(repository: Path) -> None:
    record = record_file(repository, "[profile]")
    take(repository, record)
    assert release(repository, record) == (0, ["process:update-profile: released profile"])
    assert take(repository, record, session="s2")[0] == 0


def test_list_shows_each_lock_or_says_none_are_held(repository: Path) -> None:
    assert listed(repository) == ["no surface locks held"]
    take(repository, record_file(repository, "[profile]"))
    assert listed(repository) == [
        "profile: busy, held by session 's1' for process:update-profile, quiet mode since 2026-12-28T10:00:00Z, at most 60 min"
    ]


def test_main_prints_success_to_stdout_and_a_block_to_stderr(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    record = record_file(repository, "[profile]")
    assert main(["--root", str(repository), "take", "--record", str(record), "--session-id", "s1"]) == 0
    assert "took profile" in capsys.readouterr().out
    assert main(["--root", str(repository), "take", "--record", str(record), "--session-id", "s2"]) == 1
    assert "took no locks" in capsys.readouterr().err
