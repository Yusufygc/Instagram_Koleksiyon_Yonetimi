import os
import tempfile
import unittest
from unittest import mock

from qt_app import app as _app  # noqa: F401 - Qt uygulamasini kurar

import main
from PySide6.QtQml import QQmlEngine


class SelfTestTests(unittest.TestCase):
    def test_every_qml_file_in_the_app_loads(self):
        self.assertEqual(main.qml_load_errors(QQmlEngine()), [])

    def test_broken_qml_is_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(os.path.join(folder, "qml"))
            with open(os.path.join(folder, "qml", "Bozuk.qml"), "w") as file:
                file.write("import QtQuick\nimport OlmayanModul\nItem {}\n")
            with mock.patch.object(main, "resource_path",
                                   lambda *parts: os.path.join(folder, *parts)):
                errors = main.qml_load_errors(QQmlEngine())
        self.assertIn("OlmayanModul", " ".join(errors))


if __name__ == "__main__":
    unittest.main()
