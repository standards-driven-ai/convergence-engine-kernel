"""A template per source form over one common base, and the test-result form: the kind's template is the base, each form's
template part adds only the guidance and fields that form takes, and a field that belongs to one form is required there and
refused on every other (artifact-types/registry.md § Source)."""

import copy
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from convergence_engine_kernel.declarations import check_declaration, declared_template_problems, template_part_problems
from convergence_engine_kernel.document_kinds import DECLARATION_FILE, kernel_kinds
from convergence_engine_kernel.documents import cli as document_cli
from convergence_engine_kernel.documents.create import create_source
from convergence_engine_kernel.documents.render import with_template_part
from convergence_engine_kernel.errors import InvalidArgument, MalformedDocument
from convergence_engine_kernel.kernel_data import kernel_data_root, read_kernel_file, read_vocabulary
from convergence_engine_kernel.yaml_loading import load_yaml
from tests.conftest import check_ids, fixed_uuid, lint

RECEIVED = "example-tool printed nothing and exited 0.\n"
WHERE = "a scratch repository made for the test"
TEST_RESULT_FIELDS = {
    "tested_on": "1970-01-01",
    "system_under_test": "example-tool",
    "system_under_test_version": "4.2.1",
    "test_steps": "ran `example-tool check` with no arguments in an empty repository",
}
FORM_FIELDS = tuple(TEST_RESULT_FIELDS)


@pytest.fixture
def source_minter() -> Callable[[], str]:
    numbers = iter(range(1, 1000))
    return lambda: fixed_uuid(next(numbers), 7)


def a_test_result(root: Path, mint: Callable[[], str], fields: dict[str, str] | None = None, form: str = "test-result") -> Path:
    given = TEST_RESULT_FIELDS if fields is None else fields
    return create_source(root, "exit-status", "Exit Status", form, WHERE, RECEIVED, mint=mint, form_fields=given)


def findings_on(root: Path, path: Path) -> list[str]:
    relative = path.relative_to(root).as_posix()
    return check_ids([finding for finding in lint(root) if finding.path == relative])


def kernel_declaration() -> dict[str, Any]:
    raw = load_yaml((kernel_data_root() / DECLARATION_FILE).read_text(encoding="utf-8"))
    assert isinstance(raw, dict)
    return raw


def source_declaration(raw: dict[str, Any]) -> dict[str, Any]:
    return next(kind for kind in raw["kinds"] if kind["name"] == "source")


def kernel_file(path: str) -> str | None:
    found = kernel_data_root() / path
    return found.read_text(encoding="utf-8") if found.is_file() else None


def vocabulary(slug: str) -> frozenset[str] | None:
    return read_vocabulary(slug)


class TestTheBaseAndItsParts:
    def test_the_kernel_declares_a_part_for_every_form_and_each_passes(self) -> None:
        assert declared_template_problems(kernel_declaration(), kernel_file, vocabulary) == []
        kind = kernel_kinds()["source"]
        for form in read_vocabulary("source-forms"):
            part = kind.template_part(form)
            assert part == f"templates/documents/source-forms/{form}.template.md"
            assert kernel_file(part) is not None

    def test_no_part_repeats_a_line_of_the_base(self) -> None:
        kind = kernel_kinds()["source"]
        assert kind.template is not None
        base_lines = {line for line in read_kernel_file(kind.template).splitlines() if line.strip()}
        for form in read_vocabulary("source-forms"):
            part = kind.template_part(form)
            assert part is not None
            assert not base_lines & set(read_kernel_file(part).splitlines())

    def test_a_part_is_appended_to_the_front_matter_and_replaces_nothing(self) -> None:
        rendered = with_template_part("---\na: 1\n# guidance\n---\n\n# Title\n", "b: 2")
        assert rendered == "---\na: 1\n# guidance\nb: 2\n---\n\n# Title\n"

    def test_a_template_without_front_matter_takes_no_part(self) -> None:
        with pytest.raises(MalformedDocument, match="no front matter"):
            with_template_part("# Title\n", "b: 2\n")


