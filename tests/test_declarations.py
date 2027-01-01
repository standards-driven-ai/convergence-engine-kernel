"""Document kinds as data: the kernel's declaration loads, and every header-rule breach in a declaration is found."""

import copy
from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.declarations import check_declaration
from convergence_engine_kernel.document_kinds import (
    DECLARATION_FILE,
    kernel_declared_kind,
    kinds_from_declaration,
    parse_kind,
    read_declaration,
)
from convergence_engine_kernel.errors import KernelDataMissing, MalformedDocument
from tests.conftest import check_ids, lint

KERNEL_ROOT = Path(__file__).resolve().parents[1]


def kernel_raw() -> Any:
    return read_declaration((KERNEL_ROOT / DECLARATION_FILE).read_text(encoding="utf-8"), DECLARATION_FILE)


def a_kind(**changes: Any) -> dict[str, Any]:
    kind: dict[str, Any] = {
        "name": "ruling",
        "cited_as": "ruling",
        "document_schema_version": 1,
        "identity_class": "standing",
        "shape": "sealed",
        "is_record": True,
        "record_reason": "A ruling is the account of one ruling, written when it was given.",
        "storage": "markdown",
        "repository": "workspace",
        "homes": ["rulings/{slug}.md"],
        "slug_form": "dated-words",
        "slug_date_field": "ruled_on",
        "fields": {
            "ruling_uuid": {"type": "uuid", "required": True},
            "ruling_slug": {"type": "slug", "required": True},
            "title": {"type": "text", "required": True},
            "ruled_on": {"type": "date", "required": True},
            "concerns": {"type": "vocabulary_list", "vocabulary": "concerns"},
        },
        "sections": ["Ruling"],
        "signed_by": "ratify-ruling",
        "template": "templates/ruling.template.md",
        "governed_by": ["decision:2026-12-08-rulings-are-a-kind", "guideline:rulings"],
    }
    kind.update(changes)
    return kind


RULING_TEMPLATE = """---
ruling_uuid: $ruling_uuid
ruling_slug: $ruling_slug
title: $title_yaml
document_schema_version: 1
ruled_on: $ruled_on
# concerns: [<…>]
---

# $title

## Ruling

{The ruling.}
"""


def problems(*kinds: dict[str, Any], existing: list[dict[str, Any]] | None = None) -> list[str]:
    return [problem.check_id for problem in check_declaration({"kinds": list(kinds)}, existing or [])]


def with_field(name: str, spec: Any) -> dict[str, Any]:
    kind = a_kind()
    kind["fields"] = {**kind["fields"], name: spec}
    return kind


def an_event(**changes: Any) -> dict[str, Any]:
    event: dict[str, Any] = {
        "name": "sync_run",
        "cited_as": "sync-run",
        "document_schema_version": 1,
        "identity_class": "time-ordered",
        "shape": "event",
        "is_record": True,
        "record_reason": "A sync run is the account of one run, written as it ran.",
        "storage": "yaml",
        "repository": "engine",
        "homes": ["sync-runs/{YYYY-MM-DD}-{HHMM}-{sync-run-uuid}.yaml"],
        "fields": {
            "sync_run_uuid": {"type": "uuid", "required": True},
            "synced": {"type": "structure", "required": True, "defined_in": "docs.md", "checked_by": "SYNC_RUN"},
        },
        "sections": [],
        "signed_by": None,
    }
    event.update(changes)
    return event


