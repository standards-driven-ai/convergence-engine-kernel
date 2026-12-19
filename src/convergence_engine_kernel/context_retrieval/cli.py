"""engine-context-retrieval: what a piece of work needs, from one call.

Ask by task: `governs`, `cited-by`, `reach`, `trace` and `gather` answer questions about a record and say how complete
they are. `topic` and `find` are for questions with no subject record. Every command first brings the repository's
index up to date from its files, so its answers match them.
"""

import argparse
import datetime
import os
import re
import sqlite3
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from convergence_engine_kernel.context_retrieval import call_log, recipes, relations, render, since_cited, store
from convergence_engine_kernel.context_retrieval.answers import Answer
from convergence_engine_kernel.context_retrieval.files import ANSWERS_DIRECTORY, index_directory
from convergence_engine_kernel.context_retrieval.index import OpenIndex, open_current_index, project_directories_listed
from convergence_engine_kernel.context_retrieval.stems import query_words
from convergence_engine_kernel.errors import KernelError
from convergence_engine_kernel.kernel_data import pinned_kernel_commit
from convergence_engine_kernel.lint.changes import changed_paths
from convergence_engine_kernel.modules.loading import session_text
from convergence_engine_kernel.versions import history
from convergence_engine_kernel.versions.history import HistoryUnavailable
from convergence_engine_kernel.versions.index import refresh as refresh_version_index

LONG_OUTPUT_LINES = 100
WHOLE_FILE_LIMIT = 12_000
PREVIEW_LINES = 40
EXIT_NOT_FOUND = 1
EXIT_ERROR = 2


