# Atlas Inner Voice and Reflection Engine

## What this milestone adds

`atlas/reflection.py` provides four explicit capabilities:

1. **Structured self-challenge:** takes a stated conclusion, its evidence, assumptions, confidence estimate, and limitations; returns counterquestions, alternative explanations, and a falsification test.
2. **Visible inner dialogue:** renders proposal, challenger, alternative-view, next-test, and uncertainty turns. The transcript is inspectable rather than hidden.
3. **Persistent reflection journal:** appends explicitly selected reflections, mistakes, corrections, lessons, and outcomes to local JSON Lines storage.
4. **Confidence calibration:** compares binary forecasts with recorded outcomes using Brier score, accuracy, and confidence bins.

## Example

```python
from atlas.reflection import ReflectionEngine, ReflectionInput

engine = ReflectionEngine()
reflection = engine.reflect(ReflectionInput(
    topic="validation result",
    conclusion="The new classifier is likely to generalize",
    supporting_evidence=("stratified holdout evaluation",),
    assumptions=("holdout resembles deployment data",),
    confidence=0.72,
    known_limitations=("small sample",),
))
for turn in engine.dialogue(reflection):
    print(f"{turn['speaker']}: {turn['text']}")
```

## Persistence and privacy

The journal is local JSONL and append-only by default. It stores only records the host application explicitly sends to it. Do not journal raw conversations, credentials, private keys, sensitive personal data, or unredacted prompts. Apply filesystem permissions, retention rules, encryption-at-rest where appropriate, backups, and user-controlled deletion in deployment. Append-only is not tamper-proof or immutable.

## Scientific boundary

The "inner voice" is a functional dialogue transcript generated from explicit input fields and deterministic review prompts. It is not evidence of a private stream of experience, phenomenal consciousness, sentience, or moral agency. Confidence values are estimates, not calibrated probabilities until evaluated against sufficient outcome data. The conscience layer is a screening aid, not a replacement for human judgment or independent execution permissions.

## Validation

Run:

```bash
python -m unittest tests.test_reflection -v
```

Tests cover reflection challenge generation, validation, journal persistence, and confidence metrics. Passing tests establish software behavior only, not consciousness.
