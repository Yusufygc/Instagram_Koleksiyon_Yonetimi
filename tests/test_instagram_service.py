import threading
import time
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest import mock

import requests
from instagrapi import exceptions as ig
from instagrapi.extractors import extract_media_v1

from backend.errors import AppError
from backend.instagram_service import InstagramService, SessionExpired, _new_client
from backend.qml_bridge import removal_summary


class FakeClient:
    page_size = 2

    def __init__(self, media_count=5, failing=(), page_delay=0.0):
        self.media_count = media_count
        self.page_delay = page_delay
        self.fetched_pages = 0
        self.failing = set(failing)
        self.unsaved = []
        self.saved = []
        self.requests = []
        self.pages = []

    def collection_medias_v1_chunk(self, pk, max_id=""):
        time.sleep(self.page_delay)
        self.fetched_pages += 1
        start = int(max_id or 0)
        end = min(start + self.page_size, self.media_count)
        items = [SimpleNamespace(
            pk=str(i), caption_text="", image_versions2=None, thumbnail_url=None,
            media_type=1, code="c", video_url=None, resources=[],
            user=SimpleNamespace(username=f"hesap{i}"),
            taken_at=datetime(2026, 1, 1 + i % 28, tzinfo=timezone.utc))
            for i in range(start, end)]
        return items, str(end) if end < self.media_count else ""

    def media_unsave(self, pk, collection_pk=None):
        if pk in self.failing:
            return False
        self.unsaved.append((pk, collection_pk))
        return True

    def media_save(self, pk, collection_pk=None):
        if pk in self.failing:
            return False
        self.saved.append((pk, collection_pk))
        return True

    def with_default_data(self, data):
        return data

    def private_request(self, endpoint, data=None, params=None):
        self.requests.append(endpoint)
        return self.pages.pop(0) if self.pages else {"status": "ok"}


def make_service(client, types=None):
    service = InstagramService(session_store=object())
    service._client = client
    service._write_gap = 0
    service._collection_types = types if types is not None else {"10": "MEDIA"}
    return service


# Gerçek gönderi kimlikleri 19 basamaklıdır ve instagrapi bunları sayı olarak verir.
BIG_PK = 4040646977165317123


class BigIdClient(FakeClient):
    """Gönderiyi instagrapi'nin kendi ayrıştırıcısıyla üretir."""

    def collection_medias_v1_chunk(self, pk, max_id=""):
        return [extract_media_v1({
            "pk": BIG_PK, "id": f"{BIG_PK}_5", "code": "abc", "media_type": 2,
            "taken_at": 1700000000, "like_count": 0,
            "user": {"pk": 5, "username": "ayse"},
            "image_versions2": {"candidates": [
                {"url": "https://cdn.test/k.jpg", "width": 1, "height": 1}]},
            "video_versions": [
                {"url": "https://cdn.test/a.mp4", "width": 1, "height": 1,
                 "type": 101}],
        })], ""


class MediaIdTests(unittest.TestCase):
    def test_media_ids_leave_the_service_as_exact_text(self):
        service = make_service(BigIdClient())
        self.assertEqual([m["id"] for m in service.medias("10")], [str(BIG_PK)])

    def test_ids_removed_by_collection_delete_are_exact_text(self):
        result = make_service(BigIdClient()).delete_collection("10")
        self.assertEqual(result["removed_ids"], [str(BIG_PK)])


