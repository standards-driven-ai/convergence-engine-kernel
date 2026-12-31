"""`engine-context-retrieval since-cited` and the one read-point function, over generated git repositories."""

import datetime
import subprocess
from pathlib import Path

import pytest

from convergence_engine_kernel.context_retrieval import cli, relations, since_cited
from convergence_engine_kernel.context_retrieval.catalog import catalog_from_declarations
from convergence_engine_kernel.context_retrieval.index import open_current_index
from convergence_engine_kernel.errors import KernelError
from convergence_engine_kernel.versions import queries, text_diffs
from convergence_engine_kernel.versions.citations import Citation
from convergence_engine_kernel.versions.history import HistoryUnavailable
from convergence_engine_kernel.versions.index import VersionIndex, refresh
from tests.versions_repository import MERGE_METHODS, Covered, Repository, change_uuid, document_text, standing_uuid

TARGET = standing_uuid(11)
SEALED = standing_uuid(12)
CITING = standing_uuid(13)
TARGET_PATH = "guidelines/target.md"
SEALED_PATH = "decisions/sealed.md"
CITING_PATH = "guidelines/citing.md"


def guideline_text(document_uuid: str, slug: str, body: str, extra_front_matter: str = "") -> str:
    return (
        f'---\nguideline_uuid: {document_uuid}\nguideline_slug: {slug}\ntitle: "{slug}"\ndocument_schema_version: 2\nstanding: active\n'
        f"{extra_front_matter}---\n\n# {slug}\n\n{body}\n"
    )


def reference(kind: str, document_uuid: str, title: str, read_point: str = "") -> str:
    return f'  - {{document_kind: {kind}, document_uuid: {document_uuid}, document_title: "{title}"{read_point}}}\n'


def tag(change: str) -> str:
    return change.replace("-", "")[-6:]


def at_version(version: str) -> str:
    return f", version: {version}"


def seeded(path: Path) -> Repository:
    """A repository whose first request adds the living TARGET and the sealed SEALED, with their Change."""
    repository = Repository(path)
    repository.write(TARGET_PATH, guideline_text(TARGET, "target", "Line one.\n\nLine two."))
    repository.write(SEALED_PATH, document_text(SEALED, "sealed", "Fixed."))
    repository.write_change(change_uuid(1), [Covered(TARGET, "added", "guideline"), Covered(SEALED, "added")], title="Add them")
    repository.commit("Add the records", change_uuid(1))
    return repository


def change_target(repository: Repository, number: int, method: str, effect: str, body: str, title: str) -> str:
    edits = {TARGET_PATH: guideline_text(TARGET, "target", body)}
    return repository.request(f"request-{number}", method, change_uuid(number), [Covered(TARGET, effect, "guideline")], edits, title)


def write_citing(repository: Repository, references: str) -> None:
    repository.write(CITING_PATH, guideline_text(CITING, "citing", "Cites.", f"governed_by:\n{references}"))
    repository.commit("Cite")


def answer(root: Path, fields: tuple[str, ...] = ()) -> since_cited.SinceCited:
    index = open_current_index(root)
    reader = relations.Reader(index.conn, index.catalog)
    document = relations.require_subject(reader, CITING_PATH)
    return since_cited.since_cited(reader, root, document, fields, lambda: refresh(root))


def only_view(root: Path) -> since_cited.CitedView:
    views = answer(root).views
    assert len(views) == 1
    return views[0]


# ---------- pure parts ----------


def test_effects_are_marked_altering_or_correcting_and_others_by_name() -> None:
    assert since_cited.effect_mark("altered") == "altering"
    assert since_cited.effect_mark("corrected") == "correcting"
    assert since_cited.effect_mark("superseded") == "superseded"


def test_the_diff_is_empty_for_the_same_text_and_unified_otherwise() -> None:
    assert text_diffs.unified_diff("a\nb\n", "a\nb\n", "old", "new") == ""
    diff = text_diffs.unified_diff("a\nb", "a\nc", "old", "new")
    assert diff.startswith("--- old\n+++ new\n")
    assert "-b\n" in diff and "+c\n" in diff


