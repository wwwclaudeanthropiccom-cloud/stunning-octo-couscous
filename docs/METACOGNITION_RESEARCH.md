# Atlas metacognition research scaffold

Atlas now has a small, testable metacognitive ledger in `atlas/metacognition.py`.

It records:
- Declared capabilities and limitations.
- Explicit goals and their lifecycle status.
- Evidence items with provenance, timestamps, and confidence values.
- Open questions for later evaluation.
- A reflection snapshot that exposes uncertainty and system limits.

## Important scientific boundary

This is **metacognition-inspired software instrumentation**, not machine consciousness.
A self-description, memory record, confidence score, or reflection routine does not
demonstrate subjective experience, sentience, or phenomenal awareness. Those remain
open scientific and philosophical questions, and this code makes no such claim.

## Example

```python
from atlas.metacognition import Evidence, Goal, MetacognitiveLedger

ledger = MetacognitiveLedger(
    "Atlas",
    capabilities=["dataset evaluation"],
    limitations=["no independent persistent runtime"],
)
ledger.add_goal(Goal("Compare model calibration"))
ledger.add_evidence(Evidence(
    "Evaluation completed",
    source="experiment:calibration-001",
    confidence=0.85,
))
print(ledger.reflect())
```

## Safety and research principles

- Keep evidence provenance explicit.
- Do not store passwords, tokens, private keys, or sensitive personal data.
- Treat confidence as a reported estimate, not a calibrated probability unless
  separately validated.
- Keep tool permissions and external side effects outside the self-model.
- Evaluate behavior with reproducible tasks rather than interpreting fluent
  self-reports as proof of inner experience.

## Next experiments

1. Compare self-reported confidence with measured task accuracy.
2. Test whether limitations listed in the ledger predict failure modes.
3. Evaluate memory retrieval for provenance and contradiction handling.
4. Study goal persistence and correction after user feedback.
5. Publish negative results and uncertainty alongside positive results.
