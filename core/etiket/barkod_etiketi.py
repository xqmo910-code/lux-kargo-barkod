"""Barkod etiketi PDF üretimi (50x25 / 100x50 mm)."""
import random
import string
import tempfile
from pathlib import Path

import barcode
from barcode.writer import ImageWriter
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from core import db

BOYUTLAR = {"50x25": (50 * mm, 25 * mm), "100x50": (100 * mm, 50 * mm)}


def _font_kaydet():
    for ad, normal, bold in [
        ("Liberation Sans", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
        ("DejaVu Sans", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]:
        try:
            pdfmetrics.registerFont(TTFont(ad, normal))
            pdfmetrics.registerFont(TTFont(ad + "-Bold", bold))
            return ad
        except Exception:
            continue
    return "Helvetica"


def sku_uret() -> str:
    return "PKT-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


def barkod_etiketi_uret(siparis: dict, boyut: str, cikti_yolu) -> Path:
    font = _font_kaydet()
    sku = str(siparis.get("urun_sku", "") or "").strip()
    if not sku:
        sku = sku_uret()
        if siparis.get("id"):
            db.siparis_guncelle(int(siparis["id"]), {"urun_sku": sku})
        siparis["urun_sku"] = sku
    w, h = BOYUTLAR.get(boyut, BOYUTLAR["50x25"])
    cikti_yolu = Path(cikti_yolu)
    cikti_yolu.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="luxbarkod_")) / "barkod.png"
    barcode.get("code128", sku, writer=ImageWriter()).save(str(tmp.with_suffix("")),
        {"module_width": 0.35, "module_height": 10, "font_size": 9, "text_distance": 2, "write_text": False})
    c = canvas.Canvas(str(cikti_yolu), pagesize=(w, h))
    bw = w - 10 * mm
    bh = h - 16 * mm if h > 20 * mm else h - 12 * mm
    c.drawImage(str(tmp), 5 * mm, 8 * mm, width=bw, height=bh, mask="auto")
    c.setFont(font, 9)
    urun = str(siparis.get("urun_adi", "") or "")[:20]
    c.drawCentredString(w / 2, 4 * mm, f"{urun}  |  {sku}")
    c.showPage()  # sayfa başına 1 etiket
    c.save()
    return cikti_yolu
