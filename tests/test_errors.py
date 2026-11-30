import unittest

from instagrapi import exceptions as ig

from backend.errors import AppError, friendly_message


class FriendlyMessageTests(unittest.TestCase):
    def test_instagram_error_becomes_next_step(self):
        self.assertIn("Birkaç dakika", friendly_message(ig.PleaseWaitFewMinutes("x")))
        self.assertIn("tekrar giriş", friendly_message(ig.LoginRequired("x")))

    def test_own_message_is_kept_and_raw_detail_is_hidden(self):
        self.assertEqual(friendly_message(AppError("Bu koleksiyon silinemez.")),
                         "Bu koleksiyon silinemez.")
        # Kütüphanelerin İngilizce iç metni kullanıcıya gösterilmez.
        self.assertNotIn("lost sys.stdin",
                         friendly_message(RuntimeError("input(): lost sys.stdin")))
        message = friendly_message(KeyError("gizli_alan"))
        self.assertIn("KeyError", message)
        self.assertNotIn("gizli_alan", message)


if __name__ == "__main__":
    unittest.main()
