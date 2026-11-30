# Testler ve Doğrulama

Testler `unittest` ile yazılmıştır ve sahte istemcilerle çalışır; Instagram'a istek göndermez, gerçek oturum dosyasına ve kayıt defterine yazmaz.

```powershell
.\venv\Scripts\python.exe -m unittest discover tests
```

---

## 1. Test Dosyaları

| Dosya | Kapsam |
| :--- | :--- |
| `test_instagram_service.py` | Silme güvenliği, ekleme hedef denetimi, art arda hata sınırı, sayfalama, iptal, oturum kullanımı |
| `test_instagram_client.py` | Giriş anahtarının doğru adresten alınması ve hata halleri |
| `test_session_store.py` | Oturumun yalnızca sahibine yüklenmesi |
| `test_collection_list_store.py` | Sabitleme ve gizleme listelerinin hesap başına saklanması |
| `test_errors.py` | Kullanıcıya gösterilen hata mesajları |
| `test_qml_bridge.py` | Sonuç teslimi, iptal, tek seferde tek yazma işlemi, özet mesajları |
| `test_qml_pages.py` | Gerçek QML sayfaları: otomatik giriş, sayfalı yükleme, arama, sıralama, seçim, ekleme, sabitleme, gizleme |
| `test_window_placement.py` | Pencerenin ekrana yerleştirilmesi |

`qt_app.py` testlerin paylaştığı uygulama nesnesidir ve varsayılan olarak `offscreen` platformunu kullanır.

---

## 2. Test Yazarken Dikkat Edilecekler
* `Backend` kurulurken sahte `credentials_store` ve `list_store` verilmelidir; aksi halde test gerçek kayıt defterine yazar.
* `SessionStore` testleri geçici klasör kullanır.
* QML sayfa testleri pencere açmadan çalışır; tuş testleri `QTest` ile yapılır.

---

## 3. Uygulamayı Elle Denerken
* "Beni hatırla" ile kayıt varsa ve `.env` yoksa uygulama açılışta gerçek hesaba kendiliğinden bağlanır. Giriş istemeyen bir açılış denemesinde kayıtlı bilginin okunması ve giriş çağrısı devre dışı bırakılmalıdır.
* `offscreen` platformunda ekran görüntüsü alınırken vurgulu (highlighted) Material düğmeler çizilmez. Görsel kontrol `QT_QPA_PLATFORM=windows` ile yapılmalıdır.

---

## 4. İlgili Dokümanlar
* [[bilinen-sinirlar|Bilinen Sınırlar ve Açık İşler]]
* [[backend-servisleri|Backend Servisleri ve Köprü Mimarisi]]
* [[arayuz-katmani|Arayüz ve QML Bileşenleri]]
* [[rules|Geliştirme ve Commit Kuralları]]
