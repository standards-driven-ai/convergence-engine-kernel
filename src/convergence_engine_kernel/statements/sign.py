"""Writing and signing a member's statement for the request in the working tree (`engine-document sign-statement`).

The statement covers every document the request changes that needs this member's signature, with the digests of its
bytes at the merge base and on disk, and names the statement that last covered each one.
"""

import datetime
from collections.abc import Callable
from pathlib import Path

from convergence_engine_kernel.document_kinds import DocumentLocator
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.identity import mint_standing_uuid
from convergence_engine_kernel.review.git import WORKING_TREE, merge_base
from convergence_engine_kernel.statements.coverage import requirements
from convergence_engine_kernel.statements.gate import Members, bytes_at, changed_paths, last_statements, merged_statements
from convergence_engine_kernel.statements.model import (
    STATEMENTS_DIRECTORY,
    CoveredDocument,
    Statement,
    digest,
    render_statement,
    statement_path,
)
from convergence_engine_kernel.statements.signatures import sign_file


def sign_statement(
    root: Path,
    base: str,
    member_uuid: str,
    key_path: Path,
    kinds: DocumentLocator,
    members: Members,
    now: datetime.datetime,
    mint: Callable[[], str] = mint_standing_uuid,
) -> Path:
    """Write the member's statement for the working tree's request against `base`, sign it, and return its path."""
    start = merge_base(root, base, WORKING_TREE)
    paths = [change.path for change in changed_paths(root, start, WORKING_TREE) if not change.path.startswith(f"{STATEMENTS_DIRECTORY}/")]
    needed, _refused = requirements(
        paths, lambda path: bytes_at(root, start, path), lambda path: bytes_at(root, WORKING_TREE, path), kinds, members.roots
    )
    mine = sorted({requirement.path for requirement in needed if member_uuid in requirement.acceptable})
    if not mine:
        raise InvalidArgument(f"nothing in this request needs a statement from member {member_uuid}")
    previous = last_statements(merged_statements(root, start))
    statement = Statement(
        mint(),
        member_uuid,
        now.astimezone(datetime.UTC).replace(microsecond=0),
        tuple(
            CoveredDocument(path, digest(bytes_at(root, start, path)), digest(bytes_at(root, WORKING_TREE, path)), previous.get(path))
            for path in mine
        ),
    )
    target = root / statement_path(statement.statement_uuid, statement.made_at)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_statement(statement), encoding="utf-8")
    try:
        sign_file(target, key_path)
    except InvalidArgument:
        target.unlink()
        raise
    return target
