"""Each document kind states its schema version, each document the version it was written to; lint reports a document that
states none, states one its kind never had, or is behind its kind, and engine-migrate stamps documents written before
versions existed at 1 (decision:2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations)."""

from pathlib import Path

import pytest

from convergence_engine_kernel.declarations import check_declaration, template_problems
from convergence_engine_kernel.document_kinds import kernel_declared_kinds, kernel_kinds
from convergence_engine_kernel.migrations import cli as migrate_cli
from convergence_engine_kernel.migrations.steps import RECORDS_WITH_RECORD_SCHEMA_VERSION, STEPS, pending_steps
from tests.test_engine_kinds import declare, findings, govern, posture_kind, template_for, write_posture


@pytest.fixture
def engine_with_postures(engine_repository: Path) -> Path:
    declare(engine_repository, posture_kind(document_schema_version=2))
    govern(engine_repository, "postures")
    write_posture(engine_repository, version_line="document_schema_version: 2\n")
    return engine_repository


def schema_findings(root: Path) -> list[tuple[str, str]]:
    return [(finding.check_id, finding.message) for finding in findings(root) if finding.check_id.startswith("DOCUMENT_SCHEMA")]


def test_every_kernel_kind_states_a_schema_version() -> None:
    # governed_by on a standard (2), then the typed cites_ fields in place of related_records (one more); then
    # written_by on an objection and a backlog item (one more; on an Assumption and a Change it joins the typed fields' rise)
    typed = "assumption change checklist consideration decision fact grant guardrail member principle tension waiver"
    raised = {"guideline": 3, "pattern": 3, "backlog_item": 3, "objection": 3, **dict.fromkeys(typed.split(), 2)}
    raised["waiver"] = 3  # then a waiver names what it waives in typed fields
    # then scope becomes a mapping: one more on each kind with scope but a Change and an Assumption, and a grant's keys
    for kind in ("backlog_item", "checklist", "decision", "fact", "objection", "pattern", "principle", "tension", "waiver", "grant"):
        raised[kind] += 1
    # then written_by is required on an objection and a backlog item, with harness, effort and the third form
    raised["objection"] += 1
    raised["backlog_item"] += 1
    # then the document keys and written_by: one more on every kind but a procedure run and a run log, and a Change and an
    # Assumption, which the same unreleased kernel raises to 2 already
    # A source, declared after these rises, starts at 1
    for name in {kind["name"] for kind in kernel_declared_kinds()} - {"assumption", "change", "procedure_run", "run_log", "source"}:
        raised[name] = raised.get(name, 1) + 1
    # then a fact's cited_sources admits only sources
    raised["fact"] += 1
    # then a source names no document it bears on
    raised["source"] = raised.get("source", 1) + 1
    # then a source carries its repository marking
    raised["source"] += 1
    # then a source's field for where its information came from is named obtained_from
    raised["source"] += 1
    assert all(kind["document_schema_version"] == raised.get(kind["name"], 1) for kind in kernel_declared_kinds())
    kinds = kernel_kinds().kinds
    assert {kind.name: kind.document_schema_version for kind in kinds if kind.document_schema_version != 1} == {
        name: version for name, version in raised.items() if name in {kind.name for kind in kinds}
    }


def test_a_document_at_its_kinds_version_passes(engine_with_postures: Path) -> None:
    assert findings(engine_with_postures) == []


def test_a_document_that_states_no_version_is_reported(engine_with_postures: Path) -> None:
    write_posture(engine_with_postures, version_line="")
    ((check_id, message),) = schema_findings(engine_with_postures)
    assert check_id == "DOCUMENT_SCHEMA_VERSION" and "engine-migrate" in message


@pytest.mark.parametrize("stated", ["3", "0", "two", "true"])
def test_a_version_the_kind_never_had_is_reported(engine_with_postures: Path, stated: str) -> None:
    write_posture(engine_with_postures, version_line=f"document_schema_version: {stated}\n")
    assert [check_id for check_id, _ in schema_findings(engine_with_postures)] == ["DOCUMENT_SCHEMA_VERSION"]


def test_a_document_behind_its_kind_points_to_the_migration(engine_with_postures: Path) -> None:
    write_posture(engine_with_postures, version_line="document_schema_version: 1\n")
    ((check_id, message),) = schema_findings(engine_with_postures)
    assert check_id == "DOCUMENT_SCHEMA_BEHIND" and "version 1" in message and "at 2" in message and "engine-migrate" in message


def test_a_kind_without_a_schema_version_is_refused_naming_the_migration() -> None:
    kind = posture_kind()
    del kind["document_schema_version"]
    (problem,) = check_declaration({"kinds": [kind]})
    assert "document_schema_version" in problem.message and "engine-migrate" in problem.message


@pytest.mark.parametrize("version", [0, -1, "1", True, 1.5])
def test_a_kind_version_is_a_whole_number_from_one(version: object) -> None:
    messages = [problem.message for problem in check_declaration({"kinds": [posture_kind(document_schema_version=version)]})]
    assert any("document_schema_version is a whole number" in message for message in messages)


def test_a_template_states_its_kinds_version() -> None:
    kind = posture_kind(document_schema_version=2)
    assert template_problems(kind, template_for(kind)) == []
    stale = template_for(kind).replace("document_schema_version: 2", "document_schema_version: 1")
    assert any("document_schema_version: 2" in problem for problem in template_problems(kind, stale))
    missing = template_for(kind).replace("document_schema_version: 2\n", "")
    assert any("document_schema_version: 2" in problem for problem in template_problems(kind, missing))


def test_engine_migrate_stamps_a_document_written_before_versions(engine_with_postures: Path) -> None:
    write_posture(engine_with_postures, version_line="")
    assert migrate_cli.main([str(engine_with_postures), "--check"]) == 1
    assert migrate_cli.main([str(engine_with_postures)]) == 0
    # Stamped at version 1, then raised to the version its kind states now.
    assert "document_schema_version: 2\n" in (engine_with_postures / "postures" / "careful.md").read_text()
    assert migrate_cli.main([str(engine_with_postures), "--check"]) == 0


@pytest.mark.parametrize(
    "text",
    [
        "---\nposture_uuid: x\nposture_slug: careful\ntitle: Careful\ndocument_schema_version: 2\n---\n",  # already states one
        "---\nname: reviewer\ndescription: an agent definition, not a document\n---\n",  # no identity first
        "---\nposture_uuid: x\nstanding: active\n---\n",  # no title
        "# Notes\n\ntitle: not front matter\n",
    ],
)
def test_the_stamp_leaves_alone_what_is_not_an_unversioned_document(text: str) -> None:
    (stamp,) = (step for step in STEPS if step.step_slug == RECORDS_WITH_RECORD_SCHEMA_VERSION.step_slug)
    assert not stamp.in_old_shape(text)
    assert pending_steps("postures/careful.md", text) == []


def test_a_version_is_raised_only_by_migrating_that_document(engine_with_postures: Path) -> None:
    """A release that raises a kind's version leaves its documents as written; each warns until it is migrated."""
    declare(engine_with_postures, posture_kind(document_schema_version=3))
    before = (engine_with_postures / "postures" / "careful.md").read_text()
    assert [check_id for check_id, _ in schema_findings(engine_with_postures)] == ["DOCUMENT_SCHEMA_BEHIND"]
    assert (engine_with_postures / "postures" / "careful.md").read_text() == before
