"""Whether a change is backlog-only: the predicate, and the range form the review battery and the checks read."""

from pathlib import Path

import pytest

from convergence_engine_kernel.backlog_only import is_backlog_item_path, is_backlog_only, range_is_backlog_only
from tests.change_trailers_repository import DOCUMENT_UUID, OTHER_DOCUMENT_UUID, TrailerRepository, change_uuid, document_text

GAP = "backlog/a-gap.md"
CHANGE = "changes/2026/12/15/log-a-gap.md"


def change_text(*covered: str) -> str:
    entries = ", ".join(f"{{document_uuid: {document}, effect: added}}" for document in covered)
    return f"---\nchange_uuid: {change_uuid(1)}\ncovers_documents: [{entries}]\n---\n\n# Log a gap\n"


TEXTS = {GAP: document_text(DOCUMENT_UUID, "a-gap", "x"), "guidelines/g.md": document_text(OTHER_DOCUMENT_UUID, "g", "y")}


class TestThePredicate:
    @pytest.mark.parametrize(
        ("path", "is_item"),
        [(GAP, True), ("backlog/README.md", False), ("backlog/nested/a.md", False), ("backlog/A-Gap.md", False), ("decisions/a.md", False)],
    )
    def test_a_backlog_item_is_a_file_at_its_home(self, path: str, is_item: bool) -> None:
        assert is_backlog_item_path(path) is is_item

    @pytest.mark.parametrize(
        ("paths", "change", "backlog_only"),
        [
            ({GAP}, None, True),
            ({GAP, "guard-log/run.yaml"}, None, True),
            ({GAP, CHANGE}, (DOCUMENT_UUID,), True),
            ({GAP, CHANGE}, (DOCUMENT_UUID, OTHER_DOCUMENT_UUID), False),
            ({GAP, CHANGE}, (), False),
            ({GAP, "guidelines/g.md"}, None, False),
            ({"backlog/README.md"}, None, False),
            ({"guard-log/run.yaml"}, None, False),
            ({CHANGE}, (DOCUMENT_UUID,), False),
            (set(), None, False),
        ],
    )
    def test_only_backlog_items_and_a_change_covering_only_them_are_backlog_only(
        self, paths: set[str], change: tuple[str, ...] | None, backlog_only: bool
    ) -> None:
        found = {**TEXTS, **({CHANGE: change_text(*change)} if change is not None else {})}
        assert is_backlog_only(paths, found.get) is backlog_only

    def test_a_change_covering_a_backlog_item_the_range_does_not_change_is_not_backlog_only(self) -> None:
        found = {**TEXTS, CHANGE: change_text(OTHER_DOCUMENT_UUID)}
        assert is_backlog_only({GAP, CHANGE}, found.get) is False

    def test_several_changes_each_covering_only_backlog_items_are_backlog_only(self) -> None:
        other_gap, other_change = "backlog/another-gap.md", "changes/2026/12/15/log-another-gap.md"
        found = {
            **TEXTS,
            other_gap: document_text(OTHER_DOCUMENT_UUID, "another-gap", "z"),
            CHANGE: change_text(DOCUMENT_UUID),
            other_change: change_text(OTHER_DOCUMENT_UUID),
        }
        assert is_backlog_only({GAP, other_gap, CHANGE, other_change}, found.get) is True

    def test_one_change_covering_another_document_among_several_makes_the_range_not_backlog_only(self) -> None:
        other_change = "changes/2026/12/15/change-a-guideline.md"
        found = {**TEXTS, CHANGE: change_text(DOCUMENT_UUID), other_change: change_text(OTHER_DOCUMENT_UUID)}
        assert is_backlog_only({GAP, "guidelines/g.md", CHANGE, other_change}, found.get) is False


class TestTheRange:
    def _repository(self, tmp_path: Path) -> TrailerRepository:
        repository = TrailerRepository(tmp_path, {"changes_required": True}, hook=False)
        repository.write(GAP, document_text(DOCUMENT_UUID, "a-gap", "x"))
        repository.commit("start")
        repository.git("checkout", "-q", "-b", "work")
        return repository

    def test_a_range_of_backlog_items_and_their_own_change_is_backlog_only(self, tmp_path: Path) -> None:
        repository = self._repository(tmp_path)
        repository.write(GAP, document_text(DOCUMENT_UUID, "a-gap", "changed"))
        repository.write_change(1, "edit-a-gap", covers=((DOCUMENT_UUID, "altered"),))
        repository.commit("edit a gap")
        assert range_is_backlog_only(tmp_path, "main", "HEAD") is True

    def test_a_deleted_backlog_item_is_read_where_it_stood(self, tmp_path: Path) -> None:
        repository = self._repository(tmp_path)
        repository.git("rm", "-q", GAP)
        repository.write_change(1, "retire-a-gap", covers=((DOCUMENT_UUID, "retired"),))
        repository.commit("retire a gap")
        assert range_is_backlog_only(tmp_path, "main", "HEAD") is True

    def test_a_range_that_changes_anything_else_is_not(self, tmp_path: Path) -> None:
        repository = self._repository(tmp_path)
        repository.write(GAP, document_text(DOCUMENT_UUID, "a-gap", "changed"))
        repository.commit("edit a gap")
        assert range_is_backlog_only(tmp_path, "main", "HEAD") is True
        repository.write("src/a.py", "a\n")
        repository.commit("code")
        assert range_is_backlog_only(tmp_path, "main", "HEAD") is False
