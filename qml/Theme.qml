pragma Singleton
import QtQuick

QtObject {
    readonly property color pageBg: "#F5F5F7"
    readonly property color cardBg: "#FFFFFF"
    readonly property color borderColor: "#E2E2E6"
    readonly property color placeholderBg: "#EEEEF0"
    readonly property color textColor: "#1A1A1A"
    readonly property color textMuted: "#6B6B73"
    readonly property color onDark: "#FFFFFF"
    readonly property color onDarkMuted: "#B0B0B8"
    // Beyaz metinle en az 4.5:1 kontrast verir
    readonly property color primary: "#0A66C2"
    readonly property color accent: "#0A66C2"
    readonly property color dangerColor: "#C5221F"
    readonly property color dangerBg: "#FDECEA"
    readonly property color dangerBorder: "#F5C2BE"
    readonly property color dangerText: "#611A15"
    readonly property color previewBg: "#111114"
    // QML renk biçimi #AARRGGBB
    readonly property color overlayBg: "#99000000"
    readonly property color selectionFill: "#332196F3"
    readonly property color selectionBorder: "#2196F3"
    readonly property color selectedTint: "#550A66C2"
    readonly property color scrollbarColor: "#85858D"
    readonly property color focusRing: "#0A66C2"

    readonly property int toolbarHeight: 48
    readonly property int pageMargin: 16
    readonly property int scrollGutter: 14
    readonly property int radius: 12
    readonly property int fontTitle: 24
    readonly property int fontHeading: 18
    readonly property int fontBody: 15
    readonly property int fontSmall: 13

    function icon(name) {
        return Qt.resolvedUrl("../assets/icons/" + name + ".svg")
    }
}
