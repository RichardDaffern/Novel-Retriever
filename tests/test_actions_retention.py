"""Ensure storage savings preserve acquisition and recovery contracts."""
from pathlib import Path
import re
import unittest

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"


def retention(filename):
    text = (WORKFLOWS / filename).read_text(encoding="utf-8")
    return {name: int(days) for name, days in re.findall(
        r"(?m)^          name: ([^\n]+)\n(?:          (?!name:)[^\n]+\n)*?          retention-days: (\d+)$",
        text)}


class RetentionTests(unittest.TestCase):
    def test_chunked_download_keeps_final_and_recovery(self):
        for filename in ("download-novel.yml", "freewebnovel-download.yml",
                         "readnovelfull-download.yml", "wuxiaclick-download.yml"):
            with self.subTest(filename=filename):
                values = retention(filename)
                self.assertEqual(len(values), 4)
                self.assertEqual(values["${{ matrix.name }}"], 30)
                for prefix, expected in (("chapter-plan-", 30), ("partial-batch-", 7),
                                         ("novel-", 90)):
                    self.assertEqual([v for n, v in values.items() if n.startswith(prefix)],
                                     [expected])

    def test_bulk_and_handoff(self):
        values = retention("library-bulk-download.yml")
        self.assertEqual(len(values), 4)
        for prefix, expected in (("bulk-selection-", 30), ("bulk-recovery-manifest-", 30),
                                 ("bulk-successful-novels-", 90), ("bulk-performance-", 7)):
            self.assertEqual([v for n, v in values.items() if n.startswith(prefix)], [expected])
        for filename in ("scribblehub-download.yml", "download-covers.yml",
                         "export-completed-novels-20261116.yml"):
            self.assertEqual(list(retention(filename).values()), [90])

    def test_operational_cache_is_keyed_by_hashed_lock(self):
        for filename in WORKFLOWS.glob("*.yml"):
            content = filename.read_text(encoding="utf-8")
            self.assertEqual(content.count("cache: pip"),
                             content.count("cache-dependency-path: requirements.lock"))


if __name__ == "__main__":
    unittest.main()
