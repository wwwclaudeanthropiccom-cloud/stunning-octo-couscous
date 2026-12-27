"""Atlas reflection engine: auditable internal dialogue and learning journal.

The dialogue is generated from explicit inputs and deterministic prompts. It is
not a report of subjective experience and does not establish consciousness.
Only non-sensitive, intentionally supplied records should be persisted.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class ReflectionInput:
    topic: str
    conclusion: str
    supporting_evidence: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    confidence: float = 0.5
    known_limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.topic.strip() or not self.conclusion.strip():
            raise ValueError("topic and conclusion must not be empty")
        if not math.isfinite(self.confidence) or not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be a finite value from 0 to 1")


@dataclass(frozen=True)
class Reflection:
    topic: str
    initial_conclusion: str
    confidence: float
    supporting_evidence: tuple[str, ...]
    assumptions: tuple[str, ...]
    counterquestions: tuple[str, ...]
    alternative_explanations: tuple[str, ...]
    falsification_test: str
    limitations: tuple[str, ...]
    reviewed_at: str = field(default_factory=_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class JournalEntry:
    kind: str
    topic: str
    note: str
    source: str
    created_at: str = field(default_factory=_now)

    def __post_init__(self) -> None:
        allowed = {"reflection", "mistake", "correction", "lesson", "outcome"}
        if self.kind not in allowed:
            raise ValueError(f"kind must be one of {sorted(allowed)}")
        if not all(value.strip() for value in (self.topic, self.note, self.source)):
            raise ValueError("topic, note, and source must not be empty")


@dataclass(frozen=True)
class PredictionOutcome:
    label: str
    confidence: float
    predicted_positive: bool
    actual_positive: bool
    recorded_at: str = field(default_factory=_now)

    def __post_init__(self) -> None:
        if not self.label.strip():
            raise ValueError("label must not be empty")
        if not math.isfinite(self.confidence) or not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be a finite value from 0 to 1")


class JsonlJournal:
    """Append-only local journal. Caller is responsible for access controls/backups."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def append(self, entry: JournalEntry | PredictionOutcome | Reflection) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = asdict(entry)
        payload["record_type"] = type(entry).__name__
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")
            stream.flush()

    def read_all(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        rows = []
        with self.path.open("r", encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, start=1):
                if not line.strip():
                    continue
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        f"Invalid journal JSON on line {line_number}"
                    ) from exc
        return rows


class ReflectionEngine:
    """Creates a structured challenge dialogue from a stated conclusion."""

    BASE_QUESTIONS = (
        "What observation would show that this conclusion is wrong?",
        "Which premise is least directly supported by evidence?",
        "Could the evidence have another plausible explanation?",
        "What important perspective or affected party is missing?",
    )

    def reflect(self, item: ReflectionInput) -> Reflection:
        questions = list(self.BASE_QUESTIONS)
        if not item.supporting_evidence:
            questions.insert(0, "There is no cited supporting evidence; what is the source?")
        if item.assumptions:
            questions.append("Which assumption can be independently checked first?")
        if item.confidence >= 0.8:
            questions.append("Is the high confidence justified by independent evidence?")
        elif item.confidence <= 0.3:
            questions.append("What additional evidence would meaningfully reduce uncertainty?")

        alternatives = (
            "The observation may be incomplete or incorrectly interpreted.",
            "A different cause may produce the same observed result.",
            "The conclusion may be partly correct but too broad for the available evidence.",
        )
        test = (
            "Predefine an observable result that would contradict the conclusion; "
            "collect evidence from an independent source; then compare the result "
            "with the prediction without changing the success criterion afterward."
        )
        return Reflection(
            topic=item.topic,
            initial_conclusion=item.conclusion,
            confidence=item.confidence,
            supporting_evidence=item.supporting_evidence,
            assumptions=item.assumptions,
            counterquestions=tuple(questions),
            alternative_explanations=alternatives,
            falsification_test=test,
            limitations=item.known_limitations,
        )

    def dialogue(self, reflection: Reflection) -> list[dict[str, str]]:
        """Return a visible, inspectable inner-dialogue transcript."""
        return [
            {"speaker": "Atlas / proposal", "text": reflection.initial_conclusion},
            {
                "speaker": "Atlas / challenger",
                "text": "What might make this conclusion mistaken?",
            },
            *[
                {"speaker": "Atlas / challenger", "text": question}
                for question in reflection.counterquestions
            ],
            {
                "speaker": "Atlas / alternative view",
                "text": " ".join(reflection.alternative_explanations),
            },
            {
                "speaker": "Atlas / next test",
                "text": reflection.falsification_test,
            },
            {
                "speaker": "Atlas / uncertainty",
                "text": (
                    f"Current stated confidence: {reflection.confidence:.2f}. "
                    "This is an estimate to evaluate, not a calibrated probability "
                    "unless validated against outcomes."
                ),
            },
        ]


class ConfidenceTracker:
    """Tracks binary forecast calibration using Brier score and reliability bins."""

    def __init__(self, journal: JsonlJournal):
        self.journal = journal

    def record(
        self, label: str, confidence: float, predicted_positive: bool,
        actual_positive: bool,
    ) -> PredictionOutcome:
        outcome = PredictionOutcome(
            label=label,
            confidence=confidence,
            predicted_positive=predicted_positive,
            actual_positive=actual_positive,
        )
        self.journal.append(outcome)
        return outcome

    def summary(self) -> dict[str, Any]:
        rows = [
            row for row in self.journal.read_all()
            if row.get("record_type") == "PredictionOutcome"
        ]
        if not rows:
            return {"count": 0, "brier_score": None, "accuracy": None, "bins": []}

        brier_values = []
        correct = 0
        buckets: dict[int, list[tuple[float, int]]] = {}
        for row in rows:
            confidence = float(row["confidence"])
            predicted = bool(row["predicted_positive"])
            actual = bool(row["actual_positive"])
            probability = confidence if predicted else 1.0 - confidence
            target = 1.0 if actual else 0.0
            brier_values.append((probability - target) ** 2)
            correct += int(predicted == actual)
            bucket = min(int(confidence * 10), 9)
            buckets.setdefault(bucket, []).append((confidence, int(predicted == actual)))

        bins = []
        for bucket, values in sorted(buckets.items()):
            bins.append({
                "confidence_range": [bucket / 10, (bucket + 1) / 10],
                "count": len(values),
                "mean_confidence": sum(x[0] for x in values) / len(values),
                "accuracy": sum(x[1] for x in values) / len(values),
            })
        return {
            "count": len(rows),
            "brier_score": sum(brier_values) / len(brier_values),
            "accuracy": correct / len(rows),
            "bins": bins,
            "note": "Small samples produce unstable calibration estimates.",
        }
