# Testler ve Doğrulama

Testler `unittest` ile yazılmıştır ve sahte istemcilerle çalışır; Instagram'a istek göndermez, gerçek oturum dosyasına ve kayıt defterine yazmaz.

```powershell
.\venv\Scripts\python.exe -m pytest -q
```

---

## 1. Test Dosyaları

| Dosya | Kapsam |
| :--- | :--- |
| `test_instagram_service.py` | Silme güvenliği, ekleme hedef denetimi, art arda hata sınırı, sayfalama, iptal, oturum kullanımı |
| `test_session_store.py` | Oturumun yalnızca sahibine yüklenmesi, şifreli yazılması, eski şifresiz dosyaların taşınması (gerçek DPAPI kullanır, yalnızca Windows) |
| `test_collection_list_store.py` | Sabitleme ve gizleme listelerinin hesap başına saklanması |
| `test_download_service.py` | Dosya adları, yarım dosya bırakmama, üzerine yazmama, hata mesajları (sahte `requests` yanıtı) |
| `test_download_folder_store.py` | Varsayılan ve seçilen indirme klasörü |
| `test_update_service.py` | Güncellemenin güvenlik kuralları (sahte ağ) |
| `test_update_bridge.py` | Güncelleme durumları, engelde yeniden deneme, kapanışta iptal |
| `test_release_packaging.py` | Kararlı exe sabitleri, özet kapısı, kurulum betiği, iş akışları, `release.py` |
| `test_build_verify.py` | Denemenin yalıtımı ve gerçek kurulum kaydının korunması (sahte `winreg`) |
| `test_isolation.py`, `test_selftest.py` | Yalıtık çalışma ve paket öz sınaması |
| `test_errors.py` | Kullanıcıya gösterilen hata mesajları |
| `test_ocr_bridge.py` | OCR sonucu ve hatasının istek numarasıyla dönmesi (sahte servis); QML'e ulaşması `test_qml_pages.py` içinde sınanır |
| `test_ocr_service.py` | Büyütme bellek sınırı, dış girdi denetimi, ffmpeg komutu ve hata metinleri (Tesseract, ffmpeg ve ağ sahte) |
| `test_log_setup.py` | Günlük dosyası; adres ve yanıt gövdesi gizleme |
| `test_qml_bridge.py` | Sonuç teslimi, iptal, tek seferde tek yazma işlemi, özet mesajları |
| `test_account_store.py`, `test_credentials_store.py` | Hesap listesi; hesap başına şifre (sahte kasa) |
| `test_qml_pages.py` | Gerçek QML sayfaları: açılış, hesap ekleme/geçiş/kaldırma, sayfalı yükleme, arama, sıralama, seçim, ekleme, sabitleme, gizleme, indirme, dar pencereye sığma |
| `test_window_placement.py` | Pencerenin ekrana yerleştirilmesi |

`qt_app.py` testlerin paylaştığı uygulama nesnesidir ve varsayılan olarak `offscreen` platformunu kullanır.

---

## 2. Test Yazarken Dikkat Edilecekler
* `main.qml` yükleyen testler `updateBridge` ve `ocrBridge` bağlam özelliklerini sahte servisle vermelidir; testler GitHub'a istek göndermez ve Tesseract çalıştırmaz.
* CI `pytest` kullanır (`pytest.ini`); `unittest` komutu da çalışır. Lint: `ruff check .`
* Sahte veriler gerçek türleri taklit etmelidir. Kimliği kısa metin veren sahte veri, uzun sayısal kimliklerin QML'de bozulmasını gizlemişti. Kimlik davranışı `BigIdClient` ile (gerçek `instagrapi` ayrıştırıcısı) sınanır.
* `Backend` kurulurken sahte `credentials_store`, `list_store` ve geçici dosya kullanan `account_store` verilmelidir; aksi halde test gerçek kayıt defterine yazar.
* `Backend` kurulurken sahte `folder_store` ve `download_service` de verilmelidir; aksi halde test ağa çıkar veya gerçek İndirilenler klasörüne yazar.
* `openDownloadFolder` başarılı olursa gerçek Gezgin penceresi açar; testler yalnızca açılamayan bir yol kullanır.
* `SessionStore` testleri geçici klasör kullanır.
* Sayfa testlerinde arka plan sonucu sabit süreyle beklenmez; `settle()` görevler arayüze ulaşana ve sayfa geçişi bitene kadar bekler. Bir görevi test bilerek bekletiyorsa `settle(held=1)` kullanılır. Kalan `wait(ms)` çağrıları yerleşim, pencere animasyonu, elle yayılan sinyal ve "bir şey olmadı" denetimi içindir.
* `InstagramService` yazma testleri `_write_gap = 0` verir; aksi halde istekler arası rastgele beklenir.
* QML sayfa testleri pencere açmadan çalışır; tuş testleri `QTest` ile yapılır.

---

## 3. Uygulamayı Elle Denerken
* Kayıtlı hesap varsa ve `.env` yoksa uygulama açılışta gerçek hesaba kendiliğinden bağlanır (şifre kayıtlı olmasa da). Giriş istemeyen bir açılış denemesi `INSTAGRAMKOLEKSIYON_HOME` ile yalıtık yapılmalıdır.
* `offscreen` platformunda ekran görüntüsü alınırken vurgulu (highlighted) Material düğmeler çizilmez. Görsel kontrol `QT_QPA_PLATFORM=windows` ile yapılmalıdır.

---

## 4. İlgili Dokümanlar
* [[bilinen-sinirlar|Bilinen Sınırlar ve Açık İşler]]
* [[backend-servisleri|Backend Servisleri ve Köprü Mimarisi]]
* [[arayuz-katmani|Arayüz ve QML Bileşenleri]]
* [[rules|Geliştirme ve Commit Kuralları]]
