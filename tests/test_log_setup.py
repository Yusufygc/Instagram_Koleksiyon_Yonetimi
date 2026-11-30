"""Paketli uygulamanın konsolu yok; hatalar dosyaya yazılmalı."""
import logging
import os
import sys
import tempfile
import unittest
from unittest import mock

from backend.log_setup import configure_logging

SIGNED = "https://cdn.test/v/a.mp4?oh=GIZLI-IMZA&oe=65"


class LogFileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = logging.getLogger()
        names = ("", "backend")
        levels = {name: logging.getLogger(name).level for name in names}
        patcher = mock.patch.object(sys, "excepthook")
        patcher.start()
        self.addCleanup(patcher.stop)
        handler = configure_logging(temp.name)
        self.addCleanup(lambda: [logging.getLogger(n).setLevel(v)
                                 for n, v in levels.items()])
        self.addCleanup(handler.close)
        self.addCleanup(root.removeHandler, handler)
        self.path = os.path.join(temp.name, "uygulama.log")

    def written(self):
        with open(self.path, encoding="utf-8") as file:
            return file.read()

    def test_warning_and_traceback_reach_the_file_without_url_secrets(self):
        try:
            raise OSError(f"indirilemedi: {SIGNED}")
        except OSError:
            logging.getLogger("backend.deneme").warning(
                "Adres %s okunamadı", SIGNED, exc_info=True)
        text = self.written()
        self.assertIn("https://cdn.test/v/a.mp4?…", text)
        self.assertIn("OSError", text)
        self.assertNotIn("GIZLI-IMZA", text)

    def test_ordinary_question_marks_stay(self):
        logging.getLogger("backend.deneme").warning("Silinsin mi? a=b")
        self.assertIn("Silinsin mi? a=b", self.written())

    def test_unhandled_error_is_recorded(self):
        try:
            raise KeyError("beklenmedik")
        except KeyError:
            sys.excepthook(*sys.exc_info())
        self.assertIn("beklenmedik", self.written())

    def test_library_response_bodies_are_not_recorded(self):
        # instagrapi'nin bozuk yanıtta yazdığı kayıt: aynı günlükçü ve biçim.
        from instagrapi import Client

        Client().logger.error(
            "Status %s: JSONDecodeError in private_request (user_id=%s, "
            "endpoint=%s) >>> %s", 502, 5, "/v1/x/", "ilk satır\nGIZLI-GOVDE")
        logging.getLogger("backend.deneme").info("özet >>> kalır")
        text = self.written()
        self.assertIn("Status 502", text)
        self.assertNotIn("GIZLI-GOVDE", text)
        self.assertIn("özet >>> kalır", text)


if __name__ == "__main__":
    unittest.main()
