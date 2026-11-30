import functools
import json
import logging
import random
import threading
import time

from instagrapi import Client
from instagrapi import exceptions as ig

from .errors import RATE_LIMITED, AppError
from .session_store import SessionStore

logger = logging.getLogger(__name__)

# Yalnızca kullanıcının kendi oluşturduğu koleksiyonlar silinebilir. Otomatik
# koleksiyonlar (ör. "Tüm gönderiler") tüm kaydedilenleri döndürdüğü için,
# bunlardan birini silmeye çalışmak her şeyi kayıtlardan çıkarır.
USER_COLLECTION_TYPE = "MEDIA"

# Art arda bu kadar hata genellikle hız sınırı veya oturum sorunudur; devam
# etmek durumu kötüleştirir.
_MAX_CONSECUTIVE_FAILURES = 3

# Bunlardan biri gelince sıradaki istek gönderilmez: sonuç değişmez, hesap
# kısıtlanma riski artar.
_STOP_NOW = (*RATE_LIMITED, ig.ChallengeRequired, ig.LoginRequired)

# Yazma istekleri eşit aralıklı gitmesin diye eklenen en uzun rastgele bekleme.
_WRITE_GAP = 2.0

# (bağlantı, okuma) saniye. instagrapi kendi isteklerine zaman aşımı koymaz;
# takılan istek kilidi tutup bütün işlemleri durdururdu.
_TIMEOUT = (10, 25)

# Sayfalar arasında kilitsiz geçen süre (saniye). threading.Lock sırayı
# korumaz; ara verilmezse indirme döngüsü kilidi bekleyen isteklerden önce
# geri alır.
_PAGE_GAP = 0.02

# Ürün koleksiyonu istenmez: kimliği sayısal değilse instagrapi onun yerine tüm
# kaydedilenleri döndürür ve bunlar yanlış başlık altında çıkarılabilir.
_COLLECTION_TYPES = ("ALL_MEDIA_AUTO_COLLECTION", USER_COLLECTION_TYPE)


class SessionExpired(Exception):
    """Kayıtlı oturum yok ya da Instagram kabul etmiyor; şifre gerekir."""


def _new_client():
    client = Client()
    client.private.request = functools.partial(client.private.request, timeout=_TIMEOUT)
    # Kapalı olmazsa doğrulama kodu konsoldan istenir; uygulamanın konsolu yok.
    client.with_challenge_flow = False
    return client


def _remember(seen, cursor):
    """Sunucu aynı imleci yeniden verirse sayfalama bitmez; liste eksik sayılır."""
    if cursor in seen:
        raise AppError("Instagram aynı sayfayı yeniden gönderdi. Daha sonra tekrar dene.")
    seen.add(cursor)


