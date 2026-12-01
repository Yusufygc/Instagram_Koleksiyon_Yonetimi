# Değişiklik ve İşlem Kayıt Defteri (Log)

Bu dosya, projede gerçekleştirilen mimari kararların, özellik eklemelerinin, hata çözümlerinin ve dokümantasyon güncellemelerinin kronolojik kayıt defteridir. En yeni kayıt en üstte yer alır.

---

## [2026-12-01] CHORE | İlk yayın v1.1.0
- `master` push edildi; CI `test` ve `audit` işleri geçti.
- `v1.1.0` etiketi `bcb5ce8` üzerine kondu. Yerelde duran, hiç push edilmemiş eski `v1.1.0` etiketi taşındı; sürüm numarası değişmedi.
- Release iş akışının tüm adımları geçti: soy ve sürüm denetimi, testler, exe özet kapısı (onaylananla aynı), paket öz sınaması. Kurulum dosyası ve `.sha256` yayınlandı.
- Uygulamanın güncelleme denetimi yayını 1.0.0 için yeni sürüm, 1.1.0 için güncel olarak okudu. Kurulum dosyası indirilmedi ve kurulmadı.

## [2026-12-01] REVIEW | Aşama B kapatıldı
- Karar: kalan büyük yapılar (17b) bölünmedi; gerekçeler [[denetim-2026-12-01]] sayfasında.
- Son doğrulama: 304 test ve lint geçti; exe özeti onaylananla aynı; paket öz sınaması ve yalıtık paketli açılış (8 sn) geçti; Inno derlemesi dört lisans dosyasını paketledi.
- Kurulum denemesi (kayıt defterine dokunur), gerçek Instagram hesabı ve GitHub Actions çalıştırılmadı.

## [2026-12-01] FIX | Güncelleme indirmesinin hata yolları ve sadeleştirme
- `release_to_update` ve `download_installer` küçük yardımcılara bölündü; ikisi de ölçüm eşiklerinin altında.
- Giderilen hatalar: yarıda kopan yanıt (`IncompleteRead`) yakalanmıyor ve `.part` kalıyordu; klasör oluşturma ve dosya taşıma hataları ham `OSError` veriyordu; sayı olmayan `size` ham hata veriyordu; eski indirme, yenisi taşınamadan siliniyordu.
- `digest` artık yalnızca tam biçimde kabul edilir; bozuksa `.sha256` dosyasına bakılır.
- 304 test ve lint geçti. Gerçek GitHub yayınıyla denenmedi.

## [2026-12-01] REVIEW | OCR köprüsü ayrıldı
- OCR slotları ve sinyalleri `Backend`'den `backend/ocr_bridge.py` dosyasına taşındı; QML `ocrBridge` kullanıyor.
- Karar: üç köprüde tekrarlanacak arka plan teslim kodu `workers.JobBridge` tabanına alındı.
- 292 test ve lint geçti. Gerçek `main()` yalıtık çalıştırılıp yerel bir görsel gerçek Tesseract ile tarandı; metin önizlemede göründü. Exe yeniden derlenmedi.
- `Backend` hâlâ denetim eşiklerinin üstünde; hedefli kapsamda daha fazla bölünmedi.

## [2026-12-01] REVIEW | Toplu işlem özetleri ayrı modülde
- Özet işlevleri `qml_bridge.py` içinden `backend/summaries.py` dosyasına taşındı. Dört yerde elle kurulan sözlük `job_summary` ile birleştirildi; çıkarma özetinde eksik olan `addedCount` artık 0 olarak geliyor.
- Karar: denetimin önerdiği `JobSummary` dataclass eklenmedi; QML sözlük okuduğu için tek kurucu işlev yeterli.
- 285 test ve lint geçti.

## [2026-12-01] LINT | Sayfa testlerinde sabit beklemeler kaldırıldı
- Arka plan sonucunu bekleyen sabit süreler `settle()` ile değiştirildi; yalnızca test dosyası değişti.
- Doğrulama: görev başına 0,8 sn gecikmeyle önce 31 test kırıldı, sonra 63/63 geçti. Tam paket 283 test; süre 148 sn'den 108 sn'ye indi.

