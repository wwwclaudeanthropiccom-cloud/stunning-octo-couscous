"""Integration tests for the Atlas runtime."""
import tempfile
import unittest
from pathlib import Path

from atlas.conscience import ActionProposal
from atlas.metacognition import Goal, MetacognitiveLedger
from atlas.reflection import JsonlJournal, ReflectionInput
from atlas.runtime import AtlasRuntime


class AtlasRuntimeTests(unittest.TestCase):
    def make_ledger(self):
        ledger = MetacognitiveLedger("Atlas")
        ledger.capabilities.extend(["structured reflection", "action screening"])
        ledger.limitations.append("does not establish subjective experience")
        ledger.add_goal(Goal("Improve evidence quality"))
        return ledger

    def test_integrates_reflection_and_system_snapshot(self):
        runtime = AtlasRuntime(self.make_ledger())
        report = runtime.review(ReflectionInput(
            topic="research claim", conclusion="The evidence supports the claim",
            supporting_evidence=("source-A",), confidence=0.65,
        ))
        self.assertEqual(report.disposition, "reviewed_no_action_proposed")
        self.assertFalse(report.execution_performed)
        self.assertFalse(report.consciousness_established)
        self.assertEqual(report.system_snapshot["system_name"], "Atlas")
        self.assertTrue(report.reflection["counterquestions"])

    def test_action_without_consent_is_blocked_and_never_executed(self):
        runtime = AtlasRuntime(self.make_ledger())
        report = runtime.review(
            ReflectionInput("action", "Proceed only if authorized"),
            ActionProposal("Access account", consent_confirmed=False),
        )
        self.assertEqual(report.disposition, "blocked_pending_human_decision")
        self.assertEqual(report.action_review["verdict"], "block")
        self.assertFalse(report.execution_performed)

    def test_uncertain_action_is_flagged_for_human_review(self):
        runtime = AtlasRuntime(self.make_ledger())
        report = runtime.review(
            ReflectionInput("action", "Consider the proposed change"),
            ActionProposal("Change a shared setting"),
        )
        self.assertEqual(report.disposition, "flagged_for_human_review")

    def test_persistence_is_opt_in_and_records_report(self):
        with tempfile.TemporaryDirectory() as temp:
            journal = JsonlJournal(Path(temp) / "atlas.jsonl")
            runtime = AtlasRuntime(self.make_ledger(), journal=journal)
            runtime.review(ReflectionInput("topic", "conclusion"), persist=False)
            self.assertEqual(journal.read_all(), [])
            runtime.review(ReflectionInput("topic", "conclusion"), persist=True)
            kinds = [row["record_type"] for row in journal.read_all()]
            self.assertEqual(kinds, ["Reflection", "JournalEntry"])

    def test_persistence_requires_journal(self):
        runtime = AtlasRuntime(self.make_ledger())
        with self.assertRaises(ValueError):
            runtime.review(ReflectionInput("topic", "conclusion"), persist=True)


if __name__ == "__main__":
    unittest.main()