class DeleteCollectionTests(unittest.TestCase):
    def test_auto_collection_is_rejected_before_any_removal(self):
        client = FakeClient()
        service = make_service(
            client, {"ALL_MEDIA_AUTO_COLLECTION": "ALL_MEDIA_AUTO_COLLECTION"})
        for pk in ("ALL_MEDIA_AUTO_COLLECTION", "999"):
            with self.assertRaises(AppError):
                service.delete_collection(pk)
        self.assertEqual(client.unsaved, [])
        self.assertEqual(client.requests, [])

    def test_success_removes_all_then_deletes(self):
        client = FakeClient()
        result = make_service(client).delete_collection("10")
        self.assertTrue(result["deleted"])
        self.assertEqual(len(client.unsaved), 5)
        self.assertEqual(client.requests, ["collections/10/delete/"])
        self.assertTrue(removal_summary("delete", result)["success"])

    def test_partial_failure_keeps_collection(self):
        client = FakeClient(failing={"2"})
        result = make_service(client).delete_collection("10")
        self.assertFalse(result["deleted"])
        self.assertEqual(result["failed"], 1)
        self.assertEqual(client.requests, [])
        summary = removal_summary("delete", result)
        self.assertFalse(summary["success"])
        self.assertIn("Koleksiyon silinmedi", summary["message"])

    def test_cancel_keeps_collection(self):
        client = FakeClient()
        result = make_service(client).delete_collection(
            "10", should_cancel=lambda: len(client.unsaved) >= 2)
        self.assertTrue(result["cancelled"])
        self.assertEqual(result["removed_ids"], ["0", "1"])
        self.assertEqual(client.requests, [])

    def test_cancel_on_empty_collection_keeps_it(self):
        client = FakeClient(media_count=0)
        result = make_service(client).delete_collection(
            "10", should_cancel=lambda: True)
        self.assertFalse(result["deleted"])
        self.assertEqual(client.requests, [])


class RemoveMediasTests(unittest.TestCase):
    def test_stops_after_three_consecutive_failures(self):
        client = FakeClient(failing={"1", "2", "3"})
        progress = []
        result = make_service(client).remove_medias(
            ["0", "1", "2", "3", "4"], "10",
            on_progress=lambda done, total: progress.append(done))
        self.assertEqual(result["failed"], 3)
        self.assertEqual(result["removed_ids"], ["0"])
        self.assertEqual(progress, [1, 2, 3, 4])

    def test_non_numeric_collection_id_is_not_sent(self):
        client = FakeClient()
        make_service(client).remove_medias(["0"], "ALL_MEDIA_AUTO_COLLECTION")
        self.assertEqual(client.unsaved, [("0", None)])


class AddMediasTests(unittest.TestCase):
    def test_adds_to_target_without_removing_anything(self):
        client = FakeClient()
        result = make_service(client).add_medias(["0", "1"], "10")
        self.assertEqual(client.saved, [("0", 10), ("1", 10)])
        self.assertEqual(client.unsaved, [])
        self.assertEqual(result["added_ids"], ["0", "1"])
        self.assertNotIn("removed_ids", result)

    def test_only_user_collections_accept_posts(self):
        client = FakeClient()
        service = make_service(
            client, {"ALL_MEDIA_AUTO_COLLECTION": "ALL_MEDIA_AUTO_COLLECTION"})
        for pk in ("ALL_MEDIA_AUTO_COLLECTION", "999", ""):
            with self.assertRaises(AppError):
                service.add_medias(["0"], pk)
        self.assertEqual(client.saved, [])

    def test_stops_after_three_consecutive_failures(self):
        client = FakeClient(failing={"1", "2", "3"})
        with self.assertLogs("backend.instagram_service", "WARNING"):
            result = make_service(client).add_medias(
                ["0", "1", "2", "3", "4"], "10")
        self.assertEqual((result["added_ids"], result["failed"]), (["0"], 3))

    def test_cancel_stops_adding(self):
        client = FakeClient()
        result = make_service(client).add_medias(
            ["0", "1", "2"], "10", should_cancel=lambda: len(client.saved) >= 1)
        self.assertTrue(result["cancelled"])
        self.assertEqual(result["added_ids"], ["0"])