class InstagramService:
    """instagrapi Client'ı sarar; Instagram'a özgü tüm iş mantığını (giriş,
    koleksiyonlar, gönderiler, kaydı çıkarma) tek yerde toplar. Qt/QML'den
    tamamen bağımsızdır, bu yüzden ayrı test edilebilir/taklit edilebilir."""

    def __init__(self, session_store: SessionStore = None):
        self._session_store = session_store or SessionStore()
        self._client = None
        self._account = ""
        self._cover_cache = {}
        self._collection_types = {}
        self._write_gap = _WRITE_GAP
        # Client paylaşılan durum tutar; arka plan görevleri sırayla erişir.
        self._lock = threading.Lock()

    def login(self, username, password):
        client = _new_client()
        self._session_store.apply_to(client, username)

        # instagrapi mevcut oturumu önce doğrular, geçerliyse tekrar ağ
        # üzerinden giriş yapmaz.
        client.login(username, password)

        self._activate(client, username)

    def resume(self, username):
        """Şifre göndermeden hesabın kayıtlı oturumuna geçer."""
        client = _new_client()
        if not self._session_store.apply_to(client, username) or not client.user_id:
            raise SessionExpired()
        try:
            client.account_info()  # oturum hâlâ geçerli mi
        except ig.LoginRequired as exc:
            raise SessionExpired() from exc
        client.username = username
        self._activate(client, username)

    def _activate(self, client, username):
        """Hesabı yalnızca giriş başarılı olunca değiştirir; eski hesabın
        sunucu oturumu açık kalır."""
        self._session_store.save_from(client, username)
        with self._lock:
            self._client = client
            self._account = username
            self._cover_cache.clear()
            self._collection_types.clear()

    def migrated_account(self):
        """Tek hesaplı sürümden taşınan oturumun sahibi; yoksa None."""
        return self._session_store.migrated_owner

    def logout(self):
        """Geçerli hesabın sunucu oturumunu kapatmayı dener, yerel oturumunu
        her durumda siler."""
        with self._lock:
            client, self._client = self._client, None
            account, self._account = self._account, ""
            self._cover_cache.clear()
            self._collection_types.clear()
        try:
            if client:
                # Aynı istemciyle süren bir liste isteği olabilir.
                with self._lock:
                    client.logout()
        except Exception:
            logger.warning("Sunucu oturumu kapatılamadı", exc_info=True)
        finally:
            if account:
                self._session_store.clear(account)

    def collections(self):
        """instagrapi.collections() hata olduğunda eksik listeyi sessizce
        döndürdüğü ve tür/kapak bilgisini attığı için sayfalama burada yapılır."""
        client = self._client  # hesap değişse de liste tek hesaptan gelir
        items = []
        max_id, seen = "", set()
        while True:
            with self._lock:
                result = client.private_request(
                    "collections/list/",
                    params={"collection_types": json.dumps(_COLLECTION_TYPES),
                            "max_id": max_id},
                )
            items.extend(self._collection_dict(item) for item in result["items"]
                         if item.get("collection_type") in _COLLECTION_TYPES)
            max_id = result.get("next_max_id") or result.get("max_id") or ""
            if not result.get("more_available") or not max_id:
                break
            _remember(seen, max_id)
        with self._lock:
            if client is self._client:
                self._collection_types = {c["id"]: c["type"] for c in items}
        return items

    def cover_for(self, collection_pk):
        """Liste yanıtında kapak gelmediyse ilk gönderinin görselini döndürür."""
        # İstek ve önbellek tek kilit altında: araya hesap geçişi girerse eski
        # hesabın kapağı yeni hesabın önbelleğine yazılırdı.
        with self._lock:
            if self._client is None:
                return ""
            if collection_pk not in self._cover_cache:
                medias, _ = self._client.collection_medias_v1_chunk(collection_pk)
                self._cover_cache[collection_pk] = (
                    self._cover_url(medias[0]) if medias else "")
            return self._cover_cache[collection_pk]

    def medias(self, collection_pk, should_cancel=None, on_page=None):
        """Her sayfa geldiğinde on_page çağrılır, sonda tam liste döner.
        İptal edilirse None döner."""
        items = []

        def collect(page):
            converted = [self._media_dict(m) for m in page]
            items.extend(converted)
            if on_page:
                on_page(converted)

        if not self._for_each_page(collection_pk, should_cancel, collect):
            return None
        return items

    def _for_each_page(self, collection_pk, should_cancel, on_page):
        """collection_medias() yerine sayfa sayfa indirir: kilit sayfalar
        arasında bırakılır ve iptal denetlenir. Yalnızca tüm sayfalar geldiyse
        True döner, böylece yarım listeyle silme yapılamaz. Ham sayfalar
        saklanmaz."""
        client = self._client
        max_id, seen = "", set()
        while True:
            if should_cancel and should_cancel():
                return False
            with self._lock:
                page, max_id = client.collection_medias_v1_chunk(
                    collection_pk, max_id=max_id)
            if page:
                on_page(page)
            if not page or not max_id:
                return True
            _remember(seen, max_id)
            time.sleep(_PAGE_GAP)

    def remove_medias(self, media_pks, collection_pk=None,
                      on_progress=None, should_cancel=None):
        """Gönderileri tek tek kaydedilenlerden çıkarır. Sonuç sözlüğü:
        total, removed_ids, failed (hata sayısı), cancelled, error (son hata)."""
        # Otomatik koleksiyonların kimliği sayısal değildir ve API'ye gönderilemez.
        if not str(collection_pk or "").isdigit():
            collection_pk = None
        client = self._client
        result = self._for_each(
            media_pks, lambda pk: client.media_unsave(pk, collection_pk),
            on_progress, should_cancel)
        result["removed_ids"] = result.pop("done_ids")
        return result

    def add_medias(self, media_pks, target_pk, on_progress=None, should_cancel=None):
        """Gönderileri bir koleksiyona ekler; eski koleksiyonlarında da kalırlar.
        Sonuç sözlüğü remove_medias ile aynıdır, removed_ids yerine added_ids."""
        if not self._is_user_collection(target_pk):
            raise AppError("Bu koleksiyona gönderi eklenemez.")
        client = self._client
        result = self._for_each(
            media_pks, lambda pk: client.media_save(pk, int(target_pk)),
            on_progress, should_cancel)
        result["added_ids"] = result.pop("done_ids")
        return result

    def _for_each(self, media_pks, action, on_progress, should_cancel):
        """Her gönderi için action(pk) isteğini sırayla gönderir."""
        result = {"total": len(media_pks), "done_ids": [], "failed": 0,
                  "cancelled": False, "error": None}
        consecutive = 0
        for done, pk in enumerate(media_pks, start=1):
            if should_cancel and should_cancel():
                result["cancelled"] = True
                break
            try:
                with self._lock:
                    ok = action(pk)
                if not ok:
                    raise AppError("Instagram isteği reddetti.")
                result["done_ids"].append(pk)
                consecutive = 0
            except Exception as exc:
                logger.warning("Gönderi işlenemedi: %s", pk, exc_info=True)
                result["failed"] += 1
                result["error"] = exc
                consecutive += 1
            if on_progress:
                on_progress(done, result["total"])
            if (consecutive >= _MAX_CONSECUTIVE_FAILURES
                    or isinstance(result["error"], _STOP_NOW)):
                break
            if done < result["total"]:
                time.sleep(random.uniform(0, self._write_gap))
        logger.info("Toplu işlem bitti: %d/%d, %d hata", len(result["done_ids"]),
                    result["total"], result["failed"])
        return result

    def delete_collection(self, collection_pk, on_progress=None, should_cancel=None):
        """Koleksiyonu, içindeki tüm gönderileri Kaydedilenler'den (Tüm
        Gönderiler dahil) çıkararak siler. Gönderilerden biri bile
        çıkarılamazsa veya işlem iptal edilirse koleksiyon silinmez.
        instagrapi'de hazır bir metod olmadığından Instagram'ın özel API'sine
        doğrudan istek atılır."""
        if not self._is_user_collection(collection_pk):
            raise AppError("Bu koleksiyon silinemez.")

        pks = []
        if not self._for_each_page(collection_pk, should_cancel,
                                   lambda page: pks.extend(str(m.pk) for m in page)):
            return {"total": 0, "removed_ids": [], "failed": 0,
                    "cancelled": True, "error": None, "deleted": False}
        result = self.remove_medias(pks, None, on_progress, should_cancel)
        result["deleted"] = False

        if should_cancel and should_cancel():
            result["cancelled"] = True
        if result["cancelled"] or len(result["removed_ids"]) < result["total"]:
            return result

        try:
            with self._lock:
                response = self._client.private_request(
                    f"collections/{collection_pk}/delete/",
                    self._client.with_default_data({})
                )
            if response.get("status") != "ok":
                raise AppError("Instagram koleksiyonu silmeyi reddetti.")
            result["deleted"] = True
        except Exception as exc:
            logger.warning("Koleksiyon silinemedi: %s", collection_pk, exc_info=True)
            result["error"] = exc
        return result

    def _is_user_collection(self, collection_pk):
        return (self._collection_types.get(collection_pk) == USER_COLLECTION_TYPE
                and str(collection_pk).isdigit())

    def _collection_dict(self, data):
        pk = str(data["collection_id"])
        cover = self._raw_cover_url(data) or self._cover_cache.get(pk, "")
        return {
            "id": pk,
            "name": data.get("collection_name") or "",
            "count": data.get("collection_media_count") or 0,
            "type": data.get("collection_type") or "",
            "cover": cover,
        }

    @staticmethod
    def _raw_cover_url(data):
        media = data.get("cover_media")
        if not media:
            media = (data.get("cover_media_list") or [None])[0]
        candidates = ((media or {}).get("image_versions2") or {}).get("candidates") or []
        if not candidates:
            return ""
        best = max(candidates, key=lambda c: c.get("width", 0) * c.get("height", 0))
        return best.get("url", "")

    def _media_dict(self, m):
        cover = self._cover_url(m)
        return {
            # Metin olmalı: QML sayıları 19 basamaklı kimliği yuvarlar.
            "id": str(m.pk),
            "caption": m.caption_text or "",
            "username": m.user.username or "",
            "takenAt": m.taken_at.timestamp(),  # paylaşım anı, kaydetme değil
            "thumbnail": cover,
            "preview": cover,
            "permalink": f"https://www.instagram.com/p/{m.code}/",
            "mediaType": m.media_type,  # 1=fotoğraf, 2=video, 8=carousel
            "videoUrl": str(m.video_url) if m.video_url else "",
            "resources": [self._resource_dict(r) for r in m.resources] if m.media_type == 8 else []
        }

    @staticmethod
    def _cover_url(m):
        """Kapak/önizleme görseli için mümkün olan en büyük çözünürlüklü
        adayı seç. Carousel gönderilerinde üst medyanın kendi görseli
        olmayabilir; bu durumda ilk slaytın görseline düşülür."""
        candidates = m.image_versions2.candidates if m.image_versions2 else []
        if candidates:
            best = max(candidates, key=lambda c: c.width * c.height)
            return str(best.url)
        if m.thumbnail_url:
            return str(m.thumbnail_url)
        if m.media_type == 8 and m.resources and m.resources[0].thumbnail_url:
            return str(m.resources[0].thumbnail_url)
        return ""

    @staticmethod
    def _resource_dict(r):
        return {
            "type": "video" if r.media_type == 2 else "photo",
            "thumbnail": str(r.thumbnail_url) if r.thumbnail_url else "",
            "video": str(r.video_url) if r.video_url else "",
        }
