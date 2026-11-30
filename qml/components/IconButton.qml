import QtQuick
import QtQuick.Controls
import ".."

// Yalnızca ikonlu düğme: etiket hem ipucu hem erişilebilir ad olarak kullanılır.
ToolButton {
    property string iconName: ""
    property string label: ""

    icon.source: iconName.length > 0 ? Theme.icon(iconName) : ""
    icon.width: 20
    icon.height: 20
    display: AbstractButton.IconOnly
    text: label
    Accessible.name: label
    ToolTip.visible: hovered || visualFocus
    ToolTip.delay: 500
    ToolTip.text: label
    Keys.onReturnPressed: clicked()
    Keys.onEnterPressed: clicked()
}
