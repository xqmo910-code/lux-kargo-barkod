"""Lisans etkinleştirme penceresi."""
from PyQt6.QtWidgets import (QApplication, QDialog, QFormLayout, QHBoxLayout, QLabel,
                             QLineEdit, QMessageBox, QPushButton, QVBoxLayout)

from core import lisans


class LisansDialog(QDialog):
    def __init__(self, parent=None, hata: str = ""):
        super().__init__(parent)
        self.setWindowTitle("Lisans Etkinleştirme")
        self.setModal(True)
        self.setMinimumSize(480, 260)
        self.anahtar = QLineEdit()
        self.anahtar.setPlaceholderText("XXXX-XXXX-XXXX-XXXX")
        self.anahtar.setMinimumHeight(48)
        self.hwid = QLineEdit(lisans.hwid_al())
        self.hwid.setReadOnly(True)
        self.hwid.setMinimumHeight(48)
        self.durum = QLabel(hata or "Devam etmek için lisans anahtarınızı girin.")
        self.durum.setWordWrap(True)
        etkinlestir_btn = QPushButton("Etkinleştir")
        etkinlestir_btn.setMinimumHeight(48)
        etkinlestir_btn.clicked.connect(self._etkinlestir)
        kopyala_btn = QPushButton("HWID Kopyala")
        kopyala_btn.setMinimumHeight(48)
        kopyala_btn.clicked.connect(lambda: QApplication.clipboard().setText(self.hwid.text()))
        cikis_btn = QPushButton("Çıkış")
        cikis_btn.setMinimumHeight(48)
        cikis_btn.clicked.connect(self.reject)
        form = QFormLayout()
        form.addRow("Lisans Anahtarı:", self.anahtar)
        form.addRow("Cihaz Kodu (HWID):", self.hwid)
        butonlar = QHBoxLayout()
        butonlar.addWidget(etkinlestir_btn)
        butonlar.addWidget(kopyala_btn)
        butonlar.addWidget(cikis_btn)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.durum)
        layout.addLayout(butonlar)

    def _etkinlestir(self):
        ok, mesaj = lisans.etkinlestir(self.anahtar.text())
        if ok:
            QMessageBox.information(self, "Lisans", mesaj)
            self.accept()
        else:
            self.durum.setText(mesaj)
