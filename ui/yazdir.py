"""Windows yazdırma penceresi: yazıcı listesi + PDF listesi."""
from PyQt6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QListWidget, QMessageBox,
                             QPushButton, QVBoxLayout)

from core import config
from core.yazdir import pdf_yazdir, yazicilari_listele


class YazdirDialog(QDialog):
    def __init__(self, pdf_yollari: list, parent=None):
        super().__init__(parent)
        self.pdf_yollari = [str(p) for p in pdf_yollari]
        self.setWindowTitle("Yazıcıya Gönder")
        self.setMinimumSize(560, 420)
        self.yazicilar = QListWidget()
        adlar = yazicilari_listele()
        secili = config.al("varsayilan_yazici", "")
        if adlar:
            self.yazicilar.addItems(adlar)
            if secili in adlar:
                self.yazicilar.setCurrentRow(adlar.index(secili))
            else:
                self.yazicilar.setCurrentRow(0)
        else:
            self.yazicilar.addItem("Yazıcı bulunamadı — Windows'ta kontrol edin")
        liste = QListWidget()
        for p in self.pdf_yollari:
            liste.addItem(p.split("\\")[-1].split("/")[-1])
        yazdir_btn = QPushButton("Yazdır"); yazdir_btn.setMinimumHeight(56)
        yazdir_btn.clicked.connect(self._yazdir)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Yazıcı:"))
        layout.addWidget(self.yazicilar)
        layout.addWidget(QLabel("Basılacak etiketler:"))
        layout.addWidget(liste)
        layout.addWidget(QLabel(f"{len(self.pdf_yollari)} etiket gönderilecek (varsayılan yazıcıya)."))
        layout.addWidget(yazdir_btn)

    def _yazdir(self):
        if not self.pdf_yollari:
            return
        if not yazicilari_listele():
            QMessageBox.warning(self, "Yazıcı", "Yazıcı bulunamadı. Windows'ta yazıcıyı bağlayın.")
            return
        gonderilen = sum(1 for p in self.pdf_yollari if pdf_yazdir(p))
        if self.yazicilar.currentRow() >= 0:
            config.ayarla("varsayilan_yazici", self.yazicilar.currentText())
        QMessageBox.information(self, "Yazdırma", f"{gonderilen} etiket yazıcıya gönderildi.")
        self.accept()
