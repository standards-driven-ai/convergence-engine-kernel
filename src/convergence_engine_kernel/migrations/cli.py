"""engine-migrate: bring a repository's machine-read files to the shape the pinned kernel reads.

Run when the kernel pin moves, as one Change marked as a correction. First it moves documents whose kind's home changed,
rewriting every reference to them (migrations/moves.py); then it brings each file to its kind's current shape
(migrations/steps.py). `--check` changes nothing and exits 1 when a file is still in an older shape or home. Running it
twice changes nothing.

A citation's retired read-at commit (`read_at_commit`, its own or the result's) becomes the version it named, `v{n}`,
read from the version index; one it cannot tell (a document held elsewhere, a commit off the line) is left and reported.

`--renumber-citations` moves each citation's version to the count of states (guideline:versioning § A Document's Number,
rule 7): run once, in the pull request that moves the pin to a kernel counting states.

`--number-pending-citations` also writes `v{n}` for each pending version `v{base}+{tag}` whose Change has reached the
default branch (`engine-versions number-citations`; guideline:versioning § Citations). It is off by default. It stands
for a setting until the unified settings land, and moves there then.
"""

import argparse
import functools
import os
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from convergence_engine_kernel.atomic_files import replace_atomically
from convergence_engine_kernel.document_kinds import DocumentKind, accepted_declarations, repository_declaration
from convergence_engine_kernel.documents.guardrails_in_force import GuardrailsBySlug, guardrail_slug_problem, guardrails_in_force
from convergence_engine_kernel.errors import KernelError, MalformedDocument
from convergence_engine_kernel.group_configuration.reading import is_workspace_repository
from convergence_engine_kernel.lint.module_checks import module_identity
from convergence_engine_kernel.migrations.moves import (
    DECISION_MONTH_FOLDERS,
    KIND_DECLARATIONS_NAMED_DOCUMENT_KINDS,
    decision_moves,
    kind_declaration_moves,
    text_after_moves,
)
from convergence_engine_kernel.migrations.steps import (
    DOCUMENTS_NAME_DOCUMENTS_AND_WRITERS,
    STEPS,
    AttestedForm,
    Backfill,
    MigrationStep,
    migrated,
    migrated_paths,
    pending_steps,
    reads,
    steps_resolving_repository,
)
from convergence_engine_kernel.modules.manifest import MANIFEST_FILE
from convergence_engine_kernel.versions.index import refresh
from convergence_engine_kernel.versions.numbering import (
    has_read_points,
    merged_number,
    number_at_commit,
    number_citations,
    numbers_now,
    renumbered_text,
    versioned_text,
)

# Never the repository's own: git's data, environments, caches, Claude Code's files, and standard modules fetched into the cache.
SKIPPED_DIRECTORIES = frozenset({".git", ".venv", ".uv-cache", ".claude", "__pycache__", ".engine-modules"})


def _all_files(root: Path) -> list[str]:
    found: list[str] = []
    for directory, subdirectories, file_names in os.walk(root):
        subdirectories[:] = [name for name in subdirectories if name not in SKIPPED_DIRECTORIES]
        relative = Path(directory).relative_to(root)
        found.extend((relative / name).as_posix() for name in file_names)
    return sorted(found)


def _text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return None


ATTESTATIONS_DIRECTORY = "attestations"


def attestation_backfill(root: Path) -> Backfill | None:
    """What the repository's attestation states made its documents, for the step that fills `written_by`; None where it
    holds none. Two attestations stating it cannot both apply, so that is refused, as is one whose groups are not each an
    agent form with the documents it applies to (`artifact-types/registry.md` § What Made a Document)."""
    from convergence_engine_kernel.documents.written_by import (
        ATTESTATION_KIND,
        STATES_WRITTEN_BY_FIELD,
        attested_groups,
        reference_flow,
    )
    from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter

    directory = root / ATTESTATIONS_DIRECTORY
    found: list[Backfill] = []
    for path in sorted(directory.glob("*.md")) if directory.is_dir() else []:
        # Read in the current keys, so an attestation not yet migrated still gives what the chain fills from it.
        current = DOCUMENTS_NAME_DOCUMENTS_AND_WRITERS.migrate(path.read_text(encoding="utf-8"))
        front_matter = split_front_matter(current).front_matter_text
        fields = (parse_front_matter(front_matter).fields if front_matter is not None else None) or {}
        groups, problems = attested_groups(fields.get(STATES_WRITTEN_BY_FIELD))
        forms = [_attested_form(group.written_by) for group in groups]
        if problems or any(form is None for form in forms):
            detail = "; ".join(problems) or "each group's written_by is an agent form: agent_definition, model, harness and effort"
            raise MalformedDocument(f"{path.relative_to(root)}: {detail}")
        by_document = {
            uuid: form for group, form in zip(groups, forms, strict=True) if group.document_uuids for uuid in group.document_uuids
        }
        remaining = next((form for group, form in zip(groups, forms, strict=True) if group.document_uuids is None), None)
        attested = reference_flow(ATTESTATION_KIND, fields["attestation_uuid"], fields["title"])
        found.append(Backfill(fields["attestation_uuid"], attested, {u: f for u, f in by_document.items() if f is not None}, remaining))
    if len(found) > 1:
        raise MalformedDocument(f"{ATTESTATIONS_DIRECTORY}/ holds {len(found)} attestations of what made its documents; one applies")
    return found[0] if found else None


