"""Siparişler sekmesi: Excel yükleme, manuel ekleme, liste."""
import unicodedata
from datetime import datetime

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QDialog, QFileDialog, QFormLayout, QHBoxLayout, QLineEdit,
                             QMessageBox, QPushButton, QTableWidget, QTableWidgetItem,
                             QVBoxLayout, QWidget)
from openpyxl import load_workbook

from core import db
from core.etiket.sablonlar import sablon_olustur

SUTUN_ALIASLARI = {
    "siparis_no": ["siparis no", "siparisno", "siparis numaras"],
    "tarih": ["tarih"],
    "urun_adi": ["urun adi", "urun"],
    "urun_sku": ["urun sku", "sku"],
    "adet": ["adet"],
    "musteri_ad": ["musteri ad", "musteri", "musteri adi"],
    "musteri_adres": ["adres"],
    "musteri_il": ["il"],
    "musteri_telefon": ["telefon"],
}


def _normalize(metin: str) -> str:
    m = str(metin or "").strip().lower().replace("İ", "i").replace("I", "ı")
    m = "".join(c for c in unicodedata.normalize("NFKD", m) if not unicodedata.combining(c))
    return m.strip()


class ManuelEkleDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Manuel Sipariş Ekle")
        self.fields = {k: QLineEdit(self) for k in
                       ["siparis_no", "tarih", "urun_adi", "urun_sku", "adet",
                        "musteri_ad", "musteri_adres", "musteri_il", "musteri_telefon"]}
        self.fields["tarih"].setText(datetime.now().strftime("%Y-%m-%d"))
        self.fields["adet"].setText("1")
        etiketler = {"siparis_no": "Sipariş No:", "tarih": "Tarih:", "urun_adi": "Ürün Adı:",
                     "urun_sku": "Ürün SKU (opsiyonel):", "adet": "Adet:", "musteri_ad": "Müşteri Ad:",
                     "musteri_adres": "Adres:", "musteri_il": "İl:", "musteri_telefon": "Telefon:"}
        form = QFormLayout()
        for k, v in etiketler.items():
            form.addRow(v, self.fields[k])
        ok = QPushButton("Kaydet"); ok.setMinimumHeight(48); ok.clicked.connect(self.accept)
        layout = QVBoxLayout(self); layout.addLayout(form); layout.addWidget(ok)

    def siparis(self) -> dict:
        try:
            adet = int(self.fields["adet"].text() or "1")
        except ValueError:
            adet = 1
        return {k: f.text().strip() for k, f in self.fields.items()} | {"adet": adet}


