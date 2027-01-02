"""An engine's own document kinds, declared in its root `document-kinds.yaml`: read as documents beside the kernel's by lint,
the review battery's lint and the context tool; a declaration that breaks a rule is reported, never silently read; and a
structure field names where its shape is defined and the check that enforces it."""

from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.context_retrieval.index import declarations_in_force, load_catalog
from convergence_engine_kernel.declarations import check_declaration, template_problems
from convergence_engine_kernel.document_kinds import kernel_declared_kinds
from convergence_engine_kernel.documents.cli import main as document_main
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.lint.runner import lint_every_scope
from convergence_engine_kernel.modules.loading import load_selected_modules
from convergence_engine_kernel.review.battery import lint_lines
from tests.conftest import fixed_uuid

POSTURE_UUID = fixed_uuid(701, 4)


def posture_kind(**overrides: object) -> dict[str, Any]:
    kind: dict[str, Any] = {
        "name": "posture",
        "cited_as": "posture",
        "document_schema_version": 1,
        "identity_class": "standing",
        "shape": "living",
        "is_record": False,
        "record_reason": "A posture is a living default way of working, edited as it changes.",
        "storage": "markdown",
        "repository": "engine",
        "homes": ["postures/{slug}.md"],
        "slug_form": "words",
        "fields": {
            "posture_uuid": {"type": "uuid", "required": True},
            "posture_slug": {"type": "slug", "required": True},
            "title": {"type": "text", "required": True},
            "standing": {"type": "vocabulary", "vocabulary": "standings", "required": True},
        },
        "sections": ["Posture"],
        "signed_by": None,
        "template": "templates/posture.template.md",
        "governed_by": ["decision:2026-12-08-postures-are-a-kind", "guideline:postures"],
    }
    kind.update(overrides)
    return kind


def template_for(kind: dict[str, Any]) -> str:
    """A template that matches the kind: every required field keyed, every optional reference field as a guidance line,
    its sections as headings."""
    keys = "".join(f"{name}: ${name}\n" for name, spec in kind["fields"].items() if spec.get("required"))
    keys += "".join(
        f"# {name}: [{{document_kind: <kind>, document_uuid: <…>, document_title: <…>}}]\n"
        for name, spec in kind["fields"].items()
        if spec.get("type") in ("reference", "references") and not spec.get("required")
    )
    keys += f"document_schema_version: {kind.get('document_schema_version')}\n"
    headings = "".join(f"## {section}\n\n{{…}}\n\n" for section in kind["sections"])
    return f"---\n{keys}---\n\n# $title\n\n{headings}"


def declare(root: Path, *kinds: dict[str, Any]) -> None:
    """The kinds, with a matching template for each that names one."""
    (root / "document-kinds.yaml").write_text(yaml.safe_dump({"kinds": list(kinds)}, sort_keys=False))
    for kind in kinds:
        if isinstance(kind.get("template"), str) and isinstance(kind.get("fields"), dict):
            (root / kind["template"]).parent.mkdir(parents=True, exist_ok=True)
            (root / kind["template"]).write_text(template_for(kind))


def govern(root: Path, directory: str) -> None:
    config = root / ".engine-lint.yaml"
    config.write_text(config.read_text(encoding="utf-8").replace("governed_dirs:\n", f"governed_dirs:\n  - {directory}\n", 1))


def write_posture(
    root: Path, body: str = "## Posture\n\nShip carefully.\n", standing: str = "active", version_line: str = "document_schema_version: 1\n"
) -> None:
    (root / "postures").mkdir(exist_ok=True)
    (root / "postures" / "careful.md").write_text(
        f'---\nposture_uuid: {POSTURE_UUID}\nposture_slug: careful\ntitle: "Careful"\n{version_line}standing: {standing}\n---\n\n'
        f"# Careful\n\n{body}"
    )


def findings(root: Path) -> list[Finding]:
    return [finding for finding, _ in lint_every_scope(root, "HEAD", all_titles=True)]


@pytest.fixture
def engine_with_postures(engine_repository: Path) -> Path:
    declare(engine_repository, posture_kind())
    govern(engine_repository, "postures")
    write_posture(engine_repository)
    return engine_repository


def test_the_scaffold_lints_clean(engine_repository: Path) -> None:
    assert findings(engine_repository) == []


def test_an_engine_kind_is_read_as_a_document(engine_with_postures: Path) -> None:
    assert findings(engine_with_postures) == []
    assert "posture" in load_selected_modules(engine_with_postures).kinds.names


