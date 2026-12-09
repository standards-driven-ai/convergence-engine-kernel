"""Writing files whole and in one step, and serializing the writers of one directory; and naming a tool runnably."""

import fcntl
import os
from pathlib import Path
from typing import Any

import pytest

from convergence_engine_kernel.atomic_files import create_atomically, exclusive_lock, replace_atomically
from convergence_engine_kernel.tool_commands import runnable


def held_elsewhere(directory: Path) -> bool:
    """Whether another holder has the directory's lock: a second, non-blocking attempt on its own descriptor."""
    descriptor = os.open(directory, os.O_RDONLY)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return True
    finally:
        os.close(descriptor)
    return False


def interrupted(*arguments: Any) -> None:
    raise OSError("disk full")


class TestExclusiveLock:
    def test_the_lock_excludes_other_holders_until_the_block_ends(self, tmp_path: Path) -> None:
        with exclusive_lock(tmp_path):
            assert held_elsewhere(tmp_path)
        assert not held_elsewhere(tmp_path)

    def test_the_lock_is_released_when_the_block_raises(self, tmp_path: Path) -> None:
        with pytest.raises(RuntimeError), exclusive_lock(tmp_path):
            raise RuntimeError("the work failed")
        assert not held_elsewhere(tmp_path)

    def test_a_missing_directory_is_created(self, tmp_path: Path) -> None:
        with exclusive_lock(tmp_path / "runs"):
            assert (tmp_path / "runs").is_dir()


class TestReplaceAtomically:
    def test_a_new_file_is_written(self, tmp_path: Path) -> None:
        replace_atomically(tmp_path / "runs" / "a.yaml", "first\n")
        assert (tmp_path / "runs" / "a.yaml").read_text() == "first\n"

    def test_a_shorter_text_replaces_a_longer_one_whole(self, tmp_path: Path) -> None:
        path = tmp_path / "a.yaml"
        replace_atomically(path, "a much longer first version\n}\n")
        replace_atomically(path, "short\n")
        assert path.read_text() == "short\n"
        assert [entry.name for entry in tmp_path.iterdir()] == ["a.yaml"]

    @pytest.mark.parametrize("failing", ["replace", "fsync"])
    def test_a_failed_write_leaves_the_old_file_and_no_temporary_one(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failing: str
    ) -> None:
        path = tmp_path / "a.yaml"
        path.write_text("old\n")
        monkeypatch.setattr(os, failing, interrupted)
        with pytest.raises(OSError, match="disk full"):
            replace_atomically(path, "new\n")
        assert path.read_text() == "old\n"
        assert [entry.name for entry in tmp_path.iterdir()] == ["a.yaml"]


class TestCreateAtomically:
    def test_a_new_file_is_written_and_nothing_else(self, tmp_path: Path) -> None:
        create_atomically(tmp_path / "runs" / "a.yaml", "first\n")
        assert [entry.name for entry in (tmp_path / "runs").iterdir()] == ["a.yaml"]
        assert (tmp_path / "runs" / "a.yaml").read_text() == "first\n"

    def test_an_existing_file_is_refused_and_kept(self, tmp_path: Path) -> None:
        path = tmp_path / "a.yaml"
        path.write_text("old\n")
        with pytest.raises(FileExistsError):
            create_atomically(path, "new\n")
        assert path.read_text() == "old\n"
        assert [entry.name for entry in tmp_path.iterdir()] == ["a.yaml"]

    def test_a_failed_write_leaves_no_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(os, "fsync", interrupted)
        with pytest.raises(OSError, match="disk full"):
            create_atomically(tmp_path / "a.yaml", "new\n")
        assert list(tmp_path.iterdir()) == []


class TestRunnable:
    @pytest.mark.parametrize(
        "command, expected",
        [
            ("engine-lint .", "uv run --frozen engine-lint ."),
            ("engine-procedure record r s live", "uv run --frozen engine-procedure record r s live"),
        ],
    )
    def test_a_tool_is_run_through_uv_never_from_path(self, command: str, expected: str) -> None:
        assert runnable(command) == expected
