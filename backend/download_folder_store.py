import logging
import os

from PySide6.QtCore import QSettings, QStandardPaths

logger = logging.getLogger(__name__)

_KEY = "downloadFolder"


class DownloadFolderStore:
    """İndirme klasörünü saklar. Seçim yapılmadıysa Windows İndirilenler
    klasörü içindeki "Instagram" kullanılır."""

    def __init__(self, settings: QSettings = None):
        self._settings = settings or QSettings("InstagramKoleksiyonYoneticisi", "Ayarlar")

    def load(self):
        saved = self._settings.value(_KEY, "", type=str)
        if saved:
            return saved
        downloads = QStandardPaths.writableLocation(QStandardPaths.DownloadLocation)
        return os.path.normpath(os.path.join(downloads, "Instagram"))

    def save(self, path):
        self._settings.setValue(_KEY, path)
        self._settings.sync()
        if self._settings.status() != QSettings.NoError:
            logger.warning("İndirme klasörü kaydedilemedi")
