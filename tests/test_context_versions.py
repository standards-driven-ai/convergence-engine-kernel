"""engine-context-retrieval reads versions set-based, gives a document's versions as diffs, and keeps its answers lean.

Generated git repositories whose Changes reach `main`, so every version is known. The query-count tests count the
statements the version index's connection runs once it is open: they must not grow with the documents asked about.
"""

import subprocess
from pathlib import Path

import pytest

from convergence_engine_kernel.context_retrieval import bundles, cli, recipes
from convergence_engine_kernel.context_retrieval.bundles import Bundle, Item
from convergence_engine_kernel.context_retrieval.made_by import BEFORE_CHANGES
from convergence_engine_kernel.context_retrieval.version_texts import split_versioned
from convergence_engine_kernel.versions.index import VersionIndex, refresh
from tests.versions_repository import Covered, Repository, change_uuid, standing_uuid

TARGET = standing_uuid(21)
TARGET_PATH = "guidelines/target.md"
MANY = 40
FEW = 2


def guideline_text(document_uuid: str, slug: str, body: str, extra_front_matter: str = "") -> str:
    return (
        f'---\nguideline_uuid: {document_uuid}\nguideline_slug: {slug}\ntitle: "{slug}"\ndocument_schema_version: 4\nstanding: active\n'
        f"{extra_front_matter}---\n\n# {slug}\n\n{body}\n"
    )


def run(root: Path, capsys: pytest.CaptureFixture[str], *arguments: str) -> tuple[int, str]:
    code = cli.main(["--root", str(root), *arguments])
    return code, capsys.readouterr().out


def items(out: str) -> dict[str, list[str]]:
    if "## Items" not in out:
        return {}
    rows = out.split("## Items", 1)[1].split("Coverage:", 1)[0].splitlines()
    return {
        cells[1].strip().strip("`"): [c.strip() for c in cells[2:-1]] for row in rows if row.startswith("| `") for cells in [row.split("|")]
    }


def edges(out: str) -> list[tuple[str, str, str]]:
    rows = out.split("## Edges", 1)[1].split("## Items", 1)[0].splitlines()
    found = []
    for row in rows[3:]:
        if row.startswith("| `"):
            cells = [cell.strip() for cell in row.split("|")[1:4]]
            found.append((cells[0], cells[1], cells[2]))
    return found


def blocks(out: str) -> dict[str, str]:
    """Each `<context-item>` block's opening tag, by its key."""
    found = {}
    for line in out.splitlines():
        if line.startswith("<context-item "):
            key = line.split('key="', 1)[1].split('"', 1)[0]
            found[key] = line
    return found


# ---------- a document at several versions ----------


@pytest.fixture
def three_versions(tmp_path: Path) -> Path:
    """TARGET at v1 (added), v2 and v3 (each altered), all merged on main."""
    repository = Repository(tmp_path)
    repository.write(TARGET_PATH, guideline_text(TARGET, "target", "Line one.\n\nLine two."))
    repository.write_change(change_uuid(1), [Covered(TARGET, "added", "guideline")], title="Add it")
    repository.commit("Add the target", change_uuid(1))
    for number, body in ((2, "Line one.\n\nLine 2."), (3, "Line one.\n\nLine II.")):
        edits = {TARGET_PATH: guideline_text(TARGET, "target", body)}
        repository.request(f"request-{number}", "merge", change_uuid(number), [Covered(TARGET, "altered", "guideline")], edits)
    return tmp_path


def test_a_versioned_subject_names_its_document_and_version() -> None:
    assert split_versioned("guideline:target@v2") == ("guideline:target", "v2")
    assert split_versioned("guideline:target@v1+0a1b2c") == ("guideline:target", "v1+0a1b2c")
    assert split_versioned("guideline:target") is None
    assert split_versioned("guidelines/a@b.md") is None  # not a version: a path holding `@`
    assert split_versioned("@v2") is None


