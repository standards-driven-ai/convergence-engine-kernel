"""Assumptions, objections and waivers: creating them, and lint's checks of them (guideline:assumptions-objections-and-waivers)."""

import datetime
from collections.abc import Callable
from pathlib import Path

import pytest

from convergence_engine_kernel.document_kinds import LocatedDocument, kernel_kinds, referenceable_uuid_versions
from convergence_engine_kernel.documents.cli import main as document_main
from convergence_engine_kernel.documents.create import create_assumption, create_objection, create_waiver
from convergence_engine_kernel.documents.guardrails_in_force import GuardrailInForce, by_slug, guardrails_in_force
from convergence_engine_kernel.errors import InvalidArgument, MalformedDocument
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.lint.checks import DocumentSummary, Vocabularies, check_document
from convergence_engine_kernel.lint.exception_checks import (
    Waiver,
    apply_waivers,
    check_assumption_gates,
    content_sha256,
    finding_fingerprint,
    read_waivers,
)
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.migrations import cli as migrate_cli
from convergence_engine_kernel.migrations.steps import migrated, pending_steps, steps_resolving_repository
from tests.conftest import check_ids, fixed_uuid
from tests.written_by_values import ENGINE_LEAD_UUID, MADE_BY_ENGINE_LEAD, MADE_BY_MEMBER, MEMBER

NO_LOSS = ["none"]

DAY = datetime.date(2026, 12, 8)
KERNEL_DECISION = "b499ba2b-011d-4832-8c2a-deb83085e136"  # a Decision the pinned kernel holds
KERNEL_BACKLOG_ITEM = "a2f3e875-c2d8-406d-93cb-8121208bebe8"
# An agent records an objection only for the member who raised it.
RAISED_BY_MEMBER = ("--raised-by", MEMBER, "--stated-at", "2026-12-08T12:00:00Z")
KERNEL_GUIDELINE = "1eb4b3e0-d182-4daf-90a5-63a09e7d92de"  # guideline:finding-context
MARK = "ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: waive-check, ratified_on: 2026-12-08}\n"
GUARDRAIL_UUID = fixed_uuid(90, 4)
GUARDRAIL_REFERENCE = f'{{document_kind: guardrail, document_uuid: {GUARDRAIL_UUID}, document_title: "House Style"}}'
KERNEL_GUARDRAIL_UUID = "858a7878-9979-4474-927f-dd6ae620d901"  # guardrail:hidden-choice, which the pinned kernel holds
KERNEL_GUARDRAIL_REFERENCE = f'{{document_kind: guardrail, document_uuid: {KERNEL_GUARDRAIL_UUID}, document_title: "Hidden Choice"}}'


def hold_guardrail(root: Path, slug: str = "house-style", title: str = "House Style") -> None:
    (root / "guardrails").mkdir(exist_ok=True)
    (root / "guardrails" / f"{slug}.md").write_text(
        f'---\nguardrail_uuid: {GUARDRAIL_UUID}\nguardrail_slug: {slug}\ntitle: "{title}"\n---\n\n# {title}\n', encoding="utf-8"
    )


def fields(path: Path) -> dict[str, object]:
    front_matter = split_front_matter(path.read_text(encoding="utf-8")).front_matter_text
    assert front_matter is not None
    parsed = parse_front_matter(front_matter).fields
    assert parsed is not None
    return dict(parsed)


