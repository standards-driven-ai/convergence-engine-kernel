"""A document's scope: its shape, where it may point, a Change's agreement with what it covers, and what `engine-document new` writes."""

import datetime
from collections.abc import Callable
from pathlib import Path

import pytest

from convergence_engine_kernel.document_kinds import LocatedDocument, kernel_kinds, referenceable_uuid_versions
from convergence_engine_kernel.document_scopes import (
    REPOSITORY_WIDE_SCOPE,
    DocumentScope,
    StandardModuleIdentity,
    change_scope_problem,
    module_scope,
    parsed_scope,
    placement_problem,
    scope_shape_problem,
    scopes_a_change_may_state,
)
from convergence_engine_kernel.documents.cli import main as document_main
from convergence_engine_kernel.documents.create import create_decision
from convergence_engine_kernel.documents.scopes import change_scope, document_scopes, requested_scope
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.lint.checks import DocumentSummary, check_document
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.lint.runner import kernel_vocabularies
from convergence_engine_kernel.lint.scope_checks import check_change_scopes, check_scopes_resolve
from convergence_engine_kernel.modules.loading import no_modules
from tests.conftest import check_ids, fixed_uuid, lint, outside_a_harness
from tests.written_by_values import MEMBER

SCOPE_KINDS = ("repository-wide", "standard-module")
WRITING = StandardModuleIdentity(fixed_uuid(801, 4), "writing")
NAMING = StandardModuleIdentity(fixed_uuid(802, 4), "naming")
WRITING_SCOPE, NAMING_SCOPE = module_scope(WRITING), module_scope(NAMING)
KINDS = kernel_kinds()


@pytest.fixture(autouse=True)
def no_harness(monkeypatch: pytest.MonkeyPatch) -> None:
    """A member makes these records, from their own terminal outside any harness."""
    outside_a_harness(monkeypatch)


def module_mapping(module: StandardModuleIdentity) -> dict[str, str]:
    return {
        "scope_kind": "standard-module",
        "standard_module_uuid": module.standard_module_uuid,
        "standard_module_slug": module.standard_module_slug,
    }


class TestShape:
    @pytest.mark.parametrize("value", [{"scope_kind": "repository-wide"}, module_mapping(WRITING)])
    def test_both_scope_kinds_are_well_formed(self, value: object) -> None:
        assert scope_shape_problem(value, SCOPE_KINDS) is None

    @pytest.mark.parametrize(
        ("value", "named"),
        [
            ("repository", "mapping"),
            ("writing", "mapping"),
            ({}, "mapping"),
            ({"scope_kind": "repository"}, "registry:scope-kinds"),
            ({"scope_kind": "repository-wide", "standard_module_slug": "writing"}, "alone"),
            ({"scope_kind": "standard-module", "standard_module_slug": "writing"}, "exactly"),
            ({**module_mapping(WRITING), "standard_module_uuid": "not-a-uuid"}, "version 4"),
            ({**module_mapping(WRITING), "standard_module_uuid": fixed_uuid(1, 7)}, "version 4"),
            ({**module_mapping(WRITING), "standard_module_slug": "Writing Module"}, "slug"),
            ({**module_mapping(WRITING), "standard_module_slug": "-writing"}, "slug"),
        ],
    )
    def test_a_malformed_scope_is_named(self, value: object, named: str) -> None:
        problem = scope_shape_problem(value, SCOPE_KINDS)
        assert problem is not None and named in problem
        assert parsed_scope(value) is None

    def test_the_registered_kinds_are_the_ones_allowed(self) -> None:
        assert scope_shape_problem({"scope_kind": "repository-wide"}, ("standard-module",)) is not None

    def test_a_scope_is_written_as_a_flow_mapping_and_read_back(self) -> None:
        assert REPOSITORY_WIDE_SCOPE.as_flow_mapping() == "{scope_kind: repository-wide}"
        assert WRITING_SCOPE.as_flow_mapping() == (
            f"{{scope_kind: standard-module, standard_module_uuid: {WRITING.standard_module_uuid}, standard_module_slug: writing}}"
        )
        assert parsed_scope(module_mapping(WRITING)) == WRITING_SCOPE
        assert parsed_scope({"scope_kind": "repository-wide"}) == REPOSITORY_WIDE_SCOPE


