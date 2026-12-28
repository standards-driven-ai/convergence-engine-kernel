"""engine-context-retrieval follows files to the Changes that made them, and answers many subjects in one call.

A small git repository whose commits name their Changes by trailer, with a rename and a squash commit, so every answer
is known. The query-count tests count the statements the index connection runs: they must not grow with the subjects.
"""

import os
import sqlite3
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

from convergence_engine_kernel.context_retrieval import bundles, call_log, cli, store, text_budget
from convergence_engine_kernel.context_retrieval.bundles import Bundle, BundleEdge, Item
from convergence_engine_kernel.context_retrieval.index import NAMED_BY_RECORD_ADDED, NAMED_BY_TRAILER, OpenIndex, open_current_index
from convergence_engine_kernel.context_retrieval.recipes import RecipeError, load_recipes, parse_recipes
from tests.conftest import fixed_uuid

GUIDELINE_UUID = fixed_uuid(101, 4)
OTHER_GUIDELINE_UUID = fixed_uuid(102, 4)
MISSING_ASSUMPTION_UUID = fixed_uuid(103, 4)
CHANGE_ONE = "01a29000-0000-7000-8000-000000000001"
CHANGE_TWO = "01a29000-0000-7000-8000-000000000002"
CHANGE_SQUASHED = "01a29000-0000-7000-8000-000000000003"
MANY = 40
KERNEL_RECIPE_SETS = {"edit-record": "decided", "change": "decided", "change-impact": "exploratory", "artifact": "exploratory"}


def git(root: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, text=True, check=True).stdout


def write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def commit(root: Path, message: str, change_uuid: str | None = None) -> None:
    git(root, "add", "-A")
    trailer = ["--trailer", f"Change-UUID: {change_uuid}"] if change_uuid else []
    git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", message, *trailer)


def guideline(slug: str, record_uuid: str, title: str, body: str = "") -> str:
    return (
        f'---\nguideline_uuid: {record_uuid}\nguideline_slug: {slug}\ntitle: "{title}"\nrecord_schema_version: 3\nstanding: active\n---\n\n'
        f"# {title}\n\n## Rule\n\n{body or 'Keep it short.'}\n"
    )


def change(slug: str, change_uuid: str, covers: str, extra: str = "") -> str:
    return (
        f'---\nchange_uuid: {change_uuid}\nchange_slug: {slug}\ntitle: "{slug}"\nrecord_schema_version: 2\n'
        "scope: {scope_kind: repository-wide}\n"
        f"concerns: [efficiency]\ncovers_records: [{covers}]\n{extra}---\n\n# {slug}\n\n## Change\n\nIt changed.\n\n"
        "## Rationale\n\nBecause.\n\n## Consequences\n\nNone.\n"
    )