def _attested_form(stated: Mapping[str, Any]) -> AttestedForm | None:
    """A group's agent form as the step writes it, or None where it lacks a key of the agent form."""
    from convergence_engine_kernel.documents.written_by import reference_flow

    cited = stated.get("agent_definition")
    if not isinstance(cited, Mapping) or not {"model", "harness", "effort"} <= set(stated):
        return None
    definition = reference_flow(cited["document_kind"], cited["document_uuid"], cited["document_title"], cited.get("version"))
    pairs = f"agent_definition: {definition}, model: {stated['model']}, harness: {stated['harness']}, effort: {stated['effort']}"
    engine = stated.get("engine_uuid")
    return AttestedForm(pairs, engine if isinstance(engine, str) else None)


def _held_standard_modules(root: Path) -> dict[str, str]:
    """The UUID of each standard module the repository holds, by slug, which the scope step resolves a module's documents by.
    Two modules sharing a slug cannot tell their documents apart, so that is refused."""
    found: dict[str, str] = {}
    for name in _all_files(root):
        if Path(name).name != MANIFEST_FILE or "/" not in name:
            continue
        identity = module_identity((root / name).read_text(encoding="utf-8"), str(Path(name).parent))
        if not identity.standard_module_uuid:
            continue
        if found.get(identity.standard_module_slug, identity.standard_module_uuid) != identity.standard_module_uuid:
            raise MalformedDocument(f"two standard modules here are both `{identity.standard_module_slug}`; give each its own slug")
        found[identity.standard_module_slug] = identity.standard_module_uuid
    return found


def own_kinds(root: Path) -> dict[str, DocumentKind]:
    """The kinds the repository declares in its own root `document-kinds.yaml`, by name: none where it declares none, or
    where its declaration breaks a rule, which lint reports (EXTENSION_DECLARATION)."""
    declaration = repository_declaration(root)
    if declaration is None:
        return {}
    kinds, taken = accepted_declarations([], [declaration])
    names = {kind["name"] for kind in declaration.kinds} if taken else set()
    return {kind.name: kind for kind in kinds.kinds if kind.name in names}


def _own_steps_pending(name: str, text: str, kernel_steps: tuple[MigrationStep, ...], own_steps: tuple[MigrationStep, ...]) -> list[str]:
    """The steps for the repository's own kinds a file still needs once the kernel's have run, found without running
    them, so a document they would refuse is still listed under `--check`."""
    after_kernel = migrated(name, text, kernel_steps)
    return [step.step_slug for step in own_steps if reads(step, name) and step.in_old_shape(after_kernel)]


def _move_documents(root: Path, paths: list[str], check: bool) -> int:
    """Move each document whose home changed and rewrite every reference to it; the number of documents still to move."""
    decisions = decision_moves(paths, lambda name: (root / name).read_text(encoding="utf-8"))
    declarations = kind_declaration_moves(paths)
    moves = decisions + declarations
    if check:
        for move in moves:
            slug = DECISION_MONTH_FOLDERS if move in decisions else KIND_DECLARATIONS_NAMED_DOCUMENT_KINDS
            print(f"engine-migrate: {move.old_path} needs {slug} (to {move.new_path})")
        return len(moves)
    if not moves:
        return 0
    for name in paths:
        text = _text(root / name)
        if text is None:
            continue
        new_name, new_text = text_after_moves(name, text, moves)
        if new_name != name:
            (root / new_name).parent.mkdir(parents=True, exist_ok=True)
            replace_atomically(root / new_name, new_text)
            (root / name).unlink()
        elif new_text != text:
            replace_atomically(root / name, new_text)
    if decisions:
        print(f"engine-migrate: {len(decisions)} document(s) moved by {DECISION_MONTH_FOLDERS}, and every reference to them rewritten")
    if declarations:
        print(
            f"engine-migrate: {len(declarations)} kinds declaration(s) renamed by {KIND_DECLARATIONS_NAMED_DOCUMENT_KINDS}, "
            "and every mention of the old name rewritten"
        )
    return len(moves)


