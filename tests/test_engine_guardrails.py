"""An engine's own hybrid guardrails: declared in `review.engine_guardrails`, imported from the repository, run beside the kernel's."""

from pathlib import Path

import pytest

from convergence_engine_kernel.configuration import read_configuration
from convergence_engine_kernel.errors import CheckProviderFailed, MalformedRecord
from convergence_engine_kernel.review.config import EngineGuardrails, config_from_mappings, config_from_settings
from convergence_engine_kernel.review.hybrid.engine_guardrails import hybrid_guardrails_in_force, load_engine_guardrails
from convergence_engine_kernel.review.hybrid.guardrails import GuardrailContext, GuardrailOutput, kernel_hybrid_guardrails
from tests.test_review import base_config, change_set

OWN_CHECK = """
from convergence_engine_kernel.review.hybrid.guardrails import GuardrailOutput


class TitleCase:
    slug = "title-case"

    def plan(self, change_set, context):
        return GuardrailOutput()

    def conclude(self, answered, threshold, change_set):
        return GuardrailOutput()


def hybrid_guardrails():
    return {"title-case": TitleCase()}
"""


class TestConfiguration:
    def test_engine_guardrails_name_a_directory_and_a_function(self) -> None:
        config = config_from_mappings(
            base_config(engine_guardrails={"python_path": "guardrails", "entry_point": "a_guardrails.hybrid:hybrid_guardrails"}), ()
        )
        assert config.engine_guardrails == EngineGuardrails("guardrails", "a_guardrails.hybrid:hybrid_guardrails")
        assert (config.engine_guardrails.import_name, config.engine_guardrails.function_name) == (
            "a_guardrails.hybrid",
            "hybrid_guardrails",
        )
        assert config_from_mappings(base_config(), ()).engine_guardrails is None

    @pytest.mark.parametrize(
        ("engine_guardrails", "message"),
        [
            ({"python_path": "guardrails"}, "holds exactly"),
            ({"python_path": "../elsewhere", "entry_point": "a:b"}, "inside the repository"),
            ({"python_path": "/abs", "entry_point": "a:b"}, "inside the repository"),
            ({"python_path": "guardrails", "entry_point": "a.b"}, "package.module:function"),
            ({"python_path": "guardrails", "entry_point": "a b:c"}, "package.module:function"),
        ],
    )
    def test_anything_else_is_refused(self, engine_guardrails: dict[str, str], message: str) -> None:
        with pytest.raises(MalformedRecord, match=message):
            config_from_mappings(base_config(engine_guardrails=engine_guardrails), ())


def declared_in(engine: Path) -> EngineGuardrails | None:
    return config_from_settings(read_configuration(engine)).engine_guardrails


class TestTheScaffoldedHome:
    def test_a_new_engine_declares_its_empty_guardrails_and_they_load(self, engine_repository: Path) -> None:
        declared = declared_in(engine_repository)
        assert declared == EngineGuardrails("guardrails", "software_design_guardrails.hybrid:hybrid_guardrails")
        assert load_engine_guardrails(engine_repository, declared) == {}
        assert hybrid_guardrails_in_force(engine_repository, declared).keys() == kernel_hybrid_guardrails().keys()

    def test_a_guardrail_added_there_runs_beside_the_kernels(self, engine_repository: Path) -> None:
        (engine_repository / "guardrails" / "software_design_guardrails" / "hybrid.py").write_text(OWN_CHECK)
        declared = declared_in(engine_repository)
        in_force = hybrid_guardrails_in_force(engine_repository, declared)
        assert set(in_force) == set(kernel_hybrid_guardrails()) | {"title-case"}
        assert isinstance(in_force["title-case"].plan(change_set(), GuardrailContext(frozenset())), GuardrailOutput)
        assert hybrid_guardrails_in_force(engine_repository, None).keys() == kernel_hybrid_guardrails().keys()


def write_package(root: Path, body: str, name: str = "own_guardrails") -> EngineGuardrails:
    (root / "guardrails" / name).mkdir(parents=True)
    (root / "guardrails" / name / "__init__.py").write_text("")
    (root / "guardrails" / name / "hybrid.py").write_text(body)
    return EngineGuardrails("guardrails", f"{name}.hybrid:hybrid_guardrails")


class TestContract:
    @pytest.mark.parametrize(
        ("body", "message"),
        [
            ("raise ImportError('broken')\n", "failed to load"),
            ("hybrid_guardrails = 3\n", "is not a function"),
            ("def hybrid_guardrails():\n    raise RuntimeError('no')\n", "raised"),
            ("def hybrid_guardrails():\n    return [1]\n", "not guardrails by guardrail slug"),
            ("def hybrid_guardrails():\n    return {'a': object()}\n", "is not a hybrid guardrail"),
            (OWN_CHECK.replace('return {"title-case"', 'return {"other-slug"'), "is not a hybrid guardrail whose slug is its key"),
        ],
    )
    def test_a_guardrail_set_outside_the_contract_stops_the_run(self, tmp_path: Path, body: str, message: str) -> None:
        with pytest.raises(CheckProviderFailed, match=message):
            load_engine_guardrails(tmp_path, write_package(tmp_path, body))

    def test_a_slug_the_kernel_holds_is_refused(self, tmp_path: Path) -> None:
        kernel_slug = next(iter(kernel_hybrid_guardrails()))
        declared = write_package(tmp_path, OWN_CHECK.replace("title-case", kernel_slug))
        with pytest.raises(CheckProviderFailed, match="which the kernel's own guardrails hold"):
            hybrid_guardrails_in_force(tmp_path, declared)

    def test_a_directory_outside_the_repository_is_refused(self, tmp_path: Path) -> None:
        (tmp_path / "repo").mkdir()
        with pytest.raises(CheckProviderFailed, match="not a directory of this repository"):
            load_engine_guardrails(tmp_path / "repo", EngineGuardrails("missing", "a.b:c"))

    def test_a_package_already_imported_from_elsewhere_is_not_shadowed(self, tmp_path: Path) -> None:
        with pytest.raises(CheckProviderFailed, match="already imported from elsewhere"):
            load_engine_guardrails(tmp_path, write_package(tmp_path, OWN_CHECK, name="pytest"))

    def test_the_modules_are_forgotten_after_loading(self, tmp_path: Path) -> None:
        import sys

        load_engine_guardrails(tmp_path, write_package(tmp_path, OWN_CHECK))
        assert "own_guardrails" not in sys.modules and "own_guardrails.hybrid" not in sys.modules