class CollectionsTests(unittest.TestCase):
    def test_paginates_and_parses_covers(self):
        cover = {"image_versions2": {"candidates": [
            {"width": 10, "height": 10, "url": "small"},
            {"width": 90, "height": 90, "url": "big"}]}}
        client = FakeClient()
        client.pages = [
            {"items": [{"collection_id": 1, "collection_name": "A",
                        "collection_type": "MEDIA", "collection_media_count": 2,
                        "cover_media": cover}],
             "more_available": True, "next_max_id": "x"},
            {"items": [{"collection_id": "2", "collection_name": "B",
                        "collection_type": "MEDIA",
                        "cover_media_list": [cover]},
                       {"collection_id": "ALL",
                        "collection_type": "ALL_MEDIA_AUTO_COLLECTION"}],
             "more_available": False},
        ]
        items = make_service(client).collections()
        self.assertEqual([c["id"] for c in items], ["1", "2", "ALL"])
        self.assertEqual([c["cover"] for c in items], ["big", "big", ""])
        self.assertEqual(items[2]["count"], 0)

    def test_product_collection_is_not_requested_or_listed(self):
        # Sayısal olmayan kimlikte instagrapi tüm kaydedilenleri döndürür.
        client = FakeClient()
        seen = []

        def private_request(endpoint, data=None, params=None):
            seen.append(params["collection_types"])
            return {"items": [
                {"collection_id": "SHOP", "collection_type": "PRODUCT_AUTO_COLLECTION"},
                {"collection_id": "1", "collection_type": "MEDIA"}]}

        client.private_request = private_request
        items = make_service(client).collections()
        self.assertNotIn("PRODUCT", seen[0])
        self.assertEqual([c["id"] for c in items], ["1"])


class PagedFetchTests(unittest.TestCase):
    def test_medias_returns_every_page(self):
        medias = make_service(FakeClient(media_count=5)).medias("10")
        self.assertEqual([m["id"] for m in medias], ["0", "1", "2", "3", "4"])

    def test_each_page_is_reported_in_order(self):
        pages = []
        result = make_service(FakeClient(media_count=5)).medias(
            "10", on_page=lambda page: pages.append([m["id"] for m in page]))
        self.assertEqual(pages, [["0", "1"], ["2", "3"], ["4"]])
        self.assertEqual([m["id"] for m in result], ["0", "1", "2", "3", "4"])

    def test_media_carries_account_and_post_time(self):
        first = make_service(FakeClient(media_count=1)).medias("10")[0]
        self.assertEqual(first["username"], "hesap0")
        self.assertEqual(first["takenAt"],
                         datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp())

    def test_empty_collection_reports_no_page(self):
        pages = []
        make_service(FakeClient(media_count=0)).medias("10", on_page=pages.append)
        self.assertEqual(pages, [])

    def test_cancelled_load_stops_requesting_pages(self):
        client = FakeClient(media_count=20)
        result = make_service(client).medias(
            "10", should_cancel=lambda: client.fetched_pages >= 2)
        self.assertIsNone(result)
        self.assertEqual(client.fetched_pages, 2)

    def test_other_calls_run_between_pages(self):
        client = FakeClient(media_count=40, page_delay=0.05)  # 20 sayfa, ~1 sn
        service = make_service(client)
        loader = threading.Thread(target=service.medias, args=("10",))
        loader.start()
        time.sleep(0.12)
        started = time.time()
        service.cover_for("77")
        waited = time.time() - started
        loader.join()
        self.assertLess(waited, 0.4)

    def test_cancel_while_listing_removes_nothing(self):
        client = FakeClient(media_count=20)
        result = make_service(client).delete_collection(
            "10", should_cancel=lambda: client.fetched_pages >= 2)
        self.assertTrue(result["cancelled"])
        self.assertFalse(result["deleted"])
        self.assertEqual(client.fetched_pages, 2)
        self.assertEqual((client.unsaved, client.requests), ([], []))
        message = removal_summary("delete", result)["message"]
        self.assertNotIn("0/0", message)
        self.assertIn("Koleksiyon silinmedi", message)


class SessionUseTests(unittest.TestCase):
    def test_login_passes_username_to_session_store(self):
        store = mock.Mock()
        with mock.patch("backend.instagram_service.Client") as client_class:
            InstagramService(session_store=store).login("ayse", "gizli")
        client = client_class.return_value
        store.apply_to.assert_called_once_with(client, "ayse")
        store.save_from.assert_called_once_with(client, "ayse")

    def test_logout_does_not_share_the_client_with_a_running_request(self):
        service = InstagramService(session_store=mock.Mock())
        client = service._client = mock.Mock()
        service._account = "ayse"
        held = []
        client.logout.side_effect = lambda: held.append(service._lock.locked())
        service.logout()
        self.assertEqual(held, [True])
        self.assertIsNone(service._client)

    def test_logout_clears_session_even_if_server_call_fails(self):
        store = mock.Mock()
        service = InstagramService(session_store=store)
        service._client = mock.Mock()
        service._account = "ayse"
        service._client.logout.side_effect = RuntimeError("ağ yok")
        with self.assertLogs("backend.instagram_service", "WARNING"):
            service.logout()
        store.clear.assert_called_once_with("ayse")


