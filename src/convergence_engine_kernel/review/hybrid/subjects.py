"""Subjects: one state and the probes asked about it. Probes from any guardrail that share a state share one request,
since a request's state is billed once however many questions it carries."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from convergence_engine_kernel.review.hybrid.findings import Probe


@dataclass(frozen=True)
class Subject:
    key: str  # subjects with the same key carry the same state and are merged
    state: Mapping[str, object]
    probes: tuple[Probe, ...]


def merge_subjects(subjects: Iterable[Subject]) -> list[Subject]:
    merged: dict[str, Subject] = {}
    for subject in subjects:
        if not subject.probes:
            continue
        prior = merged.get(subject.key)
        merged[subject.key] = subject if prior is None else Subject(subject.key, prior.state, prior.probes + subject.probes)
    return list(merged.values())


def split_subject(subject: Subject, maximum_questions: int) -> list[Subject]:
    chunks = [subject.probes[start : start + maximum_questions] for start in range(0, len(subject.probes), maximum_questions)]
    return [Subject(f"{subject.key}#{number}", subject.state, chunk) for number, chunk in enumerate(chunks)]