class TestKernelDeclaration:
    def test_the_kernel_declaration_passes_its_own_checks(self) -> None:
        assert check_declaration(kernel_raw()) == []

    def test_every_kernel_kind_states_its_side_and_the_records_are_the_eleven_account_kinds(self) -> None:
        kinds = kernel_raw()["kinds"]
        assert all(isinstance(kind["is_record"], bool) and kind["record_reason"] for kind in kinds)
        assert {kind["name"] for kind in kinds if kind["is_record"]} == {
            "decision",
            "change",
            "assumption",
            "objection",
            "waiver",
            "ask",
            "source",
            "attestation",
            "grant",
            "procedure_run",
            "run_log",
        }

    def test_it_declares_the_kernel_kinds_in_order(self) -> None:
        kinds = kinds_from_declaration(kernel_raw(), DECLARATION_FILE)
        assert kinds.names == (
            "registry",
            "decision",
            "change",
            "assumption",
            "objection",
            "waiver",
            "ask",
            "attestation",
            "backlog_item",
            "guardrail",
            "agent_definition",
            "guideline",
            "pattern",
            "checklist",
            "principle",
            "tension",
            "consideration",
            "fact",
            "source",
            "member",
            "grant",
        )
        assert kinds["backlog_item"].cited_as == "backlog"
        assert kinds["decision"].is_sealed and kinds["decision"].signed_by == "ratify-decision"
        assert kinds.by_cited_as("backlog") is kinds["backlog_item"] and kinds.by_cited_as("ruling") is None
        with pytest.raises(KeyError):
            kinds["ruling"]

    def test_the_yaml_kinds_are_declared_but_not_read_as_documents(self) -> None:
        names = [kind["name"] for kind in kernel_raw()["kinds"]]
        assert names[-3:] == ["procedure", "procedure_run", "run_log"]
        assert "procedure_run" not in kinds_from_declaration(kernel_raw(), DECLARATION_FILE).names

    def test_a_yaml_kind_is_read_from_the_declaration_for_its_own_check(self) -> None:
        run = kernel_declared_kind("procedure_run")
        assert run.allowed_fields == ("procedure_run_uuid", "procedure_slug", "started_at", "started_in_session_id", "recorded_steps")
        assert kernel_declared_kind("run_log").required_fields[-2:] == ("lint", "guardrails")
        with pytest.raises(KernelDataMissing, match="no kind `ruling`"):
            kernel_declared_kind("ruling")

    def test_an_event_starts_with_its_uuid_and_needs_no_slug_in_its_home(self) -> None:
        assert problems(an_event()) == []

    @pytest.mark.parametrize(
        "event",
        [
            an_event(identity_class="standing"),
            an_event(
                fields={
                    "synced": {"type": "structure", "required": True, "defined_in": "docs.md", "checked_by": "SYNC_RUN"},
                    "sync_run_uuid": {"type": "uuid", "required": True},
                }
            ),
            an_event(shape="living"),
        ],
    )
    def test_each_breach_of_the_event_rules_is_found(self, event: dict[str, Any]) -> None:
        assert "EXTENSION_DECLARATION" in problems(event)

    def test_a_declared_engine_kind_is_read(self) -> None:
        kinds = kinds_from_declaration({"kinds": [a_kind()]}, "x")
        assert kinds["ruling"].slug_date_field == "ruled_on"

    def test_a_dated_slug_may_take_its_date_from_a_time_field(self) -> None:
        kind = a_kind(slug_date_field="ruled_at")
        kind["fields"] = {**{k: v for k, v in kind["fields"].items() if k != "ruled_on"}, "ruled_at": {"type": "time", "required": True}}
        assert problems(kind) == []
        kind["fields"]["ruled_at"] = {"type": "text", "required": True}
        assert "EXTENSION_DECLARATION" in problems(kind)

    def test_kinds_lint_does_not_read_yet_are_left_out(self) -> None:
        manifest = a_kind(
            name="manifest", cited_as="manifest", identity_class="singleton", shape="living", storage="yaml", homes=["m.yaml"]
        )
        manifest["fields"] = {"version": {"type": "text"}}
        manifest["signed_by"] = None
        manifest.pop("slug_form")
        manifest.pop("slug_date_field")
        assert kinds_from_declaration({"kinds": [a_kind(), manifest]}, "x").names == ("ruling",)

    def test_a_broken_declaration_is_refused_naming_each_problem(self) -> None:
        with pytest.raises(MalformedDocument, match=r"EXTENSION_DECLARATION.*DATE_FIELD_SUFFIX"):
            kinds_from_declaration({"kinds": [a_kind(shape="frozen"), with_field("ruled_at", {"type": "date"})]}, "x")

    def test_unparseable_yaml_is_refused(self) -> None:
        with pytest.raises(MalformedDocument, match="does not parse"):
            read_declaration("kinds: [unclosed", DECLARATION_FILE)


