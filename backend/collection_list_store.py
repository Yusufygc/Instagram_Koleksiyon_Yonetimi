import json
import logging

from PySide6.QtCore import QSettings

from .account_store import account_key
from .app_paths import app_settings, read_json_list

logger = logging.getLogger(__name__)


class CollectionListStore:
    """Hesap başına koleksiyon kimliği listeleri tutar (ör. "pins",
    "hidden"). Yalnızca bu bilgisayarda saklanır; Instagram'a istek gitmez."""

    def __init__(self, settings: QSettings = None):
        self._settings = settings or app_settings()

    def load(self, username, name):
        try:
            return read_json_list(self._settings, self._key(username, name))
        except ValueError:
            logger.warning("Koleksiyon listesi okunamadı: %s", name, exc_info=True)
            return []

    def save(self, username, name, ids):
        # JSON metni: QSettings tek öğeli listeyi metin olarak geri verebilir.
        self._settings.setValue(self._key(username, name), json.dumps(list(ids)))
        self._settings.sync()
        if self._settings.status() != QSettings.NoError:
            logger.warning("Koleksiyon listesi kaydedilemedi: %s", name)

    @staticmethod
    def _key(username, name):
        return name + "/" + account_key(username)
