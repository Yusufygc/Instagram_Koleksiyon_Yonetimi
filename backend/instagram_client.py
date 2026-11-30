from instagrapi import Client
from instagrapi.exceptions import ClientError


class InstagramClient(Client):
    """instagrapi 3.0.13 şifreli giriş anahtarını kaldırılmış qe/sync/
    adresinden ister (404 döner, giriş TypeError ile biter). Düzeltme
    instagrapi 3.2.3'te; o sürüm Python 3.11+ istiyor. Proje bu sürüme
    yükseltilince bu sınıf silinip yerine doğrudan Client kullanılmalı."""

    def password_publickeys(self):
        failure = None
        try:
            self._send_private_request(
                "launcher/sync/",
                {"id": self.uuid, "server_config_retrieval": "1"},
                login=True,
            )
        except ClientError as error:
            # Hata durum koduyla gelen yanıt da anahtarı taşıyabilir.
            failure = error

        headers = self.last_response.headers if self.last_response is not None else {}
        key_id = headers.get("ig-set-password-encryption-key-id")
        key = headers.get("ig-set-password-encryption-pub-key")
        if key_id and key:
            return int(key_id), key
        if failure:
            raise failure
        raise RuntimeError(
            "Instagram giriş anahtarını vermedi. Bir süre sonra tekrar dene."
        )