class TestCreateAssumption:
    AT = datetime.datetime(2026, 12, 8, 23, 59, 30, 123456, tzinfo=datetime.UTC)

    def test_an_agents_assumption_is_stamped_to_the_second_and_names_its_definition_and_model(self, tmp_path: Path) -> None:
        path = create_assumption(
            tmp_path, self.AT, "pick-a-limit", "A limit of ten", "missing-requirement", MADE_BY_ENGINE_LEAD, losses_if_wrong=NO_LOSS
        )
        assert path == tmp_path / "assumptions/2026/12/2026-12-08-pick-a-limit.md"
        assert "assumed_at: 2026-12-08T23:59:30Z\n" in path.read_text()
        written = fields(path)
        assert written["gap_kind"] == "missing-requirement" and "assumed_on" not in written
        made_by = written["written_by"]
        assert isinstance(made_by, dict) and made_by["model"] == "claude-opus-5-5"
        assert made_by["agent_definition"]["document_uuid"] == ENGINE_LEAD_UUID and made_by["agent_definition"]["version"] == "v1"

    def test_the_slug_and_folder_take_the_utc_date_of_a_moment_given_in_another_zone(self, tmp_path: Path) -> None:
        evening_in_new_york = datetime.datetime(2026, 12, 31, 20, 0, tzinfo=datetime.timezone(datetime.timedelta(hours=-5)))
        path = create_assumption(
            tmp_path, evening_in_new_york, "pick-a-limit", "A limit", "missing-requirement", MADE_BY_MEMBER, losses_if_wrong=NO_LOSS
        )
        assert path == tmp_path / "assumptions/2027/01/2027-01-01-pick-a-limit.md"
        assert "assumed_at: 2027-01-01T01:00:00Z\n" in path.read_text()

    def test_a_members_assumption_names_the_member(self, tmp_path: Path) -> None:
        path = create_assumption(
            tmp_path, self.AT, "pick-a-limit", "A limit of ten", "unclear-standard", MADE_BY_MEMBER, losses_if_wrong=NO_LOSS
        )
        assert fields(path)["written_by"] == {"member_uuid": MEMBER}

    def test_a_moment_without_an_offset_is_refused(self, tmp_path: Path) -> None:
        with pytest.raises(InvalidArgument, match="offset"):
            create_assumption(
                tmp_path, datetime.datetime(2026, 12, 8, 12), "a", "A", "missing-requirement", MADE_BY_MEMBER, losses_if_wrong=NO_LOSS
            )

    def test_a_gap_kind_not_registered_is_refused(self, tmp_path: Path) -> None:
        with pytest.raises(InvalidArgument, match="gap-kinds"):
            create_assumption(tmp_path, self.AT, "pick-a-limit", "A limit of ten", "a-guess", MADE_BY_MEMBER, losses_if_wrong=NO_LOSS)


class TestCreateObjection:
    def test_an_objection_names_the_decision_with_its_kind_and_title(self, tmp_path: Path) -> None:
        path = create_objection(tmp_path, DAY, "look-again", "Look again", KERNEL_DECISION, MADE_BY_MEMBER)
        assert path == tmp_path / "objections/2026/12/2026-12-08-look-again.md"
        written = fields(path)
        objects_to = written["objects_to"]
        assert isinstance(objects_to, dict)
        assert objects_to["document_kind"] == "decision" and objects_to["document_uuid"] == KERNEL_DECISION
        assert str(objects_to["document_title"]).startswith("The two blind readers")
        assert written["written_by"] == {"member_uuid": MEMBER} and written["document_schema_version"] == 6

    @pytest.mark.parametrize("target", [KERNEL_BACKLOG_ITEM, "not-a-uuid", "00000000-0000-4000-8000-000000000000"])
    def test_only_a_change_or_a_decision_may_be_objected_to(self, tmp_path: Path, target: str) -> None:
        with pytest.raises(InvalidArgument, match="no Change or Decision"):
            create_objection(tmp_path, DAY, "look-again", "Look again", target, MADE_BY_MEMBER)


