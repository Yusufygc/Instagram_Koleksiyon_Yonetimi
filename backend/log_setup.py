"""Hata kaydı. Paketli uygulamanın konsolu olmadığı için günlük dosyaya yazılır."""

import logging
import os
import re
import sys
from logging.handlers import RotatingFileHandler

FILE_NAME = "uygulama.log"

# İmzalı CDN ve API adreslerinin sorgu kısmı oturum veya erişim anahtarı taşır.
_QUERY = re.compile(r"\?[^\s'\"?]*=[^\s'\")]*")


class _RedactingFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        # Biçimlenmiş metin süzülür; hata dökümündeki adresler de gizlenir.
        return _QUERY.sub("?…", super().format(record))


def configure_logging(folder: str) -> logging.Handler:
    """Uyarıları ve uygulamanın bilgi kayıtlarını `folder` içine yazar."""
    handler = RotatingFileHandler(os.path.join(folder, FILE_NAME),
                                  maxBytes=1_000_000, backupCount=3,
                                  encoding="utf-8")
    handler.setFormatter(
        _RedactingFormatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    root = logging.getLogger()
    root.addHandler(handler)
    root.setLevel(logging.WARNING)
    logging.getLogger("backend").setLevel(logging.INFO)
    # instagrapi hata kayıtlarına sunucu yanıtının gövdesini koyar.
    logging.getLogger("private_request").setLevel(logging.CRITICAL + 1)
    sys.excepthook = lambda *error: logging.getLogger("backend").critical(
        "Yakalanmayan hata", exc_info=error)
    return handler
