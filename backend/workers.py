import logging

from PySide6.QtCore import QRunnable

logger = logging.getLogger(__name__)


class Worker(QRunnable):
    """Arayüz bloklanmasını önlemek için bir fonksiyonu arka plan iş
    parçacığında çalıştırır. Sonuç, deliver(geri_çağrım, değer) sinyaliyle
    iletilir. Bu sinyal uzun ömürlü bir nesneye ait olmalıdır: görev başına
    sinyal nesnesi, sonuç teslim edilmeden silinip sonucu kaybettirebilir."""

    def __init__(self, fn, on_finished, on_error, deliver):
        super().__init__()
        self._fn = fn
        self._on_finished = on_finished
        self._on_error = on_error
        self._deliver = deliver

    def run(self):
        try:
            callback, value = self._on_finished, self._fn()
        except Exception as e:
            logger.warning("Arka plan görevi başarısız", exc_info=True)
            callback, value = self._on_error, e
        # Boştaki havuz iş parçacığı bu nesneyi bir süre tutabilir; yakalanan
        # değerler (ör. giriş şifresi) onunla birlikte bellekte kalmasın.
        self._fn = self._on_finished = self._on_error = None
        self._deliver.emit(callback, value)
