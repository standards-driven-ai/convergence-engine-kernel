"""Pure checks over the text of any scanned file: forbidden terms, secrets, links, prose citations and bare slugs."""

import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from posixpath import dirname, join, normpath

from convergence_engine_kernel.lint.checks import ForbiddenTerm, RecordSummary
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.markdown import numbered_lines_outside_fences

SECRET_PATTERNS = {
    "private key block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "AWS access key ID": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
    "Slack token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b"),
    "API secret key": re.compile(r"\bsk-[A-Za-z0-9_-]{32,}\b"),
}
CITATION_TOKEN = re.compile(r"^([a-z][a-z0-9-]*):([a-z0-9][a-z0-9.-]*)$")
_LINK = re.compile(r"\]\(([^)\s]+)\)")
_EXTERNAL_LINK_PREFIXES = ("http://", "https://", "mailto:", "#")
_DATE = r"\d{4}-\d{2}-\d{2}"
# A date right after a citation: "(2026-11-25)", "(read 2026-11-25)", ", read 2026-11-25" or ", 2026-11-25",
# optionally after a cited section ("§ Decision (2026-11-25)").
_DATE_BESIDE = rf"(?:\s*§\s*[A-Za-z][\w' -]*?)?(?:\s*\(\s*(?:read\s+)?{_DATE}\s*\)|,?\s+read\s+{_DATE}|,\s*{_DATE}\b)"
_REFERENCE_OBJECT = r"\{record_kind:[^{}]*\}"


@dataclass(frozen=True)
class CitationIndex:
    """What a prose citation `kind:slug` may name: current slugs, retired records, and pending citations."""

    prefixes: frozenset[str]
    current: frozenset[tuple[str, str]]
    retired: frozenset[tuple[str, str]]
    pending: frozenset[tuple[str, str]]

    def pattern(self) -> re.Pattern[str]:
        alternatives = "|".join(sorted(map(re.escape, self.prefixes)))
        return re.compile(rf"`({alternatives}):([a-z0-9][a-z0-9.-]*)`")

    def dated_pattern(self) -> re.Pattern[str]:
        alternatives = "|".join(sorted(map(re.escape, self.prefixes)))
        return re.compile(rf"(?:`(?:{alternatives}):[a-z0-9][a-z0-9.-]*`|{_REFERENCE_OBJECT}){_DATE_BESIDE}")


def build_citation_index(
    prefixes: Iterable[str],
    records: Iterable[RecordSummary],
    retired: Iterable[tuple[str, str]] = (),
    pending: Iterable[tuple[str, str]] = (),
) -> CitationIndex:
    current = frozenset((summary.cited_as, summary.slug) for summary in records)
    return CitationIndex(frozenset(prefixes), current, frozenset(retired), frozenset(pending))


def check_prose_citations(path: str, text: str, index: CitationIndex) -> list[Finding]:
    """Every backticked `kind:slug` of a known kind names a record, a retired record, or a pending citation."""
    if not index.prefixes:
        return []
    pattern = index.pattern()
    findings: list[Finding] = []
    for line_number, line in numbered_lines_outside_fences(text):
        for match in pattern.finditer(line):
            cited = (match.group(1), match.group(2))
            if cited in index.current or cited in index.retired or cited in index.pending:
                continue
            findings.append(
                Finding("REF_RESOLVES", f"{path}:{line_number}", f"`{cited[0]}:{cited[1]}` names no record here or in the pinned kernel")
            )
    return findings


def check_dates_beside_references(path: str, text: str, index: CitationIndex) -> list[Finding]:
    """A citation of a record carries no date: the record holds its own (artifact-types/registry.md § Citing Sources)."""
    if not index.prefixes:
        return []
    pattern = index.dated_pattern()
    return [
        Finding("DATE_BESIDE_REFERENCE", f"{path}:{line_number}", "a date beside a record citation; the record carries its own date")
        for line_number, line in numbered_lines_outside_fences(text)
        for _ in pattern.finditer(line)
    ]


_BACKTICKED = re.compile(r"`([a-z0-9][a-z0-9.-]*)`")


@dataclass(frozen=True)
class SlugIndex:
    """What a bare slug may be mistaken for: each record slug's citation forms, and the backticked words that are not citations."""

    cited_forms: Mapping[str, tuple[str, ...]]  # slug -> each `kind:slug` it names, sorted
    ordinary: frozenset[str]  # vocabulary values, field names and configuration keys that may equal a slug


