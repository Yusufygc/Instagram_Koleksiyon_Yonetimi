import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import ".."

// Geri alınamayan işlemler için ortak onay penceresi.
Dialog {
    id: root
    property string heading: ""
    property string message: ""
    property string confirmText: "Onayla"

    parent: Overlay.overlay
    anchors.centerIn: parent
    modal: true
    dim: true
    width: Math.min(380, (parent ? parent.width : 400) - 32)
    padding: 20

    // Yanlışlıkla onaylanmasın diye odak "Vazgeç" üzerinde başlar.
    onOpened: cancelButton.forceActiveFocus(Qt.TabFocusReason)

    background: Rectangle {
        color: Theme.cardBg
        radius: Theme.radius
        border.color: Theme.borderColor
    }

    contentItem: ColumnLayout {
        spacing: 16

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 6

            Label {
                Layout.fillWidth: true
                text: root.heading
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontHeading
                font.bold: true
                color: Theme.textColor
                Accessible.role: Accessible.Heading
            }

            Label {
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSmall
                color: Theme.textMuted
                lineHeight: 1.2
                textFormat: Text.PlainText
                text: root.message
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8

            Item { Layout.fillWidth: true }

            Button {
                id: cancelButton
                text: "Vazgeç"
                flat: true
                onClicked: root.reject()
                Keys.onReturnPressed: clicked()
                Keys.onEnterPressed: clicked()
            }

            Button {
                text: root.confirmText
                flat: true
                Material.foreground: Theme.dangerColor
                font.bold: true
                onClicked: root.accept()
                Keys.onReturnPressed: clicked()
                Keys.onEnterPressed: clicked()
            }
        }
    }
}
