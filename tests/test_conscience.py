"""Tests for Atlas inner dialogue and conscience review."""
import unittest

from atlas.conscience import (
    ActionProposal, InnerDialogue, Principle, Verdict,
)


class InnerDialogueTests(unittest.TestCase):
    def setUp(self):
        self.reviewer = InnerDialogue()

    def test_missing_consent_blocks(self):
        result = self.reviewer.review(ActionProposal(
            "Use the account to publish a report",
            consent_confirmed=False,
            evidence=("Owner explicitly refused",),
            affected_parties=("account owner",),
            reversible=True,
        ))
        self.assertEqual(result.verdict, Verdict.BLOCK)

    def test_uncertain_authorization_flags_for_review(self):
        result = self.reviewer.review(ActionProposal(
            "Send a routine status update",
            evidence=("User supplied the text",),
            affected_parties=("recipient",),
            consent_confirmed=None,
            reversible=True,
        ))
        self.assertEqual(result.verdict, Verdict.FLAG)
        self.assertTrue(result.questions)

    def test_custom_principle_can_flag(self):
        result = self.reviewer.review(
            ActionProposal(
                "Consider a high-pressure outreach",
                consent_confirmed=True,
                reversible=True,
                evidence=("Draft reviewed",),
                affected_parties=("recipient",),
            ),
            principles=(
                Principle(
                    "No coercion",
                    "Avoid coercive persuasion",
                    review_terms=("high-pressure",),
                ),
            ),
        )
        self.assertEqual(result.verdict, Verdict.FLAG)

    def test_clear_complete_proposal_is_only_preliminarily_approved(self):
        result = self.reviewer.review(ActionProposal(
            "Send the user-approved public announcement",
            evidence=("Approval recorded in ticket 123",),
            affected_parties=("subscribers",),
            consent_confirmed=True,
            reversible=True,
        ))
        self.assertEqual(result.verdict, Verdict.APPROVE)
        self.assertIn("does not prove", result.dialogue[-1].text)

    def test_empty_summary_rejected(self):
        with self.assertRaises(ValueError):
            ActionProposal(" ")


if __name__ == "__main__":
    unittest.main()
