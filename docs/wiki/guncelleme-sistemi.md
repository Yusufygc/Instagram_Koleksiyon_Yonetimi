# Uygulama İçi Güncelleme

Katmanlar: `qml/dialogs/UpdateDialog.qml` → `backend/update_bridge.py` → `backend/update_service.py` (Qt'siz, ağ sahte `opener` ile test edilir).

---

## 1. Akış

1. **Denetim:** kurulu uygulamada pencere açıldıktan 3 sn sonra `releases/latest` adresine tek istek gider; kimlik bilgisi gönderilmez. Ağ yoksa sessiz geçer. Koleksiyonlar sayfasındaki güncelleme düğmesi her sonucu gösterir. Kaynak koddan çalışırken açılış denetimi yapılmaz.
2. **Karşılaştırma:** sürümler sayı olarak karşılaştırılır; taslak ve ön sürüm yok sayılır. Hiç yayın yoksa "güncelsiniz" denir.
3. **İndirme:** kullanıcı "Güncelle" deyince, ilerleme çubuğuyla. Klasör `%TEMP%\InstagramKoleksiyonYoneticisiUpdate`.
4. **Kurulum:** `/SILENT /SUPPRESSMSGBOXES /CLOSEAPPLICATIONS /LOG=...` ile kabuksuz bağımsız süreç; uygulama kapanır ve kurulumdan sonra yeniden açılır.
5. **Temizlik:** kurulu uygulama açılışta (denetim kapalı olsa da) bu klasördeki yüklü ve daha eski kurulum dosyalarını ve yarım indirmeleri siler. Daha yeni dosya elle kurulmayı bekliyor olabileceği için kalır; `install.log` da kalır. Kurulum henüz kapanmadıysa dosya sonraki açılışta silinir. Program klasörünün temizliği için [[build-ve-dagitim|kurulum sihirbazı]].

Kapatma: penceredeki "Açılışta güncellemeleri denetle" kutusu veya `INSTAGRAMKOLEKSIYON_NO_UPDATE_CHECK=1`. Tercihler veri klasöründeki `updates.json` dosyasındadır; geçici dosya üzerinden yazılır, yazma hatası yalnızca günlüğe gider.

İndirme ilerlemesi `changed` yerine `progressChanged` ile ve yalnızca tam yüzde değişince bildirilir; `changed` tercih dosyasını da yeniden okutur.

---

## 2. Güvenlik Kuralları (kaldırılmaz)

* İndirme adresi yalnızca bu deponun `releases/download/` yolu olabilir; `..` içeren adres reddedilir.
* Yönlendirme yalnızca `github.com` ve `*.githubusercontent.com` adreslerine kabul edilir.
* Dosya adı sıkı desene uymalıdır; başka dosya indirilmez ve başlatılmaz.
* Boyut en çok 400 MB ve yayındaki boyutla birebir aynı olmalıdır.
* **SHA-256 zorunludur** (GitHub `digest` alanı, yoksa `.sha256` dosyası). `digest` yalnızca tam `sha256:<64 onaltılık>` biçimindeyse kullanılır. Özet yoksa güncelleme reddedilir; uyuşmazsa dosya silinir.
* İndirme hangi hatayla biterse bitsin `.part` dosyası silinir (silinemeyeni sonraki açılış temizler). Yarıda kopan yanıt, dolu disk, klasör ve kilitli hedef hataları `UpdateError` olur. Doğrulanan dosya eskisinin üzerine tek adımda yazılır; yazılamazsa eskisi kalır.
* "Sürüm sayfası" adresi yanıttan alınmaz, uygulamada oluşturulur. Sürüm notları düz metin gösterilir.

**Sınır:** dosya da özet de GitHub'dan gelir. GitHub hesabı ele geçirilirse sahte dosya ve sahte özet yayınlanabilir; imza olmadığı için fark edilemez.

---

## 3. Windows Engellerse

`WinError 4551` veya `1260` gelirse önce Gezgin'in açma yolu denenir. O da engellenirse 15 sn arayla en çok 40 kez yeniden denenir ("Beklemeyi bırak" düğmesi). Süre dolunca dosya Gezgin'de seçili gösterilir ve "Sürüm sayfası" düğmesi çıkar.

---

## 4. Sınırlar

* **Gerçek bir yayınla uçtan uca denenmedi.** `v1.1.0` yayınında yalnızca denetim adımı denendi (yayın, dosya adı, boyut ve özet doğru okundu); indirme ve kurulum sonraki yayını gerektirir.
* İndirme için iptal düğmesi yok; uygulama kapatılırsa indirme iptal edilir ve yarım dosya silinir.
* Süren bir denetim varken uygulama kapatılırsa ağ zaman aşımı (15 sn) kadar bekleyebilir.
* Güncelleme sırasında süren toplu bir işlem için ayrıca uyarı verilmez.

---

## 5. İlgili Dokümanlar
* [[build-ve-dagitim|Derleme, Paketleme ve Kurulum]]
* [[surum-yayinlama|Sürüm Yayınlama]]
* [[backend-servisleri|Backend Servisleri ve Köprü Mimarisi]]
