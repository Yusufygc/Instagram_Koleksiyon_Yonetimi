"""Hata kaydı. Paketli uygulamanın konsolu olmadığı için günlük dosyaya yazılır."""

import logging
import os
import re
import sys
from logging.handlers import RotatingFileHandler

FILE_NAME = "uygulama.log"

# İmzalı CDN ve API adreslerinin sorgu kısmı oturum veya erişim anahtarı taşır.
_QUERY = re.compile(r"\?[^\s'\"?]*=[^\s'\")]*")


# instagrapi bozuk yanıtta gövdeyi kendi kaydının sonuna, ">>>" ardına ekler.
_LIBRARY_BODY = re.compile(r">>> .*", re.DOTALL)


class _RedactingFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        # Biçimlenmiş metin süzülür; hata dökümündeki adresler de gizlenir.
        text = _QUERY.sub("?…", super().format(record))
        if record.name == "instagrapi":
            text = _LIBRARY_BODY.sub(">>> …", text)
        return text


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
    sys.excepthook = lambda *error: logging.getLogger("backend").critical(
        "Yakalanmayan hata", exc_info=error)
    return handler
