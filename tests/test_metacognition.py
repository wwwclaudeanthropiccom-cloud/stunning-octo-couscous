"""Tests for Atlas metacognitive ledger."""
import unittest

from atlas.metacognition import Evidence, Goal, MetacognitiveLedger


class MetacognitiveLedgerTests(unittest.TestCase):
    def test_reflection_is_transparent_and_does_not_claim_sentience(self):
        ledger = MetacognitiveLedger(
            "Atlas",
            capabilities=["summarization"],
            limitations=["no persistent runtime"],
        )
        ledger.add_goal(Goal("Improve evaluation"))
        ledger.add_evidence(Evidence("Unit tests pass", "test-run", confidence=0.9))
        ledger.add_open_question("Does the evaluator generalize?")

        snapshot = ledger.reflect()
        self.assertEqual(snapshot["evidence_count"], 1)
        self.assertEqual(snapshot["mean_evidence_confidence"], 0.9)
        self.assertFalse(snapshot["consciousness_status"]["established"])
        self.assertEqual(len(snapshot["active_goals"]), 1)

    def test_rejects_invalid_confidence(self):
        with self.assertRaises(ValueError):
            Evidence("Observation", "unit-test", confidence=1.1)

    def test_only_active_goals_are_reported(self):
        ledger = MetacognitiveLedger("Atlas")
        ledger.add_goal(Goal("Run evaluation", "completed"))
        self.assertEqual(ledger.reflect()["active_goals"], [])


if __name__ == "__main__":
    unittest.main()