class TestPlacement:
    @pytest.mark.parametrize("kind", ["decision", "pattern", "checklist", "principle", "change", "backlog_item", "tension"])
    def test_inside_a_module_every_document_has_that_modules_scope(self, kind: str) -> None:
        assert placement_problem(WRITING_SCOPE, kind, WRITING) is None
        assert placement_problem(REPOSITORY_WIDE_SCOPE, kind, WRITING) is not None
        assert placement_problem(NAMING_SCOPE, kind, WRITING) is not None

    @pytest.mark.parametrize("kind", ["decision", "pattern", "checklist", "principle"])
    def test_at_the_home_a_governing_document_is_repository_wide(self, kind: str) -> None:
        assert placement_problem(REPOSITORY_WIDE_SCOPE, kind, None) is None
        problem = placement_problem(WRITING_SCOPE, kind, None)
        assert problem is not None and "governs" in problem

    @pytest.mark.parametrize("kind", ["change", "assumption", "objection", "waiver", "backlog_item", "fact", "tension"])
    def test_at_the_home_any_other_document_may_name_a_module(self, kind: str) -> None:
        assert placement_problem(WRITING_SCOPE, kind, None) is None
        assert placement_problem(REPOSITORY_WIDE_SCOPE, kind, None) is None


class TestChangeScope:
    def test_a_change_takes_the_one_scope_its_documents_share(self) -> None:
        assert scopes_a_change_may_state([WRITING_SCOPE, WRITING_SCOPE]) == {WRITING_SCOPE}
        assert change_scope_problem(WRITING_SCOPE, [WRITING_SCOPE]) is None
        assert change_scope_problem(REPOSITORY_WIDE_SCOPE, [WRITING_SCOPE]) is not None
        assert change_scope_problem(NAMING_SCOPE, [REPOSITORY_WIDE_SCOPE]) is not None

    def test_where_its_documents_span_several_it_is_one_of_theirs_or_repository_wide(self) -> None:
        covered = [WRITING_SCOPE, NAMING_SCOPE]
        assert scopes_a_change_may_state(covered) == {WRITING_SCOPE, NAMING_SCOPE, REPOSITORY_WIDE_SCOPE}
        for stated in (WRITING_SCOPE, NAMING_SCOPE, REPOSITORY_WIDE_SCOPE):
            assert change_scope_problem(stated, covered) is None
        other = module_scope(StandardModuleIdentity(fixed_uuid(803, 4), "other"))
        problem = change_scope_problem(other, covered)
        assert problem is not None and "span several" in problem

    def test_covering_no_known_document_leaves_any_scope_open(self) -> None:
        assert change_scope_problem(WRITING_SCOPE, []) is None

    def test_the_creator_derives_the_scope_and_asks_only_where_the_documents_span_several(self) -> None:
        assert change_scope([WRITING_SCOPE], None) == WRITING_SCOPE
        assert change_scope([], None) == REPOSITORY_WIDE_SCOPE
        assert change_scope([], NAMING_SCOPE) == NAMING_SCOPE
        with pytest.raises(InvalidArgument, match="--scope"):
            change_scope([WRITING_SCOPE, NAMING_SCOPE], None)
        assert change_scope([WRITING_SCOPE, NAMING_SCOPE], REPOSITORY_WIDE_SCOPE) == REPOSITORY_WIDE_SCOPE
        assert change_scope([WRITING_SCOPE, NAMING_SCOPE], NAMING_SCOPE) == NAMING_SCOPE
        with pytest.raises(InvalidArgument, match="allow only"):
            change_scope([WRITING_SCOPE], REPOSITORY_WIDE_SCOPE)


DECISION_TEXT = (
    "---\ndecision_uuid: {uuid}\ndecision_slug: 2026-12-23-a-ruling\ntitle: A ruling\ndocument_schema_version: 4\nscope: {scope}\n"
    "decided_on: 2026-12-23\nconcerns: [vocabulary]\n---\n\n# A ruling\n\n## Challenge Statement\n\n## Decision\n\n"
    "## Rationale\n\n**When to revisit:** never.\n\n## Options Considered\n\n### One\n\n### Two\n\n## Consequences\n\n"
    "## Authors and Contributors\n\n- **Authors:** `00000000-0000-4000-8000-000000000070`\n"
)


