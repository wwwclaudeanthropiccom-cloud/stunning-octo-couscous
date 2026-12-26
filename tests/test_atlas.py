"""Regression tests for the Atlas artifact integrity verifier."""
import unittest

from atlas.verify import verify_artifacts


class AtlasIntegrityTests(unittest.TestCase):
    def test_committed_artifacts_are_consistent(self):
        result = verify_artifacts()
        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["verified_experiments"], 1)
        self.assertTrue(all(
            row["model_load"] == "ok"
            and row["prediction_smoke_test"] == "ok"
            and row["dataset_hash"] == "ok"
            and row["registry"] == "ok"
            for row in result["checks"]
        ))


if __name__ == "__main__":
    unittest.main()
