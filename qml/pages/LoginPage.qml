import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import ".."
import "../components"

Page {
    id: root
    property bool loginBusy: false
    property bool showPassword: false

    background: Rectangle { color: Theme.pageBg }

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
                text: "Instagram Koleksiyonlarım"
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
                text: "Kaydettiğin koleksiyonları yönet"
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

                    Label {
                        text: "Kullanıcı adı"
                        font.pixelSize: Theme.fontSmall
                        color: Theme.textColor
                    }
                    TextField {
                        id: user
                        text: envUsername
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
                            text: envPassword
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
                        text: "Beni hatırla"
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

                    ProgressBar {
                        visible: root.loginBusy
                        indeterminate: true
                        Layout.fillWidth: true
                    }

                    ErrorBanner {
                        id: errorBanner
                        showRetry: false
                    }
                }
            }
        }
    }

    Component.onCompleted: {
        // .env test bilgisi yoksa güvenli depodaki kayıtlı girişi dene
        if (envUsername.length === 0) {
            var creds = backend.loadSavedCredentials()
            user.text = creds[0]
            pass.text = creds[1]
            rememberCheck.checked = creds[2]
            // Açılışta tek deneme; hata olursa kullanıcı formdan devam eder.
            if (creds[2] && creds[0].length > 0 && creds[1].length > 0)
                Qt.callLater(root.submit)
        }
    }

    Connections {
        target: backend
        function onLoggedIn() {
            root.loginBusy = false
            root.showPassword = false
            root.StackView.view.push("CollectionsPage.qml")
        }
        function onLoginFailed(message) {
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
