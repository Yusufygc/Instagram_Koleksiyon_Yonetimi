"""Teknik hataları, sonraki adımı söyleyen kullanıcı mesajlarına çevirir."""
import requests
from instagrapi import exceptions as ig

_MESSAGES = (
    (ig.ChallengeRequired,
     "Instagram doğrulama istiyor. Telefon uygulamasından veya tarayıcıdan "
     "girişi onayla, sonra tekrar dene."),
    (ig.TwoFactorRequired,
     "Bu hesapta iki adımlı doğrulama açık. Uygulama doğrulama kodu ile girişi "
     "henüz desteklemiyor."),
    (ig.BadPassword,
     "Instagram girişi reddetti. Kullanıcı adını ve şifreni kontrol et."),
    ((ig.PleaseWaitFewMinutes, ig.RateLimitError, ig.ClientThrottledError,
      ig.FeedbackRequired),
     "Instagram istekleri geçici olarak sınırladı. Birkaç dakika bekleyip "
     "tekrar dene."),
    (ig.LoginRequired,
     "Oturumun sona ermiş. Hesap menüsünden \"Hesap ekle\" ile bu hesaba "
     "tekrar giriş yap."),
    ((ig.ClientConnectionError, requests.ConnectionError, requests.Timeout),
     "Bağlantı kurulamadı. İnternet bağlantını kontrol edip tekrar dene."),
)


def friendly_message(exc):
    for types, message in _MESSAGES:
        if isinstance(exc, types):
            return message
    # Uygulamanın kendi ürettiği hatalar zaten Türkçedir.
    if type(exc) in (RuntimeError, ValueError) and str(exc):
        return str(exc)
    return f"Beklenmeyen bir hata oluştu. Tekrar dene. (Ayrıntı: {type(exc).__name__})"
