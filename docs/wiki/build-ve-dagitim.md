# Derleme, Paketleme ve Kurulum

Uygulama imzasız bir Windows programı olarak dağıtılır: **PyInstaller** ile `.exe`, **Inno Setup 6** ile kurulum dosyası. Yayın adımları [[surum-yayinlama|Sürüm Yayınlama]], uygulama içi güncelleme [[guncelleme-sistemi|Güncelleme Sistemi]] sayfasındadır.

---

## 1. Tek Komut

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-build.txt -c requirements-lock.txt
```

```powershell
.\venv\Scripts\python.exe build_installer.py
```

Akış: exe derlenir → özet kapısı → paket öz sınaması → exe açılış denemesi → kurulum dosyası → `.sha256` → kurulum denemesi.

* **Çıktı:** `dist\installer\InstagramKoleksiyonYoneticisi-Setup-X.Y.Z.exe` ve `.sha256`.
* Seçenekler: `--skip-build`, `--no-verify`, `--update-launcher-hash`.
* `CI` ortam değişkeni varsa açılış ve kurulum denemesi atlanır; öz sınama koşar.
* `build/`, `dist/` ve `*.spec` dosyaları `.gitignore` kapsamındadır.

---

## 2. Kararlı Exe

Windows Akıllı Uygulama Denetimi (SAC) imzasız her çalıştırılabilir dosyayı özetine göre değerlendirir. Bu yüzden exe sürümler arasında **bayt bayt aynı** tutulur; sürümle değişen kod `_internal` altında `.pyc` olarak durur.

| Parça | Görevi |
| :--- | :--- |
| `packaging/launcher.py` | Yalnızca `main()` çağırır. **Değiştirilmez.** |
| `packaging/launcher_version_info.txt` | Sabit `1.0.0.0`. Gezgin'de exe özellikleri hep bu sürümü gösterir. |
| `--debug=noarchive`, `--onedir`, `--noupx` | Uygulama kodu exe'nin dışında kalır. |
| `LAUNCHER_EPOCH` | Zaman damgasını sabitler. |
| `requirements-lock.txt`, `.gitattributes` | Paket sürümleri ve satır sonları her makinede aynı. |
| `packaging/launcher.sha256` | Onaylanan özet. Farklı özet derlemeyi ve yayını durdurur. |

`tests/test_release_packaging.py` bu sabitleri korur. `EXCLUDED_MODULES` listesi de özeti etkiler. Derlemeden sonra silinen Qt parçaları (`prune`) özeti etkilemez; paket yaklaşık 381 MB'den 204 MB'ye iner.

**Doğrulanan (2026-11-30, tek geliştirici makinesi):** art arda iki derleme, farklı klasörde bir derleme ve kaynak kod değiştikten sonraki derleme aynı özeti verdi (`476184da…`).

**Doğrulanan (2026-12-01):** `v1.1.0` yayınında GitHub Actions derlemesi onaylı özeti verdi (`54adf8e8…`).

**Doğrulanmayan:** Bu makinede SAC **kapalı** olduğu için onaylanan exe'nin SAC açık bir makinede açılacağı da denenmedi. Onay kapısı yalnızca exe'nin değişmediğini garanti eder. Windows güvenlik ayarları değiştirilmez.

### 2.1. Exe'yi bilerek değiştirmek

Gerekçe: Python, PyInstaller veya bağımlılık yükseltmesi, simge, başlatıcı ya da sürüm kaynağı değişikliği. Derleme "özet DEĞİŞTİ" diyerek durur.

1. `build_exe.py` çalıştır; hata verse de exe `dist\` altında oluşur.
2. Exe'yi bu makinede aç. Windows engellerse **yalnızca** `LAUNCHER_EPOCH` değerini değiştir ve yeniden dene. Aynı değerle yeniden derlemek aynı exe'yi verir.
3. `build_installer.py --update-launcher-hash` ile yeni özeti onayla.
4. Başlatıcı veya sürüm kaynağı değiştiyse testteki sabit özetleri güncelle.
5. Bu, tüm kullanıcılar için yeni bir exe demektir; sık yapılmaz.

---

## 3. Denemeler ve Yalıtım

`build_verify.py` denenen uygulamayı `INSTAGRAMKOLEKSIYON_HOME` ile yalıtık çalıştırır: veri ve ayarlar geçici klasöre gider; kayıt defterindeki ayarlar, kayıtlı giriş bilgisi ve gerçek oturum dosyası kullanılmaz, güncelleme denetimi yapılmaz, `.env` değerleri aktarılmaz.

* **Öz sınama:** paketteki tüm QML dosyalarını ve video altyapısını yükler. Klasör penceresi bileşeni silinmiş bir pakette bunu bildirdiği denendi. Gerçek video oynatma ve klasör penceresinin açılması denenmez.
* **Kurulum denemesi:** geçici klasöre sessizce kurar, eski sürüm dosyaları yerleştirip üzerine yeniden kurar (kalırsa deneme başarısız), exe'yi açar, kaldırıcıyı çalıştırır. Gerçek kurulumla aynı `AppId` kullanıldığı için kullanıcının kurulum kaydı ve Başlat menüsü kısayolu yedeklenip her durumda geri yazılır.

---

## 4. Kurulum Sihirbazı (`packaging/InstagramKoleksiyonYoneticisi.iss`)

* `AppId` sabittir.
* `PrivilegesRequired=lowest`: yeni kurulum yönetici izni istemez.
* **Eski 1.0.0 kurulumu** `Program Files` altına yönetici olarak yapılmıştı. Inno Setup önceki kurulum modunu sürdürebilir; bu durumda güncellemeler izin ister. Kullanıcıya özel kuruluma geçmek için önce eski sürüm Ayarlar > Uygulamalar'dan kaldırılmalıdır. Bu geçiş denenmedi.
* Türkçe kurulum, isteğe bağlı masaüstü kısayolu (varsayılan işaretsiz).
* İsteğe bağlı Tesseract OCR ve FFmpeg kurulumu (`winget`). **Sessiz kurulumda (güncelleme ve deneme) çalışmaz.**
* `/SILENT` güncellemesinden sonra uygulama yeniden açılır; `/VERYSILENT` denemede açılmaz.
* Kaldırıcı `%LOCALAPPDATA%` altındaki kullanıcı verisini silmez.
* **Güncellemede kalıntı kalmaz (`[InstallDelete]`):** Inno yalnızca üzerine yazdığı için `{app}\_internal` yeni dosyalardan önce silinir. Silme yalnızca klasörde uygulamanın exe'si varsa yapılır; yabancı klasörün korunduğu gerçek kurulumla denendi. Eski QML önbelleği de silinir (derleme denemesi bu makinedeki önbelleği de siler). Uygulama QML disk önbelleğini kapalı tutar (`QML_DISABLE_DISK_CACHE`).
* **`_internal` içine kullanıcı dosyası yazılmamalıdır:** her güncellemede silinir. Oturum, tercihler, kayıtlı giriş ve inen gönderiler başka yerdedir ve korunur.
* Kurulum silme adımından sonra yarıda kalırsa uygulama açılmaz; kurulum dosyası yeniden çalıştırılmalıdır.
* `LICENSE` (tüm hakları saklı), `THIRD_PARTY_NOTICES.txt` ve `licenses\` (LGPL, GPL metinleri) kurulum klasörüne konur. Bildirim dosyası paket sürümlerini içerir; bağımlılık yükseltmesinde yeniden üretilmelidir. `gpl-3.0.txt`, gnu.org'daki standart metinle aynı özettedir.

---

## 5. SmartScreen ve SAC Notu

Kurulum dosyası imzasızdır. SmartScreen uyarısında "Ek bilgi → Yine de çalıştır" kullanılabilir. SAC engelinde bu seçenek yoktur; birkaç dakika sonra aynı dosya yeniden denenebilir.

---

## 6. İlgili Dokümanlar
* [[surum-yayinlama|Sürüm Yayınlama]]
* [[guncelleme-sistemi|Güncelleme Sistemi]]
* [[mimari|Sistem Mimarisi]]
* [[ocr-ve-medya|OCR ve Medya İşleme Boru Hattı]]
* [[testler|Testler ve Doğrulama]]
* [[bilinen-sinirlar|Bilinen Sınırlar]]
* [[rules|Geliştirme ve Commit Kuralları]]
