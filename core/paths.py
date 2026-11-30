"""Platforma duyarlı yol tanımları.

ASLA hardcode yol kullanılmaz; tüm yollar platformdirs üzerinden üretilir.
"""
import os
import re
from pathlib import Path
from datetime import datetime

import platformdirs

APP_NAME = "LuxKargoBarkod"

VERITABANI = Path(platformdirs.user_data_dir(APP_NAME)) / "kargo.db"
AYARLAR = Path(platformdirs.user_config_dir(APP_NAME)) / "ayarlar.json"
PDF_OUTPUT = Path(platformdirs.user_documents_dir()) / APP_NAME

for _p in (VERITABANI.parent, AYARLAR.parent, PDF_OUTPUT):
    os.makedirs(_p, exist_ok=True)


def pdf_yolu(siparis_no: str, etiket_tipi: str) -> Path:
    """PDF_OUTPUT/2026/11/{siparis_no}_kargo.pdf biçiminde yol üretir."""
    simdi = datetime.now()
    klasor = PDF_OUTPUT / f"{simdi.year:04d}" / f"{simdi.month:02d}"
    os.makedirs(klasor, exist_ok=True)
    temiz_no = re.sub(r'[\\/:*?"<>|]+', "-", str(siparis_no).strip()).strip(". ") or "siparis"
    return klasor / f"{temiz_no}_{etiket_tipi}.pdf"
