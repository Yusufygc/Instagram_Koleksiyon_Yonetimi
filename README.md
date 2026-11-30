# Instagram Koleksiyon Yöneticisi

![Sürüm](https://img.shields.io/badge/s%C3%BCr%C3%BCm-1.1.0-0A66C2)

Instagram'da kaydettiğiniz gönderileri ve özel koleksiyonlarınızı masaüstünden modern, hızlı ve konforlu bir şekilde yönetmenizi sağlayan **PySide6 (Qt Quick / QML)** tabanlı masaüstü uygulaması.

---

## Genel Bakış

Instagram web arayüzü ve mobil uygulaması, binlerce kaydedilmiş gönderi arasında arama yapmayı, içerikteki metinleri okumayı ve koleksiyonları toplu yönetmeyi zorlaştırır. **Instagram Koleksiyon Yöneticisi**, gönderilerinizi orijinal en-boy oranlarıyla büyük önizlemede incelemenizi, görsel ve videolardaki gömülü yazıları **OCR** ile anında metne dönüştürmenizi ve koleksiyonlarınızı zahmetsizce düzenlemenizi sağlar.

---

## Öne Çıkan Özellikler

* **Güvenli Kimlik ve Oturum Yönetimi:**
  * Parolalar düz metin olarak saklanmaz; Windows Credential Locker (**Keyring**) sistemiyle şifrelenir.
  * Her hesabın oturumu `%LOCALAPPDATA%` altında ayrı ve şifreli saklanır; birden çok hesap eklenip aralarında şifre sorulmadan geçilebilir.
* **Evrensel Medya Görüntüleyici (`MediaViewer`):**
  * **Fotoğraflar:** Orijinal çözünürlük ve oranda kristal netliğinde gösterim.
  * **Videolar:** Dahili oynat/duraklat kontrolleri ile akıcı video önizlemesi.
  * **Carousel (Çoklu Slayt):** Fotoğraf ve videolar arasında hover okları, ok tuşları ve sayfa göstergesiyle kolay geçiş.
* **Gelişmiş OCR (Optik Karakter Tanıma):**
  * **Otomatik Tarama:** Görselin veya videonun geçerli karesindeki tüm metinleri tek tıkla tanır.
  * **Alan Seçerek Tarama:** Görsel/video üzerinde fare ile serbest alan seçimi; letterbox (siyah boşluk) paylarını matematiksel olarak ayıklayan akıllı kesişim geometrisi.
  * **Çözünürlük İyileştirme:** Düşük çözünürlüklü kırpımları Lanczos enterpolasyonu ile büyüterek Tesseract tanıma doğruluğunu artırır.
  * **Çoklu Dil Desteği:** Türkçe ve İngilizce (`tur+eng`) karakter desteği.
* **Modern ve Minimal Arayüz:**
  * Windows 11 / Material Design ilkelerine uygun merkezi tasarım tokenları (`Theme.qml`).
  * Gönderi çıkarma ve koleksiyon silme işlemleri için onay, ilerleme, iptal ve sonuç özeti.
  * Klavyeyle kullanım ve görünür odak göstergesi.
* **Koleksiyon Yönetimi:**
  * Kapak görselli koleksiyon gridi, sık kullanılan koleksiyonları başa sabitleme.
  * Koleksiyonları ekrandan gizleme (görünüm gizlemesidir; PIN veya şifreleme içermez). Gizli koleksiyon varken "Tüm gönderiler" de saklanır.
  * Koleksiyon adında, gönderi açıklamasında ve hesap adında arama; paylaşım tarihine göre sıralama.
  * Birden çok gönderiyi seçip indirme, başka koleksiyona ekleme veya tek onayla kaydedilenlerden çıkarma.
  * Reels, video ve fotoğrafları tek tıkla bilgisayara indirme.
  * Büyük koleksiyonlarda gönderiler indikçe gösterilir.
  * Açılışta son kullanılan hesap kayıtlı oturumuyla açılır.
  * Kurulu uygulamada yeni sürüm bildirimi ve doğrulamalı güncelleme.
  * Tüm ağ ve görüntü işlemlerini ana arayüzü kilitlemeden yürüten `QThreadPool` arka plan mimarisi.
* **Bağımsız Kurulum Sihirbazı:**
  * Inno Setup ile hazırlanan Türkçe kurulum sihirbazı.
  * İsteğe bağlı olarak Tesseract OCR ve FFmpeg bileşenlerini `winget` üzerinden otomatik kurabilme yeteneği.

---

## Kullanım

| İş | Nasıl |
| :--- | :--- |
| Açılış | Son kullanılan hesap kendiliğinden açılır. |
| Hesap ekleme | Koleksiyonlar sayfasının üst çubuğunda hesap adı > "Hesap ekle". |
| Hesap değiştirme | Hesap menüsünden hesabı seç. |
| Hesabı kaldırma | Hesap menüsü > "Bu hesabı kaldır…". Yalnızca açık hesabın oturumu kapatılır. |
| Koleksiyon sabitleme | Karttaki iğne düğmesi veya `P`. |
| Koleksiyon gizleme | Kapağın üstündeki göz düğmesi veya `H`. Gizlileri göstermek için üst çubuktaki göz düğmesi veya `Ctrl+H`. |
| Koleksiyon silme | Karttaki çöp kutusu veya `Delete`. **İçindeki gönderiler kaydedilenlerden de çıkarılır; geri alınamaz.** |
| Tek gönderi indirme | Gönderiyi aç, "İndir". Önizlemeyi kapatsan da indirme sürer. |
| Toplu seçim | Koleksiyonu aç, "Seç" veya `Ctrl+A`. |
| Toplu indirme | Gönderileri seç, "İndir". İptal edilebilir; art arda 3 hatada durur. |
| İndirme klasörü | Gönderiler sayfasının üst çubuğundaki indirme düğmesi: klasörü aç veya değiştir. Varsayılan: İndirilenler içinde `Instagram`. |
| Koleksiyona ekleme | Gönderileri seç, "Koleksiyona ekle" (dar pencerede "Ekle"). Gönderiler eski koleksiyonlarında da kalır. |
| Kaydedilenlerden çıkarma | Seçim çubuğunda veya önizlemede "Çıkar". Geri alınamaz. |
| Arama ve sıralama | `Ctrl+F`. Açıklama ve hesap adında arar; tarih sıralaması paylaşım tarihine göredir. |
| Yenileme, geri | `F5`, `Alt+Sol`. |
| Güncelleme | Koleksiyonlar sayfasındaki güncelleme düğmesi. Açılış denetimi aynı pencereden kapatılır. |

Büyük koleksiyonlarda gönderiler indikçe görünür. Liste tamamlanana kadar seçme, çıkarma ve sıralama kapalıdır; tek gönderi indirilebilir.

İndirilen dosyalar `hesap_kimlik.mp4` veya `.jpg` adını alır; çoklu gönderinin sayfaları `_1`, `_2` ile numaralanır. Aynı adlı dosya varsa yeniden indirilmez. **Gizli koleksiyondan inen dosyalar bilgisayarda açıkta durur.**

---

## Bilinmesi Gerekenler

* Toplu ekleme ve çıkarma Instagram'ın hız sınırına takılabilir. Yeni bir işlemi önce önemsiz bir test koleksiyonunda deneyin.
* Gizleme, uygulamayı kullanan birine karşı koruma sağlamaz. Aynı hesaba e-posta ile girerseniz gizlediğiniz koleksiyonlar görünür.
* İki adımlı doğrulama kodu girişi desteklenmiyor.
* Ayrıntılar: [Bilinen Sınırlar](docs/wiki/bilinen-sinirlar.md).

---

## Sorun Giderme

* **Instagram doğrulama istiyor:** Girişi telefon uygulamasından veya tarayıcıdan onaylayıp tekrar deneyin.
* **Giriş art arda hata veriyor:** Denemeye devam etmeyin; bir süre bekleyin.
* **OCR çalışmıyor:** Tesseract OCR'ın, video taraması için ayrıca FFmpeg'in kurulu olduğunu kontrol edin.

---

## Teknoloji Yığını

| Katman | Teknoloji | Amaç |
| :--- | :--- | :--- |
| **Arayüz (UI)** | PySide6 (Qt Quick 2 / QML) | Bildirimsel, akıcı ve yüksek DPI destekli masaüstü arayüzü |
| **API İstemcisi** | `instagrapi` | Instagram koleksiyon ve medya sorguları |
| **OCR Motoru** | Google Tesseract OCR (`pytesseract`) | Görsellerden optik karakter tanıma |
| **Video İşleme** | FFmpeg | Canlı videolardan hassas zaman damgalı kare yakalama |
| **Görüntü İşleme** | Pillow (PIL) | Görsel kırpma, renk dönüşümü ve Lanczos büyütme |
| **Güvenlik** | `keyring` | İşletim sistemi seviyesinde güvenli parola saklama |
| **Paketleme** | PyInstaller & Inno Setup 6 | Taşınabilir `.exe` ve Windows kurulum sihirbazı üretimi |

---

## Kurulum ve Çalıştırma (Geliştirici)

### 1. Gereksinimler
* Python 3.13 (3.13.17 ile denendi; dağıtılan exe'nin özeti bu sürüme bağlıdır)
* Windows 10 / 11
* *(İsteğe bağlı)* Tesseract OCR ve FFmpeg (OCR ve video karesi yakalama özelliği için)

### 2. Adımlar

```powershell
# 1. Depoyu klonlayın
git clone https://github.com/Yusufygc/Instagram_Koleksiyon_Yonetimi.git
cd Instagram_Koleksiyon_Yonetimi

# 2. Sanal ortam oluşturun ve etkinleştirin
python -m venv venv
.\venv\Scripts\activate

# 3. Bağımlılıkları yükleyin (geçişli sürümler kilit dosyasından)
pip install -r requirements.txt -c requirements-lock.txt

# 4. (İsteğe bağlı) Test giriş bilgileri için .env oluşturun
copy .env.example .env

# 5. Uygulamayı başlatın
python main.py
```

### 3. Testler

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt -c requirements-lock.txt
.\venv\Scripts\python.exe -m ruff check .
.\venv\Scripts\python.exe -m pytest -q
```

---

## Dağıtım ve Kurulum Dosyası Oluşturma

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-build.txt -c requirements-lock.txt
```

```powershell
.\venv\Scripts\python.exe build_installer.py
```

*Çıktı:* `dist\installer\InstagramKoleksiyonYoneticisi-Setup-X.Y.Z.exe` ve `.sha256`. Inno Setup 6 kurulu olmalıdır. Yayın, `tools/release.py` ve `vX.Y.Z` etiketiyle yapılır: [Sürüm Yayınlama](docs/wiki/surum-yayinlama.md).

Kurulum dosyası imzasızdır. SmartScreen uyarısında "Ek bilgi → Yine de çalıştır" kullanılır. Akıllı Uygulama Denetimi engellerse bu seçenek çıkmaz; birkaç dakika sonra aynı dosyayı yeniden deneyin.

---

## Bilgi Tabanı ve Dokümantasyon

Projenin tüm mimari kararları, servis detayları, OCR boru hattı ve geliştirme kuralları `docs/wiki/` altında dokümante edilmiştir:

* **[İçerik Haritası (Index)](docs/wiki/index.md):** Tüm wiki sayfalarının listesi ve özetleri.
* **[Sistem Mimarisi](docs/wiki/mimari.md):** 3 katmanlı mimari ve iş parçacığı havuzu modeli.
* **[Backend Servisleri](docs/wiki/backend-servisleri.md):** Instagram, OCR, Keyring ve Session servisleri.
* **[Arayüz Katmanı](docs/wiki/arayuz-katmani.md):** QML bileşenleri ve Theme sistemi.
* **[OCR ve Medya Boru Hattı](docs/wiki/ocr-ve-medya.md):** Kesişim matematiği ve kare yakalama akışı.
* **[Derleme ve Dağıtım](docs/wiki/build-ve-dagitim.md):** PyInstaller ve Inno Setup yönergeleri.
* **[Sürüm Yayınlama](docs/wiki/surum-yayinlama.md):** Etiketle yayın ve geri alma.
* **[Güncelleme Sistemi](docs/wiki/guncelleme-sistemi.md):** Uygulama içi güncelleme ve güvenlik kuralları.
* **[Testler ve Doğrulama](docs/wiki/testler.md):** Test kapsamı ve elle deneme notları.
* **[Bilinen Sınırlar](docs/wiki/bilinen-sinirlar.md):** Sürüm kısıtları, gizlilik sınırları ve açık işler.
* **[Geliştirme ve Commit Kuralları](docs/wiki/rules.md):** Kodlama ve Git commit standartları.
* **[Değişiklik Kayıt Defteri (Log)](docs/wiki/log.md):** Kronolojik işlem kaydı.

---

## Güvenlik ve Gizlilik

* Uygulama tamamen istemci taraflı (client-side) çalışır.
* Kurulu uygulama açılışta yeni sürüm için GitHub'a tek bir istek gönderir; kimlik bilgisi eklenmez. Güncelleme penceresinden kapatılabilir.
* Kullanıcı adı, şifre ve oturum bilgileri **kesinlikle** geliştiriciye veya herhangi bir üçüncü taraf sunucuya iletilmez; yalnızca doğrudan Instagram resmi sunucularıyla güvenli HTTPS protokolü üzerinden haberleşir.
* "Şifreyi hatırla" ile kaydedilen parola Windows Credential Locker'da şifreli tutulur ve yalnızca süresi dolan oturumu yenilemek için kullanılır.
* **Hesaplar arasında şifre sorulmaz:** uygulamayı açabilen herkes eklediğiniz tüm hesaplara geçebilir ve gizli koleksiyonlarını açabilir. Ortak bilgisayarda hesabı kaldırın.
* Oturum dosyaları Windows hesabınıza bağlı olarak şifrelenir (DPAPI); başka bilgisayarda veya kullanıcıda açılmaz. Aynı Windows hesabında çalışan başka bir program yine de çözebilir, bu yüzden dosyaları paylaşmayın. "Bu hesabı kaldır" o hesabın oturum dosyasını ve kayıtlı şifresini siler.
* İndirilen gönderiler indirme klasöründe şifresiz durur; uygulamadaki koleksiyon gizleme bu dosyaları kapsamaz.
* `.env` dosyasına yazılan test parolası düz metindir. Bu dosya `.gitignore` kapsamındadır.

---

## Lisans

Tüm hakları saklıdır; koşullar [LICENSE](LICENSE) dosyasındadır. Birlikte gelen bileşenler kendi lisanslarındadır: [Üçüncü Taraf Bildirimleri](THIRD_PARTY_NOTICES.txt). Bu proje kişisel ve eğitim amaçlı kullanım için geliştirilmiştir.

**Resmi olmayan API:** Uygulama Instagram'a, Instagram'ın veya Meta'nın desteklemediği özel API üzerinden bağlanır. Bu kullanım Instagram koşullarına aykırı sayılabilir; hesabınız geçici veya kalıcı olarak kısıtlanabilir. Risk size aittir.
