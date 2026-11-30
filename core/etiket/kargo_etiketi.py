"""Kargo etiketi PDF üretimi (boyut ayarlı, default A5)."""
import tempfile
from pathlib import Path

import barcode
from barcode.writer import ImageWriter
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from core.boyutlar import VARSAYILAN_KARGO, YAZI_BOYUTU_SECENEKLERI, kargo_boyut_mm
from core.etiket.fontlar import font_kaydet as _font_kaydet


def _barkod_png(metin: str) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="luxbarkod_")) / "barkod.png"
    code = barcode.get("code128", str(metin), writer=ImageWriter())
    code.save(str(tmp.with_suffix("")), {"module_width": 0.4, "module_height": 12,
                                          "font_size": 10, "text_distance": 3, "write_text": False})
    return tmp


def kargo_etiketi_uret(siparis: dict, firma: dict, cikti_yolu,
                       boyut: str = "", font: str = "", yazi_boyutu: str = "") -> Path:
    wmm, hmm = kargo_boyut_mm(boyut or VARSAYILAN_KARGO)
    w, h = wmm * mm, hmm * mm
    olcek = YAZI_BOYUTU_SECENEKLERI.get(yazi_boyutu, 1.0)
    font_ad = _font_kaydet(font)
    bold = font_ad + "-Bold" if font_ad != "Helvetica" else "Helvetica-Bold"
    cikti_yolu = Path(cikti_yolu)
    cikti_yolu.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(cikti_yolu), pagesize=(w, h))
    c.setDash(4, 4)
    c.setStrokeColorRGB(0.6, 0.6, 0.6)
    c.rect(4 * mm, 4 * mm, w - 8 * mm, h - 8 * mm, stroke=1, fill=0)
    c.setDash()
    # Yerleşim A5 (210mm) referansına orantılı: küçük boyutlarda
    # (A6/100x100) içerik sayfa dışına taşmaz.
    s = hmm / 210.0
    c.setFont(bold, 16 * olcek)
    c.setFillColorRGB(0.1, 0.1, 0.1)
    c.drawCentredString(w / 2, h - 18 * s * mm, "KARGO ETİKETİ")
    kutu_y = h - 85 * s * mm
    kutu_h = 55 * s * mm
    for x, baslik, satirlar in [
        (10 * mm, "GÖNDERİCİ", [firma.get("unvan", ""), firma.get("adres", ""), firma.get("telefon", "")]),
        (w / 2 + 4 * mm, "ALICI", [siparis.get("musteri_ad", ""), siparis.get("musteri_adres", ""),
                                   f"{siparis.get('musteri_il', '')} {siparis.get('musteri_telefon', '')}".strip()]),
    ]:
        c.setStrokeColorRGB(0.1, 0.1, 0.1)
        c.setLineWidth(0.8)
        c.rect(x, kutu_y, w / 2 - 14 * mm, kutu_h, stroke=1, fill=0)
        c.setFont(bold, 10 * olcek)
        c.drawString(x + 4 * mm, kutu_y + kutu_h - 10 * s * mm, baslik)
        c.setFont(font_ad, 10 * olcek)
        y = kutu_y + kutu_h - 22 * s * mm
        for satir in satirlar:
            for parca in str(satir or "").split("\n"):
                c.drawString(x + 4 * mm, y, parca[:60])
                y -= 6 * mm * olcek
    siparis_no = str(siparis.get("siparis_no", ""))
    png = None
    if siparis_no:
        png = _barkod_png(siparis_no)
        bw = min(100 * s * mm, w - 20 * mm)
        bh = 28 * s * mm
        c.drawImage(str(png), (w - bw) / 2, kutu_y - 42 * s * mm, width=bw, height=bh, mask="auto")
        c.setFont(bold, 13 * olcek)
        c.drawCentredString(w / 2, kutu_y - 50 * s * mm, siparis_no)
    c.setFont(font_ad, 11 * olcek)
    c.drawString(10 * mm, kutu_y - 62 * s * mm, f"Ürün sayısı (adet): {siparis.get('adet', 1)}")
    c.drawString(10 * mm, kutu_y - 70 * s * mm, f"Tarih: {siparis.get('tarih', '')}")
    c.setFont(font_ad, 10 * olcek)
    c.drawString(10 * mm, kutu_y - 78 * s * mm, f"Ürün: {str(siparis.get('urun_adi', ''))[:60]}")
    c.showPage()
    c.save()
    if png is not None:
        try:
            png.unlink(missing_ok=True)
            png.parent.rmdir()
        except OSError:
            pass
    return cikti_yolu
