"""Güncelleme servisinin güvenlik kuralları. Ağ sahte `opener` ile; hiçbir
istek gitmez, hiçbir program başlatılmaz."""
import hashlib
import http.client
import io
import json
import os
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from backend import update_service as us
from backend.app_paths import HOME_ENV

REPO = "Yusufygc/Instagram_Koleksiyon_Yonetimi"
NAME = "InstagramKoleksiyonYoneticisi-Setup-1.2.0.exe"
BASE = f"https://github.com/{REPO}/releases/download/v1.2.0/"
DATA = b"kurulum-dosyasi"
SHA = hashlib.sha256(DATA).hexdigest()


def release(**changes):
    asset = {"name": NAME, "size": len(DATA), "digest": f"sha256:{SHA}",
             "browser_download_url": BASE + NAME}
    asset.update(changes.pop("asset", {}))
    payload = {"tag_name": "v1.2.0", "assets": [asset], "body": "not",
               "html_url": "https://kotu.example/x"}
    payload.update(changes)
    return payload


class BrokenResponse(io.BytesIO):
    """good_reads parça verip bağlantısı kopan yanıt."""

    def __init__(self, data, good_reads=1):
        super().__init__(data)
        self.good_reads = good_reads

    def read(self, size=-1):
        self.good_reads -= 1
        if self.good_reads < 0:
            raise http.client.IncompleteRead(b"")
        return super().read(4)


def opener_for(responses, seen=None):
    def open_request(request):
        if seen is not None:
            seen.append(request)
        value = responses[request.full_url]
        if isinstance(value, Exception):
            raise value
        return value if isinstance(value, io.IOBase) else io.BytesIO(value)
    return open_request


class VersionTests(unittest.TestCase):
    def test_versions_are_compared_as_numbers(self):
        self.assertTrue(us.is_newer("v2.10.0", "2.9.0"))
        self.assertFalse(us.is_newer("v1.0.0", "1.0.0"))
        self.assertFalse(us.is_newer("v2.0.0-rc1", "1.0.0"))


class ReleaseTests(unittest.TestCase):
    def test_newer_release_is_offered(self):
        info = us.release_to_update(release(), "1.0.0")
        self.assertEqual((info.version, info.asset_name, info.sha256),
                         ("1.2.0", NAME, SHA))
        # Tarayıcıda yanıttan gelen adres değil, deponun sayfası açılır
        self.assertEqual(info.html_url,
                         f"https://github.com/{REPO}/releases/tag/v1.2.0")

    def test_unsuitable_releases_are_ignored(self):
        for payload in ({}, release(draft=True), release(prerelease=True),
                        release(tag_name="v0.9.0"),
                        release(asset={"name": "baska.exe"})):
            with self.subTest(payload=payload.get("tag_name")):
                self.assertIsNone(us.release_to_update(payload, "1.0.0"))

    def test_untrusted_download_addresses_are_rejected(self):
        for url in ("http://github.com/" + BASE[19:] + NAME,
                    "https://kotu.example/" + NAME,
                    f"https://github.com/baska/depo/releases/download/v1/{NAME}",
                    BASE + "../../../../baska/depo/releases/download/v1/" + NAME,
                    BASE + "%2e%2e/%2e%2e/x/" + NAME):
            with self.subTest(url=url), self.assertRaises(us.UpdateError):
                us.release_to_update(
                    release(asset={"browser_download_url": url}), "1.0.0")

    def test_impossible_size_is_rejected(self):
        for size in (0, us.MAX_INSTALLER_BYTES + 1):
            with self.assertRaises(us.UpdateError):
                us.release_to_update(release(asset={"size": size}), "1.0.0")

    def test_size_that_is_not_a_number_is_rejected(self):
        for size in ("büyük", [1], None):
            with self.subTest(size=size), self.assertRaises(us.UpdateError):
                us.release_to_update(release(asset={"size": size}), "1.0.0")

    def test_only_a_well_formed_digest_is_trusted(self):
        for digest in (f"sha256:x {SHA}", f"sha256:{SHA}00", f"md5:{SHA}", SHA):
            with self.subTest(digest=digest):
                info = us.release_to_update(release(asset={"digest": digest}), "1.0.0")
                self.assertIsNone(info.sha256)
        upper = release(asset={"digest": "SHA256:" + SHA.upper()})
        self.assertEqual(us.release_to_update(upper, "1.0.0").sha256, SHA)

    def test_malformed_asset_list_is_ignored(self):
        self.assertIsNone(us.release_to_update(release(assets="x"), "1.0.0"))
        payload = release()
        payload["assets"].insert(0, "bozuk")
        self.assertEqual(us.release_to_update(payload, "1.0.0").asset_name, NAME)

    def test_untrusted_checksum_address_is_rejected(self):
        payload = release()
        payload["assets"].append({"name": NAME + ".sha256",
                                  "browser_download_url": "https://kotu.example/s"})
        with self.assertRaises(us.UpdateError):
            us.release_to_update(payload, "1.0.0")

    def test_connection_lost_while_checking_is_an_update_error(self):
        url = f"https://api.github.com/repos/{REPO}/releases/latest"
        with self.assertRaises(us.UpdateError):
            us.check_for_update("1.0.0", REPO,
                                opener_for({url: BrokenResponse(b"{}", good_reads=0)}))

    def test_repository_without_releases_means_no_update(self):
        url = f"https://api.github.com/repos/{REPO}/releases/latest"
        missing = urllib.error.HTTPError(url, 404, "yok", None, None)
        self.assertIsNone(us.check_for_update("1.0.0", REPO, opener_for({url: missing})))

    def test_check_sends_no_credentials(self):
        url = f"https://api.github.com/repos/{REPO}/releases/latest"
        seen = []
        us.check_for_update("1.0.0", REPO,
                            opener_for({url: json.dumps(release()).encode()}, seen))
        headers = {name.lower() for name, _ in seen[0].header_items()}
        self.assertEqual(headers, {"user-agent", "accept"})

    def test_redirects_leave_only_to_github(self):
        handler = us._SafeRedirectHandler()
        request = us._request(BASE + NAME, accept="*/*")
        with self.assertRaises(urllib.error.URLError):
            handler.redirect_request(request, None, 302, "x", {},
                                     "https://kotu.example/a.exe")


class DownloadTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def download(self, info, data=DATA, extra=None):
        responses = {BASE + NAME: data, **(extra or {})}
        return us.download_installer(info, self.folder, opener=opener_for(responses))

    def info(self, **asset):
        return us.release_to_update(release(asset=asset), "1.0.0")

    def refused(self, info, data=DATA, extra=None):
        with self.assertRaises(us.UpdateError):
            self.download(info, data, extra)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_verified_file_is_saved(self):
        self.assertEqual(self.download(self.info()).read_bytes(), DATA)

    def test_wrong_content_is_deleted(self):
        self.refused(self.info(), b"x" * len(DATA))

    def test_wrong_size_is_deleted(self):
        self.refused(self.info(), DATA + b"fazla")
        self.refused(self.info(), DATA[:-1])

    def test_connection_lost_midway_leaves_nothing(self):
        self.refused(self.info(), BrokenResponse(DATA))

    def test_connection_lost_on_the_checksum_file_leaves_nothing(self):
        payload = release(asset={"digest": ""})
        payload["assets"].append({"name": NAME + ".sha256",
                                  "browser_download_url": BASE + NAME + ".sha256"})
        info = us.release_to_update(payload, "1.0.0")
        self.refused(info, extra={BASE + NAME + ".sha256": BrokenResponse(b"a", good_reads=0)})

    def test_full_disk_leaves_nothing(self):
        real_open = Path.open

        def full_disk(path, mode="r", *args, **kwargs):
            handle = real_open(path, mode, *args, **kwargs)
            if "w" in mode:
                handle.write = mock.Mock(side_effect=OSError("disk dolu"))
            return handle

        with mock.patch.object(Path, "open", full_disk):
            self.refused(self.info())

    def test_locked_target_is_reported_and_keeps_the_old_file(self):
        target = self.folder / NAME
        target.write_bytes(b"eski")
        with mock.patch("os.replace", side_effect=PermissionError("kilitli")), \
                self.assertRaises(us.UpdateError):
            self.download(self.info())
        self.assertEqual({p.name: p.read_bytes() for p in self.folder.iterdir()},
                         {NAME: b"eski"})

    def test_older_download_with_the_same_name_is_overwritten(self):
        (self.folder / NAME).write_bytes(b"eski")
        self.assertEqual(self.download(self.info()).read_bytes(), DATA)
        self.assertEqual([p.name for p in self.folder.iterdir()], [NAME])

    def test_folder_that_cannot_be_created_is_reported(self):
        blocker = self.folder / "dosya"
        blocker.write_bytes(b"x")
        with self.assertRaises(us.UpdateError):
            us.download_installer(self.info(), blocker / "alt",
                                  opener=opener_for({BASE + NAME: DATA}))

    def test_unexpected_error_still_removes_the_partial_file(self):
        def broken(done, total):
            raise RuntimeError("beklenmedik")

        with self.assertRaises(RuntimeError):
            us.download_installer(self.info(), self.folder, progress=broken,
                                  opener=opener_for({BASE + NAME: DATA}))
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_missing_checksum_refuses_the_update(self):
        self.refused(self.info(digest=""))

    def test_checksum_file_is_used_when_there_is_no_digest(self):
        payload = release(asset={"digest": ""})
        payload["assets"].append({"name": NAME + ".sha256",
                                  "browser_download_url": BASE + NAME + ".sha256"})
        info = us.release_to_update(payload, "1.0.0")
        path = self.download(info, extra={BASE + NAME + ".sha256": f"{SHA} *{NAME}".encode()})
        self.assertEqual(path.name, NAME)

    def test_progress_error_cancels_and_removes_the_partial_file(self):
        def cancel(done, total):
            raise us.UpdateError("iptal")

        with self.assertRaises(us.UpdateError):
            us.download_installer(self.info(), self.folder, progress=cancel,
                                  opener=opener_for({BASE + NAME: DATA}))
        self.assertEqual(list(self.folder.iterdir()), [])


