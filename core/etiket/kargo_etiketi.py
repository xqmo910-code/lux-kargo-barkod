"""A5 kargo etiketi PDF üretimi (ReportLab)."""
import tempfile
from pathlib import Path

import barcode
from barcode.writer import ImageWriter
from reportlab.lib.pagesizes import A5
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

FONTS = [
    ("Liberation Sans", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
     "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    ("DejaVu Sans", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
]


def _font_kaydet():
    for ad, normal, bold in FONTS:
        try:
            pdfmetrics.registerFont(TTFont(ad, normal))
            pdfmetrics.registerFont(TTFont(ad + "-Bold", bold))
            return ad
        except Exception:
            continue
    return "Helvetica"


def _barkod_png(metin: str) -> Path:
    tmp = tempfile.mkdtemp(prefix="luxbarkod_")
    yol = Path(tmp) / "barkod.png"
    code = barcode.get("code128", str(metin), writer=ImageWriter())
    code.save(str(yol.with_suffix("")), {"module_width": 0.4, "module_height": 12,
                                          "font_size": 10, "text_distance": 3, "write_text": False})
    return yol


def kargo_etiketi_uret(siparis: dict, firma: dict, cikti_yolu) -> Path:
    font = _font_kaydet()
    bold = font + "-Bold" if font != "Helvetica" else "Helvetica-Bold"
    cikti_yolu = Path(cikti_yolu)
    cikti_yolu.parent.mkdir(parents=True, exist_ok=True)
    w, h = A5  # 148x210 mm
    c = canvas.Canvas(str(cikti_yolu), pagesize=A5)
    # Perforasyon (kesme çizgisi)
    c.setDash(4, 4)
    c.setStrokeColorRGB(0.6, 0.6, 0.6)
    c.rect(4 * mm, 4 * mm, w - 8 * mm, h - 8 * mm, stroke=1, fill=0)
    c.setDash()
    # Başlık
    c.setFont(bold, 16)
    c.setFillColorRGB(0.1, 0.1, 0.1)
    c.drawCentredString(w / 2, h - 18 * mm, "KARGO ETİKETİ")
    # İki kutu: sol gönderici, sağ alıcı
    kutu_y = h - 85 * mm
    kutu_h = 55 * mm
    for x, baslik, satirlar in [
        (10 * mm, "GÖNDERİCİ", [firma.get("unvan", ""), firma.get("adres", ""), firma.get("telefon", "")]),
        (w / 2 + 4 * mm, "ALICI", [siparis.get("musteri_ad", ""), siparis.get("musteri_adres", ""),
                                   f"{siparis.get('musteri_il', '')} {siparis.get('musteri_telefon', '')}".strip()]),
    ]:
        c.setStrokeColorRGB(0.1, 0.1, 0.1)
        c.setLineWidth(0.8)
        c.rect(x, kutu_y, w / 2 - 14 * mm, kutu_h, stroke=1, fill=0)
        c.setFont(bold, 10)
        c.drawString(x + 4 * mm, kutu_y + kutu_h - 10 * mm, baslik)
        c.setFont(font, 10)
        y = kutu_y + kutu_h - 22 * mm
        for satir in satirlar:
            for parca in str(satir or "").split("\n"):
                c.drawString(x + 4 * mm, y, parca[:60])
                y -= 6 * mm
    # Ortada büyük barkod + sipariş no
    siparis_no = str(siparis.get("siparis_no", ""))
    if siparis_no:
        png = _barkod_png(siparis_no)
        bw = 100 * mm
        bh = 28 * mm
        c.drawImage(str(png), (w - bw) / 2, kutu_y - 42 * mm, width=bw, height=bh, mask="auto")
        c.setFont(bold, 13)
        c.drawCentredString(w / 2, kutu_y - 50 * mm, siparis_no)
    # Alt: adet, tarih, ürün
    c.setFont(font, 11)
    c.drawString(10 * mm, kutu_y - 62 * mm, f"Ürün sayısı (adet): {siparis.get('adet', 1)}")
    c.drawString(10 * mm, kutu_y - 70 * mm, f"Tarih: {siparis.get('tarih', '')}")
    c.setFont(font, 10)
    c.drawString(10 * mm, kutu_y - 78 * mm, f"Ürün: {str(siparis.get('urun_adi', ''))[:60]}")
    c.showPage()
    c.save()
    return cikti_yolu
