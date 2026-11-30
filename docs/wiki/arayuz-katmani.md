# Arayüz ve QML Bileşenleri

Uygulamanın görsel katmanı Qt Quick ve QML ile geliştirilmiştir. Ekran boyutlarına duyarlı (responsive), pencereli ve modern kart tabanlı bir deneyim hedeflenmiştir.

---

## 1. Dizin Yapısı ve Rolleri

```
qml/
├── main.qml                 # Ana pencere, StackView ve tek RemovalDialog örneği
├── Theme.qml                # Renk ve ölçü tokenları, icon() yardımcısı (Singleton)
├── utils.js                 # fold(): aramada büyük/küçük harf ve İ/ı farkını yok sayar
├── qmldir                   # Theme singleton bildirimi
├── pages/
│   ├── LoginPage.qml        # Giriş, kayıtlı hesaplar, hesap ekleme, açılışta son hesap
│   ├── CollectionsPage.qml  # Kapak görselli grid, hesap menüsü, arama, sıralama, sabitleme, gizleme, silme
│   └── MediaPage.qml        # Gönderi gridi, arama, sıralama, toplu seçim, indirme klasörü
├── dialogs/
│   ├── PreviewDialog.qml    # Gönderi detayı, açıklama, indirme, OCR aksiyonları
│   ├── ConfirmDialog.qml    # Silme, çıkarma ve hesap kaldırma için ortak onay
│   ├── CollectionPickerDialog.qml  # Eklenecek hedef koleksiyonu seçme
│   ├── UpdateDialog.qml     # Yeni sürüm teklifi, indirme ve kurulum durumu
│   └── RemovalDialog.qml    # Toplu işlem (çıkarma/silme/ekleme/indirme) ilerlemesi ve özeti
└── components/
    ├── MediaViewer.qml      # Fotoğraf, video, carousel ve alan seçici
    ├── KeyGrid.qml          # Klavyeyle gezilebilen grid, kaydırmayı koruyan güncelleme
    ├── FocusRing.qml        # Grid kutusu odak çerçevesi
    ├── IconButton.qml       # İpucu ve erişilebilir adı olan ikon düğmesi
    ├── AppToolBar.qml       # Sabit yükseklikli üst çubuk
    ├── AppScrollBar.qml     # Gerektiğinde görünen kaydırma çubuğu
    └── ErrorBanner.qml      # Hata bandı
```

İkonlar `assets/icons/` altındaki SVG dosyalarıdır (emoji kullanılmaz).

---

## 2. Temel Arayüz Bileşenleri

### 2.1. `Theme.qml` (Tasarım Sistemi)
Tüm renkler ve UI sabitleri tek merkezden yönetilir:
* **`primary` / `accent`:** Beyaz metinle en az 4.5:1 kontrast veren mavi (`#0A66C2`).
* **Renk biçimi:** QML sekiz haneli rengi `#AARRGGBB` olarak okur. `#00000099` tamamen saydamdır.
* **Ölçüler:** `toolbarHeight`, `pageMargin`, `scrollGutter`, yazı boyutları.

### 2.2. `MediaViewer.qml` (Evrensel Medya Görüntüleyici)
Üç farklı Instagram medya türünü tek bir bileşende sorunsuz sunar:
1. **Fotoğraf (`mediaType == 1`):** `Image` bileşeni ile `PreserveAspectFit` oranında gösterilir.
2. **Video (`mediaType == 2`):** `Video` bileşeni ve `MediaPlayer` ile tıkla-oynat/duraklat mantığıyla çalışır.
3. **Carousel / Çoklu Slayt (`mediaType == 8`):** `SwipeView` üzerinde fotoğraflar ve videolar sıralanır; hover veya klavye odağında beliren ileri/geri okları ve alt `PageIndicator` ile gezilir.

* **Klavye:** `←`/`→` slayt, `Boşluk` video oynat/duraklat, `Esc` alan seçimini iptal eder.
* **Veri:** `resources` ham JavaScript dizisi olarak verilmelidir. `ListModel`'e eklenen dizi iç içe `ListModel` olur, `.length` kaybolur ve carousel bozulur.

#### Alan Seçim Mekanizması (`selectionMode`):
* Kullanıcı OCR için bir bölge seçmek istediğinde `selectionArea` (`MouseArea`) devreye girer.
* Fare sürüklendikçe `selectionRect` yarı saydam mavi bir kutu çizer.
* Fare bırakıldığında gerçek piksel koordinatları letterbox paylarından arındırılarak normalize edilir (`0.0` - `1.0`) ve `regionSelected(sourceUrl, nx, ny, nw, nh)` sinyali yayılır.

### 2.3. `PreviewDialog.qml` (Önizleme Penceresi)
Gönderiyi modal bir diyalog içerisinde açar:
* **Sol Panel (`MediaViewer`):** Medyanın orijinal oranında büyük önizlemesi.
* **Sağ Panel:**
  - Kopyalanabilir gönderi açıklaması (`TextEdit`).
  - **Otomatik Tara (OCR):** Görselin/videonun tamamını tarar.
  - **Alan Seçerek Tara:** Kullanıcının fareyle belirlediği kutuyu tarar.
  - **İşlem Durumu:** Tarama esnasında `BusyIndicator` ve *"Seçilen alan taranıyor…"* geri bildirimi.
  - **Sonuç Kutusu:** Tanınan metin ve tek tıkla panoya kopyalama butonu.
  - **İndir (ana düğme):** Açık gönderiyi indirir. Sonuç düğmenin altında görünür; başarıda "Klasörü aç" çıkar. Başka gönderinin sonucu gösterilmez; süren indirme önizleme yeniden açılınca görünür.
  - **Instagram'da Aç:** Gönderiyi varsayılan web tarayıcısında açar.
