"""PDF font çözümleme (paketlenen fontlar öncelikli).

Windows'ta /usr/share yok; o yüzden önce proje içindeki fonts/ klasörü,
sonra Debian sistem fontları, en son Helvetica kullanılır.
PyInstaller'da fonts/ datas olarak paketlenir (build.spec).
"""
import sys
from pathlib import Path

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

_kayitli = False


def _adaylar():
    # Proje kökü: bu dosya core/etiket/fontlar.py -> kök = parents[2]; PyInstaller'da _MEIPASS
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


def font_kaydet():
    """Kayıtlı font adını döndürür (örn. 'Liberation Sans'), yoksa 'Helvetica'."""
    global _kayitli
    if _kayitli:
        for ad, _, _ in _adaylar():
            try:
                pdfmetrics.getFont(ad)
                return ad
            except Exception:
                continue
        return "Helvetica"
    for ad, normal, bold in _adaylar():
        try:
            if not Path(normal).exists() or not Path(bold).exists():
                continue
            pdfmetrics.registerFont(TTFont(ad, str(normal)))
            pdfmetrics.registerFont(TTFont(ad + "-Bold", str(bold)))
            pdfmetrics.registerFontFamily(ad, normal=ad, bold=ad + "-Bold")
            _kayitli = True
            return ad
        except Exception:
            continue
    return "Helvetica"
