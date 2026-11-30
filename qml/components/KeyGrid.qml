import QtQuick
import QtQuick.Controls
import ".."

// Klavyeyle gezilebilen grid: ok tuşları seçer, Enter/Boşluk açar.
GridView {
    id: grid
    signal activated(int index)

    property int minCellWidth: 280
    readonly property int columns: Math.max(2, Math.floor((width - Theme.scrollGutter) / minCellWidth))

    clip: true
    activeFocusOnTab: true
    keyNavigationEnabled: true
    boundsBehavior: Flickable.StopAtBounds
    cellWidth: Math.floor((width - Theme.scrollGutter) / columns)

    ScrollBar.vertical: AppScrollBar {}

    // Model değişirken kaydırma konumunu ve seçili öğeyi korur.
    function keepPosition(update) {
        var y = contentY
        var current = currentIndex
        update()
        forceLayout()
        contentY = Math.max(originY,
                Math.min(y, originY + Math.max(0, contentHeight - height)))
        currentIndex = Math.min(current, count - 1)
    }

    function _activate(event) {
        if (currentIndex >= 0 && currentIndex < count) {
            activated(currentIndex)
            event.accepted = true
        }
    }

    Keys.onReturnPressed: function(event) { _activate(event) }
    Keys.onEnterPressed: function(event) { _activate(event) }
    Keys.onSpacePressed: function(event) { _activate(event) }
}
