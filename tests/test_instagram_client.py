import unittest
from types import SimpleNamespace

from instagrapi import exceptions as ig

from backend.instagram_client import InstagramClient

KEY_HEADERS = {"ig-set-password-encryption-key-id": "41",
               "ig-set-password-encryption-pub-key": "anahtar"}


def make_client(headers=None, error=None):
    """Ağ kapalı: yalnızca özel API isteği taklit edilir."""
    client = InstagramClient()
    client.sent = []

    def send(endpoint, data=None, **kwargs):
        client.sent.append(endpoint)
        if headers is not None:
            client.last_response = SimpleNamespace(headers=headers)
        if error:
            raise error

    def public_get(*args, **kwargs):
        raise AssertionError("kaldırılan qe/sync adresi çağrıldı")

    client._send_private_request = send
    client.public.get = public_get
    return client


class PasswordKeyTests(unittest.TestCase):
    def test_key_comes_from_launcher_sync(self):
        client = make_client(KEY_HEADERS)
        self.assertEqual(client.password_publickeys(), (41, "anahtar"))
        self.assertEqual(client.sent, ["launcher/sync/"])

    def test_error_status_with_key_headers_is_still_usable(self):
        client = make_client(KEY_HEADERS, error=ig.ClientBadRequestError("400"))
        self.assertEqual(client.password_publickeys(), (41, "anahtar"))

    def test_missing_key_explains_itself(self):
        with self.assertRaisesRegex(RuntimeError, "giriş anahtarını vermedi"):
            make_client({}).password_publickeys()

    def test_request_error_keeps_its_type(self):
        # friendly_message bağlantı ve hız sınırı hatalarını türünden tanır
        with self.assertRaises(ig.ClientConnectionError):
            make_client(error=ig.ClientConnectionError("ağ yok")).password_publickeys()


if __name__ == "__main__":
    unittest.main()
