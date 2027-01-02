"""The kernel's migration moves: Decisions into year and month folders, and a kinds declaration to its new name, with every
reference following them."""

import datetime
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.document_kinds import home_path, kernel_kinds
from convergence_engine_kernel.migrations import cli
from convergence_engine_kernel.migrations.moves import Move, decision_moves, kind_declaration_moves, text_after_moves

SLUG = "2026-11-25-a-ruling"
OLD = f"decisions/{SLUG}.md"
NEW = f"decisions/2026/11/{SLUG}.md"


def decision(slug: str, decided_on: str) -> str:
    return f"---\ndecision_slug: {slug}\ndecided_on: {decided_on}\n---\n\n# A ruling\n"


class TestDecisionMoves:
    def test_a_decision_directly_in_a_decisions_folder_moves_to_its_year_and_month(self) -> None:
        texts = {OLD: decision(SLUG, "2026-11-25")}
        assert decision_moves([OLD], texts.__getitem__) == [Move(OLD, NEW)]

    def test_a_modules_decisions_move_within_that_module(self) -> None:
        path = f"standard-modules/general/layers/decisions/{SLUG}.md"
        moved = decision_moves([path], lambda _: decision(SLUG, "2026-11-25"))
        assert moved == [Move(path, f"standard-modules/general/layers/decisions/2026/11/{SLUG}.md")]

    def test_the_folders_follow_decided_on(self) -> None:
        assert decision_moves([OLD], lambda _: decision(SLUG, "2027-01-03"))[0].new_path == f"decisions/2027/01/{SLUG}.md"

    def test_without_decided_on_the_slugs_date_is_used(self) -> None:
        assert decision_moves([OLD], lambda _: "# No front matter\n")[0].new_path == NEW

    def test_a_registry_a_readme_and_a_decision_already_moved_stay(self) -> None:
        paths = ["decisions/registry.md", "decisions/README.md", NEW, "decisions/notes.txt", "other/2026-11-25-a.md"]
        assert decision_moves(paths, lambda _: "") == []


MOVES = [Move(OLD, NEW), Move("decisions/2026-12-01-other.md", "decisions/2026/12/2026-12-01-other.md")]


class TestReferencesFollow:
    def test_a_repository_path_naming_a_moved_decision_is_rewritten(self) -> None:
        path, text = text_after_moves("guidelines/g.md", f"See `{OLD}` and `standard-modules/m/{OLD}`.\n", MOVES)
        assert (path, text) == ("guidelines/g.md", f"See `{NEW}` and `standard-modules/m/{NEW}`.\n")

    def test_a_relative_link_into_a_moved_decision_is_rewritten(self) -> None:
        _, text = text_after_moves("guidelines/g.md", f"[a ruling](../{OLD}#decision)\n", MOVES)
        assert text == f"[a ruling](../{NEW}#decision)\n"

    def test_a_moved_decisions_own_links_still_reach_their_targets(self) -> None:
        text = "[g](../guidelines/g.md), [other](2026-12-01-other.md), [web](https://example.org/x.md), [here](#rationale)\n"
        path, moved = text_after_moves(OLD, text, MOVES)
        assert path == NEW
        assert moved == (
            "[g](../../../guidelines/g.md), [other](../12/2026-12-01-other.md), [web](https://example.org/x.md), [here](#rationale)\n"
        )

    def test_a_path_that_names_no_moved_decision_is_left_alone(self) -> None:
        text = "`decisions/2026-11-25-elsewhere.md`, `mydecisions/2026-11-25-a-ruling.md`, [g](../guidelines/g.md)\n"
        assert text_after_moves("guidelines/g.md", text, MOVES) == ("guidelines/g.md", text)

    def test_running_twice_changes_nothing(self) -> None:
        _, once = text_after_moves("guidelines/g.md", f"`{OLD}`\n", MOVES)
        assert text_after_moves("guidelines/g.md", once, MOVES)[1] == once