def _version_read_points(root: Path, check: bool) -> int:
    """Each retired read-at commit turned into the version it named (or, with `check`, the files still holding one)."""
    markdown = [path for path in _all_files(root) if path.endswith(".md")]
    holding = [path for path in markdown if has_read_points((root / path).read_text(encoding="utf-8"))]
    if not holding:
        return 0
    if check:
        for relative in holding:
            print(f"engine-migrate: {relative} needs its read_at_commit turned into versions")
        return len(holding)
    number_at = number_at_commit(refresh(root, None), root)
    for relative in holding:
        found = versioned_text((root / relative).read_text(encoding="utf-8"), number_at)
        if found.rewritten:
            replace_atomically(root / relative, found.text)
        left = f"; {found.unresolved} left to do by hand (a document held elsewhere, or a commit off the line)" if found.unresolved else ""
        print(f"engine-migrate: {relative}: {found.rewritten} read_at_commit turned into versions{left}")
    return len(holding)


def _number_pending_citations(root: Path, check: bool) -> int:
    """Pending citation versions whose Change has merged, numbered (or only counted, with `check`)."""
    index = refresh(root, None)
    found = number_citations(root, _all_files(root), merged_number(index), write=not check)
    for relative, count in found.items():
        print(f"engine-migrate: {relative} {'needs' if check else 'applied'} {count} pending citation version(s) numbered")
    return len(found)


def _renumber_citations(root: Path, check: bool) -> int:
    """Each citation's version moved to the count of states (or, with `check`, the files that would change)."""
    number_now = numbers_now(refresh(root, None))
    changed = 0
    for relative in (path for path in _all_files(root) if path.endswith(".md")):
        text = _text(root / relative)
        found = renumbered_text(text, number_now) if text is not None else None
        if found is None or not found.rewritten:
            continue
        changed += 1
        if not check:
            replace_atomically(root / relative, found.text)
        print(f"engine-migrate: {relative} {'needs' if check else 'applied'} {found.rewritten} citation version(s) renumbered")
    return changed


def _guardrail_reference(guardrail_slug: str, in_force: GuardrailsBySlug) -> str:
    """The reference object of the one guardrail in force a waiver's `guardrail:{slug}` names; refused when none or two do."""
    problem = guardrail_slug_problem(guardrail_slug, in_force)
    if problem is not None:
        raise MalformedDocument(f"waives_check names {problem}; correct the waiver, then migrate again")
    return in_force[guardrail_slug][0].reference_object()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="engine-migrate", description="Bring machine-read files to the pinned kernel's shapes.")
    parser.add_argument("root", nargs="?", default=".", help="the repository root (default: the current directory)")
    parser.add_argument("--check", action="store_true", help="change nothing; exit 1 when a file is in an older shape")
    parser.add_argument(
        "--number-pending-citations",
        action="store_true",
        help="also write v{n} for each pending citation version whose Change has merged (default: off)",
    )
    parser.add_argument(
        "--renumber-citations",
        action="store_true",
        help="move each citation's version to the count of states, once, at the pin move that brings it (default: off)",
    )
    arguments = parser.parse_args(argv)
    root = Path(arguments.root).resolve()
    outstanding = _move_documents(root, _all_files(root), arguments.check)
    try:
        outstanding += _version_read_points(root, arguments.check)
        if arguments.renumber_citations:
            outstanding += _renumber_citations(root, arguments.check)
        if arguments.number_pending_citations:
            outstanding += _number_pending_citations(root, arguments.check)
    except KernelError as error:
        print(f"engine-migrate: {error}", file=sys.stderr)
        return 2
    # Read only when a waiver names a guardrail: gathering them loads the selected standard modules.
    in_force = functools.cache(lambda: guardrails_in_force(root))
    try:
        standard_modules = _held_standard_modules(root)
        backfill = attestation_backfill(root)
    except KernelError as error:
        print(f"engine-migrate: {error}", file=sys.stderr)
        return 2
    steps = steps_resolving_repository(
        lambda guardrail_slug: _guardrail_reference(guardrail_slug, in_force()),
        standard_modules,
        backfill,
        own_kinds(root),
        is_workspace_repository(root),
    )
    refused = 0
    for name in migrated_paths(_all_files(root), steps):
        text = (root / name).read_text(encoding="utf-8")
        # The repository's own chain finds what a file needs, so a step that depends on the repository is counted too.
        kernel_steps, own_steps = steps[: len(STEPS)], steps[len(STEPS) :]
        try:
            needed = pending_steps(name, text, kernel_steps) + _own_steps_pending(name, text, kernel_steps, own_steps)
            if needed and not arguments.check:
                replace_atomically(root / name, migrated(name, text, steps))
        except KernelError as error:
            refused += 1
            outstanding += 1
            print(f"engine-migrate: {name}: not migrated: {error}", file=sys.stderr)
            continue
        if not needed:
            continue
        outstanding += 1
        print(
            f"engine-migrate: {name} needs {', '.join(needed)}"
            if arguments.check
            else f"engine-migrate: {name}: applied {', '.join(needed)}"
        )
    if arguments.check:
        return 1 if outstanding else 0
    if refused:
        print(f"engine-migrate: {refused} file(s) could not be migrated; the others were", file=sys.stderr)
        return 2
    print(f"engine-migrate: {outstanding} file(s) migrated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