class TestCheckDeclaration:
    def test_a_valid_engine_kind_beside_the_kernel_kinds_passes(self) -> None:
        assert problems(a_kind(), existing=kernel_raw()["kinds"]) == []

    @pytest.mark.parametrize(
        "raw",
        [None, {"kinds": []}, {"declaration_version": 1, "kinds": [a_kind()]}, {"kinds": [a_kind()], "extra": 1}],
    )
    def test_a_malformed_document_is_refused(self, raw: Any) -> None:
        assert [problem.check_id for problem in check_declaration(raw)] == ["EXTENSION_DECLARATION"]

    def test_a_key_the_reader_does_not_know_is_refused_naming_the_migrate_command(self) -> None:
        [problem] = check_declaration({"declaration_version": 1, "kinds": [a_kind()]})
        assert "uv run --frozen engine-migrate" in problem.message

    @pytest.mark.parametrize(
        "kind",
        [
            "not a mapping",
            a_kind(colour="blue"),
            {key: value for key, value in a_kind().items() if key != "homes"},
            a_kind(name="Ruling"),
            a_kind(cited_as="Ruling Record"),
            a_kind(identity_class="eternal"),
            a_kind(shape="frozen"),
            a_kind(storage="xml"),
            a_kind(repository="cloud"),
            a_kind(homes=[]),
            a_kind(homes=["rulings/ruling.md"]),
            a_kind(slug_form="numbered"),
            a_kind(slug_date_field="title"),
            a_kind(fields={}),
            a_kind(required_one_of=[["missing_field"]]),
            a_kind(sections="Ruling"),
            a_kind(section_markers={"Missing": "x"}),
            a_kind(signed_by="Ratify Ruling"),
            a_kind(shape="living"),
            a_kind(identity_class="slug-only"),
            with_field("bad-name", {"type": "text"}),
            with_field("note", {"type": "prose"}),
            with_field("note", "text"),
            with_field("note", {"type": "text", "required": "yes"}),
            with_field("status", {"type": "vocabulary"}),
            with_field("note", {"type": "text", "vocabulary": "concerns"}),
            with_field("member_uuid", {"type": "text"}),
        ],
    )
    def test_each_breach_of_the_header_rules_is_found(self, kind: Any) -> None:
        assert "EXTENSION_DECLARATION" in problems(kind)

    def test_the_header_order_is_checked(self) -> None:
        kind = a_kind()
        kind["fields"] = {"title": kind["fields"]["title"], **{k: v for k, v in kind["fields"].items() if k != "title"}}
        assert problems(kind) == ["EXTENSION_DECLARATION"]

    def test_the_identity_fields_keep_their_types(self) -> None:
        kind = a_kind()
        kind["fields"] = {**kind["fields"], "ruling_slug": {"type": "text", "required": True}}
        assert set(problems(kind)) == {"EXTENSION_DECLARATION"}

    @pytest.mark.parametrize("name, spec", [("ruled_at", {"type": "date"}), ("expires", {"type": "date"}), ("starts_at", {"type": "text"})])
    def test_date_and_time_suffixes_are_checked(self, name: str, spec: dict[str, Any]) -> None:
        assert set(problems(with_field(name, spec))) == {"DATE_FIELD_SUFFIX"}

    def test_a_time_field_ends_in_at(self) -> None:
        assert problems(with_field("ran_at", {"type": "time"})) == []

    @pytest.mark.parametrize("field_type", ["path", "commit", "sha256", "fingerprint", "lint_check"])
    def test_each_value_checked_type_may_be_declared(self, field_type: str) -> None:
        assert problems(with_field("checked_value", {"type": field_type})) == []

    def test_a_field_keeps_one_type_everywhere(self) -> None:
        assert problems(with_field("title", {"type": "text", "required": True}), existing=kernel_raw()["kinds"]) == []
        colliding = a_kind()
        colliding["fields"] = {**colliding["fields"], "concerns": {"type": "vocabulary_list", "vocabulary": "topics"}}
        assert problems(colliding, existing=kernel_raw()["kinds"]) == ["FIELD_COLLISION"]
        assert problems(with_field("scope", {"type": "text"}), existing=kernel_raw()["kinds"]) == ["FIELD_COLLISION"]

    def test_supersedes_limited_to_its_own_kind_is_accepted_beside_the_kernel_kinds(self) -> None:
        own = {"type": "references", "reference_kinds": ["ruling"]}
        assert problems(with_field("supersedes", own), existing=kernel_raw()["kinds"]) == []

    @pytest.mark.parametrize(
        "spec",
        [
            {"type": "references"},
            {"type": "references", "reference_kinds": ["decision"]},
            {"type": "references", "reference_kinds": ["ruling", "decision"]},
            {"type": "text"},
        ],
        ids=["unlimited", "another-kind", "its-own-and-another", "not-a-reference"],
    )
    def test_supersedes_naming_anything_but_its_own_kind_is_refused(self, spec: dict[str, Any]) -> None:
        assert problems(with_field("supersedes", spec)) == ["EXTENSION_DECLARATION"]

    def test_every_kernel_kind_that_declares_supersedes_names_only_itself(self) -> None:
        declaring = {kind["name"]: kind["fields"]["supersedes"] for kind in kernel_raw()["kinds"] if "supersedes" in kind["fields"]}
        assert declaring
        assert all(spec.get("reference_kinds") == [name] for name, spec in declaring.items())

    def test_a_purpose_sentence_is_accepted_and_read(self) -> None:
        purpose = "A ruling a member gave on one subject."
        assert problems(a_kind(purpose=purpose)) == []
        assert parse_kind(a_kind(purpose=purpose)).purpose == purpose
        assert parse_kind(a_kind()).purpose is None

    @pytest.mark.parametrize("purpose", ["", "   ", "One line.\nAnother line.", 3, ["a list"]])
    def test_a_purpose_that_is_not_one_sentence_is_refused(self, purpose: Any) -> None:
        assert problems(a_kind(purpose=purpose)) == ["EXTENSION_DECLARATION"]

    def test_a_kind_is_declared_once(self) -> None:
        assert problems(a_kind(), a_kind()) == ["EXTENSION_DECLARATION", "EXTENSION_DECLARATION"]
        assert problems(a_kind(name="decision", cited_as="decision"), existing=kernel_raw()["kinds"]) != []


