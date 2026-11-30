import os
import tempfile
import unittest

import requests

from backend.errors import AppError
from backend.download_service import DownloadService, media_files

CDN = "https://cdn.test/"


def video(pk="11", username="ayse", url=CDN + "a.mp4?sig=1"):
    return {"id": pk, "username": username, "mediaType": 2, "preview": CDN + "k.jpg",
            "videoUrl": url, "resources": []}


def photo(pk="12"):
    return {"id": pk, "username": "ayse", "mediaType": 1,
            "preview": CDN + "p.webp?x=1", "videoUrl": "", "resources": []}


def carousel():
    return {"id": "13", "username": "ayse", "mediaType": 8, "preview": CDN + "k.jpg",
            "videoUrl": "", "resources": [
                {"type": "photo", "thumbnail": CDN + "1.jpg", "video": ""},
                {"type": "video", "thumbnail": CDN + "2.jpg", "video": CDN + "2.mp4"}]}


class FakeResponse:
    def __init__(self, url, chunks=(b"ab", b"cd"), status=200,
                 content_type="video/mp4", length=None, on_chunk=None):
        self.url, self.status_code, self.chunks = url, status, chunks
        self.on_chunk = on_chunk
        self.headers = {"Content-Type": content_type}
        if length is not None:
            self.headers["Content-Length"] = str(length)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def iter_content(self, chunk_size):
        for chunk in self.chunks:
            yield chunk
            if self.on_chunk:
                self.on_chunk()


class DownloadTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = os.path.join(temp.name, "Instagram")
        self.requested = []
        self.options = {}
        self.response = {}
        self.service = DownloadService(self.fetch)

    def fetch(self, url, **kwargs):
        self.requested.append(url)
        self.options = kwargs
        return FakeResponse(url, **self.response)

    def files(self):
        return sorted(os.listdir(self.folder)) if os.path.isdir(self.folder) else []

    def read(self, name):
        with open(os.path.join(self.folder, name), "rb") as file:
            return file.read()

    def fails(self, media, text):
        with self.assertRaisesRegex(AppError, text):
            self.service.download(media, self.folder)
        self.assertEqual(self.files(), [])

    def test_file_names_and_sources(self):
        self.assertEqual(media_files(video()), [(CDN + "a.mp4?sig=1", "ayse_11.mp4")])
        self.assertEqual(media_files(photo()), [(CDN + "p.webp?x=1", "ayse_12.webp")])
        self.assertEqual(media_files(carousel()),
                         [(CDN + "1.jpg", "ayse_13_1.jpg"),
                          (CDN + "2.mp4", "ayse_13_2.mp4")])

    def test_unknown_extension_and_unsafe_names_are_replaced(self):
        self.assertEqual(media_files(video(url=CDN + "a.exe"))[0][1], "ayse_11.mp4")
        name = media_files(video(username="..\\..\\x/y:z"))[0][1]
        self.assertNotRegex(name, r'[\\/:]')
        self.assertFalse(name.startswith("."))
        self.assertEqual(media_files(video(username=""))[0][1], "instagram_11.mp4")

    def test_reserved_windows_name_is_prefixed(self):
        self.assertEqual(media_files(video(username="con.art"))[0][1],
                         "_con.art_11.mp4")
        self.assertEqual(self.service.download(video(username="con.art"), self.folder),
                         "saved")

    def test_download_creates_folder_and_file(self):
        self.assertEqual(self.service.download(video(), self.folder), "saved")
        self.assertEqual(self.files(), ["ayse_11.mp4"])
        self.assertEqual(self.read("ayse_11.mp4"), b"abcd")

    def test_existing_file_is_not_downloaded_again(self):
        self.service.download(video(), self.folder)
        self.requested.clear()
        self.response = {"chunks": (b"yeni",)}
        self.assertEqual(self.service.download(video(), self.folder), "exists")
        self.assertEqual(self.requested, [])
        self.assertEqual(self.read("ayse_11.mp4"), b"abcd")

    def test_file_created_during_download_is_kept(self):
        def other_download_finishes():
            with open(os.path.join(self.folder, "ayse_11.mp4"), "wb") as file:
                file.write(b"ilk")
        self.response = {"chunks": (b"ab",), "on_chunk": other_download_finishes}
        self.assertEqual(self.service.download(video(), self.folder), "exists")
        self.assertEqual(self.files(), ["ayse_11.mp4"])
        self.assertEqual(self.read("ayse_11.mp4"), b"ilk")

    def test_bad_responses_leave_nothing(self):
        for response, text in (
                ({"status": 403}, "süresi dolmuş"),
                ({"status": 500}, "500"),
                ({"content_type": "text/html"}, "indirilemedi"),
                ({"length": 10}, "eksik"),
                ({"chunks": ()}, "eksik")):
            with self.subTest(response=response):
                self.response = response
                self.fails(video(), text)

    def test_only_https_is_requested(self):
        self.fails(video(url="file:///C:/Windows/win.ini"), "indirilemedi")
        self.assertEqual(self.requested, [])

    def test_post_without_address_is_an_error(self):
        self.fails(video(url=""), "adresi")
        self.fails(dict(carousel(), resources=[]), "adresi")

    def test_network_error_is_not_reported_as_folder_error(self):
        for error, expected in (
                (requests.ConnectionError(), requests.ConnectionError),
                (requests.exceptions.ChunkedEncodingError(), AppError)):
            def broken(url, error=error, **kwargs):
                raise error
            with self.assertRaises(expected) as caught:
                DownloadService(broken).download(video(), self.folder)
            self.assertNotIn("Klasöre", str(caught.exception))

    def test_unwritable_folder_has_its_own_message(self):
        with open(self.folder, "w", encoding="utf-8") as file:
            file.write("klasör değil")
        with self.assertRaisesRegex(AppError, "Klasöre yazılamadı"):
            self.service.download(video(), self.folder)

    def test_cancel_removes_the_partial_file(self):
        seen = []
        self.response = {"on_chunk": lambda: seen.append(1)}
        result = self.service.download(video(), self.folder, lambda: bool(seen))
        self.assertEqual(result, "cancelled")
        self.assertEqual(self.files(), [])

    def test_partial_file_is_named_after_the_post(self):
        # Silinemeden kalırsa hangi gönderiye ait olduğu anlaşılmalı.
        seen = []
        self.response = {"on_chunk": lambda: seen.extend(self.files())}
        self.service.download(video(), self.folder)
        self.assertTrue(seen[0].startswith("ayse_11.mp4."), seen)
        self.assertTrue(seen[0].endswith(".part"), seen)

    def test_stalled_connection_times_out_quickly(self):
        self.service.download(video(), self.folder)
        self.assertEqual(self.options["timeout"], (10, 5))

    def test_many_counts_results(self):
        self.service.download(video(), self.folder)
        progress = []
        with self.assertLogs("backend.download_service", "WARNING"):
            result = self.service.download_many(
                [video(), photo(), video(pk="9", url="")], self.folder,
                lambda done, total: progress.append((done, total)), lambda: False)
        self.assertEqual((result["total"], result["saved"], result["existing"],
                          result["failed"], result["cancelled"]),
                         (3, 1, 1, 1, False))
        self.assertEqual(progress[-1], (3, 3))

    def test_many_stops_after_three_failures_in_a_row(self):
        self.response = {"status": 403}
        with self.assertLogs("backend.download_service", "WARNING"):
            result = self.service.download_many(
                [video(pk=str(i)) for i in range(6)], self.folder,
                lambda done, total: None, lambda: False)
        self.assertEqual(result["failed"], 3)
        self.assertEqual(len(self.requested), 3)


if __name__ == "__main__":
    unittest.main()
