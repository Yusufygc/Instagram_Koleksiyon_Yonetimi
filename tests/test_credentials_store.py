"""Gerçek Windows kasasına ve kayıt defterine dokunulmaz."""
import unittest
from unittest import mock

from test_account_store import temp_settings

from backend.credentials_store import CredentialsStore


class CredentialsStoreTests(unittest.TestCase):
    def setUp(self):
        self.vault = {}

        def delete(service, name):
            del self.vault[name]

        for target, fake in (
                ("keyring.set_password",
                 lambda service, name, secret: self.vault.__setitem__(name, secret)),
                ("keyring.get_password", lambda service, name: self.vault.get(name)),
                ("keyring.delete_password", delete)):
            patcher = mock.patch(target, fake)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.settings = temp_settings(self)
        self.store = CredentialsStore(self.settings)

    def test_each_account_keeps_its_own_password(self):
        self.store.save("ayse", "bir")
        self.store.save("mehmet", "iki")
        self.assertEqual((self.store.load("ayse"), self.store.load("mehmet")),
                         ("bir", "iki"))

    def test_forgetting_one_account_keeps_the_other(self):
        self.store.save("ayse", "bir")
        self.store.save("mehmet", "iki")
        self.store.forget("ayse")
        self.assertEqual((self.store.load("ayse"), self.store.load("mehmet")),
                         ("", "iki"))

    def test_forgetting_an_account_without_a_password_is_quiet(self):
        with mock.patch("backend.credentials_store.logger") as logger:
            self.store.forget("yok")
        logger.warning.assert_not_called()

    def test_unavailable_vault_is_logged(self):
        with mock.patch("keyring.get_password", side_effect=RuntimeError("kasa yok")), \
                mock.patch("keyring.set_password", side_effect=RuntimeError("kasa yok")):
            with self.assertLogs("backend.credentials_store", "WARNING"):
                self.store.save("ayse", "bir")
            with self.assertLogs("backend.credentials_store", "WARNING"):
                self.assertEqual(self.store.load("ayse"), "")

    def test_single_account_setting_is_handed_over_once(self):
        self.settings.setValue("username", "ayse")
        self.settings.setValue("remember", True)
        self.assertEqual(self.store.take_legacy_username(), "ayse")
        self.assertEqual(self.store.take_legacy_username(), "")
        self.assertEqual(self.settings.allKeys(), [])


if __name__ == "__main__":
    unittest.main()