class TestCheckDocument:
    def findings(self, scope: DocumentScope, enclosing: StandardModuleIdentity | None) -> list[str]:
        located = LocatedDocument(kind=KINDS["decision"], expected_slug="2026-12-23-a-ruling", enclosing_module=enclosing)
        text = DECISION_TEXT.format(uuid=fixed_uuid(810, 4), scope=scope.as_flow_mapping())
        return check_ids(check_document("d.md", located, text, kernel_vocabularies(), referenceable_uuid_versions(KINDS)).findings)

    def test_a_decision_inside_its_module_with_that_scope_passes(self) -> None:
        assert self.findings(WRITING_SCOPE, WRITING) == []

    def test_a_decision_inside_a_module_with_another_scope_is_found(self) -> None:
        assert self.findings(NAMING_SCOPE, WRITING) == ["FIELD_VALUE"]
        assert self.findings(REPOSITORY_WIDE_SCOPE, WRITING) == ["FIELD_VALUE"]

    def test_a_decision_at_the_home_naming_a_module_is_found(self) -> None:
        assert self.findings(WRITING_SCOPE, None) == ["FIELD_VALUE"]
        assert self.findings(REPOSITORY_WIDE_SCOPE, None) == []

    def test_a_document_with_no_scope_field_takes_the_one_where_it_sits(self) -> None:
        guideline = "---\nguideline_uuid: {uuid}\nguideline_slug: g\ntitle: G\ndocument_schema_version: 4\nstanding: active\n---\n\n# G\n"
        located = LocatedDocument(kind=KINDS["guideline"], expected_slug="g", enclosing_module=WRITING)
        result = check_document("g.md", located, guideline.format(uuid=fixed_uuid(811, 4)), kernel_vocabularies(), {})
        assert result.summary is not None and result.summary.scope == WRITING_SCOPE


def summary(path: str, kind: str, document_uuid: str, scope: DocumentScope | None) -> DocumentSummary:
    return DocumentSummary(path=path, kind_name=kind, cited_as=kind, slug=path, document_uuid=document_uuid, scope=scope)


