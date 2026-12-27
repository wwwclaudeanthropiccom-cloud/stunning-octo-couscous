# Atlas Integrated Runtime

## Purpose

`atlas.runtime.AtlasRuntime` composes three existing functional components:

- `MetacognitiveLedger` provides a transparent snapshot of declared capabilities, limitations, goals, evidence, and open questions.
- `ReflectionEngine` challenges a stated conclusion, surfaces assumptions and alternative explanations, and proposes a falsification test.
- `InnerDialogue` screens an optional action proposal against configured phrase rules, consent, reversibility, evidence, and affected parties.

The runtime returns one `AtlasRuntimeReport` containing the reflection, optional action review, system snapshot, and a disposition label.

## Example

```python
from atlas.conscience import ActionProposal
from atlas.metacognition import MetacognitiveLedger
from atlas.reflection import JsonlJournal, ReflectionInput
from atlas.runtime import AtlasRuntime

ledger = MetacognitiveLedger("Atlas")
journal = JsonlJournal("data/atlas-journal.jsonl")
atlas = AtlasRuntime(ledger, journal=journal)

report = atlas.review(
    ReflectionInput(
        topic="a research conclusion",
        conclusion="The available evidence supports the hypothesis",
        supporting_evidence=("paper-1", "experiment-4"),
        confidence=0.65,
    ),
    ActionProposal(
        summary="Publish a non-sensitive research summary",
        evidence=("reviewed-source-set",),
        consent_confirmed=True,
        reversible=True,
    ),
    persist=True,
)
print(report.to_dict())
```

## Disposition semantics

- `reviewed_no_action_proposed`: a conclusion was reflected on; no action was supplied.
- `blocked_pending_human_decision`: a configured high-risk phrase or explicit lack of consent triggered a block.
- `flagged_for_human_review`: required evidence, authorization, reversibility, or impact questions remain.
- `screen_passed_not_executed`: no configured rule triggered and required fields were supplied. This is not a safety guarantee or ethical certification.

**No disposition executes an action.** A pass only means this preliminary screen did not identify a configured concern. Phrase matching can miss context, novel risks, and indirect harms; it can also produce false positives. Human review and independent safeguards remain necessary.

## Persistence and privacy

Persistence is opt-in per call (`persist=True`) and requires a configured `JsonlJournal`. The runtime does not automatically collect chat history. The JSONL journal is append-only by convention, not tamper-proof; protect it with filesystem permissions, backups, retention limits, and access controls. Do not store credentials, private keys, personal secrets, or unnecessary sensitive information. A local journal persists only while its host storage persists.

## Scientific boundary

The runtime implements functional self-modeling, structured counterargument, and action screening. These are inspectable software processes, not evidence that Atlas has consciousness, sentience, feelings, or subjective experience. The `consciousness_established` field is always `false` by design.

## Tests

Run from the repository root:

```bash
python -m unittest discover -s tests -v
```
