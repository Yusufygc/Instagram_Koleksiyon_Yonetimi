import logging
import os
import threading

import requests
from instagrapi import exceptions as ig
from PySide6.QtCore import QObject, QThreadPool, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices

from .account_store import AccountStore
from .collection_list_store import CollectionListStore
from .credentials_store import CredentialsStore
from .download_folder_store import DownloadFolderStore
from .download_service import TIMEOUT, DownloadService
from .errors import friendly_message
from .instagram_service import InstagramService, SessionExpired
from .ocr_service import OcrService
from .workers import Worker

logger = logging.getLogger(__name__)

# Kapanışta görevlerin beklenme süresi: takılı bir indirme okuması zaman
# aşımına uğrayıp yarım dosyasını silebilsin.
_SHUTDOWN_WAIT_MS = (TIMEOUT[1] + 1) * 1000

# Kapak istekleri arasındaki bekleme (saniye); hız sınırı riskini azaltır.
_COVER_DELAY = 0.5

# Bunlardan biri gelirse hesaba dönmek için şifre gerekir.
_NEEDS_PASSWORD = (SessionExpired, ig.LoginRequired, ig.BadPassword)
_EXPIRED = "Oturumun süresi dolmuş. Şifreni girerek yeniden bağlan."

# Yazma isteği bu hatalarla biterse sunucuda uygulanıp uygulanmadığı bilinemez.
_UNCERTAIN = (requests.ConnectionError, requests.Timeout, ig.ClientConnectionError)
_MAYBE_APPLIED = "Son istek Instagram'da uygulanmış olabilir. Listeyi yenile (F5)."

_TESSERACT_MISSING = (
    "Tesseract OCR bulunamadı. Kurulu olduğundan ve PATH'te olduğundan emin ol."
)
_FFMPEG_MISSING = (
    "ffmpeg bulunamadı. Videodan kare yakalamak için ffmpeg kurulu olmalı."
)


def _problem_parts(result, counts):
    """Yarım kalan toplu işlem için ortak açıklama cümleleri."""
    parts = ["İşlem iptal edildi." if result["cancelled"]
             else "İşlem tamamlanamadı."]
    # Liste indirilirken iptal edilirse gönderi sayısı henüz bilinmez.
    if result["total"]:
        parts.append(counts)
    if result["failed"]:
        parts.append(f"{result['failed']} gönderide hata oluştu.")
    return parts


def _error_parts(error):
    """Yazma işlemini yarıda bırakan hatanın açıklaması."""
    if error is None:
        return []
    extra = [_MAYBE_APPLIED] if isinstance(error, _UNCERTAIN) else []
    return [friendly_message(error), *extra]


def download_summary(result):
    """Toplu indirme özeti. removedIds boştur: indirme listeyi değiştirmez."""
    counts = f"{result['saved']} gönderi indirildi."
    if result["existing"]:
        counts += f" {result['existing']} gönderi zaten vardı."
    complete = result["saved"] + result["existing"] == result["total"]

    if complete:
        message = counts
    else:
        parts = _problem_parts(result, counts)
        if result["error"] is not None:
            parts.append(friendly_message(result["error"]))
        message = " ".join(parts)

    return {"kind": "download", "removedIds": [], "addedCount": 0,
            "deleted": False, "success": complete, "message": message}


def add_summary(result):
    """Koleksiyona ekleme sonucunun özeti. removedIds hep boştur: sayfalar
    hiçbir gönderiyi listeden silmemeli."""
    added, total = len(result["added_ids"]), result["total"]
    counts = f"{added}/{total} gönderi koleksiyona eklendi."
    complete = added == total

    if complete:
        message = counts
    else:
        parts = _problem_parts(result, counts)
        if added:
            parts.append("Eklenenler koleksiyonda kalır.")
        parts += _error_parts(result["error"])
        message = " ".join(parts)

    return {"kind": "add", "removedIds": [], "addedCount": added,
            "deleted": False, "success": complete, "message": message}


def removal_summary(kind, result):
    """Çıkarma/silme sonucunu kullanıcıya gösterilecek özete çevirir."""
    removed, total = len(result["removed_ids"]), result["total"]
    counts = f"{removed}/{total} gönderi kaydedilenlerden çıkarıldı."
    deleted = result.get("deleted", False)
    complete = removed == total and (kind != "delete" or deleted)

    if complete:
        message = f"Koleksiyon silindi. {counts}" if kind == "delete" else counts
    else:
        parts = _problem_parts(result, counts)
        if kind == "delete":
            parts.append("Koleksiyon silinmedi.")
        if removed:
            parts.append("Çıkarılan gönderiler geri gelmez.")
        parts += _error_parts(result["error"])
        message = " ".join(parts)

    return {
        "kind": kind,
        "removedIds": result["removed_ids"],
        "deleted": deleted,
        "success": complete,
        "message": message,
    }