def repository_root(start: Path) -> Path:
    completed = subprocess.run(["git", "-C", str(start), "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=False)
    return Path(completed.stdout.strip()) if completed.returncode == 0 else start


def _reader(index: OpenIndex) -> relations.Reader:
    return relations.Reader(index.conn, index.catalog, index.declared_by_module)


def _deliver(root: Path, command: str, subject: str, text: str, paths: list[str], to_file_when_long: bool) -> None:
    """Print the answer; a long topic set goes to a file, with its head and the file's path printed."""
    call_log.append_call(root, command, subject, paths, len(text))
    lines = text.splitlines()
    if not to_file_when_long or len(lines) <= LONG_OUTPUT_LINES:
        print(text, end="")
        return
    name = re.sub(r"[^a-z0-9]+", "-", subject.lower()).strip("-")[:60] or "answer"
    path = index_directory(root) / ANSWERS_DIRECTORY / f"{command}-{name}.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")
    coverage = lines[next((i for i, line in enumerate(lines) if line.startswith("Coverage")), len(lines)) :]
    print(
        "\n".join(
            [
                *lines[:PREVIEW_LINES],
                "",
                f"... {len(lines)} lines in all; the whole set is in {path}. Read it before concluding anything is missing.",
                "",
                *coverage,
            ]
        )
    )


def _answer_command(index: OpenIndex, args: argparse.Namespace, build: Callable[[relations.Reader, store.Document], Answer]) -> int:
    reader = _reader(index)
    found = relations.resolve_subject(reader, args.subject)
    if not found and args.command == "cited-by" and ":" in args.subject:
        answer = relations.cited_by_id(reader, args.subject.strip("`"))
        _deliver(index.root, args.command, args.subject, render.render_answer(reader, answer), answer.paths, False)
        return 0 if answer.members else EXIT_NOT_FOUND
    if not found:
        print(f"no record, UUID or path matches `{args.subject}`; try: engine-context-retrieval find {args.subject}", file=sys.stderr)
        return EXIT_NOT_FOUND
    for document in found:
        answer = build(reader, document)
        _deliver(index.root, args.command, args.subject, render.render_answer(reader, answer), [document.path, *answer.paths], False)
    return 0


def run_governs(index: OpenIndex, args: argparse.Namespace) -> int:
    return _answer_command(index, args, relations.governs)


def run_cited_by(index: OpenIndex, args: argparse.Namespace) -> int:
    return _answer_command(index, args, relations.cited_by)


def run_reach(index: OpenIndex, args: argparse.Namespace) -> int:
    return _answer_command(index, args, relations.reach)


def run_trace(index: OpenIndex, args: argparse.Namespace) -> int:
    return _answer_command(
        index,
        args,
        lambda reader, document: relations.trace(
            reader, document, args.depth, tuple(args.within), args.through_indexes, tuple(dict.fromkeys(args.follow))
        ),
    )


def run_topic(index: OpenIndex, args: argparse.Namespace) -> int:
    reader = _reader(index)
    found = relations.topic(reader, args.query, args.depth, args.seeds, args.deeper_siblings)
    _deliver(index.root, "topic", args.query, render.render_answer(reader, found.answer), found.answer.paths, True)
    return 0 if found.answer.members else EXIT_NOT_FOUND


def run_find(index: OpenIndex, args: argparse.Namespace) -> int:
    reader = _reader(index)
    found = relations.find(reader, args.query)
    words = query_words(args.query)
    text = render.render_find(reader, index.root, args.query, words, found, args.page)
    shown = found[(args.page - 1) * render.FIND_PAGE : args.page * render.FIND_PAGE]
    _deliver(index.root, "find", args.query, text, [document.path for document, _ in shown], False)
    return 0 if found else EXIT_NOT_FOUND


def run_show(index: OpenIndex, args: argparse.Namespace) -> int:
    reader = _reader(index)
    found = relations.resolve_subject(reader, args.subject)
    if not found:
        print(f"no record, UUID or path matches `{args.subject}`", file=sys.stderr)
        return EXIT_NOT_FOUND
    for document in found:
        _deliver(index.root, "show", args.subject, render.render_show(reader, document, index.root), [document.path], False)
    return 0


def run_read(index: OpenIndex, args: argparse.Namespace) -> int:
    reader = _reader(index)
    found = relations.resolve_subject(reader, args.subject)
    if not found:
        print(f"no record, UUID or path matches `{args.subject}`", file=sys.stderr)
        return EXIT_NOT_FOUND
    applied = session_text(index.root, found[0].path, project_directories_listed(index.root))
    text, ok = render.render_read(index.root, reader, found[0], args.section, WHOLE_FILE_LIMIT, applied)
    _deliver(index.root, "read", args.subject, text, [found[0].path], False)
    return 0 if ok else EXIT_NOT_FOUND


SINCE_CITED_DESCRIPTION = """\
For each reference object in the subject's front matter that cites a living record, it gives:

- the text at the version the citation names, `v{n}`: the state where that version began, the commit where the Change
  that made it reached the default branch; for a record made before Change records, `v1` is its state when versioning
  began for it (guideline:versioning § Citations);
- the current text, this checkout's file;
- a unified diff from the one to the other, or "unchanged";
- the Changes between, from the version index: each Change covering the record that reached the default branch after
  the cited version, with its UUID, title, the commit where it reached the branch, and its effect marked altering or
  correcting (any other effect by its own name; a migration's touch is left out). An edit in this checkout not yet
  merged shows in the diff with no Change listed.

Where there is no version to compare, it says why and gives the current text alone: the citation names no version;
the version is pending (`v{base}+{tag}`, whose Change is not yet on the default branch); or it is not resolvable (a
number the record never had, or a file git cannot find there). A sealed record gets no view, since its text never
changes; a record held by a workspace or another repository is left to its holder. A record of the pinned kernel is
read in the kernel's history when --kernel-clone names a local clone holding the pinned commit: its Changes up to that
commit, its current text the pinned one. A living record cited by a plain ID, in the body or in a front-matter field,
is listed as naming no version, without its text.
Where history is missing (a shallow clone), it fails closed and names the command to run, as engine-versions does.
"""


def kernel_history(index: OpenIndex, clone: Path | None, pinned_commit: str | None) -> since_cited.KernelHistory | None:
    """The pinned kernel's history, read in a local clone of the kernel, when the index holds the pinned kernel's records,
    a clone is given and the installer recorded the commit it was built from. Fails loud when the clone lacks that commit."""
    if clone is None or index.pinned_kernel is None:
        return None
    if pinned_commit is None:
        raise KernelError("the installed kernel records no commit it was built from, so its history cannot be read")
    if history.resolve_commit(clone, pinned_commit) is None:
        raise KernelError(f"{clone} does not hold the pinned kernel commit {pinned_commit}: fetch it there")
    resolved = clone.resolve()
    return since_cited.KernelHistory(_kernel_prefix(index) or "", resolved, lambda: refresh_version_index(resolved, pinned_commit))


def _kernel_prefix(index: OpenIndex) -> str | None:
    if index.pinned_kernel is None:
        return None
    return Path(os.path.relpath(index.pinned_kernel.resolve(), index.root.resolve())).as_posix()


def _since_cited(
    index: OpenIndex, reader: relations.Reader, subject: store.Document, fields: tuple[str, ...], clone: Path | None
) -> since_cited.SinceCited:
    kernel = kernel_history(index, clone, pinned_kernel_commit())
    return since_cited.since_cited(
        reader, index.root, subject, fields, lambda: refresh_version_index(index.root), kernel, _kernel_prefix(index)
    )


def run_since_cited(index: OpenIndex, args: argparse.Namespace) -> int:
    reader = _reader(index)
    fields = tuple(dict.fromkeys(args.field))
    relations.require_link_fields(reader, fields)
    found = relations.resolve_subject(reader, args.subject)
    if not found:
        print(f"no record, UUID or path matches `{args.subject}`", file=sys.stderr)
        return EXIT_NOT_FOUND
    answer = _since_cited(index, reader, found[0], fields, args.kernel_clone)
    text = render.render_since_cited(reader, found[0], answer, fields)
    paths = [found[0].path, *(view.target.path for view in answer.views if view.target)]
    _deliver(index.root, "since-cited", args.subject, text, paths, False)
    return 0 if answer.views else EXIT_NOT_FOUND


def run_gather(index: OpenIndex, args: argparse.Namespace) -> int:
    reader = _reader(index)
    recipe = recipes.find_recipe(recipes.load_recipes(index.root), args.recipe)
    found = relations.resolve_subject(reader, args.subject)
    if not found:
        print(f"recipe {recipe.name} expects {recipe.subject}; nothing matches `{args.subject}`", file=sys.stderr)
        return EXIT_NOT_FOUND
    subject = found[0]
    entries = recipes.materialize(index.root, reader, recipes.select(reader, recipe, subject))
    text = recipes.render_bundle(reader, recipe, subject, entries, relations.subject_coverage(reader, subject))
    paths = [entry.member.path for entry in entries]
    if args.since_cited:
        answer = _since_cited(index, reader, subject, (), args.kernel_clone)
        text += "\n" + render.render_since_cited(reader, subject, answer, ())
        paths += [view.target.path for view in answer.views if view.target and view.target.path not in paths]
    _deliver(index.root, "gather", f"{recipe.name} {args.subject}", text, paths, False)
    return 0


def run_recipes(index: OpenIndex, args: argparse.Namespace) -> int:
    for recipe in recipes.load_recipes(index.root).values():
        print(f"{recipe.name}\t<{recipe.subject}>\t{recipe.description}")
    return 0


def run_sql(index: OpenIndex, args: argparse.Namespace) -> int:
    names, rows = store.fetch(index.conn, args.query)
    print("\t".join(names))
    for row in rows:
        print("\t".join("" if value is None else str(value) for value in row))
    return 0


def run_misses(index: OpenIndex, args: argparse.Namespace) -> int:
    """What a change touched that no call gave, since a time: the miss log beside the run log."""
    since = datetime.datetime.fromisoformat(args.since)
    since = since if since.tzinfo else since.replace(tzinfo=datetime.UTC)
    calls = call_log.calls_since(index.root, since)
    changed = changed_paths(index.root, args.base)
    if changed is None:
        print(f"`{args.base}` does not resolve to a commit", file=sys.stderr)
        return EXIT_ERROR
    missed = call_log.misses(changed, calls)
    print(f"Calls since {since.isoformat()}: {len(calls)}; characters returned: {sum(c.characters for c in calls)}.")
    print(f"Files changed since {args.base}: {len(changed)}; given by no call: {len(missed)}.")
    print("\n".join(f"- {path}" for path in missed))
    return 0


COMMANDS: dict[str, Callable[[OpenIndex, argparse.Namespace], int]] = {
    "governs": run_governs,
    "cited-by": run_cited_by,
    "reach": run_reach,
    "trace": run_trace,
    "gather": run_gather,
    "topic": run_topic,
    "find": run_find,
    "show": run_show,
    "since-cited": run_since_cited,
    "read": run_read,
    "recipes": run_recipes,
    "run-sql": run_sql,
    "misses": run_misses,
}


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="engine-context-retrieval", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", help="the repository to answer over (default: the git repository holding the current directory)")
    sub = p.add_subparsers(dest="command", required=True)
    subject_help = "a record ID (`kind:slug`), a former ID, a UUID or a path"
    for name, description in (
        ("governs", "everything that governs a file, in three tiers, with what each tier is certain of"),
        ("cited-by", "every file that cites it: by link, ID, UUID, path or title; holds what `grep -F` finds"),
        ("reach", "what a change to it may reach: what it governs and checks, its later records, what cites it"),
    ):
        sub.add_parser(name, help=description).add_argument("subject", help=subject_help)
    trace = sub.add_parser("trace", help="files reached by following citations outward, as far as a stopping rule you state")
    trace.add_argument("subject", help=subject_help)
    trace.add_argument("--depth", type=int, help="how many citation steps to follow")
    trace.add_argument("--within", action="append", default=[], help="follow only into paths matching this glob (repeatable)")
    trace.add_argument("--through-indexes", action="store_true", help="also follow registry, README and CLAUDE files")
    trace.add_argument(
        "--follow",
        action="append",
        default=[],
        metavar="FIELD",
        help="follow only the links held in this typed field, such as serves_screens, to their end (repeatable)",
    )
    gather = sub.add_parser("gather", help="one bundle of what a kind of work needs (see `recipes`)")
    gather.add_argument("recipe")
    gather.add_argument("subject", help=subject_help)
    gather.add_argument(
        "--since-cited",
        action="store_true",
        help="also the since-cited view of the subject's citations, in the same answer (off by default: it costs tokens)",
    )
    gather.add_argument(
        "--kernel-clone",
        type=Path,
        metavar="PATH",
        help="a local clone of the kernel holding the pinned commit, to read the history of the kernel's records it cites",
    )

    topic = sub.add_parser(
        "topic", help="a candidate set for a subject in words with no record: never complete, always says what it covered"
    )
    topic.add_argument("query")
    topic.add_argument("--depth", type=int, default=relations.TOPIC_DEPTH, help="BM25 ranks listed (default 200)")
    topic.add_argument("--seeds", type=int, default=relations.TOPIC_SEEDS, help="best hits whose links and considerations are added")
    topic.add_argument("--deeper-siblings", action="store_true", help="also files in subfolders of the seeds' considerations")
    find = sub.add_parser("find", help="every file holding a word, best first, 100 to a page with a count of the rest")
    find.add_argument("query")
    find.add_argument("--page", type=int, default=1)
    sub.add_parser("show", help="a file's identity, standing and every link in and out").add_argument("subject", help=subject_help)
    read = sub.add_parser("read", help="a file's text, or one section of it")
    read.add_argument("subject", help=subject_help)
    read.add_argument("--section", help="a heading, or part of one")
    cited = sub.add_parser(
        "since-cited",
        help="for each living record it cites: the text at the version cited, the current text, the diff and the Changes between",
        description=SINCE_CITED_DESCRIPTION,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    cited.add_argument("subject", help=subject_help)
    cited.add_argument("--field", action="append", default=[], metavar="FIELD", help="only the citations in this field (repeatable)")
    cited.add_argument(
        "--kernel-clone",
        type=Path,
        metavar="PATH",
        help="a local clone of the kernel holding the pinned commit, to read the history of the kernel's records it cites",
    )

    sub.add_parser("recipes", help="the recipes `gather` takes")
    sql = sub.add_parser("run-sql", help="read-only SQL over the index's tables")
    sql.add_argument("query")
    misses = sub.add_parser("misses", help="files changed since a commit that no call since a time gave")
    misses.add_argument("--since", required=True, help="an ISO time, such as when the session began")
    misses.add_argument("--base", default="HEAD", help="the commit the change started from (default HEAD)")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    root = Path(args.root).resolve() if args.root else repository_root(Path.cwd())
    try:
        index = open_current_index(root)
    except (store.SQLiteTooOld, sqlite3.Error, KernelError) as error:
        print(f"engine-context-retrieval: {error}", file=sys.stderr)
        return EXIT_ERROR
    try:
        return COMMANDS[args.command](index, args)
    except (recipes.RecipeError, relations.StoppingRuleMissing, sqlite3.Error, ValueError, HistoryUnavailable) as error:
        print(f"engine-context-retrieval: {error}", file=sys.stderr)
        return EXIT_ERROR
    finally:
        index.conn.close()


if __name__ == "__main__":
    sys.exit(main())