class AccountSwitchTests(unittest.TestCase):
    """Şifresiz geçiş kayıtlı oturumla yapılır; başarısızlık mevcut hesabı
    bozmaz."""

    def setUp(self):
        self.store = mock.Mock()
        self.store.apply_to.return_value = True
        self.service = InstagramService(session_store=self.store)
        self.old = mock.Mock(name="eski")
        self.service._client = self.old
        self.service._account = "ayse"
        patcher = mock.patch("backend.instagram_service.Client")
        self.client = patcher.start().return_value
        self.client.user_id = 5
        self.addCleanup(patcher.stop)

    def assert_still_on_old_account(self):
        self.assertIs(self.service._client, self.old)
        self.assertEqual(self.service._account, "ayse")
        self.store.save_from.assert_not_called()

    def test_resume_checks_the_session_and_sends_no_password(self):
        self.service.resume("mehmet")
        self.client.account_info.assert_called_once_with()
        self.client.login.assert_not_called()
        self.old.logout.assert_not_called()
        self.assertIs(self.service._client, self.client)
        self.assertEqual(self.service._account, "mehmet")
        self.store.save_from.assert_called_once_with(self.client, "mehmet")

    def test_missing_session_is_expired(self):
        self.store.apply_to.return_value = False
        with self.assertRaises(SessionExpired):
            self.service.resume("mehmet")
        self.client.account_info.assert_not_called()
        self.assert_still_on_old_account()

    def test_rejected_session_is_expired(self):
        self.client.account_info.side_effect = ig.LoginRequired()
        with self.assertRaises(SessionExpired):
            self.service.resume("mehmet")
        self.assert_still_on_old_account()

    def test_network_error_is_not_reported_as_expired(self):
        self.client.account_info.side_effect = ig.ClientConnectionError("ağ yok")
        with self.assertRaises(ig.ClientConnectionError):
            self.service.resume("mehmet")
        self.assert_still_on_old_account()

    def test_failed_login_keeps_the_current_account(self):
        self.client.login.side_effect = ig.BadPassword("x")
        with self.assertRaises(ig.BadPassword):
            self.service.login("mehmet", "yanlis")
        self.assert_still_on_old_account()

    def test_switch_forgets_the_old_collection_types(self):
        self.service._collection_types = {"10": "MEDIA"}
        self.service.resume("mehmet")
        self.assertFalse(self.service._is_user_collection("10"))

    def test_listing_started_before_a_switch_stays_on_its_account(self):
        pages = [{"items": [{"collection_id": 10, "collection_type": "MEDIA"}],
                  "more_available": True, "next_max_id": "2"},
                 {"items": [{"collection_id": 11, "collection_type": "MEDIA"}]}]

        def request(*args, **kwargs):
            page = pages.pop(0)
            if pages:  # ilk sayfa gelirken hesap değişir
                threading.Thread(target=self.service.resume,
                                 args=("mehmet",)).start()
                time.sleep(0.1)
            return page

        self.old.private_request.side_effect = request
        items = self.service.collections()
        self.assertEqual([c["id"] for c in items], ["10", "11"])
        self.client.private_request.assert_not_called()
        self.assertEqual(self.service._collection_types, {})


class ClientSetupTests(unittest.TestCase):
    def test_api_requests_carry_a_timeout_even_after_loading_a_session(self):
        client = _new_client()
        client.set_settings(client.get_settings())
        with mock.patch.object(client.private, "send") as send:
            client.private.get("https://i.instagram.com/api/v1/x/")
        self.assertEqual(send.call_args.kwargs["timeout"], (10, 25))

    def test_challenge_is_raised_instead_of_asked_on_the_console(self):
        self.assertFalse(_new_client().with_challenge_flow)


