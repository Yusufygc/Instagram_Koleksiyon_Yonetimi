import os
import tempfile
import unittest

from qt_app import app as _app  # noqa: F401 - Qt uygulamasini kurar

from PySide6.QtCore import QSettings

from backend.account_store import AccountStore


def temp_settings(test):
    """Gerçek kayıt defterine yazılmaz."""
    temp = tempfile.TemporaryDirectory()
    test.addCleanup(temp.cleanup)
    return QSettings(os.path.join(temp.name, "a.ini"), QSettings.IniFormat)


class AccountStoreTests(unittest.TestCase):
    def setUp(self):
        self.settings = temp_settings(self)
        self.store = AccountStore(self.settings)

    def test_starts_empty(self):
        self.assertEqual((self.store.names(), self.store.last()), ([], ""))

    def test_added_accounts_are_kept_in_order_and_remembered(self):
        self.store.add("ayse")
        self.store.add("mehmet")
        again = AccountStore(self.settings)
        self.assertEqual((again.names(), again.last()),
                         (["ayse", "mehmet"], "mehmet"))

    def test_same_account_is_listed_once_with_its_first_spelling(self):
        self.store.add("Ayse")
        self.store.add("mehmet")
        # Kayıtlı şifre ilk yazımla saklanır; yazım değişmemeli
        self.assertEqual(self.store.add(" ayse "), "Ayse")
        self.assertEqual((self.store.names(), self.store.last()),
                         (["Ayse", "mehmet"], "Ayse"))

    def test_single_account_survives_a_reload(self):
        self.store.add("ayse")
        self.assertEqual(AccountStore(self.settings).names(), ["ayse"])

    def test_removing_the_last_used_account_picks_another(self):
        self.store.add("ayse")
        self.store.add("mehmet")
        self.store.remove("MEHMET")
        self.assertEqual((self.store.names(), self.store.last()), (["ayse"], "ayse"))
        self.store.remove("ayse")
        self.assertEqual((self.store.names(), self.store.last()), ([], ""))

    def test_damaged_list_is_reported_and_treated_as_empty(self):
        self.settings.setValue("accounts", "{bozuk")
        with self.assertLogs("backend.account_store", "WARNING"):
            self.assertEqual(self.store.names(), [])


if __name__ == "__main__":
    unittest.main()
