import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import ".."
import "../components"
import "../dialogs"
import "../utils.js" as Utils

Page {
    id: root
    property bool loading: false
    property bool loggingOut: false
    // Sayfa tek hesaba aittir; hesap değişince yenisi açılır.
    property string account: backend.currentAccount()
    property var accountNames: backend.accounts()
    property bool switching: false
    property string switchingTo: ""
    property var collections: []
    property var covers: ({})
    property var pins: []  // sabitlenen kimlikler, sabitleme sırasıyla
    property var hiddenIds: []
    property bool showHidden: false  // her açılışta ve girişte kapalı başlar
    property string noticeText: ""
    // Hesapta artık olmayan bir kimlik sayılmaz
    readonly property bool hasHidden: collections.some(function(c) {
        return hiddenIds.indexOf(c.id) >= 0
    })
    // Ekrana, aramaya ve ekleme hedeflerine yalnızca bu liste gider
    readonly property var openCollections: _unconcealed(collections, hiddenIds, showHidden)
    property string query: ""
    property int sortMode: 0  // 0: Instagram sırası, 1: ad, 2: gönderi sayısı
    readonly property var visibleCollections: _filtered(openCollections, query, sortMode, pins)
    readonly property bool pageActive: StackView.status === StackView.Active

    background: Rectangle { color: Theme.pageBg }

    header: AppToolBar {
        titleText: "Koleksiyonlarım"

        ToolButton {
            id: accountButton
            Layout.maximumWidth: 200
            text: "@" + root.account
            enabled: !root.loggingOut && !root.switching
            onClicked: accountMenu.open()
            Keys.onReturnPressed: clicked()
            Accessible.name: "Hesap menüsü, açık hesap " + root.account
            ToolTip.visible: hovered || visualFocus
            ToolTip.delay: 500
            ToolTip.text: "@" + root.account
            contentItem: Label {
                text: accountButton.text + "  \u25BE"
                textFormat: Text.PlainText
                elide: Text.ElideMiddle
                color: Theme.onDark
                verticalAlignment: Text.AlignVCenter
            }

            Menu {
                id: accountMenu
                y: accountButton.height
                width: 280

                Repeater {
                    model: root.accountNames
                    delegate: MenuItem {
                        required property string modelData
                        text: "@" + modelData
                        checkable: true
                        checked: modelData === root.account
                        onTriggered: {
                            // Tıklama işareti kaldırmasın
                            checked = Qt.binding(function() {
                                return modelData === root.account })
                            root.switchTo(modelData)
                        }
                    }
                }
                MenuSeparator {}
                MenuItem {
                    text: "Hesap ekle"
                    onTriggered: root.addAccount()
                }
                MenuItem {
                    text: "Bu hesabı kaldır…"
                    onTriggered: removeAccountDialog.open()
                }
            }
        }

        IconButton {
            id: revealButton
            visible: root.hasHidden
            iconName: root.showHidden ? "eye-off" : "eye"
            label: root.showHidden ? "Gizlileri sakla (Ctrl+H)" : "Gizlileri göster (Ctrl+H)"
            enabled: !root.loading && !root.loggingOut
            onClicked: root.toggleReveal()
        }
        IconButton {
            iconName: "refresh"
            label: "Yenile (F5)"
            enabled: !root.loading && !root.loggingOut
            onClicked: root.reload()
        }
        IconButton {
            id: updateButton
            iconName: "update"
            label: "Güncellemeleri denetle"
            onClicked: updateBridge.checkNow()
        }
    }

    // "Tüm gönderiler" gizli koleksiyonların gönderilerini de gösterdiği için,
    // gizli koleksiyon varken o da saklanır.
    function _unconcealed(list, hidden, reveal) {
        if (reveal) return list
        var anyHidden = list.some(function(c) { return hidden.indexOf(c.id) >= 0 })
        return list.filter(function(c) {
            return hidden.indexOf(c.id) < 0
                    && !(anyHidden && c.type === "ALL_MEDIA_AUTO_COLLECTION")
        })
    }

    function toggleReveal() {
        if (!hasHidden) return
        noticeText = ""
        grid.keepPosition(function() { root.showHidden = !root.showHidden })
    }

    function toggleHidden(item) {
        if (!item) return
        var hide = hiddenIds.indexOf(item.id) < 0
        grid.keepPosition(function() { root.hiddenIds = backend.setHidden(item.id, hide) })
        // Kart kaybolduğunda ne olduğu söylenir
        noticeText = hide && !showHidden
                ? "\"" + item.name + "\" gizlendi. Gizliler kapalıyken \"Tüm gönderiler\" de "
                  + "görünmez. Üstteki göz düğmesiyle gösterebilirsin."
                : ""
    }

    // Son gizli kaldırılınca kilit geri gelir; yoksa sonraki gizleme etkisiz görünür.
    onHasHiddenChanged: if (!hasHidden) showHidden = false

    // Sabitlenenler her sıralamada en başta durur.
    function _filtered(list, text, mode, pinned) {
        var needle = Utils.fold(text.trim())
        var result = list.filter(function(c) {
            return needle.length === 0 || Utils.fold(c.name).indexOf(needle) >= 0
        })
        if (mode === 1)
            result.sort(function(a, b) { return a.name.localeCompare(b.name) })
        else if (mode === 2)
            result.sort(function(a, b) { return b.count - a.count })
        var order = {}
        for (var i = 0; i < pinned.length; i++) order[pinned[i]] = i
        var first = result.filter(function(c) { return order[c.id] !== undefined })
        first.sort(function(a, b) { return order[a.id] - order[b.id] })
        return first.concat(result.filter(function(c) { return order[c.id] === undefined }))
    }

    function togglePin(item) {
        if (!item) return
        var pin = pins.indexOf(item.id) < 0
        grid.keepPosition(function() { root.pins = backend.setPinned(item.id, pin) })
    }

    function askDelete(item) {
        // Otomatik koleksiyonlar silinemez (tüm kaydedilenleri kapsarlar)
        if (!item || item.type !== "MEDIA") return
        deleteDialog.collectionId = item.id
        deleteDialog.message = "\"" + item.name + "\" silinecek. İçindeki " + item.count
                + " gönderi kaydedilenlerinden de çıkarılacak. Bu işlem geri alınamaz."
        deleteDialog.open()
    }

    function switchTo(name) {
        if (switching || loggingOut || name === account) return
        switchBanner.text = ""
        backend.switchAccount(name)
    }

    function addAccount(name, message) {
        root.StackView.view.push("LoginPage.qml", {
            addMode: true, prefill: name || "", notice: message || ""
        })
    }

    function openCollection(item) {
        if (!item) return
        root.StackView.view.push("MediaPage.qml", {
            collectionId: item.id,
            collectionName: item.name,
            targets: root.openCollections.filter(function(c) {
                return c.type === "MEDIA" && c.id !== item.id
            })
        })
    }

    function reload() {
        loading = true
        errorBanner.text = ""
        noticeText = ""
        backend.loadCollections()
    }

    ConfirmDialog {
        id: deleteDialog
        property string collectionId: ""
        heading: "Koleksiyonu Sil"
        confirmText: "Sil"
        onAccepted: backend.deleteCollection(collectionId)
    }

    // Geçiş sürerken eski hesapta işlem yapılmasın
    Popup {
        id: switchingPopup
        parent: Overlay.overlay
        anchors.centerIn: parent
        modal: true
        dim: true
        closePolicy: Popup.NoAutoClose
        visible: root.switching && root.pageActive
        padding: 20

        background: Rectangle {
            color: Theme.cardBg
            radius: Theme.radius
            border.color: Theme.borderColor
        }

        contentItem: RowLayout {
            spacing: 12
            BusyIndicator { running: root.switching }
            Label {
                text: "@" + root.switchingTo + " hesabına geçiliyor…"
                textFormat: Text.PlainText
                color: Theme.textColor
            }
        }
    }

    ConfirmDialog {
        id: removeAccountDialog
        heading: "Hesabı Kaldır"
        message: "@" + root.account + " hesabının Instagram oturumu kapatılacak; "
                 + "bu bilgisayardaki oturumu ve kayıtlı şifresi silinecek. "
                 + "Diğer hesaplar kalır."
        confirmText: "Kaldır"
        onAccepted: {
            root.loggingOut = true
            backend.logout()
        }
    }

    Shortcut {
        sequences: [StandardKey.Refresh]
        enabled: root.pageActive && !root.loading && !root.loggingOut && !root.switching
        onActivated: root.reload()
    }
    Shortcut {
        sequence: "Ctrl+H"
        enabled: root.pageActive && !root.loading && !root.loggingOut
        onActivated: root.toggleReveal()
    }
    Shortcut {
        sequences: [StandardKey.Find]
        enabled: root.pageActive
        onActivated: searchField.forceActiveFocus(Qt.ShortcutFocusReason)
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Theme.pageMargin
        spacing: 12

        ErrorBanner {
            id: errorBanner
            onRetryClicked: root.reload()
        }

        // Geçiş hatası: açık hesapta kalınır
        ErrorBanner {
            id: switchBanner
            showRetry: false
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            visible: root.collections.length > 0

            TextField {
                id: searchField
                Layout.fillWidth: true
                Layout.preferredHeight: 40
                topPadding: 8
                bottomPadding: 8
                placeholderText: activeFocus || text.length > 0 ? "" : "Koleksiyon ara (Ctrl+F)"
                Accessible.name: "Koleksiyon ara"
                selectByMouse: true
                onTextChanged: root.query = text
                Keys.onEscapePressed: text = ""
            }
            ComboBox {
                Layout.preferredWidth: 200
                Layout.preferredHeight: 40
                model: ["Instagram sırası", "Ada göre", "Gönderi sayısı"]
                Accessible.name: "Sıralama"
                onActivated: function(index) { root.sortMode = index }
            }
        }

        Label {
            visible: root.noticeText.length > 0
            text: root.noticeText
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
            color: Theme.textMuted
            font.pixelSize: Theme.fontSmall
            Layout.fillWidth: true
            Accessible.role: Accessible.AlertMessage
            Accessible.name: text
        }

        BusyIndicator {
            running: visible
            visible: root.loading || root.loggingOut
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: 40
        }

        Label {
            id: emptyLabel
            visible: !root.loading && !root.loggingOut && root.visibleCollections.length === 0
                     && errorBanner.text.length === 0
            text: root.collections.length === 0
                  ? "Henüz koleksiyonun yok. Instagram'da bir gönderiyi koleksiyona kaydet, sonra yenile (F5)."
                  : root.openCollections.length === 0
                    ? "Koleksiyonların gizli. Üstteki göz düğmesiyle gösterebilirsin."
                  : "Aramanla eşleşen koleksiyon yok. Aramayı kısalt veya temizle."
            color: Theme.textMuted
            wrapMode: Text.Wrap
            horizontalAlignment: Text.AlignHCenter
            Layout.fillWidth: true
            Layout.topMargin: 40
        }

        KeyGrid {
            id: grid
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: !root.loading && !root.loggingOut
            minCellWidth: 220
            cellHeight: cellWidth - 12 + 64
            model: root.visibleCollections

            onActivated: function(index) { root.openCollection(root.visibleCollections[index]) }
            Keys.onDeletePressed: root.askDelete(root.visibleCollections[currentIndex])
            Keys.onPressed: function(event) {
                if (event.modifiers !== Qt.NoModifier) return
                if (event.key === Qt.Key_P) {
                    root.togglePin(root.visibleCollections[currentIndex])
                    event.accepted = true
                } else if (event.key === Qt.Key_H) {
                    root.toggleHidden(root.visibleCollections[currentIndex])
                    event.accepted = true
                }
            }

            delegate: Item {
                id: cell
                required property var modelData
                required property int index
                readonly property string coverUrl: root.covers[modelData.id] || modelData.cover
                readonly property bool pinned: root.pins.indexOf(modelData.id) >= 0
                readonly property bool concealable: root.hiddenIds.indexOf(modelData.id) >= 0

                width: grid.cellWidth
                height: grid.cellHeight

                Rectangle {
                    anchors.fill: parent
                    anchors.margins: 6
                    color: Theme.cardBg
                    radius: 4
                    border.color: cardHover.hovered ? Theme.scrollbarColor : Theme.borderColor

                    Accessible.role: Accessible.Button
                    Accessible.name: cell.modelData.name + ", " + cell.modelData.count + " gönderi"
                            + (cell.pinned ? ", sabitlenmiş" : "")
                            + (cell.concealable ? ", gizli" : "")
                    Accessible.onPressAction: root.openCollection(cell.modelData)

                    HoverHandler {
                        id: cardHover
                        cursorShape: Qt.PointingHandCursor
                    }

                    MouseArea {
                        anchors.fill: parent
                        onClicked: {
                            grid.currentIndex = cell.index
                            root.openCollection(cell.modelData)
                        }
                    }

                    Rectangle {
                        anchors.top: parent.top
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.margins: 1
                        height: parent.height - 64
                        color: Theme.placeholderBg
                        clip: true

                        Image {
                            id: coverImage
                            anchors.fill: parent
                            source: cell.coverUrl
                            fillMode: Image.PreserveAspectCrop
                            asynchronous: true
                            sourceSize.width: 480
                        }
                        Image {
                            anchors.centerIn: parent
                            visible: coverImage.status !== Image.Ready
                            source: Theme.icon("image")
                            sourceSize: Qt.size(40, 40)
                            opacity: 0.4
                        }

                        // Alt satırda ada yer kalsın diye gizleme kapağın üstünde
                        IconButton {
                            anchors.top: parent.top
                            anchors.right: parent.right
                            anchors.margins: 6
                            iconName: cell.concealable ? "eye" : "eye-off"
                            label: cell.concealable ? "Gizlemeyi kaldır (H)" : "Koleksiyonu gizle (H)"
                            icon.color: Theme.onDark
                            focusPolicy: Qt.NoFocus
                            background: Rectangle {
                                radius: width / 2
                                color: Theme.overlayBg
                            }
                            onClicked: root.toggleHidden(cell.modelData)
                        }
                    }

                    RowLayout {
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.bottom: parent.bottom
                        anchors.leftMargin: 12
                        anchors.rightMargin: 4
                        height: 62
                        spacing: 4

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2

                            Label {
                                text: cell.modelData.name
                                textFormat: Text.PlainText
                                font.pixelSize: Theme.fontBody
                                color: Theme.textColor
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                            Label {
                                // Otomatik koleksiyonlarda sayı bilgisi gelmeyebilir
                                readonly property bool hasCount: cell.modelData.type === "MEDIA"
                                        || cell.modelData.count > 0
                                visible: hasCount || cell.concealable
                                text: (hasCount ? cell.modelData.count + " gönderi" : "")
                                      + (cell.concealable ? (hasCount ? " · Gizli" : "Gizli") : "")
                                color: Theme.textMuted
                                font.pixelSize: Theme.fontSmall
                            }
                        }

                        IconButton {
                            iconName: cell.pinned ? "pin-filled" : "pin"
                            label: cell.pinned ? "Sabitlemeyi kaldır (P)" : "Başa sabitle (P)"
                            icon.color: cell.pinned ? Theme.primary : Theme.textMuted
                            focusPolicy: Qt.NoFocus
                            onClicked: root.togglePin(cell.modelData)
                        }

                        IconButton {
                            visible: cell.modelData.type === "MEDIA"
                            iconName: "trash"
                            label: "Koleksiyonu sil (Delete)"
                            icon.color: Theme.dangerColor
                            // Klavyede Delete tuşu kullanılır; Tab grid içinde takılmasın
                            focusPolicy: Qt.NoFocus
                            onClicked: root.askDelete(cell.modelData)
                        }
                    }

                    FocusRing {
                        visible: grid.activeFocus && cell.GridView.isCurrentItem
                    }
                }
            }
        }
    }

    Component.onCompleted: reload()

    Connections {
        target: backend
        function onAccountsChanged() { root.accountNames = backend.accounts() }
        function onSwitchStarted(name) {
            if (!root.pageActive) return
            switchBanner.text = ""
            root.switchingTo = name
            root.switching = true
        }
        function onSwitchFailed(name, message, needsPassword) {
            if (!root.switching) return
            root.switching = false
            if (needsPassword) root.addAccount(name, message)
            else switchBanner.text = "@" + name + " hesabına geçilemedi. " + message
        }
        function onCollectionsLoaded(list) {
            // Önce gizli liste: gizli kart bir an bile görünmesin
            root.hiddenIds = backend.loadHidden()
            root.pins = backend.loadPins()
            if (root.loading) {
                root.loading = false
                root.collections = list
                grid.currentIndex = list.length > 0 ? 0 : -1
                if (root.pageActive) grid.forceActiveFocus()
            } else {
                // Arka plan yenilemesi: kaydırma ve seçili kart yerinde kalsın
                grid.keepPosition(function() { root.collections = list })
            }

            var missing = list.filter(function(c) {
                if (c.cover.length > 0) return false
                if (c.type === "MEDIA") return c.count > 0
                return c.type === "ALL_MEDIA_AUTO_COLLECTION"
            }).map(function(c) { return c.id })
            if (missing.length > 0) backend.loadCovers(missing)
        }
        function onCollectionsFailed(message) {
            root.loading = false
            errorBanner.text = message
        }
        function onCoverLoaded(collectionId, url) {
            var next = Object.assign({}, root.covers)
            next[collectionId] = url
            root.covers = next
        }
        function onRemovalFinished(collectionId, summary) {
            if (summary.kind === "add") {
                // Hedefte zaten olan gönderiler bilinemez; sayıları sunucudan al
                if (summary.addedCount > 0) backend.loadCollections()
                return
            }
            if (!summary.deleted && summary.removedIds.length === 0) return
            grid.keepPosition(function() {
                if (summary.deleted) {
                    root.pins = backend.loadPins()
                    root.hiddenIds = backend.loadHidden()
                    root.collections = root.collections.filter(function(c) {
                        return c.id !== collectionId
                    })
                } else {
                    root.collections = root.collections.map(function(c) {
                        if (c.id !== collectionId) return c
                        return Object.assign({}, c,
                            { count: Math.max(0, c.count - summary.removedIds.length) })
                    })
                }
            })
        }
    }
}
