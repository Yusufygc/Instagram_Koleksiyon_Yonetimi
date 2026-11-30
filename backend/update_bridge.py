"""Uygulama içi güncelleme köprüsü: denetim, indirme, kurulum ve Windows
engelinde bekleyip yeniden deneme. İş mantığı update_service'tedir."""

import logging
import subprocess
import threading
import webbrowser

from PySide6.QtCore import Property, QObject, QThreadPool, QTimer, Signal, Slot

from version import __version__

from . import update_service
from .update_service import InstallerBlockedError, UpdateError, UpdateInfo
from .workers import Worker

logger = logging.getLogger(__name__)

RETRY_INTERVAL_MS = 15_000  # Windows engeli: 15 sn aralıkla
MAX_RETRIES = 40            # en çok 40 kez (10 dk)
QUIT_DELAY_MS = 1_500       # kurulum başladıktan sonra kapanmadan önce


def _text(exc):
    return str(exc) if isinstance(exc, UpdateError) else \
        f"Beklenmeyen bir hata oluştu. (Ayrıntı: {type(exc).__name__})"


class UpdateBridge(QObject):
    """state: idle, checking, uptodate, available, downloading, installing,
    waiting (engellendi, yeniden denenecek), blocked, error."""

    changed = Signal()
    # Ayrı sinyal: changed bütün özellikleri (tercih dosyası dahil) yeniden okutur.
    progressChanged = Signal()
    quitRequested = Signal()
    _progressed = Signal(int, int)
    _delivered = Signal(object, object)

    def __init__(self, service=update_service, parent=None):
        super().__init__(parent)
        self._service = service
        self._state = "idle"
        self._message = ""
        self._dialog_open = False
        self._progress = 0.0
        self._info = None
        self._installer = None
        self._attempt = 0
        self._manual = False
        self._cancel = threading.Event()
        self._retry_timer = QTimer(self)
        self._retry_timer.setInterval(RETRY_INTERVAL_MS)
        self._retry_timer.timeout.connect(self._retry_install)
        self._progressed.connect(self._on_progress)
        self._delivered.connect(self._on_delivered)

    # --- QML özellikleri ---

    @Property(str, notify=changed)
    def state(self):
        return self._state

    @Property(bool, notify=changed)
    def dialogOpen(self):
        return self._dialog_open

    @Property(str, notify=changed)
    def message(self):
        return self._message

    @Property(float, notify=progressChanged)
    def progress(self):
        return self._progress

    @Property(str, constant=True)
    def currentVersion(self):
        return __version__

    @Property(str, notify=changed)
    def newVersion(self):
        return self._info.version if self._info else ""

    @Property(str, notify=changed)
    def notes(self):
        return self._info.notes if self._info else ""

    @Property(bool, notify=changed)
    def busy(self):
        return self._state in ("checking", "downloading", "installing")

    @Property(bool, notify=changed)
    def checkOnStartup(self):
        return self._service.load_preferences().check_on_startup

    # --- Yardımcılar ---

    def _set(self, state, message=""):
        self._state = state
        self._message = message
        self.changed.emit()

    def _run(self, job, on_finished, on_error):
        QThreadPool.globalInstance().start(
            Worker(job, on_finished, on_error, self._delivered))

    @Slot(object, object)
    def _on_delivered(self, callback, value):
        callback(value)

    # --- Denetim ---

    @Slot()
    def startupCheck(self):
        """Pencere çizildikten sonra; güncel sürümde ve hatada sessizdir."""
        self._service.cleanup_downloads()  # denetim kapalı olsa da
        if self._state != "idle" or not self._service.update_check_allowed():
            return
        self._manual = False
        self._begin_check(ignore_skipped=False)

    @Slot()
    def checkNow(self):
        """Kullanıcı istedi: her sonuç gösterilir, atlanan sürüm de sunulur."""
        self._dialog_open = True
        # Süren işlem (bekleme dahil) varken yalnızca pencere gösterilir.
        if self.busy or self._state in ("waiting", "blocked"):
            self.changed.emit()
            return
        self._manual = True
        self._begin_check(ignore_skipped=True)

    def _begin_check(self, ignore_skipped):
        self._set("checking", "Güncellemeler denetleniyor…")
        self._run(lambda: self._service.check_for_new_version(
                      ignore_skipped=ignore_skipped),
                  self._on_check_done, self._on_check_failed)

    def _on_check_done(self, result):
        if isinstance(result, UpdateInfo):
            self._info = result
            self._dialog_open = True
            self._set("available")
        elif self._manual or self._dialog_open:
            self._set("uptodate", f"Güncelsiniz (sürüm {__version__}).")
        else:
            self._set("idle")

    def _on_check_failed(self, exc):
        if self._manual or self._dialog_open:
            self._set("error", f"Denetlenemedi. {_text(exc)}")
        else:
            logger.info("Açılış güncelleme denetimi atlandı: %s", exc)
            self._set("idle")

    # --- İndirme ve kurulum ---

    @Slot()
    def startUpdate(self):
        if self._info is None or self._state != "available":
            return
        info, cancel = self._info, self._cancel

        def report(done, total):
            if cancel.is_set():
                raise UpdateError("İndirme iptal edildi.")
            self._progressed.emit(done, total)

        self._progress = 0.0
        self.progressChanged.emit()
        self._set("downloading", f"{info.version} indiriliyor…")
        self._run(lambda: self._service.download_installer(info, progress=report),
                  self._on_download_done,
                  lambda exc: self._set("error", f"İndirme başarısız. {_text(exc)}"))

    @Slot(int, int)
    def _on_progress(self, done, total):
        value = done * 100 // total / 100 if total else 0.0
        if value != self._progress:
            self._progress = value
            self.progressChanged.emit()

    def _on_download_done(self, path):
        self._installer = path
        self._attempt = 0
        self._launch_installer()

    def _launch_installer(self):
        installer = self._installer
        self._set("installing", "Kurulum başlatılıyor…")
        self._run(lambda: self._service.launch_installer(
                      installer, log_dir=installer.parent),
                  self._on_install_started, self._on_install_failed)

    def _on_install_started(self, _result):
        self._retry_timer.stop()
        self._set("installing", "Kurulum başladı. Uygulama kapanacak ve yeni "
                                "sürüm kendiliğinden açılacak.")
        QTimer.singleShot(QUIT_DELAY_MS, self.quitRequested.emit)

    def _on_install_failed(self, exc):
        if not isinstance(exc, InstallerBlockedError):
            self._retry_timer.stop()
            self._set("error", f"Kurulum başlatılamadı. {_text(exc)}")
            return
        self._attempt += 1
        if self._attempt > MAX_RETRIES:
            self._give_up_waiting()
            return
        self._dialog_open = True
        self._set("waiting",
                  f"Windows kurulum dosyasını şimdilik engelledi; bekleniyor "
                  f"({self._attempt}/{MAX_RETRIES}). Engel kalkınca kurulum "
                  "kendiliğinden başlar.")
        self._retry_timer.start()

    def _retry_install(self):
        if self._state == "waiting":
            self._retry_timer.stop()
            self._launch_installer()

    @Slot()
    def stopWaiting(self):
        self._give_up_waiting()

    def _give_up_waiting(self):
        self._retry_timer.stop()
        self.revealInstaller()
        self._set("blocked",
                  "Windows kurulum dosyasını engelledi. Dosya Gezgin'de seçili; "
                  "çift tıklayarak kurabilirsin. Olmazsa birkaç dakika sonra "
                  "yeniden dene.")

    @Slot()
    def revealInstaller(self):
        if self._installer is not None and self._installer.is_file():
            try:
                subprocess.Popen(["explorer.exe", f"/select,{self._installer}"])
            except OSError:
                logger.warning("Gezgin açılamadı", exc_info=True)

    # --- Diğer eylemler ---

    @Slot()
    def skipVersion(self):
        if self._info is not None:
            self._service.skip_update_version(self._info.version)
        self._info = None
        self._state = "idle"
        self.closeDialog()

    @Slot()
    def closeDialog(self):
        if self._state in ("downloading", "installing"):
            return
        self._retry_timer.stop()
        self._dialog_open = False
        # Denetim sürüyorsa sonucu beklenir; teklif edilen sürüm saklanır.
        if self._state not in ("checking", "available"):
            self._state = "idle"
        self.changed.emit()

    @Slot()
    def openReleasePage(self):
        url = self._info.html_url if self._info else self._service.release_page_url()
        webbrowser.open(url)

    @Slot(bool)
    def setCheckOnStartup(self, enabled):
        self._service.set_update_check_on_startup(enabled)
        self.changed.emit()

    @Slot()
    def shutdown(self):
        """Süren indirmeyi iptal eder; yarım dosya silinir."""
        self._cancel.set()
        self._retry_timer.stop()
