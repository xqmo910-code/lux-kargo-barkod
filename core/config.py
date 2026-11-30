"""ayarlar.json okuma/yazma."""
import json
from pathlib import Path

from core.paths import AYARLAR

VARSAYILAN = {
    "barkod_boyutu": "50x25",  # "50x25" veya "100x50"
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
    AYARLAR.write_text(json.dumps(ayarlar, ensure_ascii=False, indent=2), encoding="utf-8")


def al(anahtar: str, varsayilan=None):
    return yukle().get(anahtar, varsayilan)


def ayarla(anahtar: str, deger) -> None:
    ayarlar = yukle()
    ayarlar[anahtar] = deger
    kaydet(ayarlar)
