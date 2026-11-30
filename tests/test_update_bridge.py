import threading
import unittest
from pathlib import Path
from unittest import mock

from test_qml_bridge import pump

from backend import update_service as us
from backend.update_bridge import MAX_RETRIES, UpdateBridge

INFO = us.UpdateInfo(version="9.0.0", tag="v9.0.0", asset_name="a.exe",
                     download_url="https://x", size=10, sha256="0" * 64,
                     sha256_url=None, notes="notlar", html_url="https://sayfa")


class FakeService:
    """update_service'in köprünün kullandığı kısmı; ağ ve program yok."""

    def __init__(self, found=INFO):
        self.found = found
        self.allowed = True
        self.checks = []
        self.skipped = []
        self.cleanups = 0
        self.launches = 0
        self.launch_error = None
        self.download_error = None
        self.release_download = threading.Event()
        self.release_download.set()
        self.download_cancelled = False

    def cleanup_downloads(self):
        self.cleanups += 1

    def update_check_allowed(self):
        return self.allowed

    def load_preferences(self):
        return us.UpdatePreferences(check_on_startup=self.allowed)

    def set_update_check_on_startup(self, enabled):
        self.allowed = enabled

    def skip_update_version(self, version):
        self.skipped.append(version)

    def release_page_url(self):
        return "https://sayfa/son"

    def check_for_new_version(self, ignore_skipped=False):
        self.checks.append(ignore_skipped)
        if isinstance(self.found, Exception):
            raise self.found
        return self.found

    def download_installer(self, info, progress=None):
        if self.download_error:
            raise self.download_error
        try:
            while not self.release_download.wait(0.01):
                progress(5, 10)
            progress(10, 10)
        except us.UpdateError:
            self.download_cancelled = True
            raise
        return Path("C:/gecici/a.exe")

    def launch_installer(self, installer, log_dir=None):
        self.launches += 1
        if self.launch_error:
            raise self.launch_error


class UpdateBridgeTests(unittest.TestCase):
    def make(self, **service):
        self.service = FakeService(**service)
        self.bridge = UpdateBridge(self.service)
        self.addCleanup(self.bridge.shutdown)
        self.quits = []
        self.bridge.quitRequested.connect(lambda: self.quits.append(True))
        return self.bridge

    def until(self, state):
        self.assertTrue(pump(lambda: self.bridge.state == state),
                        f"durum: {self.bridge.state} ({self.bridge.message})")

    def offered(self):
        self.make().startupCheck()
        self.until("available")

    def test_new_version_opens_the_dialog(self):
        self.offered()
        self.assertTrue(self.bridge.dialogOpen)
        self.assertEqual((self.bridge.newVersion, self.bridge.notes), ("9.0.0", "notlar"))

    def test_startup_check_is_silent_when_nothing_to_say(self):
        for found in (None, us.UpdateError("ağ yok")):
            with self.subTest(found=found):
                bridge = self.make(found=found)
                with mock.patch("backend.workers.logger"):
                    bridge.startupCheck()
                    self.assertTrue(pump(lambda bridge=bridge: self.service.checks
                                         and bridge.state == "idle"))
                self.assertFalse(bridge.dialogOpen)

    def test_disabled_check_sends_nothing(self):
        bridge = self.make()
        self.service.allowed = False
        bridge.startupCheck()
        self.assertEqual((bridge.state, self.service.checks), ("idle", []))

    def test_old_downloads_are_cleared_even_when_the_check_is_off(self):
        bridge = self.make()
        self.service.allowed = False
        bridge.startupCheck()
        self.assertEqual(self.service.cleanups, 1)

    def test_manual_check_always_answers_and_ignores_skip(self):
        self.make(found=None).checkNow()
        self.until("uptodate")
        self.assertTrue(self.bridge.dialogOpen)
        self.assertEqual(self.service.checks, [True])

    def test_skipped_version_is_remembered(self):
        self.offered()
        self.bridge.skipVersion()
        self.assertEqual(self.service.skipped, ["9.0.0"])
        self.assertFalse(self.bridge.dialogOpen)

    def test_update_downloads_installs_and_quits(self):
        self.offered()
        self.service.release_download.clear()
        self.bridge.startUpdate()
        self.assertTrue(pump(lambda: self.bridge.progress == 0.5))
        self.bridge.closeDialog()  # indirme sürerken kapanmaz
        self.assertTrue(self.bridge.dialogOpen)
        self.service.release_download.set()
        self.assertTrue(pump(lambda: self.quits))
        self.assertEqual(self.service.launches, 1)

    def test_progress_updates_only_the_progress_bar_once_per_percent(self):
        bridge = self.make()
        everything, progress = [], []
        bridge.changed.connect(lambda: everything.append(1))
        bridge.progressChanged.connect(lambda: progress.append(bridge.progress))
        for done in range(1, 1001):
            bridge._on_progress(done, 1000)
        self.assertEqual(everything, [])
        self.assertEqual(len(progress), 100)
        self.assertEqual(progress[-1], 1.0)

    def test_failed_download_is_reported(self):
        self.offered()
        self.service.download_error = us.UpdateError("özet uyuşmuyor")
        with self.assertLogs("backend.workers", "WARNING"):
            self.bridge.startUpdate()
            self.until("error")
        self.assertIn("özet uyuşmuyor", self.bridge.message)
        self.assertEqual(self.service.launches, 0)

    def test_windows_block_is_retried_then_given_up(self):
        self.offered()
        self.service.launch_error = us.InstallerBlockedError("engel")
        with mock.patch.object(self.bridge, "revealInstaller") as reveal, \
                self.assertLogs("backend.workers", "WARNING"):
            self.bridge.startUpdate()
            self.until("waiting")
            self.bridge.checkNow()  # bekleme sürerken yeni denetim başlamaz
            self.assertEqual(self.bridge.state, "waiting")
            self.bridge._attempt = MAX_RETRIES
            self.bridge._retry_install()
            self.until("blocked")
        reveal.assert_called_once()
        self.assertEqual(self.quits, [])

    def test_closing_the_app_cancels_the_download(self):
        self.offered()
        self.service.release_download.clear()
        with self.assertLogs("backend.workers", "WARNING"):
            self.bridge.startUpdate()
            self.assertTrue(pump(lambda: self.bridge.progress == 0.5))
            self.bridge.shutdown()
            self.assertTrue(pump(lambda: self.service.download_cancelled))
            self.assertTrue(pump(lambda: self.bridge.state == "error"))
        self.assertEqual(self.service.launches, 0)

    def test_release_page_uses_the_offered_version(self):
        self.offered()
        with mock.patch("webbrowser.open") as browser:
            self.bridge.openReleasePage()
        browser.assert_called_once_with("https://sayfa")


if __name__ == "__main__":
    unittest.main()