class TestCreateWaiver:
    def test_a_waiver_binds_the_files_content_and_one_finding(self, tmp_path: Path) -> None:
        (tmp_path / "notes.md").write_text("text\n", encoding="utf-8")
        path = create_waiver(tmp_path, DAY, "allow-it", "Allow it", "SECRET_SHAPE", "notes.md", "a secret's shape")
        written = fields(path)
        assert written["content_sha256"] == content_sha256("text\n")
        assert written["finding_fingerprint"] == finding_fingerprint("SECRET_SHAPE", "notes.md", "a secret's shape")
        assert written["waives_lint_check"] == "SECRET_SHAPE" and written["applies_to_path"] == "notes.md"
        assert "waives_guardrail" not in written and written["document_schema_version"] == 5

    def test_a_guardrail_is_named_by_a_reference_to_its_document(self, tmp_path: Path) -> None:
        (tmp_path / "notes.md").write_text("text\n", encoding="utf-8")
        hold_guardrail(tmp_path)
        path = create_waiver(tmp_path, DAY, "allow-it", "Allow it", "guardrail:house-style", "notes.md", "a choice")
        written = fields(path)
        assert written["waives_guardrail"] == {
            "document_kind": "guardrail",
            "document_uuid": GUARDRAIL_UUID,
            "document_title": "House Style",
        }
        assert "waives_lint_check" not in written
        assert written["finding_fingerprint"] == finding_fingerprint("guardrail:house-style", "notes.md", "a choice")

    def test_a_guardrail_the_pinned_kernel_holds_may_be_named(self, tmp_path: Path) -> None:
        (tmp_path / "notes.md").write_text("text\n", encoding="utf-8")
        path = create_waiver(tmp_path, DAY, "allow-it", "Allow it", "guardrail:hidden-choice", "notes.md", None)
        assert fields(path)["waives_guardrail"] == {
            "document_kind": "guardrail",
            "document_uuid": KERNEL_GUARDRAIL_UUID,
            "document_title": "Hidden Choice",
        }

    def test_a_slug_the_kernel_and_the_repository_both_hold_is_refused_as_ambiguous(self, tmp_path: Path) -> None:
        (tmp_path / "notes.md").write_text("text\n", encoding="utf-8")
        hold_guardrail(tmp_path, slug="hidden-choice", title="Hidden Choice")
        with pytest.raises(InvalidArgument, match="held by both kernel and repository, so which one it names is ambiguous"):
            create_waiver(tmp_path, DAY, "allow-it", "Allow it", "guardrail:hidden-choice", "notes.md", None)
        assert not (tmp_path / "waivers").exists()

    def test_without_a_finding_it_names_no_fingerprint(self, tmp_path: Path) -> None:
        (tmp_path / "notes.md").write_text("text\n", encoding="utf-8")
        path = create_waiver(tmp_path, DAY, "allow-it", "Allow it", "SECRET_SHAPE", "notes.md", None)
        assert "finding_fingerprint" not in fields(path)

    @pytest.mark.parametrize(
        "check, path, expected",
        [
            ("SECRET_SHAPE", "absent.md", "not a file"),
            ("SECRET_SHAPE", "/notes.md", "not a repository path"),
            ("guardrail:absent", "notes.md", "not a guardrail in force here"),
            ("NO_SUCH_CHECK", "notes.md", "neither a lint check"),
            ("WAIVER_LAPSED", "notes.md", "neither a lint check"),
        ],
    )
    def test_what_is_refused_writes_nothing(self, tmp_path: Path, check: str, path: str, expected: str) -> None:
        (tmp_path / "notes.md").write_text("text\n", encoding="utf-8")
        hold_guardrail(tmp_path)
        with pytest.raises(InvalidArgument, match=expected):
            create_waiver(tmp_path, DAY, "allow-it", "Allow it", check, path, None)
        assert not (tmp_path / "waivers").exists()


def summary(path: str, kind_name: str, slug: str = "2026-12-08-a") -> DocumentSummary:
    return DocumentSummary(path=path, kind_name=kind_name, cited_as=kind_name, slug=slug, document_uuid="u")


ASSUMPTION = "---\nassumption_uuid: u\n{extra}---\n\n# A\n"


class TestAssumptionGate:
    @pytest.mark.parametrize(
        "extra, count",
        [
            ("", 1),
            ("permitted_by: [{document_kind: decision, document_uuid: u, document_title: T}]\n", 0),
            ("ratified: {member_uuid: m}\n", 0),
        ],
    )
    def test_an_unaccepted_assumption_names_what_permitted_it(self, extra: str, count: int) -> None:
        text = ASSUMPTION.format(extra=extra)
        findings = check_assumption_gates([summary("a.md", "assumption"), summary("d.md", "decision")], lambda _path: text)
        assert [f.check_id for f in findings] == ["ASSUMPTION_GATE"] * count


TARGET = "notes.md"
TARGET_TEXT = "text\n"
WAIVES_SECRET_SHAPE = "waives_lint_check: SECRET_SHAPE\n"
WAIVES_HOUSE_STYLE = f"waives_guardrail: {GUARDRAIL_REFERENCE}\n"


def waiver_text(waives: str = WAIVES_SECRET_SHAPE, path: str = TARGET, digest: str | None = None, extra: str = MARK) -> str:
    digest = digest or content_sha256(TARGET_TEXT)
    return f"---\nwaiver_uuid: u\n{waives}applies_to_path: {path}\ncontent_sha256: {digest}\n{extra}---\n\n# W\n"


def guardrail_summary(slug: str = "house-style", document_uuid: str = GUARDRAIL_UUID, kind_name: str = "guardrail") -> DocumentSummary:
    return DocumentSummary(path=f"guardrails/{slug}.md", kind_name=kind_name, cited_as=kind_name, slug=slug, document_uuid=document_uuid)


