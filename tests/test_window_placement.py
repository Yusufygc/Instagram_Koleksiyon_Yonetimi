import unittest

from qt_app import app

from PySide6.QtGui import QWindow

from window_placement import center_on_screen


class CenterOnScreenTests(unittest.TestCase):
    def setUp(self):
        self.screen = app.primaryScreen()
        self.window = QWindow()
        self.addCleanup(self.window.destroy)

    def test_off_screen_window_is_brought_to_the_middle(self):
        # Ölçekleri farklı iki ekranda görülen durum: dışarıda ve iki kat büyük
        self.window.setGeometry(2560, 520, 2000, 1400)
        center_on_screen(self.window, self.screen, 400, 300)
        area, placed = self.screen.availableGeometry(), self.window.geometry()
        self.assertEqual((placed.width(), placed.height()), (400, 300))
        self.assertTrue(area.contains(placed), f"{placed} {area}")
        self.assertLessEqual(abs(placed.center().x() - area.center().x()), 1)
        self.assertLessEqual(abs(placed.center().y() - area.center().y()), 1)

    def test_window_larger_than_the_screen_is_shrunk_to_fit(self):
        center_on_screen(self.window, self.screen, 9000, 9000)
        self.assertTrue(self.screen.availableGeometry().contains(self.window.geometry()))


if __name__ == "__main__":
    unittest.main()
