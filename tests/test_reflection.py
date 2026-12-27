"""Tests for Atlas reflection, journal, and confidence tracking."""
import tempfile
import unittest
from pathlib import Path

from atlas.reflection import (
    ConfidenceTracker, JsonlJournal, JournalEntry, ReflectionEngine,
    ReflectionInput,
)


class ReflectionTests(unittest.TestCase):
    def test_reflection_challenges_claim_and_generates_dialogue(self):
        engine = ReflectionEngine()
        result = engine.reflect(ReflectionInput(
            topic="model evaluation",
            conclusion="The model generalizes well",
            supporting_evidence=("held-out test score",),
            assumptions=("test data represents deployment",),
            confidence=0.9,
        ))
        self.assertTrue(result.counterquestions)
        self.assertTrue(result.alternative_explanations)
        self.assertIn("independent source", result.falsification_test)
        dialogue = engine.dialogue(result)
        self.assertEqual(dialogue[0]["speaker"], "Atlas / proposal")
        self.assertTrue(any("high confidence" in x["text"] for x in dialogue))

    def test_reflection_rejects_invalid_confidence(self):
        with self.assertRaises(ValueError):
            ReflectionInput("topic", "claim", confidence=1.2)

    def test_jsonl_journal_persists_explicit_entries(self):
        with tempfile.TemporaryDirectory() as temp:
            journal = JsonlJournal(Path(temp) / "memory" / "journal.jsonl")
            journal.append(JournalEntry("mistake", "evaluation", "Leakage found", "test-42"))
            rows = journal.read_all()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["kind"], "mistake")
            self.assertEqual(rows[0]["record_type"], "JournalEntry")

    def test_confidence_tracker_calculates_brier_and_accuracy(self):
        with tempfile.TemporaryDirectory() as temp:
            journal = JsonlJournal(Path(temp) / "outcomes.jsonl")
            tracker = ConfidenceTracker(journal)
            tracker.record("forecast-a", 0.8, True, True)
            tracker.record("forecast-b", 0.7, True, False)
            summary = tracker.summary()
            self.assertEqual(summary["count"], 2)
            self.assertAlmostEqual(summary["accuracy"], 0.5)
            self.assertAlmostEqual(summary["brier_score"], (0.04 + 0.49) / 2)

    def test_empty_tracker_has_no_fake_metrics(self):
        with tempfile.TemporaryDirectory() as temp:
            summary = ConfidenceTracker(
                JsonlJournal(Path(temp) / "empty.jsonl")
            ).summary()
            self.assertIsNone(summary["brier_score"])
            self.assertEqual(summary["count"], 0)


if __name__ == "__main__":
    unittest.main()
