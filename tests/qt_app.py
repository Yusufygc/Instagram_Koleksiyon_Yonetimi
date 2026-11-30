"""Testlerin paylaştığı tek Qt uygulaması; pencere açmadan çalışır."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QGuiApplication
from PySide6.QtQuickControls2 import QQuickStyle

app = QGuiApplication.instance()
if app is None:
    QQuickStyle.setStyle("Material")
    app = QGuiApplication([])