## [2026-12-01] REVIEW | Denetim düzeltmeleri (Aşama A)
- Bulgu 1-15, 19 ve 20 düzeltildi; ayrıntılı durum [[denetim-2026-12-01]] sayfasında. 16-18 bilerek sona bırakıldı.
- Karar: lisans "tüm hakları saklı". `delay_range` yerine yalnızca yazma istekleri arasına bekleme eklendi (listeleme yavaşlamasın). ffmpeg yedek yolu kaldırıldı.
- Kendi gözden geçirmede iki hata bulunup giderildi: `logout` çağrısı kilit dışında kalmıştı; yanıt gövdesi yanlış günlükçü susturulduğu için gizlenmiyordu.
- 283 test ve lint geçti. Exe özeti değişmedi; öz sınama ve Inno derlemesi geçti. Gerçek hesapla deneme yapılmadı.

## [2026-12-01] REVIEW | Kapsamlı sistem denetimi
- 20 bulgu; ayrıntı ve aksiyon planı [[denetim-2026-12-01]] sayfasında. Uygulama kodu değiştirilmedi.
- 248 test ve lint geçti. Kapak önbelleği yarışı, isteklerde zaman aşımı eksikliği ve OCR büyütme bellek artışı yerelde yeniden üretildi.

## [2026-11-30] CHORE | Python 3.13 ve bağımlılık yükseltmesi
- CI güvenlik taraması Pillow 12.3.0 ve python-dotenv 1.0.1 yüzünden başarısızdı. Taramayı gevşetmek yerine paketler düzeltilmiş sürümlere yükseltildi.
- Python 3.10.11 → 3.13.17, PySide6 6.7.2 → 6.12.0, `instagrapi` 3.0.13 → 3.2.24, Pillow → 13.0.0, python-dotenv → 1.2.4. Geçişli sürümler kilit dosyasında yenilendi.
- Karar: Python 3.12 yerine 3.13 seçildi; 3.12 için artık Windows kurulum dosyası çıkmıyor.
- Geçici `InstagramClient` silindi; `instagrapi` aynı düzeltmeyi kendisi içeriyor.
- Exe özeti bilerek yenilendi. Yeni exe bu makinede açıldı; öz sınama ve kurulum denemeleri geçti. CI eylemleri Node 24 sürümlerine (`checkout@v7`, `setup-python@v7`) alındı.
- Gerçek hesapta giriş yeni sürümle denenmedi.

## [2026-11-30] CHORE | İlk GitHub CI çalışması
- `test` işinde tek hata: bir test dosyayı kodlama belirtmeden açıyordu; `cp1252` makinede Türkçe harf yazılamadı. Uygulama kodunda aynı hata yok. Düzeltme sonrası `test` geçti.
- İkinci hata zamanlamaydı: sayfa testleri koleksiyon listesinin 600 ms içinde geldiğini varsayıyordu. Liste geciktirilerek yerelde tekrarlandı; girişten sonra artık liste gelene kadar bekleniyor. Testlerdeki diğer sabit beklemeler duruyor.
- `audit` işi başarısız kalıyor; ayrıntı ve gerekçe [[bilinen-sinirlar]] sayfasında. İş akışı gevşetilmedi.

## [2026-11-30] FEAT | Çoklu hesap ve hesaplar arası geçiş
- Hesap menüsü, hesap ekleme/kaldırma, şifresiz geçiş. Her hesabın oturumu ayrı şifreli dosyada; şifreler hesap başına kasada.
- Karar: hesap başına oturum saklanır (her geçişte şifreyle giriş reddedildi). Geçişte şifre sorulmaz; gizlilik sonucu [[bilinen-sinirlar]] sayfasında.
- Tek hesaplı sürümün oturumu ve hatırlanan girişi ilk hesap olarak taşınır. `credentials_store.py` içindeki sessiz hata yutmaları kaldırıldı.
- Gerçek hesaplarla henüz denenmedi.

