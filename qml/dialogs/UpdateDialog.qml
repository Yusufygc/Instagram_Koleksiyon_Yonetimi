import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import ".."

// Uygulama içi güncelleme. Durum updateBridge'den gelir; indirme ve kurulum
// sürerken pencere kapanmaz.
Dialog {
    id: root
    readonly property string phase: updateBridge.state
    readonly property bool canInstall: phase === "available"

    parent: Overlay.overlay
    anchors.centerIn: parent
    modal: true
    dim: true
    closePolicy: updateBridge.busy && phase !== "checking"
                 ? Popup.NoAutoClose : Popup.CloseOnEscape
    width: Math.min(440, (parent ? parent.width : 480) - 32)
    padding: 20

    function setStartupCheck(enabled) {
        updateBridge.setCheckOnStartup(enabled)
    }

    // visible'a bağlamak, pencere kapanınca bağı koparırdı
    function _sync() {
        if (updateBridge.dialogOpen && !visible) open()
        else if (!updateBridge.dialogOpen && visible) close()
    }

    onClosed: if (updateBridge.dialogOpen) updateBridge.closeDialog()
    onOpened: closeButton.forceActiveFocus(Qt.TabFocusReason)

    Connections {
        target: updateBridge
        function onChanged() { root._sync() }
    }

    background: Rectangle {
        color: Theme.cardBg
        radius: Theme.radius
        border.color: Theme.borderColor
    }

    contentItem: ColumnLayout {
        spacing: 12

        Label {
            Layout.fillWidth: true
            text: root.canInstall ? "Yeni sürüm var" : "Güncelleme"
            font.pixelSize: Theme.fontHeading
            font.bold: true
            color: Theme.textColor
            Accessible.role: Accessible.Heading
        }

        Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            textFormat: Text.PlainText
            font.pixelSize: Theme.fontSmall
            color: root.phase === "error" ? Theme.dangerColor : Theme.textMuted
            text: root.canInstall
                  ? "Sürüm " + updateBridge.newVersion + " yayınlandı. Yüklü sürüm: "
                    + updateBridge.currentVersion + "."
                  : updateBridge.message.length > 0
                    ? updateBridge.message
                    : "Yüklü sürüm: " + updateBridge.currentVersion + "."
        }

        // Sürüm notları dışarıdan gelir: yalnızca düz metin gösterilir
        ScrollView {
            id: notesScroll
            visible: root.canInstall && updateBridge.notes.length > 0
            Layout.fillWidth: true
            Layout.preferredHeight: 120
            clip: true
            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

            TextEdit {
                width: notesScroll.availableWidth
                text: updateBridge.notes
                textFormat: TextEdit.PlainText
                wrapMode: TextEdit.Wrap
                readOnly: true
                selectByMouse: true
                font.pixelSize: Theme.fontSmall
                color: Theme.textColor
            }
        }

        ProgressBar {
            visible: root.phase === "downloading"
            Layout.fillWidth: true
            value: updateBridge.progress
        }

        BusyIndicator {
            visible: running
            running: ["checking", "installing", "waiting"].indexOf(root.phase) >= 0
            Layout.alignment: Qt.AlignHCenter
        }

        CheckBox {
            Layout.fillWidth: true
            text: "Açılışta güncellemeleri denetle"
            checked: updateBridge.checkOnStartup
            onToggled: root.setStartupCheck(checked)
        }

        Flow {
            Layout.fillWidth: true
            layoutDirection: Qt.RightToLeft
            spacing: 4

            Button {
                visible: root.canInstall
                text: "Güncelle"
                highlighted: true
                onClicked: updateBridge.startUpdate()
                Keys.onReturnPressed: clicked()
            }
            Button {
                id: closeButton
                visible: ["downloading", "installing"].indexOf(root.phase) < 0
                text: root.canInstall ? "Sonra" : "Kapat"
                flat: true
                onClicked: root.close()
                Keys.onReturnPressed: clicked()
            }
            Button {
                visible: root.canInstall
                text: "Bu sürümü atla"
                flat: true
                onClicked: updateBridge.skipVersion()
                Keys.onReturnPressed: clicked()
            }
            Button {
                visible: root.phase === "waiting"
                text: "Beklemeyi bırak"
                flat: true
                onClicked: updateBridge.stopWaiting()
                Keys.onReturnPressed: clicked()
            }
            Button {
                visible: root.phase === "blocked" || root.phase === "error"
                text: "Sürüm sayfası"
                flat: true
                onClicked: updateBridge.openReleasePage()
                Keys.onReturnPressed: clicked()
            }
        }
    }
}