class TestRecordSide:
    """decision:2026-12-31-every-governed-file-is-a-document-and-a-record-is-an-account-written-at-the-time: every kind
    states its side, a choice its declaration makes; a sealed or event kind is always a record."""

    REASON = "A ruling is the account of one ruling, written when it was given."

    def test_a_side_and_its_reason_are_read(self) -> None:
        kind = parse_kind(a_kind())
        assert (kind.is_record, kind.record_reason) == (True, self.REASON)

    def test_a_living_kind_may_be_on_either_side(self) -> None:
        living = a_kind(shape="living")
        for is_record in (False, True):
            assert problems({**living, "is_record": is_record}) == problems({**living, "is_record": False})

    @pytest.mark.parametrize("missing", ["is_record", "record_reason"])
    def test_a_kind_without_either_is_refused(self, missing: str) -> None:
        kind = a_kind()
        del kind[missing]
        assert problems(kind) == ["EXTENSION_DECLARATION"]

    @pytest.mark.parametrize(
        "changes", [{"is_record": "yes"}, {"record_reason": "  "}, {"record_reason": 3}, {"record_reason": "One.\nTwo."}]
    )
    def test_a_wrong_type_or_more_than_one_sentence_is_refused(self, changes: dict[str, Any]) -> None:
        assert problems(a_kind(**changes)) == ["EXTENSION_DECLARATION"]

    @pytest.mark.parametrize("kind", [a_kind(), an_event()])
    def test_a_sealed_or_event_kind_that_is_not_a_record_is_refused(self, kind: dict[str, Any]) -> None:
        assert problems({**kind, "is_record": False}) == [*problems(kind), "EXTENSION_DECLARATION"]


