"""A reshape of another open Change's record: what the migration chain writes, with citations of what the commit renames
rewritten to their new names (guideline:changes-and-commits § Which Change a Commit Belongs To)."""

import pytest

from convergence_engine_kernel.change_trailers.record_reshaping import CommitRenames, commit_renames, is_migration_reshape
from convergence_engine_kernel.migrations.steps import migrated

UUID = "0f1e2d3c-4b5a-4697-8877-665544332211"
OTHER_UUID = "1a2b3c4d-5e6f-4a1b-8c2d-3e4f5a6b7c8d"
CHANGE_PATH = "changes/2026/01/01/second.md"


def guideline(uuid: str, slug: str, body: str) -> str:
    return f'---\nguideline_uuid: {uuid}\nguideline_slug: {slug}\ntitle: "{slug}"\n---\n\n# {slug}\n\n{body}\n'


def change(body: str) -> str:
    """A Change record in an older shape, which the migration chain rewrites."""
    header = '---\nchange_uuid: 01a2cc6e-d64b-75e9-ae14-1a1324e43aef\nchange_slug: second\ntitle: "second"\nscope: repository\n---\n'
    return f"{header}\n# second\n{body}"


RENAMES = CommitRenames({"old-name": "new-name"}, {"Old heading": "New heading"})


class TestCommitRenames:
    def test_a_document_moved_to_a_new_slug_with_its_uuid_is_renamed(self) -> None:
        renames = commit_renames(
            {"guidelines/old-name.md": guideline(UUID, "old-name", "text")},
            {"guidelines/new-name.md": guideline(UUID, "new-name", "text")},
        )
        assert renames.slugs == {"old-name": "new-name"}

    def test_a_document_removed_and_another_added_under_another_uuid_is_no_rename(self) -> None:
        renames = commit_renames(
            {"guidelines/old-name.md": guideline(UUID, "old-name", "text")},
            {"guidelines/new-name.md": guideline(OTHER_UUID, "new-name", "text")},
        )
        assert renames.slugs == {}

    def test_a_document_moved_keeping_its_slug_is_no_rename(self) -> None:
        renames = commit_renames(
            {"decisions/2026/01/old-name.md": guideline(UUID, "old-name", "text")},
            {"decisions/2026/02/old-name.md": guideline(UUID, "old-name", "text")},
        )
        assert renames.slugs == {}

    def test_a_heading_replaced_in_a_changed_document_is_renamed(self) -> None:
        renames = commit_renames(
            {"guidelines/g.md": guideline(UUID, "g", "## Kept\n\n## Old heading\n\ntext")},
            {"guidelines/g.md": guideline(UUID, "g", "## Kept\n\n## New heading\n\ntext")},
        )
        assert renames.headings == {"Old heading": "New heading"}

    def test_a_heading_replaced_in_a_moved_document_is_renamed(self) -> None:
        renames = commit_renames(
            {"guidelines/old-name.md": guideline(UUID, "old-name", "## Old heading")},
            {"guidelines/new-name.md": guideline(UUID, "new-name", "## New heading")},
        )
        assert renames.headings == {"Old heading": "New heading", "old-name": "new-name"}

    def test_a_heading_added_or_removed_is_no_rename(self) -> None:
        renames = commit_renames(
            {"guidelines/g.md": guideline(UUID, "g", "## Kept")},
            {"guidelines/g.md": guideline(UUID, "g", "## Kept\n\n## Added")},
        )
        assert renames.headings == {}


class TestIsMigrationReshape:
    def test_what_the_chain_writes_is_a_reshape(self) -> None:
        before = change("\nText.\n")
        assert is_migration_reshape(CHANGE_PATH, before, migrated(CHANGE_PATH, before))

    def test_an_unchanged_record_is_no_reshape(self) -> None:
        before = change("\nText.\n")
        assert not is_migration_reshape(CHANGE_PATH, before, before, RENAMES)

    @pytest.mark.parametrize(
        ("cited_before", "cited_after"),
        [
            ("See `guideline:old-name`.", "See `guideline:new-name`."),
            ("See § Old heading, rule 2.", "See § New heading, rule 2."),
            ("See `guideline:old-name` § Old heading and § Kept.", "See `guideline:new-name` § New heading and § Kept."),
            ('section: "Old heading"', 'section: "New heading"'),
            ("See `guideline:old-name`, kept as `guideline:old-name`.", "See `guideline:new-name`, kept as `guideline:old-name`."),
        ],
    )
    def test_citations_rewritten_to_the_commits_renames_are_a_reshape(self, cited_before: str, cited_after: str) -> None:
        before = change(f"\n{cited_before}\n")
        after = migrated(CHANGE_PATH, before).replace(cited_before, cited_after)
        assert is_migration_reshape(CHANGE_PATH, before, after, RENAMES)

    @pytest.mark.parametrize(
        ("cited_before", "cited_after"),
        [
            ("See `guideline:old-name`.", "See `guideline:other-name`."),
            ("See `guideline:old-name`.", "See `backlog:new-name`."),
            ("See `guideline:new-name`.", "See `guideline:old-name`."),
            ("See § Old heading.", "See § Other heading."),
            ("See Old heading.", "See New heading."),
            ("See `guideline:old-name`.", "See `guideline:new-name` now."),
            ("See `guideline:old-name-two`.", "See `guideline:new-name-two`."),
        ],
        ids=["unrenamed-slug", "other-kind", "backwards", "unrenamed-heading", "heading-not-cited", "other-words", "longer-slug"],
    )
    def test_any_other_rewrite_is_no_reshape(self, cited_before: str, cited_after: str) -> None:
        before = change(f"\n{cited_before}\n")
        after = migrated(CHANGE_PATH, before).replace(cited_before, cited_after)
        assert not is_migration_reshape(CHANGE_PATH, before, after, RENAMES)

    def test_a_rewritten_citation_without_the_commits_renames_is_no_reshape(self) -> None:
        before = change("\nSee `guideline:old-name`.\n")
        after = migrated(CHANGE_PATH, before).replace("old-name", "new-name")
        assert not is_migration_reshape(CHANGE_PATH, before, after)
        assert not is_migration_reshape(CHANGE_PATH, before, after, CommitRenames())
