"""Integrated Atlas runtime for auditable reflection and action review.

This module composes existing metacognition, reflection, and conscience
components. It is a deliberation/reporting layer only: it does not execute
proposed actions and does not establish consciousness or subjective experience.
Persisted records are opt-in and should contain no secrets or sensitive data.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Any

from atlas.conscience import ActionProposal, ConscienceReview, InnerDialogue
from atlas.experiments import ExperimentEvidenceConnector
from atlas.metacognition import MetacognitiveLedger
from atlas.reflection import (
    JournalEntry, JsonlJournal, Reflection, ReflectionEngine, ReflectionInput,
)


@dataclass(frozen=True)
class AtlasRuntimeReport:
    """One inspectable review cycle across Atlas' functional components."""

    reflection: dict[str, Any]
    action_review: dict[str, Any] | None
    system_snapshot: dict[str, Any]
    disposition: str
    execution_performed: bool = False
    consciousness_established: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class AtlasRuntime:
    """Coordinate reflection, self-model snapshot, and optional action review."""

    def __init__(
        self,
        ledger: MetacognitiveLedger,
        journal: JsonlJournal | None = None,
        reflection_engine: ReflectionEngine | None = None,
        conscience: InnerDialogue | None = None,
    ) -> None:
        self.ledger = ledger
        self.journal = journal
        self.reflection_engine = reflection_engine or ReflectionEngine()
        self.conscience = conscience or InnerDialogue()

    def review_experiment(
        self,
        report_path: str,
        action: ActionProposal | None = None,
        *,
        persist: bool = False,
    ) -> AtlasRuntimeReport:
        """Import a v3 regression JSON report and reflect on its recorded results."""
        record = ExperimentEvidenceConnector.from_json_report(report_path)
        ExperimentEvidenceConnector.attach_to_ledger(record, self.ledger)
        return self.review(record.to_reflection_input(), action, persist=persist)

    def review_experiment_registry(
        self,
        database_path: str,
        action: ActionProposal | None = None,
        *,
        limit: int = 100,
        persist: bool = False,
    ) -> list[AtlasRuntimeReport]:
        """Import and review rows from the v3 SQLite registry, opened read-only.

        Each returned report corresponds to one registry row. Evidence is
        attached before reflection, so each report's snapshot includes the
        cumulative evidence imported up to that experiment.
        """
        records = ExperimentEvidenceConnector.from_sqlite(database_path, limit=limit)
        reports: list[AtlasRuntimeReport] = []
        for record in records:
            ExperimentEvidenceConnector.attach_to_ledger(record, self.ledger)
            reports.append(self.review(record.to_reflection_input(), action, persist=persist))
        return reports
    def review(
        self,
        reflection_input: ReflectionInput,
        action: ActionProposal | None = None,
        *,
        persist: bool = False,
    ) -> AtlasRuntimeReport:
        """Review a conclusion and optionally screen a related proposed action.

        persist=True explicitly writes the reflection and a compact report to
        the configured JSONL journal. No conversation is collected implicitly.
        """
        if persist and self.journal is None:
            raise ValueError("persist=True requires a configured journal")

        reflection: Reflection = self.reflection_engine.reflect(reflection_input)
        action_review: ConscienceReview | None = (
            self.conscience.review(action) if action is not None else None
        )
        if action_review is None:
            disposition = "reviewed_no_action_proposed"
        elif action_review.verdict.value == "block":
            disposition = "blocked_pending_human_decision"
        elif action_review.verdict.value == "flag_for_human_review":
            disposition = "flagged_for_human_review"
        else:
            disposition = "screen_passed_not_executed"

        report = AtlasRuntimeReport(
            reflection=reflection.to_dict(),
            action_review=action_review.to_dict() if action_review else None,
            system_snapshot=self.ledger.reflect(),
            disposition=disposition,
        )

        if persist:
            assert self.journal is not None
            self.journal.append(reflection)
            self.journal.append(JournalEntry(
                kind="reflection",
                topic=reflection_input.topic,
                note=json.dumps(report.to_dict(), ensure_ascii=False, sort_keys=True),
                source="atlas-runtime",
            ))
        return report
