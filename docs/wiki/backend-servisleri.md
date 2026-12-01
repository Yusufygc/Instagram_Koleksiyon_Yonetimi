# Backend Servisleri ve Köprü Mimarisi

Bu doküman, `backend/` dizininde yer alan modüllerin, servis sınıflarının ve Python-QML köprülerinin (`Backend`, `OcrBridge`, `UpdateBridge`) sorumluluklarını ve işleyişini açıklar.

---

## 1. Modül Listesi ve Sorumluluklar

| Modül / Sınıf | Dosya | Sorumluluk |
| :--- | :--- | :--- |
| **`Backend`** | `backend/qml_bridge.py` | Hesap, listeleme, toplu işlem ve indirme için QML köprüsü. |
| **`OcrBridge`** | `backend/ocr_bridge.py` | OCR ve video karesi için QML köprüsü (`ocrBridge`); işi `OcrService` yapar. |
| **`summaries`** | `backend/summaries.py` | Toplu indirme, ekleme ve çıkarma sonucunu özete çevirir. Qt'siz. Özet anahtarları yalnızca `job_summary` içinde tanımlanır; QML'in okuyacağı yeni anahtar oraya eklenir. |
| **`InstagramService`** | `backend/instagram_service.py` | `instagrapi` istemcisini sarar. Giriş, koleksiyon listeleme, medya çekme ve silme operasyonlarını yürütür. |
| **`OcrService`** | `backend/ocr_service.py` | Tesseract OCR ve FFmpeg motorlarını yönetir. Görsel ve video karelerinden metin tanır. |
| **`AccountStore`** | `backend/account_store.py` | Eklenen hesap adları ve son kullanılan hesap (`QSettings`). Şifre ve oturum tutmaz. |
| **`CredentialsStore`** | `backend/credentials_store.py` | Hatırlanan şifreleri hesap başına Windows Credential Locker'da (`keyring`) tutar. |
| **`SessionStore`** | `backend/session_store.py` | Her hesabın Instagram oturumunu ayrı, şifreli dosyada (DPAPI) tutar. |
| **`CollectionListStore`** | `backend/collection_list_store.py` | Sabitlenen (`pins`) ve gizlenen (`hidden`) koleksiyon kimliklerini hesap başına `QSettings`'te saklar; Instagram'a istek göndermez. Anahtar girişte yazılan kullanıcı adıdır: e-posta ile girişte ayrı liste oluşur. |
| **`DownloadService`** | `backend/download_service.py` | Gönderi dosyalarını diske indirir. Qt'den bağımsızdır. |
| **`DownloadFolderStore`** | `backend/download_folder_store.py` | İndirme klasörünü `QSettings`'te saklar; varsayılan İndirilenler içinde `Instagram`. |
| **`update_service` / `UpdateBridge`** | `backend/update_service.py`, `backend/update_bridge.py` | Yeni sürüm denetimi, doğrulamalı indirme, kurulumu başlatma ([[guncelleme-sistemi]]). |
| **`app_paths`** | `backend/app_paths.py` | Veri klasörü ve ayar deposu; yalıtık çalışma. Tüm `QSettings` depoları `app_settings()` kullanmalıdır. |
| **`friendly_message` / `AppError`** | `backend/errors.py` | Teknik hataları, sonraki adımı söyleyen Türkçe mesajlara çevirir. Yalnızca `AppError` metni aynen gösterilir; uygulamanın kullanıcıya göstereceği hatalar bu sınıfla fırlatılır. |
| **`configure_logging`** | `backend/log_setup.py` | `uygulama.log` dosyasını kurar (veri klasörü, 1 MB × 3). Adreslerin sorgu kısmını ve `instagrapi`'nin yazdığı yanıt gövdesini gizler. |
| **`Worker` / `JobBridge`** | `backend/workers.py` | `Worker`, `QThreadPool` üzerinde çağrı çalıştıran `QRunnable`'dır. `JobBridge` üç köprünün ortak tabanıdır: `_run` ve sonucun arayüz iş parçacığına teslimi. Yeni köprü bundan türetilir. |

---

## 2. Detaylı Servis İncelemeleri

### 2.1. `Backend` (`backend/qml_bridge.py`)
`main.py` içinde `engine.rootContext().setContextProperty("backend", backend)` olarak bağlanır.

