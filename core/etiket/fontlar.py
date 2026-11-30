import sys
from pathlib import Path

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


def _adaylar():
    kokler = [Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))]
    aday = []
    for kok in kokler:
        aday.append(("Liberation Sans", kok / "fonts" / "LiberationSans-Regular.ttf",
                     kok / "fonts" / "LiberationSans-Bold.ttf"))
        aday.append(("DejaVu Sans", kok / "fonts" / "DejaVuSans.ttf",
                     kok / "fonts" / "DejaVuSans-Bold.ttf"))
    aday += [
        ("Liberation Sans", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
        ("DejaVu Sans", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    return aday


def font_kaydet(istenen: str = ""):
    aday = _adaylar()
    for ad, normal, bold in aday:
        try:
            pdfmetrics.getFont(ad)
            continue
        except Exception:
            pass
        try:
            if not Path(normal).exists() or not Path(bold).exists():
                continue
            pdfmetrics.registerFont(TTFont(ad, str(normal)))
            pdfmetrics.registerFont(TTFont(ad + "-Bold", str(bold)))
            pdfmetrics.registerFontFamily(ad, normal=ad, bold=ad + "-Bold")
        except Exception:
            continue
    if istenen:
        try:
            pdfmetrics.getFont(istenen)
            return istenen
        except Exception:
            pass
    for ad, _, _ in aday:
        try:
            pdfmetrics.getFont(ad)
            return ad
        except Exception:
            continue
    return "Helvetica"
