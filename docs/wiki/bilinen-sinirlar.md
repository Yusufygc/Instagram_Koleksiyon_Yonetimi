# Bilinen Sınırlar ve Açık İşler

Son güncelleme: 2026-11-30.

---

## 1. Kütüphane ve Python Sürümü
* `instagrapi` 3.0.13 şifreli giriş anahtarını kaldırılmış bir adresten ister. `backend/instagram_client.py` içindeki `InstagramClient` bunu geçici olarak düzeltir.
* Resmi düzeltme `instagrapi` 3.2.3'tedir. 3.2.0 ve sonrası Python 3.11+ ve Pillow 13+ ister; Python 3.10 için son sürüm 3.1.0'dır ve hatayı içerir.
* Sabitlenen PySide6 6.7.2 Python 3.13 ve üstünü desteklemez.
* **Yükseltme ertelendi.** Giriş yeniden bozulursa veya `.exe` dağıtılacaksa yapılmalıdır. Yükseltmede `InstagramClient` ve testi silinir. Pillow güvenlik düzeltmelerinin bu uygulamaya etkisi incelenmedi.
* Python 3.10'un güvenlik desteği Ekim 2026'da sona erecek şekilde planlanmıştı.

---

## 2. Gizleme ve Gizlilik
* Koleksiyon gizleme yalnızca **görünüm** gizlemesidir: PIN veya şifreleme yoktur, uygulamayı kullanan herkes göz düğmesiyle açabilir. Instagram tarafında bir şey değişmez.
* Sabitleme ve gizleme listeleri girişte yazılan ada göre saklanır. Aynı hesaba e-posta ile girilirse liste boş görünür ve **gizli koleksiyonlar açıkta kalır**.
* OCR için yakalanan son video karesi `%TEMP%` altında `ig_ocr_frame_*.png` olarak kalır.
* `session.json` oturum bilgisini şifrelenmeden tutar.

---

## 3. Gerçek Hesapta Doğrulanma Durumu
* **Doğrulanan:** giriş ve koleksiyon listesinin görünmesi.
* **Henüz doğrulanmayan:** koleksiyon silme, gönderi çıkarma, koleksiyona ekleme (zaten kayıtlı bir gönderide davranış dahil), sayfalı yükleme, otomatik giriş, çıkış, OCR ve video akışları.
* Ekran okuyucu ve paketlenmiş `.exe` denenmedi.
* Toplu yazma işlemleri Instagram hız sınırına takılabilir; işlem art arda 3 hatada durur. Koleksiyona ekleme önce tek gönderiyle denenmelidir.

---

## 4. Planlanan veya Kapsam Dışı Bırakılan
* **İndirme (sonraki aşama):** önizlemede tek gönderi ve seçim modunda toplu indirme. Listedeki dosya adresleri kullanılacak. Klasör seçimi, ilerleme, iptal ve inmiş dosyayı atlama henüz tasarlanmadı. CSV ve koleksiyon yedeği istenmedi.
* **Taşıma:** gönderiyi bir koleksiyondan çıkarıp kaydedilenlerde tutma desteklenmiyor; yalnızca ekleme var.
* **İki adımlı doğrulama:** kod girişi yok.
* Tarih sıralaması paylaşım tarihine göredir; kaydetme tarihi verisi yoktur.

---

## 5. Kod Kuralı Borcu
`session_store.py` ve `credentials_store.py` içinde, [[rules|kuralların]] yasakladığı sessiz `except ... pass` blokları daha önceden beri duruyor.

---

## 6. İlgili Dokümanlar
* [[testler|Testler ve Doğrulama]]
* [[backend-servisleri|Backend Servisleri ve Köprü Mimarisi]]
* [[build-ve-dagitim|Derleme, Paketleme ve Kurulum]]
* [[log|Kayıt Defteri]]
