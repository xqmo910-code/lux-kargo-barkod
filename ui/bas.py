"""Bas sekmesi: tek panel, 2 kart + dev BAS butonu."""
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QMessageBox, QPushButton, QVBoxLayout, QWidget)

from core import config, db
from core.etiket.barkod_etiketi import barkod_etiketi_uret
from core.etiket.kargo_etiketi import kargo_etiketi_uret
from core.paths import PDF_OUTPUT, pdf_yolu


class BasWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.kargo_secili = False
        self.barkod_secili = False
        self.sayi = QLabel("0 sipariş seçildi")
        self.kargo_kart = QPushButton("Kargo Etiketi")
        self.barkod_kart = QPushButton("Barkod")
        for kart in (self.kargo_kart, self.barkod_kart):
            kart.setCheckable(True)
            kart.setMinimumHeight(120)
            kart.setMinimumWidth(200)
            kart.toggled.connect(self._kart_stil)
        self.bas_btn = QPushButton("BAS")
        self.bas_btn.setMinimumHeight(72)
        self.bas_btn.clicked.connect(self.bas)
        self.ozet = QLabel("")
        self.ozet.setWordWrap(True)
        self.ozet_yenile()
        kartlar = QHBoxLayout(); kartlar.addWidget(self.kargo_kart); kartlar.addWidget(self.barkod_kart)
        layout = QVBoxLayout(self)
        layout.addWidget(self.sayi)
        layout.addWidget(self.ozet)
        layout.addLayout(kartlar)
        layout.addWidget(self.bas_btn)

    def ozet_yenile(self):
        self.ozet.setText(
            f"Kargo: {config.al('kargo_boyutu', 'A5 (148x210)')} | Barkod: {config.al('barkod_boyutu', '50x25')} | "
            f"{config.al('font_ayari', 'Liberation Sans')} {config.al('yazi_boyutu', 'Normal (11pt)')} | "
            f"Kopya: {config.al('kopya_sayisi', 1)}")
        try:
            self.sayi.setText(self.sayi.text().split(' | ')[0])
        except Exception:
            pass

    def _kart_stil(self):
        for kart in (self.kargo_kart, self.barkod_kart):
            if kart.isChecked():
                kart.setStyleSheet("border: 3px solid #2563EB; font-size: 20px; padding: 20px;")
            else:
                kart.setStyleSheet("border: 1px solid #CCCCCC; font-size: 20px; padding: 20px;")

    def secimi_yenile(self, siparisler: list):
        self.sayi.setText(f"{len(siparisler)} sipariş seçildi")
        self.ozet_yenile()

    def bas(self):
        if not db.firma_var_mi():
            QMessageBox.warning(self, "Firma Bilgileri", "Önce firma bilgini bir kere yaz")
            return
        ana = self.window()  # QTabWidget'a taşınınca parent() MainWindow değil
        siparisler = ana.siparisler_widget.secili_siparisler() if ana and hasattr(ana, "siparisler_widget") else []
        if not siparisler:
            QMessageBox.warning(self, "Uyarı", "Önce Siparişler sekmesinden sipariş seçin.")
            return
        tipler = []
        if self.kargo_kart.isChecked():
            tipler.append("kargo")
        if self.barkod_kart.isChecked():
            tipler.append("barkod")
        if not tipler:
            QMessageBox.warning(self, "Uyarı", "Kargo Etiketi ve/veya Barkod seçin.")
            return
        firma = db.firma_get_all()
        kb = config.al("kargo_boyutu", "A5 (148x210)")
        bb = config.al("barkod_boyutu", "50x25")
        font = config.al("font_ayari", "Liberation Sans")
        yazi = config.al("yazi_boyutu", "Normal (11pt)")
        try:
            kopya = int(config.al("kopya_sayisi", 1) or 1)
        except (TypeError, ValueError):
            kopya = 1
        kopya = max(1, min(5, kopya))
        sayac = 0
        uretilen_yollar = []
        for s in siparisler:
            for tip in tipler:
                for k in range(kopya):
                    if tip == "kargo":
                        yol = pdf_yolu(s["siparis_no"], "kargo")
                        if k:
                            yol = yol.with_name(f"{yol.stem}_{k+1}.pdf")
                        kargo_etiketi_uret(s, firma, yol, kb, font, yazi)
                    else:
                        yol = pdf_yolu(s["siparis_no"], "barkod")
                        if k:
                            yol = yol.with_name(f"{yol.stem}_{k+1}.pdf")
                        barkod_etiketi_uret(s, bb, yol, font, yazi)
                    uretilen_yollar.append(yol)
                    db.etiket_log_ekle(s["siparis_no"], tip, yol)
                    db.siparis_guncelle(s["id"], {"durum": "Basıldı"})
                    sayac += 1
        ana.siparisler_widget.yenile()
        kutu = QMessageBox(self)
        kutu.setWindowTitle("Bitti")
        kutu.setText(f"Tamam, {sayac} etiket hazır.")
        klasor_btn = kutu.addButton("Klasörü Aç", QMessageBox.ButtonRole.ActionRole)
        yazici_btn = kutu.addButton("Yazıcıya Gönder", QMessageBox.ButtonRole.ActionRole)
        kutu.addButton(QMessageBox.StandardButton.Ok)
        kutu.exec()
        if kutu.clickedButton() == klasor_btn:
            PDF_OUTPUT.mkdir(parents=True, exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(PDF_OUTPUT)))
        elif kutu.clickedButton() == yazici_btn:
            from ui.yazdir import YazdirDialog
            YazdirDialog(uretilen_yollar, self).exec()
