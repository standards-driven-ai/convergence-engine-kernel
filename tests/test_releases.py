"""Release tags and the before-first-release signal (`guideline:versioning` § Release Tags)."""

import subprocess
from pathlib import Path

import pytest

from convergence_engine_kernel.releases import RELEASE_TAG_PATTERN, before_first_release, displayed_version


def repository_with_tags(root: Path, *tags: str, annotated: bool = False) -> Path:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), *identity, "commit", "-q", "--allow-empty", "-m", "first"], check=True)
    for tag in tags:
        subprocess.run(["git", "-C", str(root), *identity, "tag", *(["-a", "-m", tag] if annotated else []), tag], check=True)
    return root


class TestReleaseTagForm:
    @pytest.mark.parametrize(
        ("tag", "released_slug", "version"),
        [
            ("convergence-engine-kernel-v0.1.0", "convergence-engine-kernel", "0.1.0"),
            ("use-case-v12.0.3", "use-case", "12.0.3"),
            ("naming-2-v1.0.0", "naming-2", "1.0.0"),
            ("a-v0.0.0", "a", "0.0.0"),
        ],
    )
    def test_a_slug_a_hyphen_a_v_and_a_normal_version_is_a_release_tag(self, tag: str, released_slug: str, version: str) -> None:
        match = RELEASE_TAG_PATTERN.match(tag)
        assert match is not None
        assert (match.group("released_slug"), match.group("version")) == (released_slug, version)

    @pytest.mark.parametrize(
        "tag",
        [
            "v1.2.3",
            "1.2.3",
            "kernel-1.2.3",
            "kernel-V1.2.3",
            "kernel-vv1.2.3",
            "kernel-v1.2",
            "kernel-v01.2.3",
            "kernel-v1.2.3-rc.1",
            "kernel-v1.2.3+build.5",
            "Kernel-v1.2.3",
            "kernel_name-v1.2.3",
            "-v1.2.3",
            "checkpoint",
        ],
    )
    def test_any_other_tag_is_not_a_release_tag(self, tag: str) -> None:
        assert RELEASE_TAG_PATTERN.match(tag) is None


class TestBeforeTheFirstRelease:
    def test_a_repository_with_no_tag_is_before_its_first_release(self, tmp_path: Path) -> None:
        assert before_first_release(repository_with_tags(tmp_path))

    def test_a_repository_whose_tags_are_none_in_the_form_is_before_its_first_release(self, tmp_path: Path) -> None:
        assert before_first_release(repository_with_tags(tmp_path, "checkpoint", "v1.0.0", "kernel-1.0.0", "kernel-v1.0.0-rc.1"))

    @pytest.mark.parametrize("tag", ["convergence-engine-kernel-v0.1.0", "some-module-v0.1.0"])
    def test_a_tag_in_the_form_ends_it_whatever_was_released(self, tmp_path: Path, tag: str) -> None:
        assert not before_first_release(repository_with_tags(tmp_path, "checkpoint", tag))

    def test_an_annotated_release_tag_ends_it(self, tmp_path: Path) -> None:
        assert not before_first_release(repository_with_tags(tmp_path, "some-module-v0.1.0", annotated=True))

    def test_a_directory_git_cannot_read_fails_closed(self, tmp_path: Path) -> None:
        assert not before_first_release(tmp_path / "missing")


class TestDisplayedVersion:
    @pytest.mark.parametrize(("version", "shown"), [("0.1.0", "v0.1.0"), ("12.0.3", "v12.0.3")])
    def test_a_release_version_is_shown_with_a_v(self, version: str, shown: str) -> None:
        assert displayed_version(version) == shown
