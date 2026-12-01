import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import ".."
import "../components"

// Gönderi önizlemesi: medya solda tam boyutta (kırpılmadan, orijinal
// çözünürlükte), açıklama ve aksiyonlar sağda ayrı bir panelde gösterilir.
// Not: Popup açılmadan önce Window attached property güvenilir çözülmez,
// bu yüzden boyut için (Overlay'e yeniden ebeveynlenmeden önceki) parent
// referans alınır.
Dialog {
    id: root
    title: "Gönderi Önizleme"
    modal: true
    focus: true

    // Manuel x/y ile sağ üst köşeye konumlamak Popup'ın kendi padding/başlık
    // alanına göre kaymaya yol açıyordu; bunun yerine X butonu Dialog'un
    // kendi header'ının bir parçası yapılır, böylece her zaman gerçek sağ
    // üst köşede kalır.
    header: Item {
        implicitHeight: headerRow.implicitHeight + 24

        RowLayout {
            id: headerRow
            anchors.fill: parent
            anchors.margins: 16
            spacing: 8

            Label {
                text: root.title
                font.pixelSize: Theme.fontHeading
                Layout.fillWidth: true
            }

            IconButton {
                iconName: "close"
                label: "Kapat (Esc)"
                onClicked: root.close()
            }
        }
    }

    // Reels/video neredeyse hep dikey (9:16); fotoğraf ve carousel gönderileri
    // ise Instagram'ın azami oranı olan 4:5'e (veya daha geniş/kareye) daha
    // yakındır. Videoyu dar tutup yatay siyah boşluğu önlerken, foto/carousel
    // içeriğini fazla daraltıp küçültmemek (okunaksız hale getirmemek) için
    // medya tipine göre farklı oran kullanılır.
    readonly property real aspectRatio: mediaType === 2 ? (9 / 16) : (4 / 5)
    readonly property real availablePanelHeight: Math.min(680, (parent ? parent.height : 720) - 132)
    readonly property real sidePanelWidth: 300
    readonly property real mediaWidth: Math.min(
        availablePanelHeight * aspectRatio,
        (parent ? parent.width : 1000) - 40 - sidePanelWidth - 48
    )

    width: Math.min(mediaWidth + sidePanelWidth + 48, (parent ? parent.width : 1000) - 40)
    height: availablePanelHeight + 100

    property string previewUrl: ""
    property string videoUrl: ""
    property int mediaType: 1
    property var resources: []
    property string permalink: ""
    property string caption: ""
    property string username: ""
    property string mediaId: ""
    property string collectionId: ""
    property bool canRemove: true  // liste yüklenirken çıkarma kapalı
    property var media: null  // açık gönderinin tüm verisi (indirme için)
    property bool downloading: false
    property string downloadMessage: ""
    property bool downloadFailed: false
    readonly property bool downloadReady: !downloading
    property string ocrResult: ""
    property bool ocrBusy: false
    property bool isAreaOcr: false
    property bool frameCapturing: false  // video karesi yakalanıp gösterilirken
    // Yalnızca bu numarayla gelen OCR sonucu kabul edilir.
    property int ocrRequest: 0
    // Alçak pencerede yan panel diyaloga sığsın
    readonly property bool compact: availablePanelHeight < 440
    // Alçak pencerede OCR alanı açıklamanın yerini alır; yoksa panel taşar
    readonly property bool captionHidden: compact && (ocrBusy || ocrResult.length > 0)

    function _newRequest() {
        ocrRequest = Math.floor(Math.random() * 1000000000) + 1
        return ocrRequest
    }

    onOpened: viewer.forceActiveFocus()

    onClosed: {
        // Diyalog kapanınca kaynakları boşalt (arka planda ses/video akmasın)
        previewUrl = ""
        videoUrl = ""
        resources = []
        media = null
        ocrResult = ""
        ocrBusy = false
        isAreaOcr = false
        frameCapturing = false
        ocrRequest = 0
        viewer.selectionMode = false
    }

    function showFor(item) {
        media = item
        downloading = backend.isDownloading(item.id)
        downloadMessage = ""
        downloadFailed = false
        previewUrl = item.preview
        videoUrl = item.videoUrl
        mediaType = item.mediaType
        resources = item.resources
        permalink = item.permalink
        caption = item.caption
        username = item.username || ""
        mediaId = item.id
        ocrResult = ""
        ocrBusy = false
        isAreaOcr = false
        frameCapturing = false
        ocrRequest = 0
        viewer.selectionMode = false
        open()
    }

    function download() {
        if (!media || downloading) return
        downloading = true
        downloadMessage = ""
        downloadFailed = false
        backend.downloadMedia(media)
    }

    function openFolder() {
        var error = backend.openDownloadFolder()
        if (error.length === 0) return
        downloadMessage = error
        downloadFailed = true
    }

    // Görsel varsa tamamını, yoksa (video) o an duraklatılmış kareyi tarar.
    // Hangi kaynağın kullanılacağına TIKLAMA ANINDA karar verilir; veri
    // katmanındaki olası eksiklere karşı viewer'ın gerçekten yüklediği
    // kaynağı da yedek olarak dener (bestImageUrl/bestVideoUrl).
    function runAutoOcr() {
        viewer.selectionMode = false
        var img = viewer.bestImageUrl()
        if (img.length > 0) {
            isAreaOcr = false
            ocrBusy = true
            ocrResult = ""
            ocrBridge.recognizeTextInRegion(_newRequest(), img, 0.0, 0.0, 1.0, 1.0)
            return
        }
        var vid = viewer.bestVideoUrl()
        if (vid.length > 0) {
            viewer.pauseActiveVideo()
            isAreaOcr = false
            ocrBusy = true
            ocrResult = ""
            ocrBridge.recognizeTextInVideoFrame(_newRequest(), vid, viewer.currentVideoPositionMs / 1000.0)
            return
        }
        ocrResult = "Taranacak bir görsel/video bulunamadı."
    }

    ConfirmDialog {
        id: unsaveConfirmDialog
        heading: "Gönderiyi Çıkar"
        message: "Bu gönderi tüm kaydedilenlerinden ve koleksiyonlarından çıkarılacak. Bu işlem geri alınamaz."
        confirmText: "Çıkar"
        onAccepted: {
            var mediaId = root.mediaId
            root.close()
            backend.unsaveMedias([mediaId], root.collectionId)
        }
    }

    Connections {
        target: backend
        // İndirme sürerken başka gönderiye geçilmiş olabilir
        function onDownloadFinished(mediaId, ok, message) {
            if (mediaId !== root.mediaId) return
            root.downloading = false
            root.downloadFailed = !ok
            root.downloadMessage = message
        }
    }

    Connections {
        target: ocrBridge
        function onTextRecognized(requestId, text) {
            if (requestId !== root.ocrRequest) return
            root.ocrBusy = false
            root.ocrResult = text
        }
        function onVideoFrameCaptured(requestId, path) {
            if (requestId !== root.ocrRequest) return
            root.frameCapturing = false
            viewer.capturedFrameUrl = path
            viewer.selectionMode = true
        }
        function onOcrFailed(requestId, message) {
            if (requestId !== root.ocrRequest) return
            var prefix = root.frameCapturing ? "Kare yakalanamadı: " : "Metin tanınamadı: "
            root.frameCapturing = false
            root.ocrBusy = false
            root.ocrResult = prefix + message
        }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 16

        MediaViewer {
            id: viewer
            Layout.fillHeight: true
            Layout.preferredWidth: root.mediaWidth
            radius: 8
            active: root.visible
            mediaType: root.mediaType
            photoUrl: root.previewUrl
            videoUrl: root.videoUrl
            resources: root.resources

            onRegionSelected: function(sourceUrl, nx, ny, nw, nh) {
                root.isAreaOcr = true
                root.ocrBusy = true
                root.ocrResult = ""
                ocrBridge.recognizeTextInRegion(root._newRequest(), sourceUrl, nx, ny, nw, nh)
            }

            onInvalidRegionSelected: function() {
                root.ocrResult = "Geçersiz seçim: Doğrudan görsel veya video üzerindeki metin alanını fare ile sürükleyerek seç."
            }
        }

        ColumnLayout {
            Layout.preferredWidth: root.sidePanelWidth
            Layout.fillHeight: true
            spacing: root.compact ? 2 : 12

            RowLayout {
                visible: !root.captionHidden
                Layout.fillWidth: true
                spacing: 8

                Label {
                    text: root.username.length > 0 ? "@" + root.username : "Açıklama"
                    textFormat: Text.PlainText
                    elide: Text.ElideRight
                    font.bold: true
                    font.pixelSize: Theme.fontSmall
                    color: Theme.textMuted
                    Layout.fillWidth: true
                }

                IconButton {
                    iconName: "copy"
                    label: "Açıklamayı kopyala"
                    enabled: root.caption.length > 0
                    onClicked: {
                        captionEdit.selectAll()
                        captionEdit.copy()
                        captionEdit.deselect()
                    }
                }
            }

            ScrollView {
                id: captionScroll
                visible: !root.captionHidden
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumHeight: 32
                clip: true
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

                TextEdit {
                    id: captionEdit
                    // Genişlik doğrudan ScrollView'a bağlanır (parent.width
                    // burada dairesel/tanımsız kalıp yatay taşmaya yol açardı)
                    width: captionScroll.availableWidth
                    text: root.caption.length > 0 ? root.caption : "(Açıklama yok)"
                    wrapMode: Text.Wrap
                    textFormat: TextEdit.PlainText
                    color: root.caption.length > 0 ? Theme.textColor : Theme.textMuted
                    readOnly: true
                    selectByMouse: true
                    persistentSelection: true
                }
            }

            // OCR: her zaman tıklanabilir (gönderide görünen içeriğin veri
            // katmanı bazen eksik/gecikmeli olabilir; buton bu yüzden asla
            // kilitlenmez). Metin bulunamazsa backend zaten "bulunamadı" der.
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0

                Button {
                    Layout.preferredHeight: root.compact ? 38 : implicitHeight
                    text: (root.ocrBusy && !root.isAreaOcr) ? "Taranıyor…" : "Otomatik Tara (OCR)"
                    Layout.fillWidth: true
                    enabled: !root.ocrBusy && !root.frameCapturing
                    onClicked: root.runAutoOcr()
                }

                Button {
                    Layout.preferredHeight: root.compact ? 38 : implicitHeight
                    text: {
                        if (root.frameCapturing) return "Kare yakalanıyor…"
                        if (root.ocrBusy && root.isAreaOcr) return "Alan taranıyor…"
                        if (viewer.selectionMode) return "İptal"
                        return "Alan Seçerek Tara"
                    }
                    Layout.fillWidth: true
                    enabled: !root.ocrBusy && !root.frameCapturing
                    onClicked: {
                        if (viewer.selectionMode) {
                            viewer.selectionMode = false
                            return
                        }
                        var img = viewer.bestImageUrl()
                        if (img.length > 0) {
                            // Fotoğraf/carousel-foto: doğrudan üzerinde seçim yapılır.
                            viewer.selectionMode = true
                            return
                        }
                        var vid = viewer.bestVideoUrl()
                        if (vid.length === 0) {
                            root.ocrResult = "Taranacak bir görsel/video bulunamadı."
                            return
                        }
                        // Video: canlı görüntü üzerinde piksel-doğru seçim yapılamaz;
                        // önce mevcut kareyi yakalayıp durağan görsel olarak göster.
                        viewer.pauseActiveVideo()
                        root.frameCapturing = true
                        root.ocrResult = ""
                        ocrBridge.captureVideoFrame(root._newRequest(), vid, viewer.currentVideoPositionMs / 1000.0)
                    }
                }
            }

            RowLayout {
                visible: root.ocrBusy
                Layout.fillWidth: true
                spacing: 8

                BusyIndicator {
                    running: root.ocrBusy
                    implicitWidth: 24
                    implicitHeight: 24
                }

                Label {
                    text: root.isAreaOcr ? "Seçilen alan taranıyor…" : "Görsel taranıyor…"
                    color: Theme.primary
                    font.pixelSize: Theme.fontSmall
                    Layout.fillWidth: true
                }
            }

            RowLayout {
                visible: root.ocrResult.length > 0 && !root.ocrBusy
                Layout.fillWidth: true
                spacing: 8

                Label {
                    text: "Tanınan Metin"
                    font.bold: true
                    font.pixelSize: Theme.fontSmall
                    color: Theme.textMuted
                    Layout.fillWidth: true
                }

                IconButton {
                    iconName: "copy"
                    label: "Tanınan metni kopyala"
                    onClicked: {
                        ocrResultEdit.selectAll()
                        ocrResultEdit.copy()
                        ocrResultEdit.deselect()
                    }
                }
            }

            ScrollView {
                id: ocrScroll
                visible: root.ocrResult.length > 0 && !root.ocrBusy
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumHeight: 32
                Layout.preferredHeight: 110
                Layout.maximumHeight: 110
                clip: true
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

                TextEdit {
                    id: ocrResultEdit
                    width: ocrScroll.availableWidth
                    text: root.ocrResult
                    wrapMode: Text.Wrap
                    textFormat: TextEdit.PlainText
                    color: Theme.textColor
                    readOnly: true
                    selectByMouse: true
                    persistentSelection: true
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0

                Button {
                    id: downloadButton
                    text: root.downloading ? "İndiriliyor…" : "İndir"
                    highlighted: true
                    Layout.fillWidth: true
                    Layout.preferredHeight: root.compact ? 38 : implicitHeight
                    enabled: root.downloadReady
                    onClicked: root.download()
                }

                RowLayout {
                    visible: root.downloadMessage.length > 0
                    Layout.fillWidth: true
                    spacing: 8

                    Label {
                        text: root.downloadMessage
                        textFormat: Text.PlainText
                        wrapMode: Text.Wrap
                        font.pixelSize: Theme.fontSmall
                        color: root.downloadFailed ? Theme.dangerColor : Theme.textColor
                        Layout.fillWidth: true
                    }

                    Button {
                        id: openFolderButton
                        text: "Klasörü aç"
                        flat: true
                        Layout.preferredHeight: root.compact ? 32 : implicitHeight
                        visible: !root.downloadFailed
                        onClicked: root.openFolder()
                    }
                }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 8

                Button {
                    text: "Instagram'da Aç"
                    Layout.fillWidth: true
                    Layout.preferredHeight: root.compact ? 38 : implicitHeight
                    onClicked: Qt.openUrlExternally(root.permalink)
                }

                Button {
                    text: "Çıkar"
                    flat: true
                    Layout.preferredHeight: root.compact ? 38 : implicitHeight
                    Material.foreground: Theme.dangerColor
                    enabled: root.canRemove
                    onClicked: unsaveConfirmDialog.open()
                }
            }
        }
    }
}
