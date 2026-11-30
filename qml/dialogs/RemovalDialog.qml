import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import ".."

// Toplu yazma (çıkarma/silme/ekleme) ilerlemesi ve sonuç özeti.
// Sonuç okunmadan kapanmaz.
Dialog {
    id: root
    property string heading: ""
    property string note: ""
    property int done: 0
    property int total: 0
    property bool busy: false
    property bool cancelling: false
    property string message: ""

    parent: Overlay.overlay
    anchors.centerIn: parent
    modal: true
    dim: true
    closePolicy: Popup.NoAutoClose
    width: Math.min(400, (parent ? parent.width : 440) - 32)
    padding: 20

    background: Rectangle {
        color: Theme.cardBg
        radius: Theme.radius
        border.color: Theme.borderColor
    }

    contentItem: ColumnLayout {
        spacing: 12

        Label {
            Layout.fillWidth: true
            text: root.busy ? root.heading : "İşlem sonucu"
            font.pixelSize: Theme.fontHeading
            font.bold: true
            color: Theme.textColor
            wrapMode: Text.Wrap
            Accessible.role: Accessible.Heading
        }

        ProgressBar {
            visible: root.busy
            Layout.fillWidth: true
            from: 0
            to: Math.max(1, root.total)
            value: root.done
            indeterminate: root.total === 0
        }

        Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            textFormat: Text.PlainText
            font.pixelSize: Theme.fontSmall
            color: Theme.textMuted
            text: {
                if (!root.busy) return root.message
                if (root.cancelling) return "İptal ediliyor…"
                if (root.total === 0) return "Hazırlanıyor…"
                return root.done + "/" + root.total + " gönderi işlendi. " + root.note
            }
        }

        RowLayout {
            Layout.fillWidth: true

            Item { Layout.fillWidth: true }

            Button {
                id: actionButton
                text: root.busy ? "İptal Et" : "Kapat"
                flat: true
                enabled: !root.cancelling
                onClicked: {
                    if (root.busy) {
                        root.cancelling = true
                        backend.cancelRemoval()
                    } else {
                        root.close()
                    }
                }
                Keys.onReturnPressed: clicked()
                Keys.onEnterPressed: clicked()
            }
        }
    }

    onOpened: actionButton.forceActiveFocus(Qt.TabFocusReason)

    Connections {
        target: backend
        function onRemovalStarted(heading, note) {
            root.heading = heading
            root.note = note
            root.done = 0
            root.total = 0
            root.message = ""
            root.cancelling = false
            root.busy = true
            root.open()
        }
        function onRemovalProgress(done, total) {
            // Önce total: ProgressBar değeri eski üst sınıra göre kırpmasın
            root.total = total
            root.done = done
        }
        function onRemovalFinished(collectionId, summary) {
            root.busy = false
            root.cancelling = false
            root.message = summary.message
            actionButton.forceActiveFocus(Qt.TabFocusReason)
        }
    }
}
