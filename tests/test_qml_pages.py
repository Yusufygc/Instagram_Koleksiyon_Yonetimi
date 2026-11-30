"""Gerçek Backend ve QML sayfaları, sahte Instagram ile (pencere açılmaz)."""
import os
import threading
import unittest

from qt_app import app

from PySide6.QtCore import QEventLoop, Qt, QTimer, QUrl
from PySide6.QtQml import QQmlApplicationEngine, QQmlEngine, QQmlExpression
from PySide6.QtTest import QTest

from backend.qml_bridge import Backend

MAIN_QML = os.path.join(os.path.dirname(__file__), "..", "qml", "main.qml")


class FakeInstagram:
    def __init__(self, login_error=None):
        self.logins = []
        self.added = []
        self.collection_loads = 0
        self.login_error = login_error
        # Bu koleksiyonun yüklemesi bitmez; sayfaları test kendisi gönderir.
        self.held = "2"
        self.release = threading.Event()

    def login(self, username, password):
        self.logins.append((username, password))
        if self.login_error:
            raise self.login_error

    def delete_collection(self, collection_pk, on_progress, should_cancel):
        return {"total": 0, "removed_ids": [], "failed": 0, "cancelled": False,
                "error": None, "deleted": True}

    def add_medias(self, pks, target_pk, on_progress, should_cancel):
        self.added.append((sorted(pks), target_pk))
        return {"total": len(pks), "added_ids": list(pks), "failed": 0,
                "cancelled": False, "error": None}

    def collections(self):
        self.collection_loads += 1
        auto = {"id": "ALL_MEDIA_AUTO_COLLECTION", "name": "Tüm gönderiler",
                "count": 0, "type": "ALL_MEDIA_AUTO_COLLECTION", "cover": "x"}
        return [auto] + [{"id": str(i), "name": f"K{i}", "count": 3,
                          "type": "MEDIA", "cover": "x"} for i in range(1, 60)]

    def cover_for(self, collection_pk):
        return ""

    def medias(self, collection_pk, should_cancel=None, on_page=None):
        if collection_pk == self.held:
            self.release.wait(10)
            return None
        return [{"id": str(i), "caption": "kedi" if i % 2 else "köpek",
                 "thumbnail": "", "preview": "", "permalink": "x", "mediaType": 1,
                 "videoUrl": "", "resources": [], "username": f"hesap{i}",
                 "takenAt": (2, 5, 0, 4, 1, 3)[i]} for i in range(6)]


class FakeCredentials:
    def __init__(self, saved=("", "", False)):
        self.saved = saved

    def load(self):
        return self.saved

    def save(self, username, password):
        pass

    def forget(self, username=None):
        pass


