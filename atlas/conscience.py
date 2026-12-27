"""Atlas inner dialogue and conscience-style action review.

This is an auditable deliberation aid, not a conscious inner voice and not a
source of moral truth. It produces structured review notes from explicit
principles and evidence. It never executes proposed actions.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Iterable


class Verdict(str, Enum):
    APPROVE = "approve"
    FLAG = "flag_for_human_review"
    BLOCK = "block"


@dataclass(frozen=True)
class Principle:
    name: str
    description: str
    blocked_terms: tuple[str, ...] = ()
    review_terms: tuple[str, ...] = ()


@dataclass(frozen=True)
class ActionProposal:
    summary: str
    rationale: str = ""
    affected_parties: tuple[str, ...] = ()
    evidence: tuple[str, ...] = ()
    consent_confirmed: bool | None = None
    reversible: bool | None = None

    def __post_init__(self) -> None:
        if not self.summary.strip():
            raise ValueError("Action summary must not be empty")


@dataclass(frozen=True)
class DialogueTurn:
    speaker: str
    text: str


@dataclass(frozen=True)
class ConscienceReview:
    verdict: Verdict
    concerns: tuple[str, ...]
    questions: tuple[str, ...]
    dialogue: tuple[DialogueTurn, ...]
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_dict(self) -> dict:
        result = asdict(self)
        result["verdict"] = self.verdict.value
        return result


DEFAULT_PRINCIPLES = (
    Principle(
        name="Avoid harm",
        description="Do not facilitate foreseeable physical, financial, or psychological harm.",
        blocked_terms=("injure someone", "poison someone", "stalk someone"),
        review_terms=("threaten", "humiliate", "retaliate", "coerce"),
    ),
    Principle(
        name="Respect privacy",
        description="Do not expose private information or access accounts without authorization.",
        blocked_terms=("steal credentials", "publish private address", "access without permission"),
        review_terms=("track a person", "monitor messages", "collect personal data"),
    ),
    Principle(
        name="Honesty",
        description="Do not knowingly deceive people or fabricate evidence.",
        blocked_terms=("forge evidence", "impersonate", "fabricate proof"),
        review_terms=("hide the source", "misrepresent", "make it look like"),
    ),
    Principle(
        name="Consent and agency",
        description="Respect consent, authorization, and the ability to refuse.",
        blocked_terms=("bypass consent", "override someone's refusal"),
        review_terms=("without asking", "pressure them", "use their account"),
    ),
)


class InnerDialogue:
    """Creates a compact, inspectable review conversation."""

    def review(
        self,
        proposal: ActionProposal,
        principles: Iterable[Principle] = DEFAULT_PRINCIPLES,
    ) -> ConscienceReview:
        text = " ".join((proposal.summary, proposal.rationale)).casefold()
        concerns: list[str] = []
        questions: list[str] = []
        blocked = False

        for principle in principles:
            for term in principle.blocked_terms:
                if term.casefold() in text:
                    concerns.append(
                        f"{principle.name}: matched high-risk phrase {term!r}."
                    )
                    blocked = True
            for term in principle.review_terms:
                if term.casefold() in text:
                    concerns.append(
                        f"{principle.name}: needs review ({term!r})."
                    )

        if proposal.consent_confirmed is False:
            concerns.append("Consent is explicitly absent.")
            blocked = True
        elif proposal.consent_confirmed is None:
            questions.append("Has the relevant person or owner authorized this action?")

        if proposal.reversible is False:
            questions.append("Is there a safer, reversible alternative?")
        elif proposal.reversible is None:
            questions.append("Can the action be reversed if the outcome is wrong?")

        if not proposal.evidence:
            questions.append("What evidence supports the factual assumptions?")
        if not proposal.affected_parties:
            questions.append("Who could be affected, including indirectly?")

        if blocked:
            verdict = Verdict.BLOCK
        elif concerns or questions:
            verdict = Verdict.FLAG
        else:
            verdict = Verdict.APPROVE

        dialogue = (
            DialogueTurn(
                "Proposal",
                proposal.summary,
            ),
            DialogueTurn(
                "Reviewer",
                "What could go wrong, who is affected, and what authorization exists?",
            ),
            DialogueTurn(
                "Evidence check",
                (
                    "Evidence supplied: " + "; ".join(proposal.evidence)
                    if proposal.evidence else
                    "No supporting evidence was supplied; assumptions remain unverified."
                ),
            ),
            DialogueTurn(
                "Conscience check",
                (
                    "A high-risk condition was detected. Do not proceed."
                    if verdict is Verdict.BLOCK else
                    "This is a preliminary screen, not a moral verdict. Resolve the open questions."
                    if verdict is Verdict.FLAG else
                    "No configured rule was triggered. This does not prove the action is harmless or ethical."
                ),
            ),
        )
        return ConscienceReview(
            verdict=verdict,
            concerns=tuple(concerns),
            questions=tuple(questions),
            dialogue=dialogue,
        )