## [2026-11-30] FIX | Güncellemede eski sürüm kalıntıları
- Inno yalnızca üzerine yazdığı için eski modüller ve paket klasörleri kalıyordu (gerçek kurulum denemesiyle doğrulandı). `_internal` artık kurulumdan önce siliniyor.
- İndirilen eski kurulum dosyaları açılışta siliniyor.
- Qt'nin QML önbelleği yalıtım klasörünü tanımıyordu; derleme denemeleri gerçek veri klasörüne önbellek yazıyordu. Disk önbelleği kapatıldı.

## [2026-11-30] BUILD | Üretim dağıtım sistemi
- Kararlı exe, özet kapısı, yalıtık derleme denemeleri, yeni kurulum betiği, `version.py`, `tools/release.py`, CI ve yayın iş akışları, uygulama içi güncelleme eklendi. `build_exe.bat` ve kökteki `installer.iss` kaldırıldı. Yeni sayfalar: [[surum-yayinlama]], [[guncelleme-sistemi]].
- Karar: Python 3.10.11 ile kuruldu; sonraki yükseltme exe'nin bilerek değiştirilmesini gerektirir.
- Karar: güncelleme servisinde `..` içeren indirme adresi reddediliyor; sürüm sayfası adresi yanıttan alınmıyor.
- Henüz yayın yok; GitHub derlemesi ve uçtan uca güncelleme doğrulanmadı. Derleme makinesinde Akıllı Uygulama Denetimi kapalı.

## [2026-11-30] FIX | Gönderi kimliklerinin QML'de yuvarlanması
- Belirti: indirme bitiyor ama düğme "İndiriliyor…" durumunda kalıyordu.
- Neden: `instagrapi` gönderi kimliğini sayı olarak veriyor; QML 19 basamaklı sayıyı yuvarlıyor. İlk sürümlerden beri çıkarma ve ekleme de Instagram'a yanlış kimlik gönderiyordu.
- Düzeltme: kimlik servisten metin olarak çıkıyor. Testler artık gerçek `instagrapi` ayrıştırıcısını kullanıyor.

## [2026-11-30] FEAT | Gönderi indirme
- Önizlemeden tek gönderi, seçim çubuğundan toplu indirme. Yeni servisler: `DownloadService`, `DownloadFolderStore`.
- Karar: sabit indirme klasörü (İndirilenler içinde `Instagram`); her indirmede klasör sorulmaz. Arşiv amacı olmadığı için alt klasör ve bilgi dosyası yok.
- Dar pencerede seçim çubuğundan "Vazgeç" kaldırıldı; önizlemede OCR alanı açıkken açıklama gizleniyor.
- Gerçek hesapta henüz denenmedi.

## [2026-11-30] SECURITY | Oturum dosyasının şifrelenmesi
- `session.json` artık Windows DPAPI ile şifreli yazılıyor (`backend/dpapi.py`). Yeni bağımlılık yok.
- Açılışta eski şifresiz oturum şifreleniyor ve uygulama klasöründeki eski kopya siliniyor.
- Karar: DPAPI seçildi; saklanacak ayrı bir anahtar gerektirmiyor.

## [2026-11-30] DOCS | Wiki ve README güncellemesi
- [[testler]] ve [[bilinen-sinirlar]] sayfaları eklendi.
- README'de desteklenen Python aralığı, PyInstaller kurulumu, kullanım ve güvenlik bölümleri düzeltildi.
- Karar: Python ve `instagrapi` yükseltmesi ertelendi; giriş mevcut düzeltmeyle gerçek hesapta çalışıyor.

## [2026-11-30] FIX | Pencerenin ekran dışında açılması
- Ölçekleri farklı iki ekran varken (%100 ve %200) fare ana ekranda değilse pencere görünmeyen bir konuma ve iki kat boyutta açılıyordu. Pencere artık ana ekranın ortasına yerleştiriliyor (`window_placement.py`).

## [2026-11-30] FIX | Şifreli girişin TypeError ile bitmesi
- `instagrapi` 3.0.13 giriş anahtarını artık 404 dönen `qe/sync/` adresinden istiyordu. `InstagramClient` anahtarı `launcher/sync/` adresinden alıyor.
- Kalıcı düzeltme `instagrapi` 3.2.3'te ve Python 3.11+ istiyor; Python 3.10 için son sürüm (3.1.0) hatayı içeriyor.
- Sahipsiz eski oturum artık yüklenmediği için bu şifre adımı çalışmış ve hata görünür olmuştu.

