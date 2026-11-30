# Instagram Koleksiyon Yöneticisi

PySide6 (QML) masaüstü uygulaması. Ayrıntılar wiki'dedir; bu dosya yalnızca giriş kapısıdır.

## Önce oku

Kod yazmadan veya mimari karar vermeden önce `docs/wiki/index.md` okunur ve ilgili sayfalar izlenir. Kurallar (commit biçimi dahil): `docs/wiki/rules.md`.

Kod değişikliği ile wiki güncellemesi aynı iştir: ilgili sayfa ve `docs/wiki/log.md` (en üste) aynı turda güncellenir.

## Komutlar

| Söylenen | Yapılacak |
| :--- | :--- |
| "Bunu ingest et" | Kaynağı incele, wiki sayfası aç veya güncelle, `index.md` ve `log.md`'ye işle. |
| Ayrıntılı proje sorusu | `index.md` üzerinden ilgili sayfaları okuyup yanıtla; kalıcı bilgiyi wiki'ye ekle. |
| "Wiki'yi lint et" | Çelişki, eski bilgi, öksüz sayfa ve kırık bağlantıları raporla; onaydan sonra düzelt. |

## Doğrulama

```powershell
.\venv\Scripts\python.exe -m ruff check .
```

```powershell
.\venv\Scripts\python.exe -m pytest -q
```

Gerçek Instagram hesabı veya gerçek kullanıcı verisi gerektiren denemeler yapılmaz; elle açılış `INSTAGRAMKOLEKSIYON_HOME` ile yalıtık yapılır.