class RateLimitTests(unittest.TestCase):
    def test_rate_limit_stops_the_job_at_the_first_error(self):
        for error in (ig.PleaseWaitFewMinutes("x"), ig.FeedbackRequired("x"),
                      ig.ChallengeRequired("x"), ig.LoginRequired("x")):
            with self.subTest(error=type(error).__name__):
                client = mock.Mock()
                client.media_unsave.side_effect = error
                with self.assertLogs("backend.instagram_service", "WARNING"):
                    result = make_service(client).remove_medias(["0", "1", "2"])
                self.assertEqual(client.media_unsave.call_count, 1)
                self.assertIs(result["error"], error)

    def test_writes_are_spaced_but_nothing_waits_after_the_last(self):
        service = make_service(FakeClient())
        service._write_gap = 2.0
        with mock.patch("backend.instagram_service.time.sleep") as sleep:
            service.remove_medias(["0", "1", "2"])
        self.assertEqual(sleep.call_count, 2)
        self.assertTrue(all(0 <= call.args[0] <= 2.0 for call in sleep.call_args_list))


class CoverCacheTests(unittest.TestCase):
    def test_switch_during_a_cover_request_leaves_nothing_behind(self):
        class GapLock:
            """Kapak işi kilidi bırakır bırakmaz hesap geçişi araya girer."""

            def __init__(self, hook):
                self.real, self.hook = threading.Lock(), hook

            def __enter__(self):
                self.real.acquire()

            def __exit__(self, *exc):
                self.real.release()
                hook, self.hook = self.hook, None
                if hook:
                    hook()

        old, new = mock.Mock(), mock.Mock()
        old.collection_medias_v1_chunk.return_value = (["eski"], "")
        new.collection_medias_v1_chunk.return_value = (["yeni"], "")
        service = InstagramService(session_store=mock.Mock())
        service._client = old
        service._lock = GapLock(lambda: service._activate(new, "mehmet"))
        with mock.patch.object(InstagramService, "_cover_url",
                               staticmethod(lambda media: media)):
            service.cover_for("ALL_MEDIA_AUTO_COLLECTION")
            self.assertEqual(service.cover_for("ALL_MEDIA_AUTO_COLLECTION"), "yeni")

    def test_cover_request_after_logout_sends_nothing(self):
        service = InstagramService(session_store=mock.Mock())
        self.assertEqual(service.cover_for("5"), "")


class RepeatedCursorTests(unittest.TestCase):
    class StuckClient(FakeClient):
        def collection_medias_v1_chunk(self, pk, max_id=""):
            self.fetched_pages += 1
            assert self.fetched_pages < 10, "döngü bitmiyor"
            page, _ = super().collection_medias_v1_chunk(pk, "0")
            return page, "2"

    def test_listing_stops_when_the_server_repeats_a_page(self):
        with self.assertRaises(AppError):
            make_service(self.StuckClient()).medias("10")

    def test_nothing_is_removed_from_an_endless_collection(self):
        client = self.StuckClient()
        with self.assertRaises(AppError):
            make_service(client).delete_collection("10")
        self.assertEqual((client.unsaved, client.requests), ([], []))

    def test_collection_list_stops_too(self):
        client = FakeClient()
        client.pages = [{"items": [], "more_available": True, "next_max_id": "x"}
                        for _ in range(5)]
        with self.assertRaises(AppError):
            make_service(client).collections()


class UncertainWriteTests(unittest.TestCase):
    NOTE = "uygulanmış olabilir"

    def test_network_error_says_the_last_request_may_have_applied(self):
        for error in (requests.Timeout(), ig.ClientConnectionError("x")):
            result = {"total": 2, "removed_ids": [], "failed": 1,
                      "cancelled": False, "error": error}
            self.assertIn(self.NOTE, removal_summary("unsave", result)["message"])

    def test_other_errors_do_not_say_it(self):
        result = {"total": 2, "removed_ids": [], "failed": 1,
                  "cancelled": False, "error": ig.PleaseWaitFewMinutes("x")}
        self.assertNotIn(self.NOTE, removal_summary("unsave", result)["message"])


if __name__ == "__main__":
    unittest.main()
