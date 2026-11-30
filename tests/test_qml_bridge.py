import gc
import os
import threading
import time
import unittest
import weakref

from qt_app import app as _app

from backend.qml_bridge import Backend, download_summary


class FakeInstagram:
    def login(self, username, password):
        pass

    def __init__(self):
        self.release_slow = threading.Event()
        self.slow_cancelled = None
        self.cover_calls = []

    def cover_for(self, collection_pk):
        self.cover_calls.append(collection_pk)
        return ""

    def medias(self, collection_pk, should_cancel=None, on_page=None):
        if collection_pk == "paged":
            on_page([{"id": "1"}])
            on_page([{"id": "2"}])
            return [{"id": "1"}, {"id": "2"}]
        if collection_pk == "slow":
            self.release_slow.wait(5)
            on_page([{"id": "gec"}])
            self.slow_cancelled = bool(should_cancel())
            return None if self.slow_cancelled else []
        if collection_pk == "bad":
            raise RuntimeError("liste alınamadı")
        return [{"id": "1"}]

    def remove_medias(self, pks, collection_pk, on_progress, should_cancel):
        removed = []
        for done, pk in enumerate(pks, start=1):
            if should_cancel():
                break
            removed.append(pk)
            on_progress(done, len(pks))
            time.sleep(0.02)
        return {"total": len(pks), "removed_ids": removed, "failed": 0,
                "cancelled": len(removed) < len(pks), "error": None}

    def add_medias(self, pks, target_pk, on_progress, should_cancel):
        added = list(pks)[:1] if target_pk == "kismi" else list(pks)
        return {"total": len(pks), "added_ids": added,
                "failed": len(pks) - len(added), "cancelled": False, "error": None}

    def delete_collection(self, collection_pk, on_progress, should_cancel):
        raise ValueError("Bu koleksiyon silinemez.")


class FakeCredentials:
    def forget(self, username=None):
        pass


class FakeOcr:
    def is_available(self):
        return True

    def extract_text(self, *args):
        return "metin"


class FakeDownloads:
    def __init__(self):
        self.release = threading.Event()
        self.calls = []
        self.results = []

    def download(self, media, folder, should_cancel=lambda: False):
        self.calls.append(media["id"])
        if media["id"] == "hata":
            raise RuntimeError("olmadı")
        if media["id"] == "takili":
            # Takılı okuma: iptal ancak okuma zaman aşımına uğrayınca görülür.
            time.sleep(3)
        while not self.release.wait(0.01):
            if should_cancel():
                self.results.append("cancelled")
                return "cancelled"
        self.results.append("saved")
        return "saved"

    def download_many(self, medias, folder, on_progress, should_cancel):
        return {"total": len(medias), "saved": len(medias), "existing": 0,
                "failed": 0, "cancelled": False, "error": None}


class FakeFolderStore:
    def __init__(self):
        self.path = "C:/indirme"

    def load(self):
        return self.path

    def save(self, path):
        self.path = path


