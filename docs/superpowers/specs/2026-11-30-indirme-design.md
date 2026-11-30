# Tasarım: Gönderi İndirme

Tarih: 2026-11-30. Durum: onaylandı.

## Amaç
Beğenilen reels, video ve fotoğrafları bilgisayara indirip yerelde kullanmak. Arşivleme amacı yok. Asıl kullanım tek gönderiyi hızlıca indirmek; toplu indirme ek seçenek.

**Kapsam dışı:** koleksiyonu tek düğmeyle indirme, koleksiyon alt klasörleri, açıklama veya bilgi dosyası, tarihli dosya adı, yalnızca sesi indirme, indirme geçmişi.

**Başarısızlık sayılacak durumlar:** tek indirmenin soru sorması veya pencereyi kilitlemesi; klasörde yarım dosya kalması.

## Yaklaşımlar (hedef klasör)
| Yol | Artı | Eksi |
|---|---|---|
| **A. Sabit klasör (seçildi)** | Tek tık | Yer baştan seçilmez |
| B. İlk seferde sor | Yeri kullanıcı belirler | İlk kullanımda ek adım |
| C. Her seferinde sor | Tam kontrol | Her indirme yavaşlar |

## Davranış

### Klasör
* Varsayılan: Windows İndirilenler klasörü içinde `Instagram`. Yoksa oluşturulur.
* Gönderiler sayfasının araç çubuğundaki indirme klasörü düğmesi iki seçenek sunar: "Klasörü aç", "Klasörü değiştir". Seçim `QSettings`'te saklanır.

### Tek indirme (asıl akış)
* Önizlemenin alt bölümünde ana düğme "İndir" olur; "Instagram'da Aç" ikinci sıraya iner.
* İndirme arka planda yürür. Düğme "İndiriliyor…" olur ve aynı gönderi ikinci kez başlatılamaz.
* Sonuç: "İndirildi" veya "Zaten indirilmiş", yanında "Klasörü aç". Hata aynı yerde gösterilir.
* Önizlemeyi kapatmak indirmeyi durdurmaz. Başka gönderiye geçilirse eski sonuç orada görünmez.
* Liste yüklenirken de indirilebilir.

### Toplu indirme
* Seçim çubuğuna "İndir" eklenir. Seçili gönderiler sırayla iner.
* Mevcut ilerleme penceresi ve iptal kullanılır. Çıkarma, silme ve ekleme ile aynı anda çalışmaz.
* Art arda 3 gönderi başarısız olursa durur. Özet: inen, zaten var olan, hatalı sayısı.
* İndirme listeden gönderi silmez.

### Dosyalar
* Ad: `hesap_kimlik.mp4` veya `.jpg`. Çoklu gönderide tüm sayfalar `_1`, `_2` ekiyle iner.
* Uzantı dosya adresinden alınır; yalnızca bilinen görsel ve video uzantıları kabul edilir, değilse `.mp4` veya `.jpg`.
* Hesap adından dosya adında geçersiz karakterler temizlenir.
* Aynı adlı dosya varsa yeniden indirilmez ve üzerine yazılmaz.
* İndirme önce `.part` dosyasına yapılır, tamamlanınca adı değiştirilir. Hata veya iptalde `.part` silinir. Eksik gelen dosya başarılı sayılmaz.
* Çoklu gönderide bir sayfa başarısız olursa inenler kalır; yeniden denemede atlanır.

### Hatalar
* Yalnızca `https` adresleri indirilir. Yanıt görsel veya video değilse hata sayılır.
* Adres reddedilirse: "Bağlantının süresi dolmuş olabilir. Listeyi yenile (F5)."
* Klasöre yazılamazsa: "Klasöre yazılamadı. İndirme klasörünü değiştir."

## Kısıtlar
* Dosya adresleri listeyle gelir; gönderi başına ek Instagram API isteği yapılmaz.
* Yeni bağımlılık yok (`requests` kurulu).
* İndirme mantığı Qt'den bağımsız ayrı bir serviste durur (`backend/download_service.py`).
* Her işlem görsel geri bildirim verir; renkler `Theme` belirteçlerinden gelir.
* Gizli koleksiyondan inen dosyalar bilgisayarda açıkta durur; uygulamadaki gizleme onları kapsamaz.

## Riskler ve doğrulanmayanlar
* Reels dosyalarının sesli ve en yüksek kalitede indiği gerçek hesapta denenmedi.
* Seçim çubuğu 640 piksel genişlikte zaten dolu; yeni düğmenin sığdığı ekran görüntüsüyle kontrol edilmeli.
* Klasör seçme penceresinin paketlenmiş `.exe`'de çalıştığı denenmedi.

## Uygulayana bırakılanlar
Sınıf ve sinyal adları, düğme ikonları ve test düzeni.
