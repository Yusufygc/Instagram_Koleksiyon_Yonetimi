import os
import tempfile
import unittest

from qt_app import app as _app  # noqa: F401 - Qt uygulamasini kurar

from PySide6.QtCore import QSettings

from backend.collection_list_store import CollectionListStore


class CollectionListStoreTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "ayar.ini")

    def store(self):
        return CollectionListStore(QSettings(self.path, QSettings.IniFormat))

    def test_lists_survive_restart_in_order(self):
        for ids in (["7"], ["7", "3", "ALL_MEDIA_AUTO_COLLECTION"], []):
            with self.subTest(ids=ids):
                self.store().save("ayse", "pins", ids)
                self.assertEqual(self.store().load("ayse", "pins"), ids)

    def test_each_account_and_list_is_separate(self):
        self.store().save("Ayse ", "pins", ["1"])
        self.store().save("ayse", "hidden", ["2"])
        self.assertEqual(self.store().load("ayse", "pins"), ["1"])
        self.assertEqual(self.store().load("ayse", "hidden"), ["2"])
        self.assertEqual(self.store().load("veli", "hidden"), [])

    def test_unreadable_value_means_empty_list(self):
        settings = QSettings(self.path, QSettings.IniFormat)
        for broken in ("bozuk{", '{"a": 1}'):
            with self.subTest(broken=broken):
                settings.setValue("pins/ayse", broken)
                settings.sync()
                with self.assertLogs("backend.collection_list_store", "WARNING"):
                    self.assertEqual(self.store().load("ayse", "pins"), [])


if __name__ == "__main__":
    unittest.main()