def in_force(slug: str = "house-style", guardrail_uuid: str = GUARDRAIL_UUID, source: str = "repository") -> GuardrailInForce:
    return GuardrailInForce(slug, guardrail_uuid, "A Guardrail", source)


def waivers_of(
    text: str,
    target_text: str = TARGET_TEXT,
    held: tuple[DocumentSummary, ...] = (guardrail_summary(),),
    installed: tuple[DocumentSummary, ...] = (),
    guardrails: tuple[GuardrailInForce, ...] | None = None,
) -> tuple[list[Waiver], list[Finding]]:
    """`guardrails` in force default to the repository's own, `held`."""
    files = {"w.md": text, TARGET: target_text}
    local = [summary("w.md", "waiver", "2026-12-08-allow-it"), *held]
    known = {document.document_uuid: document for document in [*local, *installed]}
    if guardrails is None:
        guardrails = tuple(in_force(document.slug, document.document_uuid) for document in held if document.kind_name == "guardrail")
    return read_waivers(local, files.__getitem__, known, files.__contains__, by_slug(guardrails))


class TestWaivers:
    def test_a_signed_waiver_turns_the_finding_it_covers_into_a_notice(self) -> None:
        waivers, problems = waivers_of(waiver_text())
        covered = Finding("SECRET_SHAPE", TARGET, "a secret's shape")
        other_path = Finding("SECRET_SHAPE", "other.md", "a secret's shape")
        other_check = Finding("LINK_RESOLVES", TARGET, "a link")
        result = apply_waivers([covered, other_path, other_check], waivers)
        assert problems == []
        assert [f.check_id for f in result] == ["WAIVED", "SECRET_SHAPE", "LINK_RESOLVES"]
        assert "waiver:2026-12-08-allow-it" in result[0].message and "a secret's shape" in result[0].message

    def test_a_fingerprint_narrows_it_to_one_finding(self) -> None:
        fingerprint = finding_fingerprint("SECRET_SHAPE", TARGET, "one")
        waivers, _ = waivers_of(waiver_text(extra=MARK + f"finding_fingerprint: '{fingerprint}'\n"))
        result = apply_waivers([Finding("SECRET_SHAPE", TARGET, "one"), Finding("SECRET_SHAPE", TARGET, "two")], waivers)
        assert [f.check_id for f in result] == ["WAIVED", "SECRET_SHAPE"]

    def test_an_unsigned_waiver_covers_nothing(self) -> None:
        waivers, problems = waivers_of(waiver_text(extra=""))
        assert waivers == [] and problems == []

    def test_a_changed_file_lapses_the_waiver(self) -> None:
        waivers, problems = waivers_of(waiver_text(), target_text="edited\n")
        assert waivers == [] and [f.check_id for f in problems] == ["WAIVER_LAPSED"]

    def test_a_guardrail_waiver_covers_the_findings_reported_under_its_slug(self) -> None:
        waivers, problems = waivers_of(waiver_text(waives=WAIVES_HOUSE_STYLE))
        assert problems == [] and [waiver.check_id for waiver in waivers] == ["guardrail:house-style"]
        covered = Finding("guardrail:house-style", TARGET, "a choice")
        other_guardrail = Finding("guardrail:privacy-and-forbidden-names", TARGET, "a name")
        result = apply_waivers([covered, other_guardrail], waivers)
        assert [f.check_id for f in result] == ["WAIVED", "guardrail:privacy-and-forbidden-names"]

    def test_the_slug_is_read_from_the_guardrail_document_the_uuid_names(self) -> None:
        waivers, _ = waivers_of(waiver_text(waives=WAIVES_HOUSE_STYLE), held=(guardrail_summary(slug="renamed-choice"),))
        assert [waiver.check_id for waiver in waivers] == ["guardrail:renamed-choice"]

    @pytest.mark.parametrize("source", ["kernel", "module:shared-standards"])
    def test_a_guardrail_in_force_from_the_kernel_or_a_standard_module_may_be_waived(self, source: str) -> None:
        installed = guardrail_summary()
        waivers, problems = waivers_of(
            waiver_text(waives=WAIVES_HOUSE_STYLE), held=(), installed=(installed,), guardrails=(in_force(source=source),)
        )
        assert problems == [] and [waiver.check_id for waiver in waivers] == ["guardrail:house-style"]

    def test_a_guardrail_not_in_force_is_reported(self) -> None:
        known_elsewhere = guardrail_summary()
        waivers, problems = waivers_of(waiver_text(waives=WAIVES_HOUSE_STYLE), held=(), installed=(known_elsewhere,))
        assert waivers == [] and [f.check_id for f in problems] == ["WAIVER_TARGET"]
        assert "guardrail:house-style, which is not a guardrail in force here" in problems[0].message
        _, unresolved = waivers_of(waiver_text(waives=WAIVES_HOUSE_STYLE), held=())
        assert [f.check_id for f in unresolved] == ["WAIVER_TARGET"] and GUARDRAIL_UUID in unresolved[0].message

    def test_a_guardrail_whose_slug_another_in_force_holds_is_reported_as_ambiguous(self) -> None:
        both = (in_force(source="kernel", guardrail_uuid=fixed_uuid(92, 4)), in_force())
        waivers, problems = waivers_of(waiver_text(waives=WAIVES_HOUSE_STYLE), guardrails=both)
        assert waivers == [] and [f.check_id for f in problems] == ["WAIVER_TARGET"]
        assert "guardrail:house-style is held by both kernel and repository" in problems[0].message

    @pytest.mark.parametrize("waives", [WAIVES_SECRET_SHAPE.replace("SECRET_SHAPE", "WAIVER_LAPSED"), "waives_lint_check: WAIVED\n"])
    def test_a_check_no_waiver_may_cover_is_reported(self, waives: str) -> None:
        waivers, problems = waivers_of(waiver_text(waives=waives))
        assert waivers == [] and [f.check_id for f in problems] == ["WAIVER_TARGET"]

    def test_a_missing_file_is_reported(self) -> None:
        waivers, problems = waivers_of(waiver_text(path="absent.md"))
        assert waivers == [] and [f.check_id for f in problems] == ["WAIVER_TARGET"]

    @pytest.mark.parametrize(
        "text, held",
        [
            # each fault is its type's, reported once by FIELD_VALUE, REFERENCE_OBJECT or FIELDS_ALLOWED
            (waiver_text(waives="waives_lint_check: NO_SUCH_CHECK\n"), (guardrail_summary(),)),
            (waiver_text(path="/notes.md"), (guardrail_summary(),)),
            (waiver_text(digest="abc"), (guardrail_summary(),)),
            (waiver_text(digest="A" * 64), (guardrail_summary(),)),
            (waiver_text(extra=MARK + "finding_fingerprint: x\n"), (guardrail_summary(),)),
            (waiver_text(extra=MARK + "finding_fingerprint: '0123456789AB'\n"), (guardrail_summary(),)),
            (waiver_text(waives=""), (guardrail_summary(),)),
            (waiver_text(waives=WAIVES_SECRET_SHAPE + WAIVES_HOUSE_STYLE), (guardrail_summary(),)),
            (waiver_text(waives=WAIVES_HOUSE_STYLE.replace("document_kind: guardrail", "document_kind: decision")), (guardrail_summary(),)),
            (waiver_text(waives=WAIVES_HOUSE_STYLE), (guardrail_summary(kind_name="decision"),)),
        ],
    )
    def test_a_waiver_whose_fields_fail_their_types_covers_nothing_and_is_not_reported_again(
        self, text: str, held: tuple[DocumentSummary, ...]
    ) -> None:
        waivers, problems = waivers_of(text, held=held)
        assert waivers == [] and problems == []

    def test_the_waiver_checks_themselves_are_never_waived(self) -> None:
        waiver = Waiver("w.md", "2026-12-08-allow-it", "WAIVER_LAPSED", TARGET, None)
        lapsed = Finding("WAIVER_LAPSED", TARGET, "x")
        assert waiver.covers(lapsed) and apply_waivers([lapsed], [waiver]) == [lapsed]


