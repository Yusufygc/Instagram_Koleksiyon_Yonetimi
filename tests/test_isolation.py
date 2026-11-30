"""Derleme denemesi gerçek kullanıcı verisine dokunmamalı."""
import os
import tempfile
import unittest
from unittest import mock

from qt_app import app as _app  # noqa: F401 - Qt uygulamasini kurar

from PySide6.QtCore import QSettings

from backend.app_paths import HOME_ENV, app_settings, get_user_data_dir, is_isolated
from backend.credentials_store import CredentialsStore
from backend.session_store import SessionStore


class IsolationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = temp.name
        self.home = os.path.join(temp.name, "veri")
        patcher = mock.patch.dict(os.environ, {HOME_ENV: self.home})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_data_folder_follows_the_override(self):
        self.assertEqual(get_user_data_dir(), self.home)
        self.assertTrue(os.path.isdir(self.home))
        self.assertTrue(is_isolated())

    def test_settings_go_to_a_file_not_the_registry(self):
        settings = app_settings()
        self.assertEqual(settings.format(), QSettings.IniFormat)
        self.assertTrue(os.path.normpath(settings.fileName()).startswith(self.home))

    def test_normal_run_uses_the_registry(self):
        with mock.patch.dict(os.environ, {HOME_ENV: ""}):
            self.assertFalse(is_isolated())
            self.assertEqual(app_settings().format(), QSettings.NativeFormat)

    def test_saved_login_is_not_read(self):
        with mock.patch("keyring.get_password",
                        side_effect=AssertionError("kasa okundu")):
            self.assertEqual(CredentialsStore().take_legacy_username(), "")

    def test_session_next_to_the_app_is_left_alone(self):
        legacy = os.path.join(self.root, "session.json")
        with open(legacy, "w", encoding="utf-8") as file:
            file.write('{"app_username": "ayse"}')
        with mock.patch("sys.argv", [os.path.join(self.root, "main.py")]):
            store = SessionStore()
            store.clear("ayse")
        with open(legacy, encoding="utf-8") as file:
            self.assertEqual(file.read(), '{"app_username": "ayse"}')


if __name__ == "__main__":
    unittest.main()
