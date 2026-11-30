"""Etiket boyut tanımları ve varsayılan ayarlar."""
from reportlab.lib.pagesizes import A4, A5, A6
from reportlab.lib.units import mm

# Kargo etiketi boyutları: anahtar -> (genişlik_mm, yükseklik_mm)
KARGO_BOYUTLARI = {
    "A5 (148x210)": (148, 210),
    "A6 (105x148)": (105, 148),
    "A4 (210x297)": (210, 297),
    "100x100": (100, 100),
    "100x150": (100, 150),
}
# Barkod etiketi boyutları
BARKOD_BOYUTLARI = {
    "50x25": (50, 25),
    "100x50": (100, 50),
    "30x20": (30, 20),
    "50x30": (50, 30),
    "40x30": (40, 30),
    "58x40": (58, 40),
    "60x40": (60, 40),
    "80x50": (80, 50),
    "100x150": (100, 150),
}
FONT_SECENEKLERI = ("Liberation Sans", "DejaVu Sans")
YAZI_BOYUTU_SECENEKLERI = {"Küçük (9pt)": 0.85, "Normal (11pt)": 1.0, "Büyük (13pt)": 1.18}

VARSAYILAN_KARGO = "A5 (148x210)"
VARSAYILAN_BARKOD = "50x25"
VARSAYILAN_FONT = "Liberation Sans"
VARSAYILAN_YAZI = "Normal (11pt)"


def kargo_boyut_mm(anahtar: str) -> tuple:
    return KARGO_BOYUTLARI.get(anahtar, KARGO_BOYUTLARI[VARSAYILAN_KARGO])


def barkod_boyut_mm(anahtar: str) -> tuple:
    return BARKOD_BOYUTLARI.get(anahtar, BARKOD_BOYUTLARI[VARSAYILAN_BARKOD])