WAIVER_KIND = kernel_kinds()["waiver"]
WAIVER_SLUG = "2026-12-08-allow-it"
WAIVER_HEADER = (
    f'waiver_uuid: {fixed_uuid(91, 4)}\nwaiver_slug: {WAIVER_SLUG}\ntitle: "Allow it"\ndocument_schema_version: 5\n'
    "scope: {scope_kind: repository-wide}\n"
    "waived_on: 2026-12-08\n"
)
WAIVER_BODY = "# Allow it\n\n## Finding\n\nA finding.\n\n## Reason\n\nA reason.\n"


def waiver_record_findings(fields_text: str) -> list[str]:
    text = f"---\n{WAIVER_HEADER}{fields_text}---\n\n{WAIVER_BODY}"
    located = LocatedDocument(kind=WAIVER_KIND, expected_slug=WAIVER_SLUG)
    result = check_document(
        f"waivers/2026/12/{WAIVER_SLUG}.md",
        located,
        text,
        Vocabularies({"scope-kinds": frozenset({"repository-wide"})}),
        referenceable_uuid_versions(kernel_kinds()),
    )
    return check_ids(result.findings)


class TestWaiverFieldTypes:
    """Each field of a waiver holds a value of its declared type (FIELD_VALUE), and exactly one names what it waives."""

    DIGEST = "0123456789abcdef" * 4
    VALID = f"applies_to_path: notes.md\ncontent_sha256: {DIGEST}\n"

    @pytest.mark.parametrize("waives", [WAIVES_SECRET_SHAPE, WAIVES_HOUSE_STYLE])
    def test_a_well_typed_waiver_passes(self, waives: str) -> None:
        assert waiver_record_findings(waives + self.VALID + "finding_fingerprint: '0123456789ab'\n") == []

    @pytest.mark.parametrize(
        "fields_text",
        [
            "waives_lint_check: NO_SUCH_CHECK\n" + VALID,
            "waives_lint_check: secret_shape\n" + VALID,
            WAIVES_SECRET_SHAPE + VALID.replace("notes.md", "/etc/notes.md"),
            WAIVES_SECRET_SHAPE + VALID.replace("notes.md", "../notes.md"),
            WAIVES_SECRET_SHAPE + VALID.replace("notes.md", "https://example.invalid/notes.md"),
            WAIVES_SECRET_SHAPE + VALID.replace("notes.md", "[notes.md]"),
            WAIVES_SECRET_SHAPE + VALID.replace(DIGEST, DIGEST.upper()),
            WAIVES_SECRET_SHAPE + VALID.replace(DIGEST, DIGEST[:-1]),
            WAIVES_SECRET_SHAPE + VALID + "finding_fingerprint: '0123456789AB'\n",
            WAIVES_SECRET_SHAPE + VALID + "finding_fingerprint: '0123456789abc'\n",
            WAIVES_SECRET_SHAPE + VALID + "finding_fingerprint: '0123456789ag'\n",
        ],
    )
    def test_a_value_not_of_its_type_is_a_field_value_finding(self, fields_text: str) -> None:
        assert waiver_record_findings(fields_text) == ["FIELD_VALUE"]

    @pytest.mark.parametrize("waives", ["", WAIVES_SECRET_SHAPE + WAIVES_HOUSE_STYLE])
    def test_exactly_one_field_names_what_is_waived(self, waives: str) -> None:
        assert waiver_record_findings(waives + self.VALID) == ["FIELDS_ALLOWED"]

    def test_a_guardrail_reference_names_only_a_guardrail(self) -> None:
        to_a_decision = WAIVES_HOUSE_STYLE.replace("document_kind: guardrail", "document_kind: decision")
        assert waiver_record_findings(to_a_decision + self.VALID) == ["REFERENCE_OBJECT"]

    def test_the_retired_field_is_not_allowed(self) -> None:
        assert "FIELDS_ALLOWED" in waiver_record_findings("waives_check: SECRET_SHAPE\n" + self.VALID)