def test_a_path_is_followed_back_through_its_renames() -> None:
    renames = [("a.md", "b.md"), ("b.md", "c.md"), ("x.md", "y.md")]
    assert since_cited.path_at("c.md", renames) == "a.md"
    assert since_cited.path_at("y.md", renames) == "x.md"
    assert since_cited.path_at("z.md", renames) == "z.md"


def test_citations_are_kept_by_field_or_all_when_none_is_named() -> None:
    fields = {
        "governed_by": [{"document_kind": "guideline", "document_uuid": TARGET}],
        "revises": [{"document_kind": "decision", "document_uuid": SEALED}],
    }
    assert [c.document_uuid for c in since_cited.citations_in(fields, ())] == [TARGET, SEALED]
    assert [c.document_uuid for c in since_cited.citations_in(fields, ("revises",))] == [SEALED]
    assert since_cited.citations_in(fields, ("supersedes",)) == []


def test_the_catalog_marks_living_kinds_only() -> None:
    catalog = catalog_from_declarations(
        [{"kinds": [{"name": "a", "cited_as": "a", "shape": "living"}, {"name": "b", "cited_as": "b", "shape": "sealed"}]}]
    )
    assert [(kind.name, kind.living, kind.sealed) for kind in catalog.kinds] == [("a", True, False), ("b", False, True)]


# ---------- the one read-point function ----------


def citation(version: str | None = None) -> Citation:
    return Citation("governed_by", TARGET, "target", None, version)


