"""Firma Bilgileri ekranı / sihirbazı + Ayarlar sekmesi."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (QComboBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout,
                             QLabel, QLineEdit, QMessageBox, QPushButton, QTextEdit, QVBoxLayout, QWidget)

from core import config, db


class FirmaBilgileriWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.unvan = QLineEdit()
        self.adres = QTextEdit()
        self.telefon = QLineEdit()
        self.email = QLineEdit()
        self.logo_yolu = QLineEdit()
        self.logo_yolu.setReadOnly(True)
        self.logo_onizleme = QLabel("Logo önizlemesi")
        self.logo_onizleme.setFixedSize(120, 120)
        self.logo_onizleme.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_btn = QPushButton("Logo Yükle")
        logo_btn.setMinimumHeight(48)
        logo_btn.clicked.connect(self._logo_sec)
        kayit_btn = QPushButton("Kaydet")
        kayit_btn.setMinimumHeight(48)
        kayit_btn.clicked.connect(self.kaydet)
        form = QFormLayout()
        form.addRow("Firma Unvanı:", self.unvan)
        form.addRow("Adres:", self.adres)
        form.addRow("Telefon:", self.telefon)
        form.addRow("E-posta:", self.email)
        form.addRow("Logo:", logo_btn)
        form.addRow(self.logo_onizleme)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(kayit_btn)
        self.yukle()

    def _logo_sec(self):
        yol, _ = QFileDialog.getOpenFileName(self, "Logo Seç", "", "Resim (*.png *.jpg *.jpeg)")
        if yol:
            self.logo_yolu.setText(yol)
            pix = QPixmap(yol)
            if pix.isNull():
                self.logo_onizleme.setText("Logo önizlemesi")
            else:
                self.logo_onizleme.setPixmap(pix.scaled(120, 120, Qt.AspectRatioMode.KeepAspectRatio))

    def yukle(self):
        bilgi = db.firma_get_all()
        self.unvan.setText(bilgi.get("unvan", ""))
        self.adres.setPlainText(bilgi.get("adres", ""))
        self.telefon.setText(bilgi.get("telefon", ""))
        self.email.setText(bilgi.get("email", ""))
        self.logo_yolu.setText(bilgi.get("logo_yolu", ""))
        if self.logo_yolu.text():
            pix = QPixmap(self.logo_yolu.text())
            if not pix.isNull():
                self.logo_onizleme.setPixmap(pix.scaled(120, 120, Qt.AspectRatioMode.KeepAspectRatio))

    def kaydet(self):
        if not self.unvan.text().strip():
            QMessageBox.warning(self, "Uyarı", "Firma Unvanı boş olamaz.")
            return
        db.firma_kaydet({"unvan": self.unvan.text().strip(), "adres": self.adres.toPlainText().strip(),
                         "telefon": self.telefon.text().strip(), "email": self.email.text().strip(),
                         "logo_yolu": self.logo_yolu.text().strip()})
        QMessageBox.information(self, "Kaydedildi", "Firma bilgileri kaydedildi.")

    def bilgi(self) -> dict:
        return {"unvan": self.unvan.text().strip(), "adres": self.adres.toPlainText().strip(),
                "telefon": self.telefon.text().strip(), "email": self.email.text().strip(),
                "logo_yolu": self.logo_yolu.text().strip()}


class FirmaSihirbazi(QDialog):
    """İlk açılış sihirbazı: Kaydetmeden kapanmaz."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Firma Bilgileri")
        self.setModal(True)
        self.widget = FirmaBilgileriWidget(self)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Hoş geldiniz! Lütfen bir kere firma bilgilerinizi yazın."))
        layout.addWidget(self.widget)
        self.setMinimumSize(520, 480)

    def closeEvent(self, event):
        if not db.firma_var_mi():
            QMessageBox.warning(self, "Firma Bilgileri", "Kaydetmeden program kilitli kalır. Lütfen firma bilgilerinizi kaydedin.")
            event.ignore()
        else:
            event.accept()


class AyarlarWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.firma = FirmaBilgileriWidget(self)
        from core.boyutlar import BARKOD_BOYUTLARI, FONT_SECENEKLERI, KARGO_BOYUTLARI, YAZI_BOYUTU_SECENEKLERI
        self.kargo_boyut = QComboBox()
        self.kargo_boyut.addItems(list(KARGO_BOYUTLARI.keys()))
        self.kargo_boyut.setCurrentText(config.al("kargo_boyutu", "A5 (148x210)"))
        self.kargo_boyut.setMinimumHeight(48)
        self.kargo_boyut.currentTextChanged.connect(lambda v: config.ayarla("kargo_boyutu", v))
        self.barkod_boyut = QComboBox()
        self.barkod_boyut.addItems(list(BARKOD_BOYUTLARI.keys()))
        self.barkod_boyut.setCurrentText(config.al("barkod_boyutu", "50x25"))
        self.barkod_boyut.setMinimumHeight(48)
        self.barkod_boyut.currentTextChanged.connect(lambda v: config.ayarla("barkod_boyutu", v))
        self.font_ayari = QComboBox()
        self.font_ayari.addItems(list(FONT_SECENEKLERI))
        self.font_ayari.setCurrentText(config.al("font_ayari", "Liberation Sans"))
        self.font_ayari.setMinimumHeight(48)
        self.font_ayari.currentTextChanged.connect(lambda v: config.ayarla("font_ayari", v))
        self.yazi_boyutu = QComboBox()
        self.yazi_boyutu.addItems(list(YAZI_BOYUTU_SECENEKLERI.keys()))
        self.yazi_boyutu.setCurrentText(config.al("yazi_boyutu", "Normal (11pt)"))
        self.yazi_boyutu.setMinimumHeight(48)
        self.yazi_boyutu.currentTextChanged.connect(lambda v: config.ayarla("yazi_boyutu", v))
        self.kopya = QComboBox()
        self.kopya.addItems([str(i) for i in range(1, 6)])
        self.kopya.setCurrentText(str(config.al("kopya_sayisi", 1)))
        self.kopya.setMinimumHeight(48)
        self.kopya.currentTextChanged.connect(lambda v: config.ayarla("kopya_sayisi", int(v)))
        # Varsayılan yazıcı (Windows)
        from core.yazdir import yazicilari_listele
        self.yazici = QComboBox()
        self.yazici.addItems(yazicilari_listele() or ["Yazıcı bulunamadı"])
        self.yazici.setMinimumHeight(48)
        _sec = config.al("varsayilan_yazici", "")
        if _sec in yazicilari_listele():
            self.yazici.setCurrentText(_sec)
        self.yazici.currentTextChanged.connect(lambda v: config.ayarla("varsayilan_yazici", v))
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Firma Bilgileri"))
        layout.addWidget(self.firma)
        layout.addWidget(QLabel("Kargo etiketi boyutu:"))
        layout.addWidget(self.kargo_boyut)
        layout.addWidget(QLabel("Barkod etiketi boyutu:"))
        layout.addWidget(self.barkod_boyut)
        layout.addWidget(QLabel("Yazı tipi:"))
        layout.addWidget(self.font_ayari)
        layout.addWidget(QLabel("Yazı boyutu:"))
        layout.addWidget(self.yazi_boyutu)
        layout.addWidget(QLabel("Kopya sayısı (adet):"))
        layout.addWidget(self.kopya)
        layout.addWidget(QLabel("Varsayılan yazıcı (Windows):"))
        layout.addWidget(self.yazici)
