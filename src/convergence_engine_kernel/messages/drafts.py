"""A message drafted and not yet sent, kept in the engine's checkout between framing checks.

`.engine-signal/` is git-ignored working state: `drafts/{draft_uuid}.yaml` holds the draft, its revision and the
answers so far, and `drafts/{draft_uuid}.prompt.md` what a review agent is given when the check is owed to one. A draft
is removed when its message is sent.
"""

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import yaml

from convergence_engine_kernel.atomic_files import replace_atomically
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.messages.compose import FramingAnswer, MessageDraft
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

LOCAL_STATE = ".engine-signal"
DRAFTS = f"{LOCAL_STATE}/drafts"
OUTBOX = f"{LOCAL_STATE}/outbox"
AWAITING_REVIEW_AGENT = "awaiting-review-agent"  # the check is owed to a review agent in the session
AWAITING_REVISION = "awaiting-revision"  # the check answered no; the session revises the message


@dataclass(frozen=True)
class StoredDraft:
    draft_uuid: str
    draft: MessageDraft
    revision: int
    answers: tuple[FramingAnswer, ...]
    state: str


def draft_path(root: Path, draft_uuid: str) -> Path:
    if uuid_version(draft_uuid) is None:
        raise InvalidArgument(f"`{draft_uuid}` is not a draft's UUID, as send printed it")
    return root / DRAFTS / f"{draft_uuid}.yaml"


def prompt_path(root: Path, draft_uuid: str) -> Path:
    return root / DRAFTS / f"{draft_uuid}.prompt.md"


def save_draft(root: Path, stored: StoredDraft, prompt: str | None = None) -> None:
    data: dict[str, Any] = {
        "draft_uuid": stored.draft_uuid,
        "state": stored.state,
        "revision": stored.revision,
        "draft": {**asdict(stored.draft), "fields": dict(stored.draft.fields)},
        "answers": [asdict(answer) for answer in stored.answers],
    }
    replace_atomically(draft_path(root, stored.draft_uuid), yaml.safe_dump(data, sort_keys=False, allow_unicode=True))
    if prompt is not None:
        replace_atomically(prompt_path(root, stored.draft_uuid), prompt)


def load_draft(root: Path, draft_uuid: str) -> StoredDraft:
    path = draft_path(root, draft_uuid)
    if not path.is_file():
        raise InvalidArgument(f"no draft {draft_uuid} is waiting in {DRAFTS}; it was sent, or send never printed it")
    try:
        data = load_yaml(path.read_text(encoding="utf-8"))
        saved = data["draft"]
        draft = MessageDraft(
            str(saved["kind"]),
            {str(key): str(value) for key, value in saved["fields"].items()},
            str(saved["body"]),
            saved["ask"],
            saved["reply_to"],
        )
        answers = tuple(
            FramingAnswer(
                int(answer["revision"]), bool(answer["is_yes"]), str(answer["answered_by"]), str(answer["model"]), float(answer["seconds"])
            )
            for answer in data["answers"]
        )
        return StoredDraft(str(data["draft_uuid"]), draft, int(data["revision"]), answers, str(data["state"]))
    except (YAMLError, KeyError, TypeError, AttributeError, ValueError) as error:
        raise InvalidArgument(f"{path} cannot be read ({error}); send the message again as a new draft") from None


def remove_draft(root: Path, draft_uuid: str) -> None:
    draft_path(root, draft_uuid).unlink(missing_ok=True)
    prompt_path(root, draft_uuid).unlink(missing_ok=True)