def test_the_current_text_is_whole_and_older_versions_are_diffs_from_it(three_versions: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(three_versions, capsys, "read", "guideline:target@v1", "guideline:target@v2", "guideline:target")
    assert code == 0
    found = blocks(out)
    assert set(found) == {"guideline:target", "guideline:target@v1", "guideline:target@v2"}
    assert "diff-from" not in found["guideline:target"] and 'version="current"' in found["guideline:target"]
    assert 'diff-from="current"' in found["guideline:target@v1"] and 'diff-from="current"' in found["guideline:target@v2"]
    assert "-Line II.\n+Line two." in out and "-Line II.\n+Line 2." in out
    assert out.count("guideline_uuid:") == 1  # what the versions share is given once, in the whole text


def test_only_older_versions_are_diffed_from_the_newest_asked(three_versions: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, out = run(three_versions, capsys, "read", "guideline:target@v1", "guideline:target@v2")
    found = blocks(out)
    assert "diff-from" not in found["guideline:target@v2"] and 'diff-from="v2"' in found["guideline:target@v1"]
    assert "Line II." not in out  # the current text was not asked for


def test_against_names_the_target_version(three_versions: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, out = run(three_versions, capsys, "read", "guideline:target@v2", "guideline:target@v3", "--against", "v1")
    found = blocks(out)
    assert "diff-from" not in found["guideline:target@v1"]
    assert 'diff-from="v1"' in found["guideline:target@v2"] and 'diff-from="v1"' in found["guideline:target@v3"]


def test_whole_versions_gives_each_text_whole(three_versions: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, out = run(three_versions, capsys, "read", "guideline:target@v1", "guideline:target@v2", "--whole-versions")
    assert "diff-from" not in out and out.count("guideline_uuid:") == 2


def test_an_unchanged_version_says_so(three_versions: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, out = run(three_versions, capsys, "read", "guideline:target@v3", "guideline:target")
    assert "unchanged from current" in out


def test_a_version_the_document_never_had_is_reported(three_versions: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(three_versions, capsys, "read", "guideline:target@v1", "guideline:target@v9")
    assert code == cli.EXIT_NOT_FOUND
    assert "guideline:target@v9: it has no version 9" in out and "guideline:target@v1" in blocks(out)


def test_against_without_a_version_is_refused(three_versions: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, _ = run(three_versions, capsys, "read", "guideline:target", "--against", "v1")
    assert code == cli.EXIT_ERROR


def test_a_session_holds_a_version_by_uuid(three_versions: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run(three_versions, capsys, "read", "guideline:target@v1", "guideline:target", "--known", "s")
    _, again = run(three_versions, capsys, "read", "guideline:target@v1", TARGET, "--known", "s")
    assert "<context-item" not in again and "not repeated (2)" in again


# ---------- version reads do not grow with the documents asked about ----------


@pytest.fixture
def many_documents(tmp_path: Path) -> Path:
    """MANY living guidelines added by one Change and FEW of them altered by another, both merged; a document citing FEW of
    them at v1 and one citing all MANY."""
    repository = Repository(tmp_path)
    uuids = [standing_uuid(100 + number) for number in range(MANY)]
    for number, document_uuid in enumerate(uuids):
        repository.write(f"guidelines/g{number:03}.md", guideline_text(document_uuid, f"g{number:03}", "One."))
    repository.write_change(change_uuid(1), [Covered(u, "added", "guideline") for u in uuids], title="Add many")
    repository.commit("Add many", change_uuid(1))
    edits = {f"guidelines/g{number:03}.md": guideline_text(uuids[number], f"g{number:03}", "Two.") for number in range(FEW)}
    repository.request("alter", "merge", change_uuid(2), [Covered(u, "altered", "guideline") for u in uuids[:FEW]], edits)
    for slug, cited in (("cites-few", uuids[:FEW]), ("cites-many", uuids)):
        references = "".join(f'  - {{document_kind: guideline, document_uuid: {u}, document_title: "g", version: v1}}\n' for u in cited)
        repository.write(
            f"guidelines/{slug}.md", guideline_text(standing_uuid(900 + len(cited)), slug, "Cites.", f"governed_by:\n{references}")
        )
    repository.commit("Cite")
    return tmp_path


def counting_versions(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Every query run on the version index's connection after it is brought up to date."""
    statements: list[str] = []

    def opened(root: Path, branch: str | None = None) -> VersionIndex:
        index = refresh(root, branch)
        index.conn.set_trace_callback(lambda statement: statements.append(statement) if not statement.startswith("--") else None)
        return index

    monkeypatch.setattr(cli, "refresh_version_index", opened)
    monkeypatch.setattr(recipes, "refresh_version_index", opened)
    return statements


def version_queries(root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], arguments: list[str]) -> int:
    statements = counting_versions(monkeypatch)
    cli.main(["--root", str(root), *arguments])
    capsys.readouterr()
    return len(statements)


@pytest.mark.parametrize(
    ("few", "many"),
    [
        (["gather", "change", change_uuid(2)], ["gather", "change", change_uuid(1)]),
        (["since-cited", "guidelines/cites-few.md"], ["since-cited", "guidelines/cites-many.md"]),
        (
            ["read", *(f"guidelines/g{n:03}.md@v1" for n in range(FEW)), *(f"guidelines/g{n:03}.md" for n in range(FEW))],
            ["read", *(f"guidelines/g{n:03}.md@v1" for n in range(MANY)), *(f"guidelines/g{n:03}.md" for n in range(MANY))],
        ),
    ],
)
def test_versions_are_read_once_for_every_document(
    many_documents: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], few: list[str], many: list[str]
) -> None:
    few_count = version_queries(many_documents, monkeypatch, capsys, few)
    many_count = version_queries(many_documents, monkeypatch, capsys, many)
    assert 0 < few_count == many_count, f"{few[0]}: {few_count} version queries for {FEW} documents, {many_count} for {MANY}"


def test_gather_change_still_gives_each_covered_documents_version(many_documents: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, out = run(many_documents, capsys, "gather", "change", change_uuid(2))
    rows = [edge for edge in edges(out) if edge[1] == "covers (altered)"]
    assert rows and all(edge[2] for edge in rows)
    assert "| v2 |" in out


# ---------- a migration Change is counted, whatever its size ----------


def migration_repository(root: Path, migrated: int) -> Path:
    repository = Repository(root)
    uuids = [standing_uuid(300 + number) for number in range(migrated + 1)]
    for number, document_uuid in enumerate(uuids):
        repository.write(f"guidelines/m{number:03}.md", guideline_text(document_uuid, f"m{number:03}", "One."))
    covered = [Covered(uuids[0], "altered", "guideline"), *(Covered(u, "migrated", "guideline") for u in uuids[1:])]
    repository.write_change(change_uuid(1), covered, title="Migrate")
    repository.commit("Migrate", change_uuid(1))
    return root


@pytest.mark.parametrize("migrated", [1, 3, 25])
def test_a_migration_change_counts_its_migrated_documents_whatever_their_number(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], migrated: int
) -> None:
    root = migration_repository(tmp_path, migrated)
    _, out = run(root, capsys, "gather", "change", change_uuid(1))
    found = items(out)
    assert "guidelines/m000.md" in found or "guideline:m000" in found  # what it altered is still listed
    assert not any(key.startswith("guideline:m0") and key != "guideline:m000" for key in found)
    change = next(cells for key, cells in found.items() if cells[0] == "change")
    assert f"a migration Change: it moved {migrated} document(s)" in change[1]
    assert not any(edge[1] == "covers (migrated)" for edge in edges(out))
    assert f"{migrated} migrated document(s) as a count" in out


def test_migrations_lists_a_migration_changes_documents(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = migration_repository(tmp_path, 3)
    _, out = run(root, capsys, "gather", "change", change_uuid(1), "--migrations")
    assert "a migration Change" not in out
    rows = [edge for edge in edges(out) if edge[1] == "covers (migrated)"]
    assert rows and all(f"guideline:m00{number}" in rows[0][2] for number in (1, 2, 3))


def test_a_change_with_no_migrated_document_is_not_a_migration_change(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = migration_repository(tmp_path, 0)
    _, out = run(root, capsys, "gather", "change", change_uuid(1))
    assert "a migration Change" not in out and "as a count" not in out


# ---------- commits before trailers are one item ----------


def git(root: Path, *arguments: str) -> None:
    subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, text=True, check=True)


def test_commits_naming_no_change_are_one_before_changes_item(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repository = Repository(tmp_path)
    repository.write("src/a.py", "A = 1\n")
    repository.commit("before trailers")
    repository.write("src/a.py", "A = 2\n")
    repository.commit("still before trailers")
    repository.write("src/a.py", "A = 3\n")
    repository.write("src/b.py", "B = 1\n")
    repository.write_change(change_uuid(1), [], title="Trailed")
    repository.commit("Trailed", change_uuid(1))
    _, out = run(tmp_path, capsys, "gather", "artifact", "src/a.py", "src/b.py")
    found = items(out)
    assert found[BEFORE_CHANGES][0] == "commits naming no Change"
    assert found[BEFORE_CHANGES][1].startswith("2 commit(s) naming no Change")
    assert ("`src/a.py`", "made by (2 commit(s))", f"`{BEFORE_CHANGES}`") in edges(out)
    assert not any(edge[0] == "`src/b.py`" and BEFORE_CHANGES in edge[2] for edge in edges(out))
    assert not any(cells[0] == "change" and "before" in key for key, cells in found.items())  # no Change made up


def test_no_before_changes_item_when_every_commit_names_one(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repository = Repository(tmp_path)
    repository.write("src/b.py", "B = 1\n")
    repository.write_change(change_uuid(1), [], title="Trailed")
    repository.commit("Trailed", change_uuid(1))
    _, out = run(tmp_path, capsys, "gather", "artifact", "src/b.py")
    assert BEFORE_CHANGES not in items(out)


# ---------- a squash commit is split by each Change's changed_paths ----------


def squash_repository(root: Path, squash_allowed: bool) -> Path:
    """One commit naming two Changes by trailer, as a squash does, each Change storing the paths it changed."""
    repository = Repository(root)
    repository.write(".engine-lint.yaml", f"squash_merge_allowed: {'true' if squash_allowed else 'false'}\n")
    repository.commit("configure")
    first, second = change_uuid(1), change_uuid(2)
    for change, path in ((first, "src/first.py"), (second, "src/second.py")):
        document = repository.write_change(change, [], title=f"Makes {path}")
        text = (root / document).read_text(encoding="utf-8").replace("change_slug: change", f"change_slug: makes-{Path(path).stem}")
        text = text.replace("covers_documents:\n", f"changed_paths: [{path}, {document}]\ncovers_documents:\n")
        (root / document).write_text(text, encoding="utf-8")
        repository.write(path, "X = 1\n")
    repository.git("add", "-A")
    repository.git("commit", "-q", "-m", f"Squash\n\nChange-UUID: {first}\nChange-UUID: {second}")
    return root


def made_by_of(out: str, subject: str) -> set[str]:
    return {name.strip(" `") for edge in edges(out) if edge[1] == "made by" and subject in edge[0] for name in edge[2].split(",")}


def test_where_squash_is_on_a_squash_is_split_by_changed_paths(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = squash_repository(tmp_path, squash_allowed=True)
    _, first = run(root, capsys, "gather", "artifact", "src/first.py")
    _, second = run(root, capsys, "gather", "artifact", "src/second.py")
    assert len(made_by_of(first, "src/first.py")) == 1 and len(made_by_of(second, "src/second.py")) == 1
    assert "Makes src/first.py" in first and "Makes src/second.py" not in first
    assert "Makes src/second.py" in second and "Makes src/first.py" not in second


def test_where_squash_is_off_a_commit_gives_every_path_to_every_change(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = squash_repository(tmp_path, squash_allowed=False)
    _, out = run(root, capsys, "gather", "artifact", "src/first.py")
    assert "Makes src/first.py" in out and "Makes src/second.py" in out


def test_turning_squash_on_rebuilds_the_history(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = squash_repository(tmp_path, squash_allowed=False)
    run(root, capsys, "gather", "artifact", "src/first.py")
    (root / ".engine-lint.yaml").write_text("squash_merge_allowed: true\n", encoding="utf-8")
    _, out = run(root, capsys, "gather", "artifact", "src/first.py")
    assert "Makes src/second.py" not in out


# ---------- items are kept by UUID and shown by ID ----------


def test_an_item_is_kept_by_its_documents_uuid_and_shown_by_its_id() -> None:
    bundle = Bundle("t", [])
    bundle.add_item(Item("guideline:old-name", "guideline", "A", document_uuid="u-1"))
    bundle.add_item(Item("guideline:new-name", "guideline", "A", included=bundles.WHOLE, document_uuid="u-1"))
    bundle.add_item(Item("guideline:old-name", "guideline", "B", document_uuid="u-2"))  # another document under that ID
    assert list(bundle.items) == ["u-1", "u-2"]
    assert bundle.items["u-1"].key == "guideline:new-name"
    rendered = bundles.render_manifest(bundle)
    assert "`guideline:new-name`" in rendered and "`u-1`" not in rendered


def test_an_item_with_no_document_is_kept_by_its_key() -> None:
    assert Item("src/a.py", "file", "src/a.py").identity == "src/a.py"
    assert Item("guideline:x § Rule", "guideline", "X", section="Rule", document_uuid="u-1").identity == "u-1 § Rule"


def test_a_session_holds_a_document_by_uuid_whatever_name_it_is_read_by(three_versions: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, first = run(three_versions, capsys, "read", TARGET, "--known", "s")
    _, second = run(three_versions, capsys, "read", "guideline:target", TARGET_PATH, "--known", "s")
    assert first.count("<context-item") == 1 and 'key="guideline:target"' in first
    assert second.count("<context-item") == 0
