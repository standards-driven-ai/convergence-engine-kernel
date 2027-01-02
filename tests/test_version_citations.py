"""Citation versions: `v{n}` for a merged version, `v{base}+{tag}` for an unmerged Change's, and the rewrite between."""

from pathlib import Path

import pytest

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.migrations.cli import main as migrate_main
from convergence_engine_kernel.versions import queries
from convergence_engine_kernel.versions.citations import Citation
from convergence_engine_kernel.versions.cli import main as versions_main
from convergence_engine_kernel.versions.index import refresh
from convergence_engine_kernel.versions.numbering import (
    numbered_front_matter,
    numbers_now,
    open_change_coverage,
    open_change_migrations,
    renumbered_front_matter,
    version_to_cite,
    versioned_read_points,
)
from convergence_engine_kernel.versions.version_form import (
    MergedVersion,
    PendingVersion,
    change_tag,
    changes_named,
    parsed_version,
    tag_names,
)
from tests.versions_repository import Covered, Repository, change_uuid, document_text, standing_uuid

DOCUMENT = standing_uuid(1)
OTHER = standing_uuid(2)
DOCUMENT_PATH = "decisions/record.md"
CITING_PATH = "decisions/citing.md"


def tag(change: str, length: int = 6) -> str:
    return change.replace("-", "")[-length:]


def citation(version: str) -> Citation:
    return Citation("cites_decisions", DOCUMENT, "record", None, version)


def citing_text(*versions: str, document_uuid: str = DOCUMENT) -> str:
    entries = "".join(
        f'  - {{document_kind: decision, document_uuid: {document_uuid}, document_title: "record", version: {version}}}\n'
        for version in versions
    )
    return document_text(OTHER, "citing", "Cites.", f"cites_decisions:\n{entries}")


def seeded(path: Path) -> Repository:
    repository = Repository(path)
    repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "First."))
    repository.write_change(change_uuid(1), [Covered(DOCUMENT, "added")])
    repository.commit("Add the record", change_uuid(1))
    return repository


def alter(repository: Repository, number: int, body: str) -> str:
    edits = {DOCUMENT_PATH: document_text(DOCUMENT, "record", body)}
    return repository.request(f"request-{number}", "squash", change_uuid(number), [Covered(DOCUMENT, "altered")], edits)


class TestVersionForm:
    def test_a_merged_and_a_pending_version_parse_and_print_back(self) -> None:
        assert parsed_version("v3") == MergedVersion(3) and str(MergedVersion(3)) == "v3"
        assert parsed_version("v3+0a1b2c") == PendingVersion(3, "0a1b2c") and str(PendingVersion(3, "0a1b2c")) == "v3+0a1b2c"

    @pytest.mark.parametrize("text", ["v0", "3", "v", "v3+", "v3+0a1b2", "v3+0A1B2C", "v03", "v3+0a1b2c+1", None, 3])
    def test_anything_else_is_not_a_version(self, text: object) -> None:
        assert parsed_version(text) is None

    def test_a_tag_is_the_end_of_the_uuid_and_names_only_changes_ending_so(self) -> None:
        change = change_uuid(0xABCDEF)
        assert change_tag(change, []) == "abcdef" and tag_names(change, "abcdef") and tag_names(change, "0abcdef")
        assert not tag_names(change_uuid(1), "abcdef")
        assert changes_named("abcdef", [change, change_uuid(1), change]) == [change]

    def test_a_tag_lengthens_until_no_other_change_ends_the_same(self) -> None:
        first, second, third = change_uuid(0x1ABCDEF), change_uuid(0x2ABCDEF), change_uuid(0x11ABCDEF)
        assert change_tag(first, [first]) == "abcdef"  # itself is no collision
        assert change_tag(first, [second]) == "1abcdef"
        assert change_tag(first, [second, third]) == "01abcdef"


