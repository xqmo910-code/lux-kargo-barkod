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
        kartlar = QHBoxLayout(); kartlar.addWidget(self.kargo_kart); kartlar.addWidget(self.barkod_kart)
        layout = QVBoxLayout(self)
        layout.addWidget(self.sayi)
        layout.addLayout(kartlar)
        layout.addWidget(self.bas_btn)

    def _kart_stil(self):
        for kart in (self.kargo_kart, self.barkod_kart):
            if kart.isChecked():
                kart.setStyleSheet("border: 3px solid #2563EB; font-size: 20px; padding: 20px;")
            else:
                kart.setStyleSheet("border: 1px solid #CCCCCC; font-size: 20px; padding: 20px;")

    def secimi_yenile(self, siparisler: list):
        self.sayi.setText(f"{len(siparisler)} sipariş seçildi")

    def bas(self):
        if not db.firma_var_mi():
            QMessageBox.warning(self, "Firma Bilgileri", "Önce firma bilgini bir kere yaz")
            return
        ana = self.parent()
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
        boyut = config.al("barkod_boyutu", "50x25")
        sayac = 0
        for s in siparisler:
            for tip in tipler:
                if tip == "kargo":
                    yol = pdf_yolu(s["siparis_no"], "kargo")
                    kargo_etiketi_uret(s, firma, yol)
                else:
                    yol = pdf_yolu(s["siparis_no"], "barkod")
                    barkod_etiketi_uret(s, boyut, yol)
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
            PDF_OUTPUT.mkdir(parents=True, exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(PDF_OUTPUT)))
            QMessageBox.information(self, "Yazıcıya Gönder", "PDF'ler hazır. Yazdırma için PDF dosyasını yazıcıya gönderin.")