class TestCitedCommit:
    def test_each_number_is_cited_where_that_version_began(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        first = repository.head()
        second = change_target(repository, 2, "merge", "altered", "New.", "Alter")
        change_target(repository, 3, "merge", "corrected", "Newer.", "Correct")
        index = refresh(tmp_path)
        assert queries.cited_commit(index, tmp_path, citation("v1")) == queries.CitedCommit(first, 1)
        found = queries.cited_commit(index, tmp_path, citation("v2"))
        assert isinstance(found, queries.CitedCommit) and found.commit == second and found.seq > 1

    def test_a_merged_change_is_cited_at_the_commit_where_it_reached_the_line(self, tmp_path: Path) -> None:
        repository = seeded(tmp_path)
        merged = change_target(repository, 2, "squash", "altered", "New.", "Alter")
        index = refresh(tmp_path)
        found = queries.cited_commit(index, tmp_path, citation(f"v1+{tag(change_uuid(2))}"))
        assert isinstance(found, queries.CitedCommit) and found.commit == merged
        assert queries.cited_commit(index, tmp_path, citation("v2")) == found  # the number it took once merged

    def test_no_read_point_is_no_version_cited(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        assert queries.cited_commit(refresh(tmp_path), tmp_path, citation()) == queries.NoVersionCited()

    def test_an_unmerged_change_is_pending(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        found = queries.cited_commit(refresh(tmp_path), tmp_path, citation(f"v1+{tag(change_uuid(9))}"))
        assert isinstance(found, queries.VersionPending) and tag(change_uuid(9)) in found.detail

    def test_a_number_the_document_never_had_or_a_malformed_version_is_not_resolvable(self, tmp_path: Path) -> None:
        seeded(tmp_path)
        index = refresh(tmp_path)
        for cited in ("v2", "v0", "latest"):
            assert isinstance(queries.cited_commit(index, tmp_path, citation(cited)), queries.VersionNotResolvable)


# ---------- the versioned view ----------


def test_an_unchanged_document_has_an_empty_diff_and_no_changes(tmp_path: Path) -> None:
    repository = seeded(tmp_path)
    write_citing(repository, reference("guideline", TARGET, "target", at_version("v1")))
    view = only_view(tmp_path)
    assert view.status == since_cited.VERSIONED
    assert view.changes == () and view.diff == ""
    assert view.cited_text == view.current_text == (tmp_path / TARGET_PATH).read_text(encoding="utf-8")


@pytest.mark.parametrize("method", MERGE_METHODS)
def test_an_altering_and_a_correcting_change_since_the_read_point_are_both_listed_and_marked(tmp_path: Path, method: str) -> None:
    repository = seeded(tmp_path)
    read_at = repository.head()
    altering = change_target(repository, 2, method, "altered", "Line one.\n\nLine three.", "Alter the target")
    correcting = change_target(repository, 3, method, "corrected", "Line one.\n\nLine 3.", "Correct the target")
    write_citing(repository, reference("guideline", TARGET, "target", at_version("v1")))
    view = only_view(tmp_path)
    assert view.status == since_cited.VERSIONED and view.cited_commit == read_at
    assert [(c.change_uuid, c.title, c.mark, c.commit) for c in view.changes] == [
        (change_uuid(2), "Alter the target", "altering", altering),
        (change_uuid(3), "Correct the target", "correcting", correcting),
    ]
    assert all(isinstance(c.committed_on, datetime.date) for c in view.changes)
    assert view.cited_text is not None and "Line two." in view.cited_text
    assert view.current_text is not None and "Line 3." in view.current_text
    assert "-Line two.\n" in view.diff and "+Line 3.\n" in view.diff


def test_changes_at_or_before_the_read_point_are_not_listed(tmp_path: Path) -> None:
    repository = seeded(tmp_path)
    change_target(repository, 2, "merge", "altered", "Two.", "Alter")
    change_target(repository, 3, "merge", "corrected", "Three.", "Correct")
    write_citing(repository, reference("guideline", TARGET, "target", at_version("v2")))
    assert [c.change_uuid for c in only_view(tmp_path).changes] == [change_uuid(3)]


def test_a_merged_pending_version_reads_at_its_change_and_lists_only_later_ones(tmp_path: Path) -> None:
    repository = seeded(tmp_path)
    merged = change_target(repository, 2, "rebase", "altered", "Two.", "Alter")
    change_target(repository, 3, "squash", "corrected", "Three.", "Correct")
    write_citing(repository, reference("guideline", TARGET, "target", at_version(f"v1+{tag(change_uuid(2))}")))
    view = only_view(tmp_path)
    assert view.cited_commit == merged
    assert view.cited_text is not None and "Two." in view.cited_text
    assert [c.change_uuid for c in view.changes] == [change_uuid(3)]


def test_a_pending_version_says_so_and_gives_the_current_text_only(tmp_path: Path) -> None:
    repository = seeded(tmp_path)
    write_citing(repository, reference("guideline", TARGET, "target", at_version(f"v1+{tag(change_uuid(9))}")))
    view = only_view(tmp_path)
    assert view.status == since_cited.PENDING and tag(change_uuid(9)) in view.detail
    assert view.cited_text is None and view.diff == "" and view.changes == ()
    assert view.current_text is not None and "Line two." in view.current_text


def test_no_version_says_no_version_is_cited_and_gives_the_current_text_only(tmp_path: Path) -> None:
    repository = seeded(tmp_path)
    write_citing(repository, reference("guideline", TARGET, "target"))
    view = only_view(tmp_path)
    assert view.status == since_cited.NO_VERSION_CITED
    assert view.cited_text is None and view.changes == () and view.current_text is not None


def test_a_number_the_document_never_had_is_not_resolvable(tmp_path: Path) -> None:
    repository = seeded(tmp_path)
    write_citing(repository, reference("guideline", TARGET, "target", at_version("v9")))
    view = only_view(tmp_path)
    assert view.status == since_cited.NOT_RESOLVABLE and view.cited_text is None


def test_a_sealed_target_gets_no_versioned_view_and_needs_no_history(tmp_path: Path) -> None:
    repository = seeded(tmp_path)
    write_citing(repository, reference("decision", SEALED, "sealed", at_version("v1")))
    index = open_current_index(tmp_path)
    reader = relations.Reader(index.conn, index.catalog)

    def no_history() -> VersionIndex:
        raise AssertionError("a sealed target needs no history")

    found = since_cited.since_cited(reader, tmp_path, relations.require_subject(reader, CITING_PATH), (), no_history)
    assert [(view.status, view.current_text) for view in found.views] == [(since_cited.NOT_LIVING, None)]
    assert found.branch is None


def test_a_document_held_elsewhere_is_left_to_its_holder(tmp_path: Path) -> None:
    repository = seeded(tmp_path)
    in_workspace = (
        "  - {document_kind: guideline, document_uuid: " + TARGET + ', document_title: "target", workspace_uuid: ' + CITING + "}\n"
    )
    write_citing(repository, in_workspace + reference("guideline", standing_uuid(99), "absent"))
    assert [view.status for view in answer(tmp_path).views] == [since_cited.HELD_ELSEWHERE] * 2


def test_a_document_the_default_branch_never_held_has_no_history_here(tmp_path: Path) -> None:
    repository = seeded(tmp_path)
    repository.start_branch("side")
    repository.write("guidelines/new.md", guideline_text(standing_uuid(20), "new", "New."))
    write_citing(repository, reference("guideline", standing_uuid(20), "new", at_version("v1")))
    view = only_view(tmp_path)
    assert view.status == since_cited.NO_HISTORY and view.current_text is not None


def test_a_document_renamed_since_it_was_cited_is_read_at_its_former_path(tmp_path: Path) -> None:
    repository = seeded(tmp_path)
    repository.git("mv", TARGET_PATH, "guidelines/moved.md")
    repository.commit("Move", change_uuid(4))
    write_citing(repository, reference("guideline", TARGET, "target", at_version("v1")))
    view = only_view(tmp_path)
    assert view.status == since_cited.VERSIONED and view.diff == ""
    assert view.cited_text is not None and "Line two." in view.cited_text


def test_the_field_option_keeps_only_that_fields_citations(tmp_path: Path) -> None:
    repository = seeded(tmp_path)
    write_citing(repository, reference("guideline", TARGET, "target"))
    assert len(answer(tmp_path, ("governed_by",)).views) == 1
    assert answer(tmp_path, ("supersedes",)).views == []


def test_a_living_document_cited_in_the_body_as_a_plain_id_is_listed_once_as_naming_no_version(tmp_path: Path) -> None:
    repository = seeded(tmp_path)
    body = f"Follows `guideline:target`, again `guideline:target`, and {TARGET}; also `decision:sealed`."
    repository.write(CITING_PATH, guideline_text(CITING, "citing", body))
    repository.commit("Cite in prose")
    view = only_view(tmp_path)  # the sealed record is left out: its text never changes
    assert (view.citation.field, view.citation.document_uuid, view.status) == ("body", TARGET, since_cited.NO_VERSION_CITED)
    assert "`guideline:target`" in view.detail and view.current_text is None


def test_a_body_citation_of_a_document_a_reference_object_cites_is_not_listed_twice(tmp_path: Path) -> None:
    repository = seeded(tmp_path)
    references = reference("guideline", TARGET, "target", at_version("v1"))
    repository.write(CITING_PATH, guideline_text(CITING, "citing", "Follows `guideline:target`.", f"governed_by:\n{references}"))
    repository.commit("Cite both ways")
    view = only_view(tmp_path)
    assert view.citation.field == "governed_by" and view.status == since_cited.VERSIONED
    assert answer(tmp_path, ("governed_by",)).views[0].citation.field == "governed_by"


# ---------- the command ----------


def test_the_command_prints_the_changes_the_diff_and_the_current_text(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repository = seeded(tmp_path)
    read_at = repository.head()
    change_target(repository, 2, "merge", "altered", "Line one.\n\nLine three.", "Alter the target")
    change_target(repository, 3, "merge", "corrected", "Line one.\n\nLine 3.", "Correct the target")
    write_citing(
        repository,
        reference("guideline", TARGET, "target", at_version("v1")) + reference("decision", SEALED, "sealed", at_version("v1")),
    )
    assert cli.main(["--root", str(tmp_path), "since-cited", CITING_PATH]) == 0
    out = capsys.readouterr().out
    assert f"Cited at {read_at}. Changes since: 2 (1 altering, 1 correcting)." in out
    assert "| Alter the target | altering | reached the default branch at" in out
    assert "| Correct the target | correcting |" in out
    assert "Diff, cited to current:\n````diff\n" in out and "Current text:\n````\n" in out
    assert f"Text at {read_at}:" not in out  # the cited text is not repeated whole
    assert "The cited text whole: `read guideline:target@v1`." in out
    assert "not living: its text is never edited in place" in out
    assert "Coverage (2 citation(s), 1 with a versioned view):" in out
    assert "refs/heads/main" in out


def altered_and_cited(tmp_path: Path, references: str | None = None) -> Repository:
    repository = seeded(tmp_path)
    change_target(repository, 2, "merge", "altered", "Line one.\n\nLine three.", "Alter the target")
    write_citing(repository, references or reference("guideline", TARGET, "target", at_version("v1")))
    return repository


def test_with_a_session_that_holds_the_current_text_only_the_diff_is_given(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    altered_and_cited(tmp_path)
    assert cli.main(["--root", str(tmp_path), "since-cited", CITING_PATH, "--known", "s1"]) == 0
    first = capsys.readouterr().out
    assert "Current text:\n````\n" in first and "Line three." in first.split("Current text:", 1)[1]
    assert cli.main(["--root", str(tmp_path), "since-cited", CITING_PATH, "--known", "s1"]) == 0
    again = capsys.readouterr().out
    assert "Current text: held by session s1, unchanged; not repeated." in again
    assert "Diff, cited to current:\n````diff\n" in again and "+Line three.\n" in again
    assert cli.main(["--root", str(tmp_path), "since-cited", CITING_PATH, "--known", "s2"]) == 0
    assert "Current text:\n````\n" in capsys.readouterr().out  # another session holds nothing


def test_a_current_text_that_changed_since_the_session_got_it_is_given_again(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    altered_and_cited(tmp_path)
    assert cli.main(["--root", str(tmp_path), "since-cited", CITING_PATH, "--known", "s1"]) == 0
    capsys.readouterr()
    (tmp_path / TARGET_PATH).write_text(guideline_text(TARGET, "target", "Line one.\n\nLine four."), encoding="utf-8")
    assert cli.main(["--root", str(tmp_path), "since-cited", CITING_PATH, "--known", "s1"]) == 0
    out = capsys.readouterr().out
    assert "held by session" not in out and "Line four." in out.split("Current text:", 1)[1]


def test_a_document_cited_at_two_versions_gives_its_current_text_once(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    references = reference("guideline", TARGET, "target", at_version("v1")) + reference("guideline", TARGET, "target", at_version("v2"))
    altered_and_cited(tmp_path, references)
    assert cli.main(["--root", str(tmp_path), "since-cited", CITING_PATH]) == 0
    out = capsys.readouterr().out
    assert out.count("Current text:\n````\n") == 1 and "Current text: given above in this answer." in out


def test_gather_with_since_cited_does_not_repeat_a_current_text_the_bundle_gave(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    altered_and_cited(tmp_path)
    assert cli.main(["--root", str(tmp_path), "gather", "edit-document", CITING_PATH, "--text", "--since-cited"]) == 0
    out = capsys.readouterr().out
    assert '<context-item key="guideline:target"' in out
    assert "Current text: given above in this answer." in out.split("# Since cited", 1)[1]


def test_the_command_says_when_the_text_is_unchanged(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repository = seeded(tmp_path)
    write_citing(repository, reference("guideline", TARGET, "target", at_version("v1")))
    assert cli.main(["--root", str(tmp_path), "since-cited", CITING_PATH, "--field", "governed_by"]) == 0
    out = capsys.readouterr().out
    assert "Changes since: 0." in out and "none, the text is unchanged" in out


def test_the_command_with_no_read_point_gives_the_current_text(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repository = seeded(tmp_path)
    write_citing(repository, reference("guideline", TARGET, "target"))
    assert cli.main(["--root", str(tmp_path), "since-cited", CITING_PATH]) == 0
    out = capsys.readouterr().out
    assert "no version cited: the citation and its result name no version." in out
    assert "Current text (no cited text to compare it with):" in out and "Diff" not in out


@pytest.mark.parametrize(
    ("arguments", "exit_code"),
    [
        (["since-cited", "guideline:nothing-here"], cli.EXIT_NOT_FOUND),
        (["since-cited", TARGET_PATH], cli.EXIT_NOT_FOUND),  # it cites nothing
        (["since-cited", CITING_PATH, "--field", "serves_screens"], cli.EXIT_ERROR),
        (["since-cited", CITING_PATH, "--field", "supersedes"], cli.EXIT_NOT_FOUND),
    ],
)
def test_the_command_refuses_or_finds_nothing(tmp_path: Path, arguments: list[str], exit_code: int) -> None:
    repository = seeded(tmp_path)
    write_citing(repository, reference("guideline", TARGET, "target"))
    assert cli.main(["--root", str(tmp_path), *arguments]) == exit_code


def test_a_shallow_clone_fails_closed_naming_the_fix(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repository = seeded(tmp_path / "origin")
    write_citing(repository, reference("guideline", TARGET, "target", at_version("v1")))
    shallow = tmp_path / "shallow"
    subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{tmp_path / 'origin'}", str(shallow)], check=True)
    with pytest.raises(HistoryUnavailable, match="shallow"):
        answer(shallow)
    assert cli.main(["--root", str(shallow), "since-cited", CITING_PATH]) == cli.EXIT_ERROR
    assert "git fetch --unshallow" in capsys.readouterr().err


def test_a_shallow_clone_still_answers_for_sealed_targets(tmp_path: Path) -> None:
    repository = seeded(tmp_path / "origin")
    write_citing(repository, reference("decision", SEALED, "sealed", at_version("v1")))
    shallow = tmp_path / "shallow"
    subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{tmp_path / 'origin'}", str(shallow)], check=True)
    assert [view.status for view in answer(shallow).views] == [since_cited.NOT_LIVING]


def test_trace_follow_points_to_since_cited_for_living_documents_only(tmp_path: Path) -> None:
    repository = seeded(tmp_path)
    write_citing(repository, reference("guideline", TARGET, "target") + reference("decision", SEALED, "sealed"))
    index = open_current_index(tmp_path)
    reader = relations.Reader(index.conn, index.catalog)
    document = relations.require_subject(reader, CITING_PATH)
    followed = relations.trace(reader, document, None, (), follow=("governed_by",))
    assert any("Living documents reached (1)" in line and "since-cited" in line for line in followed.coverage)
    by_depth = relations.trace(reader, document, 1, ())
    assert not any("since-cited" in line for line in by_depth.coverage)


def test_gather_adds_the_since_cited_view_only_when_asked(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repository = seeded(tmp_path)
    read_at = repository.head()
    change_target(repository, 2, "merge", "altered", "Line one.\n\nLine three.", "Alter the target")
    write_citing(repository, reference("guideline", TARGET, "target", at_version("v1")))
    assert cli.main(["--root", str(tmp_path), "gather", "edit-document", CITING_PATH]) == 0
    plain = capsys.readouterr().out
    assert "# Since cited" not in plain
    assert cli.main(["--root", str(tmp_path), "gather", "edit-document", CITING_PATH, "--since-cited"]) == 0
    both = capsys.readouterr().out
    assert both.startswith(plain.rstrip("\n").split("\n", 1)[0])
    assert "# Since cited" in both and f"Cited at {read_at}. Changes since: 1 (1 altering)." in both
    assert "Diff, cited to current:" in both


def test_the_help_describes_what_the_view_holds(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        cli.main(["since-cited", "--help"])
    out = capsys.readouterr().out
    assert "the text at the version the citation names" in out and "fails closed" in out


# ---------- the pinned kernel's documents ----------


def kernel_and_engine(tmp_path: Path) -> tuple[Repository, str, Path, Path]:
    """A kernel whose living TARGET took Changes 1 and 2 before the pin and 3 after it; its pinned files installed apart;
    and an engine citing TARGET at v1."""
    kernel = seeded(tmp_path / "kernel")
    change_target(kernel, 2, "squash", "altered", "Pinned.", "Alter before the pin")
    pinned = kernel.head()
    installed = tmp_path / "installed"
    (installed / "guidelines").mkdir(parents=True)
    (installed / TARGET_PATH).write_text((kernel.path / TARGET_PATH).read_text())
    change_target(kernel, 3, "squash", "altered", "After the pin.", "Alter after the pin")
    engine = Repository(tmp_path / "engine")
    write_citing(engine, reference("guideline", TARGET, "target", at_version("v1")))
    return kernel, pinned, installed, engine.path


def kernel_answer(engine: Path, installed: Path, kernel: since_cited.KernelHistory | None) -> since_cited.SinceCited:
    index = open_current_index(engine, pinned_kernel=installed)
    reader = relations.Reader(index.conn, index.catalog)
    document = relations.require_subject(reader, CITING_PATH)
    prefix = cli._kernel_prefix(index)
    return since_cited.since_cited(reader, engine, document, (), lambda: refresh(engine), kernel, prefix)


def test_a_kernel_document_is_read_in_the_kernels_history_up_to_the_pinned_commit(tmp_path: Path) -> None:
    kernel, pinned, installed, engine = kernel_and_engine(tmp_path)
    index = open_current_index(engine, pinned_kernel=installed)
    history = cli.kernel_history(index, kernel.path, pinned)
    assert history is not None
    found = kernel_answer(engine, installed, history)
    [view] = found.views
    assert view.status == since_cited.VERSIONED and found.kernel_tip == pinned
    assert view.cited_text is not None and "Line one." in view.cited_text
    assert view.current_text is not None and "Pinned." in view.current_text and "After the pin." not in view.current_text
    assert [change.change_uuid for change in view.changes] == [change_uuid(2)]  # Change 3 came after the pin


def test_without_a_kernel_clone_a_kernel_document_says_how_to_give_one(tmp_path: Path) -> None:
    _kernel, _pinned, installed, engine = kernel_and_engine(tmp_path)
    [view] = kernel_answer(engine, installed, None).views
    assert view.status == since_cited.HELD_ELSEWHERE and "--kernel-clone" in view.detail


def test_a_clone_without_the_pinned_commit_or_no_recorded_commit_fails_loud(tmp_path: Path) -> None:
    kernel, _pinned, installed, engine = kernel_and_engine(tmp_path)
    index = open_current_index(engine, pinned_kernel=installed)
    with pytest.raises(KernelError, match="does not hold"):
        cli.kernel_history(index, kernel.path, "f" * 40)
    with pytest.raises(KernelError, match="records no commit"):
        cli.kernel_history(index, kernel.path, None)
    assert cli.kernel_history(index, None, "f" * 40) is None


def backlog_text(document_uuid: str, slug: str) -> str:
    header = f'backlog_item_uuid: {document_uuid}\nbacklog_item_slug: {slug}\ntitle: "{slug}"\ndocument_schema_version: 4\n'
    return f"---\n{header}---\n\n# {slug}\n\nA gap.\n"


def test_a_backlog_item_is_unversioned_with_its_current_text_and_needs_no_history(tmp_path: Path) -> None:
    repository = seeded(tmp_path)
    repository.write("backlog/a-gap.md", backlog_text(standing_uuid(30), "a-gap"))
    body = "Follows `backlog:a-gap`."
    references = reference("backlog_item", standing_uuid(30), "a-gap")
    repository.write(CITING_PATH, guideline_text(CITING, "citing", body, f"governed_by:\n{references}"))
    repository.commit("Cite a backlog item")
    index = open_current_index(tmp_path)
    reader = relations.Reader(index.conn, index.catalog)

    def no_history() -> VersionIndex:
        raise AssertionError("a backlog item needs no history")

    found = since_cited.since_cited(reader, tmp_path, relations.require_subject(reader, CITING_PATH), (), no_history)
    assert [view.status for view in found.views] == [since_cited.UNVERSIONED]
    assert found.views[0].current_text is not None and "A gap." in found.views[0].current_text


def test_a_backlog_item_cited_in_the_body_as_a_plain_id_is_unversioned(tmp_path: Path) -> None:
    repository = seeded(tmp_path)
    repository.write("backlog/a-gap.md", backlog_text(standing_uuid(30), "a-gap"))
    repository.write(CITING_PATH, guideline_text(CITING, "citing", "Follows `backlog:a-gap` and `guideline:target`."))
    repository.commit("Cite in prose")
    statuses = {view.citation.document_uuid: view.status for view in answer(tmp_path).views}
    assert statuses == {standing_uuid(30): since_cited.UNVERSIONED, TARGET: since_cited.NO_VERSION_CITED}


# ---------- a migration carries no meaning: left out of the view unless asked for ----------


def migrated_then_altered(path: Path) -> Repository:
    """TARGET altered once (a body line), then migrated (a front-matter line), cited at v1."""
    repository = seeded(path)
    write_citing(repository, reference("guideline", TARGET, "target", at_version("v1")))
    change_target(repository, 2, "merge", "altered", "Line one.\n\nLine three.", "Alter the target")
    migrated = guideline_text(TARGET, "target", "Line one.\n\nLine three.").replace(
        "document_schema_version: 2", "document_schema_version: 3"
    )
    repository.request("migrate", "merge", change_uuid(3), [Covered(TARGET, "migrated", "guideline")], {TARGET_PATH: migrated}, "Migrate")
    return repository


def test_a_migration_between_is_left_out_of_the_changes_and_its_hunk_out_of_the_diff(tmp_path: Path) -> None:
    migrated_then_altered(tmp_path)
    view = only_view(tmp_path)
    assert [c.change_uuid for c in view.changes] == [change_uuid(2)]
    assert view.migrations_left_out == 1 and view.hunks_left_out == 1
    assert "+Line three." in view.diff and "document_schema_version" not in view.diff


def test_migrations_asked_for_are_listed_and_their_hunk_shown(tmp_path: Path) -> None:
    migrated_then_altered(tmp_path)
    index = open_current_index(tmp_path)
    reader = relations.Reader(index.conn, index.catalog)
    document = relations.require_subject(reader, CITING_PATH)
    view = since_cited.since_cited_many(reader, tmp_path, [document], (), lambda: refresh(tmp_path), migrations=True).of(document).views[0]
    assert [c.change_uuid for c in view.changes] == [change_uuid(2), change_uuid(3)]
    assert view.migrations_left_out == 0 and "+document_schema_version: 3" in view.diff


def test_a_view_changed_only_by_a_migration_says_so(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repository = seeded(tmp_path)
    write_citing(repository, reference("guideline", TARGET, "target", at_version("v1")))
    migrated = guideline_text(TARGET, "target", "Line one.\n\nLine two.").replace(
        "document_schema_version: 2", "document_schema_version: 3"
    )
    repository.request("migrate", "merge", change_uuid(3), [Covered(TARGET, "migrated", "guideline")], {TARGET_PATH: migrated}, "Migrate")
    assert cli.main(["--root", str(tmp_path), "since-cited", CITING_PATH]) == 0
    out = capsys.readouterr().out
    assert "Changes since: 0; 1 migration(s) left out (--migrations)." in out
    assert "none beyond what migrations did: 1 hunk(s) only migrations made left out" in out
    assert cli.main(["--root", str(tmp_path), "since-cited", CITING_PATH, "--migrations"]) == 0
    assert "+document_schema_version: 3" in capsys.readouterr().out


def test_a_hunk_mixing_a_migration_with_other_edits_is_kept_whole() -> None:
    before, after = "a\nb\nc\n", "a\nB\nc\n"
    diff = text_diffs.unified_diff("a\nb\nc\nd\n", "a\nB2\nc\nd\n", "x", "y")
    removed, added = text_diffs.changed_lines(before, after)
    assert removed == {"b"} and added == {"B"}
    kept, dropped = text_diffs.without_hunks_made_by(diff, removed, added)
    assert dropped == 0 and kept == diff


def test_only_hunks_a_migration_made_alone_are_dropped() -> None:
    earlier = "".join(f"line {n}\n" for n in range(20))
    later = earlier.replace("line 1\n", "line one\n").replace("line 18\n", "line eighteen\n")
    diff = text_diffs.unified_diff(earlier, later, "x", "y")
    kept, dropped = text_diffs.without_hunks_made_by(diff, frozenset({"line 1"}), frozenset({"line one"}))
    assert dropped == 1 and "line eighteen" in kept and "line one" not in kept and kept.startswith("--- x")
    none_left, all_dropped = text_diffs.without_hunks_made_by(
        diff, frozenset({"line 1", "line 18"}), frozenset({"line one", "line eighteen"})
    )
    assert (none_left, all_dropped) == ("", 2)
