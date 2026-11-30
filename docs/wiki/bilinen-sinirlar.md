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
* İndirilen dosyalar indirme klasöründe açıkta durur; gizli koleksiyondan inenler de buna dahildir.
* OCR için yakalanan son video karesi `%TEMP%` altında `ig_ocr_frame_*.png` olarak kalır.
* Oturum dosyaları Windows kullanıcısına bağlı şifrelenir (DPAPI). Kopyalanan dosya başka bilgisayarda veya kullanıcıda açılmaz. Aynı Windows kullanıcısıyla çalışan başka bir program ise dosyayı çözebilir.
* **Çoklu hesap:** hesaplar arasında şifre sorulmadan geçilir. Uygulamayı açabilen herkes eklenen tüm hesaplara geçebilir ve gizli koleksiyonlarını açabilir. Açılışta son hesap şifresiz açılır; "Şifreyi hatırla" işaretlenmese de oturum saklanır.
* Aynı hesap hem kullanıcı adıyla hem e-posta ile eklenirse listede iki ayrı hesap görünür.
* `.env` dosyasındaki test parolası düz metindir.

---

## 3. Gerçek Hesapta Doğrulanma Durumu
* **Doğrulanan:** giriş ve koleksiyon listesinin görünmesi.
* **Henüz doğrulanmayan:** koleksiyon silme, gönderi çıkarma, koleksiyona ekleme (zaten kayıtlı bir gönderide davranış dahil), sayfalı yükleme, açılışta kayıtlı oturumla giriş, hesap kaldırma, OCR ve video akışları.
* **Çoklu hesap gerçek hesaplarla denenmedi:** ikinci hesap ekleme, şifresiz geçiş, süresi dolan oturum. Aynı bilgisayardan birden çok hesap kullanmanın Instagram tarafındaki etkisi (doğrulama isteği, kısıtlama) bilinmiyor.
* **İndirme gerçek hesapta denenmedi:** reels dosyalarının sesli ve en yüksek kalitede indiği, süresi dolan adresin davranışı.
* Klasör seçme penceresi gerçek kullanımda ve paketlenmiş `.exe`'de denenmedi.
* Ekran okuyucu denenmedi.
* Kimlik yuvarlama hatası düzeltilmeden önce yapılan çıkarma ve ekleme işlemleri Instagram'a yanlış kimlikle gitti. Bu işlemlerin sonucu Instagram'dan kontrol edilmelidir.
* Toplu yazma işlemleri Instagram hız sınırına takılabilir; işlem art arda 3 hatada durur. Koleksiyona ekleme önce tek gönderiyle denenmelidir.

---

## 4. Dağıtım ve Güncelleme
* Henüz yayın yok. GitHub derlemesinin onaylı exe özetini vermesi ve uygulama içi güncellemenin uçtan uca çalışması doğrulanmadı. CI'ın `test` işi GitHub'da geçti (2026-11-30).
* **CI'ın `audit` işi başarısız (2026-11-30).** `pip-audit` iki pakette 44 kayıt bildirdi:
  * `pillow` 12.3.0: düzeltme 13.0.0'da. Python 3.10 için son sürüm 12.3.0 ve `instagrapi` 3.0.13 `Pillow<13` istiyor; mevcut Python sürümünde yükseltilemez. Pillow metin tanımada (OCR) Instagram görsellerini ve video karelerini açar. Kayıtların bu kullanıma etkisi incelenmedi.
  * `python-dotenv` 1.0.1: düzeltme 1.2.2'de ve Python 3.10 ile uyumlu; henüz yükseltilmedi. Uygulama yalnızca `load_dotenv` çağırır, o da yalnızca kaynaktan çalışırken.
* Derleme makinesinde Akıllı Uygulama Denetimi kapalı; exe'nin SAC açık makinede açılacağı denenmedi.
* Kurulu paketle gerçek hesapta giriş, video oynatma ve klasör penceresi denenmedi.
* Eski yönetici kurulumundan geçiş denenmedi. Yeni sürüm "yalnızca benim için" kurulursa eski kurulum ayrı bir kalıntı olarak durur.
* Güncellemede temizlik geçici klasöre yapılan kurulumla denendi; iki gerçek yayın arasında denenmedi.
* `LICENSE` ve üçüncü taraf lisans bildirimi (Qt/LGPL) yok; yayından önce karar verilmeli.

---

## 5. Planlanan veya Kapsam Dışı Bırakılan
* **İndirme kapsamı dışı:** koleksiyonu tek düğmeyle indirme, koleksiyon alt klasörleri, açıklama veya bilgi dosyası, yalnızca ses, indirme geçmişi, CSV ve koleksiyon yedeği.
* Uygulama zorla kapatılırsa veya veri çok yavaş akarken kapatılırsa indirme klasöründe `.part` dosyası kalabilir. Adı gönderinin dosya adıyla başlar; elle silinebilir.
* **Taşıma:** gönderiyi bir koleksiyondan çıkarıp kaydedilenlerde tutma desteklenmiyor; yalnızca ekleme var.
* **İki adımlı doğrulama:** kod girişi yok.
* Tarih sıralaması paylaşım tarihine göredir; kaydetme tarihi verisi yoktur.

---

## 6. İlgili Dokümanlar
* [[testler|Testler ve Doğrulama]]
* [[backend-servisleri|Backend Servisleri ve Köprü Mimarisi]]
* [[build-ve-dagitim|Derleme, Paketleme ve Kurulum]]
* [[log|Kayıt Defteri]]
