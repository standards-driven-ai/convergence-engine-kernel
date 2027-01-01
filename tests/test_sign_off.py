"""The sign-off a Change's paths require: each path's own `review.change_signer`, as the settings resolve it for that path,
read at the merge base."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.review import battery
from convergence_engine_kernel.review.sign_off import CHANGE_SIGNER, SignOffRequirement, sign_off_line, sign_off_requirement
from tests.test_configuration import settings
from tests.test_review import begin_change, git

OWNERS = ".engine-configuration/group-managed/review.yaml"


def folder(path: str) -> str:
    return f"{path}/{OWNERS}"


def requirement(files: Mapping[str, Mapping[str, Any]], *paths: str) -> SignOffRequirement:
    resolved = settings(files)
    return sign_off_requirement(paths, lambda path: resolved.get(CHANGE_SIGNER, path))


def write_configuration(root: Path, files: Mapping[str, Mapping[str, Any]]) -> None:
    for relative, values in files.items():
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text(yaml.safe_dump(dict(values)))


class TestSignOffRequirement:
    def test_with_no_setting_a_member_signs(self) -> None:
        assert requirement({}, "a.md") == SignOffRequirement("person", "a.md", "")
        assert requirement({}).required

    def test_the_repository_setting_applies_to_every_path(self) -> None:
        assert not requirement({OWNERS: {"change_signer": "none"}}, "a.md", "src/b.py").required

    def test_a_subtree_opts_in_where_the_repository_does_not_sign(self) -> None:
        files = {OWNERS: {"change_signer": "none"}, folder("policies"): {"change_signer": "person"}}
        assert not requirement(files, "src/a.py").required
        assert requirement(files, "policies/retention.md") == SignOffRequirement("person", "policies/retention.md", folder("policies"))

    def test_a_subtree_opts_out_where_the_repository_signs(self) -> None:
        files = {OWNERS: {"change_signer": "person"}, folder("notes"): {"change_signer": "none"}}
        assert requirement(files, "notes/today.md") == SignOffRequirement("none", "notes/today.md", folder("notes"))
        assert requirement(files, "README.md").required

    def test_a_nested_subtree_overrides_its_parent(self) -> None:
        files = {
            OWNERS: {"change_signer": "person"},
            folder("notes"): {"change_signer": "none"},
            folder("notes/decisions"): {"change_signer": "person"},
        }
        assert not requirement(files, "notes/today.md").required
        assert requirement(files, "notes/decisions/a.md").defined_in == folder("notes/decisions")

    def test_a_change_across_subtrees_needs_a_signature_only_for_the_paths_whose_own_setting_requires_one(self) -> None:
        files = {OWNERS: {"change_signer": "none"}, folder("policies"): {"change_signer": "person"}}
        mixed = requirement(files, "src/a.py", "policies/retention.md", "README.md")
        assert mixed == SignOffRequirement("person", "policies/retention.md", folder("policies"))
        assert mixed.paths_to_sign == ("policies/retention.md",)
        assert mixed.paths_unsigned == ("README.md", "src/a.py")

    def test_a_strict_top_level_does_not_override_a_subdirectory_that_allows_unsigned_changes(self) -> None:
        files = {OWNERS: {"change_signer": "person"}, folder("notes"): {"change_signer": "none"}}
        mixed = requirement(files, "notes/a.md", "src/b.py")
        assert mixed.paths_unsigned == ("notes/a.md",) and mixed.paths_to_sign == ("src/b.py",)

    def test_a_change_wholly_inside_opted_out_subtrees_needs_no_signature(self) -> None:
        files = {
            OWNERS: {"change_signer": "person"},
            folder("notes"): {"change_signer": "none"},
            folder("logs"): {"change_signer": "none"},
        }
        assert not requirement(files, "notes/a.md", "logs/b.md").required
        assert requirement(files, "notes/a.md", "logs/b.md", "src/c.py").required

    def test_an_unknown_value_is_refused(self) -> None:
        with pytest.raises(
            MalformedRecord, match=r"notes/\.engine-configuration/group-managed/review\.yaml: `review\.change_signer` is one of"
        ):
            requirement({folder("notes"): {"change_signer": "robot"}}, "notes/a.md")

    def test_a_folder_setting_a_key_that_does_not_cascade_is_refused(self) -> None:
        with pytest.raises(MalformedRecord, match=r"does not cascade|not set here"):
            requirement({folder("notes"): {"change_signer": "none", "default_mode": "hybrid"}}, "notes/a.md")

    def test_the_line_names_the_file_that_decided(self) -> None:
        line = sign_off_line(SignOffRequirement("person", "policies/a.md", folder("policies")))
        assert line == "Sign-off: person (set by policies/.engine-configuration/group-managed/review.yaml for policies/a.md)"
        mixed = SignOffRequirement("person", "policies/a.md", folder("policies"), ("policies/a.md",), ("notes/b.md",))
        assert sign_off_line(mixed).endswith("for policies/a.md; 1 of 2 paths need a signature, each by its own setting)")
        assert "the default" in sign_off_line(SignOffRequirement("person", "", ""))


class TestCommittedSignOff:
    """The requirement is read from the configuration committed at the merge base, never from the change's own files."""

    @pytest.fixture
    def engine(self, engine_repository: Path) -> Path:
        write_configuration(engine_repository, {OWNERS: {"change_signer": "none"}, folder("policies"): {"change_signer": "person"}})
        (engine_repository / "policies" / "retention.md").write_text("Keep it.\n")
        git(engine_repository, "init", "-q", "-b", "main")
        git(engine_repository, "add", "-A")
        git(engine_repository, "commit", "-q", "-m", "start")
        begin_change(engine_repository)
        return engine_repository

    def requirement_of(self, engine: Path) -> SignOffRequirement:
        git(engine, "add", "-A")
        git(engine, "commit", "-q", "-m", "the change")
        return battery.load_change_set(engine, "main", "HEAD", ()).sign_off

    def test_a_change_outside_the_signing_subtree_needs_no_signature(self, engine: Path) -> None:
        (engine / "README.md").write_text("Changed.\n")
        assert not self.requirement_of(engine).required

    def test_a_change_inside_the_signing_subtree_needs_one(self, engine: Path) -> None:
        (engine / "policies" / "retention.md").write_text("Keep it a year.\n")
        assert self.requirement_of(engine) == SignOffRequirement("person", "policies/retention.md", folder("policies"))

    def test_a_change_cannot_opt_itself_out(self, engine: Path) -> None:
        write_configuration(engine, {folder("policies"): {"change_signer": "none"}})
        (engine / "policies" / "retention.md").write_text("Keep it a day.\n")
        assert self.requirement_of(engine).required

    def test_moving_a_file_out_of_the_signing_subtree_needs_a_signature(self, engine: Path) -> None:
        git(engine, "mv", "policies/retention.md", "retention.md")
        assert self.requirement_of(engine).deciding_path == "policies/retention.md"