class TestResolvingVersions:
    def test_each_number_is_read_where_its_change_reached_the_line(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        added = repository.head()
        second = alter(repository, 2, "Second.")
        index = refresh(tmp_path)
        first_read, second_read = (queries.cited_commit(index, tmp_path, citation(v)) for v in ("v1", "v2"))
        assert isinstance(first_read, queries.CitedCommit) and first_read.commit == added
        assert isinstance(second_read, queries.CitedCommit) and second_read.commit == second
        found = queries.cited_commit(index, tmp_path, citation("v3"))
        assert isinstance(found, queries.VersionNotResolvable) and "v2 is its newest" in found.detail

    def test_a_document_made_before_change_records_has_its_first_landing_as_v1(self, tmp_path: Path) -> None:
        repository = Repository(tmp_path)
        repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", "Before Changes."))
        before = repository.commit("Add the record, before Change records")
        repository.write("notes.md", "unrelated\n")
        unrelated = repository.commit("Unrelated")
        alter(repository, 2, "Second.")
        index = refresh(tmp_path)
        found = queries.cited_commit(index, tmp_path, citation("v1"))
        assert isinstance(found, queries.CitedCommit) and found.commit == before and found.commit != unrelated
        assert queries.citation_state(index, tmp_path, citation("v1")).status == "out-of-date"

    def test_a_pending_version_resolves_by_its_tag_whatever_its_base(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        merged = alter(repository, 2, "Second.")
        index = refresh(tmp_path)
        for base in (1, 7):
            found = queries.cited_commit(index, tmp_path, citation(f"v{base}+{tag(change_uuid(2))}"))
            assert isinstance(found, queries.CitedCommit) and found.commit == merged

    def test_a_tag_naming_no_merged_change_is_pending(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        found = queries.cited_commit(refresh(tmp_path), tmp_path, citation(f"v1+{tag(change_uuid(9))}"))
        assert isinstance(found, queries.VersionPending)


class TestNumberingPendingVersions:
    def test_flow_and_block_entries_are_rewritten_and_others_kept(self) -> None:
        front_matter = (
            "title: x\n"
            "cites_decisions:\n"
            f'  - {{document_kind: decision, document_uuid: {DOCUMENT}, document_title: "r", version: v1+aaaaaa}}\n'
            f"  - document_kind: decision\n    document_uuid: {OTHER}\n    document_title: r\n    version: 'v2+bbbbbb'\n"
            f'  - {{document_kind: decision, document_uuid: {DOCUMENT}, document_title: "r", version: v1+cccccc}}\n'
            f'  - {{document_kind: decision, document_uuid: {DOCUMENT}, document_title: "r", version: v1}}\n'
        )
        numbers = {(DOCUMENT, "aaaaaa"): 2, (OTHER, "bbbbbb"): 5}
        numbered = numbered_front_matter(front_matter, lambda document, version: numbers.get((document, version.tag)))
        assert numbered.rewritten == 2
        assert "version: v2}" in numbered.text and "    version: v5\n" in numbered.text
        assert "version: v1+cccccc}" in numbered.text and "version: v1}" in numbered.text

    def test_a_version_key_outside_a_reference_object_is_left_alone(self) -> None:
        front_matter = "document_schema_version: 2\nversion: v1+aaaaaa\n"
        assert numbered_front_matter(front_matter, lambda _document, _version: 9).rewritten == 0

    def test_the_command_numbers_merged_tags_and_check_reports_them(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        repository = seeded(tmp_path)
        alter(repository, 2, "Second.")
        pending = f"v1+{tag(change_uuid(2))}"
        repository.write(CITING_PATH, citing_text(pending, f"v1+{tag(change_uuid(9))}"))
        repository.commit("Cite")
        assert versions_main(["--root", str(tmp_path), "number-citations", "--check"]) == 1
        assert (tmp_path / CITING_PATH).read_text().count(pending) == 1
        assert versions_main(["--root", str(tmp_path), "number-citations"]) == 0
        text = (tmp_path / CITING_PATH).read_text()
        assert "version: v2}" in text and pending not in text and f"v1+{tag(change_uuid(9))}" in text
        assert versions_main(["--root", str(tmp_path), "number-citations", "--check"]) == 0
        assert "numbered 1 pending version(s)" in capsys.readouterr().out

    def test_the_migrate_flag_numbers_them_and_is_off_by_default(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        alter(repository, 2, "Second.")
        pending = f"v1+{tag(change_uuid(2))}"
        repository.write(CITING_PATH, citing_text(pending))
        repository.commit("Cite")
        migrate_main([str(tmp_path)])
        assert pending in (tmp_path / CITING_PATH).read_text()
        assert migrate_main([str(tmp_path), "--check", "--number-pending-citations"]) == 1
        migrate_main([str(tmp_path), "--number-pending-citations"])
        assert "version: v2}" in (tmp_path / CITING_PATH).read_text()


class TestVersionToCite:
    def test_a_merged_document_is_cited_by_number(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        repository = seeded(tmp_path)
        alter(repository, 2, "Second.")
        assert version_to_cite(refresh(tmp_path), DOCUMENT, {}, None) == "v2"
        assert versions_main(["--root", str(tmp_path), "cite", DOCUMENT]) == 0
        assert capsys.readouterr().out.strip() == "v2"

    def test_an_open_change_covering_it_is_cited_by_tag_lengthened_past_merged_ones(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        alter(repository, 0x1000002, "Second.")
        open_change = change_uuid(0x2000002)  # ends as the merged Change does
        repository.start_branch("request")
        repository.write_change(open_change, [Covered(DOCUMENT, "altered")])
        repository.commit("Open", open_change)
        index = refresh(tmp_path, "main")
        coverage = open_change_coverage(tmp_path, [path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*.md")], index)
        assert coverage == {open_change: frozenset({DOCUMENT})}
        assert version_to_cite(index, DOCUMENT, coverage, None) == f"v2+{tag(open_change, 7)}"
        assert version_to_cite(index, OTHER, coverage, None) == "v1"

    def test_a_backlog_item_takes_no_version_to_cite(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        repository = seeded(tmp_path)
        repository.write("backlog/a-gap.md", document_text(OTHER, "a-gap", "x"))
        repository.commit("Log a gap")
        index = refresh(tmp_path)
        with pytest.raises(InvalidArgument, match="takes no version"):
            version_to_cite(index, OTHER, {}, None)
        assert version_to_cite(index, DOCUMENT, {}, None) == "v1"
        assert versions_main(["--root", str(tmp_path), "cite", OTHER]) == 2
        assert "takes no version" in capsys.readouterr().err

    def test_of_several_open_changes_the_earliest_is_named_and_any_may_be(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        index = refresh(tmp_path)
        coverage = {change_uuid(8): frozenset({DOCUMENT}), change_uuid(7): frozenset({DOCUMENT})}
        assert version_to_cite(index, DOCUMENT, coverage, None) == f"v1+{tag(change_uuid(7))}"
        assert version_to_cite(index, DOCUMENT, coverage, change_uuid(8)) == f"v1+{tag(change_uuid(8))}"
        with pytest.raises(InvalidArgument):
            version_to_cite(index, DOCUMENT, coverage, change_uuid(9))

    def test_a_change_that_only_migrates_it_gives_way_to_the_one_that_alters_it(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        index = refresh(tmp_path)
        coverage = {change_uuid(7): frozenset({DOCUMENT}), change_uuid(8): frozenset({DOCUMENT})}
        migrating = {change_uuid(7): frozenset({DOCUMENT})}
        assert version_to_cite(index, DOCUMENT, coverage, None, migrating) == f"v1+{tag(change_uuid(8))}"

    def test_of_only_migrating_changes_the_earliest_is_named(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        index = refresh(tmp_path)
        coverage = {change_uuid(7): frozenset({DOCUMENT}), change_uuid(8): frozenset({DOCUMENT})}
        migrating = {change_uuid(7): frozenset({DOCUMENT}), change_uuid(8): frozenset({DOCUMENT})}
        assert version_to_cite(index, DOCUMENT, coverage, None, migrating) == f"v1+{tag(change_uuid(7))}"

    def test_a_change_migrating_another_document_does_not_give_way(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        index = refresh(tmp_path)
        coverage = {change_uuid(8): frozenset({DOCUMENT, OTHER}), change_uuid(7): frozenset({DOCUMENT})}
        # Neither only migrates RECORD, so neither gives way: the earliest is named.
        assert version_to_cite(index, DOCUMENT, coverage, None, {change_uuid(8): frozenset({OTHER})}) == f"v1+{tag(change_uuid(7))}"

    def test_migrating_coverage_is_read_from_the_open_change_records(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        repository.start_branch("request")
        migrating_change, altering_change = change_uuid(0x2000007), change_uuid(0x2000008)
        repository.write_change(migrating_change, [Covered(DOCUMENT, "migrated"), Covered(OTHER, "added")])
        repository.commit("Migrate", migrating_change)
        repository.write_change(altering_change, [Covered(DOCUMENT, "altered")])
        repository.commit("Alter", altering_change)
        index = refresh(tmp_path, "main")
        paths = [path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*.md")]
        assert open_change_migrations(tmp_path, paths, index) == {migrating_change: frozenset({DOCUMENT})}
        coverage = open_change_coverage(tmp_path, paths, index)
        migrating = open_change_migrations(tmp_path, paths, index)
        assert version_to_cite(index, DOCUMENT, coverage, None, migrating).endswith(tag(altering_change))


class TestRetiredReadPoints:
    COMMIT, ELSEWHERE_COMMIT = "a" * 40, "b" * 40

    def number_at(self, document_uuid: str, commit: str) -> int | None:
        return {(DOCUMENT, self.COMMIT): 3, (OTHER, self.COMMIT): 1}.get((document_uuid, commit))

    def test_a_citations_own_read_point_becomes_its_version_in_flow_and_block_style(self) -> None:
        front_matter = (
            "cites_decisions:\n"
            f'  - {{document_kind: decision, document_uuid: {DOCUMENT}, document_title: "r", read_at_commit: {self.COMMIT}}}\n'
            f"  - document_kind: decision\n    document_uuid: {OTHER}\n    document_title: o\n    read_at_commit: '{self.COMMIT}'\n"
        )
        found = versioned_read_points(front_matter, self.number_at)
        assert (found.rewritten, found.unresolved) == (2, 0)
        assert 'document_title: "r", version: v3}' in found.text and "    version: v1\n" in found.text
        assert "read_at_commit" not in found.text

    def test_the_results_read_point_is_written_into_each_citation_naming_none_then_removed(self) -> None:
        front_matter = (
            f"title: x\nread_at_commit: {self.COMMIT}\ncites_decisions:\n"
            f'  - {{document_kind: decision, document_uuid: {DOCUMENT}, document_title: "r"}}\n'
            f'  - {{document_kind: decision, document_uuid: {DOCUMENT}, document_title: "r", version: v1}}\n'
            f"  - document_kind: decision\n    document_uuid: {OTHER}\n    document_title: o\n"
        )
        found = versioned_read_points(front_matter, self.number_at)
        assert found.rewritten == 2 and "read_at_commit" not in found.text
        assert 'document_title: "r", version: v3}' in found.text and 'document_title: "r", version: v1}' in found.text
        assert f"    document_uuid: {OTHER}\n    document_title: o\n    version: v1\n" in found.text

    def test_a_read_point_that_cannot_be_told_is_left_and_counted(self) -> None:
        front_matter = (
            f"read_at_commit: {self.ELSEWHERE_COMMIT}\ncites_decisions:\n"
            f'  - {{document_kind: decision, document_uuid: {DOCUMENT}, document_title: "r"}}\n'
            f'  - {{document_kind: decision, document_uuid: {DOCUMENT}, document_title: "r", workspace_uuid: {OTHER}, '
            f"read_at_commit: {self.COMMIT}}}\n"
        )
        found = versioned_read_points(front_matter, self.number_at)
        assert (found.rewritten, found.unresolved) == (0, 2)
        assert found.text == front_matter  # the result's read point stays while any citation still needs it


class TestRenumbering:
    """At the pin move that brings the count of states, citations written under the count of altering Changes are moved."""

    def test_a_merged_v1_takes_the_number_now_and_a_pending_version_is_left(self) -> None:
        front = f"cites_decisions:\n  - {{document_kind: decision, document_uuid: {DOCUMENT}, version: v1}}\n"
        front += f"  - {{document_kind: decision, document_uuid: {OTHER}, version: v1+{tag(change_uuid(3))}}}\n"
        found = renumbered_front_matter(front, {DOCUMENT: 4, OTHER: 7}.get)
        assert found.rewritten == 1
        assert "version: v4}" in found.text and f"version: v1+{tag(change_uuid(3))}}}" in found.text

    def test_a_document_left_unnumbered_and_a_number_already_right_are_untouched(self) -> None:
        front = f"cites_decisions:\n  - {{document_kind: decision, document_uuid: {DOCUMENT}, version: v1}}\n"
        assert renumbered_front_matter(front, lambda document_uuid: None).rewritten == 0
        assert renumbered_front_matter(front, lambda document_uuid: 1).rewritten == 0

    def test_the_count_of_states_is_read_from_history_before_changes(self, tmp_path: Path) -> None:
        repository = Repository(tmp_path)
        for body in ("One.", "Two.", "Three."):
            repository.write(DOCUMENT_PATH, document_text(DOCUMENT, "record", body))
            repository.commit(body)
        repository.write(CITING_PATH, citing_text("v1", f"v1+{tag(change_uuid(9))}"))
        repository.commit("A citing record, before Changes")
        assert migrate_main([str(tmp_path), "--renumber-citations", "--check"]) == 1
        assert migrate_main([str(tmp_path), "--renumber-citations"]) == 0
        text = (tmp_path / CITING_PATH).read_text()
        assert "version: v3}" in text and f"version: v1+{tag(change_uuid(9))}}}" in text

    def test_it_is_refused_once_a_change_has_merged(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        with pytest.raises(InvalidArgument, match="renumber those citations by hand"):
            numbers_now(refresh(tmp_path))
