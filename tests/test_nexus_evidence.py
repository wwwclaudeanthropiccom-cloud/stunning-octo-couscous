"""Tests for evidence provenance, validation, and stable export fingerprints."""
import unittest

from nexus.evidence import Claim, ClaimStatus, EvidenceLedger, Source


class EvidenceLedgerTests(unittest.TestCase):
    def setUp(self):
        self.ledger = EvidenceLedger()
        self.source_id = self.ledger.add_source(
            Source(title="Primary report", uri="https://example.org/report", publisher="Example")
        )

    def test_supported_claim_requires_known_source(self):
        with self.assertRaisesRegex(ValueError, "unknown source ids"):
            self.ledger.add_claim(Claim("A supported claim", ClaimStatus.SUPPORTED, ("missing",)))
        self.ledger.add_claim(Claim("A supported claim", ClaimStatus.SUPPORTED, (self.source_id,)))
        self.assertEqual(self.ledger.validate(), [])

    def test_supported_claim_without_source_is_reported(self):
        self.ledger.claims.append(Claim("Unsupported assertion", ClaimStatus.SUPPORTED))
        self.assertIn("claim[0] marked supported without a source", self.ledger.validate())

    def test_assumption_with_sources_is_flagged_for_review(self):
        self.ledger.add_claim(Claim("A hypothesis", ClaimStatus.ASSUMPTION, (self.source_id,)))
        self.assertIn("review classification", self.ledger.validate()[0])

    def test_confidence_must_be_finite_and_in_range(self):
        for value in (float("nan"), float("inf"), -0.01, 1.01, True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                Claim("Claim", confidence=value)

    def test_duplicate_source_ids_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicates"):
            Claim("Claim", source_ids=(self.source_id, self.source_id))

    def test_export_has_stable_content_digest(self):
        self.ledger.add_claim(Claim("Observed fact", ClaimStatus.SUPPORTED, (self.source_id,), 0.9))
        first = self.ledger.export()
        second = self.ledger.export()
        self.assertEqual(first["content_sha256"], second["content_sha256"])
        self.assertEqual(first["schema_version"], "1.1")
        self.assertNotIn("validation_issues", first["content_sha256"])

    def test_claim_status_must_be_enum(self):
        with self.assertRaisesRegex(ValueError, "ClaimStatus"):
            Claim("Claim", status="supported")


if __name__ == "__main__":
    unittest.main()
