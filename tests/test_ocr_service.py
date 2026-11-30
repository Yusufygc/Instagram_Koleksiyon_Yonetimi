"""OCR servisi: bellek sınırı, dış girdi denetimi ve hata metinleri.
Tesseract, ffmpeg ve ağ sahtedir."""
import io
import os
import subprocess
import unittest
from unittest import mock

import pytesseract
from PIL import Image

from backend import ocr_service
from backend.errors import AppError
from backend.ocr_service import OcrService

VIDEO = "https://cdn.test/a.mp4?oh=GIZLI"


def png_bytes():
    buffer = io.BytesIO()
    Image.new("RGB", (4, 4)).save(buffer, "PNG")
    return buffer.getvalue()


class FakeResponse:
    def __init__(self, chunks, url="https://cdn.test/k.png"):
        self.chunks, self.url = chunks, url

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def raise_for_status(self):
        pass

    def iter_content(self, size):
        return iter(self.chunks)


class MemoryLimitTests(unittest.TestCase):
    def test_thin_selection_stays_under_the_pixel_limit(self):
        for size in ((12, 1350), (1, 1440)):
            with self.subTest(size=size):
                result = OcrService._upscale_if_small(Image.new("RGB", size))
                self.assertLessEqual(result.width * result.height,
                                     ocr_service._MAX_OCR_PIXELS)
                self.assertGreaterEqual(result.width, size[0])

    def test_ordinary_small_crop_is_still_enlarged(self):
        result = OcrService._upscale_if_small(Image.new("RGB", (350, 100)))
        self.assertEqual(result.size, (700, 200))

    def test_wide_image_is_left_alone(self):
        image = Image.new("RGB", (800, 100))
        self.assertIs(OcrService._upscale_if_small(image), image)


class ImageSourceTests(unittest.TestCase):
    def load(self, source, response=None):
        with mock.patch("requests.get", return_value=response) as get:
            self.get = get
            return OcrService()._load_source_image(source)

    def test_only_https_or_local_files_are_read(self):
        for source in ("http://cdn.test/k.png", "ftp://cdn.test/k.png"):
            with self.subTest(source=source), self.assertRaises(AppError):
                self.load(source)
            self.get.assert_not_called()

    def test_https_image_is_loaded(self):
        image = self.load("https://cdn.test/k.png", FakeResponse([png_bytes()]))
        self.assertEqual(image.size, (4, 4))

    def test_oversized_download_is_stopped(self):
        with mock.patch.object(ocr_service, "_MAX_IMAGE_BYTES", 10), \
                self.assertRaises(AppError):
            self.load("https://cdn.test/k.png", FakeResponse([b"x" * 11]))

    def test_redirect_to_plain_http_is_refused(self):
        with self.assertRaises(AppError):
            self.load("https://cdn.test/k.png",
                      FakeResponse([png_bytes()], url="http://cdn.test/k.png"))


class VideoFrameTests(unittest.TestCase):
    def setUp(self):
        self.service = OcrService()
        self.service._ffmpeg_cmd = "ffmpeg"

    def capture(self, url=VIDEO, **run):
        with mock.patch("subprocess.run", **run) as runner:
            self.runner = runner
            return self.service._capture_video_frame(url, 1.0)

    def done(self, code=0, out=b"", err=b""):
        return subprocess.CompletedProcess([], code, out, err)

    def test_ffmpeg_may_only_use_https_and_opens_no_window(self):
        self.capture(return_value=self.done(out=png_bytes()))
        command = self.runner.call_args.args[0]
        whitelist = command.index("-protocol_whitelist")
        self.assertEqual(command[whitelist + 1], "https,tls,tcp,crypto")
        self.assertLess(whitelist, command.index("-i"))
        self.assertEqual(self.runner.call_args.kwargs["creationflags"],
                         getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def test_other_sources_never_reach_ffmpeg(self):
        for url in ("file:///C:/gizli.mp4", "http://cdn.test/a.mp4", "C:/a.mp4"):
            with self.subTest(url=url), self.assertRaises(AppError):
                self.capture(url)
            self.runner.assert_not_called()

    def test_failure_does_not_show_the_signed_address(self):
        failed = self.done(1, err=VIDEO.encode() + b": 403")
        with self.assertLogs("backend.ocr_service", "WARNING"), \
                self.assertRaises(AppError) as caught:
            self.capture(return_value=failed)
        self.assertNotIn("GIZLI", str(caught.exception))

    def test_timeout_is_reported_as_an_app_error(self):
        with self.assertRaises(AppError):
            self.capture(side_effect=subprocess.TimeoutExpired("ffmpeg", 30))

    def test_missing_ffmpeg_says_what_to_install(self):
        self.service._ffmpeg_cmd = None
        with self.assertRaisesRegex(AppError, "ffmpeg"):
            self.service.capture_video_frame_to_file(VIDEO, 0)

    def test_last_captured_frame_can_be_removed(self):
        with mock.patch("subprocess.run", return_value=self.done(out=png_bytes())):
            path = self.service.capture_video_frame_to_file(VIDEO, 0)
        self.assertTrue(os.path.isfile(path))
        self.service._remove_last_frame()
        self.assertFalse(os.path.exists(path))


class MissingTesseractTests(unittest.TestCase):
    def test_missing_tesseract_says_what_to_install(self):
        with mock.patch("pytesseract.image_to_string",
                        side_effect=pytesseract.TesseractNotFoundError()), \
                self.assertRaisesRegex(AppError, "Tesseract"):
            OcrService()._recognize(Image.new("RGB", (800, 10)), 0, 0, 1, 1)


if __name__ == "__main__":
    unittest.main()
