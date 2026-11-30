"""Barkod etiketi PDF üretimi (boyut ayarlı)."""
import secrets
import string
import tempfile
from pathlib import Path

import barcode
from barcode.writer import ImageWriter
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

from core import db
from core.boyutlar import VARSAYILAN_BARKOD, barkod_boyut_mm, YAZI_BOYUTU_SECENEKLERI
from core.etiket.fontlar import font_kaydet as _font_kaydet


def sku_uret() -> str:
    return "PKT-" + "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))


def barkod_etiketi_uret(siparis: dict, boyut: str, cikti_yolu, font: str = "", yazi_boyutu: str = "") -> Path:
    wmm, hmm = barkod_boyut_mm(boyut or VARSAYILAN_BARKOD)
    w, h = wmm * mm, hmm * mm
    olcek = YAZI_BOYUTU_SECENEKLERI.get(yazi_boyutu, 1.0)
    font_ad = _font_kaydet(font)
    sku = str(siparis.get("urun_sku", "") or "").strip()
    if not sku:
        sku = sku_uret()
        if siparis.get("id"):
            db.siparis_guncelle(int(siparis["id"]), {"urun_sku": sku})
        siparis["urun_sku"] = sku
    cikti_yolu = Path(cikti_yolu)
    cikti_yolu.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="luxbarkod_")) / "barkod.png"
    barcode.get("code128", sku, writer=ImageWriter()).save(str(tmp.with_suffix("")),
        {"module_width": 0.35, "module_height": 10, "font_size": 9, "text_distance": 2, "write_text": False})
    c = canvas.Canvas(str(cikti_yolu), pagesize=(w, h))
    bw = w - 10 * mm
    bh = h - 16 * mm if h > 20 * mm else h - 12 * mm
    c.drawImage(str(tmp), 5 * mm, 8 * mm, width=bw, height=bh, mask="auto")
    urun = str(siparis.get("urun_adi", "") or "")[:20]
    yazi = f"{urun}  |  {sku}"
    max_gen = w - 6 * mm
    boyut_pt = 9 * olcek
    while boyut_pt > 4 and stringWidth(yazi, font_ad, boyut_pt) > max_gen:
        boyut_pt -= 0.5
    c.setFont(font_ad, boyut_pt)
    c.drawCentredString(w / 2, 4 * mm, yazi)
    c.showPage()  # sayfa başına 1 etiket
    c.save()
    try:
        tmp.unlink(missing_ok=True)
        tmp.parent.rmdir()
    except OSError:
        pass
    return cikti_yolu
