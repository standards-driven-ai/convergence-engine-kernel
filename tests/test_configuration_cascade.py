"""Configuration that cascades by directory, and the sign-off a Change's paths require."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.configuration_cascade import (
    CascadingConfiguration,
    ResolvedSetting,
    governing_files,
)
from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.lint.configuration_checks import (
    check_configuration_described,
    parse_key_descriptions,
    subdirectory_heading,
)
from convergence_engine_kernel.review import battery
from convergence_engine_kernel.review.sign_off import SignOffRequirement, sign_off_line, sign_off_requirement
from tests.test_review import base_config, begin_change, git

FILE = "settings.yaml"


def reader(files: Mapping[str, Mapping[str, Any]]) -> tuple[list[str], Any]:
    """A reader over in-memory files, and the list of paths it was asked for."""
    asked: list[str] = []

    def read(path: str) -> Mapping[str, Any] | None:
        asked.append(path)
        return files.get(path)

    return asked, read


def cascade(files: Mapping[str, Mapping[str, Any]], keys: tuple[str, ...] = ("level", "colour")) -> CascadingConfiguration:
    return CascadingConfiguration(FILE, keys, reader(files)[1])


class TestGoverningFiles:
    def test_a_root_path_is_governed_by_the_root_file_alone(self) -> None:
        assert governing_files(FILE, "README.md") == [FILE]

    def test_a_nested_path_is_governed_from_the_root_down(self) -> None:
        assert governing_files(FILE, "a/b/c.md") == [FILE, f"a/{FILE}", f"a/b/{FILE}"]


class TestResolve:
    def test_the_root_value_applies_everywhere(self) -> None:
        configuration = cascade({FILE: {"level": "low"}})
        assert configuration.resolve("deep/down/file.md")["level"] == ResolvedSetting("low", FILE)

    def test_a_key_no_file_sets_is_absent_and_takes_the_default(self) -> None:
        configuration = cascade({FILE: {"level": "low"}})
        assert "colour" not in configuration.resolve("a.md")
        assert configuration.resolve_key("colour", ["a.md"], "red") == {"a.md": ResolvedSetting("red", "")}

    def test_a_subdirectory_file_governs_its_subtree_and_nothing_else(self) -> None:
        configuration = cascade({FILE: {"level": "low"}, f"docs/{FILE}": {"level": "high"}})
        assert configuration.resolve("docs/guide/a.md")["level"] == ResolvedSetting("high", f"docs/{FILE}")
        assert configuration.resolve("src/a.py")["level"] == ResolvedSetting("low", FILE)
        assert configuration.resolve("docs-old/a.md")["level"] == ResolvedSetting("low", FILE)

    def test_a_deeper_override_wins_within_its_own_subtree(self) -> None:
        configuration = cascade({FILE: {"level": "low"}, f"docs/{FILE}": {"level": "high"}, f"docs/drafts/{FILE}": {"level": "medium"}})
        assert configuration.resolve("docs/drafts/x/a.md")["level"].value == "medium"
        assert configuration.resolve("docs/final/a.md")["level"].value == "high"

    def test_a_subdirectory_overrides_only_the_keys_it_sets(self) -> None:
        configuration = cascade({FILE: {"level": "low", "colour": "red"}, f"docs/{FILE}": {"colour": "blue"}})
        assert configuration.resolve("docs/a.md") == {
            "level": ResolvedSetting("low", FILE),
            "colour": ResolvedSetting("blue", f"docs/{FILE}"),
        }

    def test_a_deeper_mapping_replaces_a_shallower_one_whole(self) -> None:
        configuration = cascade({FILE: {"colour": {"a": 1, "b": 2}}, f"docs/{FILE}": {"colour": {"a": 3}}})
        assert configuration.resolve("docs/x.md")["colour"].value == {"a": 3}

    def test_the_root_file_may_hold_keys_that_do_not_cascade(self) -> None:
        configuration = cascade({FILE: {"level": "low", "base": "main"}})
        assert configuration.resolve("a.md") == {"level": ResolvedSetting("low", FILE)}

    def test_a_subdirectory_file_holding_a_key_that_does_not_cascade_is_refused(self) -> None:
        configuration = cascade({FILE: {"level": "low"}, f"docs/{FILE}": {"level": "high", "base": "other"}})
        with pytest.raises(MalformedDocument, match=r"docs/settings.yaml: .*holds only keys that cascade.*it holds base"):
            configuration.resolve("docs/a.md")

    def test_a_file_that_is_not_a_mapping_is_refused(self) -> None:
        not_a_mapping: Any = ["level"]
        with pytest.raises(MalformedDocument, match="must be a mapping"):
            cascade({FILE: not_a_mapping}).resolve("a.md")

    def test_each_file_is_read_once(self) -> None:
        asked, read = reader({FILE: {"level": "low"}})
        configuration = CascadingConfiguration(FILE, ("level",), read)
        configuration.resolve_key("level", ["docs/a.md", "docs/b.md", "c.md"], "low")
        assert sorted(asked) == sorted([FILE, f"docs/{FILE}"])

    def test_only_a_cascading_key_is_resolved(self) -> None:
        with pytest.raises(ValueError, match="not a cascading key"):
            cascade({}).resolve_key("base", ["a.md"], None)


REVIEW = ".engine-review.yaml"


def requirement(files: Mapping[str, Mapping[str, Any]], *paths: str) -> SignOffRequirement:
    return sign_off_requirement(REVIEW, paths, reader(files)[1])


class TestSignOffRequirement:
    def test_with_no_setting_a_member_signs(self) -> None:
        assert requirement({}, "a.md") == SignOffRequirement("person", "a.md", "")
        assert requirement({}).required

    def test_the_repository_setting_applies_to_every_path(self) -> None:
        assert not requirement({REVIEW: {"change_signer": "none"}}, "a.md", "src/b.py").required

    def test_a_subtree_opts_in_where_the_repository_does_not_sign(self) -> None:
        files = {REVIEW: {"change_signer": "none"}, f"policies/{REVIEW}": {"change_signer": "person"}}
        assert not requirement(files, "src/a.py").required
        assert requirement(files, "policies/retention.md") == SignOffRequirement("person", "policies/retention.md", f"policies/{REVIEW}")

    def test_a_subtree_opts_out_where_the_repository_signs(self) -> None:
        files = {REVIEW: {"change_signer": "person"}, f"notes/{REVIEW}": {"change_signer": "none"}}
        assert requirement(files, "notes/today.md") == SignOffRequirement("none", "notes/today.md", f"notes/{REVIEW}")
        assert requirement(files, "README.md").required

    def test_a_nested_subtree_overrides_its_parent(self) -> None:
        files = {
            REVIEW: {"change_signer": "person"},
            f"notes/{REVIEW}": {"change_signer": "none"},
            f"notes/decisions/{REVIEW}": {"change_signer": "person"},
        }
        assert not requirement(files, "notes/today.md").required
        assert requirement(files, "notes/decisions/a.md").defined_in == f"notes/decisions/{REVIEW}"

    def test_a_change_across_subtrees_needs_a_signature_only_for_the_paths_whose_own_setting_requires_one(self) -> None:
        files = {REVIEW: {"change_signer": "none"}, f"policies/{REVIEW}": {"change_signer": "person"}}
        mixed = requirement(files, "src/a.py", "policies/retention.md", "README.md")
        assert mixed == SignOffRequirement("person", "policies/retention.md", f"policies/{REVIEW}")
        assert mixed.paths_to_sign == ("policies/retention.md",)
        assert mixed.paths_unsigned == ("README.md", "src/a.py")

    def test_a_strict_top_level_does_not_override_a_subdirectory_that_allows_unsigned_changes(self) -> None:
        files = {REVIEW: {"change_signer": "person"}, f"notes/{REVIEW}": {"change_signer": "none"}}
        mixed = requirement(files, "notes/a.md", "src/b.py")
        assert mixed.paths_unsigned == ("notes/a.md",) and mixed.paths_to_sign == ("src/b.py",)

    def test_a_change_wholly_inside_opted_out_subtrees_needs_no_signature(self) -> None:
        files = {
            REVIEW: {"change_signer": "person"},
            f"notes/{REVIEW}": {"change_signer": "none"},
            f"logs/{REVIEW}": {"change_signer": "none"},
        }
        assert not requirement(files, "notes/a.md", "logs/b.md").required
        assert requirement(files, "notes/a.md", "logs/b.md", "src/c.py").required

    def test_an_unknown_value_is_refused(self) -> None:
        with pytest.raises(MalformedDocument, match=r"notes/\.engine-review\.yaml: `robot`"):
            requirement({f"notes/{REVIEW}": {"change_signer": "robot"}}, "notes/a.md")

    def test_a_subdirectory_setting_a_key_that_does_not_cascade_is_refused(self) -> None:
        with pytest.raises(MalformedDocument, match="holds only keys that cascade"):
            requirement({f"notes/{REVIEW}": {"change_signer": "none", "guardrails": {}}}, "notes/a.md")

    def test_the_line_names_the_file_that_decided(self) -> None:
        line = sign_off_line(SignOffRequirement("person", "policies/a.md", f"policies/{REVIEW}"))
        assert line == "Sign-off: person (set by policies/.engine-review.yaml for policies/a.md)"
        mixed = SignOffRequirement("person", "policies/a.md", f"policies/{REVIEW}", ("policies/a.md",), ("notes/b.md",))
        assert sign_off_line(mixed).endswith("for policies/a.md; 1 of 2 paths need a signature, each by its own setting)")
        assert "the default" in sign_off_line(SignOffRequirement("person", "", ""))


class TestCommittedSignOff:
    """The requirement is read from the configuration committed at the merge base, never from the change's own files."""

    @pytest.fixture
    def engine(self, engine_repository: Path) -> Path:
        (engine_repository / REVIEW).write_text(yaml.safe_dump(base_config(change_signer="none")))
        (engine_repository / "policies").mkdir()
        (engine_repository / "policies" / REVIEW).write_text(yaml.safe_dump({"change_signer": "person"}))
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
        assert self.requirement_of(engine) == SignOffRequirement("person", "policies/retention.md", f"policies/{REVIEW}")

    def test_a_change_cannot_opt_itself_out(self, engine: Path) -> None:
        (engine / "policies" / REVIEW).write_text(yaml.safe_dump({"change_signer": "none"}))
        (engine / "policies" / "retention.md").write_text("Keep it a day.\n")
        assert self.requirement_of(engine).required

    def test_moving_a_file_out_of_the_signing_subtree_needs_a_signature(self, engine: Path) -> None:
        git(engine, "mv", "policies/retention.md", "retention.md")
        assert self.requirement_of(engine).deciding_path == "policies/retention.md"