def test_an_engine_document_is_checked_against_its_kind(engine_with_postures: Path) -> None:
    write_posture(engine_with_postures, body="No section here.\n", standing="unheard-of")
    found = {finding.check_id for finding in findings(engine_with_postures)}
    assert {"FIELD_VALUE", "SECTIONS"} <= found


def test_without_the_declaration_the_file_is_not_a_document(engine_with_postures: Path) -> None:
    (engine_with_postures / "document-kinds.yaml").unlink()
    assert [finding.check_id for finding in findings(engine_with_postures)] == ["UNRECOGNIZED_DOCUMENT"]


def test_an_engine_document_can_be_cited(engine_with_postures: Path) -> None:
    (engine_with_postures / "postures" / "notes.md").write_text("# Notes\n\nSee `posture:careful` and `posture:missing`.\n")
    cited = [finding for finding in findings(engine_with_postures) if finding.check_id == "REF_RESOLVES"]
    assert len(cited) == 1 and "posture:missing" in cited[0].message


def test_a_kind_colliding_with_the_kernel_is_reported_and_left_out(engine_with_postures: Path) -> None:
    declare(engine_with_postures, posture_kind(cited_as="decision"))
    found = findings(engine_with_postures)
    assert any(finding.check_id == "EXTENSION_DECLARATION" and "declared more than once" in finding.message for finding in found)
    assert "posture" not in load_selected_modules(engine_with_postures).kinds.names


def test_a_field_type_colliding_with_the_kernel_is_reported(engine_with_postures: Path) -> None:
    kind = posture_kind()
    kind["fields"] = {**kind["fields"], "concerns": {"type": "text"}}
    declare(engine_with_postures, kind)
    assert "FIELD_COLLISION" in {finding.check_id for finding in findings(engine_with_postures)}


def test_a_declaration_that_does_not_parse_is_reported(engine_with_postures: Path) -> None:
    (engine_with_postures / "document-kinds.yaml").write_text("kinds: [unclosed\n")
    found = findings(engine_with_postures)
    assert {finding.check_id for finding in found} == {"EXTENSION_DECLARATION", "UNRECOGNIZED_DOCUMENT"}


def test_the_battery_lints_with_the_engine_kinds(engine_with_postures: Path) -> None:
    assert lint_lines(engine_with_postures, "HEAD") == ["No findings."]
    write_posture(engine_with_postures, body="No section here.\n")
    assert any(line.startswith("SECTIONS postures/careful.md") for line in lint_lines(engine_with_postures, "HEAD"))


def test_the_context_tool_indexes_the_engine_kinds(engine_with_postures: Path) -> None:
    kind = posture_kind()
    kind["fields"] = {**kind["fields"], "cites_decisions": {"type": "references", "reference_kinds": ["decision"]}}
    declare(engine_with_postures, kind)
    catalog = load_catalog(declarations_in_force(engine_with_postures))
    posture = catalog.by_cited_as("posture")
    assert posture is not None and posture.reference_fields == frozenset({"cites_decisions"})
    assert catalog.by_cited_as("decision") is not None


BOLD_UUID = fixed_uuid(702, 4)