* **Sinyaller:** Ortak bir hata sinyali yoktur; her işlemin kendi sonuç ve hata sinyali vardır.
  - Oturum ve hesaplar: `loggedIn()`, `loginFailed(str)`, `loggedOut()` (geçerli hesap kaldırıldı), `accountsChanged()`, `switchStarted(ad)`, `switchFailed(ad, mesaj, şifre_gerekli)`. Slotlar: `accounts()`, `currentAccount()`, `lastAccount()`, `login(ad, şifre, hatırla)`, `switchAccount(ad)`, `logout()`. Giriş, geçiş ve kaldırma sürerken yenisi ve toplu işlem başlamaz; toplu işlem sürerken bunlar başlamaz. Eski hesabın geç gelen koleksiyon listesi atılır.
  - Listeleme: `collectionsLoaded(list)`, `collectionsFailed(str)`, `coverLoaded(id, url)`
  - Gönderiler: `mediasPage(id, list)` (gelen her sayfa), `mediasLoaded(id, list)` (sonda tam liste), `mediasFailed(id, str)`. Sayfalar `_delivered` ile taşınır ve iptal arayüz iş parçacığında denetlenir. Sayfa yalnızca kendi koleksiyon kimliğini kabul eder. Yeni `loadMedias`, `cancelMediaLoad()`, hesap geçişi veya kaldırma önceki yüklemeyi durdurur; iptal edilen yükleme sinyal göndermez.
  - Çıkarma, silme ve ekleme: `removalStarted(başlık, not)`, `removalProgress(done, total)`, `removalFinished(id, özet)`. `id` işlemi başlatan sayfanın koleksiyonudur. Ekleme özetinde `removedIds` boştur, eklenen sayı `addedCount` alanındadır. Aynı anda tek işlem çalışır; `cancelRemoval()` ile iptal edilir. İşlem başlarken kapak istekleri durur; eksik kapaklar sonraki yenilemede istenir.
  - Sabitleme ve gizleme (slot): `loadPins()`, `setPinned(id, bool)`, `loadHidden()`, `setHidden(id, bool)`; hepsi güncel listeyi döndürür. Silinen koleksiyon iki listeden de çıkarılır.
  - Tek indirme: `downloadMedia(gönderi)` → `downloadFinished(kimlik, başarı, mesaj)`; `isDownloading(kimlik)`. Toplu işlemlerden bağımsızdır; aynı gönderi ikinci kez başlatılmaz. Hesap kaldırma ve kapanış iptal eder; hesap geçişi etmez. `shutdown` yarım dosyalar silinsin diye en çok 6 sn bekler (okuma zaman aşımı 5 sn).
  - Toplu indirme: `downloadMedias(gönderiler, id)` diğer toplu işlemlerle aynı sinyalleri ve "tek seferde tek işlem" kuralını kullanır; özette `kind="download"`, `removedIds` boştur.
  - Klasör (slot): `downloadFolder()`, `setDownloadFolder(file adresi)`, `openDownloadFolder()` (başarıda boş metin, aksi halde hata).