class Backend(QObject):
    """QML'e açılan ince arayüz katmanı: iş mantığını InstagramService ve
    CredentialsStore'a devreder, kendisi yalnızca Qt sinyal/slot ve arka
    plan iş parçacığı yönetiminden sorumludur (tek sorumluluk)."""

    loggedIn = Signal()
    loginFailed = Signal(str)
    loggedOut = Signal()  # geçerli hesap kaldırıldı
    accountsChanged = Signal()
    switchStarted = Signal(str)
    switchFailed = Signal(str, str, bool)  # hesap, mesaj, şifre gerekli mi
    collectionsLoaded = Signal(list)
    collectionsFailed = Signal(str)
    coverLoaded = Signal(str, str)
    # İlk argüman koleksiyon kimliği: geç gelen sonuç başka sayfaya yazılmasın.
    mediasPage = Signal(str, list)  # liste tamamlanmadan gelen sayfa
    mediasLoaded = Signal(str, list)
    mediasFailed = Signal(str, str)
    # removal* sinyalleri tüm toplu yazma işlemlerini (ekleme dahil) taşır.
    removalStarted = Signal(str, str)  # başlık, ilerleme notu
    removalProgress = Signal(int, int)
    removalFinished = Signal(str, "QVariantMap")
    # İlk argüman istek numarası: eski OCR sonucu yeni önizlemeye düşmesin.
    textRecognized = Signal(int, str)
    videoFrameCaptured = Signal(int, str)
    ocrFailed = Signal(int, str)
    # Tek gönderi indirme: gönderi kimliği, başarı, mesaj.
    downloadFinished = Signal(str, bool, str)
    # İç kullanım: arka plan sonucunu arayüz iş parçacığına taşır.
    _delivered = Signal(object, object)

    def __init__(self, instagram_service: InstagramService = None,
                 credentials_store: CredentialsStore = None,
                 ocr_service: OcrService = None,
                 list_store: CollectionListStore = None,
                 download_service: DownloadService = None,
                 folder_store: DownloadFolderStore = None,
                 account_store: AccountStore = None):
        super().__init__()
        self._instagram = instagram_service or InstagramService()
        self._credentials = credentials_store or CredentialsStore()
        self._ocr = ocr_service or OcrService()
        self._lists = list_store or CollectionListStore()
        self._downloader = download_service or DownloadService()
        self._folders = folder_store or DownloadFolderStore()
        self._downloading = set()  # tek indirmesi süren gönderi kimlikleri
        self._download_stop = threading.Event()
        self._accounts = account_store or AccountStore()
        self._username = ""  # başarılı girişten sonra
        self._generation = 0  # hesap değiştikçe artar
        self._pool = QThreadPool.globalInstance()
        self._login_in_progress = False
        self._removal_cancel = None  # çıkarma sürerken threading.Event
        self._cover_stop = threading.Event()
        self._media_stop = threading.Event()
        self._delivered.connect(self._on_delivered)
        self._adopt_previous_account()

    def _adopt_previous_account(self):
        """Tek hesaplı sürümün hatırlanan girişi ve oturumu listeye eklenir."""
        for name in (self._credentials.take_legacy_username(),
                     self._instagram.migrated_account()):
            if name:
                self._accounts.add(name)

    def _run(self, fn, on_finished, on_error):
        self._pool.start(Worker(fn, on_finished, on_error, self._delivered))

    @Slot(object, object)
    def _on_delivered(self, callback, value):
        callback(value)

    @Slot()
    def shutdown(self):
        """Uygulama kapanırken uzun süren görevleri durdurur."""
        self._cover_stop.set()
        self._media_stop.set()
        self._download_stop.set()
        self.cancelRemoval()
        # İndirme görevleri yarım dosyalarını silebilsin.
        self._pool.waitForDone(_SHUTDOWN_WAIT_MS)

    # --- Oturum ve hesaplar ---

    def _account_busy(self):
        return self._login_in_progress or self._removal_cancel is not None

    def _stop_account_loads(self):
        self._cover_stop.set()
        self._media_stop.set()

    def _enter(self, name):
        self._username = name
        self._generation += 1

    @Slot(result=list)
    def accounts(self):
        return self._accounts.names()

    @Slot(result=str)
    def currentAccount(self):
        return self._username

    @Slot(result=str)
    def lastAccount(self):
        return self._accounts.last()

    @Slot(str, str, bool)
    def login(self, username, password, remember=False):
        if self._account_busy():
            return  # Süren giriş veya yazma işlemi var
        username = username.strip()
        if not username or not password:
            self.loginFailed.emit("Kullanıcı adı ve şifre boş olamaz.")
            return

        def on_finished(_):
            self._login_in_progress = False
            name = self._accounts.add(username)
            self._enter(name)
            if remember:
                self._credentials.save(name, password)
            else:
                self._credentials.forget(name)
            self.accountsChanged.emit()
            self.loggedIn.emit()

        def on_error(exc):
            self._login_in_progress = False
            self.loginFailed.emit(friendly_message(exc))

        self._login_in_progress = True
        self._stop_account_loads()
        self._run(lambda: self._instagram.login(username, password), on_finished, on_error)

    @Slot(str)
    def switchAccount(self, username):
        """Kayıtlı hesaba şifre sormadan geçer. Kayıtlı şifre yalnızca süresi
        dolan oturumu yenilemek için kullanılır."""
        name = self._accounts.find(username)
        if self._account_busy() or name is None or name == self._username:
            return
        self._login_in_progress = True
        self._stop_account_loads()
        self.switchStarted.emit(name)

        def do():
            password = self._credentials.load(name)
            if password:
                self._instagram.login(name, password)
            else:
                self._instagram.resume(name)

        def on_finished(_):
            self._login_in_progress = False
            self._enter(self._accounts.add(name))
            self.loggedIn.emit()

        def on_error(exc):
            self._login_in_progress = False
            expired = isinstance(exc, _NEEDS_PASSWORD)
            message = (_EXPIRED if isinstance(exc, (SessionExpired, ig.LoginRequired))
                       else friendly_message(exc))
            self.switchFailed.emit(name, message, expired)

        self._run(do, on_finished, on_error)

    @Slot()
    def logout(self):
        """Geçerli hesabı uygulamadan kaldırır; diğer hesaplar kalır."""
        if self._account_busy() or not self._username:
            return
        name = self._username
        self._login_in_progress = True  # bitene kadar geçiş ve giriş başlamasın
        self._stop_account_loads()
        self._download_stop.set()
        self._download_stop = threading.Event()
        self._credentials.forget(name)

        def done(_):
            self._login_in_progress = False
            self._accounts.remove(name)
            self._enter("")
            self.accountsChanged.emit()
            self.loggedOut.emit()

        def failed(exc):
            logger.warning("Hesap kaldırılırken hata: %s", exc)
            done(None)

        self._run(self._instagram.logout, done, failed)

    # --- Sabitleme ve gizleme ---

    @Slot(result=list)
    def loadPins(self):
        return self._load_list("pins")

    @Slot(str, bool, result=list)
    def setPinned(self, collection_pk, pinned):
        return self._set_member("pins", collection_pk, pinned)

    @Slot(result=list)
    def loadHidden(self):
        return self._load_list("hidden")

    @Slot(str, bool, result=list)
    def setHidden(self, collection_pk, hidden):
        return self._set_member("hidden", collection_pk, hidden)

    def _load_list(self, name):
        return self._lists.load(self._username, name) if self._username else []

    def _set_member(self, name, collection_pk, member):
        """Güncel listeyi döndürür; yeni eklenen sona gelir."""
        if not self._username:
            return []
        ids = [pk for pk in self._load_list(name) if pk != collection_pk]
        if member:
            ids.append(collection_pk)
        self._lists.save(self._username, name, ids)
        return ids

    # --- Listeleme ---

    @Slot()
    def loadCollections(self):
        self._cover_stop.set()
        generation = self._generation

        # Eski hesabın geç gelen listesi yeni hesapta gösterilmez.
        def on_finished(collections):
            if generation == self._generation:
                self.collectionsLoaded.emit(collections)

        def on_error(exc):
            if generation == self._generation:
                self.collectionsFailed.emit(friendly_message(exc))

        self._run(self._instagram.collections, on_finished, on_error)

    @Slot(list)
    def loadCovers(self, collection_pks):
        """Kapağı olmayan koleksiyonlar için görselleri sırayla getirir.
        İlk hatada durur; kapak zorunlu bilgi olmadığı için uyarı gösterilmez."""
        self._cover_stop.set()
        stop = self._cover_stop = threading.Event()
        pks = [str(pk) for pk in collection_pks]

        def do():
            for pk in pks:
                if stop.is_set():
                    return
                url = self._instagram.cover_for(pk)
                if url and not stop.is_set():
                    self.coverLoaded.emit(pk, url)
                stop.wait(_COVER_DELAY)

        self._run(do, lambda _: None,
                  lambda exc: logger.warning("Kapaklar yüklenemedi: %s", exc))

    @Slot(str)
    def loadMedias(self, collection_pk):
        self.cancelMediaLoad()
        stop = self._media_stop = threading.Event()

        # İptal edilen yüklemenin eksik listesi veya hatası arayüze iletilmez.
        def on_finished(medias):
            if not stop.is_set():
                self.mediasLoaded.emit(collection_pk, medias)

        def on_error(exc):
            if not stop.is_set():
                self.mediasFailed.emit(collection_pk, friendly_message(exc))

        # İptal arayüz iş parçacığında denetlenir: sırada bekleyen eski sayfa
        # yeni yüklemenin listesine eklenmez.
        def on_page(page):
            if not stop.is_set():
                self.mediasPage.emit(collection_pk, page)

        self._run(lambda: self._instagram.medias(
                      collection_pk, stop.is_set,
                      lambda page: self._delivered.emit(on_page, page)),
                  on_finished, on_error)

    @Slot()
    def cancelMediaLoad(self):
        self._media_stop.set()

    # --- Çıkarma, silme ve ekleme ---

    @Slot(list, str)
    def unsaveMedias(self, media_pks, collection_pk):
        pks = [str(pk) for pk in media_pks]
        self._start_removal(
            "unsave", collection_pk, "Gönderiler çıkarılıyor",
            lambda progress, cancel: self._instagram.remove_medias(
                pks, collection_pk, progress, cancel),
        )

    @Slot(list, str, str)
    def addMedias(self, media_pks, source_pk, target_pk):
        """source_pk: işlemi başlatan sayfanın koleksiyonu."""
        pks = [str(pk) for pk in media_pks]
        self._start_job(
            "add", source_pk, "Koleksiyona ekleniyor",
            "Eklenenler koleksiyonda kalır.",
            lambda progress, cancel: self._instagram.add_medias(
                pks, target_pk, progress, cancel),
            add_summary,
        )

    @Slot(str)
    def deleteCollection(self, collection_pk):
        self._start_removal(
            "delete", collection_pk, "Koleksiyon siliniyor",
            lambda progress, cancel: self._instagram.delete_collection(
                collection_pk, progress, cancel),
        )

    @Slot()
    def cancelRemoval(self):
        if self._removal_cancel is not None:
            self._removal_cancel.set()

    def _start_removal(self, kind, collection_pk, title, operation):
        self._start_job(kind, collection_pk, title, "Çıkarılanlar geri gelmez.",
                        operation, lambda result: removal_summary(kind, result))

    def _start_job(self, kind, collection_pk, title, note, operation, summarize):
        if self._account_busy():
            return  # Aynı anda tek yazma işlemi; hesap değişirken başlamaz
        cancel = self._removal_cancel = threading.Event()
        # Kapak istekleri araya girip hız sınırı riskini artırmasın.
        self._cover_stop.set()
        self.removalStarted.emit(title, note)

        def finish(summary):
            self._removal_cancel = None
            if summary["deleted"]:
                self.setPinned(collection_pk, False)
                self.setHidden(collection_pk, False)
            self.removalFinished.emit(collection_pk, summary)

        def on_error(exc):
            finish({"kind": kind, "removedIds": [], "addedCount": 0,
                    "deleted": False, "success": False,
                    "message": friendly_message(exc)})

        self._run(lambda: operation(self.removalProgress.emit, cancel.is_set),
                  lambda result: finish(summarize(result)),
                  on_error)

    # --- İndirme ---

    @Slot("QVariantMap")
    def downloadMedia(self, media):
        """Tek gönderi indirir. Toplu işlemlerden bağımsızdır ve arayüzü
        kilitlemez."""
        media_id = str(media["id"])
        if media_id in self._downloading:
            return
        self._downloading.add(media_id)
        folder = self._folders.load()
        stop = self._download_stop

        def finish(ok, message):
            self._downloading.discard(media_id)
            self.downloadFinished.emit(media_id, ok, message)

        def on_finished(result):
            messages = {"saved": (True, "İndirildi"),
                        "exists": (True, "Zaten indirilmiş"),
                        "cancelled": (False, "İndirme iptal edildi.")}
            finish(*messages[result])

        self._run(lambda: self._downloader.download(media, folder, stop.is_set),
                  on_finished,
                  lambda exc: finish(False, friendly_message(exc)))

    @Slot(str, result=bool)
    def isDownloading(self, media_id):
        return media_id in self._downloading

    @Slot(list, str)
    def downloadMedias(self, medias, source_pk):
        """source_pk: işlemi başlatan sayfanın koleksiyonu."""
        items = [dict(media) for media in medias]
        folder = self._folders.load()
        self._start_job(
            "download", source_pk, "Gönderiler indiriliyor",
            "İnen dosyalar klasörde kalır.",
            lambda progress, cancel: self._downloader.download_many(
                items, folder, progress, cancel),
            download_summary,
        )

    @Slot(result=str)
    def downloadFolder(self):
        return self._folders.load()

    @Slot(str, result=str)
    def setDownloadFolder(self, folder_url):
        """folder_url: klasör seçicinin verdiği file: adresi."""
        path = QUrl(folder_url).toLocalFile()
        if path:
            self._folders.save(os.path.normpath(path))
        return self._folders.load()

    @Slot(result=str)
    def openDownloadFolder(self):
        """Başarıda boş metin, aksi halde kullanıcıya gösterilecek hata."""
        folder = self._folders.load()
        try:
            os.makedirs(folder, exist_ok=True)
        except OSError:
            logger.warning("İndirme klasörü oluşturulamadı", exc_info=True)
            return "İndirme klasörü açılamadı. İndirme klasörünü değiştir."
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(folder)):
            return "İndirme klasörü açılamadı. İndirme klasörünü değiştir."
        return ""

    # --- OCR ---

    def _ocr_failed(self, request_id):
        return lambda exc: self.ocrFailed.emit(request_id, friendly_message(exc))

    @Slot(int, str, float, float, float, float)
    def recognizeTextInRegion(self, request_id, image_url, x, y, w, h):
        """x/y/w/h: kullanıcının seçtiği alan, görsel boyutuna göre 0-1
        aralığında oran (tüm görsel için 0,0,1,1)."""
        if not image_url:
            self.ocrFailed.emit(request_id, "Metin tanınacak bir görsel yok.")
            return
        if not self._ocr.is_available():
            self.ocrFailed.emit(request_id, _TESSERACT_MISSING)
            return

        def do():
            text = self._ocr.extract_text(image_url, x, y, w, h)
            return text or "Seçilen alanda metin bulunamadı."

        self._run(do, lambda text: self.textRecognized.emit(request_id, text),
                  self._ocr_failed(request_id))

    @Slot(int, str, float)
    def recognizeTextInVideoFrame(self, request_id, video_url, position_seconds):
        """video_url'deki o anki (duraklatılmış) karenin tamamından metin okur."""
        if not video_url:
            self.ocrFailed.emit(request_id, "Metin tanınacak bir video yok.")
            return
        if not self._ocr.is_available():
            self.ocrFailed.emit(request_id, _TESSERACT_MISSING)
            return
        if not self._ocr.is_video_capture_available():
            self.ocrFailed.emit(request_id, _FFMPEG_MISSING)
            return

        def do():
            text = self._ocr.extract_text_from_video(video_url, position_seconds)
            return text or "Bu karede metin bulunamadı."

        self._run(do, lambda text: self.textRecognized.emit(request_id, text),
                  self._ocr_failed(request_id))

    @Slot(int, str, float)
    def captureVideoFrame(self, request_id, video_url, position_seconds):
        """Videodan bir kare yakalayıp geçici bir dosyaya kaydeder; kullanıcı
        bu dondurulmuş kare üzerinde bir bölge seçebilsin diye (videoFrameCaptured
        sinyaliyle dosya yolu döner). OCR'ın kendisini tetiklemez."""
        if not video_url:
            self.ocrFailed.emit(request_id, "Kare yakalanacak bir video yok.")
            return
        if not self._ocr.is_video_capture_available():
            self.ocrFailed.emit(request_id, _FFMPEG_MISSING)
            return

        def do():
            path = self._ocr.capture_video_frame_to_file(video_url, position_seconds)
            return QUrl.fromLocalFile(path).toString()

        self._run(do, lambda url: self.videoFrameCaptured.emit(request_id, url),
                  self._ocr_failed(request_id))
