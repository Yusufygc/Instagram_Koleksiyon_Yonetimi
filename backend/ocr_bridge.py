"""OCR köprüsü: görsel ve video karesinden metin tanıma. İş mantığı
ocr_service'tedir."""

from PySide6.QtCore import QUrl, Signal, Slot

from .errors import friendly_message
from .ocr_service import OcrService
from .workers import JobBridge


class OcrBridge(JobBridge):
    # İlk argüman istek numarası: eski OCR sonucu yeni önizlemeye düşmesin.
    textRecognized = Signal(int, str)
    videoFrameCaptured = Signal(int, str)
    ocrFailed = Signal(int, str)

    def __init__(self, service: OcrService = None):
        super().__init__()
        self._ocr = service or OcrService()

    def _failed(self, request_id):
        return lambda exc: self.ocrFailed.emit(request_id, friendly_message(exc))

    @Slot(int, str, float, float, float, float)
    def recognizeTextInRegion(self, request_id, image_url, x, y, w, h):
        """x/y/w/h: kullanıcının seçtiği alan, görsel boyutuna göre 0-1
        aralığında oran (tüm görsel için 0,0,1,1)."""
        if not image_url:
            self.ocrFailed.emit(request_id, "Metin tanınacak bir görsel yok.")
            return

        def do():
            text = self._ocr.extract_text(image_url, x, y, w, h)
            return text or "Seçilen alanda metin bulunamadı."

        self._run(do, lambda text: self.textRecognized.emit(request_id, text),
                  self._failed(request_id))

    @Slot(int, str, float)
    def recognizeTextInVideoFrame(self, request_id, video_url, position_seconds):
        """video_url'deki o anki (duraklatılmış) karenin tamamından metin okur."""
        if not video_url:
            self.ocrFailed.emit(request_id, "Metin tanınacak bir video yok.")
            return

        def do():
            text = self._ocr.extract_text_from_video(video_url, position_seconds)
            return text or "Bu karede metin bulunamadı."

        self._run(do, lambda text: self.textRecognized.emit(request_id, text),
                  self._failed(request_id))

    @Slot(int, str, float)
    def captureVideoFrame(self, request_id, video_url, position_seconds):
        """Videodan bir kare yakalayıp geçici bir dosyaya kaydeder; kullanıcı
        bu dondurulmuş kare üzerinde bir bölge seçebilsin diye (videoFrameCaptured
        sinyaliyle dosya yolu döner). OCR'ın kendisini tetiklemez."""
        if not video_url:
            self.ocrFailed.emit(request_id, "Kare yakalanacak bir video yok.")
            return

        def do():
            path = self._ocr.capture_video_frame_to_file(video_url, position_seconds)
            return QUrl.fromLocalFile(path).toString()

        self._run(do, lambda url: self.videoFrameCaptured.emit(request_id, url),
                  self._failed(request_id))