class TestRelationshipFields:
    """A kind names each relationship its documents state in a typed field of its own, limited to the kinds it may point to;
    lint resolves every reference object and refuses one of another kind."""

    def related_kind(self, **overrides: object) -> dict[str, Any]:
        kind = posture_kind(**overrides)
        kind["fields"] = {
            **kind["fields"],
            "tempers_postures": {"type": "references", "reference_kinds": ["posture"]},
            "refines_posture": {"type": "reference", "reference_kinds": ["posture"]},
        }
        return kind

    def careful_reference(self, title: str = "Careful", document_uuid: str = POSTURE_UUID, kind: str = "posture") -> str:
        return f'{{document_kind: {kind}, document_uuid: {document_uuid}, document_title: "{title}"}}'

    def write_bold(self, root: Path, relations: str, body: str = "## Posture\n\nShip boldly.\n") -> None:
        (root / "postures" / "bold.md").write_text(
            f'---\nposture_uuid: {BOLD_UUID}\nposture_slug: bold\ntitle: "Bold"\ndocument_schema_version: 1\nstanding: active\n'
            f"{relations}---\n\n# Bold\n\n{body}"
        )

    def check_ids_for(self, root: Path, relations: str, body: str = "## Posture\n\nShip boldly.\n") -> list[str]:
        declare(root, self.related_kind())
        self.write_bold(root, relations, body)
        return sorted(finding.check_id for finding in findings(root))

    def test_typed_relationships_that_resolve_lint_clean(self, engine_with_postures: Path) -> None:
        relations = f"tempers_postures:\n  - {self.careful_reference()}\nrefines_posture: {self.careful_reference()}\n"
        assert self.check_ids_for(engine_with_postures, relations) == []

    @pytest.mark.parametrize(
        ("relations", "expected"),
        [
            (
                f"tempers_postures:\n  - {{document_kind: decision, document_uuid: {fixed_uuid(703, 4)}, document_title: X}}\n",
                ["REFERENCE_OBJECT"],
            ),
            (
                f"tempers_postures:\n  - {{document_kind: posture, document_uuid: {fixed_uuid(704, 4)}, document_title: X}}\n",
                ["REFERENCE_RESOLVES"],
            ),
            (
                f"tempers_postures:\n  - {{document_kind: posture, document_uuid: {POSTURE_UUID}, document_title: Wrong}}\n",
                ["REFERENCE_TITLE"],
            ),
            (
                f"refines_posture: [{{document_kind: posture, document_uuid: {POSTURE_UUID}, document_title: Careful}}]\n",
                ["REFERENCE_OBJECT"],
            ),
            # a field that holds nothing is also left out, by the migration step too
            ("tempers_postures: []\n", ["EMPTY_OPTIONAL_FIELD", "REFERENCE_OBJECT", "SHAPE_CURRENT"]),
        ],
        ids=[
            "a kind it may not point to",
            "a document that is not there",
            "a stale title",
            "a list where one is declared",
            "an empty list",
        ],
    )
    def test_each_broken_relationship_is_reported(self, engine_with_postures: Path, relations: str, expected: list[str]) -> None:
        assert self.check_ids_for(engine_with_postures, relations) == expected

    def test_a_template_stating_each_relationship_passes(self) -> None:
        kind = self.related_kind()
        assert template_problems(kind, template_for(kind)) == []

    @pytest.mark.parametrize("left_out", ["tempers_postures", "refines_posture"])
    def test_a_template_leaving_out_a_relationship_is_refused(self, left_out: str) -> None:
        kind = self.related_kind()
        template = "".join(line for line in template_for(kind).splitlines(keepends=True) if not line.startswith(f"# {left_out}:"))
        (problem,) = template_problems(kind, template)
        assert "does not state the reference fields" in problem and left_out in problem

    def test_a_relationship_keyed_in_the_template_passes(self) -> None:
        kind = self.related_kind()
        template = template_for(kind).replace("# refines_posture:", "refines_posture:")
        assert template_problems(kind, template) == []


class TestStructureFields:
    def structured(self, **spec: object) -> dict[str, Any]:
        kind = posture_kind()
        kind["fields"] = {**kind["fields"], "rules": {"type": "structure", **spec}}
        return kind

    def problems(self, kind: dict[str, Any]) -> list[str]:
        return [problem.message for problem in check_declaration({"kinds": [kind]}, kernel_declared_kinds())]

    def test_names_where_its_shape_is_defined_and_its_check(self) -> None:
        assert self.problems(self.structured(defined_in="docs.md", checked_by="POSTURE_RULES")) == []

    def test_without_them_is_refused(self) -> None:
        messages = self.problems(self.structured())
        assert any("defined_in" in message for message in messages)
        assert any("checked_by" in message for message in messages)

    def test_checked_by_is_a_check_id(self) -> None:
        assert any("checked_by" in message for message in self.problems(self.structured(defined_in="docs.md", checked_by="lower")))

    def test_only_a_structure_field_names_them(self) -> None:
        kind = posture_kind()
        kind["fields"] = {**kind["fields"], "note": {"type": "text", "checked_by": "RUN_LOG"}}
        assert any("only a structure field" in message for message in self.problems(kind))

    def test_lint_resolves_the_definition_and_the_check(self, engine_with_postures: Path) -> None:
        (engine_with_postures / "postures" / "README.md").write_text("# Postures\n\n## Rules\n\nThe shape.\n")
        declare(engine_with_postures, self.structured(defined_in="postures/README.md § Rules", checked_by="SECTIONS"))
        assert findings(engine_with_postures) == []

    @pytest.mark.parametrize(
        ("defined_in", "checked_by", "expected"),
        [
            ("missing.md", "SECTIONS", "`missing.md`, which does not exist"),
            ("postures/README.md § Elsewhere", "SECTIONS", "the heading `Elsewhere`"),
            ("postures/README.md", "NO_SUCH_CHECK", "NO_SUCH_CHECK, which is not a check that runs here"),
        ],
    )
    def test_lint_reports_what_does_not_resolve(self, engine_with_postures: Path, defined_in: str, checked_by: str, expected: str) -> None:
        (engine_with_postures / "postures" / "README.md").write_text("# Postures\n\n## Rules\n")
        declare(engine_with_postures, self.structured(defined_in=defined_in, checked_by=checked_by))
        messages = [finding.message for finding in findings(engine_with_postures) if finding.check_id == "EXTENSION_DECLARATION"]
        assert len(messages) == 1 and expected in messages[0]


