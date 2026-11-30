import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import ".."
import "../components"

Page {
    id: root
    property bool loginBusy: false
    property bool showPassword: false
    // Koleksiyonların üstünde açılan "Hesap ekle" / yeniden bağlanma ekranı
    property bool addMode: false
    property string prefill: ""
    property string notice: ""
    property var savedAccounts: backend.accounts()
    readonly property bool pageActive: StackView.status === StackView.Active

    background: Rectangle { color: Theme.pageBg }

    function switchTo(name) {
        if (loginBusy) return
        errorBanner.text = ""
        backend.switchAccount(name)
    }

    function cancel() {
        if (addMode && !loginBusy) root.StackView.view.pop()
    }

    Shortcut {
        sequence: "Escape"
        enabled: root.addMode && root.pageActive
        onActivated: root.cancel()
    }

    function submit() {
        if (loginBusy) return
        errorBanner.text = ""
        loginBusy = true
        backend.login(user.text, pass.text, rememberCheck.checked)
    }

    // Küçük pencerede hata bandı açılınca form kaydırılabilsin
    Flickable {
        anchors.fill: parent
        contentWidth: width
        contentHeight: Math.max(height, form.implicitHeight + 32)
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: AppScrollBar {}

        ColumnLayout {
            id: form
            width: Math.min(360, root.width - 48)
            x: (root.width - width) / 2
            y: Math.max(16, (root.height - implicitHeight) / 2)
            spacing: 0

            Label {
                text: root.addMode ? "Hesap Ekle" : "Instagram Koleksiyonlarım"
                font.pixelSize: Theme.fontTitle
                font.bold: true
                color: Theme.textColor
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.Wrap
                Layout.fillWidth: true
                Layout.bottomMargin: 4
                Accessible.role: Accessible.Heading
            }

            Label {
                text: root.addMode ? "Diğer hesapların açık kalır"
                                   : "Kaydettiğin koleksiyonları yönet"
                color: Theme.textMuted
                font.pixelSize: Theme.fontSmall
                horizontalAlignment: Text.AlignHCenter
                Layout.fillWidth: true
                Layout.bottomMargin: 20
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: card.implicitHeight + 32
                color: Theme.cardBg
                radius: Theme.radius
                border.color: Theme.borderColor

                ColumnLayout {
                    id: card
                    anchors.fill: parent
                    anchors.margins: 16
                    spacing: 6

                    // En üstte: uzun formda alttaki hata ekran dışında kalıyordu
                    ErrorBanner {
                        id: errorBanner
                        showRetry: false
                    }

                    Label {
                        visible: accountList.visible
                        text: "Kayıtlı hesaplar"
                        font.pixelSize: Theme.fontSmall
                        color: Theme.textColor
                    }
                    ColumnLayout {
                        id: accountList
                        visible: !root.addMode && root.savedAccounts.length > 0
                        Layout.fillWidth: true
                        Layout.bottomMargin: 10
                        spacing: 0

                        Repeater {
                            model: root.savedAccounts
                            delegate: Button {
                                required property string modelData
                                Layout.fillWidth: true
                                text: "@" + modelData
                                enabled: !root.loginBusy
                                onClicked: root.switchTo(modelData)
                                Keys.onReturnPressed: clicked()
                                Accessible.name: modelData + " hesabını aç"
                            }
                        }
                    }

                    Label {
                        text: "Kullanıcı adı"
                        font.pixelSize: Theme.fontSmall
                        color: Theme.textColor
                    }
                    TextField {
                        id: user
                        text: root.addMode ? root.prefill : envUsername
                        Layout.fillWidth: true
                        Layout.preferredHeight: 44
                        Layout.bottomMargin: 6
                        selectByMouse: true
                        focus: true
                        Accessible.name: "Kullanıcı adı"
                        onAccepted: pass.forceActiveFocus(Qt.TabFocusReason)
                    }

                    Label {
                        text: "Şifre"
                        font.pixelSize: Theme.fontSmall
                        color: Theme.textColor
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 4

                        TextField {
                            id: pass
                            text: root.addMode ? "" : envPassword
                            echoMode: root.showPassword ? TextInput.Normal : TextInput.Password
                            Layout.fillWidth: true
                            Layout.preferredHeight: 44
                            selectByMouse: true
                            Accessible.name: "Şifre"
                            onAccepted: root.submit()
                        }
                        IconButton {
                            iconName: root.showPassword ? "eye-off" : "eye"
                            label: root.showPassword ? "Şifreyi gizle" : "Şifreyi göster"
                            onClicked: root.showPassword = !root.showPassword
                        }
                    }

                    CheckBox {
                        id: rememberCheck
                        text: "Şifreyi hatırla"
                        ToolTip.visible: hovered || visualFocus
                        ToolTip.delay: 500
                        ToolTip.text: "Oturum süresi dolarsa şifre yeniden sorulmaz"
                        Layout.fillWidth: true
                    }

                    Button {
                        text: root.loginBusy ? "Giriş yapılıyor…" : "Giriş Yap"
                        enabled: !root.loginBusy
                        highlighted: true
                        Layout.fillWidth: true
                        onClicked: root.submit()
                        Keys.onReturnPressed: root.submit()
                        Keys.onEnterPressed: root.submit()
                    }

                    Button {
                        visible: root.addMode
                        text: "Vazgeç"
                        flat: true
                        enabled: !root.loginBusy
                        Layout.fillWidth: true
                        onClicked: root.cancel()
                        Keys.onReturnPressed: clicked()
                    }

                    ProgressBar {
                        visible: root.loginBusy
                        indeterminate: true
                        Layout.fillWidth: true
                    }
                }
            }
        }
    }

    Component.onCompleted: {
        errorBanner.text = notice
        if (addMode) {
            (prefill.length > 0 ? pass : user).forceActiveFocus(Qt.TabFocusReason)
            return
        }
        // Açılışta son hesap için tek deneme. .env bilgisi varsa yalnızca
        // form dolar.
        var last = backend.lastAccount()
        if (envUsername.length === 0 && last.length > 0)
            Qt.callLater(root.switchTo, last)
    }

    Connections {
        target: backend
        function onAccountsChanged() { root.savedAccounts = backend.accounts() }
        function onSwitchStarted(name) {
            if (!root.pageActive) return
            root.loginBusy = true
            errorBanner.text = ""
        }
        function onSwitchFailed(name, message, needsPassword) {
            if (!root.pageActive) return
            root.loginBusy = false
            errorBanner.text = "@" + name + ": " + message
            if (needsPassword) {
                user.text = name
                pass.text = ""
                pass.forceActiveFocus(Qt.TabFocusReason)
            }
        }
        function onLoggedIn() {
            root.loginBusy = false
            root.showPassword = false
        }
        function onLoginFailed(message) {
            // Alttaki sayfa, üstteki ekranın hatasını göstermez
            if (!root.loginBusy) return
            root.loginBusy = false
            errorBanner.text = message
        }
        function onLoggedOut() {
            user.text = ""
            pass.text = ""
            rememberCheck.checked = false
            errorBanner.text = ""
        }
    }
}
