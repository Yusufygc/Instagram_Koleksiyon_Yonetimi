import QtQuick
import ".."

// İçerik hem açık hem koyu olabildiği için iki renkli çerçeve kullanılır.
Rectangle {
    anchors.fill: parent
    color: "transparent"
    border.color: Theme.focusRing
    border.width: 3
    radius: parent.radius
    z: 10

    Rectangle {
        anchors.fill: parent
        anchors.margins: 3
        color: "transparent"
        border.color: Theme.onDark
        border.width: 2
        radius: parent.radius
    }
}