class TestLintOfSubdirectoryFiles:
    described = parse_key_descriptions(
        "---\nregistry_uuid: x\n---\n\n# Keys\n\n## .engine-review.yaml\n\n| Key | Description |\n| --- | --- |\n"
        "| `base` | The base |\n| `change_signer` | Sign-off |\n\n## .engine-review.yaml in a subdirectory\n\n"
        "| Key | Description |\n| --- | --- |\n| `change_signer` | Sign-off for the subtree |\n"
    )

    def test_a_copy_below_the_root_is_checked_against_its_own_section(self) -> None:
        assert subdirectory_heading("notes/.engine-review.yaml", self.described) == ".engine-review.yaml in a subdirectory"
        assert subdirectory_heading(".engine-review.yaml", self.described) is None
        assert subdirectory_heading("notes/.engine-lint.yaml", self.described) is None

    def test_a_cascading_key_passes_and_any_other_is_flagged_where_the_file_sits(self) -> None:
        heading = ".engine-review.yaml in a subdirectory"
        assert check_configuration_described(heading, {"change_signer": "none"}, self.described, "notes/.engine-review.yaml") == []
        findings = check_configuration_described(heading, {"base": "main"}, self.described, "notes/.engine-review.yaml")
        assert [(finding.path, finding.message) for finding in findings] == [
            (
                "notes/.engine-review.yaml",
                "`base` is not described in `registry:configuration-keys` under .engine-review.yaml in a subdirectory",
            )
        ]
