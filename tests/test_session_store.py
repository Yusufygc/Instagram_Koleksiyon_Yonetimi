import json
import os
import tempfile
import unittest
from unittest import mock

from backend.session_store import SessionStore


class FakeClient:
    def __init__(self):
        self.loaded = []

    def dump_settings(self, path):
        with open(path, "w", encoding="utf-8") as file:
            json.dump({"uuids": {}}, file)

    def load_settings(self, path, override_app_version=False):
        self.loaded.append(path)


class SessionStoreTests(unittest.TestCase):
    def setUp(self):
        # Gerçek kullanıcı oturumuna dokunulmaması için her iki konum da geçici.
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        data_dir = os.path.join(temp.name, "data")
        app_dir = os.path.join(temp.name, "app")
        os.makedirs(data_dir)
        os.makedirs(app_dir)
        for patcher in (
            mock.patch("backend.session_store.get_user_data_dir", return_value=data_dir),
            mock.patch("sys.argv", [os.path.join(app_dir, "main.py")]),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.store = SessionStore()
        self.legacy = os.path.join(app_dir, "session.json")

    def applied(self, username):
        client = FakeClient()
        self.store.apply_to(client, username)
        return bool(client.loaded)

    def test_session_is_applied_only_to_its_owner(self):
        self.store.save_from(FakeClient(), "Ayse")
        self.assertTrue(self.applied(" ayse "))
        self.assertFalse(self.applied("mehmet"))

    def test_session_without_owner_is_not_applied(self):
        FakeClient().dump_settings(self.store.path)
        self.assertFalse(self.applied("ayse"))

    def test_unreadable_session_is_not_applied(self):
        with open(self.store.path, "w", encoding="utf-8") as file:
            file.write("{bozuk")
        self.assertFalse(self.applied("ayse"))

    def test_clear_removes_current_and_legacy_files(self):
        for path in (self.store.path, self.legacy):
            FakeClient().dump_settings(path)
        self.store.clear()
        self.assertFalse(os.path.exists(self.store.path))
        self.assertFalse(os.path.exists(self.legacy))


if __name__ == "__main__":
    unittest.main()