def wait(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


class FakeListStore:
    def __init__(self):
        self.saved = {}

    def load(self, username, name):
        return list(self.saved.get((username, name), []))

    def save(self, username, name, ids):
        self.saved[(username, name)] = list(ids)


class WindowTestCase(unittest.TestCase):
    def start(self, instagram=None, credentials=None, env_username="u"):
        self.instagram = instagram or FakeInstagram()
        self.lists = FakeListStore()
        self.backend = Backend(self.instagram, credentials or FakeCredentials(),
                               object(), self.lists)
        self.engine = QQmlApplicationEngine()
        for name, value in (("backend", self.backend),
                            ("envUsername", env_username), ("envPassword", "p")):
            self.engine.rootContext().setContextProperty(name, value)
        self.engine.load(QUrl.fromLocalFile(os.path.abspath(MAIN_QML)))
        self.window = self.engine.rootObjects()[0]
        self.addCleanup(self.close, self.backend, self.engine, self.window)
        wait(600)

    def close(self, backend, engine, window):
        backend._instagram.release.set()
        backend.shutdown()
        window.close()
        engine.deleteLater()
        wait(100)

    def js(self, code, target=None):
        target = target or self.window
        expression = QQmlExpression(QQmlEngine.contextForObject(target), target, code)
        result = expression.evaluate()
        self.assertFalse(expression.hasError(), expression.error().toString())
        return result[0] if isinstance(result, tuple) else result


class AutoLoginTests(WindowTestCase):
    SAVED = ("ayse", "gizli", True)

    def test_saved_login_is_used_at_startup(self):
        self.start(credentials=FakeCredentials(self.SAVED), env_username="")
        self.assertEqual(self.instagram.logins, [("ayse", "gizli")])
        self.assertEqual(self.js("stack.depth"), 2)

    def test_nothing_is_sent_without_remember_or_password(self):
        for saved in (("ayse", "gizli", False), ("ayse", "", True)):
            with self.subTest(saved=saved):
                self.start(credentials=FakeCredentials(saved), env_username="")
                self.assertEqual(self.instagram.logins, [])

    def test_env_values_only_fill_the_form(self):
        self.start(credentials=FakeCredentials(self.SAVED), env_username="u")
        self.assertEqual(self.instagram.logins, [])

    def test_failed_auto_login_is_tried_once_and_reported(self):
        failing = FakeInstagram(login_error=RuntimeError("olmadı"))
        with self.assertLogs("backend.workers", "WARNING"):
            self.start(failing, FakeCredentials(self.SAVED), env_username="")
        wait(600)
        self.assertEqual(len(failing.logins), 1)
        self.assertEqual(self.js("stack.depth"), 1)
        self.assertEqual(self.js("errorBanner.text", self.js("stack.currentItem")),
                         "olmadı")


class PageTests(WindowTestCase):
    def setUp(self):
        self.start()
        # LoginPage girişten sonra koleksiyon sayfasını açar
        self.backend.login("ayse", "gizli", False)
        wait(600)
        self.page = self.js("stack.currentItem")

    def open_media_page(self):
        self.js("openCollection(collections[1])", self.page)
        wait(600)
        return self.js("stack.currentItem")

    def test_auto_collection_cannot_be_deleted(self):
        self.js("askDelete(collections[0])", self.page)
        self.assertFalse(self.js("deleteDialog.visible", self.page))
        self.js("askDelete(collections[1])", self.page)
        self.assertTrue(self.js("deleteDialog.visible", self.page))

    def test_hidden_posts_leave_the_selection(self):
        media = self.open_media_page()
        self.js("selectAll()", media)
        self.assertEqual(self.js("selectedCount", media), 6)
        self.js("searchField.text = 'kedi'", media)
        self.assertEqual(self.js("Object.keys(selected).sort().join()", media), "1,3,5")
        self.js("searchField.text = ''", media)
        self.assertEqual(self.js("selectedCount", media), 3)

    def visible_ids(self, media):
        return self.js("visibleMedias.map(function(m) { return m.id }).join()", media)

    def test_search_matches_account_name(self):
        media = self.open_media_page()
        self.js("searchField.text = 'HESAP4'", media)
        self.assertEqual(self.visible_ids(media), "4")

    def test_posts_sort_by_post_time(self):
        media = self.open_media_page()
        # Kimlik sırasıyla takenAt: 2,5,0,4,1,3
        self.js("sortMode = 1", media)
        self.assertEqual(self.visible_ids(media), "1,3,5,0,4,2")
        self.js("sortMode = 2", media)
        self.assertEqual(self.visible_ids(media), "2,4,0,5,3,1")
        self.js("sortMode = 0", media)
        self.assertEqual(self.visible_ids(media), "0,1,2,3,4,5")

    def test_sorting_waits_for_the_full_list(self):
        media = self.open_loading_page()
        self.js("sortMode = 1", media)
        self.send_page(0, 3)
        self.assertEqual(self.visible_ids(media), "0,1,2")
        self.assertFalse(self.js("sortBox.enabled", media))
        self.backend.mediasLoaded.emit("2", self.js("medias", media))
        wait(200)
        self.assertEqual(self.visible_ids(media), "2,1,0")

    def test_picker_offers_only_other_user_collections(self):
        media = self.open_media_page()
        ids = self.js("targets.map(function(c) { return c.id }).join()", media)
        self.assertEqual(ids, ",".join(str(i) for i in range(2, 60)))

    def test_selected_posts_are_added_and_stay_listed(self):
        self.js("grid.contentY = 900", self.page)
        media = self.open_media_page()
        self.js("selectAll()", media)
        self.js("addButton.clicked()", media)
        wait(300)
        self.assertTrue(self.js("pickerDialog.visible", media))
        self.assertFalse(self.js("pickerDialog.canAccept", media))
        self.js("pickerDialog.choose(0); pickerDialog.accept()", media)
        wait(600)
        self.assertEqual(self.instagram.added,
                         [(["0", "1", "2", "3", "4", "5"], "2")])
        self.assertEqual(self.js("medias.length", media), 6)
        self.assertFalse(self.js("selectMode", media))
        # Sayılar güncel kalsın diye liste arka planda yenilenir
        self.assertEqual(self.instagram.collection_loads, 2)
        self.assertAlmostEqual(self.js("grid.contentY", self.page), 900, delta=2)

    def shown_collections(self, count=4):
        return self.js("visibleCollections.slice(0, %d).map(function(c) "
                       "{ return c.id }).join()" % count, self.page)

    def pin(self, index):
        self.js("togglePin(collections[%d])" % index, self.page)
        wait(100)

    def test_pinned_collections_lead_in_pin_order(self):
        self.pin(5)
        self.pin(2)
        self.assertEqual(self.shown_collections(),
                         "5,2,ALL_MEDIA_AUTO_COLLECTION,1")
        self.js("sortMode = 1", self.page)  # ada göre
        self.assertEqual(self.shown_collections(3), "5,2,1")
        self.assertEqual(self.lists.saved[("ayse", "pins")], ["5", "2"])

    def test_unpinning_restores_the_normal_place(self):
        self.pin(5)
        self.pin(5)
        self.assertEqual(self.shown_collections(3),
                         "ALL_MEDIA_AUTO_COLLECTION,1,2")

    def test_saved_pins_apply_when_the_list_loads(self):
        self.lists.saved[("ayse", "pins")] = ["9"]
        self.js("reload()", self.page)
        wait(600)
        self.assertEqual(self.shown_collections(1), "9")

    def test_search_also_filters_pinned_collections(self):
        self.pin(5)
        self.js("searchField.text = 'K12'", self.page)
        self.assertEqual(self.shown_collections(), "12")

    def test_p_key_pins_the_focused_card(self):
        self.window.requestActivate()
        self.js("grid.currentIndex = 3; grid.forceActiveFocus()", self.page)
        QTest.keyClick(self.window, Qt.Key_P)
        wait(200)
        self.assertEqual(self.lists.saved[("ayse", "pins")], ["3"])

    def test_pinning_keeps_the_scroll_position(self):
        self.js("grid.contentY = 900", self.page)
        self.pin(40)
        self.assertAlmostEqual(self.js("grid.contentY", self.page), 900, delta=2)

    def test_deleted_collection_loses_its_pin(self):
        self.pin(5)
        self.backend.deleteCollection("5")
        wait(600)
        self.assertEqual(self.lists.saved[("ayse", "pins")], [])

    # collections[0] "Tüm gönderiler", collections[n] kimliği "n" olan koleksiyon
    def hide(self, index):
        self.js("toggleHidden(collections[%d])" % index, self.page)
        wait(100)

    def listed(self):
        ids = self.js("visibleCollections.map(function(c) { return c.id }).join()",
                      self.page)
        return ids.split(",") if ids else []

    def test_hidden_collection_and_all_posts_leave_the_list(self):
        self.hide(2)
        listed = self.listed()
        self.assertNotIn("2", listed)
        self.assertNotIn("ALL_MEDIA_AUTO_COLLECTION", listed)
        self.assertEqual(len(listed), 58)
        self.assertEqual(self.lists.saved[("ayse", "hidden")], ["2"])

    def test_reveal_button_shows_and_conceals_hidden_ones(self):
        self.assertFalse(self.js("revealButton.visible", self.page))
        self.hide(2)
        self.assertTrue(self.js("revealButton.visible", self.page))
        self.js("revealButton.clicked()", self.page)
        self.assertEqual(len(self.listed()), 60)
        self.js("revealButton.clicked()", self.page)
        self.assertEqual(len(self.listed()), 58)

    def test_saved_hidden_list_applies_when_the_list_loads(self):
        self.lists.saved[("ayse", "hidden")] = ["1"]
        self.js("reload()", self.page)
        wait(600)
        self.assertFalse(self.js("showHidden", self.page))
        self.assertEqual(self.listed()[0], "2")

    def test_unhiding_the_last_one_restores_all_posts_and_locks_again(self):
        self.hide(2)
        self.js("showHidden = true", self.page)
        self.hide(2)
        self.assertEqual(len(self.listed()), 60)
        self.assertFalse(self.js("showHidden", self.page))
        self.hide(3)
        self.assertNotIn("3", self.listed())

    def test_id_missing_from_the_account_keeps_all_posts_visible(self):
        self.lists.saved[("ayse", "hidden")] = ["silinmis"]
        self.js("reload()", self.page)
        wait(600)
        self.assertEqual(len(self.listed()), 60)

    def test_search_and_pins_do_not_reveal_hidden_ones(self):
        self.pin(12)
        self.hide(12)
        self.js("searchField.text = 'K12'", self.page)
        self.assertEqual(self.listed(), [])

    def test_add_targets_follow_the_lock(self):
        self.hide(2)
        media = self.open_media_page()  # collections[1]
        ids = self.js("targets.map(function(c) { return c.id }).join()", media)
        self.assertNotIn("2", ids.split(","))
        self.js("goBack()", media)
        wait(600)
        self.js("showHidden = true", self.page)
        media = self.open_media_page()
        ids = self.js("targets.map(function(c) { return c.id }).join()", media)
        self.assertIn("2", ids.split(","))

    def test_h_key_hides_the_focused_card(self):
        self.window.requestActivate()
        self.js("grid.currentIndex = 3; grid.forceActiveFocus()", self.page)
        QTest.keyClick(self.window, Qt.Key_H)
        wait(200)
        self.assertEqual(self.lists.saved[("ayse", "hidden")], ["3"])

    def test_hiding_explains_what_disappeared(self):
        self.hide(2)
        notice = self.js("noticeText", self.page)
        self.assertIn("K2", notice)
        self.assertIn("Tüm gönderiler", notice)
        self.hide(3)
        self.js("revealButton.clicked()", self.page)
        self.assertEqual(self.js("noticeText", self.page), "")

    def test_empty_screen_says_collections_are_hidden(self):
        for index in range(1, 60):
            self.js("toggleHidden(collections[%d])" % index, self.page)
        wait(300)
        self.assertEqual(self.listed(), [])
        self.assertIn("gizli", self.js("emptyLabel.text", self.page))

    def test_deleted_collection_leaves_the_hidden_list(self):
        self.hide(5)
        self.backend.deleteCollection("5")
        wait(600)
        self.assertEqual(self.lists.saved[("ayse", "hidden")], [])
        self.assertIn("ALL_MEDIA_AUTO_COLLECTION", self.listed())

    def test_collection_grid_keeps_scroll_after_removal(self):
        self.js("grid.contentY = 900", self.page)
        for summary in ({"removedIds": ["a"], "deleted": False},
                        {"removedIds": [], "deleted": True}):
            self.backend.removalFinished.emit(
                "40", dict(summary, kind="unsave", success=True, message="m"))
            wait(200)
            self.assertAlmostEqual(self.js("grid.contentY", self.page), 900, delta=2)
        self.assertEqual(self.js("collections.length", self.page), 59)

    def test_going_back_cancels_the_media_load(self):
        media = self.open_media_page()
        stop = self.backend._media_stop
        self.assertFalse(stop.is_set())
        self.js("goBack()", media)
        self.assertTrue(stop.is_set())

    def open_loading_page(self):
        self.js("openCollection(collections[2])", self.page)
        wait(600)
        return self.js("stack.currentItem")

    def send_page(self, first, last):
        self.backend.mediasPage.emit("2", [
            {"id": str(i), "caption": "kedi" if i % 2 else "köpek",
             "thumbnail": "", "preview": "", "permalink": "x", "mediaType": 1,
             "videoUrl": "", "resources": [], "username": "yazar",
             "takenAt": i} for i in range(first, last)])
        wait(300)

    def test_first_page_is_shown_while_loading_continues(self):
        media = self.open_loading_page()
        self.send_page(0, 30)
        self.assertFalse(self.js("loading", media))
        self.assertTrue(self.js("loadingMore", media))
        self.assertTrue(self.js("grid.visible", media))
        self.assertEqual(self.js("grid.count", media), 30)

    def test_later_pages_keep_scroll_and_tiles(self):
        media = self.open_loading_page()
        self.send_page(0, 30)
        self.js("grid.currentIndex = 5", media)
        self.js("grid.contentY = 500", media)
        wait(200)
        self.js("grid.itemAtIndex(5).objectName = 'ayni'", media)
        self.send_page(30, 60)
        self.assertEqual(self.js("grid.count", media), 60)
        self.assertAlmostEqual(self.js("grid.contentY", media), 500, delta=2)
        self.assertEqual(self.js("grid.currentIndex", media), 5)
        self.assertEqual(self.js("grid.itemAtIndex(5).objectName", media), "ayni")

    def test_writing_is_blocked_until_the_list_is_complete(self):
        media = self.open_loading_page()
        self.send_page(0, 6)
        self.js("selectAll()", media)
        self.assertEqual(self.js("selectedCount", media), 0)
        self.assertFalse(self.js("selectMode", media))
        self.assertFalse(self.js("selectButton.enabled", media))
        self.assertFalse(self.js("previewDialog.canRemove", media))
        self.backend.mediasLoaded.emit("2", [])
        wait(200)
        self.assertTrue(self.js("previewDialog.canRemove", media))

    def test_search_applies_to_pages_that_arrive_later(self):
        media = self.open_loading_page()
        self.send_page(0, 6)
        self.js("searchField.text = 'kedi'", media)
        self.send_page(6, 12)
        self.assertEqual(self.js("grid.count", media), 6)

    def test_failure_midway_keeps_what_arrived(self):
        media = self.open_loading_page()
        self.send_page(0, 6)
        self.backend.mediasFailed.emit("2", "Bağlantı yok.")
        wait(200)
        self.assertFalse(self.js("loadingMore", media))
        self.assertEqual(self.js("grid.count", media), 6)
        self.assertEqual(self.js("errorBanner.text", media),
                         "Liste eksik yüklendi. Bağlantı yok.")

    def test_failed_retry_still_says_the_list_is_incomplete(self):
        media = self.open_loading_page()
        self.send_page(0, 6)
        self.backend.mediasFailed.emit("2", "Bağlantı yok.")
        self.js("reload()", media)
        self.backend.mediasFailed.emit("2", "Yine yok.")
        wait(200)
        self.assertEqual(self.js("errorBanner.text", media),
                         "Liste eksik yüklendi. Yine yok.")
        self.js("reload()", media)
        self.backend.mediasLoaded.emit("2", [])
        self.backend.mediasFailed.emit("2", "Sonra.")
        wait(200)
        self.assertEqual(self.js("errorBanner.text", media), "Sonra.")

    def test_media_grid_keeps_scroll_after_removal(self):
        media = self.open_loading_page()
        self.send_page(0, 60)
        self.backend.mediasLoaded.emit("2", self.js("medias", media))
        wait(200)
        self.js("grid.contentY = 900", media)
        self.backend.removalFinished.emit(
            "2", {"kind": "unsave", "removedIds": ["59"], "deleted": False,
                  "success": True, "message": "m"})
        wait(300)
        self.assertEqual(self.js("grid.count", media), 59)
        self.assertAlmostEqual(self.js("grid.contentY", media), 900, delta=2)


if __name__ == "__main__":
    unittest.main()
