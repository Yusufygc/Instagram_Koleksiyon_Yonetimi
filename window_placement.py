from PySide6.QtCore import QRect


def center_on_screen(window, screen, width, height):
    """Pencereyi verilen ekranın ortasına, o ekrana sığacak boyutta koyar.

    Ölçekleri farklı iki ekran varken Qt, fare ana ekranda değilse açılış
    konumunu yanlış hesaplayıp pencereyi görünmeyen bir yere koyabiliyor."""
    window.setScreen(screen)
    area = screen.availableGeometry()
    title_bar = window.frameMargins().top()
    width = min(width, area.width())
    height = min(height, area.height() - title_bar)
    x = area.x() + (area.width() - width) // 2
    # Başlık çubuğu ekranın üstünde kalmasın
    y = area.y() + max(title_bar, (area.height() - height) // 2)
    window.setGeometry(QRect(x, y, width, height))
