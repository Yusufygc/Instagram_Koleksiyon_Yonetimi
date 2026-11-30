# Backend Servisleri ve Köprü Mimarisi

Bu doküman, `backend/` dizininde yer alan modüllerin, servis sınıflarının ve Python-QML köprüsünün (`QmlBridge`) sorumluluklarını ve işleyişini açıklar.

---

## 1. Modül Listesi ve Sorumluluklar

| Modül / Sınıf | Dosya | Sorumluluk |
| :--- | :--- | :--- |
| **`Backend` (QmlBridge)** | `backend/qml_bridge.py` | QML'e maruz bırakılan tek nesnedir. Qt sinyalleri/slotları ve iş parçacığı havuzunu yönetir. |
| **`InstagramService`** | `backend/instagram_service.py` | `instagrapi` istemcisini sarar. Giriş, koleksiyon listeleme, medya çekme ve silme operasyonlarını yürütür. |
| **`InstagramClient`** | `backend/instagram_client.py` | `instagrapi.Client` alt sınıfı; yalnızca giriş anahtarı isteğini düzeltir (3.2.3+ sürümüne geçilince silinecek). |
| **`OcrService`** | `backend/ocr_service.py` | Tesseract OCR ve FFmpeg motorlarını yönetir. Görsel ve video karelerinden metin tanır. |
| **`CredentialsStore`** | `backend/credentials_store.py` | İşletim sistemi anahtarlığı (`keyring` - Windows Credential Locker) ile kullanıcı adı/şifreyi güvenle saklar. |
| **`SessionStore`** | `backend/session_store.py` | Instagram oturumunun (`session.json`) disk kalıcılığını ve dosya izinlerini yönetir. |
| **`CollectionListStore`** | `backend/collection_list_store.py` | Sabitlenen (`pins`) ve gizlenen (`hidden`) koleksiyon kimliklerini hesap başına `QSettings`'te saklar; Instagram'a istek göndermez. Anahtar girişte yazılan kullanıcı adıdır: e-posta ile girişte ayrı liste oluşur. |
| **`friendly_message`** | `backend/errors.py` | Teknik hataları, sonraki adımı söyleyen Türkçe mesajlara çevirir. |
| **`Worker`** | `backend/workers.py` | `QThreadPool` üzerinde arka planda çağrı çalıştıran genel amaçlı `QRunnable` sarmalayıcısı. |

---

## 2. Detaylı Servis İncelemeleri

### 2.1. `Backend` (`backend/qml_bridge.py`)
`main.py` içinde `engine.rootContext().setContextProperty("backend", backend)` olarak bağlanır.

* **Sinyaller:** Ortak bir hata sinyali yoktur; her işlemin kendi sonuç ve hata sinyali vardır.
  - Oturum: `loggedIn()`, `loginFailed(str)`, `loggedOut()`
  - Listeleme: `collectionsLoaded(list)`, `collectionsFailed(str)`, `coverLoaded(id, url)`
  - Gönderiler: `mediasPage(id, list)` (gelen her sayfa), `mediasLoaded(id, list)` (sonda tam liste), `mediasFailed(id, str)`. Sayfalar `_delivered` ile taşınır ve iptal arayüz iş parçacığında denetlenir. Sayfa yalnızca kendi koleksiyon kimliğini kabul eder. Yeni `loadMedias`, `cancelMediaLoad()` veya çıkış önceki yüklemeyi durdurur; iptal edilen yükleme sinyal göndermez.
  - Çıkarma, silme ve ekleme: `removalStarted(başlık, not)`, `removalProgress(done, total)`, `removalFinished(id, özet)`. `id` işlemi başlatan sayfanın koleksiyonudur. Ekleme özetinde `removedIds` boştur, eklenen sayı `addedCount` alanındadır. Aynı anda tek işlem çalışır; `cancelRemoval()` ile iptal edilir. İşlem başlarken kapak istekleri durur; eksik kapaklar sonraki yenilemede istenir.
  - Sabitleme ve gizleme (slot): `loadPins()`, `setPinned(id, bool)`, `loadHidden()`, `setHidden(id, bool)`; hepsi güncel listeyi döndürür. Silinen koleksiyon iki listeden de çıkarılır.
  - OCR: `textRecognized(istek, metin)`, `videoFrameCaptured(istek, url)`, `ocrFailed(istek, mesaj)`. İstek numarası eşleşmeyen sonuç yok sayılır.
