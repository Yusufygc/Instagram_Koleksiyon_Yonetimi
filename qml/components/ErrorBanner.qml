import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import ".."

Rectangle {
    id: banner
    property alias text: msg.text
    property bool showRetry: true
    signal retryClicked()

    visible: text.length > 0
    color: Theme.dangerBg
    border.color: Theme.dangerBorder
    radius: 6
    implicitHeight: visible ? row.implicitHeight + 16 : 0
    Layout.fillWidth: true
    Accessible.role: Accessible.AlertMessage
    Accessible.name: text

    RowLayout {
        id: row
        anchors.fill: parent
        anchors.margins: 8
        spacing: 8

        Label {
            id: msg
            color: Theme.dangerText
            wrapMode: Text.Wrap
            Layout.fillWidth: true
        }
        Button {
            text: "Tekrar Dene"
            visible: banner.showRetry
            flat: true
            onClicked: banner.retryClicked()
        }
    }
}
