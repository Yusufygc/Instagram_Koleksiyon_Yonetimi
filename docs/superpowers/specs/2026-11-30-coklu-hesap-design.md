# Tasarım: Çoklu Hesap ve Hesaplar Arası Geçiş

Tarih: 2026-11-30. Durum: onaylandı.

## Amaç
Birden çok Instagram hesabı eklemek ve aralarında tek tıkla geçmek.

## Yaklaşımlar
| Yol | Sonuç |
|---|---|
| **A. Hesap başına şifreli oturum (seçildi)** | Oturum geçerliyse geçişte şifreyle yeniden giriş yapılmaz. |
| B. Yalnızca kayıtlı şifreler | Her geçiş tam giriş; Instagram doğrulama isteyebilir. |
| C. Tüm hesaplar aynı anda bağlı | Daha karmaşık; kalıcılık için yine A gerekir. |

## Davranış
* Koleksiyonlar sayfasının üst çubuğunda hesap menüsü: hesaplar (geçerli olan işaretli), "Hesap ekle", "Bu hesabı kaldır…". "Çıkış yap" düğmesinin yerini alır.
* **Geçiş:** şifre sorulmaz, Instagram oturumu kapatılmaz. Başarısız olursa mevcut hesapta kalınır.
* **Hesap ekle:** giriş ekranı "Vazgeç" düğmesiyle açılır.
* **Kaldır:** yalnızca geçerli hesabın oturumu Instagram'da kapatılır; yerel oturumu ve kayıtlı şifresi silinir. Sabitleme ve gizleme listeleri saklanır.
* **"Şifreyi hatırla":** şifre yalnızca süresi dolan oturumu yenilemek için kullanılır. Oturum bu seçimden bağımsız saklanır.
* **Süresi dolan oturum:** şifre kayıtlıysa otomatik giriş denenir; değilse veya şifre reddedilirse kullanıcı adı dolu giriş ekranı açılır. Ağ hatası süre dolması sayılmaz.
* **Açılış:** son kullanılan hesap açılır; tek deneme yapılır. `.env` bilgisi varsa yalnızca form dolar.
* Giriş ekranında kayıtlı hesaplar listelenir.
* Toplu işlem veya giriş sürerken geçiş yapılmaz; geçiş sürerken toplu işlem başlamaz.
* Eski hesabın geç gelen yanıtı yeni hesapta görünmez. Gizli koleksiyonlar geçişten sonra kapalı başlar.
* **Taşıma:** tek hesaplı sürümün oturumu ve kayıtlı girişi listenin ilk hesabı olur. Sahibi bilinmeyen eski oturum silinir.

## Gizlilik
Uygulamayı açabilen herkes eklenen tüm hesaplara şifresiz geçebilir ve gizli koleksiyonları açabilir. Aynı bilgisayardan birden çok hesap kullanmanın Instagram tarafındaki etkisi doğrulanmadı.

## Kapsam dışı
Aynı anda birden çok hesabı gösterme, hesaplar arası gönderi kopyalama, uygulama kilidi veya PIN, hesap sıralama.