## [2026-11-30] FEAT | Otomatik giriş, sayfalı yükleme, hesap araması, koleksiyona ekleme ve sabitleme
- "Beni hatırla" açıksa açılışta tek giriş denemesi yapılır.
- Gönderiler sayfa geldikçe gösterilir; liste tamamlanana kadar yazma işlemleri kapalıdır.
- Hesap adında arama ve paylaşım tarihine göre sıralama eklendi.
- Seçilen gönderiler başka koleksiyona eklenebilir (taşıma yok).
- Koleksiyonlar sabitlenebilir; sabitlemeler yalnızca yerelde tutulur (`CollectionListStore`).
- Karar: indirme (tek gönderi ve seçim) ayrı bir aşamada planlanacak.
- Koleksiyon gizleme eklendi. Karar: PIN yok, düğmeyle açılır; gizli koleksiyon varken "Tüm gönderiler" de saklanır.

## [2026-11-30] FIX | Yanlış hesaba giriş, kilit beklemesi ve görev belleği
- Kayıtlı oturum her kullanıcı adına yükleniyordu; başka bir kullanıcı adı yazılsa da eski hesaba giriş yapılabiliyordu. Oturum artık sahibine bağlı. Eski oturum dosyası bir kez tam girişle yenilenir.
- Gönderi indirme kilidi tüm sayfalar boyunca tutuyordu. İndirme sayfa sayfa yapılıyor, geri dönünce ve iptalde duruyor.
- Biten görevlerin yakaladığı değerler bellekte kalıyordu. Sonuçlar tek bir teslim sinyaliyle taşınıyor.
- Ürün koleksiyonu artık listelenmiyor. Silme sırasında kapak istekleri duruyor. Koleksiyon gridi kaydırma konumunu koruyor.
- Oturum, çıkış, hata mesajı ve sayfa güvenlik kuralları için testler eklendi.

## [2026-11-30] FIX | Otomatik koleksiyonda silme riski ve kaybolan arka plan sonuçları
- Otomatik "Tüm gönderiler" koleksiyonu silinebiliyordu; bu işlem tüm kaydedilenleri çıkarırdı. Silme yalnızca `MEDIA` türüne izin veriyor (arayüz ve servis).
- Arka plan görevinin sonucu, `Worker` referansı tutulmadığı için kaybolabiliyordu.
- Silmede tekil hatalar yutulup koleksiyon yine siliniyordu; artık hata veya iptalde koleksiyon silinmiyor.
- Carousel `resources` dizisi `ListModel` içinde bozuluyordu. `#00000099` rengi saydam olduğu için rozet zemini görünmüyordu.

## [2026-11-30] FEAT | Arayüz erişilebilirliği, arama/sıralama, toplu seçim ve kapak görselleri
- Klavye kullanımı, görünür odak, SVG ikonlar, kontrast ve küçük pencere yerleşimi düzeltildi.
- Ortak `ConfirmDialog` ve ilerleme gösteren `RemovalDialog` eklendi; eski iki onay dosyası kaldırıldı.
- Genel `error` sinyali kaldırıldı; sonuçlar koleksiyon veya istek kimliği taşıyor.
- Çıkış yapma, yenileme ve şifreyi gösterme eklendi. Servis ve köprü testleri `tests/` altında.

## [2026-09-25] FIX | Oturum dosyasının kullanıcı yerel veri dizinine (LOCALAPPDATA) taşınması
- SessionStore sınıfı güncellenerek session.json dosya konumu Program Files yerine %LOCALAPPDATA%\InstagramKoleksiyonYoneticisi\ altına alındı.
- Kurulum sihirbazı sonrasında oluşan [Errno 13] Permission denied yazma izin hatası tamamen giderildi.

## [2026-09-25] DOCS | Kapsamlı proje tanıtım ve kurulum kılavuzu (README.md) eklendi
- Proje genel bakışı, öne çıkan özellikler, teknoloji yığını ve mimari özetlendi.
- Geliştirici kurulumu, PyInstaller ve Inno Setup derleme adımları ile güvenlik ilkeleri belgelendi.

