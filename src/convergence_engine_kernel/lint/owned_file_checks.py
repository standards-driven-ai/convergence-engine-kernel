"""The files a record owns: those it lists in its `owned_files` field (artifact-types/registry.md § Content Uses the Record
Kinds). Only in a workspace: lint reads each listed file inside the record's folder as part of that record, not as content
outside the kinds, and reports a listed file outside it; in an official repository the list grants and checks nothing. A
listed file that does not exist is REF_RESOLVES, as for any `paths` field."""

from collections.abc import Iterable
from pathlib import PurePosixPath

from convergence_engine_kernel.lint.checks import RecordSummary
from convergence_engine_kernel.lint.findings import Finding

OWNED_FILES_FIELD = "owned_files"


def _owned_files_listed(summary: RecordSummary) -> list[str]:
    return [path for field_name, path in summary.stated_paths if field_name == OWNED_FILES_FIELD]


def _in_record_folder(summary: RecordSummary, path: str) -> bool:
    return path != summary.path and PurePosixPath(path).is_relative_to(PurePosixPath(summary.path).parent)


def check_owned_files_in_folder(records: Iterable[RecordSummary]) -> list[Finding]:
    """Each file a record lists in `owned_files` sits inside the record's folder (OWNED_FILE_IN_FOLDER)."""
    return [
        Finding(
            "OWNED_FILE_IN_FOLDER",
            summary.path,
            f"{OWNED_FILES_FIELD}: `{path}` is not inside the record's folder, `{PurePosixPath(summary.path).parent}/`",
        )
        for summary in records
        for path in _owned_files_listed(summary)
        if not _in_record_folder(summary, path)
    ]


def owned_file_paths(records: Iterable[RecordSummary]) -> frozenset[str]:
    """Every file a record lists in `owned_files` that sits inside its folder. Only a workspace reads them as the record's."""
    return frozenset(path for summary in records for path in _owned_files_listed(summary) if _in_record_folder(summary, path))