class TestKindDeclarationMoves:
    def test_each_kinds_declaration_under_its_old_name_moves_beside_itself(self) -> None:
        paths = ["record-kinds.yaml", "standard-modules/m/record-kinds.yaml", "decisions/registry.md"]
        assert kind_declaration_moves(paths) == [
            Move("record-kinds.yaml", "document-kinds.yaml"),
            Move("standard-modules/m/record-kinds.yaml", "standard-modules/m/document-kinds.yaml"),
        ]

    def test_a_declaration_already_named_for_documents_and_a_lookalike_stay(self) -> None:
        assert kind_declaration_moves(["document-kinds.yaml", "my-record-kinds.yaml", "record-kinds.yaml.bak"]) == []

    def test_every_mention_of_the_old_name_follows_and_a_lookalike_stays(self) -> None:
        moves = [Move("record-kinds.yaml", "document-kinds.yaml")]
        text = "Declared in `record-kinds.yaml` and `m/record-kinds.yaml`; `my-record-kinds.yaml` is another file.\n"
        _, moved = text_after_moves("README.md", text, moves)
        assert moved == "Declared in `document-kinds.yaml` and `m/document-kinds.yaml`; `my-record-kinds.yaml` is another file.\n"
        assert text_after_moves("README.md", moved, moves)[1] == moved

    def test_a_record_keeps_the_old_name_it_was_written_with(self) -> None:
        moves = [Move("record-kinds.yaml", "document-kinds.yaml")]
        text = "Declared in `record-kinds.yaml`.\n"
        for record in ("changes/2026/12/31/a-change.md", "decisions/2026/12/2026-12-31-a.md", "guard-log/run.yaml", "m/attestations/a.md"):
            assert text_after_moves(record, text, moves)[1] == text
        assert text_after_moves("guidelines/g.md", text, moves)[1] == "Declared in `document-kinds.yaml`.\n"

    def test_without_a_declaration_moving_the_old_name_in_text_stays(self) -> None:
        text = "History names `record-kinds.yaml`.\n"
        assert text_after_moves("README.md", text, MOVES)[1] == text


class TestTheCommand:
    def write(self, root: Path, relative: str, text: str) -> None:
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text(text, encoding="utf-8")

    def test_check_reports_a_decision_still_to_move_and_changes_nothing(self, tmp_path: Path) -> None:
        self.write(tmp_path, OLD, decision(SLUG, "2026-11-25"))
        assert cli.main([str(tmp_path), "--check"]) == 1
        assert (tmp_path / OLD).is_file()

    def test_it_moves_the_decision_rewrites_references_and_a_second_run_finds_nothing(self, tmp_path: Path) -> None:
        self.write(tmp_path, OLD, decision(SLUG, "2026-11-25"))
        self.write(tmp_path, "backlog/b.md", f"Cites `{OLD}`.\n")
        (tmp_path / "image.png").write_bytes(b"\x89PNG\r\n\x1a\n\xff\xfe")
        assert cli.main([str(tmp_path)]) == 0
        assert not (tmp_path / OLD).exists() and (tmp_path / NEW).is_file()
        assert (tmp_path / "backlog/b.md").read_text(encoding="utf-8") == f"Cites `{NEW}`.\n"
        assert cli.main([str(tmp_path), "--check"]) == 0

    def test_it_renames_a_kinds_declaration_and_renames_its_keys(self, tmp_path: Path) -> None:
        self.write(tmp_path, "record-kinds.yaml", "kinds: []\n")
        self.write(tmp_path, "README.md", "Kinds: `record-kinds.yaml`.\n")
        assert cli.main([str(tmp_path), "--check"]) == 1
        assert (tmp_path / "record-kinds.yaml").is_file()
        assert cli.main([str(tmp_path)]) == 0
        assert not (tmp_path / "record-kinds.yaml").exists() and (tmp_path / "document-kinds.yaml").is_file()
        assert (tmp_path / "README.md").read_text(encoding="utf-8") == "Kinds: `document-kinds.yaml`.\n"
        assert cli.main([str(tmp_path), "--check"]) == 0


class TestMonthFolderHome:
    def test_engine_document_places_a_decision_in_its_year_and_month(self) -> None:
        home = kernel_kinds()["decision"].homes[-1]
        assert home_path(home, SLUG, datetime.date(2026, 11, 25)) == NEW

    def test_a_decision_in_month_folders_is_located_with_its_folders(self) -> None:
        located = kernel_kinds().locate(PurePosixPath(NEW))
        assert located is not None and located.kind.name == "decision" and located.folder_month == (2026, 11)

    def test_a_decision_left_outside_its_folders_is_named_as_such(self) -> None:
        kinds = kernel_kinds()
        assert kinds.locate(PurePosixPath(OLD)) is None
        outside = kinds.left_outside_month_folders(PurePosixPath(OLD))
        assert outside is not None and outside.name == "decision"
        assert kinds.left_outside_month_folders(PurePosixPath("backlog/an-item.md")) is None
