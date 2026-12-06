import unittest
from pathlib import Path
from tools.cleanup_download_artifacts import cleanup_ids

KEY = "53e7636d348b73d7e79d"
PLAN = {"key": KEY, "pieces": [{"start": 1, "end": 100,
                                 "name": f"chapter-batch-{KEY}-00001-00100"}]}
FINAL = {"id": 9, "name": f"novel-123-{KEY}", "expired": False}
ARTIFACTS = [
    FINAL,
    {"id": 1, "name": f"chapter-plan-123-{KEY}"},
    {"id": 2, "name": f"chapter-batch-{KEY}-00001-00100"},
    {"id": 3, "name": f"partial-batch-123-{KEY}-1-100"},
    {"id": 4, "name": "novel-123-other"},
    {"id": 5, "name": "chapter-batch-other-00001-00100"},
    {"id": 6, "name": f"chapter-batch-{KEY}-00101-00200"},
]


class CleanupTests(unittest.TestCase):
    def test_exact_plan_only(self):
        self.assertEqual(cleanup_ids(PLAN, "123", "9", ARTIFACTS), [1, 2, 3])
        self.assertEqual(cleanup_ids(PLAN, "123", "9", [FINAL]), [])

    def test_missing_wrong_or_expired_final_prevents_cleanup(self):
        for artifacts in (ARTIFACTS[1:], [{**FINAL, "expired": True}], [FINAL, FINAL]):
            with self.assertRaises(ValueError):
                cleanup_ids(PLAN, "123", "9", artifacts)
        with self.assertRaises(ValueError):
            cleanup_ids(PLAN, "123", "8", ARTIFACTS)

    def test_cleanup_only_after_successful_assembly_and_registry(self):
        flow = Path(".github/workflows/readnovelfull-download.yml").read_text()
        self.assertIn("needs: [prepare, assemble, publish-registry]", flow)
        self.assertIn("needs.publish-registry.result == 'success'", flow)
        self.assertIn("actions: write", flow.split("  cleanup:", 1)[1].split("  report:", 1)[0])
        self.assertIn("--expected-key", flow)
        self.assertIn("persist-credentials: false", flow.split("  cleanup:", 1)[1])
        self.assertLess(flow.index("tools.publish_registry"), flow.index("tools.cleanup_download_artifacts"))

