"""Toplu işlem özetleri: QML aynı anahtarları bekler."""
import unittest

from backend.summaries import (add_summary, download_summary, job_summary,
                               removal_summary)

KEYS = {"kind", "removedIds", "addedCount", "deleted", "success", "message"}
BASE = {"total": 1, "failed": 0, "cancelled": False, "error": None}


class SummaryShapeTests(unittest.TestCase):
    def test_every_summary_has_the_same_keys(self):
        for summary in (
                job_summary("unsave", "hata"),
                add_summary(dict(BASE, added_ids=["1"])),
                removal_summary("unsave", dict(BASE, removed_ids=["1"])),
                download_summary(dict(BASE, saved=1, existing=0))):
            with self.subTest(kind=summary["kind"]):
                self.assertEqual(set(summary), KEYS)

    def test_a_job_that_raised_changes_nothing(self):
        self.assertEqual(job_summary("delete", "hata"), {
            "kind": "delete", "removedIds": [], "addedCount": 0,
            "deleted": False, "success": False, "message": "hata"})


if __name__ == "__main__":
    unittest.main()