class InstallTests(unittest.TestCase):
    def blocked(self, *args, **kwargs):
        error = OSError("engel")
        error.winerror = 4551
        raise error

    def test_only_the_expected_file_name_is_started(self):
        started = []
        with self.assertRaises(us.UpdateError):
            us.launch_installer(Path("C:/x/kotu.exe"), popen=lambda *a, **k: started.append(a))
        self.assertEqual(started, [])

    def test_fixed_arguments_without_a_shell(self):
        started = {}
        us.launch_installer(Path("C:/x") / NAME,
                            popen=lambda args, **options: started.update(args=args, **options))
        self.assertEqual(started["args"][1:4],
                         ["/SILENT", "/SUPPRESSMSGBOXES", "/CLOSEAPPLICATIONS"])
        self.assertNotIn("shell", started)

    def test_block_falls_back_and_then_reports(self):
        tried = []
        us.launch_installer(Path("C:/x") / NAME, popen=self.blocked,
                            shell_execute=lambda path, params: tried.append(path) or 42)
        self.assertEqual(len(tried), 1)
        with self.assertRaises(us.InstallerBlockedError):
            us.launch_installer(Path("C:/x") / NAME, popen=self.blocked,
                                shell_execute=lambda path, params: 5)


class CleanupTests(unittest.TestCase):
    PREFIX = "InstagramKoleksiyonYoneticisi-Setup-"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def files(self, *names):
        for name in names:
            (self.folder / name).write_bytes(b"x")

    def left(self):
        return sorted(path.name for path in self.folder.iterdir())

    def test_installed_and_older_installers_are_removed(self):
        newer = self.PREFIX + "1.3.0.exe"
        self.files(self.PREFIX + "1.1.0.exe", self.PREFIX + "1.2.0.exe", newer,
                   self.PREFIX + "1.3.0.exe.part", "install.log", "baska.exe")
        us.cleanup_downloads("1.2.0", self.folder)
        # Daha yeni dosya elle kurulmayı bekliyor olabilir
        self.assertEqual(self.left(), sorted([newer, "install.log", "baska.exe"]))

    def test_locked_file_is_left_for_next_time(self):
        self.files(self.PREFIX + "1.1.0.exe")
        with mock.patch.object(Path, "unlink", side_effect=PermissionError("kilitli")):
            us.cleanup_downloads("1.2.0", self.folder)
        self.assertEqual(self.left(), [self.PREFIX + "1.1.0.exe"])

    def test_missing_folder_is_fine(self):
        us.cleanup_downloads("1.2.0", self.folder / "yok")


class PreferenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        patcher = mock.patch.dict(os.environ, {HOME_ENV: temp.name,
                                               us.NO_UPDATE_CHECK_ENV: ""})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_choices_are_remembered(self):
        self.assertTrue(us.load_preferences().check_on_startup)
        us.set_update_check_on_startup(False)
        us.skip_update_version("1.2.0")
        prefs = us.load_preferences()
        self.assertEqual((prefs.check_on_startup, prefs.skipped_version), (False, "1.2.0"))
        self.assertFalse(us.update_check_allowed())

    def test_failed_write_keeps_the_old_choices_and_does_not_raise(self):
        us.skip_update_version("1.2.0")
        with mock.patch("os.replace", side_effect=OSError("disk dolu")),                 self.assertLogs("backend.update_service", "WARNING"):
            us.skip_update_version("1.3.0")
        self.assertEqual(us.load_preferences().skipped_version, "1.2.0")

    def test_environment_can_turn_the_check_off(self):
        with mock.patch.dict(os.environ, {us.NO_UPDATE_CHECK_ENV: "1"}):
            self.assertFalse(us.update_check_allowed())

    def test_skipped_version_is_hidden_unless_asked(self):
        us.skip_update_version("1.2.0")
        info = us.release_to_update(release(), "1.0.0")
        with mock.patch.object(us, "check_for_update", return_value=info):
            self.assertIsNone(us.check_for_new_version())
            self.assertIs(us.check_for_new_version(ignore_skipped=True), info)


if __name__ == "__main__":
    unittest.main()
