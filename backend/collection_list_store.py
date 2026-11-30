import json
import logging

from PySide6.QtCore import QSettings

logger = logging.getLogger(__name__)


class CollectionListStore:
    """Hesap başına koleksiyon kimliği listeleri tutar (ör. "pins",
    "hidden"). Yalnızca bu bilgisayarda saklanır; Instagram'a istek gitmez."""

    def __init__(self, settings: QSettings = None):
        self._settings = settings or QSettings("InstagramKoleksiyonYoneticisi", "Ayarlar")

    def load(self, username, name):
        raw = self._settings.value(self._key(username, name), "", type=str)
        if not raw:
            return []
        try:
            ids = json.loads(raw)
            if not isinstance(ids, list):
                raise ValueError("liste değil")
        except ValueError:
            logger.warning("Koleksiyon listesi okunamadı: %s", name, exc_info=True)
            return []
        return [str(pk) for pk in ids]

    def save(self, username, name, ids):
        # JSON metni: QSettings tek öğeli listeyi metin olarak geri verebilir.
        self._settings.setValue(self._key(username, name), json.dumps(list(ids)))
        self._settings.sync()
        if self._settings.status() != QSettings.NoError:
            logger.warning("Koleksiyon listesi kaydedilemedi: %s", name)

    @staticmethod
    def _key(username, name):
        return name + "/" + username.strip().casefold()
