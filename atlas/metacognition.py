"""Experimental metacognition primitives for Atlas.

This module implements inspectable self-modeling and uncertainty tracking.
It does NOT create, measure, or establish consciousness, sentience, or
subjective experience. State is a software record derived from explicit
observations and user/model-supplied assessments.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class Evidence:
    """A provenance-tagged observation; content should avoid secrets."""

    statement: str
    source: str
    observed_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    confidence: float = 0.5

    def __post_init__(self) -> None:
        if not self.statement.strip():
            raise ValueError("statement must not be empty")
        if not self.source.strip():
            raise ValueError("source must not be empty")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1")


@dataclass(frozen=True)
class Goal:
    """A declared objective with an explicit status."""

    description: str
    status: str = "active"

    def __post_init__(self) -> None:
        if not self.description.strip():
            raise ValueError("goal description must not be empty")
        if self.status not in {"active", "paused", "completed", "cancelled"}:
            raise ValueError("unsupported goal status")


@dataclass
class MetacognitiveLedger:
    """Small, auditable record of system state, limits, and open questions."""

    system_name: str
    capabilities: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    goals: list[Goal] = field(default_factory=list)
    evidence: list[Evidence] = field(default_factory=list)
    open_questions: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.system_name.strip():
            raise ValueError("system_name must not be empty")

    def add_evidence(self, item: Evidence) -> None:
        self.evidence.append(item)

    def add_goal(self, goal: Goal) -> None:
        self.goals.append(goal)

    def add_open_question(self, question: str) -> None:
        if not question.strip():
            raise ValueError("question must not be empty")
        self.open_questions.append(question)

    def reflect(self) -> dict[str, Any]:
        """Return a transparent snapshot, not a claim of inner experience."""
        confidence = (
            sum(item.confidence for item in self.evidence) / len(self.evidence)
            if self.evidence else None
        )
        return {
            "system_name": self.system_name,
            "capabilities": sorted(set(self.capabilities)),
            "limitations": sorted(set(self.limitations)),
            "active_goals": [
                asdict(goal) for goal in self.goals if goal.status == "active"
            ],
            "evidence_count": len(self.evidence),
            "mean_evidence_confidence": confidence,
            "open_questions": list(self.open_questions),
            "consciousness_status": {
                "established": False,
                "note": (
                    "This ledger models reported system state. It is not "
                    "evidence of sentience or subjective experience."
                ),
            },
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "system_name": self.system_name,
            "capabilities": list(self.capabilities),
            "limitations": list(self.limitations),
            "goals": [asdict(goal) for goal in self.goals],
            "evidence": [asdict(item) for item in self.evidence],
            "open_questions": list(self.open_questions),
        }