class TestKindTemplateChecksTheParts:
    def problems_with(self, raw: dict[str, Any], files: dict[str, str | None]) -> list[str]:
        return declared_template_problems(raw, lambda path: files[path] if path in files else kernel_file(path), vocabulary)

    def test_a_form_without_a_part_is_reported(self) -> None:
        problems = self.problems_with(kernel_declaration(), {"templates/documents/source-forms/statement.template.md": None})
        assert problems == [
            "kind source: source_form `statement` has no template part at `templates/documents/source-forms/statement.template.md`"
        ]

    def test_a_part_copying_a_field_of_the_base_is_reported(self) -> None:
        kind = source_declaration(kernel_declaration())
        assert template_part_problems(kind, "statement", "obtained_from: $obtained_from_yaml\n") == [
            "the part names obtained_from, which do not apply only where source_form is statement"
        ]

    def test_a_part_naming_another_forms_field_is_reported(self) -> None:
        kind = source_declaration(kernel_declaration())
        assert "tested_on" in template_part_problems(kind, "statement", "tested_on: $tested_on\n")[0]

    def test_a_part_lacking_a_field_its_form_requires_is_reported(self) -> None:
        kind = source_declaration(kernel_declaration())
        part = read_kernel_file("templates/documents/source-forms/test-result.template.md").replace(
            "system_under_test: $system_under_test_yaml\n", ""
        )
        assert template_part_problems(kind, "test-result", part) == [
            "the part lacks the required fields system_under_test, which apply where source_form is test-result"
        ]

    @pytest.mark.parametrize("part", ["---\n# guidance\n", "# guidance\n\n# more\n", "", "plain words\n"])
    def test_a_part_holding_more_than_front_matter_lines_is_reported(self, part: str) -> None:
        kind = source_declaration(kernel_declaration())
        assert "only front-matter lines" in template_part_problems(kind, "statement", part)[0]

    def test_the_base_naming_a_field_of_one_form_is_reported(self) -> None:
        base = read_kernel_file("templates/documents/source.template.md").replace(
            "obtained_from: $obtained_from_yaml\n", "obtained_from: $obtained_from_yaml\ntested_on: x\n"
        )
        problems = self.problems_with(kernel_declaration(), {"templates/documents/source.template.md": base})
        assert problems == [
            "kind source, template `templates/documents/source.template.md`: the template names tested_on, which only the "
            "template parts of the values they apply to name"
        ]

    def test_applies_when_naming_a_value_outside_the_vocabulary_is_reported(self) -> None:
        raw = copy.deepcopy(kernel_declaration())
        source_declaration(raw)["fields"]["tested_on"]["applies_when"] = {"source_form": ["test-result", "web-page"]}
        problems = self.problems_with(raw, {})
        assert problems == ["kind source, field tested_on: applies_when names web-page, not in registry:source-forms"]

    def test_without_vocabularies_the_parts_are_not_read(self) -> None:
        assert (
            declared_template_problems(kernel_declaration(), lambda path: kernel_file(path) if "source-forms" not in path else None) == []
        )


class TestTheDeclaration:
    def problems_with(self, change: Callable[[dict[str, Any]], None]) -> list[str]:
        raw = copy.deepcopy(kernel_declaration())
        change(source_declaration(raw))
        return [problem.message for problem in check_declaration(raw)]

    def test_the_kernels_declaration_passes(self) -> None:
        assert check_declaration(kernel_declaration()) == []

    @pytest.mark.parametrize(
        "parts",
        [
            "templates/documents/source-forms/{source}.template.md",
            "templates/documents/source-forms/{scope}.template.md",
            "templates/documents/source-forms/{source_form}.template.txt",
            "../source-forms/{source_form}.template.md",
            "templates/documents/source-forms/{source_form}/{source_form}.template.md",
        ],
        ids=["text-field", "not-vocabulary", "not-markdown", "outside", "two-placeholders"],
    )
    def test_template_parts_keyed_by_anything_but_one_required_vocabulary_field_is_refused(self, parts: str) -> None:
        def change(kind: dict[str, Any]) -> None:
            kind["template_parts"] = parts

        assert any("template_parts is a Markdown path" in problem for problem in self.problems_with(change))

    def test_applies_when_naming_another_field_is_refused(self) -> None:
        def change(kind: dict[str, Any]) -> None:
            kind["fields"]["tested_on"]["applies_when"] = {"scope": ["repository"]}

        assert self.problems_with(change) == [
            "kind source, field tested_on: applies_when maps the field the kind's template_parts is keyed by to a non-empty list "
            "of its values"
        ]

    def test_applies_when_on_a_kind_without_parts_is_refused(self) -> None:
        def change(kind: dict[str, Any]) -> None:
            del kind["template_parts"]

        assert len(self.problems_with(change)) == len(FORM_FIELDS)

    @pytest.mark.parametrize("condition", [{"source_form": []}, {"source_form": "test-result"}, ["test-result"]])
    def test_applies_when_without_a_list_of_values_is_refused(self, condition: object) -> None:
        def change(kind: dict[str, Any]) -> None:
            kind["fields"]["tested_on"]["applies_when"] = condition

        assert len(self.problems_with(change)) == 1


