"""Lux Kargo Etiketi + Barkod - giriş noktası."""
import sys

from PyQt6.QtWidgets import QApplication

from core import db
from ui.ayarlar import FirmaSihirbazi
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("LuxKargoBarkod")
    app.setStyle("Fusion")
    db.init_db()
    if not db.firma_var_mi():
        FirmaSihirbazi().exec()
    pencere = MainWindow()
    pencere.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
