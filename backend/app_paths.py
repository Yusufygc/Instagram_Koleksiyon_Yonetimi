"""Kullanıcı verisinin ve ayarların yeri.

INSTAGRAMKOLEKSIYON_HOME ayarlıysa (derleme denemesi, elle sınama) uygulama
yalıtık çalışır: veri ve ayarlar o klasöre gider, kayıt defterine, kayıtlı
giriş bilgisine ve gerçek oturum dosyasına dokunulmaz."""

import json
import os
import sys

from version import APP_NAME

HOME_ENV = "INSTAGRAMKOLEKSIYON_HOME"


def is_isolated():
    return bool(os.environ.get(HOME_ENV))


def get_user_data_dir(app_name=APP_NAME):
    """İşletim sistemine uygun kullanıcı veri dizinini döndürür ve klasörü oluşturur."""
    if is_isolated():
        app_dir = os.environ[HOME_ENV]
    else:
        if sys.platform == "win32":
            base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        elif sys.platform == "darwin":
            base = os.path.expanduser("~/Library/Application Support")
        else:
            base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
        app_dir = os.path.join(base, app_name)
    os.makedirs(app_dir, exist_ok=True)
    return app_dir


def read_json_list(settings, key: str) -> list[str]:
    """Ayarda JSON metni olarak duran liste; kayıt yoksa boş, bozuksa ValueError."""
    raw = settings.value(key, "", type=str)
    if not raw:
        return []
    items = json.loads(raw)
    if not isinstance(items, list):
        raise ValueError("liste değil")
    return [str(item) for item in items]


def app_settings():
    from PySide6.QtCore import QSettings  # servis modülleri Qt'siz kalsın

    if is_isolated():
        path = os.path.join(get_user_data_dir(), "ayarlar.ini")
        return QSettings(path, QSettings.IniFormat)
    return QSettings(APP_NAME, "Ayarlar")
