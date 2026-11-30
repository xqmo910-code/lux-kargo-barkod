"""Lux Kargo Etiketi + Barkod - giriş noktası."""
import sys

from PyQt6.QtWidgets import QApplication, QDialog

from core import db, lisans
from ui.ayarlar import FirmaSihirbazi
from ui.lisans import LisansDialog
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("LuxKargoBarkod")
    app.setStyle("Fusion")
    db.init_db()
    ok, mesaj = lisans.baslarken_kontrol_et()
    while not ok:
        if LisansDialog(hata=mesaj).exec() != QDialog.DialogCode.Accepted:
            sys.exit(0)
        ok, mesaj = lisans.baslarken_kontrol_et()
    if not db.firma_var_mi():
        FirmaSihirbazi().exec()
    pencere = MainWindow()
    pencere.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
