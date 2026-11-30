import json
import os
import tempfile
import unittest
from unittest import mock

from backend.instagram_client import InstagramClient
from backend.session_store import SessionStore

TOKEN = "gizli-oturum-belirteci"


class FakeClient:
    def __init__(self):
        self.loaded = []
        self.override_app_version = False

    def get_settings(self):
        return {"authorization_data": {"sessionid": TOKEN}}

    def set_settings(self, settings):
        self.loaded.append(settings)


def write_plaintext(path, owner="ayse"):
    """Eski sürümlerin yazdığı şifresiz oturum dosyası."""
    settings = FakeClient().get_settings()
    if owner:
        settings["app_username"] = owner
    with open(path, "w", encoding="utf-8") as file:
        json.dump(settings, file)


def read_bytes(path):
    with open(path, "rb") as file:
        return file.read()


class SessionStoreTests(unittest.TestCase):
    def setUp(self):
        # Gerçek kullanıcı oturumuna dokunulmaması için her iki konum da geçici.
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.data_dir = os.path.join(temp.name, "data")
        self.app_dir = os.path.join(temp.name, "app")
        os.makedirs(self.data_dir)
        os.makedirs(self.app_dir)
        for patcher in (
            mock.patch("backend.session_store.get_user_data_dir",
                       return_value=self.data_dir),
            mock.patch("sys.argv", [os.path.join(self.app_dir, "main.py")]),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.path = os.path.join(self.data_dir, "session.json")
        self.legacy = os.path.join(self.app_dir, "session.json")

    def applied(self, store, username):
        client = FakeClient()
        store.apply_to(client, username)
        return bool(client.loaded)

    def assert_encrypted(self, path):
        content = read_bytes(path)
        self.assertNotIn(TOKEN.encode(), content)
        self.assertNotIn(b"ayse", content)

    def test_saved_session_is_not_readable_as_text(self):
        SessionStore().save_from(FakeClient(), "Ayse")
        self.assert_encrypted(self.path)

    def test_saved_session_is_restored_with_its_settings(self):
        SessionStore().save_from(FakeClient(), "Ayse")
        client = FakeClient()
        SessionStore().apply_to(client, "ayse")
        self.assertEqual(client.loaded[0]["authorization_data"], {"sessionid": TOKEN})
        self.assertTrue(client.override_app_version)

    def test_real_client_keeps_its_device_identity(self):
        first = InstagramClient()
        SessionStore().save_from(first, "ayse")
        second = InstagramClient()
        SessionStore().apply_to(second, "ayse")
        self.assertEqual(second.uuid, first.uuid)
        self.assertEqual(second.android_device_id, first.android_device_id)

    def test_session_is_applied_only_to_its_owner(self):
        store = SessionStore()
        store.save_from(FakeClient(), "Ayse")
        self.assertTrue(self.applied(store, " ayse "))
        self.assertFalse(self.applied(store, "mehmet"))

    def test_session_without_owner_is_not_applied(self):
        write_plaintext(self.path, owner=None)
        self.assertFalse(self.applied(SessionStore(), "ayse"))

    def test_unreadable_session_is_not_applied(self):
        store = SessionStore()
        store.save_from(FakeClient(), "ayse")
        damaged = read_bytes(self.path)[:-8]
        for content in (b"{bozuk", b"rastgele", damaged):
            with open(self.path, "wb") as file:
                file.write(content)
            with self.assertLogs("backend.session_store", "WARNING"):
                self.assertFalse(self.applied(store, "ayse"))

    def test_plaintext_session_is_encrypted_at_startup(self):
        write_plaintext(self.path)
        store = SessionStore()
        self.assert_encrypted(self.path)
        self.assertTrue(self.applied(store, "ayse"))

    def test_legacy_session_is_moved_and_encrypted(self):
        write_plaintext(self.legacy)
        store = SessionStore()
        self.assertFalse(os.path.exists(self.legacy))
        self.assert_encrypted(self.path)
        self.assertTrue(self.applied(store, "ayse"))

    def test_stale_legacy_copy_is_removed_and_current_session_kept(self):
        SessionStore().save_from(FakeClient(), "ayse")
        write_plaintext(self.legacy, owner="mehmet")
        store = SessionStore()
        self.assertFalse(os.path.exists(self.legacy))
        self.assertTrue(self.applied(store, "ayse"))

    def test_plaintext_is_kept_when_encryption_fails(self):
        write_plaintext(self.legacy)
        before = read_bytes(self.legacy)
        with mock.patch("backend.dpapi.protect", side_effect=OSError("yok")):
            with self.assertLogs("backend.session_store", "WARNING"):
                SessionStore()
        self.assertEqual(read_bytes(self.legacy), before)
        self.assertFalse(os.path.exists(self.path))

    def test_session_is_kept_when_app_and_data_folder_are_the_same(self):
        write_plaintext(self.path)
        with mock.patch("sys.argv", [os.path.join(self.data_dir, "main.py")]):
            store = SessionStore()
        self.assert_encrypted(self.path)
        self.assertTrue(self.applied(store, "ayse"))

    def test_clear_removes_current_and_legacy_files(self):
        store = SessionStore()
        store.save_from(FakeClient(), "ayse")
        write_plaintext(self.legacy)
        store.clear()
        self.assertFalse(os.path.exists(self.path))
        self.assertFalse(os.path.exists(self.legacy))


if __name__ == "__main__":
    unittest.main()
