import json
import logging
import os
import shutil
import stat
import sys

logger = logging.getLogger(__name__)

# instagrapi bu anahtarı tanımaz ve yüklerken yok sayar.
_OWNER_KEY = "app_username"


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
    """instagrapi oturum dosyasının (session.json) konumunu, okunmasını,
    yazılmasını ve dosya izinlerinin kısıtlanmasını yönetir. Dosyayı Program
    Files yerine kullanıcının yerel veri dizininde (LOCALAPPDATA) barındırarak
    izin hatalarını önler."""

    def __init__(self, filename="session.json"):
        storage_dir = get_user_data_dir()
        self.path = os.path.join(storage_dir, filename)

        # Eski çalışma dizininde var olan bir session.json varsa ve yeni yerde
        # henüz yoksa, kullanıcı oturumunu yeni konuma kopyala.
        base_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
        self._legacy_path = os.path.join(base_dir, filename)
        if not os.path.exists(self.path) and os.path.isfile(self._legacy_path):
            try:
                shutil.copy2(self._legacy_path, self.path)
            except OSError:
                pass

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
        if self._owner() != self._normalize(username):
            return
        try:
            client.load_settings(self.path, override_app_version=override_app_version)
        except Exception:
            pass  # Oturum geçersizse normal girişe devam et

    def save_from(self, client, username):
        client.dump_settings(self.path)
        # Sahip bilgisi aynı dosyaya yazılır; yazım yarıda kalırsa dosyada
        # sahip bulunmaz ve oturum kullanılmaz.
        with open(self.path, encoding="utf-8") as file:
            settings = json.load(file)
        settings[_OWNER_KEY] = self._normalize(username)
        with open(self.path, "w", encoding="utf-8") as file:
            json.dump(settings, file)
        self._restrict_permissions()

    def _owner(self):
        try:
            with open(self.path, encoding="utf-8") as file:
                return json.load(file).get(_OWNER_KEY)
        except FileNotFoundError:
            return None
        except (OSError, ValueError, AttributeError):
            logger.warning("Oturum dosyası okunamadı", exc_info=True)
            return None

    @staticmethod
    def _normalize(username):
        return username.strip().casefold()

    def _restrict_permissions(self):
        """Oturum dosyasını yalnızca sahibi okuyabilsin diye izinleri kısıtla"""
        try:
            os.chmod(self.path, stat.S_IRUSR | stat.S_IWUSR)
        except Exception:
            pass  # Windows gibi platformlarda no-op olabilir
