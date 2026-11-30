"""ayarlar.json okuma/yazma."""
import json
import os
from pathlib import Path

from core.paths import AYARLAR

VARSAYILAN = {
    "kargo_boyutu": "A5 (148x210)",
    "barkod_boyutu": "50x25",
    "font_ayari": "Liberation Sans",
    "yazi_boyutu": "Normal (11pt)",
    "kopya_sayisi": 1,
    "varsayilan_yazici": "",
}


def yukle() -> dict:
    ayarlar = dict(VARSAYILAN)
    try:
        if AYARLAR.exists():
            veri = json.loads(AYARLAR.read_text(encoding="utf-8"))
            if isinstance(veri, dict):
                ayarlar.update(veri)
    except (ValueError, OSError):
        pass
    return ayarlar


def kaydet(ayarlar: dict) -> None:
    AYARLAR.parent.mkdir(parents=True, exist_ok=True)
    tmp = AYARLAR.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(ayarlar, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, AYARLAR)


def al(anahtar: str, varsayilan=None):
    return yukle().get(anahtar, varsayilan)


def ayarla(anahtar: str, deger) -> None:
    ayarlar = yukle()
    ayarlar[anahtar] = deger
    kaydet(ayarlar)
