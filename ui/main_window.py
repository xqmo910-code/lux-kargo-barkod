"""Ana pencere: 3 sekme (Siparişler | Bas | Ayarlar)."""
from PyQt6.QtWidgets import QMainWindow, QTabWidget

from ui.ayarlar import AyarlarWidget
from ui.bas import BasWidget
from ui.siparisler import SiparislerWidget

STIL = """
QMainWindow { background: #FFFFFF; color: #1A1A1A; }
QPushButton { background: #2563EB; color: white; font-size: 14px; padding: 8px 16px; }
QPushButton:hover { background: #1D4ED8; }
QPushButton:pressed { background: #1E40AF; }
"""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Lux Kargo Etiketi + Barkod")
        self.setMinimumSize(1024, 700)
        self.setStyleSheet(STIL)
        self.sekmeler = QTabWidget(self)
        self.siparisler_widget = SiparislerWidget(self)
        self.bas_widget = BasWidget(self)
        self.ayarlar_widget = AyarlarWidget(self)
        self.sekmeler.addTab(self.siparisler_widget, "Siparişler")
        self.sekmeler.addTab(self.bas_widget, "Bas")
        self.sekmeler.addTab(self.ayarlar_widget, "Ayarlar")
        self.setCentralWidget(self.sekmeler)
        self.bas_secimi_yenile()

    def bas_secimi_yenile(self):
        self.bas_widget.secimi_yenile(self.siparisler_widget.secili_siparisler())

    def bas_sekmesine_gec(self, siparis_id: int):
        if siparis_id not in self.siparisler_widget.secililer:
            self.siparisler_widget.secililer.append(siparis_id)
            self.siparisler_widget.yenile()
        self.bas_secimi_yenile()
        self.sekmeler.setCurrentWidget(self.bas_widget)