* **Alçak pencere (`compact`):** OCR taranırken veya sonuç görünürken açıklama gizlenir (`captionHidden`); yoksa panel taşar. Yan panele satır eklerken 640×480 sığma testi çalıştırılmalıdır.

### 2.4. Liste Güncelleme Kuralları
* Grid modeli yeniden atanınca kaydırma başa döner. Çıkarma ve silme sonrası güncellemeler `KeyGrid.keepPosition()` içinde yapılır.
* `MediaPage`'den geri dönüş `goBack()` üzerinden yapılır; bu işlev süren gönderi indirmesini de durdurur.
* `MediaPage` grid modeli yalnızca kimlik tutan bir `ListModel`'dir; delegate veriyi `visibleMedias[index]`'ten okur. Yeni sayfa sona eklenir (`syncRows`), böylece kaydırma ve yüklenmiş görseller korunur.

### 2.5. Sayfa Davranışları
* **Açılış:** Son kullanılan hesap kayıtlı oturumuyla bir kez açılmayı dener. `.env` değerleri varsa yalnızca alanlar dolar.
* **Hesap menüsü:** Koleksiyonlar sayfasının üst çubuğunda; geçerli hesap işaretlidir. "Hesap ekle" ve "Bu hesabı kaldır…" buradadır. Geçiş sürerken kapatılamayan bir pencere eski hesapta işlem yapılmasını engeller.
* **Hesap ekleme ve yeniden bağlanma:** `LoginPage` `addMode` ile koleksiyonların üstüne açılır; "Vazgeç" veya `Esc` geri döner. Süresi dolan oturumda kullanıcı adı dolu gelir.
* **Gezinme tek yerde:** `main.qml`, `loggedIn` gelince yığını boşaltıp yeni `CollectionsPage` açar. Sayfalar kendileri sayfa açmaz; her sayfa tek hesaba aittir.
* Giriş ekranındaki hata şeridi kartın en üstündedir; alttayken kayıtlı hesap listesi onu ekran dışına itiyordu.
* **Sayfalı yükleme:** İlk sayfada grid açılır. Liste tamamlanana kadar seçim, çıkarma, sıralama ve yenileme kapalıdır; arama açıktır. Yarıda hata olursa gelenler kalır ve bant "Liste eksik yüklendi." der.
* **Arama ve sıralama:** Gönderiler açıklama ve hesap adında aranır. Tarih sıralaması paylaşım tarihidir; kaydetme tarihi verisi yoktur.
* **İndirme:** Seçim çubuğundaki "İndir" seçilenleri ekrandaki sırayla indirir. Dar pencerede (`width < 760`) "Koleksiyona ekle" düğmesi "Ekle" yazar. Seçim modundan çıkış "Bitti" veya `Esc` iledir.
* **İndirme klasörü:** Gönderiler sayfasının araç çubuğundaki menü geçerli yolu gösterir; "Klasörü aç" ve "Klasörü değiştir" (`FolderDialog`) sunar.
* **Koleksiyona ekleme:** Seçim çubuğundan yapılır; gönderiler eski koleksiyonlarında da kalır. Taşıma yoktur.
* **Sabitleme:** Sabitlenen koleksiyonlar her sıralamada sabitleme sırasıyla en başta durur.
* **Gizleme:** Kapağın üstündeki göz düğmesi veya `H`. Gizliler üst çubuktaki göz düğmesiyle (`Ctrl+H`) görünür; her açılışta ve girişte kapalı başlar. Gizli koleksiyon varken "Tüm gönderiler" de saklanır, çünkü gizli gönderileri içerir.
  - Liste, arama ve ekleme hedefleri yalnızca `openCollections`'ı kullanmalıdır; `collections` gizlileri de içerir.
  - Bu bir görünüm gizlemesidir: PIN veya şifreleme yoktur, uygulamayı kullanan herkes gizlileri açabilir.

---

### 2.6. Pencere Yerleşimi
Ölçekleri farklı iki ekran varken (ör. %100 ve %200) fare ana ekranda değilse Qt pencereyi görünmeyen bir konuma ve yanlış boyutta açabiliyor. `main.py`, `window_placement.center_on_screen` ile pencereyi ana ekranın ortasına koyar. Buradaki 1000×700 boyutu `main.qml` ile aynı tutulmalıdır.

---

## 3. Klavye Kısayolları

| Tuş | Yer | İşlem |
| :--- | :--- | :--- |
| Ok tuşları, `Enter`, `Boşluk` | Gridler | Gezinme ve açma/seçme |
| `Delete` | Koleksiyonlar | Silme onayı (yalnızca kullanıcı koleksiyonu) |
| `P` | Koleksiyonlar | Seçili kartı sabitleme veya sabitlemeyi kaldırma |
| `H`, `Ctrl+H` | Koleksiyonlar | Seçili kartı gizleme/açma; gizlileri gösterme/saklama |
| `Ctrl+F`, `F5` | Koleksiyonlar, gönderiler | Arama, yenileme |
| `Ctrl+A`, `Esc` | Gönderiler | Tümünü seçme, seçim modundan çıkma |
| `Alt+Sol` | Gönderiler | Geri |

Seçim yalnızca görünen gönderileri kapsar; arama ile gizlenen gönderi seçimden düşer.

---

## 4. İlgili Dokümanlar
* [[mimari|Sistem Mimarisi]]
* [[ocr-ve-medya|OCR ve Medya İşleme Boru Hattı]]
* [[backend-servisleri|Backend Servisleri ve Köprü Mimarisi]]
* [[testler|Testler ve Doğrulama]]
* [[bilinen-sinirlar|Bilinen Sınırlar ve Açık İşler]]
* [[rules|Geliştirme ve Commit Kuralları]]
