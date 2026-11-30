import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import ".."

ToolBar {
    id: toolBar
    property string titleText: ""
    property bool showBack: false
    // Sağ tarafa yerleştirilen eylem düğmeleri
    default property alias actions: actionRow.data
    signal backClicked()

    implicitHeight: Theme.toolbarHeight
    Material.foreground: Theme.onDark
    background: Rectangle { color: Theme.primary }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: toolBar.showBack ? 4 : Theme.pageMargin
        anchors.rightMargin: 8
        spacing: 4

        IconButton {
            iconName: "back"
            label: "Geri (Alt+Sol)"
            visible: toolBar.showBack
            onClicked: toolBar.backClicked()
        }

        Label {
            text: toolBar.titleText
            color: Theme.onDark
            font.pixelSize: Theme.fontHeading
            font.bold: true
            elide: Text.ElideRight
            Layout.fillWidth: true
            Accessible.role: Accessible.Heading
        }

        RowLayout {
            id: actionRow
            spacing: 4
        }
    }
}
