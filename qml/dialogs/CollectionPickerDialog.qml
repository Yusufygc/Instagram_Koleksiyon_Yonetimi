import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import ".."

// Seçilen gönderilerin ekleneceği koleksiyonu sorar.
Dialog {
    id: root
    property var collections: []
    property int postCount: 0
    readonly property bool canAccept: picker.currentIndex >= 0
    signal picked(string collectionId)

    parent: Overlay.overlay
    anchors.centerIn: parent
    modal: true
    dim: true
    width: Math.min(380, (parent ? parent.width : 400) - 32)
    padding: 20

    function choose(index) {
        picker.currentIndex = index
    }

    onAboutToShow: picker.currentIndex = -1
    // Yanlışlıkla eklenmesin diye odak "Vazgeç" üzerinde başlar.
    onOpened: cancelButton.forceActiveFocus(Qt.TabFocusReason)
    onAccepted: if (canAccept) picked(collections[picker.currentIndex].id)

    background: Rectangle {
        color: Theme.cardBg
        radius: Theme.radius
        border.color: Theme.borderColor
    }

    contentItem: ColumnLayout {
        spacing: 12

        Label {
            Layout.fillWidth: true
            text: "Koleksiyona Ekle"
            font.pixelSize: Theme.fontHeading
            font.bold: true
            color: Theme.textColor
            wrapMode: Text.Wrap
            Accessible.role: Accessible.Heading
        }

        Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            font.pixelSize: Theme.fontSmall
            color: Theme.textMuted
            text: root.postCount + " gönderi seçtiğin koleksiyona eklenecek. "
                  + "Eski koleksiyonlarında da kalır."
        }

        ComboBox {
            id: picker
            Layout.fillWidth: true
            model: root.collections
            textRole: "name"
            currentIndex: -1
            displayText: currentIndex < 0 ? "Koleksiyon seç" : currentText
            Accessible.name: "Hedef koleksiyon"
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
                text: "Ekle"
                highlighted: true
                enabled: root.canAccept
                onClicked: root.accept()
                Keys.onReturnPressed: clicked()
                Keys.onEnterPressed: clicked()
            }
        }
    }
}