CONFORMS = (
    "conforms_to:\n"
    f'  - {{record_kind: guideline, record_uuid: {OTHER_GUIDELINE_UUID}, record_title: "Other", section: "Rule", version: v1}}\n'
    "relies_on_assumptions:\n"
    f'  - {{record_kind: assumption, record_uuid: {MISSING_ASSUMPTION_UUID}, record_title: "Not here"}}\n'
)


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    write(tmp_path, "guidelines/rule.md", guideline("rule", GUIDELINE_UUID, "The Rule"))
    write(tmp_path, "guidelines/other.md", guideline("other", OTHER_GUIDELINE_UUID, "The Other Rule"))
    write(tmp_path, "src/a.py", "A = 1\n")
    write(tmp_path, "src/b.py", "B = 1\n")
    for number in range(MANY):
        write(tmp_path, f"many/file_{number:03}.py", f"N = {number}\n")
    commit(tmp_path, "start, before trailers")
    write(tmp_path, "src/a.py", "A = 2\n")
    write(tmp_path, "guidelines/rule.md", guideline("rule", GUIDELINE_UUID, "The Rule", "Keep it shorter."))
    write(
        tmp_path,
        "changes/2026/12/22/change-one.md",
        change("change-one", CHANGE_ONE, f"{{record_uuid: {GUIDELINE_UUID}, effect: altered}}", CONFORMS),
    )
    for number in range(MANY):
        write(tmp_path, f"many/file_{number:03}.py", f"N = {number + 1}\n")
    commit(tmp_path, "Change one alters the rule", CHANGE_ONE)
    write(
        tmp_path,
        "changes/2026/12/22/change-two.md",
        change("change-two", CHANGE_TWO, f"{{record_uuid: {OTHER_GUIDELINE_UUID}, effect: altered}}"),
    )
    write(tmp_path, "guidelines/other.md", guideline("other", OTHER_GUIDELINE_UUID, "The Other Rule", "Say why."))
    write(tmp_path, "src/b.py", "B = 2\n")
    commit(tmp_path, "Change two alters the other rule", CHANGE_TWO)
    git(tmp_path, "mv", "src/a.py", "src/moved.py")
    for number in range(MANY):
        write(tmp_path, f"many/file_{number:03}.py", f"N = {number + 2}\n")
    commit(tmp_path, "Change two moves a", CHANGE_TWO)
    write(
        tmp_path,
        "changes/2026/12/22/squashed.md",
        change("squashed", CHANGE_SQUASHED, f"{{record_uuid: {GUIDELINE_UUID}, effect: corrected}}"),
    )
    write(tmp_path, "src/c.py", "C = 1\n")
    write(tmp_path, "guidelines/rule.md", guideline("rule", GUIDELINE_UUID, "The Rule", "Keep it shorter, always."))
    commit(tmp_path, "A squash commit with no trailer")
    return tmp_path


def run(root: Path, capsys: pytest.CaptureFixture[str], *arguments: str) -> tuple[int, str]:
    code = cli.main(["--root", str(root), *arguments])
    return code, capsys.readouterr().out


def items(out: str) -> dict[str, list[str]]:
    rows = out.split("## Items", 1)[1].split("Coverage:", 1)[0].splitlines()
    return {
        cells[1].strip().strip("`"): [c.strip() for c in cells[2:-1]] for row in rows if row.startswith("| `") for cells in [row.split("|")]
    }


def edges(out: str) -> list[tuple[str, str, str, str]]:
    rows = out.split("## Edges", 1)[1].split("## Items", 1)[0].splitlines()
    found = []
    for row in rows[3:]:
        if row.startswith("| `"):
            cells = [cell.strip() for cell in row.split("|")[1:-1]]
            found.append((cells[0], cells[1], cells[2], cells[3]))
    return found


def names(cell: str) -> set[str]:
    return {name.strip().strip("`") for name in cell.split(",")}


# ---------- the index of commits and their Changes ----------


def test_the_index_reads_each_commits_trailers_paths_and_squashed_change(repository: Path) -> None:
    index = open_current_index(repository)
    rows = index.conn.execute("SELECT change_uuid, named_by, count(*) FROM main.commit_changes GROUP BY 1, 2 ORDER BY 1").fetchall()
    assert rows == [(CHANGE_ONE, NAMED_BY_TRAILER, 1), (CHANGE_TWO, NAMED_BY_TRAILER, 2), (CHANGE_SQUASHED, NAMED_BY_RECORD_ADDED, 1)]
    renames = index.conn.execute("SELECT old_path, new_path FROM main.path_renames").fetchall()
    assert renames == [("src/a.py", "src/moved.py")]
    assert store.history_counts(index.conn) == (5, 4)
    index.conn.close()


def test_the_index_adds_new_commits_and_rebuilds_when_history_is_rewritten(repository: Path) -> None:
    open_current_index(repository).conn.close()
    write(repository, "src/d.py", "D = 1\n")
    commit(repository, "Change two adds d", CHANGE_TWO)
    index = open_current_index(repository)
    assert store.history_counts(index.conn) == (6, 5)
    index.conn.close()
    git(repository, "reset", "-q", "--hard", "HEAD~2")
    index = open_current_index(repository)
    assert store.history_counts(index.conn) == (4, 3)
    index.conn.close()


