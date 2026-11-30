"""PyInstaller ile "kararlı exe" derler: her sürümde bayt bayt aynı çıktı.

Exe yalnızca sabit başlatıcıyı (packaging/launcher.py) içerir; uygulama kodu
_internal altında .pyc olarak durur (--debug=noarchive). SOURCE_DATE_EPOCH ve
sabit sürüm kaynağı zaman damgasını ve sürüm bilgisini sabitler. Çıktının
SHA-256 özeti packaging/launcher.sha256 ile karşılaştırılır; farklıysa derleme
durur (bkz. docs/wiki/build-ve-dagitim.md)."""

import hashlib
import os
import shutil
import sys
from pathlib import Path

from version import APP_NAME

ROOT = Path(__file__).resolve().parent
LAUNCHER_EPOCH = 1700000000  # DEĞİŞTİRME (bilerek yeni özet denemenin tek yolu)
HASH_FILE = ROOT / "packaging" / "launcher.sha256"

# İlk özet onayından sonra bu liste değiştirilmez: exe özetini etkiler.
# QtMultimedia (video), QtNetwork, QtSvg ve QtWidgets (klasör penceresi) kalır.
EXCLUDED_MODULES = (
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineQuick",
    "PySide6.QtWebEngineWidgets", "PySide6.QtWebChannel", "PySide6.QtWebSockets",
    "PySide6.Qt3DCore", "PySide6.Qt3DRender", "PySide6.Qt3DInput",
    "PySide6.Qt3DLogic", "PySide6.Qt3DAnimation", "PySide6.Qt3DExtras",
    "PySide6.QtQuick3D", "PySide6.QtCharts", "PySide6.QtDataVisualization",
    "PySide6.QtGraphs", "PySide6.QtPdf", "PySide6.QtPdfWidgets",
    "PySide6.QtDesigner", "PySide6.QtHelp", "PySide6.QtLocation",
    "PySide6.QtPositioning", "PySide6.QtBluetooth", "PySide6.QtNfc",
    "PySide6.QtSensors", "PySide6.QtSerialPort", "PySide6.QtSerialBus",
    "PySide6.QtTest", "PySide6.QtSql", "PySide6.QtTextToSpeech",
    "PySide6.QtRemoteObjects", "tkinter", "pytest",
)

# Derlemeden sonra silinir; hepsi exe'nin dışındadır, özeti etkilemez.
# Yeni bir parça eklenince öz sınama (build_verify) geçmelidir.
UNUSED_QML_DIRS = (
    "Qt3D", "QtCharts", "QtDataVisualization", "QtGraphs", "QtLocation",
    "QtPositioning", "QtQuick3D", "QtRemoteObjects", "QtScxml", "QtSensors",
    "QtTest", "QtTextToSpeech", "QtWebChannel", "QtWebEngine", "QtWebSockets",
    "QtWebView",
)
UNUSED_DLL_PREFIXES = (
    "Qt6WebEngine", "Qt6Pdf", "Qt63D", "Qt6Quick3D", "Qt6Charts",
    "Qt6DataVisualization", "Qt6Graphs", "Qt6Location", "Qt6Positioning",
    "Qt6RemoteObjects", "Qt6Scxml", "Qt6Sensors", "Qt6TextToSpeech",
    "Qt6WebChannel", "Qt6WebSockets", "Qt6WebView", "Qt6Test", "Qt6Designer",
    "Qt6Help", "Qt6Bluetooth", "Qt6Nfc", "Qt6SerialPort", "Qt6SerialBus",
    "Qt6Sql", "QtWebEngineProcess",
)
UNUSED_PACKAGE_DIRS = ("resources",)  # yalnızca WebEngine kaynakları


def executable_path():
    return ROOT / "dist" / APP_NAME / f"{APP_NAME}.exe"