def build_slug_index(records: Iterable[RecordSummary], ordinary: Iterable[str]) -> SlugIndex:
    forms: dict[str, set[str]] = {}
    for summary in records:
        forms.setdefault(summary.slug, set()).add(f"{summary.cited_as}:{summary.slug}")
    return SlugIndex({slug: tuple(sorted(cited)) for slug, cited in forms.items()}, frozenset(ordinary))


def check_bare_slugs(path: str, text: str, index: SlugIndex) -> list[Finding]:
    """A backticked word in prose that is a record's slug, without its kind, is a citation missing its `kind:` prefix."""
    findings: list[Finding] = []
    for line_number, line in numbered_lines_outside_fences(text):
        for match in _BACKTICKED.finditer(line):
            slug = match.group(1)
            cited_forms = index.cited_forms.get(slug)
            if cited_forms is None or slug in index.ordinary:
                continue
            forms = " or ".join(f"`{form}`" for form in cited_forms)
            findings.append(
                Finding("BARE_SLUG", f"{path}:{line_number}", f"`{slug}` is a record's slug without its kind; cite it as {forms}")
            )
    return findings


def check_stale_pending(pending: Iterable[tuple[str, str]], index: CitationIndex, config_path: str) -> list[Finding]:
    """A pending citation is listed only until its record exists."""
    return [
        Finding("REF_RESOLVES", config_path, f"pending citation `{prefix}:{slug}` now resolves; remove it from pending_citations")
        for prefix, slug in sorted(pending)
        if (prefix, slug) in index.current
    ]


def check_links(path: str, text: str, exists: Callable[[str], bool]) -> list[Finding]:
    """Every relative Markdown link names a file or directory that exists."""
    findings: list[Finding] = []
    base = dirname(path)
    for line_number, line in numbered_lines_outside_fences(text):
        for match in _LINK.finditer(line):
            target = match.group(1)
            if target.startswith(_EXTERNAL_LINK_PREFIXES):
                continue
            target_path = target.split("#", 1)[0]
            if target_path and not exists(normpath(join(base, target_path))):
                findings.append(Finding("LINK_RESOLVES", f"{path}:{line_number}", f"link target `{target}` does not exist"))
    return findings


_OWN_REPOSITORY = r"standards-driven-ai/(?:convergence-engine-[a-z0-9-]+|[a-z0-9-]+-convergence-engine)/"
# A web URL to a file in one of the Standards-Driven AI repositories (the kernel, an engine, the standards repository), by
# the code host that serves them (`code_host` in .engine-lint.yaml): a file, tree or raw view. The repository's own URL stays
# lawful, since a dependency is fetched from it. A host is added here with its views, and its value in its registry row.
OWN_FILE_WEB_VIEWS = {
    "github.com": re.compile(
        rf"https?://(?:github\.com/{_OWN_REPOSITORY}(?:blob|tree|raw)/|raw\.githubusercontent\.com/{_OWN_REPOSITORY})\S*"
    ),
}
DEFAULT_CODE_HOST = "github.com"


def check_own_files_cited_by_path(path: str, text: str, code_host: str = DEFAULT_CODE_HOST) -> list[Finding]:
    """OWN_FILE_BY_PATH. A file of the kernel, an engine or the standards repository is cited by repository and path, never
    by web URL on the code host that serves them (decision:2026-12-28-our-own-files-are-cited-by-repository-and-path)."""
    web_views = OWN_FILE_WEB_VIEWS[code_host]
    return [
        Finding(
            "OWN_FILE_BY_PATH",
            f"{path}:{line_number}",
            f"`{match.group(0)}` names one of our own files by web URL; cite the repository's name and the file's path in it",
        )
        for line_number, line in enumerate(text.splitlines(), start=1)
        for match in web_views.finditer(line)
    ]


def check_secrets(path: str, text: str) -> list[Finding]:
    findings: list[Finding] = []
    for label, pattern in SECRET_PATTERNS.items():
        match = pattern.search(text)
        if match:
            line_number = text.count("\n", 0, match.start()) + 1
            findings.append(Finding("SECRET_SHAPE", f"{path}:{line_number}", f"looks like a {label}; secrets are never committed"))
    return findings


def check_forbidden_terms(path: str, text: str, terms: list[ForbiddenTerm]) -> list[Finding]:
    findings: list[Finding] = []
    for forbidden in terms:
        pattern = re.compile(rf"\b{re.escape(forbidden.term)}", re.IGNORECASE)
        if not pattern.search(text):
            continue
        for line_number, line in enumerate(text.splitlines(), start=1):
            if pattern.search(line):
                findings.append(
                    Finding("FORBIDDEN_TERM", f"{path}:{line_number}", f"`{forbidden.term}` is not used; say {forbidden.say_instead}")
                )
    return findings
