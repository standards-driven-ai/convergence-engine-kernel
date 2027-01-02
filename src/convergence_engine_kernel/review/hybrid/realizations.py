"""Choose the realization of `ClosedQuestionClient` that serves a closed-question model, and read its API key.

The one place that imports the provider realizations; every caller asks for a client by model ID. The key comes from
the environment, else from the git-ignored `.env` at the repository's main checkout; it is never written anywhere.
"""

import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.review.hybrid import typesafe
from convergence_engine_kernel.review.hybrid.closed_questions import ClosedQuestionClient

ENV_FILE = ".env"


@dataclass(frozen=True)
class ClosedQuestionRealization:
    serves: Callable[[str], bool]
    api_key_variable: str
    build_client: Callable[[str, str], ClosedQuestionClient]  # (api_key, model)


REALIZATIONS = (ClosedQuestionRealization(typesafe.serves, typesafe.API_KEY_VARIABLE, typesafe.build_client),)


def env_file_value(path: Path, name: str) -> str | None:
    if not path.is_file():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        key, separator, value = line.partition("=")
        if separator and key.strip().removeprefix("export ").strip() == name:
            return value.strip().strip("'\"") or None
    return None


def api_key(main_checkout: Path, variable: str) -> str:
    value = os.environ.get(variable) or env_file_value(main_checkout / ENV_FILE, variable)
    if not value:
        raise MalformedDocument(f"set {variable} in the environment or in {ENV_FILE} at the repository's main checkout")
    return value


def closed_question_client(main_checkout: Path, model: str) -> ClosedQuestionClient:
    for realization in REALIZATIONS:
        if realization.serves(model):
            return realization.build_client(api_key(main_checkout, realization.api_key_variable), model)
    raise MalformedDocument(f"no realization of ClosedQuestionClient serves the closed-question model {model!r}")
