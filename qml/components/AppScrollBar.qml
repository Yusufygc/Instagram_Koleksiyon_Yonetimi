import QtQuick
import QtQuick.Controls
import ".."

ScrollBar {
    id: bar
    policy: ScrollBar.AsNeeded
    width: 10
    visible: size < 1.0

    contentItem: Rectangle {
        implicitWidth: 6
        radius: 3
        color: bar.pressed ? Theme.textMuted : Theme.scrollbarColor
    }
}