class TestRepositoryChecks:
    def test_a_scope_at_the_home_names_a_module_the_repository_holds_or_selects(self) -> None:
        known = {WRITING.standard_module_uuid: "writing"}
        local = [
            summary("backlog/a.md", "backlog_item", fixed_uuid(820, 4), WRITING_SCOPE),
            summary("backlog/b.md", "backlog_item", fixed_uuid(821, 4), NAMING_SCOPE),
            summary(
                "backlog/c.md",
                "backlog_item",
                fixed_uuid(822, 4),
                module_scope(StandardModuleIdentity(WRITING.standard_module_uuid, "old")),
            ),
            summary("backlog/d.md", "backlog_item", fixed_uuid(823, 4), REPOSITORY_WIDE_SCOPE),
            summary("standard-modules/naming/decisions/x.md", "decision", fixed_uuid(824, 4), NAMING_SCOPE),
        ]
        found = check_scopes_resolve(local, known, lambda path: path.startswith("standard-modules/"))
        assert [(finding.check_id, finding.path) for finding in found] == [
            ("SCOPE_RESOLVES", "backlog/b.md"),
            ("SCOPE_RESOLVES", "backlog/c.md"),
        ]
        assert "its slug is `writing`" in found[1].message

    def test_a_changes_scope_agrees_with_the_documents_it_covers(self) -> None:
        writing_document, naming_document = fixed_uuid(830, 4), fixed_uuid(831, 4)
        texts = {
            "changes/one.md": f"---\ncovers_documents: [{{document_uuid: {writing_document}, effect: altered}}]\n---\n",
            "changes/both.md": (
                f"---\ncovers_documents: [{{document_uuid: {writing_document}, effect: altered}}, "
                f"{{document_uuid: {naming_document}, effect: migrated}}]\n---\n"
            ),
        }
        local = [
            summary("decisions/w.md", "backlog_item", writing_document, WRITING_SCOPE),
            summary("decisions/n.md", "backlog_item", naming_document, NAMING_SCOPE),
            summary("changes/one.md", "change", fixed_uuid(1, 7), REPOSITORY_WIDE_SCOPE),
            summary("changes/both.md", "change", fixed_uuid(2, 7), REPOSITORY_WIDE_SCOPE),
        ]
        found: list[Finding] = check_change_scopes(local, texts.__getitem__)
        assert [(finding.check_id, finding.path) for finding in found] == [("CHANGE_SCOPE", "changes/one.md")]
        agreeing = [*local[:2], summary("changes/one.md", "change", fixed_uuid(1, 7), WRITING_SCOPE)]
        assert check_change_scopes(agreeing, texts.__getitem__) == []

    def test_lint_finds_a_change_naming_a_module_its_documents_and_the_repository_do_not_hold(self, engine_repository: Path) -> None:
        change = engine_repository / "changes/2026/12/23/c.md"
        change.parent.mkdir(parents=True)
        assert document_main(
            ["new", "--root", str(engine_repository), "change", "--slug", "c", "--title", "C", "--concern", "vocabulary",
             "--member-uuid", MEMBER, "--no-select"]
        ) == 0  # fmt: skip
        written = next((engine_repository / "changes").rglob("c.md"))
        assert "scope: {scope_kind: repository-wide}\n" in written.read_text(encoding="utf-8")
        assert "CHANGE_SCOPE" not in check_ids(lint(engine_repository))
        written.write_text(written.read_text(encoding="utf-8").replace("{scope_kind: repository-wide}", WRITING_SCOPE.as_flow_mapping()))
        assert "SCOPE_RESOLVES" in check_ids(lint(engine_repository))


