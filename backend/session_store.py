import hashlib
import json
import logging
import os
import sys

from . import dpapi
from .account_store import account_key
from .app_paths import get_user_data_dir, is_isolated

logger = logging.getLogger(__name__)

# instagrapi bu anahtarı tanımaz ve yüklerken yok sayar.
_OWNER_KEY = "app_username"

# Şifreli dosyayı eski sürümlerin düz JSON dosyasından ayırır.
_MAGIC = b"DPAPI1\n"


class SessionStore:
    """Her hesabın instagrapi oturumunu ayrı dosyada tutar. Dosyalar Windows
    kullanıcısına bağlı olarak şifrelenir (DPAPI) ve kullanıcının yerel veri
    dizininde (LOCALAPPDATA) durur."""

    def __init__(self, filename="session.json"):
        storage_dir = get_user_data_dir()
        self._folder = os.path.join(storage_dir, "sessions")
        # Tek hesaplı sürümlerin dosyası; açılışta hesabının dosyasına taşınır.
        self._single_path = os.path.join(storage_dir, filename)
        # Taşınan oturumun sahibi: hesap listesine eklenebilsin.
        self.migrated_owner = None

        base_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
        # Yalıtık çalışmada uygulama klasöründeki gerçek oturuma dokunulmaz.
        self._legacy_path = None if is_isolated() else os.path.join(base_dir, filename)
        self._migrate()
        self._split()

    def path_for(self, username):
        # Kullanıcı adı dosya adında görünmesin ve her karakter güvenli olsun.
        digest = hashlib.sha256(account_key(username).encode("utf-8")).hexdigest()
        return os.path.join(self._folder, digest[:32] + ".session")

    def has(self, username):
        return os.path.exists(self.path_for(username))

    def clear(self, username):
        """Hesabın oturumunu siler. Eski sürüm dosyaları da silinir, yoksa
        sonraki açılışta oturum geri taşınır."""
        for path in filter(None, (self.path_for(username), self._single_path,
                                  self._legacy_path)):
            try:
                os.remove(path)
            except FileNotFoundError:
                pass
            except OSError:
                logger.warning("Oturum dosyası silinemedi: %s", path, exc_info=True)

    def apply_to(self, client, username, override_app_version=True):
        """Hesabın kayıtlı oturumunu verilen instagrapi Client'a yükler ve
        yüklendiyse True döndürür. instagrapi geçerli bir oturum görünce
        kullanıcı adını ve şifreyi denetlemediğinden, dosyadaki sahip de
        denetlenir; başka hesabın oturumu yüklenirse o hesaba giriş yapılır.
        override_app_version=True: eski/tutarsız bir app_version -
        bloks_versioning_id eşleşmesi varsa (örn. kütüphane güncellendi)
        instagrapi'nin güncel, kendi içinde tutarlı profiline geçer."""
        settings = self._read(self.path_for(username))
        if settings is None or settings.get(_OWNER_KEY) != account_key(username):
            return False
        try:
            client.override_app_version = override_app_version
            client.set_settings(settings)
        except Exception:
            # Normal girişle devam edilir.
            logger.warning("Kayıtlı oturum yüklenemedi", exc_info=True)
            return False
        return True

    def save_from(self, client, username):
        settings = client.get_settings()
        settings[_OWNER_KEY] = account_key(username)
        os.makedirs(self._folder, exist_ok=True)
        self._write(self.path_for(username), json.dumps(settings).encode("utf-8"))

    def _read(self, path):
        """Şifreli oturumu sözlük olarak döndürür; yoksa veya okunamazsa None."""
        try:
            with open(path, "rb") as file:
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

    def _write(self, path, plain):
        content = _MAGIC + dpapi.protect(plain)
        # Yazım yarıda kalırsa eski dosya bozulmasın.
        temp_path = path + ".tmp"
        with open(temp_path, "wb") as file:
            file.write(content)
        os.replace(temp_path, path)

    def _migrate(self):
        """Eski sürümlerden kalan şifresiz oturumu şifreler ve uygulama
        klasöründeki eski kopyayı siler. Şifreli kopya yazılamazsa hiçbir
        dosya silinmez."""
        try:
            single = self._single_path
            has_legacy = bool(self._legacy_path) and os.path.isfile(self._legacy_path) and not (
                os.path.exists(single) and os.path.samefile(single, self._legacy_path))
            # Hesap oturumu varsa uygulama klasöründeki kopya eskidir.
            if has_legacy and os.path.isdir(self._folder) and os.listdir(self._folder):
                os.remove(self._legacy_path)
                has_legacy = False
            source = single if os.path.exists(single) else (
                self._legacy_path if has_legacy else None)
            if source is None:
                return
            with open(source, "rb") as file:
                content = file.read()
            if not content.startswith(_MAGIC):
                self._write(single, content)
            elif source != single:
                return  # Uygulama klasörüne şifreli dosya yazılmaz; dokunulmaz.
            if has_legacy:
                os.remove(self._legacy_path)
        except OSError:
            logger.warning("Eski oturum dosyası şifrelenemedi", exc_info=True)

    def _split(self):
        """Tek hesaplı sürümün oturumunu sahibinin dosyasına taşır. Sahibi
        bilinmeyen oturum hiçbir hesaba yüklenemeyeceği için silinir."""
        if not os.path.exists(self._single_path):
            return
        settings = self._read(self._single_path)
        if settings is None:
            return
        owner = settings.get(_OWNER_KEY)
        try:
            if owner and not self.has(owner):
                os.makedirs(self._folder, exist_ok=True)
                os.replace(self._single_path, self.path_for(owner))
            else:
                os.remove(self._single_path)
        except OSError:
            logger.warning("Eski oturum hesabına taşınamadı", exc_info=True)
            return
        self.migrated_owner = owner or None