class SiparisDetayDialog(QDialog):
    def __init__(self, siparis: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Sipariş: {siparis.get('siparis_no', '')}")
        form = QFormLayout()
        for k in ["siparis_no", "tarih", "urun_adi", "urun_sku", "adet", "musteri_ad",
                  "musteri_adres", "musteri_il", "musteri_telefon", "durum"]:
            form.addRow(f"{k}:", QLineEdit(str(siparis.get(k, ""))))
        bas = QPushButton("Bas"); bas.setMinimumHeight(48)
        bas.clicked.connect(lambda: self._bas(siparis))
        layout = QVBoxLayout(self); layout.addLayout(form); layout.addWidget(bas)

    def _bas(self, siparis):
        if self.parent() and hasattr(self.parent(), "bas_sekmesine_gec"):
            self.parent().bas_sekmesine_gec(siparis["id"])
        self.accept()


class SiparislerWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.secililer = []  # seçili sipariş id listesi (Bas sekmesi okur)
        excel_btn = QPushButton("Excel'den Yükle"); excel_btn.setMinimumHeight(48)
        manuel_btn = QPushButton("Manuel Ekle"); manuel_btn.setMinimumHeight(48)
        sablon_btn = QPushButton("Örnek Şablon İndir"); sablon_btn.setMinimumHeight(48)
        excel_btn.clicked.connect(self.excel_yukle)
        manuel_btn.clicked.connect(self.manuel_ekle)
        sablon_btn.clicked.connect(self.sablon_indir)
        self.arama = QLineEdit(); self.arama.setPlaceholderText("Sipariş no / müşteri adı / SKU ile ara")
        self.arama.setMinimumHeight(48)
        self.arama.textChanged.connect(self.yenile)
        self.tablo = QTableWidget(0, 9)
        self.tablo.setHorizontalHeaderLabels(["Seçim", "Sipariş No", "Tarih", "Ürün", "SKU", "Adet", "Müşteri", "İl", "Durum"])
        self.tablo.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tablo.itemDoubleClicked.connect(self.detay_ac)
        ust = QHBoxLayout(); ust.addWidget(excel_btn); ust.addWidget(manuel_btn); ust.addWidget(sablon_btn)
        layout = QVBoxLayout(self); layout.addLayout(ust); layout.addWidget(self.arama); layout.addWidget(self.tablo)
        self.yenile()

    def sablon_indir(self):
        yol, _ = QFileDialog.getSaveFileName(self, "Şablon Kaydet", "siparis_sablonu.xlsx", "Excel (*.xlsx)")
        if yol:
            sablon_olustur(yol)
            QMessageBox.information(self, "Şablon", f"Şablon kaydedildi: {yol}")

    def excel_yukle(self):
        yol, _ = QFileDialog.getOpenFileName(self, "Excel Seç", "", "Excel (*.xlsx)")
        if not yol:
            return
        try:
            wb = load_workbook(yol, data_only=True)
            ws = wb.active
            satirlar = list(ws.iter_rows(values_only=True))
            if not satirlar:
                QMessageBox.warning(self, "Excel", "Excel boş.")
                return
            basliklar = [_normalize(c) for c in satirlar[0]]
            esleme = {}
            for alan, aliaslar in SUTUN_ALIASLARI.items():
                for i, b in enumerate(basliklar):
                    if any(b.startswith(a) or b == a for a in aliaslar):
                        esleme[alan] = i; break
            eklenen = 0
            for satir in satirlar[1:]:
                if not any(v not in (None, "") for v in satir):
                    continue
                s = {}
                for alan, i in esleme.items():
                    v = satir[i] if i < len(satir) else ""
                    s[alan] = str(v) if v is not None else ""
                if hasattr(s.get("tarih", ""), "strftime"):
                    pass
                try:
                    s["adet"] = int(s.get("adet", 1) or 1)
                except (ValueError, TypeError):
                    s["adet"] = 1
                if not s.get("siparis_no"):
                    continue
                if db.siparis_ekle(s):
                    eklenen += 1
            QMessageBox.information(self, "Excel", f"{eklenen} sipariş yüklendi.")
            self.yenile()
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Excel okunamadı: {e}")

    def manuel_ekle(self):
        d = ManuelEkleDialog(self)
        if d.exec() == QDialog.DialogCode.Accepted:
            s = d.siparis()
            if not s.get("siparis_no"):
                QMessageBox.warning(self, "Uyarı", "Sipariş No boş olamaz.")
                return
            if db.siparis_ekle(s) is None:
                QMessageBox.warning(self, "Uyarı", "Bu sipariş no zaten kayıtlı.")
                return
            self.yenile()

    def yenile(self):
        siparisler = db.siparisleri_listele(self.arama.text())
        self.tablo.setRowCount(len(siparisler))
        self._satir_ids = []
        for r, s in enumerate(siparisler):
            self._satir_ids.append(s["id"])
            chk = QTableWidgetItem(); chk.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            chk.setCheckState(Qt.CheckState.Checked if s["id"] in self.secililer else Qt.CheckState.Unchecked)
            self.tablo.setItem(r, 0, chk)
            for c, k in enumerate(["siparis_no", "tarih", "urun_adi", "urun_sku", "adet", "musteri_ad", "musteri_il", "durum"], start=1):
                item = QTableWidgetItem(str(s.get(k, "")))
                item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)
                self.tablo.setItem(r, c, item)
        self.tablo.itemChanged.connect(self._secim_degisti)

    def _secim_degisti(self, item):
        if item.column() == 0 and item.row() < len(getattr(self, "_satir_ids", [])):
            sid = self._satir_ids[item.row()]
            if item.checkState() == Qt.CheckState.Checked and sid not in self.secililer:
                self.secililer.append(sid)
            elif item.checkState() != Qt.CheckState.Checked and sid in self.secililer:
                self.secililer.remove(sid)
            if self.parent() and hasattr(self.parent(), "bas_secimi_yenile"):
                self.parent().bas_secimi_yenile()

    def secili_siparisler(self) -> list[dict]:
        return [s for sid in self.secililer if (s := db.siparis_get_id(sid))]

    def detay_ac(self, item):
        if item.row() < len(getattr(self, "_satir_ids", [])):
            s = db.siparis_get_id(self._satir_ids[item.row()])
            if s:
                SiparisDetayDialog(s, self).exec()
