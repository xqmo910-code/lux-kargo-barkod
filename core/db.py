"""SQLite veritabanı işlemleri."""
import sqlite3
from datetime import datetime
from pathlib import Path

from core.paths import VERITABANI


def baglan():
    VERITABANI.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(VERITABANI))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = baglan()
    try:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS ayarlar (
            anahtar TEXT PRIMARY KEY,
            deger TEXT
        );
        CREATE TABLE IF NOT EXISTS firma_bilgi (
            anahtar TEXT PRIMARY KEY,
            deger TEXT
        );
        CREATE TABLE IF NOT EXISTS siparisler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            siparis_no TEXT UNIQUE,
            tarih TEXT,
            urun_adi TEXT,
            urun_sku TEXT,
            adet INTEGER,
            musteri_ad TEXT,
            musteri_adres TEXT,
            musteri_il TEXT,
            musteri_telefon TEXT,
            durum TEXT DEFAULT 'Yeni'
        );
        CREATE TABLE IF NOT EXISTS etiket_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            siparis_no TEXT,
            etiket_tipi TEXT,
            olusturma_tarihi TEXT,
            pdf_yolu TEXT
        );
        """)
        conn.commit()
    finally:
        conn.close()


# --- ayarlar ---
def ayar_get(anahtar, varsayilan=""):
    conn = baglan()
    try:
        cur = conn.execute("SELECT deger FROM ayarlar WHERE anahtar=?", (anahtar,))
        satir = cur.fetchone()
        return satir[0] if satir else varsayilan
    finally:
        conn.close()


def ayar_kaydet(anahtar, deger):
    conn = baglan()
    try:
        conn.execute("INSERT OR REPLACE INTO ayarlar (anahtar, deger) VALUES (?,?)", (anahtar, str(deger)))
        conn.commit()
    finally:
        conn.close()


# --- firma_bilgi ---
FIRMA_ANAHTARLARI = ("unvan", "adres", "telefon", "email", "logo_yolu")


def firma_get_all() -> dict:
    conn = baglan()
    try:
        cur = conn.execute("SELECT anahtar, deger FROM firma_bilgi")
        return {r[0]: (r[1] or "") for r in cur.fetchall()}
    finally:
        conn.close()


def firma_get(anahtar, varsayilan=""):
    return firma_get_all().get(anahtar, varsayilan)


def firma_var_mi() -> bool:
    return bool(firma_get("unvan", "").strip())


def firma_kaydet(bilgi: dict) -> None:
    conn = baglan()
    try:
        for k in FIRMA_ANAHTARLARI:
            conn.execute("INSERT OR REPLACE INTO firma_bilgi (anahtar, deger) VALUES (?,?)",
                         (k, str(bilgi.get(k, "") or "")))
        conn.commit()
    finally:
        conn.close()


# --- siparisler ---
def siparis_ekle(s: dict) -> int | None:
    conn = baglan()
    try:
        cur = conn.execute("""INSERT OR IGNORE INTO siparisler
            (siparis_no, tarih, urun_adi, urun_sku, adet, musteri_ad, musteri_adres, musteri_il, musteri_telefon, durum)
            VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (str(s.get("siparis_no", "")).strip(), str(s.get("tarih", "") or ""),
             str(s.get("urun_adi", "") or ""), str(s.get("urun_sku", "") or ""),
             int(s.get("adet", 1) or 1), str(s.get("musteri_ad", "") or ""),
             str(s.get("musteri_adres", "") or ""), str(s.get("musteri_il", "") or ""),
             str(s.get("musteri_telefon", "") or ""), str(s.get("durum", "Yeni") or "Yeni")))
        conn.commit()
        return cur.lastrowid if cur.rowcount else None
    finally:
        conn.close()


DURUMLAR = ("Yeni", "Basıldı", "Kargoda", "Teslim Etti")


def siparisleri_listele(filtre: str = "", durum: str = "") -> list[dict]:
    conn = baglan()
    try:
        kosul, parametre = [], []
        if filtre.strip():
            f = f"%{filtre.strip()}%"
            kosul.append("(siparis_no LIKE ? OR musteri_ad LIKE ? OR urun_sku LIKE ?)")
            parametre += [f, f, f]
        if durum and durum != "Tümü":
            kosul.append("durum = ?")
            parametre.append(durum)
        sql = "SELECT * FROM siparisler"
        if kosul:
            sql += " WHERE " + " AND ".join(kosul)
        sql += " ORDER BY id DESC"
        cur = conn.execute(sql, parametre)
        return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def siparis_get_id(siparis_id: int) -> dict | None:
    conn = baglan()
    try:
        cur = conn.execute("SELECT * FROM siparisler WHERE id=?", (siparis_id,))
        r = cur.fetchone()
        return dict(r) if r else None
    finally:
        conn.close()


def siparis_guncelle(siparis_id: int, alanlar: dict) -> None:
    izinli = {"siparis_no", "tarih", "urun_adi", "urun_sku", "adet", "musteri_ad",
              "musteri_adres", "musteri_il", "musteri_telefon", "durum"}
    parcalar = [(k, v) for k, v in alanlar.items() if k in izinli]
    if not parcalar:
        return
    sql = "UPDATE siparisler SET " + ", ".join(f"{k}=?" for k, _ in parcalar) + " WHERE id=?"
    conn = baglan()
    try:
        conn.execute(sql, [v for _, v in parcalar] + [siparis_id])
        conn.commit()
    finally:
        conn.close()


# --- etiket_log ---
def etiket_log_ekle(siparis_no: str, etiket_tipi: str, pdf_yolu) -> None:
    conn = baglan()
    try:
        conn.execute("INSERT INTO etiket_log (siparis_no, etiket_tipi, olusturma_tarihi, pdf_yolu) VALUES (?,?,?,?)",
                     (str(siparis_no), str(etiket_tipi), datetime.now().isoformat(timespec="seconds"), str(pdf_yolu)))
        conn.commit()
    finally:
        conn.close()
