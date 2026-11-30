import os
import sys

# QtMultimedia'nın FFmpeg backend'i, önizleme kapanırken video akışı aniden
# kesildiğinde "Could not update timestamps..." / "Failed to send close
# message" gibi zararsız tanı uyarılarını konsola basar. Bu kategoriler
# QGuiApplication oluşturulmadan önce susturulmalı.
os.environ["QT_LOGGING_RULES"] = (
    "qt.multimedia*=false;"
    "qt.multimedia.ffmpeg*=false;"
    "qt.multimedia.warning=false;"
    "qt.multimedia.ffmpeg.warning=false"
)
# Qt'nin QML önbelleği yalıtım klasörünü tanımaz ve güncellemeden sonra eski
# sürümün dosyalarını tutar; birkaç küçük dosya her açılışta derlenebilir.
os.environ["QML_DISABLE_DISK_CACHE"] = "1"

from dotenv import load_dotenv
from PySide6.QtCore import QLoggingCategory, QTimer, QUrl
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine, QQmlComponent
from PySide6.QtQuickControls2 import QQuickStyle
from backend import Backend
from backend.app_paths import get_user_data_dir, is_isolated
from backend.log_setup import configure_logging
from backend.update_bridge import UpdateBridge
from window_placement import center_on_screen

# Yalıtık çalışmada paketin eksiksizliğini denetler ve çıkar (build_verify).
SELFTEST_ENV = "INSTAGRAMKOLEKSIYON_SELFTEST"
# Açılıştaki güncelleme denetimi pencere çizildikten sonra yapılır.
_UPDATE_CHECK_DELAY_MS = 3000


def resource_path(*parts):
    """Geliştirmede dosyaya göre, PyInstaller ile paketlenmiş .exe'de
    _MEIPASS (onefile) ya da .exe'nin bulunduğu klasöre (onedir) göre yol
    döndürür; böylece aynı kod her iki durumda da çalışır."""
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, *parts)


def qml_load_errors(engine):
    """Tüm QML dosyalarını derler. Pakette eksik bir Qt parçası, yalnızca
    açılış ekranını gören denemede değil burada ortaya çıkar."""
    errors = []
    for folder, _, names in os.walk(resource_path("qml")):
        for name in sorted(names):
            if name.endswith(".qml"):
                url = QUrl.fromLocalFile(os.path.join(folder, name))
                component = QQmlComponent(engine, url)
                errors += [error.toString() for error in component.errors()]
    return errors


def _run_selftest(engine):
    from PySide6.QtMultimedia import QMediaPlayer

    errors = qml_load_errors(engine)
    if not QMediaPlayer().isAvailable():
        errors.append("Video oynatma altyapısı pakette yok.")
    # Pencereli exe'nin konsolu yoktur; sonuç veri klasörüne yazılır.
    with open(os.path.join(get_user_data_dir(), "oz-sinama.txt"), "w",
              encoding="utf-8") as file:
        file.write("\n".join(errors) or "tamam")
    return 1 if errors else 0


def main():
    # .env yalnızca kaynak koddan geliştirirken okunur.
    if not getattr(sys, "frozen", False) and not is_isolated():
        load_dotenv()  # INSTAGRAM_USERNAME / INSTAGRAM_PASSWORD

    QLoggingCategory.setFilterRules(
        "qt.multimedia*=false\n"
        "qt.multimedia.ffmpeg*=false\n"
        "qt.multimedia.warning=false\n"
        "qt.multimedia.ffmpeg.warning=false"
    )
    # Sayfalar ayrı QML dosyalarında; stil motor yüklenmeden önce açıkça
    # ayarlanmazsa her dosya varsayılan (Basic) stile düşer.
    QQuickStyle.setStyle("Material")

    app = QGuiApplication(sys.argv)
    app.setWindowIcon(QIcon(resource_path("assets", "app_icon.ico")))

    engine = QQmlApplicationEngine()
    if is_isolated() and os.environ.get(SELFTEST_ENV):
        sys.exit(_run_selftest(engine))

    configure_logging(get_user_data_dir())
    backend = Backend()
    update_bridge = UpdateBridge()
    update_bridge.quitRequested.connect(app.quit)
    # Önce güncelleme iptal edilir; backend görevlerin bitmesini bekler.
    app.aboutToQuit.connect(update_bridge.shutdown)
    app.aboutToQuit.connect(backend.shutdown)
    context = engine.rootContext()
    context.setContextProperty("backend", backend)
    context.setContextProperty("updateBridge", update_bridge)
    # .env varsa giriş alanları önceden dolar, otomatik giriş yapılmaz
    context.setContextProperty("envUsername", os.environ.get("INSTAGRAM_USERNAME", ""))
    context.setContextProperty("envPassword", os.environ.get("INSTAGRAM_PASSWORD", ""))

    engine.load(resource_path("qml", "main.qml"))
    if not engine.rootObjects():
        sys.exit(-1)

    # Boyut main.qml'deki başlangıç boyutuyla aynı olmalı: yanlış ölçekle açılan
    # pencerenin kendi boyutuna güvenilemez.
    center_on_screen(engine.rootObjects()[0], app.primaryScreen(), 1000, 700)

    # Yalnızca kurulu uygulamada: geliştirmede ve denemede ağa çıkılmaz.
    if getattr(sys, "frozen", False) and not is_isolated():
        QTimer.singleShot(_UPDATE_CHECK_DELAY_MS, update_bridge.startupCheck)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
