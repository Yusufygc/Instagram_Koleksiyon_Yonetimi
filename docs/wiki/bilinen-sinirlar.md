# Bilinen Sınırlar ve Açık İşler

Son güncelleme: 2026-12-01.

---

## 1. Kütüphane ve Python Sürümü
* Python 3.13.17, PySide6 6.12.0, `instagrapi` 3.2.24, Pillow 13.0.0 (2026-11-30'da 3.10.11 / 6.7.2 / 3.0.13 / 12.3.0'dan yükseltildi).
* Yükseltmenin nedeni CI güvenlik taramasıdır: Pillow 12.3.0'da 42 kayıt vardı; düzeltilmiş sürüm Python 3.11+ istiyordu.
* `instagrapi` 3.2.24 giriş anahtarını kendisi doğru adresten alıyor; geçici `InstagramClient` kaldırıldı. Yeni sürümle **gerçek hesapta giriş henüz denenmedi**.
* PySide6 6.12 ekranları eski sürümle karşılaştırıldı (giriş, koleksiyonlar, gönderiler, önizleme): fark görülmedi.

---

## 2. Gizleme ve Gizlilik
* Koleksiyon gizleme yalnızca **görünüm** gizlemesidir: PIN veya şifreleme yoktur, uygulamayı kullanan herkes göz düğmesiyle açabilir. Instagram tarafında bir şey değişmez.
* Sabitleme ve gizleme listeleri girişte yazılan ada göre saklanır. Aynı hesaba e-posta ile girilirse liste boş görünür ve **gizli koleksiyonlar açıkta kalır**.
* İndirilen dosyalar indirme klasöründe açıkta durur; gizli koleksiyondan inenler de buna dahildir.
* OCR için yakalanan son video karesi uygulama normal kapanınca silinir; zorla kapatmada `%TEMP%` altında `ig_ocr_frame_*.png` kalabilir.
* `uygulama.log` veri klasöründedir. Adres sorguları gizlenir; hesap veya gönderi kimliği ve hata metinleri düz metin durur.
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
* Zaman aşımı, doğrulama isteğinde durma ve hız sınırında durma yalnızca sahte istemci ve yerel sunucuyla denendi.
* OCR gerçek bir Instagram video adresiyle denenmedi; protokol kısıtı yerel HTTPS sunucusuyla doğrulandı.
* Kimlik yuvarlama hatası düzeltilmeden önce yapılan çıkarma ve ekleme işlemleri Instagram'a yanlış kimlikle gitti. Bu işlemlerin sonucu Instagram'dan kontrol edilmelidir.
* Toplu yazma işlemleri Instagram hız sınırına takılabilir; işlem art arda 3 hatada durur. Koleksiyona ekleme önce tek gönderiyle denenmelidir.

---

## 4. Dağıtım ve Güncelleme
* İlk yayın `v1.1.0` (2026-12-01). GitHub derlemesi onaylı exe özetini verdi. Uygulamanın güncelleme denetimi yayını doğru okudu; indirme ve kurulumla güncelleme uçtan uca denenmedi (sonraki yayını gerektirir). Yayınlanan kurulum dosyası indirilip elle denenmedi.
* CI'ın `audit` işi kilit dosyasını tarar ve 2026-12-01'de geçti. Daha önce `pillow` 12.3.0 ve `python-dotenv` 1.0.1 yüzünden başarısızdı (bkz. bölüm 1).
* Derleme makinesinde Akıllı Uygulama Denetimi kapalı; exe'nin SAC açık makinede açılacağı denenmedi.
* Kurulu paketle gerçek hesapta giriş, video oynatma ve klasör penceresi denenmedi.
* Eski yönetici kurulumundan geçiş denenmedi. Yeni sürüm "yalnızca benim için" kurulursa eski kurulum ayrı bir kalıntı olarak durur.
* Güncellemede temizlik geçici klasöre yapılan kurulumla denendi; iki gerçek yayın arasında denenmedi.
* Lisans: tüm hakları saklı; üçüncü taraf bildirimleri eklendi. Hukuki yeterlilik uzmanca doğrulanmadı.

---

## 5. Planlanan veya Kapsam Dışı Bırakılan
* **İndirme kapsamı dışı:** koleksiyonu tek düğmeyle indirme, koleksiyon alt klasörleri, açıklama veya bilgi dosyası, yalnızca ses, indirme geçmişi, CSV ve koleksiyon yedeği.
* Uygulama zorla kapatılırsa veya veri çok yavaş akarken kapatılırsa indirme klasöründe `.part` dosyası kalabilir. Adı gönderinin dosya adıyla başlar; elle silinebilir.
* **Taşıma:** gönderiyi bir koleksiyondan çıkarıp kaydedilenlerde tutma desteklenmiyor; yalnızca ekleme var.
* **İki adımlı doğrulama:** kod girişi yok.
* Tarih sıralaması paylaşım tarihine göredir; kaydetme tarihi verisi yoktur.
* `Backend` ve birkaç büyük yapı ölçüm eşiklerinin üstündedir; gerekçe [[denetim-2026-12-01]] sayfasında.

---

## 6. İlgili Dokümanlar
* [[testler|Testler ve Doğrulama]]
* [[backend-servisleri|Backend Servisleri ve Köprü Mimarisi]]
* [[build-ve-dagitim|Derleme, Paketleme ve Kurulum]]
* [[log|Kayıt Defteri]]