# ---------- gather artifact and gather change ----------


def test_an_artifact_follows_its_path_back_through_a_rename(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(repository, capsys, "gather", "artifact", "src/moved.py")
    assert code == 0
    made = [edge for edge in edges(out) if edge[1] == "made by"]
    assert made == [("`src/moved.py`", "made by", "`change:change-two`, `change:change-one`", "")]  # newest first
    assert "commits that name no Change" in out  # the first commit, before trailers


def test_a_directory_and_a_glob_name_every_path_under_them(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, by_directory = run(repository, capsys, "gather", "artifact", "src/")
    _, by_glob = run(repository, capsys, "gather", "artifact", "src/*.py")
    for out in (by_directory, by_glob):
        assert {"change:change-one", "change:change-two", "change:squashed"} <= set(items(out))


def test_an_artifact_that_names_nothing_is_refused(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["--root", str(repository), "gather", "artifact", "nowhere/*.py"]) == cli.EXIT_NOT_FOUND


def test_a_hundred_paths_made_by_two_changes_name_each_change_once(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(repository, capsys, "gather", "artifact", *(f"many/file_{number:03}.py" for number in range(MANY)))
    assert code == 0
    found = items(out)
    assert [key for key in found if key.startswith("change:")] == ["change:change-two", "change:change-one"]
    made = [edge for edge in edges(out) if edge[1] == "made by"]
    assert len(made) == 1 and len(names(made[0][0])) == MANY  # one row: every subject, both Changes


def test_a_change_gives_what_it_covers_with_effect_and_version(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(repository, capsys, "gather", "change", "change:change-one")
    assert code == 0
    rows = {(edge[1], edge[2]): edge[3] for edge in edges(out)}
    assert rows[("covers (altered)", "`guideline:rule`")] == "v2"  # merged on main: it made the rule's second version
    assert rows[("conforms to (§ Rule)", "`guideline:other`")] == "v1"
    assert ("relies on", f"`record {MISSING_ASSUMPTION_UUID}`") in rows
    found = items(out)
    assert found["guideline:rule"][0] == "guideline"
    assert found[f"record {MISSING_ASSUMPTION_UUID}"][0] == "not held here"
    commit_keys = [key for key, cells in found.items() if cells[0] == "commit"]
    assert len(commit_keys) == 1 and "src/a.py" in found[commit_keys[0]][1]
    assert "diff --git" not in out


def test_diffs_come_only_when_asked(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, out = run(repository, capsys, "gather", "change", "change:change-one", "--diffs")
    assert "diff --git a/src/a.py b/src/a.py" in out and "+A = 2" in out


def test_edit_record_lists_the_changes_that_made_it(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, out = run(repository, capsys, "gather", "edit-record", "guideline:rule")
    made = {edge[2] for edge in edges(out) if edge[1] == "made by"}
    assert names(", ".join(made)) == {"change:squashed", "change:change-one"}
    assert items(out)["change:change-one"][4] == "listed"


# ---------- many subjects ----------


def test_many_subjects_give_one_answer_with_each_item_once(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(repository, capsys, "cited-by", "guideline:rule", "guideline:other")
    assert code == 0
    assert out.startswith("# cited-by for 2 subject(s)")
    assert list(items(out)).count("change:change-one") == 1  # it cites both


def test_a_subject_that_names_nothing_is_reported_beside_the_rest(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(repository, capsys, "show", "guideline:rule", "guideline:nowhere")
    assert code == cli.EXIT_NOT_FOUND and "The Rule" in out


def test_read_gives_many_texts_and_a_commits_patch(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    head = git(repository, "rev-parse", "HEAD").strip()[:12]
    code, out = run(repository, capsys, "read", "guideline:rule", "guideline:other", head)
    assert code == 0
    assert out.count("<context-item") == 3 and "+C = 1" in out


def test_known_names_what_the_session_holds_and_gives_it_again_once_changed(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, first = run(repository, capsys, "read", "guideline:rule", "guideline:other", "--known", "session-a")
    assert first.count("<context-item") == 2
    _, second = run(repository, capsys, "read", "guideline:rule", "guideline:other", "--known", "session-a")
    assert second.count("<context-item") == 0 and "not repeated (2)" in second
    _, other = run(repository, capsys, "read", "guideline:rule", "--known", "session-b")
    assert other.count("<context-item") == 1  # another session holds nothing yet
    write(repository, "guidelines/rule.md", guideline("rule", GUIDELINE_UUID, "The Rule", "Changed."))
    _, changed = run(repository, capsys, "read", "guideline:rule", "guideline:other", "--known", "session-a")
    assert changed.count("<context-item") == 1 and "Changed." in changed


def test_gather_text_with_known_leaves_out_what_the_session_holds(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    run(repository, capsys, "read", "guideline:rule", "--known", "s")
    _, out = run(repository, capsys, "gather", "edit-record", "guideline:rule", "--text", "--known", "s")
    assert 'key="guideline:rule"' not in out and "delivered in this session" in out
    assert call_log.delivered_in_session(repository, "s").keys() >= {GUIDELINE_UUID}  # kept by UUID, shown by ID


# ---------- the query count does not grow with the subjects ----------


def counting_index(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Every query the tool runs on the index connection for the command, after the index is open. The trace callback
    reports a statement SQLite runs inside another as an SQL comment beginning `--` (SQLITE_TRACE_STMT,
    https://www.sqlite.org/c3ref/c_trace.html, read 2026-12-22, which names trigger subprograms; the full-text tables'
    own reads inside one MATCH query are reported the same way here). Those are part of the one query, so they are left
    out."""
    statements: list[str] = []
    real: Callable[..., OpenIndex] = open_current_index

    def kept(statement: str) -> None:
        if not statement.startswith("--"):
            statements.append(statement)

    def opened(root: Path) -> OpenIndex:
        index = real(root)
        index.conn.set_trace_callback(kept)
        return index

    monkeypatch.setattr(cli, "open_current_index", opened)
    return statements


def query_count(root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], arguments: list[str]) -> int:
    statements = counting_index(monkeypatch)
    cli.main(["--root", str(root), *arguments])
    capsys.readouterr()
    return len(statements)


MANY_PATHS = [f"many/file_{number:03}.py" for number in range(MANY)]


@pytest.mark.parametrize(
    "command",
    [
        ["gather", "artifact"],
        ["gather", "edit-record"],
        ["gather", "change-impact"],
        ["governs"],
        ["cited-by"],
        ["reach"],
        ["trace", "--depth", "2"],
        ["show"],
        ["read"],
        ["since-cited"],
    ],
)
def test_the_query_count_does_not_grow_with_the_subjects(
    repository: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], command: list[str]
) -> None:
    few = query_count(repository, monkeypatch, capsys, [*command, *MANY_PATHS[:2]])
    many = query_count(repository, monkeypatch, capsys, [*command, *MANY_PATHS])
    assert few == many, f"{command}: {few} queries for 2 subjects, {many} for {MANY}"


# ---------- pure parts ----------


def test_edges_group_by_source_then_by_target() -> None:
    bundle = Bundle("t", ["a", "b"])
    for subject in ("a", "b"):
        bundle.add_edge(BundleEdge(subject, "made by", "change:x"))
    for record in ("r1", "r2"):
        bundle.add_edge(BundleEdge("change:x", "covers", record, "v2", "altered"))
    rows = bundles.grouped_edges(bundle.edges)
    assert [(row.sources, row.targets) for row in rows] == [(("a", "b"), ("change:x",)), (("change:x",), ("r1", "r2"))]


def test_an_item_keeps_the_fullest_text_it_was_asked_for() -> None:
    bundle = Bundle("t", [])
    bundle.add_item(Item("k", "file", "K", included=bundles.LISTED))
    bundle.add_item(Item("k", "file", "K", included="§ Rule"))
    bundle.add_item(Item("k", "file", "K", included=bundles.LISTED))
    assert bundle.items["k"].included == "§ Rule"
    bundle.add_item(Item("k", "file", "K", included=bundles.WHOLE))
    assert bundle.items["k"].included == bundles.WHOLE


@pytest.mark.parametrize(
    "recipe",
    [
        "recipes:\n  r: {description: d, subject: s, item_set: decided, subject_form: paths, steps: [{take: governs, why: w}]}\n",
        "recipes:\n  r: {description: d, subject: s, item_set: decided, subject_form: files, steps: [{take: made-by, why: w}]}\n",
        "recipes:\n  r: {description: d, subject: s, item_set: decided, steps: [{take: made-by, expand: everything, why: w}]}\n",
        "recipes:\n  r: {description: d, subject: s, steps: [{take: subject, why: w}]}\n",  # no item_set
        "recipes:\n  r: {description: d, subject: s, item_set: settled, steps: [{take: subject, why: w}]}\n",
    ],
)
def test_a_malformed_recipe_is_refused(recipe: str) -> None:
    with pytest.raises(RecipeError):
        parse_recipes(recipe, "test")


@pytest.mark.parametrize("item_set", ["decided", "exploratory"])
def test_a_recipe_declares_whether_its_set_is_decided_or_exploratory(item_set: str) -> None:
    recipe = f"recipes:\n  r: {{description: d, subject: s, item_set: {item_set}, steps: [{{take: subject, why: w}}]}}\n"
    assert parse_recipes(recipe, "test")["r"].item_set == item_set


def test_the_kernels_recipes_declare_their_sets(tmp_path: Path) -> None:
    found = {name: recipe.item_set for name, recipe in load_recipes(tmp_path).items()}
    assert found == KERNEL_RECIPE_SETS


def test_tiers_are_given_in_order_while_they_fit() -> None:
    by_tier = {0: 400, 1: 800, 2: 40}  # 100, 200 and 10 tokens
    assert text_budget.tiers_within(by_tier, 1_000) == text_budget.TiersGiven(frozenset({0, 1, 2}), 3, 310, 310)
    assert text_budget.tiers_within(by_tier, 300).tiers == frozenset({0, 1})
    assert text_budget.tiers_within(by_tier, 299).tiers == frozenset({0})  # tier 2 would fit, but follows one that did not
    assert text_budget.tiers_within(by_tier, 99) == text_budget.TiersGiven(frozenset(), 3, 310, 0)
    assert text_budget.tiers_within({}, 10) == text_budget.TiersGiven(frozenset(), 0, 0, 0)


def test_the_index_schema_holds_each_links_version_and_effect(repository: Path) -> None:
    index = open_current_index(repository)
    rows = index.conn.execute(
        "SELECT relation, version, effect FROM links WHERE relation IN ('covers_records', 'conforms_to') ORDER BY 1, 3"
    ).fetchall()
    assert ("conforms_to", "v1", None) in rows and ("covers_records", None, "altered") in rows
    index.conn.close()
    assert isinstance(index.conn, sqlite3.Connection)


# ---------- the sections each commit altered ----------


def test_the_index_holds_the_sections_each_commit_altered(repository: Path) -> None:
    index = open_current_index(repository)
    rows = index.conn.execute(
        "SELECT cc.change_uuid, s.path, s.trail, s.effect FROM main.commit_sections s"
        " JOIN main.commit_changes cc ON cc.commit_id = s.commit_id ORDER BY 1, 2, 3"
    ).fetchall()
    index.conn.close()
    assert (CHANGE_ONE, "guidelines/rule.md", '["Rule"]', "altered") in rows
    assert (CHANGE_TWO, "guidelines/other.md", '["Rule"]', "altered") in rows
    assert all(not path.startswith("changes/") and path.endswith(".md") for _, path, _, _ in rows)  # never a Change record


def test_the_first_commit_adds_each_markdown_file_whole(repository: Path) -> None:
    index = open_current_index(repository)
    rows = index.conn.execute("SELECT path, trail, effect FROM main.commit_sections WHERE effect = 'added' ORDER BY path").fetchall()
    index.conn.close()
    assert rows == [("guidelines/other.md", None, "added"), ("guidelines/rule.md", None, "added")]


def test_new_commits_add_their_sections_and_a_rewritten_history_drops_them(repository: Path) -> None:
    open_current_index(repository).conn.close()
    write(
        repository, "guidelines/rule.md", guideline("rule", GUIDELINE_UUID, "The Rule", "Keep it shorter, always.") + "\n## Added\n\nNew.\n"
    )
    commit(repository, "Change two adds a part", CHANGE_TWO)
    index = open_current_index(repository)
    added = index.conn.execute("SELECT trail, effect FROM main.commit_sections WHERE effect = 'added' AND trail IS NOT NULL").fetchall()
    index.conn.close()
    assert added == [('["Added"]', "added")]
    git(repository, "reset", "-q", "--hard", "HEAD~1")
    index = open_current_index(repository)
    assert index.conn.execute("SELECT count(*) FROM main.commit_sections WHERE trail = '[\"Added\"]'").fetchone() == (0,)
    index.conn.close()


def test_a_change_shows_the_sections_its_commits_altered(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, out = run(repository, capsys, "show", "change:change-one")
    assert "Sections altered in guidelines/rule.md: § Rule" in out
    _, gathered = run(repository, capsys, "gather", "change", "change:change-one")
    commit_keys = [key for key, cells in items(gathered).items() if cells[0] == "commit"]
    assert "guidelines/rule.md (§ Rule)" in items(gathered)[commit_keys[0]][1]


def test_a_standard_shows_the_changes_that_altered_each_section(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, out = run(repository, capsys, "show", "guideline:rule")
    assert "Changes by section: § Rule: change:squashed, change:change-one" in out  # newest first
    _, other = run(repository, capsys, "show", "guideline:other")
    assert "Changes by section: § Rule: change:change-two" in other


def test_a_record_with_no_section_altered_by_a_change_shows_none(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, out = run(repository, capsys, "show", "change:change-two")
    assert "Changes by section" not in out and "Sections altered in guidelines/other.md: § Rule" in out


def _same_second_repository(root: Path, rounds: int) -> list[str]:
    """`rounds` commits made in one second, each altering the rule under a Change of its own; their Changes, oldest first."""
    env = {**os.environ, "GIT_AUTHOR_DATE": "2026-12-28T12:00:00Z", "GIT_COMMITTER_DATE": "2026-12-28T12:00:00Z"}
    git(root, "init", "-q", "-b", "main")
    made = []
    for number in range(rounds):
        change_uuid = fixed_uuid(900 + number, version=7)
        write(root, "guidelines/rule.md", guideline("rule", GUIDELINE_UUID, "The Rule", f"Round {number}."))
        covers = f"{{record_uuid: {GUIDELINE_UUID}, effect: altered}}"
        write(root, f"changes/2026/12/28/round-{number}.md", change(f"round-{number}", change_uuid, covers))
        subprocess.run(["git", "-C", str(root), "add", "-A"], check=True, env=env)
        message = ["-m", f"Round {number}", "--trailer", f"Change-UUID: {change_uuid}"]
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run(["git", "-C", str(root), *identity, "commit", "-q", *message], check=True, env=env)
        made.append(change_uuid)
    return made


def test_commits_made_in_one_second_are_ordered_newest_first_by_history_not_by_hash(tmp_path: Path) -> None:
    # Root cause of a flaky ordering: ties on the commit time fell back to the commit hash.
    made = _same_second_repository(tmp_path, 6)
    index = open_current_index(tmp_path)
    found = [commit.change_uuid for commit in store.commits_of_changes(index.conn, made)]
    index.conn.close()
    assert found == list(reversed(made))
