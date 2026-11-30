"""Derleme denemesi: yalıtım, engel tanıma ve gerçek kurulum kaydının korunması.
Gerçek kayıt defterine ve gerçek Başlat menüsüne dokunulmaz."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import build_verify


class FakeKey:
    def __init__(self, values):
        self.values = values

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeWinreg:
    HKEY_CURRENT_USER = "HKCU"
    KEY_SET_VALUE = 2

    def __init__(self):
        self.keys = {}

    def OpenKey(self, root, path):
        if path not in self.keys:
            raise OSError("yok")
        return FakeKey(self.keys[path])

    def EnumValue(self, key, index):
        items = list(key.values.items())
        if index >= len(items):
            raise OSError("son")
        name, (data, kind) = items[index]
        return name, data, kind

    def CreateKeyEx(self, root, path, reserved, access):
        return FakeKey(self.keys.setdefault(path, {}))

    def SetValueEx(self, key, name, reserved, kind, data):
        key.values[name] = (data, kind)

    def DeleteKey(self, root, path):
        if self.keys.pop(path, None) is None:
            raise OSError("yok")


class FakeProcess:
    pid = 1

    def __init__(self, exit_code=None):
        self.exit_code = exit_code

    def poll(self):
        return self.exit_code

    def wait(self, timeout=None):
        return self.exit_code


class LaunchTests(unittest.TestCase):
    def run_check(self, popen):
        with mock.patch("subprocess.Popen", popen), mock.patch("subprocess.run"):
            return build_verify.launch_check(Path("x.exe"), seconds=0.2)

    def test_app_that_keeps_running_passes_with_isolated_environment(self):
        seen = {}

        def popen(args, env, cwd):
            seen.update(env)
            return FakeProcess()

        self.assertTrue(self.run_check(popen).ok)
        self.assertTrue(seen["INSTAGRAMKOLEKSIYON_HOME"])
        self.assertEqual(seen["INSTAGRAMKOLEKSIYON_NO_UPDATE_CHECK"], "1")
        self.assertNotIn("INSTAGRAM_PASSWORD", seen)

    def test_early_exit_fails(self):
        result = self.run_check(lambda *args, **kwargs: FakeProcess(exit_code=3))
        self.assertFalse(result.ok)
        self.assertIn("3", result.detail)

    def test_windows_block_is_named(self):
        def popen(*args, **kwargs):
            error = OSError("engel")
            error.winerror = 4551
            raise error

        result = self.run_check(popen)
        self.assertFalse(result.ok)
        self.assertIn("4551", result.detail)

    def test_selftest_reports_what_the_package_is_missing(self):
        def popen(args, env, cwd):
            report = Path(env["INSTAGRAMKOLEKSIYON_HOME"]) / "oz-sinama.txt"
            report.write_text("QtMultimedia yok", encoding="utf-8")
            return FakeProcess(exit_code=1)

        with mock.patch("subprocess.Popen", popen):
            result = build_verify.selftest_check(Path("x.exe"))
        self.assertFalse(result.ok)
        self.assertIn("QtMultimedia yok", result.detail)


class UpgradeTests(unittest.TestCase):
    """Kurulum dosyası eski sürümün dosyalarını bırakırsa deneme başarısız olur."""

    def trial(self, cleans):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        iss = Path(temp.name) / "a.iss"
        iss.write_text("AppId={{1111}\n", encoding="utf-8")

        def run(args, **kwargs):
            folder = [a for a in args if a.startswith("/DIR=")]
            if folder:
                target = Path(folder[0][5:])
                if cleans:
                    for name in build_verify.STALE_FILES:
                        (target / name).unlink(missing_ok=True)
                for name in ("x.exe", "unins000.exe"):
                    (target / name).write_bytes(b"x")
            return mock.Mock(returncode=0)

        with mock.patch("subprocess.run", run), \
                mock.patch.dict(sys.modules, {"winreg": FakeWinreg()}), \
                mock.patch.object(build_verify, "start_menu_dir_for",
                                  return_value=Path(temp.name) / "menu"), \
                mock.patch.object(build_verify, "launch_check",
                                  return_value=build_verify.CheckResult(True, "")):
            return build_verify.installer_check(Path("s.exe"), iss, "Ad", "x.exe")

    def test_leftovers_fail_the_trial(self):
        result = self.trial(cleans=False)
        self.assertFalse(result.ok)
        self.assertIn("kalıntı", result.detail)

    def test_clean_upgrade_passes(self):
        self.assertTrue(self.trial(cleans=True).ok)


class RegistrationTests(unittest.TestCase):
    APP_ID = "{1111}"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.menu = Path(temp.name) / "menu"
        self.winreg = FakeWinreg()
        patcher = mock.patch.dict(sys.modules, {"winreg": self.winreg})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.key = build_verify.uninstall_key_path(self.APP_ID)

    def test_real_installation_is_restored_after_the_trial(self):
        self.winreg.keys[self.key] = {"InstallLocation": ("C:\\gercek", 1)}
        self.menu.mkdir()
        (self.menu / "a.lnk").write_bytes(b"gercek")
        saved = build_verify.save_registration(self.APP_ID, self.menu)
        self.winreg.keys[self.key] = {"InstallLocation": ("C:\\gecici", 1)}
        (self.menu / "a.lnk").write_bytes(b"gecici")
        build_verify.restore_registration(self.APP_ID, saved, self.menu)
        self.assertEqual(self.winreg.keys[self.key]["InstallLocation"][0], "C:\\gercek")
        self.assertEqual((self.menu / "a.lnk").read_bytes(), b"gercek")

    def test_trial_leftovers_are_removed_when_nothing_was_installed(self):
        saved = build_verify.save_registration(self.APP_ID, self.menu)
        self.winreg.keys[self.key] = {"InstallLocation": ("C:\\gecici", 1)}
        self.menu.mkdir()
        (self.menu / "a.lnk").write_bytes(b"gecici")
        build_verify.restore_registration(self.APP_ID, saved, self.menu)
        self.assertNotIn(self.key, self.winreg.keys)
        self.assertFalse(self.menu.exists())

    def test_registration_is_restored_even_when_the_trial_fails(self):
        self.winreg.keys[self.key] = {"InstallLocation": ("C:\\gercek", 1)}
        iss = self.menu.parent / "a.iss"
        iss.write_text("AppId={{1111}\n", encoding="utf-8")

        def broken(*args, **kwargs):
            self.winreg.keys[self.key] = {"InstallLocation": ("C:\\gecici", 1)}
            raise RuntimeError("deneme çöktü")

        with mock.patch("subprocess.run", broken), \
                mock.patch.object(build_verify, "start_menu_dir_for",
                                  return_value=self.menu):
            with self.assertRaises(RuntimeError):
                build_verify.installer_check(Path("s.exe"), iss, "Ad", "x.exe")
        self.assertEqual(self.winreg.keys[self.key]["InstallLocation"][0], "C:\\gercek")


if __name__ == "__main__":
    unittest.main()