* **İş Parçacığı Yönetimi (`_run`):**
  Ağ ve disk işlemleri `QThreadPool.globalInstance()` üzerinde çalışır. Tüm sonuçlar `Backend` üzerindeki tek `_delivered` sinyaliyle arayüz iş parçacığına taşınır. Görev başına sinyal nesnesi kullanılmaz: o nesne erken silinince sonuç sessizce kayboluyordu (`QGuiApplication` altında 25 anlık görevin yalnızca 5-11'i ulaşabiliyordu), nesneyi elde tutmak ise görevin yakaladığı değerleri (giriş şifresi dahil) bellekte biriktiriyordu. `Worker`, işi bitince referanslarını bırakır.

### 2.2. `InstagramService` (`backend/instagram_service.py`)
Instagram özel API ve GraphQL uç noktalarıyla etkileşime girer:
* **Akıllı Oturum Yeniden Kullanımı:** Giriş esnasında kayıtlı oturum yalnızca girilen kullanıcı adına aitse yüklenir; oturum hala geçerliyse ağ üzerinden tekrar kimlik doğrulama yapılmaz.
  - **Uyarı:** `instagrapi` geçerli bir oturum görünce kullanıcı adını ve şifreyi denetlemez. Bu yüzden sahip denetimi kaldırılmamalıdır. Aynı kullanıcı adı için geçerli oturum varken şifre yine denetlenmez.
* **Koleksiyon türleri:** Yalnızca `ALL_MEDIA_AUTO_COLLECTION` ve `MEDIA` listelenir. Ürün koleksiyonu istenmez, çünkü sayısal olmayan bir kimlikte `instagrapi` tüm kaydedilenleri döndürür.
* **Gönderi indirme (`medias`, `delete_collection`):** Sayfa sayfa indirilir; kilit her sayfada ayrı alınır ve sayfalar arasında iptal denetlenir. İptalde yarım liste yerine `None` döner, bu yüzden yarım listeyle silme yapılmaz.
* **Listeleme (`collections`):** `instagrapi.collections()` hata olduğunda eksik listeyi sessizce döndürdüğü ve tür/kapak bilgisini attığı için `collections/list/` sayfalaması serviste yapılır. Yanıtta kapak yoksa `cover_for` ilk gönderi sayfasından alır (koleksiyon başına bir ek istek, aralarında 0,5 sn).
* **Çıkarma (`remove_medias`):** Tekli ve toplu çıkarmanın ortak yoludur. Art arda 3 hatada durur. Sayısal olmayan (otomatik) koleksiyon kimliği API'ye gönderilmez.
* **Ekleme (`add_medias`):** `media_save` ile gönderileri hedef koleksiyona ekler; yalnızca `MEDIA` türü hedef kabul edilir. Durma ve iptal kuralları `remove_medias` ile ortaktır (`_for_each`). Gerçek hesapta henüz denenmemiştir.
* **Koleksiyon Silme (`delete_collection`):** Tek bir uç nokta bulunmadığından tüm medyalar önce `media_unsave` ile Kaydedilenler'den çıkarılır, sonra `collections/{id}/delete/` isteği gönderilir. Hata veya iptal varsa koleksiyon silinmez.
  - **Uyarı:** Yalnızca `MEDIA` türü silinebilir. Otomatik "Tüm gönderiler" koleksiyonu bütün kaydedilenleri döndürdüğü için onu silmeye çalışmak her şeyi kayıtlardan çıkarır.
* **Çıkış (`logout`):** Sunucu oturumunu kapatmayı dener ve yerel oturum dosyasını her durumda siler. Köprü ayrıca kayıtlı giriş bilgisini unutur.
* Paylaşılan `Client` erişimi bir `threading.Lock` ile sıraya alınır.

### 2.3. `CredentialsStore` (`backend/credentials_store.py`)
* Kullanıcı adı ve şifreyi açık metin (plain text) olarak saklamak yerine Python `keyring` kütüphanesini kullanarak Windows Credential Locker üzerinde güvenle saklar.
* Güvenli anahtarlık erişilemezse güvenli bir geri çekilme (fallback) sağlar.

### 2.4. `SessionStore` (`backend/session_store.py`)
* `instagrapi` istemcisinin oturum durumunu, çerezlerini ve cihaz profillerini `%LOCALAPPDATA%\InstagramKoleksiyonYoneticisi\session.json` dosyasına döker ve buradan yükler.
* Oturumun sahibi (küçük harfe çevrilmiş kullanıcı adı) aynı dosyada `app_username` anahtarında tutulur. Sahibi olmayan veya okunamayan dosya yüklenmez; eski sürümün oturumu bu yüzden bir kez tam girişle yenilenir.
* Dosyayı `Program Files` yerine kullanıcının yerel veri dizininde barındırarak Windows yazma izni kısıtlamalarını önler.
* Oturum dosyasının yalnızca yerel kullanıcı tarafından okunabilmesi için dosya izinlerini (`stat.S_IRUSR | stat.S_IWUSR`) kısıtlar.

### 2.5. `InstagramClient` (`backend/instagram_client.py`)
* `instagrapi.Client` alt sınıfıdır ve yalnızca `password_publickeys` metodunu değiştirir: anahtar `launcher/sync/` adresinden alınır.
* Anahtar gelmezse istekte oluşan hata türü korunur (bağlantı ve hız sınırı mesajları buna bağlıdır); hata yoksa açıklayıcı bir `RuntimeError` verilir.
* Geçicidir; ayrıntı için [[bilinen-sinirlar|Bilinen Sınırlar]].

### 2.6. `CollectionListStore` (`backend/collection_list_store.py`)
* `load(kullanıcı, ad)` ve `save(kullanıcı, ad, kimlikler)`; `ad` olarak `pins` ve `hidden` kullanılır.
* Değer JSON metni olarak saklanır, çünkü `QSettings` tek öğeli listeyi metin olarak geri verebilir. Okunamayan değer boş liste sayılır ve loglanır.
* Yalnızca koleksiyon kimlikleri tutulur; adlar saklanmaz.

---

## 3. Testler
Ayrıntı için [[testler|Testler ve Doğrulama]]. Testler Instagram'a istek göndermez.

---

## 4. İlgili Dokümanlar
* [[mimari|Sistem Mimarisi]]
* [[ocr-ve-medya|OCR ve Medya İşleme Boru Hattı]]
* [[arayuz-katmani|Arayüz ve QML Bileşenleri]]
* [[rules|Geliştirme ve Commit Kuralları]]