class TestCreators:
    def module_repository(self, root: Path) -> Path:
        module = root / "standard-modules" / "writing"
        module.mkdir(parents=True)
        (module / "module.yaml").write_text(f"module_uuid: {WRITING.standard_module_uuid}\nmodule_slug: writing\n", encoding="utf-8")
        return module

    def test_at_the_home_left_out_it_is_repository_wide_and_inside_a_module_that_module(self, tmp_path: Path) -> None:
        module = self.module_repository(tmp_path)
        assert requested_scope(tmp_path, "decision", None, no_modules()) == REPOSITORY_WIDE_SCOPE
        assert requested_scope(module, "decision", None, no_modules()) == WRITING_SCOPE

    def test_a_document_that_does_not_govern_may_name_a_held_module_from_the_home(self, tmp_path: Path) -> None:
        self.module_repository(tmp_path)
        assert requested_scope(tmp_path, "backlog_item", "writing", no_modules()) == WRITING_SCOPE
        assert requested_scope(tmp_path, "change", "repository-wide", no_modules()) == REPOSITORY_WIDE_SCOPE

    @pytest.mark.parametrize(
        ("kind", "requested", "named"),
        [("decision", "writing", "governs"), ("backlog_item", "naming", "holds or selects"), ("fact", "repository", "holds or selects")],
    )
    def test_a_scope_that_does_not_fit_is_refused(self, tmp_path: Path, kind: str, requested: str, named: str) -> None:
        self.module_repository(tmp_path)
        with pytest.raises(InvalidArgument, match=named):
            requested_scope(tmp_path, kind, requested, no_modules())

    def test_inside_a_module_repository_wide_is_refused(self, tmp_path: Path) -> None:
        module = self.module_repository(tmp_path)
        with pytest.raises(InvalidArgument, match="sits in"):
            requested_scope(module, "backlog_item", "repository-wide", no_modules())

    def new_decision(self, root: Path, slug: str, *extra: str) -> int:
        arguments = ["new", "--root", str(root), "decision", "--slug", slug, "--title", slug, "--concern", "vocabulary"]
        return document_main([*arguments, "--date", "2026-12-23", *extra])

    def test_new_decision_inside_a_module_takes_its_scope_left_out_or_named(self, tmp_path: Path) -> None:
        module = self.module_repository(tmp_path)
        assert self.new_decision(module, "left-out") == 0
        assert self.new_decision(module, "named", "--scope", "writing") == 0
        for slug in ("left-out", "named"):
            text = (module / "decisions" / "2026" / "12" / f"2026-12-23-{slug}.md").read_text(encoding="utf-8")
            assert f"scope: {WRITING_SCOPE.as_flow_mapping()}\n" in text

    def test_new_decision_at_the_home_is_repository_wide_left_out_or_named(self, tmp_path: Path) -> None:
        self.module_repository(tmp_path)
        assert self.new_decision(tmp_path, "left-out") == 0
        assert self.new_decision(tmp_path, "named", "--scope", "repository-wide") == 0
        for slug in ("left-out", "named"):
            text = (tmp_path / "decisions" / "2026" / "12" / f"2026-12-23-{slug}.md").read_text(encoding="utf-8")
            assert "scope: {scope_kind: repository-wide}\n" in text

    @pytest.mark.parametrize(("where", "requested", "named"), [("module", "repository-wide", "sits in"), ("home", "writing", "governs")])
    def test_new_decision_refuses_a_scope_where_it_does_not_sit(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str], where: str, requested: str, named: str
    ) -> None:
        module = self.module_repository(tmp_path)
        root = module if where == "module" else tmp_path
        assert self.new_decision(root, "refused", "--scope", requested) == 2
        assert named in capsys.readouterr().err
        assert not list(tmp_path.rglob("*-refused.md"))

    def test_a_modules_documents_are_read_with_its_scope(self, tmp_path: Path, document_minter: Callable[[], str]) -> None:
        module = self.module_repository(tmp_path)
        inside = create_decision(
            module, datetime.date(2026, 12, 23), "inside", "Inside", ["vocabulary"], document_minter, scope=WRITING_SCOPE
        )
        home = create_decision(tmp_path, datetime.date(2026, 12, 23), "home", "Home", ["vocabulary"], document_minter)
        scopes = document_scopes(tmp_path, KINDS)
        uuid_of = {path: path.read_text(encoding="utf-8").split("\n")[1].split(": ")[1] for path in (inside, home)}
        assert scopes[uuid_of[inside]] == WRITING_SCOPE and scopes[uuid_of[home]] == REPOSITORY_WIDE_SCOPE

    def test_new_change_takes_its_scope_from_what_it_covers(self, tmp_path: Path, document_minter: Callable[[], str]) -> None:
        module = self.module_repository(tmp_path)
        inside = create_decision(
            module, datetime.date(2026, 12, 23), "inside", "Inside", ["vocabulary"], document_minter, scope=WRITING_SCOPE
        )
        home = create_decision(tmp_path, datetime.date(2026, 12, 23), "home", "Home", ["vocabulary"], document_minter)
        inside_uuid, home_uuid = (path.read_text(encoding="utf-8").split("\n")[1].split(": ")[1] for path in (inside, home))

        def new_change(slug: str, *extra: str) -> int:
            return document_main(
                ["new", "--root", str(tmp_path), "change", "--slug", slug, "--title", slug, "--concern", "vocabulary",
                 "--member-uuid", MEMBER, "--no-select", *extra]
            )  # fmt: skip

        def written(slug: str) -> str:
            return next((tmp_path / "changes").rglob(f"{slug}.md")).read_text(encoding="utf-8")

        assert new_change("one", "--covers-document", f"{inside_uuid}=altered") == 0
        assert f"scope: {WRITING_SCOPE.as_flow_mapping()}\n" in written("one")
        assert new_change("both", "--covers-document", f"{inside_uuid}=altered", "--covers-document", f"{home_uuid}=altered") == 2
        assert not list((tmp_path / "changes").rglob("both.md"))
        args = ("--covers-document", f"{inside_uuid}=altered", "--covers-document", f"{home_uuid}=altered", "--scope", "repository-wide")
        assert new_change("chosen", *args) == 0
        assert "scope: {scope_kind: repository-wide}\n" in written("chosen")
        assert new_change("wrong", "--covers-document", f"{inside_uuid}=altered", "--scope", "repository-wide") == 2
