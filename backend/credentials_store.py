import logging

import keyring

from .app_paths import app_settings

logger = logging.getLogger(__name__)

KEYRING_SERVICE = "InstagramKoleksiyonYoneticisi"


class CredentialsStore:
    """Hatırlanan şifreleri hesap başına işletim sisteminin kimlik bilgisi
    deposunda (Windows Credential Manager, keyring üzerinden) tutar. Kayıtlı
    şifre yalnızca süresi dolan oturumu yenilemek için kullanılır."""

    def __init__(self, settings=None):
        self._settings = settings or app_settings()

    def load(self, username):
        """Kayıtlı şifre; yoksa veya depo okunamazsa boş metin."""
        try:
            return keyring.get_password(KEYRING_SERVICE, username) or ""
        except Exception:
            logger.warning("Kayıtlı şifre okunamadı", exc_info=True)
            return ""

    def save(self, username, password):
        try:
            keyring.set_password(KEYRING_SERVICE, username, password)
        except Exception:
            logger.warning("Şifre kaydedilemedi", exc_info=True)

    def forget(self, username):
        try:
            if keyring.get_password(KEYRING_SERVICE, username) is not None:
                keyring.delete_password(KEYRING_SERVICE, username)
        except Exception:
            logger.warning("Kayıtlı şifre silinemedi", exc_info=True)

    def take_legacy_username(self):
        """Tek hesaplı sürümün hatırladığı kullanıcı adını bir kez verir ve
        eski ayarı siler. Şifre aynı adla kasada kalır."""
        username = self._settings.value("username", "", type=str)
        self._settings.remove("username")
        self._settings.remove("remember")
        self._settings.sync()
        return username
