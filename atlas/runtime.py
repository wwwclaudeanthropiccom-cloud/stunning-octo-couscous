"""Integrated Atlas runtime for reflection, action review, and optional OpenMinion."""
from __future__ import annotations
import json
from dataclasses import asdict, dataclass, replace
from typing import Any
from atlas.conscience import ActionProposal, ConscienceReview, InnerDialogue
from atlas.experiments import ExperimentEvidenceConnector
from atlas.metacognition import MetacognitiveLedger
from atlas.reflection import JournalEntry, JsonlJournal, Reflection, ReflectionEngine, ReflectionInput

@dataclass(frozen=True)
class AtlasRuntimeReport:
    """One inspectable review cycle across Atlas' functional components."""
    reflection: dict[str, Any]
    action_review: dict[str, Any] | None
    system_snapshot: dict[str, Any]
    disposition: str
    execution_performed: bool = False
    consciousness_established: bool = False
    brain_response: dict[str, Any] | None = None
    def to_dict(self) -> dict[str, Any]: return asdict(self)

class AtlasRuntime:
    """Coordinate optional model inference with Atlas oversight layers."""
    def __init__(self, ledger: MetacognitiveLedger, journal: JsonlJournal | None = None,
                 reflection_engine: ReflectionEngine | None = None,
                 conscience: InnerDialogue | None = None, brain: Any | None = None) -> None:
        self.ledger, self.journal = ledger, journal
        self.reflection_engine = reflection_engine or ReflectionEngine()
        self.conscience = conscience or InnerDialogue()
        self.brain = brain

    def ask(self, prompt: str, *, topic: str = "OpenMinion-generated response",
            action: ActionProposal | None = None, persist: bool = False) -> AtlasRuntimeReport:
        """Ask the configured brain, then reflect without treating its answer as evidence."""
        if self.brain is None: raise ValueError("ask() requires a brain configured at runtime")
        if not prompt.strip() or not topic.strip(): raise ValueError("prompt and topic must not be empty")
        if persist and self.journal is None: raise ValueError("persist=True requires a configured journal")
        result = self.brain.generate(prompt)
        response = result.to_dict() if hasattr(result, "to_dict") else {
            "text": str(getattr(result, "text", result)),
            "session_id": getattr(result, "session_id", None),
            "run_id": getattr(result, "run_id", None), "backend": "custom"}
        answer = str(response.get("text", "")).strip()
        if not answer: raise RuntimeError("configured brain returned an empty response")
        report = self.review(ReflectionInput(
            topic=topic, conclusion=answer, supporting_evidence=(),
            assumptions=("The generated response may be incomplete or incorrect.",),
            confidence=0.3, known_limitations=(
                "The language-model response is not independently verified evidence.",
                "No source verification is performed by the brain adapter.")),
            action, persist=False)
        report = replace(report, brain_response=response)
        if persist:
            assert self.journal is not None
            self.journal.append(Reflection(**report.reflection))
            self.journal.append(JournalEntry(
                kind="reflection", topic=topic,
                note=json.dumps(report.to_dict(), ensure_ascii=False, sort_keys=True),
                source="atlas-openminion-brain"))
        return report

    def review_experiment(self, report_path: str, action: ActionProposal | None = None,
                          *, persist: bool = False) -> AtlasRuntimeReport:
        record = ExperimentEvidenceConnector.from_json_report(report_path)
        ExperimentEvidenceConnector.attach_to_ledger(record, self.ledger)
        return self.review(record.to_reflection_input(), action, persist=persist)

    def review_experiment_registry(self, database_path: str, action: ActionProposal | None = None,
                                   *, limit: int = 100, persist: bool = False) -> list[AtlasRuntimeReport]:
        records = ExperimentEvidenceConnector.from_sqlite(database_path, limit=limit)
        reports = []
        for record in records:
            ExperimentEvidenceConnector.attach_to_ledger(record, self.ledger)
            reports.append(self.review(record.to_reflection_input(), action, persist=persist))
        return reports

    def review(self, reflection_input: ReflectionInput, action: ActionProposal | None = None,
               *, persist: bool = False) -> AtlasRuntimeReport:
        if persist and self.journal is None: raise ValueError("persist=True requires a configured journal")
        reflection: Reflection = self.reflection_engine.reflect(reflection_input)
        action_review: ConscienceReview | None = self.conscience.review(action) if action is not None else None
        if action_review is None: disposition = "reviewed_no_action_proposed"
        elif action_review.verdict.value == "block": disposition = "blocked_pending_human_decision"
        elif action_review.verdict.value == "flag_for_human_review": disposition = "flagged_for_human_review"
        else: disposition = "screen_passed_not_executed"
        report = AtlasRuntimeReport(reflection=reflection.to_dict(),
            action_review=action_review.to_dict() if action_review else None,
            system_snapshot=self.ledger.reflect(), disposition=disposition)
        if persist:
            assert self.journal is not None
            self.journal.append(reflection)
            self.journal.append(JournalEntry(kind="reflection", topic=reflection_input.topic,
                note=json.dumps(report.to_dict(), ensure_ascii=False, sort_keys=True),
                source="atlas-runtime"))
        return report