def pump(condition, timeout=5.0):
    end = time.time() + timeout
    while time.time() < end:
        _app.processEvents()
        if condition():
            return True
        time.sleep(0.005)
    return False


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.instagram = FakeInstagram()
        self.downloads = FakeDownloads()
        self.backend = Backend(self.instagram, FakeCredentials(), FakeOcr(),
                               download_service=self.downloads,
                               folder_store=FakeFolderStore())
        self.addCleanup(self.backend.shutdown)
        self.events = []
        for name in ("mediasPage", "mediasLoaded", "mediasFailed", "removalStarted",
                     "removalProgress", "removalFinished", "textRecognized",
                     "downloadFinished"):
            getattr(self.backend, name).connect(self._recorder(name))

    def _recorder(self, name):
        def record(*args):
            self.events.append((name, args))
        return record

    def named(self, name):
        return [args for event, args in self.events if event == name]

    def test_media_results_carry_collection_id(self):
        self.backend.loadMedias("7")
        self.assertTrue(pump(lambda: len(self.events) == 1))
        self.backend.loadMedias("bad")
        self.assertTrue(pump(lambda: len(self.events) == 2))
        self.assertEqual(self.named("mediasLoaded")[0][0], "7")
        self.assertEqual(self.named("mediasFailed")[0], ("bad", "liste alınamadı"))

    def test_pages_arrive_before_the_full_list(self):
        self.backend.loadMedias("paged")
        self.assertTrue(pump(lambda: self.named("mediasLoaded")))
        self.assertEqual([name for name, _ in self.events],
                         ["mediasPage", "mediasPage", "mediasLoaded"])
        self.assertEqual([args[1][0]["id"] for args in self.named("mediasPage")],
                         ["1", "2"])

    def test_single_download_reports_once_per_post(self):
        self.backend.downloadMedia({"id": "5"})
        self.backend.downloadMedia({"id": "5"})
        self.assertTrue(self.backend.isDownloading("5"))
        self.downloads.release.set()
        self.assertTrue(pump(lambda: self.named("downloadFinished")))
        self.assertEqual(self.named("downloadFinished"), [("5", True, "İndirildi")])
        self.assertEqual(self.downloads.calls, ["5"])
        self.assertFalse(self.backend.isDownloading("5"))

    def test_failed_single_download_can_be_retried(self):
        with self.assertLogs("backend.workers", "WARNING"):
            self.backend.downloadMedia({"id": "hata"})
            self.assertTrue(pump(lambda: self.named("downloadFinished")))
        self.assertEqual(self.named("downloadFinished")[0], ("hata", False, "olmadı"))
        self.assertFalse(self.backend.isDownloading("hata"))

    def test_single_download_does_not_block_other_jobs(self):
        self.backend.downloadMedia({"id": "5"})
        self.backend.unsaveMedias(["1"], "7")
        self.assertTrue(pump(lambda: self.named("removalFinished")))
        self.assertEqual(self.named("downloadFinished"), [])

    def test_shutdown_cancels_single_download(self):
        self.backend.downloadMedia({"id": "5"})
        self.assertTrue(pump(lambda: self.downloads.calls))
        self.backend.shutdown()
        # shutdown, yarım dosya silinene kadar bekler
        self.assertEqual(self.downloads.results, ["cancelled"])

    def test_shutdown_waits_out_a_stalled_read(self):
        self.backend.downloadMedia({"id": "takili"})
        self.assertTrue(pump(lambda: self.downloads.calls))
        self.backend.shutdown()
        self.assertEqual(self.downloads.results, ["cancelled"])

    def test_bulk_download_summary_removes_nothing(self):
        self.backend.downloadMedias([{"id": "1"}, {"id": "2"}], "7")
        self.assertTrue(pump(lambda: self.named("removalFinished")))
        collection, summary = self.named("removalFinished")[0]
        self.assertEqual((collection, summary["kind"], summary["removedIds"],
                          summary["deleted"], summary["success"], summary["message"]),
                         ("7", "download", [], False, True, "2 gönderi indirildi."))

    def test_partial_bulk_download_summary_explains_what_happened(self):
        summary = download_summary({"total": 4, "saved": 1, "existing": 1,
                                    "failed": 1, "cancelled": True,
                                    "error": RuntimeError("olmadı")})
        self.assertFalse(summary["success"])
        for part in ("iptal", "1 gönderi indirildi.", "1 gönderi zaten vardı.",
                     "1 gönderide hata", "olmadı"):
            self.assertIn(part, summary["message"])

    def test_folder_changes_only_for_a_real_choice(self):
        before = self.backend.downloadFolder()
        self.assertEqual(self.backend.setDownloadFolder(""), before)
        chosen = self.backend.setDownloadFolder("file:///C:/Videolar")
        self.assertEqual(os.path.normpath(chosen), os.path.normpath("C:/Videolar"))

    def test_every_result_is_delivered(self):
        results = []
        for number in range(100):
            self.backend._run(lambda number=number: number, results.append, results.append)
        self.assertTrue(pump(lambda: len(results) == 100))
        self.assertEqual(sorted(results), list(range(100)))

    def test_finished_task_releases_what_it_captured(self):
        # Giriş görevi şifreyi yakalar; görev bitince bellekte kalmamalı.
        class Secret:
            pass

        refs, done = [], []
        for _ in range(100):
            secret = Secret()
            refs.append(weakref.ref(secret))
            self.backend._run(lambda secret=secret: None, done.append, done.append)
            del secret

        def released():
            gc.collect()
            return len(done) == 100 and not any(ref() for ref in refs)

        self.assertTrue(pump(released), f"{sum(1 for r in refs if r())} değer bellekte")

    def test_errors_reach_the_error_callback(self):
        errors = []
        with self.assertLogs("backend.workers", "WARNING"):
            self.backend._run(lambda: 1 / 0, lambda _: None, errors.append)
            self.assertTrue(pump(lambda: errors))
        self.assertIsInstance(errors[0], ZeroDivisionError)

    def test_cancelled_media_load_reports_nothing(self):
        self.backend.loadMedias("slow")
        self.backend.cancelMediaLoad()
        self.instagram.release_slow.set()
        self.assertTrue(pump(lambda: self.instagram.slow_cancelled is not None))
        pump(lambda: False, timeout=0.2)
        self.assertTrue(self.instagram.slow_cancelled)
        self.assertEqual(self.events, [])

    def test_new_media_load_cancels_the_previous_one(self):
        self.backend.loadMedias("slow")
        self.backend.loadMedias("7")
        self.instagram.release_slow.set()
        self.assertTrue(pump(lambda: self.instagram.slow_cancelled is not None
                             and self.named("mediasLoaded")))
        pump(lambda: False, timeout=0.2)
        self.assertEqual([args[0] for args in self.named("mediasLoaded")], ["7"])

    def test_removal_stops_cover_requests(self):
        self.backend.loadCovers(["1", "2", "3"])
        self.assertTrue(pump(lambda: self.instagram.cover_calls))
        self.backend.unsaveMedias(["x"], "7")
        pump(lambda: False, timeout=1.3)
        self.assertEqual(self.instagram.cover_calls, ["1"])

    def test_removal_reports_progress_and_summary(self):
        self.backend.unsaveMedias(["1", "2"], "7")
        self.assertTrue(pump(lambda: self.named("removalFinished")
                             and len(self.named("removalProgress")) == 2))
        collection_id, summary = self.named("removalFinished")[0]
        self.assertEqual(collection_id, "7")
        self.assertTrue(summary["success"])
        self.assertEqual(list(summary["removedIds"]), ["1", "2"])

    def test_only_one_removal_at_a_time_and_cancel(self):
        self.backend.unsaveMedias([str(i) for i in range(100)], "7")
        self.backend.unsaveMedias(["x"], "8")
        self.backend.cancelRemoval()
        self.assertTrue(pump(lambda: self.named("removalFinished")))
        self.assertEqual(len(self.named("removalStarted")), 1)
        self.assertFalse(self.named("removalFinished")[0][1]["success"])

    def test_adding_reports_nothing_as_removed(self):
        self.backend.addMedias(["1", "2"], "7", "9")
        self.assertTrue(pump(lambda: self.named("removalFinished")))
        collection_id, summary = self.named("removalFinished")[0]
        self.assertEqual(collection_id, "7")
        self.assertEqual((summary["kind"], list(summary["removedIds"]),
                          summary["addedCount"], summary["success"]),
                         ("add", [], 2, True))
        self.assertEqual(summary["message"], "2/2 gönderi koleksiyona eklendi.")
        title, note = self.named("removalStarted")[0]
        self.assertEqual(note, "Eklenenler koleksiyonda kalır.")

    def test_partial_add_says_so(self):
        self.backend.addMedias(["1", "2"], "7", "kismi")
        self.assertTrue(pump(lambda: self.named("removalFinished")))
        summary = self.named("removalFinished")[0][1]
        self.assertFalse(summary["success"])
        self.assertIn("1/2 gönderi koleksiyona eklendi.", summary["message"])
        self.assertIn("1 gönderide hata oluştu.", summary["message"])
        self.assertNotIn("geri gelmez", summary["message"])

    def test_rejected_delete_finishes_with_message(self):
        self.backend.deleteCollection("ALL_MEDIA_AUTO_COLLECTION")
        self.assertTrue(pump(lambda: self.named("removalFinished")))
        self.assertEqual(self.named("removalFinished")[0][1]["message"],
                         "Bu koleksiyon silinemez.")

    def test_ocr_result_carries_request_id(self):
        self.backend.recognizeTextInRegion(42, "x", 0, 0, 1, 1)
        self.assertTrue(pump(lambda: self.named("textRecognized")))
        self.assertEqual(self.named("textRecognized")[0], (42, "metin"))


if __name__ == "__main__":
    unittest.main()