* **İş Parçacığı Yönetimi (`_run`):**
  Ağ ve disk işlemleri `QThreadPool.globalInstance()` üzerinde çalışır. Her köprü, sonuçlarını `JobBridge` içindeki tek `_delivered` sinyaliyle arayüz iş parçacığına taşır. Görev başına sinyal nesnesi kullanılmaz: o nesne erken silinince sonuç sessizce kayboluyordu (`QGuiApplication` altında 25 anlık görevin yalnızca 5-11'i ulaşabiliyordu), nesneyi elde tutmak ise görevin yakaladığı değerleri (giriş şifresi dahil) bellekte biriktiriyordu. `Worker`, işi bitince referanslarını bırakır.

### 2.1.1. `OcrBridge` (`backend/ocr_bridge.py`)
`main.py` içinde `ocrBridge` adıyla bağlanır; `PreviewDialog.qml` kullanır.

* Slotlar: `recognizeTextInRegion`, `recognizeTextInVideoFrame`, `captureVideoFrame`.
* Sinyaller: `textRecognized(istek, metin)`, `videoFrameCaptured(istek, url)`, `ocrFailed(istek, mesaj)`. İstek numarası eşleşmeyen sonuç yok sayılır.
* `main.qml` yükleyen testler `ocrBridge` bağlam özelliğini de vermelidir.

### 2.2. `InstagramService` (`backend/instagram_service.py`)
Instagram özel API ve GraphQL uç noktalarıyla etkileşime girer:
* **Akıllı Oturum Yeniden Kullanımı:** Giriş esnasında kayıtlı oturum yalnızca girilen kullanıcı adına aitse yüklenir; oturum hala geçerliyse ağ üzerinden tekrar kimlik doğrulama yapılmaz.
  - **Uyarı:** `instagrapi` geçerli bir oturum görünce kullanıcı adını ve şifreyi denetlemez. Bu yüzden sahip denetimi kaldırılmamalıdır. Aynı kullanıcı adı için geçerli oturum varken şifre yine denetlenmez.
* **Kimlikler metindir:** Gönderi ve koleksiyon kimlikleri servisten `str` olarak çıkmalıdır. QML sayıları yaklaşık 16 basamaktan sonra yuvarlar; `instagrapi` ise gönderi kimliğini 19 basamaklı sayı olarak verir.
* **Koleksiyon türleri:** Yalnızca `ALL_MEDIA_AUTO_COLLECTION` ve `MEDIA` listelenir. Ürün koleksiyonu istenmez, çünkü sayısal olmayan bir kimlikte `instagrapi` tüm kaydedilenleri döndürür.
* **İstemci (`_new_client`):** Her istemci API isteklerine (10, 25) sn zaman aşımı koyar; `instagrapi` kendisi koymaz ve takılan istek kilidi tutardı. `with_challenge_flow` kapalıdır, yoksa doğrulama kodu konsoldan (`input()`) istenir. Zaman aşımı yalnızca `private` oturumundadır.
* **Gönderi indirme (`medias`, `delete_collection`):** `_for_each_page` sayfa sayfa indirir; kilit her sayfada ayrı alınır ve sayfalar arasında iptal denetlenir. Yalnızca tüm sayfalar geldiyse tamamlanmış sayılır, bu yüzden yarım listeyle silme yapılmaz. Ham sayfalar saklanmaz. Sunucu aynı imleci tekrar verirse (`collections` dahil) `AppError` ile durur.
* **Listeleme (`collections`):** `instagrapi.collections()` hata olduğunda eksik listeyi sessizce döndürdüğü ve tür/kapak bilgisini attığı için `collections/list/` sayfalaması serviste yapılır. Yanıtta kapak yoksa `cover_for` ilk gönderi sayfasından alır (koleksiyon başına bir ek istek, aralarında 0,5 sn). İstek, önbellek yazımı ve okuması aynı kilit altındadır: "Tüm gönderiler" kimliği her hesapta aynı olduğu için kilit dışı yazım eski hesabın kapağını yenisine taşıyordu.
* **Çıkarma (`remove_medias`):** Tekli ve toplu çıkarmanın ortak yoludur. Art arda 3 hatada; hız sınırı, doğrulama veya oturum hatasında (`_STOP_NOW`) ilk hatada durur. Yazma istekleri arasında kütüphanenin 1 sn'sine ek 0-2 sn rastgele bekleme vardır. Zaman aşımı veya bağlantı hatasıyla biten özet, son isteğin uygulanmış olabileceğini söyler. Sayısal olmayan (otomatik) koleksiyon kimliği API'ye gönderilmez.
* **Ekleme (`add_medias`):** `media_save` ile gönderileri hedef koleksiyona ekler; yalnızca `MEDIA` türü hedef kabul edilir. Durma ve iptal kuralları `remove_medias` ile ortaktır (`_for_each`). Gerçek hesapta henüz denenmemiştir.
* **Koleksiyon Silme (`delete_collection`):** Tek bir uç nokta bulunmadığından tüm medyalar önce `media_unsave` ile Kaydedilenler'den çıkarılır, sonra `collections/{id}/delete/` isteği gönderilir. Hata veya iptal varsa koleksiyon silinmez.
  - **Uyarı:** Yalnızca `MEDIA` türü silinebilir. Otomatik "Tüm gönderiler" koleksiyonu bütün kaydedilenleri döndürdüğü için onu silmeye çalışmak her şeyi kayıtlardan çıkarır.
* **Hesap geçişi:** `login` önce hesabın kayıtlı oturumunu yükler; `resume` şifre göndermeden yalnızca oturumu `account_info` ile doğrular. Oturum yoksa veya reddedilirse `SessionExpired` verir; ağ hatası aynen yükselir. İstemci yalnızca başarıda değişir (`_activate`) ve eski hesabın sunucu oturumu kapatılmaz.
  - **Uyarı:** Çok istekli işlemler istemciyi başta bir kez alır (`client = self._client`); yoksa hesap değişince sayfalar iki hesaptan karışır.
* **Hesabı kaldırma (`logout`):** Geçerli hesabın sunucu oturumunu kapatmayı dener ve yerel oturum dosyasını her durumda siler. Köprü kayıtlı şifreyi ve listedeki adı da siler; diğer hesaplar ve sabitleme/gizleme listeleri kalır.
* Paylaşılan `Client` erişimi bir `threading.Lock` ile sıraya alınır.

### 2.3. `CredentialsStore` (`backend/credentials_store.py`)
* Şifreler hesap adıyla `keyring` üzerinden Windows Credential Locker'da durur. Kayıtlı şifre yalnızca süresi dolan oturumu yenilemek için kullanılır.
* Depo okunamaz veya yazılamazsa uyarı kaydedilir ve şifre hatırlanmadan devam edilir.
* `take_legacy_username` tek hesaplı sürümün `username` ayarını bir kez verip siler; şifre aynı adla kasada kalır.

### 2.4. `SessionStore` (`backend/session_store.py`)
* `instagrapi` istemcisinin oturum durumu, çerezleri ve cihaz profili hesap başına `%LOCALAPPDATA%\InstagramKoleksiyonYoneticisi\sessions\<özet>.session` dosyasında durur (`get_settings` / `set_settings`). Dosya adı hesap adının özetidir. Her hesap kendi cihaz kimliğini korur. Düz metin diske yazılmaz.
* **Şifreleme:** Dosya `DPAPI1` başlığı ve Windows DPAPI (`backend/dpapi.py`) ile şifrelenmiş JSON içerir. Anahtarı Windows, oturum açmış kullanıcıya bağlı yönetir. Yazım geçici dosya üzerinden yapılır.
* **Eski dosyalar:** Tek hesaplı sürümün `session.json` dosyası açılışta şifrelenip sahibinin dosyasına taşınır (`migrated_owner`); sahibi bilinmeyen oturum silinir. Hesap oturumu varken uygulama klasöründeki eski kopya hesap olarak geri getirilmez, silinir. Şifreleme başarısız olursa hiçbir dosya silinmez.
* Oturumun sahibi (küçük harfe çevrilmiş kullanıcı adı) dosyanın içinde `app_username` anahtarında da tutulur ve yüklerken denetlenir; başka hesabın dosyası kopyalansa bile yüklenmez.
* Dosyayı `Program Files` yerine kullanıcının yerel veri dizininde barındırarak Windows yazma izni kısıtlamalarını önler.
* DPAPI yalnızca Windows'ta vardır. Başka sistemde oturum kaydedilemez ve giriş hata verir.

### 2.5. `DownloadService` (`backend/download_service.py`)
* Adresler gönderi listesiyle gelir; gönderi başına Instagram API isteği yapılmaz. Adresler sürelidir; 403/410 "Listeyi yenile (F5)" der.
* Ad: `hesap_kimlik.uzantı`, çoklu gönderide `_1`, `_2`. Ad temizlenir; Windows'un ayrılmış adlarına (`CON`, `COM1` vb.) `_` eklenir.
* Yalnızca `https` ve `image/` veya `video/` yanıtı kabul edilir. Boş veya `Content-Length`'ten kısa dosya hatadır.
* Gönderi adıyla başlayan benzersiz `.part` dosyasına yazılıp `os.rename` ile adlandırılır. `rename` Windows'ta var olan dosyayı ezmez.
* **Uyarı:** `requests` hataları `OSError` alt sınıfıdır; `except` sırası değişirse ağ hatası "Klasöre yazılamadı" olarak bildirilir.
* `download_many` art arda 3 hatada durur.
* `USER_AGENT` buradadır; `OcrService` de bunu kullanır.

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
