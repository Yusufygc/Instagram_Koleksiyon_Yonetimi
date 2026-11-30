import atexit
import logging
import os
import shutil
import subprocess
import tempfile
import urllib.parse
from io import BytesIO

import pytesseract
import requests
from PIL import Image

from .errors import AppError

logger = logging.getLogger(__name__)

_USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"

# Windows'ta winget/UB-Mannheim installer PATH'e eklese bile mevcut kabuk
# oturumu bunu görmeyebilir; yaygın kurulum yolunu yedek olarak dene.
_FALLBACK_TESSERACT_PATHS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
]

# Tesseract küçük/düşük çözünürlüklü kırpımlarda zorlanır; belirli bir
# genişliğin altındaki seçimleri büyütmek doğruluğu belirgin artırır.
_MIN_OCR_WIDTH = 700
# Büyütme ince-uzun kırpımda yüksekliği de çarpar; bellek bununla sınırlanır.
_MAX_OCR_PIXELS = 8_000_000

_MAX_IMAGE_BYTES = 25 * 1024 * 1024

_TESSERACT_MISSING = (
    "Tesseract OCR bulunamadı. Kurulu olduğundan ve PATH'te olduğundan emin ol."
)
_FFMPEG_MISSING = (
    "ffmpeg bulunamadı. Videodan kare yakalamak için ffmpeg kurulu olmalı."
)
_IMAGE_FAILED = "Görsel indirilemedi. Listeyi yenile (F5)."
_FRAME_FAILED = "Listeyi yenile (F5) ve tekrar dene."


class OcrService:
    """Görsel URL'sinden veya bir video karesinden (tamamı veya seçilen bir
    bölgesi) metin çıkarır (Tesseract OCR). Video kareleri ffmpeg ile
    yakalanır. Instagram gönderilerine gömülü yazıları okumak için
    kullanılır."""

    def __init__(self, languages="tur+eng"):
        self._languages = languages
        self._ffmpeg_cmd = shutil.which("ffmpeg")
        self._configure_tesseract_path()
        self._last_captured_frame_path = None
        # Yakalanan kare gönderi içeriğidir; geçici klasörde kalmasın.
        atexit.register(self._remove_last_frame)

    def _remove_last_frame(self):
        if self._last_captured_frame_path:
            try:
                os.remove(self._last_captured_frame_path)
            except OSError:
                pass
            self._last_captured_frame_path = None

    @staticmethod
    def _configure_tesseract_path():
        if shutil.which("tesseract"):
            return
        for path in _FALLBACK_TESSERACT_PATHS:
            try:
                with open(path, "rb"):
                    pytesseract.pytesseract.tesseract_cmd = path
                    return
            except OSError:
                continue

    def extract_text(self, image_source, x=0.0, y=0.0, w=1.0, h=1.0):
        """image_source: bir https URL'si veya yerel bir dosya yolu (ör.
        capture_video_frame_to_file'ın döndürdüğü yol) olabilir.
        x/y/w/h: görselin genişlik/yüksekliğine göre 0-1 aralığında oran.
        Varsayılanlar (0,0,1,1) görselin tamamını kapsar."""
        image = self._load_source_image(image_source)
        return self._recognize(image, x, y, w, h)

    def extract_text_from_video(self, video_url: str, position_seconds: float) -> str:
        """video_url'deki belirtilen saniyedeki karenin tamamından metin okur."""
        frame = self._capture_video_frame(video_url, position_seconds)
        return self._recognize(frame, 0.0, 0.0, 1.0, 1.0)

    def capture_video_frame_to_file(self, video_url, position_seconds):
        """Videodan bir kare yakalayıp geçici bir PNG dosyasına kaydeder;
        kullanıcının QML tarafında görüp üzerinde alan seçebilmesi için.
        Önceki yakalanan kareyi (varsa) temizler."""
        frame = self._capture_video_frame(video_url, position_seconds)
        self._remove_last_frame()
        fd, path = tempfile.mkstemp(suffix=".png", prefix="ig_ocr_frame_")
        os.close(fd)
        frame.save(path)
        self._last_captured_frame_path = path
        return path

    def _recognize(self, image, x, y, w, h):
        cropped = self._crop(image, x, y, w, h)
        cropped = self._upscale_if_small(cropped)
        try:
            text = pytesseract.image_to_string(cropped, lang=self._languages)
        except pytesseract.TesseractNotFoundError as exc:
            raise AppError(_TESSERACT_MISSING) from exc
        return text.strip()

    def _load_source_image(self, source):
        if source.startswith("https://"):
            return self._download_image(source)
        if "://" in source and not source.startswith("file://"):
            raise AppError(_IMAGE_FAILED)
        path = source
        if path.startswith("file:///"):
            path = urllib.parse.unquote(path[8:])
        elif path.startswith("file://"):
            path = urllib.parse.unquote(path[7:])
        else:
            path = urllib.parse.unquote(path)
        return Image.open(path).convert("RGB")

    def _download_image(self, image_url):
        # Bazı CDN'ler (Instagram dahil) varsayılan requests User-Agent'ını reddedebilir
        data = bytearray()
        with requests.get(image_url, headers={"User-Agent": _USER_AGENT},
                          timeout=15, stream=True) as response:
            response.raise_for_status()
            if not response.url.startswith("https://"):
                raise AppError(_IMAGE_FAILED)
            for chunk in response.iter_content(64 * 1024):
                data += chunk
                if len(data) > _MAX_IMAGE_BYTES:
                    raise AppError(_IMAGE_FAILED)
        return Image.open(BytesIO(data)).convert("RGB")

    def _capture_video_frame(self, video_url, position_seconds):
        if not self._ffmpeg_cmd:
            raise AppError(_FFMPEG_MISSING)
        if not video_url.startswith("https://"):
            raise AppError(_FRAME_FAILED)
        position_seconds = max(0.0, float(position_seconds))
        cmd = [
            self._ffmpeg_cmd, "-y",
            "-user_agent", _USER_AGENT,
            "-protocol_whitelist", "https,tls,tcp,crypto",
            "-ss", str(position_seconds),
            "-i", video_url,
            "-frames:v", "1",
            "-update", "1",
            "-f", "image2",
            "-vcodec", "png",
            "pipe:1",
        ]
        try:
            proc = subprocess.run(
                cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, timeout=30,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise AppError(_FRAME_FAILED) from exc
        if proc.returncode != 0 or not proc.stdout:
            # ffmpeg çıktısı imzalı adresi içerir: yalnızca (süzülen) günlüğe gider.
            logger.warning("ffmpeg kare yakalayamadı: %s",
                           proc.stderr[-400:].decode(errors="replace"))
            raise AppError(_FRAME_FAILED)
        return Image.open(BytesIO(proc.stdout)).convert("RGB")

    @staticmethod
    def _crop(image, x, y, w, h):
        iw, ih = image.size
        left = max(0, min(iw, int(x * iw)))
        top = max(0, min(ih, int(y * ih)))
        right = max(left + 1, min(iw, int((x + w) * iw)))
        bottom = max(top + 1, min(ih, int((y + h) * ih)))
        return image.crop((left, top, right, bottom))

    @staticmethod
    def _upscale_if_small(image):
        scale = min(_MIN_OCR_WIDTH / image.width,
                    (_MAX_OCR_PIXELS / (image.width * image.height)) ** 0.5)
        if scale <= 1:
            return image
        new_size = (int(image.width * scale), int(image.height * scale))
        return image.resize(new_size, Image.LANCZOS)
