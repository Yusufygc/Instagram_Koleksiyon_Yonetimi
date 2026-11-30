"""Gönderi dosyalarını diske indirir. Qt'den bağımsızdır; dosya adresleri
gönderi listesiyle geldiği için Instagram API'sine ek istek gitmez."""

import logging
import os
import re
import tempfile
from urllib.parse import urlsplit

import requests

logger = logging.getLogger(__name__)

_USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".mp4")
# Windows bu adları uzantı eklense de aygıt sayar.
_RESERVED = {"CON", "PRN", "AUX", "NUL",
             *(f"{port}{n}" for port in ("COM", "LPT") for n in range(1, 10))}
_CHUNK = 64 * 1024
# (bağlantı, okuma) saniye. İptal parçalar arasında görülür; takılı okuma
# kapanış beklemesinden (qml_bridge) kısa sürede bitmeli.
TIMEOUT = (10, 5)
_MAX_CONSECUTIVE_FAILURES = 3

_FAILED = "Dosya indirilemedi. Tekrar dene."
_INCOMPLETE = "Dosya eksik indi. Tekrar dene."
_EXPIRED = "Bağlantının süresi dolmuş olabilir. Listeyi yenile (F5)."
_FOLDER = "Klasöre yazılamadı. İndirme klasörünü değiştir."


def _safe(text):
    return re.sub(r"[^A-Za-z0-9._-]", "_", str(text or "")).lstrip(".")


def _file_name(media, suffix, url, default_extension):
    stem = _safe(media.get("username")) or "instagram"
    if stem.split(".")[0].upper() in _RESERVED:
        stem = "_" + stem
    extension = os.path.splitext(urlsplit(url).path)[1].lower()
    if extension not in _EXTENSIONS:
        extension = default_extension
    return f"{stem}_{_safe(media.get('id'))}{suffix}{extension}"


def media_files(media):
    """Gönderinin indirilecek dosyaları: [(adres, dosya adı)]."""
    if media.get("mediaType") == 8:
        sources = []
        for number, resource in enumerate(media.get("resources") or [], start=1):
            is_video = resource.get("type") == "video"
            url = resource.get("video" if is_video else "thumbnail")
            sources.append((url, f"_{number}", ".mp4" if is_video else ".jpg"))
    elif media.get("mediaType") == 2:
        sources = [(media.get("videoUrl"), "", ".mp4")]
    else:
        sources = [(media.get("preview"), "", ".jpg")]

    # Bir sayfanın adresi eksikse gönderi yarım inip tamam sayılmasın.
    if not sources or not all(url for url, _, _ in sources):
        raise RuntimeError("Bu gönderinin dosya adresi yok. Listeyi yenile (F5).")
    return [(url, _file_name(media, suffix, url, extension))
            for url, suffix, extension in sources]


class DownloadService:
    def __init__(self, fetch=requests.get):
        self._fetch = fetch

    def download(self, media, folder, should_cancel=lambda: False):
        """Sonuç: "saved", "exists" veya "cancelled". Var olan dosyanın
        üzerine yazmaz; hata veya iptalde yarım dosya bırakmaz."""
        results = []
        for url, name in media_files(media):
            if should_cancel():
                return "cancelled"
            result = self._download_file(url, folder, name, should_cancel)
            if result == "cancelled":
                return result
            results.append(result)
        return "saved" if "saved" in results else "exists"

    def download_many(self, medias, folder, on_progress, should_cancel):
        result = {"total": len(medias), "saved": 0, "existing": 0, "failed": 0,
                  "cancelled": False, "error": None}
        in_a_row = 0
        for done, media in enumerate(medias, start=1):
            if should_cancel():
                result["cancelled"] = True
                break
            try:
                outcome = self.download(media, folder, should_cancel)
            except (RuntimeError, requests.RequestException) as exc:
                logger.warning("Gönderi indirilemedi: %s", type(exc).__name__)
                result["failed"] += 1
                result["error"] = exc
                in_a_row += 1
            else:
                if outcome == "cancelled":
                    result["cancelled"] = True
                    break
                result["saved" if outcome == "saved" else "existing"] += 1
                in_a_row = 0
            on_progress(done, len(medias))
            if in_a_row >= _MAX_CONSECUTIVE_FAILURES:
                break
        return result

    def _download_file(self, url, folder, name, should_cancel):
        target = os.path.join(folder, name)
        if os.path.isfile(target):
            return "exists"
        if urlsplit(url).scheme != "https":
            raise RuntimeError(_FAILED)
        try:
            with self._fetch(url, headers={"User-Agent": _USER_AGENT},
                             timeout=TIMEOUT, stream=True) as response:
                self._check(response)
                return self._save(response, folder, target, should_cancel)
        # requests hataları OSError alt sınıfıdır; önce yakalanmalı.
        except (requests.ConnectionError, requests.Timeout):
            raise
        except requests.RequestException as exc:
            raise RuntimeError(_FAILED) from exc
        except OSError as exc:
            raise RuntimeError(_FOLDER) from exc

    @staticmethod
    def _check(response):
        if response.status_code in (403, 410):
            raise RuntimeError(_EXPIRED)
        if response.status_code != 200:
            raise RuntimeError(f"Dosya indirilemedi (sunucu kodu "
                               f"{response.status_code}). Tekrar dene.")
        content_type = response.headers.get("Content-Type", "").lower()
        if (urlsplit(response.url).scheme != "https"
                or not content_type.startswith(("image/", "video/"))):
            raise RuntimeError(_FAILED)

    @staticmethod
    def _save(response, folder, target, should_cancel):
        os.makedirs(folder, exist_ok=True)
        # Benzersiz geçici ad: aynı gönderi iki işte birden inebilir.
        handle, part = tempfile.mkstemp(
            dir=folder, prefix=os.path.basename(target) + ".", suffix=".part")
        try:
            size = 0
            with os.fdopen(handle, "wb") as file:
                for chunk in response.iter_content(_CHUNK):
                    if should_cancel():
                        return "cancelled"
                    file.write(chunk)
                    size += len(chunk)
            expected = response.headers.get("Content-Length")
            compressed = response.headers.get("Content-Encoding")
            if not size or (expected and not compressed and int(expected) != size):
                raise RuntimeError(_INCOMPLETE)
            try:
                os.rename(part, target)  # Windows'ta var olan hedefi ezmez
            except FileExistsError:
                return "exists"
            return "saved"
        finally:
            if os.path.exists(part):
                os.remove(part)