class TestOwnVocabularies:
    """A repository's own kind may name a vocabulary the repository holds in `registries/{slug}.md`; a vocabulary has
    one declarer, so the repository never redeclares one the kernel or a module declares."""

    def with_strictness(self, root: Path, values: tuple[str, ...] = ("strict", "relaxed"), slug: str = "posture-strictness") -> None:
        kind = posture_kind()
        kind["fields"] = {**kind["fields"], "strictness": {"type": "vocabulary", "vocabulary": "posture-strictness"}}
        declare(root, kind)
        rows = "".join(f"| `{value}` | A strictness |\n" for value in values)
        (root / "registries" / f"{slug}.md").write_text(
            f'---\nregistry_uuid: {fixed_uuid(702, 4)}\nregistry_slug: {slug}\ntitle: "Posture Strictness"\n'
            f"document_schema_version: 2\nstanding: active\n---\n\n# Posture Strictness\n\n| Value | Meaning |\n| --- | --- |\n{rows}"
        )
        index = root / "registries" / "registry.md"
        index.write_text(index.read_text(encoding="utf-8") + f"| `registry:{slug}` | Posture Strictness |\n")

    def besides_backing(self, root: Path) -> list[str]:
        """The check IDs found, less the registry's own backing Decision, which these fixtures do not write."""
        return [finding.check_id for finding in findings(root) if finding.check_id != "STANDARD_BACKED"]

    def test_a_value_from_the_repository_vocabulary_passes(self, engine_with_postures: Path) -> None:
        self.with_strictness(engine_with_postures)
        write_posture(engine_with_postures, version_line="document_schema_version: 1\nstrictness: strict\n")
        assert self.besides_backing(engine_with_postures) == []

    def test_a_value_outside_the_repository_vocabulary_is_reported(self, engine_with_postures: Path) -> None:
        self.with_strictness(engine_with_postures)
        write_posture(engine_with_postures, version_line="document_schema_version: 1\nstrictness: lenient\n")
        assert self.besides_backing(engine_with_postures) == ["FIELD_VALUE"]

    def test_a_vocabulary_nobody_holds_still_stops_lint(self, engine_with_postures: Path) -> None:
        self.with_strictness(engine_with_postures)
        (engine_with_postures / "registries" / "posture-strictness.md").unlink()
        with pytest.raises(Exception, match="registry:posture-strictness is missing"):
            findings(engine_with_postures)

    def test_redeclaring_a_kernel_vocabulary_stops_lint(self, engine_with_postures: Path) -> None:
        self.with_strictness(engine_with_postures)
        self.with_strictness(engine_with_postures, values=("draft",), slug="standings")
        with pytest.raises(Exception, match="registry:standings is declared by the kernel and again by the repository"):
            findings(engine_with_postures)