class TestDeclarationInARepository:
    def test_an_engine_declaration_is_checked_against_the_kernel_kinds(self, engine_repository: Path) -> None:
        (engine_repository / DECLARATION_FILE).write_text("kinds:\n  - name: decision\n    document_schema_version: 1\n")
        # It states no side either, which only its author can answer, so engine-migrate is owed too.
        assert check_ids(lint(engine_repository)) == ["EXTENSION_DECLARATION", "SHAPE_CURRENT"]

    def test_an_unparseable_declaration_is_reported(self, engine_repository: Path) -> None:
        (engine_repository / DECLARATION_FILE).write_text("kinds: [unclosed\n")
        assert check_ids(lint(engine_repository)) == ["EXTENSION_DECLARATION"]

    def test_a_valid_engine_declaration_is_clean(self, engine_repository: Path) -> None:
        raw = {"kinds": [copy.deepcopy(a_kind())]}
        (engine_repository / DECLARATION_FILE).write_text(yaml.safe_dump(raw, sort_keys=False))
        (engine_repository / "templates").mkdir(exist_ok=True)
        (engine_repository / "templates" / "ruling.template.md").write_text(RULING_TEMPLATE)
        assert lint(engine_repository) == []

    def test_an_engine_kind_whose_template_is_missing_or_stale_is_reported(self, engine_repository: Path) -> None:
        (engine_repository / DECLARATION_FILE).write_text(yaml.safe_dump({"kinds": [a_kind()]}, sort_keys=False))
        missing = [finding for finding in lint(engine_repository) if finding.check_id == "KIND_TEMPLATE"]
        assert len(missing) == 1 and "does not exist" in missing[0].message
        (engine_repository / "templates").mkdir(exist_ok=True)
        (engine_repository / "templates" / "ruling.template.md").write_text(RULING_TEMPLATE.replace("## Ruling", "## Verdict"))
        stale = [finding for finding in lint(engine_repository) if finding.check_id == "KIND_TEMPLATE"]
        assert len(stale) == 1 and "headings" in stale[0].message


class TestAFieldNamingAMemberAsActor:
    """`attested_by_named_member: true` marks a field whose member counts only under that member's signed statement
    (decision:2026-12-28-a-member-named-as-actor-counts-only-under-their-signed-statement)."""

    @pytest.mark.parametrize(
        ("name", "spec"),
        [
            ("supplied_by_member_uuid", {"type": "uuid", "attested_by_named_member": True}),
            ("made_by", {"type": "structure", "defined_in": "docs.md", "checked_by": "MADE_BY", "attested_by_named_member": True}),
        ],
    )
    def test_a_member_uuid_field_or_a_structure_may_declare_it(self, name: str, spec: dict[str, Any]) -> None:
        kind = with_field(name, spec)
        assert problems(kind) == []
        assert [field.name for field in parse_kind(kind).attested_fields] == [name]

    @pytest.mark.parametrize(
        ("name", "spec"),
        [
            ("owner_uuid", {"type": "uuid", "attested_by_named_member": True}),
            ("supplier", {"type": "text", "attested_by_named_member": True}),
            ("supplied_by_member_uuid", {"type": "uuid", "attested_by_named_member": False}),
            ("supplied_by_member_uuid", {"type": "uuid", "attested_by_named_member": "yes"}),
        ],
    )
    def test_any_other_field_or_value_is_refused(self, name: str, spec: dict[str, Any]) -> None:
        assert problems(with_field(name, spec)) == ["EXTENSION_DECLARATION"]

    def test_a_field_that_does_not_declare_it_is_not_attested(self) -> None:
        assert parse_kind(with_field("supplied_by_member_uuid", {"type": "uuid"})).attested_fields == ()

    def test_the_kernel_declares_it_on_every_written_by(self) -> None:
        kinds = kinds_from_declaration(kernel_raw(), DECLARATION_FILE)
        attested = {(kind.name, field.name) for kind in kinds.kinds for field in kind.attested_fields}
        assert {(name, "written_by") for name in ("change", "assumption", "objection", "backlog_item")} <= attested
        assert ("assumption", "answer_owned_by_member_uuid") not in attested
