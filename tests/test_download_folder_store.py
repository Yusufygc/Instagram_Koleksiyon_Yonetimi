import os
import tempfile
import unittest

from qt_app import app as _app  # noqa: F401 - Qt uygulamasini kurar

from PySide6.QtCore import QSettings

from backend.download_folder_store import DownloadFolderStore


class DownloadFolderStoreTests(unittest.TestCase):
    def setUp(self):
        # Gerçek kayıt defterine yazılmaz.
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.settings = QSettings(os.path.join(temp.name, "a.ini"), QSettings.IniFormat)
        self.chosen = os.path.join(temp.name, "Videolar")
        self.store = DownloadFolderStore(self.settings)

    def test_default_is_instagram_folder_in_downloads(self):
        self.assertEqual(os.path.basename(self.store.load()), "Instagram")

    def test_chosen_folder_is_remembered(self):
        self.store.save(self.chosen)
        self.assertEqual(DownloadFolderStore(self.settings).load(), self.chosen)


if __name__ == "__main__":
    unittest.main()