def sha256_of(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def pyinstaller_arguments(root=ROOT):
    """Özeti belirleyen bağımsız değişkenler (testle sabitlenir)."""
    sep = os.pathsep
    return [
        str(root / "packaging" / "launcher.py"),
        f"--paths={root}",  # uygulama modülleri kökten bulunur
        f"--name={APP_NAME}",
        "--onedir",
        "--windowed",
        "--clean",
        "--noconfirm",
        "--noupx",  # UPX DLL imzalarını bozar
        "--debug=noarchive",  # değişen kod exe'nin dışında kalır
        *(f"--exclude-module={module}" for module in EXCLUDED_MODULES),
        "--collect-all=keyring",  # kasa arka uçları statik analizde görünmez
        "--hidden-import=PySide6.QtQml",
        "--hidden-import=PySide6.QtQuick",
        "--hidden-import=PySide6.QtQuickControls2",
        "--hidden-import=PySide6.QtMultimedia",
        "--hidden-import=PySide6.QtNetwork",
        "--hidden-import=PySide6.QtSvg",
        f"--icon={root / 'assets' / 'app_icon.ico'}",
        f"--version-file={root / 'packaging' / 'launcher_version_info.txt'}",
        f"--distpath={root / 'dist'}",
        f"--workpath={root / 'build'}",
        f"--specpath={root / 'build'}",
        f"--add-data={root / 'qml'}{sep}qml",
        f"--add-data={root / 'assets'}{sep}assets",
    ]


def is_unused(relative):
    """_internal altındaki yol kullanılmayan bir Qt parçasına mı ait."""
    parts = relative.replace("\\", "/").split("/")
    if len(parts) < 2 or parts[0] != "PySide6":
        return False
    if parts[1] in UNUSED_PACKAGE_DIRS:
        return True
    if parts[1] == "qml":
        return len(parts) > 2 and parts[2] in UNUSED_QML_DIRS
    return len(parts) == 2 and parts[1].startswith(UNUSED_DLL_PREFIXES)


def prune(app_dir):
    """Kullanılmayan Qt parçalarını _internal/PySide6 altından siler."""
    internal = Path(app_dir) / "_internal"
    package = internal / "PySide6"
    for path in [*package.iterdir(), *(package / "qml").iterdir()]:
        if not is_unused(path.relative_to(internal).as_posix()):
            continue
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()


def check_launcher_hash(exe, update=False, hash_file=HASH_FILE):
    """Exe özetini onaylananla karşılaştırır; farklıysa derlemeyi durdurur."""
    actual = sha256_of(exe)
    if update:
        hash_file.parent.mkdir(parents=True, exist_ok=True)
        hash_file.write_text(f"{actual} *{Path(exe).name}\n", encoding="utf-8",
                             newline="\n")
        print(f"[kapı] Onaylı exe özeti güncellendi: {actual}")
        return

    if not hash_file.is_file():
        print("HATA: packaging/launcher.sha256 yok.\n"
              "  İlk derlemede exe bu makinede açıldıktan sonra\n"
              "  `python build_installer.py --update-launcher-hash` çalıştır.",
              file=sys.stderr)
        sys.exit(1)

    approved = hash_file.read_text(encoding="utf-8").split()[0].lower()
    if approved != actual.lower():
        print("HATA: Kararlı exe özeti DEĞİŞTİ; derleme ve yayın durduruldu.\n"
              f"  onaylanan: {approved}\n  derlenen : {actual}\n"
              "  Olası nedenler: PyInstaller/Python/paket sürümü, satır sonları, "
              "simge, sürüm kaynağı, başlatıcı.\n"
              "  Bilerek değiştirdiysen docs/wiki/build-ve-dagitim.md içindeki "
              "\"Exe'yi bilerek değiştirmek\" adımlarını uygula.",
              file=sys.stderr)
        sys.exit(1)
    print(f"[kapı] Kararlı exe özeti onaylananla aynı: {actual}")


def build_executable(update_hash=False):
    """PyInstaller'ı çalıştırır, kapıdan geçirir ve exe yolunu döndürür."""
    import PyInstaller.__main__

    os.environ["SOURCE_DATE_EPOCH"] = str(LAUNCHER_EPOCH)
    PyInstaller.__main__.run(pyinstaller_arguments())
    exe = executable_path()
    if not exe.is_file():
        print(f"HATA: exe oluşmadı: {exe}", file=sys.stderr)
        sys.exit(1)
    prune(exe.parent)
    check_launcher_hash(exe, update=update_hash)
    return exe


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    build_executable(update_hash="--update-launcher-hash" in sys.argv)
