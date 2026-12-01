"""Toplu işlem sonuçlarını kullanıcıya gösterilecek özete çevirir."""

import requests
from instagrapi import exceptions as ig

from .errors import friendly_message

# Yazma isteği bu hatalarla biterse sunucuda uygulanıp uygulanmadığı bilinemez.
_UNCERTAIN = (requests.ConnectionError, requests.Timeout, ig.ClientConnectionError)
_MAYBE_APPLIED = "Son istek Instagram'da uygulanmış olabilir. Listeyi yenile (F5)."


def job_summary(kind: str, message: str, success: bool = False,
                removed_ids: list | None = None, added: int = 0,
                deleted: bool = False) -> dict:
    """QML'in okuduğu özet; anahtarlar yalnızca burada tanımlanır. Varsayılanlar
    hiçbir şeyi değiştirmeden biten işlemi anlatır."""
    return {"kind": kind, "removedIds": removed_ids or [], "addedCount": added,
            "deleted": deleted, "success": success, "message": message}


def _problem_parts(result, counts):
    """Yarım kalan toplu işlem için ortak açıklama cümleleri."""
    parts = ["İşlem iptal edildi." if result["cancelled"]
             else "İşlem tamamlanamadı."]
    # Liste indirilirken iptal edilirse gönderi sayısı henüz bilinmez.
    if result["total"]:
        parts.append(counts)
    if result["failed"]:
        parts.append(f"{result['failed']} gönderide hata oluştu.")
    return parts


def _error_parts(error):
    """Yazma işlemini yarıda bırakan hatanın açıklaması."""
    if error is None:
        return []
    extra = [_MAYBE_APPLIED] if isinstance(error, _UNCERTAIN) else []
    return [friendly_message(error), *extra]


def download_summary(result: dict) -> dict:
    """Toplu indirme özeti. removedIds boştur: indirme listeyi değiştirmez."""
    counts = f"{result['saved']} gönderi indirildi."
    if result["existing"]:
        counts += f" {result['existing']} gönderi zaten vardı."
    complete = result["saved"] + result["existing"] == result["total"]

    if complete:
        message = counts
    else:
        parts = _problem_parts(result, counts)
        if result["error"] is not None:
            parts.append(friendly_message(result["error"]))
        message = " ".join(parts)

    return job_summary("download", message, complete)


def add_summary(result: dict) -> dict:
    """Koleksiyona ekleme sonucunun özeti. removedIds hep boştur: sayfalar
    hiçbir gönderiyi listeden silmemeli."""
    added, total = len(result["added_ids"]), result["total"]
    counts = f"{added}/{total} gönderi koleksiyona eklendi."
    complete = added == total

    if complete:
        message = counts
    else:
        parts = _problem_parts(result, counts)
        if added:
            parts.append("Eklenenler koleksiyonda kalır.")
        parts += _error_parts(result["error"])
        message = " ".join(parts)

    return job_summary("add", message, complete, added=added)


def removal_summary(kind: str, result: dict) -> dict:
    """Çıkarma/silme sonucunun özeti."""
    removed, total = len(result["removed_ids"]), result["total"]
    counts = f"{removed}/{total} gönderi kaydedilenlerden çıkarıldı."
    deleted = result.get("deleted", False)
    complete = removed == total and (kind != "delete" or deleted)

    if complete:
        message = f"Koleksiyon silindi. {counts}" if kind == "delete" else counts
    else:
        parts = _problem_parts(result, counts)
        if kind == "delete":
            parts.append("Koleksiyon silinmedi.")
        if removed:
            parts.append("Çıkarılan gönderiler geri gelmez.")
        parts += _error_parts(result["error"])
        message = " ".join(parts)

    return job_summary(kind, message, complete,
                       removed_ids=result["removed_ids"], deleted=deleted)