class TestNewDocumentOfADeclaredKind:
    """`engine-document new` creates a document of a kind the repository declares, from the template its declaration names."""

    def new(self, root: Path, *arguments: str) -> int:
        return document_main(["new", "--root", str(root), "posture", "--slug", "bold", "--title", "Bold", *arguments])

    def test_creates_a_document_that_lints_clean(self, engine_with_postures: Path) -> None:
        assert self.new(engine_with_postures, "--field", "standing=active") == 0
        created = (engine_with_postures / "postures" / "bold.md").read_text(encoding="utf-8")
        assert "posture_slug: bold\n" in created and "standing: active\n" in created and "# Bold\n" in created
        assert findings(engine_with_postures) == []

    def test_a_field_the_kind_does_not_declare_is_refused(self, engine_with_postures: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert self.new(engine_with_postures, "--field", "standing=active", "--field", "mood=calm") == 2
        assert "declares no such field" in capsys.readouterr().err
        assert not (engine_with_postures / "postures" / "bold.md").exists()

    def test_a_value_outside_its_vocabulary_is_refused(self, engine_with_postures: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert self.new(engine_with_postures, "--field", "standing=unheard-of") == 2
        assert "is not in registry:standings" in capsys.readouterr().err

    def test_a_placeholder_left_without_a_value_is_refused(self, engine_with_postures: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert self.new(engine_with_postures) == 2
        assert "placeholder with no value" in capsys.readouterr().err
        assert not (engine_with_postures / "postures" / "bold.md").exists()

    def test_an_existing_document_is_never_overwritten(self, engine_with_postures: Path) -> None:
        assert (
            document_main(
                [
                    "new",
                    "--root",
                    str(engine_with_postures),
                    "posture",
                    "--slug",
                    "careful",
                    "--title",
                    "Careful",
                    "--field",
                    "standing=active",
                ]
            )
            == 2
        )

    def test_a_date_field_takes_only_a_date(self, engine_with_postures: Path, capsys: pytest.CaptureFixture[str]) -> None:
        kind = posture_kind()
        kind["fields"] = {**kind["fields"], "adopted_on": {"type": "date"}}
        declare(engine_with_postures, kind)
        assert self.new(engine_with_postures, "--field", "standing=active", "--field", "adopted_on=soon") == 2
        assert "is not a date" in capsys.readouterr().err

    def test_a_kind_nobody_declares_is_not_offered(self, engine_with_postures: Path) -> None:
        (engine_with_postures / "document-kinds.yaml").unlink()
        with pytest.raises(SystemExit):
            self.new(engine_with_postures, "--field", "standing=active")


class TestIndexedKinds:
    """A kind declared `indexed` has every document listed in its index registry, created where it is missing."""

    def new(self, root: Path, slug: str = "bold") -> int:
        return document_main(["new", "--root", str(root), "posture", "--slug", slug, "--title", slug.title(), "--field", "standing=active"])

    def test_a_new_document_creates_the_kinds_missing_index(self, engine_with_postures: Path) -> None:
        declare(engine_with_postures, posture_kind(indexed=True))
        (engine_with_postures / "postures" / "careful.md").unlink()
        assert self.new(engine_with_postures) == 0
        index = (engine_with_postures / "postures" / "registry.md").read_text(encoding="utf-8")
        assert "registry_slug: postures\n" in index and "# Posture Registry\n" in index
        assert index.endswith("| Posture | Title |\n| --- | --- |\n| `posture:bold` | Bold |\n")
        assert findings(engine_with_postures) == []

    def test_a_document_no_index_lists_is_reported(self, engine_with_postures: Path) -> None:
        declare(engine_with_postures, posture_kind(indexed=True))
        assert [(finding.check_id, finding.path) for finding in findings(engine_with_postures)] == [
            ("DOCUMENT_INDEXED", "postures/careful.md")
        ]
        assert self.new(engine_with_postures) == 0
        # The index now held at the root is kept in step by REGISTRY_SYNC, which names the document it leaves out.
        assert [(finding.check_id, finding.path) for finding in findings(engine_with_postures)] == [
            ("REGISTRY_SYNC", "postures/registry.md")
        ]

    def test_a_kind_not_indexed_is_never_listed_even_where_an_index_exists(self, engine_with_postures: Path) -> None:
        index = engine_with_postures / "postures" / "registry.md"
        index.write_text("# Postures\n\n| Posture | Title |\n| --- | --- |\n", encoding="utf-8")
        assert self.new(engine_with_postures) == 0
        assert "posture:bold" not in index.read_text(encoding="utf-8")
        assert "DOCUMENT_INDEXED" not in [finding.check_id for finding in findings(engine_with_postures)]

    @pytest.mark.parametrize(
        "overrides",
        [
            {"indexed": False},
            {"indexed": "yes"},
            {"indexed": True, "homes": ["{standing}/{slug}.md"]},
            {"indexed": True, "homes": ["{slug}.md"]},
        ],
    )
    def test_indexed_is_true_on_a_kind_created_in_a_named_directory(self, engine_with_postures: Path, overrides: dict[str, Any]) -> None:
        declare(engine_with_postures, posture_kind(**overrides))
        messages = [finding.message for finding in findings(engine_with_postures) if finding.check_id == "EXTENSION_DECLARATION"]
        assert any("indexed is `true` when present" in message for message in messages)
