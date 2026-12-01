"""OCR köprüsü: sonuç ve hata, isteğin numarasıyla döner. Tesseract sahtedir."""
import os
import unittest

from qt_app import app as _app  # noqa: F401 - Qt uygulamasini kurar
from test_qml_bridge import pump

from backend.errors import AppError
from backend.ocr_bridge import OcrBridge


class FakeOcrService:
    def __init__(self):
        self.text = "tanınan metin"
        self.error = None
        self.sources = []
        self.frame = os.path.abspath("kare.png")

    def _answer(self, source, result):
        self.sources.append(source)
        if self.error:
            raise self.error
        return result

    def extract_text(self, source, x, y, w, h):
        return self._answer(source, self.text)

    def extract_text_from_video(self, source, position_seconds):
        return self._answer(source, self.text)

    def capture_video_frame_to_file(self, source, position_seconds):
        return self._answer(source, self.frame)


class OcrBridgeTests(unittest.TestCase):
    def setUp(self):
        self.service = FakeOcrService()
        self.bridge = OcrBridge(self.service)
        self.events = []
        for name in ("textRecognized", "videoFrameCaptured", "ocrFailed"):
            getattr(self.bridge, name).connect(
                lambda *args, name=name: self.events.append((name, *args)))

    def answer(self):
        self.assertTrue(pump(lambda: self.events))
        return self.events.pop()

    def test_text_comes_back_with_the_request_number(self):
        self.bridge.recognizeTextInRegion(42, "x", 0, 0, 1, 1)
        self.assertEqual(self.answer(), ("textRecognized", 42, "tanınan metin"))
        self.bridge.recognizeTextInVideoFrame(43, "v", 1.5)
        self.assertEqual(self.answer(), ("textRecognized", 43, "tanınan metin"))

    def test_empty_text_says_nothing_was_found(self):
        self.service.text = ""
        self.bridge.recognizeTextInRegion(1, "x", 0, 0, 1, 1)
        self.assertEqual(self.answer()[2], "Seçilen alanda metin bulunamadı.")
        self.bridge.recognizeTextInVideoFrame(2, "v", 0)
        self.assertEqual(self.answer()[2], "Bu karede metin bulunamadı.")

    def test_captured_frame_comes_back_as_a_file_address(self):
        self.bridge.captureVideoFrame(7, "v", 2.0)
        name, request, url = self.answer()
        self.assertEqual((name, request), ("videoFrameCaptured", 7))
        self.assertTrue(url.startswith("file:///"))
        self.assertTrue(url.endswith("kare.png"))

    def test_failure_comes_back_with_the_request_number(self):
        self.service.error = AppError("olmadı")
        with self.assertLogs("backend.workers", "WARNING"):
            self.bridge.recognizeTextInRegion(5, "x", 0, 0, 1, 1)
            self.assertEqual(self.answer(), ("ocrFailed", 5, "olmadı"))

    def test_missing_address_never_reaches_the_service(self):
        self.bridge.recognizeTextInRegion(1, "", 0, 0, 1, 1)
        self.bridge.recognizeTextInVideoFrame(2, "", 0)
        self.bridge.captureVideoFrame(3, "", 0)
        self.assertEqual([(event[0], event[1]) for event in self.events],
                         [("ocrFailed", 1), ("ocrFailed", 2), ("ocrFailed", 3)])
        self.assertEqual(self.service.sources, [])


if __name__ == "__main__":
    unittest.main()