## [2026-09-24] FIX | QColor tanımsızlık hatası ve FFmpeg tanı logları giderildi
- PreviewDialog.qml içinde Theme.primaryColor yerine Theme.primary kullanılarak QColor hatası çözüldü.
- main.py içinde QT_LOGGING_RULES ve QLoggingCategory filtre kuralları genişletilerek video akışı kapatılırken basılan aac ve tls uyarıları susturuldu.

## [2026-09-24] STYLE | Gönderi ve koleksiyon silme onay pencereleri minimal kart tasarımına dönüştürüldü
- UnsaveConfirmDialog ve DeleteCollectionDialog bileşenleri kompakt (360px), yuvarlatılmış kart görünümüne geçirildi.
- Standart İngilizce (Yes/No) butonlar yerine Türkçe (Vazgeç/Çıkar/Sil) eylem butonları eklendi.
- Uzun teknik paragraflar sadeleştirildi ve popup anchor uyarıları giderildi.

## [2026-09-24] INIT | Wiki sistemi, içerik haritası ve geliştirme kuralları kuruldu
- `docs/wiki/` altında LLM Wiki anayasasına uygun bilgi tabanı oluşturuldu.
- [[rules|rules.md]] dosyasına Türkçe, her dosyaya ayrı ve sıfır AI referansı içeren katı commit kuralları eklendi.
- Mimari, backend servisleri, arayüz, OCR boru hattı ve derleme süreçleri dokümante edildi.

## [2026-09-24] FIX | Alan seçerek OCR tarama hatası, QUrl yol dönüşümü ve kesişim hesabı düzeltildi
- Videodan yakalanan kare yolunun Windows yerel biçiminden (`C:\...`) QML uyumlu `QUrl.fromLocalFile` (`file:///C:/...`) biçimine dönüştürülmesi sağlandı (`qml_bridge.py`).
- QML tarafındaki `capturedFrameImage` bileşeninin `asynchronous: false` yapılarak senkron yüklenmesi sağlandı (`MediaViewer.qml`).
- Letterbox paylarını doğru ayıklayan matematiksel kutu kesişim algoritması uygulandı; görsel dışı ve geçersiz seçimlerde kullanıcıya anında uyarı verildi (`PreviewDialog.qml`).
- Alan tarama esnasında `BusyIndicator` ve *"Seçilen alan taranıyor…"* görsel durum bildirimleri eklendi.

## [2026-09-24] CHORE | .gitignore dosyasına PyInstaller ve Inno Setup çıktı klasörleri eklendi
- `.gitignore` dosyasındaki karmaşa giderildi; `build/`, `dist/`, `installer_output/`, `Output/` ve `*.spec` kuralları `# --- Dağıtım / Paketleme (PyInstaller & Inno Setup) ---` bloğunda toplandı.

## [2026-09-24] FEAT | Inno Setup kurulum betiği ve PyInstaller derleme otomasyonu oluşturuldu
- `build_exe.bat` ile PyInstaller onedir derleme konfigürasyonu tamamlandı.
- `installer.iss` ile Türkçe dil destekli, masaüstü kısayollu ve isteğe bağlı Tesseract OCR / FFmpeg winget kurulumu yapan Inno Setup kurulum sihirbazı oluşturuldu.

## [2026-09-24] FEAT | Tesseract OCR ve FFmpeg ile video karesi yakalama ve metin tanıma desteği eklendi
- `OcrService` sınıfı oluşturularak Türkçe + İngilizce dil desteği, düşük çözünürlüklü görselleri Lanczos ile büyütme ve FFmpeg alt süreciyle video karesi yakalama entegrasyonu sağlandı.

## [2026-09-24] REFACTOR | Tek parça backend.py modüler servis katmanına dönüştürüldü
- Orijinal `backend.py` dosyası kaldırılarak `backend/` dizini altında tek sorumluluk ilkesine uygun modüllere (`instagram_service.py`, `credentials_store.py`, `session_store.py`, `ocr_service.py`, `workers.py`, `qml_bridge.py`) ayrıldı.
