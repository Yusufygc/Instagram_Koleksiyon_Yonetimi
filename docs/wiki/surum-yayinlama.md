# Sürüm Yayınlama

`vX.Y.Z` etiketi itilince GitHub Actions (`.github/workflows/release.yml`) denetim ve testleri koşar, kurulum dosyasını derler ve GitHub Releases'e yükler.

**Etiket itmek, kurulu tüm uygulamalara güncelleme penceresi çıkarır.** Etiket yalnızca sürüm sahibinin açık isteğiyle oluşturulur ve itilir.

---

## 1. Sürüm Numarası

* Biçim `MAJOR.MINOR.PATCH`; etiket `v` önekli. Ön sürümler (`-rc1`) güncelleyici tarafından yok sayılır.
* Tek kaynak `version.py`. README rozetini `tools/release.py` günceller.
* Hata düzeltmesi → PATCH, yeni özellik → MINOR, uyumsuz değişiklik → MAJOR.
* Araç yalnızca `version.py` içindekinden büyük sürüm kabul eder.

---

## 2. Yayın Adımları

Ön koşul: dal `master`, çalışma ağacı temiz, CI yeşil.

```powershell
.\venv\Scripts\python.exe tools\release.py 1.1.0
```

Araç sürümü yükseltir, `chore(release): v1.1.0` commit'i ve etiketi oluşturur. **Hiçbir şey göndermez.**

```powershell
git push origin master
```

```powershell
git push origin v1.1.0
```

`--follow-tags` kullanılmaz: hafif etiketleri göndermez.

```powershell
gh run watch
```

```powershell
gh release view v1.1.0
```

---

## 3. Yayından Sonra

* İş akışı günlüğünde "Kararlı exe özeti onaylananla aynı" satırı görülmeli. `v1.1.0` yayınında aynı çıktı. GitHub'daki derleme farklı özet verirse yayın durur ([[build-ve-dagitim|Exe'yi bilerek değiştirmek]]). Kapı atlanmaz.
* Yayınlanan dosya indirilip gerçek bir makinede denenmeli. GitHub'daki Windows'ta SAC yoktur.
* Uygulama içi güncelleme ancak iki yayından sonra uçtan uca denenebilir.

---

## 4. Hata ve Geri Alma

| Durum | Yapılacak |
| :--- | :--- |
| Etiket ile `version.py` farklı, yayın oluşmadı | Düzeltilip commit edilir; etiket taşınır. |
| Derleme adımı düştü, yayın oluşmadı | Sebep düzeltilir; etiket taşınır. |
| Yayın oluştu ama sürüm hatalı | **Yayınlanmış etiket taşınmaz.** Yeni PATCH çıkarılır. Acilse yayın silinir. |
| Kurulu kullanıcıda güncelleme başlamadı | `%TEMP%\InstagramKoleksiyonYoneticisiUpdate\install.log` |

---

## 5. Güvenlik Taraması

İlk yayın: `v1.1.0` (2026-12-01).

`pip-audit` ayrı bir iş olarak `ci.yml` içindedir ve dağıtılan sürümleri (`requirements-lock.txt`) tarar; yayın ona bağlı değildir. Düzeltmesi olmayan bulgu CI'ı kırmızı bırakabilir. İş akışı gevşetilmez; karar sürüm sahibinindir.

---

## 6. Yayın Kapıları

* Etiketli commit `origin/master` üzerinde değilse yayın ilk adımda durur.
* Eylemler tam commit özetine sabittir; yükseltirken yeni özet `git ls-remote` ile okunur. Inno Setup sürümü `release.yml` içinde sabittir (çalıştırıcıda kurulu Inno varsa o kullanılır).
* Paketler henüz karma ile doğrulanmaz (`--require-hashes` ayrı bir kilit düzeni ister).

---

## 7. İlgili Dokümanlar
* [[build-ve-dagitim|Derleme, Paketleme ve Kurulum]]
* [[guncelleme-sistemi|Güncelleme Sistemi]]
* [[testler|Testler ve Doğrulama]]
