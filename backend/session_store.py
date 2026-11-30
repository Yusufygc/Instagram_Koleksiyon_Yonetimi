import json
import logging
import os
import sys

from . import dpapi

logger = logging.getLogger(__name__)

# instagrapi bu anahtarı tanımaz ve yüklerken yok sayar.
_OWNER_KEY = "app_username"

# Şifreli dosyayı eski sürümlerin düz JSON dosyasından ayırır.
_MAGIC = b"DPAPI1\n"


def get_user_data_dir(app_name="InstagramKoleksiyonYoneticisi"):
    """İşletim sistemine uygun kullanıcı veri dizinini döndürür ve klasörü oluşturur."""
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    app_dir = os.path.join(base, app_name)
    os.makedirs(app_dir, exist_ok=True)
    return app_dir


class SessionStore:
    """instagrapi oturum dosyasının (session.json) konumunu, okunmasını ve
    yazılmasını yönetir. Dosya Windows kullanıcısına bağlı olarak şifrelenir
    (DPAPI) ve Program Files yerine kullanıcının yerel veri dizininde
    (LOCALAPPDATA) durur; böylece izin hataları da önlenir."""

    def __init__(self, filename="session.json"):
        storage_dir = get_user_data_dir()
        self.path = os.path.join(storage_dir, filename)

        base_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
        self._legacy_path = os.path.join(base_dir, filename)
        self._migrate()

    def exists(self):
        return os.path.exists(self.path)

    def clear(self):
        """Oturum dosyasını siler. Eski konumdaki kopya da silinir, yoksa
        sonraki açılışta oturum geri taşınır."""
        for path in (self.path, self._legacy_path):
            try:
                os.remove(path)
            except FileNotFoundError:
                pass
            except OSError:
                logger.warning("Oturum dosyası silinemedi: %s", path, exc_info=True)

    def apply_to(self, client, username, override_app_version=True):
        """Kaydedilmiş oturumu, yalnızca aynı kullanıcı adına aitse verilen
        instagrapi Client'a yükler. instagrapi geçerli bir oturum görünce
        kullanıcı adını ve şifreyi denetlemediğinden, başka hesabın oturumu
        yüklenirse o hesaba giriş yapılır.
        override_app_version=True: eski/tutarsız bir app_version -
        bloks_versioning_id eşleşmesi varsa (örn. kütüphane güncellendi)
        instagrapi'nin güncel, kendi içinde tutarlı profiline geçer."""
        settings = self._read()
        if settings is None or settings.get(_OWNER_KEY) != self._normalize(username):
            return
        try:
            client.override_app_version = override_app_version
            client.set_settings(settings)
        except Exception:
            # Normal girişle devam edilir.
            logger.warning("Kayıtlı oturum yüklenemedi", exc_info=True)

    def save_from(self, client, username):
        settings = client.get_settings()
        settings[_OWNER_KEY] = self._normalize(username)
        self._write(json.dumps(settings).encode("utf-8"))

    def _read(self):
        """Şifreli oturumu sözlük olarak döndürür; yoksa veya okunamazsa None."""
        try:
            with open(self.path, "rb") as file:
                content = file.read()
            if not content.startswith(_MAGIC):
                raise ValueError("Oturum dosyası şifreli değil")
            settings = json.loads(dpapi.unprotect(content[len(_MAGIC):]))
        except FileNotFoundError:
            return None
        except (OSError, ValueError):
            # Bozuk dosya ya da başka bilgisayardan veya kullanıcıdan kopya
            logger.warning("Oturum dosyası okunamadı", exc_info=True)
            return None
        return settings if isinstance(settings, dict) else None

    def _write(self, plain):
        content = _MAGIC + dpapi.protect(plain)
        # Yazım yarıda kalırsa eski dosya bozulmasın.
        temp_path = self.path + ".tmp"
        with open(temp_path, "wb") as file:
            file.write(content)
        os.replace(temp_path, self.path)

    def _migrate(self):
        """Eski sürümlerden kalan şifresiz oturumu şifreler ve uygulama
        klasöründeki eski kopyayı siler. Şifreli kopya yazılamazsa hiçbir
        dosya silinmez."""
        try:
            has_legacy = os.path.isfile(self._legacy_path) and not (
                os.path.exists(self.path)
                and os.path.samefile(self.path, self._legacy_path))
            source = self.path if os.path.exists(self.path) else (
                self._legacy_path if has_legacy else None)
            if source is None:
                return
            with open(source, "rb") as file:
                content = file.read()
            if not content.startswith(_MAGIC):
                self._write(content)
            elif source != self.path:
                return  # Uygulama klasörüne şifreli dosya yazılmaz; dokunulmaz.
            if has_legacy:
                os.remove(self._legacy_path)
        except OSError:
            logger.warning("Eski oturum dosyası şifrelenemedi", exc_info=True)

    @staticmethod
    def _normalize(username):
        return username.strip().casefold()
