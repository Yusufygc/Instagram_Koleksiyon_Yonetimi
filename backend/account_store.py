import json
import logging

from .app_paths import app_settings

logger = logging.getLogger(__name__)

_NAMES = "accounts"
_LAST = "lastAccount"


def account_key(username):
    """Aynı hesabın farklı yazımları aynı sayılır."""
    return username.strip().casefold()


class AccountStore:
    """Eklenen hesapların adları ve son kullanılanı. Şifre ve oturum burada
    tutulmaz."""

    def __init__(self, settings=None):
        self._settings = settings or app_settings()

    def names(self):
        raw = self._settings.value(_NAMES, "", type=str)
        if not raw:
            return []
        try:
            names = json.loads(raw)
            if not isinstance(names, list):
                raise ValueError("liste değil")
        except ValueError:
            logger.warning("Hesap listesi okunamadı", exc_info=True)
            return []
        return [str(name) for name in names]

    def find(self, username):
        """Listedeki yazımıyla hesap adı; yoksa None."""
        key = account_key(username)
        return next((name for name in self.names() if account_key(name) == key), None)

    def last(self):
        names = self.names()
        saved = self.find(self._settings.value(_LAST, "", type=str))
        return saved or (names[0] if names else "")

    def add(self, username):
        """Hesabı ekler ve son kullanılan yapar; listedeki yazımını döndürür."""
        stored = self.find(username)
        if stored is None:
            stored = username.strip()
            self._save(self.names() + [stored])
        self._settings.setValue(_LAST, stored)
        self._settings.sync()
        return stored

    def remove(self, username):
        key = account_key(username)
        self._save([name for name in self.names() if account_key(name) != key])

    def _save(self, names):
        # JSON metni: QSettings tek öğeli listeyi metin olarak geri verebilir.
        self._settings.setValue(_NAMES, json.dumps(names))
        self._settings.sync()
        if self._settings.status() != self._settings.Status.NoError:
            logger.warning("Hesap listesi kaydedilemedi")