V2_WAIVER = (
    "---\nwaiver_uuid: 00000000-0000-4000-8000-000000000081\nwaiver_slug: 2026-12-08-allow-it\ntitle: W\nrecord_schema_version: 2\n"
    "scope: repository\nwaived_on: 2026-12-08\nwaives_check: {check}\napplies_to_path: notes.md\n"
    f"content_sha256: {'0' * 64}\n---\n\n# W\n"
)
WAIVER_PATH = "waivers/2026/12/2026-12-08-allow-it.md"


def resolver(references: dict[str, str]) -> Callable[[str], str]:
    def resolve(guardrail_slug: str) -> str:
        if guardrail_slug not in references:
            raise MalformedDocument(f"no guardrail {guardrail_slug}")
        return references[guardrail_slug]

    return resolve


class TestWaiverMigration:
    """`waivers-name-what-they-waive`: waiver schema 2 to 3."""

    def test_a_lint_check_moves_to_waives_lint_check(self) -> None:
        after = migrated(WAIVER_PATH, V2_WAIVER.format(check="SECRET_SHAPE"))
        assert "waives_lint_check: SECRET_SHAPE\n" in after and "waives_check" not in after
        assert "document_schema_version: 5\n" in after  # and on to 5 by the later steps

    @pytest.mark.parametrize("written", ["guardrail:house-style", "'guardrail:house-style'", '"guardrail:house-style"'])
    def test_a_guardrail_resolves_to_a_reference_to_its_document_by_slug(self, written: str) -> None:
        steps = steps_resolving_repository(resolver({"house-style": GUARDRAIL_REFERENCE}), {})
        after = migrated(WAIVER_PATH, V2_WAIVER.format(check=written), steps)
        assert f"waives_guardrail: {GUARDRAIL_REFERENCE}\n" in after and "waives_check" not in after
        assert "document_schema_version: 5\n" in after
        assert pending_steps(WAIVER_PATH, after, steps) == []

    def test_lints_chain_leaves_a_guardrail_waiver_pending_and_unchanged(self) -> None:
        before = V2_WAIVER.format(check="'guardrail:house-style'")
        assert migrated(WAIVER_PATH, before) == before
        assert pending_steps(WAIVER_PATH, before) == ["waivers-name-what-they-waive"]

    @pytest.mark.parametrize("written", ["42", "[A, B]"])
    def test_a_value_naming_neither_is_refused(self, written: str) -> None:
        steps = steps_resolving_repository(resolver({"house-style": GUARDRAIL_REFERENCE}), {})
        with pytest.raises(MalformedDocument, match="neither a lint check nor guardrail"):
            migrated(WAIVER_PATH, V2_WAIVER.format(check=written), steps)

    def test_a_guardrail_its_resolver_refuses_is_refused(self) -> None:
        steps = steps_resolving_repository(resolver({"house-style": GUARDRAIL_REFERENCE}), {})
        with pytest.raises(MalformedDocument, match="no guardrail absent"):
            migrated(WAIVER_PATH, V2_WAIVER.format(check="'guardrail:absent'"), steps)

    def test_a_waiver_already_migrated_and_other_documents_are_left_alone(self) -> None:
        current = V2_WAIVER.format(check="x").replace("waives_check: x", "waives_lint_check: SECRET_SHAPE")
        current = current.replace("record_schema_version: 2\n", "document_schema_version: 5\n")
        current = current.replace("scope: repository\n", "scope: {scope_kind: repository-wide}\n")
        decision = "---\ndecision_uuid: u\nwaives_check: SECRET_SHAPE\n---\n"
        for text in (current, decision):
            assert pending_steps(WAIVER_PATH, text) == []

    def test_a_template_is_left_alone_by_the_waiver_step(self) -> None:
        before = V2_WAIVER.format(check="SECRET_SHAPE")
        # only the later rename of its version key
        assert pending_steps("templates/documents/waiver.template.md", before) == ["templates-name-documents-and-written-by"]

    @pytest.mark.parametrize("slug, reference", [("house-style", GUARDRAIL_REFERENCE), ("hidden-choice", KERNEL_GUARDRAIL_REFERENCE)])
    def test_engine_migrate_resolves_from_the_guardrails_in_force(self, tmp_path: Path, slug: str, reference: str) -> None:
        hold_guardrail(tmp_path)
        assert guardrails_in_force(tmp_path)[slug][0].reference_object() == reference
        waiver = tmp_path / WAIVER_PATH
        waiver.parent.mkdir(parents=True)
        waiver.write_text(V2_WAIVER.format(check=f"'guardrail:{slug}'"), encoding="utf-8")
        assert migrate_cli.main([str(tmp_path)]) == 0
        assert f"waives_guardrail: {reference}\n" in waiver.read_text(encoding="utf-8")

    def test_in_the_kernel_itself_its_guardrails_are_the_only_ones_in_force(self) -> None:
        kernel_root = Path(__file__).resolve().parents[1]
        in_force = guardrails_in_force(kernel_root, kernel_root=kernel_root)
        assert {holder.source for holders in in_force.values() for holder in holders} == {"kernel"}
        assert in_force["hidden-choice"][0].guardrail_uuid == KERNEL_GUARDRAIL_UUID and "registry" not in in_force

    def test_engine_migrate_refuses_a_slug_two_sources_hold(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        hold_guardrail(tmp_path, slug="hidden-choice", title="Hidden Choice")
        waiver = tmp_path / WAIVER_PATH
        waiver.parent.mkdir(parents=True)
        before = V2_WAIVER.format(check="'guardrail:hidden-choice'")
        waiver.write_text(before, encoding="utf-8")
        assert migrate_cli.main([str(tmp_path)]) == 2
        assert waiver.read_text(encoding="utf-8") == before
        assert "held by both kernel and repository" in capsys.readouterr().err

    def test_engine_migrate_fails_loud_on_a_guardrail_it_cannot_resolve_and_migrates_the_rest(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        unresolved = tmp_path / WAIVER_PATH
        unresolved.parent.mkdir(parents=True)
        before = V2_WAIVER.format(check="'guardrail:absent'")
        unresolved.write_text(before, encoding="utf-8")
        resolved = unresolved.with_name("2026-12-08-allow-that.md")
        resolved.write_text(V2_WAIVER.format(check="SECRET_SHAPE").replace("allow-it", "allow-that"), encoding="utf-8")
        assert migrate_cli.main([str(tmp_path)]) == 2
        assert unresolved.read_text(encoding="utf-8") == before
        assert "waives_lint_check: SECRET_SHAPE" in resolved.read_text(encoding="utf-8")
        assert f"{WAIVER_PATH}: not migrated" in capsys.readouterr().err


class TestCitesWhenCreated:
    """Every kind declaring a `cites_` field takes `--cites` when created, so the relationship is written where the context
    tool reads it."""

    @pytest.mark.parametrize(
        ("arguments", "field", "cited"),
        [
            (
                ["objection", "--slug", "look-again", "--title", "Look again", "--objects-to", KERNEL_DECISION, *RAISED_BY_MEMBER],
                "cites_decisions",
                KERNEL_DECISION,
            ),
            (["guideline", "--slug", "g", "--title", "G"], "cites_guidelines", KERNEL_GUIDELINE),
            (["member", "--slug", "m", "--title", "Reviewer"], None, None),
        ],
    )
    def test_the_cited_document_is_written_in_the_field_named_for_its_kind(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str], arguments: list[str], field: str | None, cited: str | None
    ) -> None:
        extra = ["--cites", cited] if cited else []
        assert document_main(["new", "--root", str(tmp_path), *arguments, *extra]) == 0
        written = fields(tmp_path / capsys.readouterr().out.strip())
        if field is None:
            assert not any(name.startswith("cites_") for name in written)
        else:
            entries = written[field]
            assert isinstance(entries, list) and [entry["document_uuid"] for entry in entries] == [cited]
            assert list(written)[-1] == field

    def test_a_change_is_cited_by_an_assumption_and_a_waiver(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        change = ["change", "--slug", "c", "--title", "C", "--concern", "privacy", "--no-select"]
        assert document_main(["new", "--root", str(tmp_path), *change]) == 0
        change_uuid = fields(tmp_path / capsys.readouterr().out.strip())["change_uuid"]
        (tmp_path / "notes.md").write_text("text\n", encoding="utf-8")
        for arguments in (
            ["assumption", "--slug", "a", "--title", "A", "--gap-kind", "missing-requirement", "--loss-if-wrong", "none"],
            ["waiver", "--slug", "w", "--title", "W", "--check", "SECRET_SHAPE", "--path", "notes.md"],
        ):
            assert document_main(["new", "--root", str(tmp_path), *arguments, "--cites", str(change_uuid)]) == 0
            written = fields(tmp_path / capsys.readouterr().out.strip())
            entries = written["cites_changes"]
            assert isinstance(entries, list) and [entry["document_uuid"] for entry in entries] == [change_uuid]

    def test_a_kind_it_declares_no_field_for_is_refused_and_nothing_is_written(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        arguments = ["objection", "--slug", "look-again", "--title", "Look again", "--objects-to", KERNEL_DECISION, *RAISED_BY_MEMBER]
        assert document_main(["new", "--root", str(tmp_path), *arguments, "--cites", KERNEL_BACKLOG_ITEM]) == 2
        assert "declares no cites_backlog_items" in capsys.readouterr().err
        assert not (tmp_path / "objections").exists()
