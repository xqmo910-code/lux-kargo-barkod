"""Siparişler sekmesi: Excel yükleme, manuel ekleme, liste, durum takibi."""
import re
import unicodedata
from datetime import date, datetime

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QComboBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
                             QLineEdit, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem,
                             QVBoxLayout, QWidget)
from openpyxl import load_workbook

from core import db
from core.etiket.sablonlar import sablon_olustur

SUTUN_ALIASLARI = {
    "siparis_no": ["siparis no", "siparisno", "siparis numaras", "siparis numarasi", "siparisnu", "siparis"],
    "tarih": ["tarih", "siparis tarihi"],
    "urun_adi": ["urun adi", "urun", "urun ismi"],
    "urun_sku": ["urun sku", "urun kodu", "sku", "stok kodu"],
    "adet": ["adet", "miktar", "adet sayisi", "parca"],
    "musteri_ad": ["musteri ad", "musteri", "musteri adi", "alici", "alici ad", "satici adi"],
    "musteri_adres": ["adres", "acik adres", "alici adres"],
    "musteri_il": ["il", "sehir"],
    "musteri_telefon": ["telefon", "tel", "telefonu", "telefon numarasi", "musteri telefon", "musteri telefonu", "musteri telefon numarasi"],
    "durum": ["durum", "status"],
}
ZORUNLU_ALANLAR = ("siparis_no", "urun_adi", "musteri_ad")


def _normalize(metin: str) -> str:
    m = str(metin or "").strip().lower().replace("İ", "i").replace("I", "ı")
    m = "".join(c for c in unicodedata.normalize("NFKD", m) if not unicodedata.combining(c))
    m = re.sub(r"[^a-z0-9]+", " ", m)
    return re.sub(r"\s+", " ", m).strip()


def _hucre(deger):
    """Excel hücresi -> temiz metin (datetime -> YYYY-MM-DD, sayılar düzgün)."""
    if deger is None:
        return ""
    if isinstance(deger, datetime):
        return deger.strftime("%Y-%m-%d")
    if isinstance(deger, date):
        return deger.strftime("%Y-%m-%d")
    if isinstance(deger, float) and deger.is_integer():
        return str(int(deger))
    return str(deger).strip()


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
        self.siparis = siparis
        self.setWindowTitle(f"Sipariş: {siparis.get('siparis_no', '')}")
        form = QFormLayout()
        for k, etiket in [("siparis_no", "Sipariş No"), ("tarih", "Tarih"), ("urun_adi", "Ürün Adı"),
                          ("urun_sku", "Ürün SKU"), ("adet", "Adet"), ("musteri_ad", "Müşteri Ad"),
                          ("musteri_adres", "Adres"), ("musteri_il", "İl"), ("musteri_telefon", "Telefon")]:
            alan = QLineEdit(str(siparis.get(k, "")))
            alan.setReadOnly(True)  # bu pencerede sadece Durum düzenlenir
            form.addRow(f"{etiket}:", alan)
        self.durum = QComboBox()
        self.durum.addItems(list(db.DURUMLAR))
        self.durum.setMinimumHeight(48)
        if siparis.get("durum") in db.DURUMLAR:
            self.durum.setCurrentText(siparis["durum"])
        form.addRow("Durum:", self.durum)
        kayit = QPushButton("Kaydet"); kayit.setMinimumHeight(48)
        kayit.clicked.connect(self._kaydet)
        bas = QPushButton("Bas"); bas.setMinimumHeight(48)
        bas.clicked.connect(self._bas)
        layout = QVBoxLayout(self); layout.addLayout(form); layout.addWidget(kayit); layout.addWidget(bas)
        self._yenile = getattr(parent, "yenile", None)

    def _kaydet(self):
        db.siparis_guncelle(int(self.siparis["id"]), {"durum": self.durum.currentText()})
        if self._yenile:
            self._yenile()
        QMessageBox.information(self, "Kaydedildi", "Durum güncellendi.")

    def _bas(self):
        ana = self.window()
        if ana and hasattr(ana, "bas_sekmesine_gec"):
            ana.bas_sekmesine_gec(self.siparis["id"])
        self.accept()


class SiparislerWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.secililer = []  # seçili sipariş id listesi (Bas sekmesi okur)
        excel_btn = QPushButton("Excel'den Yükle"); excel_btn.setMinimumHeight(48)
        manuel_btn = QPushButton("Manuel Ekle"); manuel_btn.setMinimumHeight(48)
        sablon_btn = QPushButton("Örnek Şablon İndir"); sablon_btn.setMinimumHeight(48)
        tumu_btn = QPushButton("Tümünü Seç"); tumu_btn.setMinimumHeight(48)
        excel_btn.clicked.connect(self.excel_yukle)
        manuel_btn.clicked.connect(self.manuel_ekle)
        sablon_btn.clicked.connect(self.sablon_indir)
        tumu_btn.clicked.connect(self.tumunu_sec)
        self.arama = QLineEdit(); self.arama.setPlaceholderText("Sipariş no / müşteri adı / SKU ile ara")
        self.arama.setMinimumHeight(48)
        self.arama.textChanged.connect(self.yenile)
        self.durum_filtre = QComboBox()
        self.durum_filtre.addItems(["Tümü", *db.DURUMLAR])
        self.durum_filtre.setMinimumHeight(48)
        self.durum_filtre.currentTextChanged.connect(lambda _: self.yenile())
        self.tablo = QTableWidget(0, 9)
        self.tablo.setHorizontalHeaderLabels(["Seçim", "Sipariş No", "Tarih", "Ürün", "SKU", "Adet", "Müşteri", "İl", "Durum"])
        self.tablo.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tablo.itemDoubleClicked.connect(self.detay_ac)
        ust = QHBoxLayout(); ust.addWidget(excel_btn); ust.addWidget(manuel_btn); ust.addWidget(sablon_btn); ust.addWidget(tumu_btn)
        alt = QHBoxLayout(); alt.addWidget(self.arama); alt.addWidget(QLabel("Durum:"))
        alt.addWidget(self.durum_filtre)
        layout = QVBoxLayout(self); layout.addLayout(ust); layout.addLayout(alt); layout.addWidget(self.tablo)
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
            try:
                ws = wb.active
                satirlar = list(ws.iter_rows(values_only=True))
            finally:
                wb.close()
            if not satirlar:
                QMessageBox.warning(self, "Excel", "Excel boş.")
                return
            # Başlığı ilk 5 satırda ara (üstte başlık dışı satır olabilir)
            baslik_idx, esleme = None, {}
            for idx, satir in enumerate(satirlar[:5]):
                basliklar = [_normalize(_hucre(c)) for c in satir]
                # En uzun eşleşen alias kazanır; her sütun/alan tek kez
                # atanır ("Müşteri Telefonu" -> musteri_telefon, ad değil).
                adaylar = []
                for alan, aliaslar in SUTUN_ALIASLARI.items():
                    for i, b in enumerate(basliklar):
                        if not b:
                            continue
                        for a in aliaslar:
                            if b == a or b.startswith(a + " ") or a.startswith(b + " "):
                                adaylar.append((len(a), alan, i))
                aday = {}
                kullanilan_sutun = set()
                for _, alan, i in sorted(adaylar, reverse=True):
                    if alan not in aday and i not in kullanilan_sutun:
                        aday[alan] = i
                        kullanilan_sutun.add(i)
                if "siparis_no" in aday:
                    baslik_idx, esleme = idx, aday
                    break
            if baslik_idx is None:
                QMessageBox.critical(self, "Excel", "Başlık satırı bulunamadı. 'Sipariş No' sütunu gerekli.")
                return
            eksik = [a for a in ZORUNLU_ALANLAR if a not in esleme]
            if eksik:
                QMessageBox.critical(self, "Excel",
                                     "Eksik sütunlar: " + ", ".join(eksik) +
                                     "\nBaşlıkları şablondaki gibi yazın.")
                return
            eklenen, atlanan = 0, []
            for si, satir in enumerate(satirlar[baslik_idx + 1:], start=baslik_idx + 2):
                if not any(v not in (None, "") for v in satir):
                    continue
                s = {alan: _hucre(satir[i] if i < len(satir) else "") for alan, i in esleme.items()}
                try:
                    s["adet"] = int(float(s.get("adet", 1) or 1))
                except (ValueError, TypeError):
                    s["adet"] = 1
                s.setdefault("durum", "Yeni")
                if s.get("durum") not in db.DURUMLAR:
                    s["durum"] = "Yeni"
                if not s.get("siparis_no"):
                    atlanan.append(f"{si}. satır: Sipariş No boş")
                    continue
                if db.siparis_ekle(s) is None:
                    atlanan.append(f"{si}. satır: {s['siparis_no']} zaten kayıtlı")
                else:
                    eklenen += 1
            mesaj = f"{eklenen} sipariş yüklendi."
            if atlanan:
                mesaj += f"\n{len(atlanan)} satır atlandı:\n" + "\n".join(atlanan[:10])
            QMessageBox.information(self, "Excel", mesaj)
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
        siparisler = db.siparisleri_listele(self.arama.text(), self.durum_filtre.currentText())
        try:
            self.tablo.itemChanged.disconnect(self._secim_degisti)
        except TypeError:
            pass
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
            ana = self.window()
            if ana and hasattr(ana, "bas_secimi_yenile"):
                ana.bas_secimi_yenile()

    def tumunu_sec(self):
        """Listede görünen (arama/durum filtresine uyan) tüm siparişleri seç."""
        siparisler = db.siparisleri_listele(self.arama.text(), self.durum_filtre.currentText())
        self.secililer = [s["id"] for s in siparisler]
        self.yenile()
        ana = self.window()
        if ana and hasattr(ana, "bas_secimi_yenile"):
            ana.bas_secimi_yenile()

    def secili_siparisler(self) -> list[dict]:
        return [s for sid in self.secililer if (s := db.siparis_get_id(sid))]

    def detay_ac(self, item):
        if item.row() < len(getattr(self, "_satir_ids", [])):
            s = db.siparis_get_id(self._satir_ids[item.row()])
            if s:
                SiparisDetayDialog(s, self).exec()