class TestCreatingATestResult:
    def test_its_fields_are_written_from_its_part_and_it_lints_clean(
        self, engine_repository: Path, source_minter: Callable[[], str]
    ) -> None:
        path = a_test_result(engine_repository, source_minter)
        text = path.read_text(encoding="utf-8")
        assert 'tested_on: 1970-01-01\nsystem_under_test: "example-tool"\nsystem_under_test_version: "4.2.1"\n' in text
        assert 'test_steps: "ran `example-tool check` with no arguments in an empty repository"\n' in text
        assert "\n#" not in text.split("\n---\n")[0] and text.endswith("# Exit Status\n\n" + RECEIVED)
        assert findings_on(engine_repository, path) == []

    @pytest.mark.parametrize("left_out", FORM_FIELDS)
    def test_each_field_it_requires_is_needed(self, engine_repository: Path, source_minter: Callable[[], str], left_out: str) -> None:
        fields = {name: value for name, value in TEST_RESULT_FIELDS.items() if name != left_out}
        with pytest.raises(InvalidArgument, match=f"needs --field for each of: {left_out}"):
            a_test_result(engine_repository, source_minter, fields)

    def test_another_form_takes_none_of_its_fields(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        with pytest.raises(InvalidArgument, match="a surface-capture source takes no such field"):
            a_test_result(engine_repository, source_minter, {"tested_on": "1970-01-01"}, form="surface-capture")

    def test_an_undeclared_field_is_refused(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        with pytest.raises(InvalidArgument, match="takes no such field"):
            a_test_result(engine_repository, source_minter, {**TEST_RESULT_FIELDS, "tested_by": "someone"})

    def test_a_test_dated_after_the_day_it_is_saved_is_refused(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        with pytest.raises(InvalidArgument, match="falls after 1970-01-01"):
            a_test_result(engine_repository, source_minter, {**TEST_RESULT_FIELDS, "tested_on": "1970-01-02"})
        assert not (engine_repository / "sources").exists()

    def test_a_date_that_does_not_parse_is_refused(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        with pytest.raises(InvalidArgument, match="is not a date"):
            a_test_result(engine_repository, source_minter, {**TEST_RESULT_FIELDS, "tested_on": "yesterday"})

    def test_steps_on_two_lines_are_refused(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        with pytest.raises(InvalidArgument, match="--field test_steps"):
            a_test_result(engine_repository, source_minter, {**TEST_RESULT_FIELDS, "test_steps": "one\ntwo"})

    def command(self, root: Path, content: Path, *fields: str) -> list[str]:
        arguments = ["new", "--root", str(root), "source", "--slug", "exit-status", "--title", "Exit Status", "--form", "test-result"]
        return [*arguments, "--obtained-from", WHERE, "--content-file", str(content), *(f"--field={field}" for field in fields)]

    def test_the_command_takes_its_fields(
        self, engine_repository: Path, tmp_path_factory: pytest.TempPathFactory, capsys: pytest.CaptureFixture[str]
    ) -> None:
        content = tmp_path_factory.mktemp("test") / "outcome.txt"
        content.write_text(RECEIVED, encoding="utf-8")
        fields = [f"{name}={value}" for name, value in {**TEST_RESULT_FIELDS, "tested_on": "2027-01-01"}.items()]
        assert document_cli.main(self.command(engine_repository, content, *fields)) == 0
        written = engine_repository / capsys.readouterr().out.strip()
        assert 'system_under_test_version: "4.2.1"\n' in written.read_text(encoding="utf-8")

    def test_the_command_refuses_a_field_given_twice(
        self, engine_repository: Path, tmp_path_factory: pytest.TempPathFactory, capsys: pytest.CaptureFixture[str]
    ) -> None:
        content = tmp_path_factory.mktemp("test") / "outcome.txt"
        content.write_text(RECEIVED, encoding="utf-8")
        fields = [f"{name}={value}" for name, value in TEST_RESULT_FIELDS.items()] + ["system_under_test=other-tool"]
        assert document_cli.main(self.command(engine_repository, content, *fields)) == 2
        assert "--field system_under_test is given more than once" in capsys.readouterr().err


class TestLintOnFormFields:
    def test_a_test_result_lacking_a_field_is_reported(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        path = a_test_result(engine_repository, source_minter)
        path.write_text(path.read_text(encoding="utf-8").replace('system_under_test: "example-tool"\n', ""), encoding="utf-8")
        assert findings_on(engine_repository, path) == ["FIELDS_ALLOWED"]

    def test_another_form_holding_a_test_results_field_is_reported(self, engine_repository: Path, source_minter: Callable[[], str]) -> None:
        path = a_test_result(engine_repository, source_minter)
        path.write_text(path.read_text(encoding="utf-8").replace("source_form: test-result", "source_form: statement"), encoding="utf-8")
        assert findings_on(engine_repository, path) == ["FIELDS_ALLOWED"] * len(FORM_FIELDS)

    def test_the_problem_names_the_form_the_field_belongs_to(self) -> None:
        kind = kernel_kinds()["source"]
        fields = {name: "x" for name in kind.required_fields} | {"source_form": "statement", "tested_on": "1970-01-01"}
        assert kind.shape_problems(fields) == [
            "tested_on belongs only to a source whose source_form is test-result, and this one's is statement"
        ]

    def test_a_field_of_one_form_is_not_required_of_every_source(self) -> None:
        assert not set(FORM_FIELDS) & set(kernel_kinds()["source"].required_fields)
