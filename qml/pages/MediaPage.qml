import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import ".."
import "../components"
import "../dialogs"
import "../utils.js" as Utils

Page {
    id: root
    property string collectionId
    property string collectionName
    property var targets: []  // eklenebilecek diğer koleksiyonlar
    property bool loading: false      // henüz hiç gönderi gelmedi
    property bool loadingMore: false  // ilk sayfalar geldi, devamı iniyor
    readonly property bool complete: !loading && !loadingMore
    property bool partial: false  // eldeki liste yarıda kesilmiş bir yüklemeden
    property var medias: []
    property string query: ""
    property int sortMode: 0  // 0: Instagram sırası, 1: yeni paylaşım, 2: eski
    property string noticeText: ""
    property bool selectMode: false
    property var selected: ({})  // id -> true
    // Liste tamamlanmadan sıralanmaz: her yeni sayfa araya girip görünümü kaydırır.
    readonly property var visibleMedias: _filtered(medias, query, complete ? sortMode : 0)
    readonly property int selectedCount: Object.keys(selected).length
    readonly property bool pageActive: StackView.status === StackView.Active

    background: Rectangle { color: Theme.pageBg }

    header: AppToolBar {
        titleText: root.collectionName
        showBack: true
        onBackClicked: root.goBack()

        Button {
            id: selectButton
            text: root.selectMode ? "Bitti" : "Seç"
            flat: true
            enabled: root.complete && root.medias.length > 0
            onClicked: root.setSelectMode(!root.selectMode)
            Keys.onReturnPressed: clicked()
        }
        IconButton {
            id: folderButton
            iconName: "download"
            label: "İndirme klasörü"
            onClicked: folderMenu.open()

            Menu {
                id: folderMenu
                y: folderButton.height
                width: 320
                onAboutToShow: folderPathItem.text = backend.downloadFolder()

                MenuItem {
                    id: folderPathItem
                    enabled: false
                    // Uzun yolun sonu (klasör adı) görünür kalsın
                    contentItem: Label {
                        text: folderPathItem.text
                        textFormat: Text.PlainText
                        elide: Text.ElideMiddle
                        verticalAlignment: Text.AlignVCenter
                        color: Theme.textMuted
                        font.pixelSize: Theme.fontSmall
                    }
                }
                MenuItem {
                    text: "Klasörü aç"
                    onTriggered: root.openFolder()
                }
                MenuItem {
                    text: "Klasörü değiştir"
                    onTriggered: folderDialog.open()
                }
            }
        }
        IconButton {
            iconName: "refresh"
            label: "Yenile (F5)"
            enabled: root.complete
            onClicked: root.reload()
        }
    }

    function _filtered(list, text, mode) {
        var needle = Utils.fold(text.trim())
        var result = needle.length === 0 ? list : list.filter(function(m) {
            return Utils.fold(m.caption).indexOf(needle) >= 0
                    || Utils.fold(m.username).indexOf(needle) >= 0
        })
        if (mode === 0) return result
        return result.slice().sort(function(a, b) {
            return mode === 1 ? b.takenAt - a.takenAt : a.takenAt - b.takenAt
        })
    }

    // Yalnızca görünen gönderiler seçili kalabilir: gizli bir gönderi
    // fark edilmeden çıkarılmasın.
    onVisibleMediasChanged: {
        var next = {}
        visibleMedias.forEach(function(m) { if (selected[m.id]) next[m.id] = true })
        selected = next
        syncRows()
    }

    // Grid modeli yalnızca kimlik tutar, veriyi delegate visibleMedias'tan
    // okur. Yeni sayfa sona eklenir; böylece kaydırma konumu ve yüklenmiş
    // görseller korunur. Diğer değişikliklerde model yeniden kurulur.
    function syncRows() {
        var list = visibleMedias
        var appendOnly = rows.count <= list.length
        for (var i = 0; appendOnly && i < rows.count; i++)
            appendOnly = rows.get(i).mediaId === list[i].id
        if (!appendOnly) rows.clear()
        // Tek ekleme: satır satır eklemek binlerce gönderide arayüzü bekletir.
        var added = []
        for (var j = rows.count; j < list.length; j++)
            added.push({ mediaId: list[j].id })
        if (added.length > 0) rows.append(added)
        if (grid.currentIndex < 0 && rows.count > 0) grid.currentIndex = 0
    }

    ListModel { id: rows }

    // Ekrandaki sırayla indirilir
    function downloadSelected() {
        backend.downloadMedias(visibleMedias.filter(function(m) {
            return selected[m.id] === true
        }), collectionId)
    }

    function openFolder() {
        noticeText = backend.openDownloadFolder()
    }

    function setSelectMode(on) {
        selectMode = on
        if (!on) selected = ({})
        grid.forceActiveFocus()
    }

    function toggle(id) {
        var next = Object.assign({}, selected)
        if (next[id]) delete next[id]
        else next[id] = true
        selected = next
    }

    function selectAll() {
        // Eksik listede "tümü" yanıltıcı olur
        if (!complete) return
        var next = {}
        visibleMedias.forEach(function(m) { next[m.id] = true })
        selectMode = true
        selected = next
    }

    function focusGrid() {
        if (pageActive && !previewDialog.visible) grid.forceActiveFocus()
    }

    function activate(index) {
        var item = visibleMedias[index]
        if (!item) return
        if (selectMode) toggle(item.id)
        else previewDialog.showFor(item)
    }

    function goBack() {
        backend.cancelMediaLoad()
        root.StackView.view.pop()
    }

    function reload() {
        loading = true
        loadingMore = false
        errorBanner.text = ""
        noticeText = ""
        backend.loadMedias(collectionId)
    }

    PreviewDialog {
        id: previewDialog
        anchors.centerIn: parent
        collectionId: root.collectionId
        canRemove: root.complete
    }

    ConfirmDialog {
        id: bulkDialog
        heading: "Gönderileri Çıkar"
        confirmText: "Çıkar"
        onAccepted: backend.unsaveMedias(Object.keys(root.selected), root.collectionId)
    }

    FolderDialog {
        id: folderDialog
        title: "İndirme klasörünü seç"
        onAccepted: root.noticeText = "İndirme klasörü: "
                    + backend.setDownloadFolder(selectedFolder.toString())
    }

    CollectionPickerDialog {
        id: pickerDialog
        collections: root.targets
        postCount: root.selectedCount
        onPicked: function(targetId) {
            backend.addMedias(Object.keys(root.selected), root.collectionId, targetId)
        }
    }

    Shortcut {
        sequence: "Alt+Left"
        enabled: root.pageActive && !previewDialog.visible && !bulkDialog.visible
                 && !pickerDialog.visible
        onActivated: root.goBack()
    }
    Shortcut {
        sequence: "Escape"
        enabled: root.pageActive && root.selectMode && !bulkDialog.visible
                 && !pickerDialog.visible
                 && !previewDialog.visible && !searchField.activeFocus
        onActivated: root.setSelectMode(false)
    }
    Shortcut {
        sequences: [StandardKey.Refresh]
        enabled: root.pageActive && root.complete && !previewDialog.visible
        onActivated: root.reload()
    }
    Shortcut {
        sequences: [StandardKey.Find]
        enabled: root.pageActive && !previewDialog.visible
        onActivated: searchField.forceActiveFocus(Qt.ShortcutFocusReason)
    }

    footer: ToolBar {
        visible: root.selectMode
        implicitHeight: visible ? 56 : 0
        background: Rectangle {
            color: Theme.cardBg
            border.color: Theme.borderColor
        }

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: Theme.pageMargin
            anchors.rightMargin: Theme.pageMargin
            spacing: 8

            Label {
                text: root.selectedCount + " seçildi"
                color: Theme.textColor
                Layout.fillWidth: true
            }
            Button {
                text: "Tümünü seç"
                flat: true
                onClicked: root.selectAll()
                Keys.onReturnPressed: clicked()
            }
            Button {
                id: downloadSelectedButton
                text: "İndir"
                flat: true
                enabled: root.selectedCount > 0
                onClicked: root.downloadSelected()
                Keys.onReturnPressed: clicked()
            }
            Button {
                id: addButton
                // Dar pencerede çubuk sığsın
                text: root.width < 760 ? "Ekle" : "Koleksiyona ekle"
                Accessible.name: "Koleksiyona ekle"
                flat: true
                visible: root.targets.length > 0
                enabled: root.selectedCount > 0
                onClicked: pickerDialog.open()
                Keys.onReturnPressed: clicked()
            }
            Button {
                text: "Çıkar"
                highlighted: true
                enabled: root.selectedCount > 0
                onClicked: {
                    bulkDialog.message = root.selectedCount
                            + " gönderi tüm kaydedilenlerinden ve koleksiyonlarından çıkarılacak. Bu işlem geri alınamaz."
                    bulkDialog.open()
                }
                Keys.onReturnPressed: clicked()
            }
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Theme.pageMargin
        spacing: 12

        ErrorBanner {
            id: errorBanner
            onRetryClicked: root.reload()
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            visible: root.medias.length > 0

            TextField {
                id: searchField
                Layout.fillWidth: true
                Layout.preferredHeight: 40
                topPadding: 8
                bottomPadding: 8
                placeholderText: activeFocus || text.length > 0
                                 ? "" : "Açıklama veya hesap ara (Ctrl+F)"
                Accessible.name: "Açıklama veya hesap ara"
                selectByMouse: true
                onTextChanged: root.query = text
                Keys.onEscapePressed: text = ""
            }
            ComboBox {
                id: sortBox
                Layout.preferredWidth: 230
                Layout.preferredHeight: 40
                enabled: root.complete
                model: ["Instagram sırası", "Paylaşım: yeniden eskiye",
                        "Paylaşım: eskiden yeniye"]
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
        }

        RowLayout {
            visible: root.loadingMore
            Layout.fillWidth: true
            spacing: 8

            BusyIndicator {
                running: root.loadingMore
                implicitWidth: 24
                implicitHeight: 24
            }
            Label {
                text: "Yükleniyor… " + root.medias.length + " gönderi"
                color: Theme.textMuted
                font.pixelSize: Theme.fontSmall
                Layout.fillWidth: true
            }
        }

        BusyIndicator {
            running: root.loading
            visible: root.loading
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: 40
        }

        Label {
            visible: !root.loading && root.visibleMedias.length === 0 && errorBanner.text.length === 0
            text: root.medias.length === 0
                  ? "Bu koleksiyonda gönderi yok. Instagram'da gönderi ekledikten sonra yenile (F5)."
                  : root.loadingMore
                    ? "Gelen gönderilerde henüz eşleşme yok. Yükleme sürüyor."
                    : "Aramanla eşleşen gönderi yok. Aramayı kısalt veya temizle."
            color: Theme.textMuted
            wrapMode: Text.Wrap
            horizontalAlignment: Text.AlignHCenter
            Layout.fillWidth: true
            Layout.topMargin: 40
        }

        // Instagram'daki gibi kare köşeli kutucuklardan oluşan grid; detay ve
        // aksiyonlar (tarayıcıda aç / çıkar) tıklanınca açılan önizlemede.
        KeyGrid {
            id: grid
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: !root.loading
            model: rows
            // Instagram'ın azami gönderi oranı 4:5; çoğu gönderi bu civarda
            // olduğundan 9:16 yerine bu oran kullanılınca kırpma çok azalır.
            cellHeight: cellWidth * 5 / 4

            onActivated: function(index) { root.activate(index) }
            Keys.onPressed: function(event) {
                if (event.matches(StandardKey.SelectAll)) {
                    root.selectAll()
                    event.accepted = true
                }
            }

            delegate: Item {
                id: cell
                required property int index
                // Model yeniden kurulurken dizin kısa süre listenin dışında kalabilir
                readonly property var media: root.visibleMedias[index]
                        || ({ id: "", caption: "", username: "", thumbnail: "",
                              mediaType: 1 })
                readonly property bool checked: root.selected[media.id] === true
                readonly property string kind: media.mediaType === 2 ? "Video"
                        : media.mediaType === 8 ? "Çoklu gönderi" : "Fotoğraf"

                width: grid.cellWidth
                height: grid.cellHeight

                Rectangle {
                    anchors.fill: parent
                    anchors.margins: 3
                    color: Theme.placeholderBg
                    clip: true

                    Accessible.role: root.selectMode ? Accessible.CheckBox : Accessible.Button
                    Accessible.name: cell.kind
                            + (cell.media.username ? " @" + cell.media.username : "") + ": "
                            + (cell.media.caption.slice(0, 80) || "açıklama yok")
                    Accessible.checked: cell.checked
                    Accessible.onPressAction: root.activate(cell.index)

                    Image {
                        id: thumb
                        anchors.fill: parent
                        source: cell.media.thumbnail
                        fillMode: Image.PreserveAspectCrop
                        asynchronous: true
                        sourceSize.width: 600

                        BusyIndicator {
                            anchors.centerIn: parent
                            running: thumb.status === Image.Loading
                            visible: running
                        }

                        Image {
                            anchors.centerIn: parent
                            source: Theme.icon("image")
                            sourceSize: Qt.size(40, 40)
                            opacity: 0.4
                            visible: thumb.status === Image.Error
                                     || cell.media.thumbnail.length === 0
                        }
                    }

                    Rectangle {
                        visible: cell.media.mediaType === 2 || cell.media.mediaType === 8
                        anchors.top: parent.top
                        anchors.right: parent.right
                        anchors.margins: 6
                        width: 28
                        height: 28
                        radius: 14
                        color: Theme.overlayBg

                        Image {
                            anchors.centerIn: parent
                            source: Theme.icon(cell.media.mediaType === 2
                                               ? "play-light" : "carousel-light")
                            sourceSize: Qt.size(16, 16)
                        }
                    }

                    Rectangle {
                        anchors.fill: parent
                        visible: cell.checked
                        color: Theme.selectedTint
                    }

                    Rectangle {
                        visible: root.selectMode
                        anchors.top: parent.top
                        anchors.left: parent.left
                        anchors.margins: 8
                        width: 28
                        height: 28
                        radius: 14
                        color: cell.checked ? Theme.primary : Theme.overlayBg
                        border.color: Theme.onDark
                        border.width: 2

                        Image {
                            anchors.centerIn: parent
                            visible: cell.checked
                            source: Theme.icon("check-light")
                            sourceSize: Qt.size(18, 18)
                        }
                    }

                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            grid.currentIndex = cell.index
                            root.activate(cell.index)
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
        function onMediasPage(collectionId, page) {
            if (collectionId !== root.collectionId) return
            if (!root.loading) {
                root.medias = root.medias.concat(page)
                return
            }
            root.loading = false
            root.loadingMore = true
            root.partial = false
            root.medias = page
            grid.currentIndex = 0
            root.focusGrid()
        }
        function onMediasLoaded(collectionId, list) {
            if (collectionId !== root.collectionId) return
            var first = root.loading
            root.loading = false
            root.loadingMore = false
            root.partial = false
            root.medias = list
            if (first) {
                grid.currentIndex = root.visibleMedias.length > 0 ? 0 : -1
                root.focusGrid()
            }
        }
        function onMediasFailed(collectionId, message) {
            if (collectionId !== root.collectionId) return
            if (root.loadingMore) root.partial = true
            root.loading = false
            root.loadingMore = false
            errorBanner.text = root.partial ? "Liste eksik yüklendi. " + message : message
        }
        function onRemovalFinished(collectionId, summary) {
            if (collectionId !== root.collectionId) return
            if (summary.removedIds.length > 0) {
                // Listeyi yeniden indirmeden güncelle, kaydırma konumunu koru
                var gone = {}
                summary.removedIds.forEach(function(id) { gone[id] = true })
                grid.keepPosition(function() {
                    root.medias = root.medias.filter(function(m) {
                        return gone[m.id] !== true
                    })
                })
            }
            if (summary.success) root.setSelectMode(false)
        }
    }
}
