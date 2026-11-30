"""Lisans doğrulama (Primespoof Lisans Portalı).

- Varsayılan: Temel API (api-basic.php) — sadece api_token gerekir.
- Ortam değişkenleri ENC_KEY (64 hex) + HMAC_SECRET tanımlıysa
  Güvenli API (api.php, AES-256-CBC + HMAC-SHA256) kullanılır.
- api_token öncelik sırası: LUX_LISANS_API_TOKEN (env) > gömülü varsayılan.
  NOT: İstemciye gömülü token exe içinden çıkarılabilir — üretimde
  güvenli API + ayrı anahtarlar tercih edilmelidir.
"""
import base64
import hashlib
import hmac
import json
import os
import platform
import secrets
import time
import uuid
from datetime import datetime, timezone

import requests

from core import config

# --- Portal ayarları (lux_barkod uygulaması) ---
API_URL_BASIC = "https://l.primespoof.com/v2/api-basic.php"
API_URL_SECURE = "https://l.primespoof.com/v2/api.php"
USER_ID = 3
APP_NAME = "lux_barkod"
# Gömülü varsayılan token; env LUX_LISANS_API_TOKEN ile ezilebilir.
API_TOKEN = os.environ.get(
    "LUX_LISANS_API_TOKEN",
    "1de33feb8097ae49a2e5af562a2c2bf7f601367db6fb9b011e5b3864408ad996",
)
HEADERS = {"User-Agent": "Mozilla/5.0 (LuxKargoBarkod)", "Content-Type": "application/json"}
TIMEOUT = 10


def hwid_al() -> str:
    """Kalıcı cihaz kimliği: ilk çalışta üretilir, ayarlara kaydedilir."""
    hwid = (config.al("lisans_hwid", "") or "").strip()
    if hwid:
        return hwid
    ham = f"{platform.node()}|{platform.machine()}|{uuid.uuid4()}"
    hwid = hashlib.sha256(ham.encode()).hexdigest()[:32]
    config.ayarla("lisans_hwid", hwid)
    return hwid


def _basic_dogrula(lisans: str, hwid: str) -> dict:
    resp = requests.post(
        API_URL_BASIC,
        json={
            "user_id": USER_ID,
            "api_token": API_TOKEN,
            "application_name": APP_NAME,
            "action": "validate",
            "license": lisans.strip(),
            "hwid": hwid,
        },
        headers=HEADERS,
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    return resp.json()


def _secure_dogrula(lisans: str, hwid: str) -> dict:
    """AES-256-CBC + HMAC-SHA256 (kılavuz bölüm 3)."""
    from cryptography.hazmat.primitives import padding
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

    enc_key = bytes.fromhex(os.environ["LUX_LISANS_ENC_KEY"])
    hmac_secret = os.environ["LUX_LISANS_HMAC_SECRET"].encode()
    payload = json.dumps({
        "api_token": API_TOKEN,
        "application_name": APP_NAME,
        "action": "validate",
        "license": lisans.strip(),
        "hwid": hwid,
        "timestamp": int(time.time()),
        "nonce": secrets.token_hex(32),
    }).encode()
    iv = os.urandom(16)
    padder = padding.PKCS7(128).padder()
    padded = padder.update(payload) + padder.finalize()
    encryptor = Cipher(algorithms.AES(enc_key), modes.CBC(iv)).encryptor()
    ciphertext = encryptor.update(padded) + encryptor.finalize()
    encrypted_data = base64.b64encode(iv + ciphertext).decode()
    signature = hmac.new(hmac_secret, encrypted_data.encode(), hashlib.sha256).hexdigest()
    resp = requests.post(
        API_URL_SECURE,
        json={"user_id": USER_ID, "encrypted_data": encrypted_data, "signature": signature},
        headers=HEADERS,
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    resp_sig = resp.headers.get("X-Response-Signature", "")
    expected = hmac.new(hmac_secret, resp.content, hashlib.sha256).hexdigest()
    if not resp_sig or not hmac.compare_digest(expected, resp_sig.strip()):
        raise ValueError("Sunucu yanıt imzası geçersiz!")
    return resp.json()


def dogrula(lisans: str) -> tuple[bool, dict, str]:
    """(geçerli_mi, ham_yanıt, hata_mesajı) döner; ağ hatasında (False, {}, msg)."""
    lisans = (lisans or "").strip()
    if not lisans:
        return False, {}, "Lisans anahtarı boş olamaz."
    try:
        if os.environ.get("LUX_LISANS_ENC_KEY") and os.environ.get("LUX_LISANS_HMAC_SECRET"):
            sonuc = _secure_dogrula(lisans, hwid_al())
        else:
            sonuc = _basic_dogrula(lisans, hwid_al())
    except requests.RequestException as e:
        return False, {}, f"Sunucuya ulaşılamadı: {e}"
    except Exception as e:  # şifreleme/imza vb.
        return False, {}, f"Doğrulama hatası: {e}"
    if sonuc.get("status") == "valid":
        return True, sonuc, ""
    return False, sonuc, sonuc.get("message") or "Lisans geçersiz veya engelli."


def etkinlestir(lisans: str) -> tuple[bool, str]:
    """Doğrulayıp başarılıysa lisansı + bitiş tarihini kaydet."""
    ok, sonuc, mesaj = dogrula(lisans)
    if not ok:
        return False, mesaj
    veri = sonuc.get("data") or {}
    config.ayarla("lisans_anahtari", lisans.strip())
    config.ayarla("lisans_bitis", str(veri.get("expiryend") or ""))
    config.ayarla("lisans_son_kontrol", datetime.now(timezone.utc).isoformat(timespec="seconds"))
    return True, "Lisans etkinleştirildi."


def lisans_durumu() -> dict:
    return {
        "anahtar": config.al("lisans_anahtari", "") or "",
        "bitis": config.al("lisans_bitis", "") or "",
        "hwid": hwid_al(),
    }


def baslarken_kontrol_et() -> tuple[bool, str]:
    """Açılış kapısı: kayıtlı lisans yoksa/ geçersizse False döner.

    Ağ hatasında daha önce doğrulanmış ve süresi dolmamış lisansla
    girişe izin verilir (çevrimdışı toleransı)."""
    kayitli = (config.al("lisans_anahtari", "") or "").strip()
    if not kayitli:
        return False, "Lisans anahtarı gerekli."
    ok, sonuc, mesaj = dogrula(kayitli)
    if ok:
        veri = sonuc.get("data") or {}
        if veri.get("expiryend"):
            config.ayarla("lisans_bitis", str(veri["expiryend"]))
        config.ayarla("lisans_son_kontrol", datetime.now(timezone.utc).isoformat(timespec="seconds"))
        return True, ""
    # Ağ hatasıysa: son başarılı kontrol 14 gün içindeyse ve yerel
    # bitiş geçmediyse çevrimdışı izin ver (süresiz bypass yok).
    if "ulaşılamadı" in mesaj:
        son = (config.al("lisans_son_kontrol", "") or "").strip()
        bitis = (config.al("lisans_bitis", "") or "").strip()
        try:
            son_dt = datetime.fromisoformat(son.replace("Z", "+00:00")) if son else None
            bitis_dt = datetime.fromisoformat(bitis.replace("Z", "+00:00")) if bitis else None
            simdi = datetime.now(timezone.utc)
            if son_dt and (simdi - son_dt).days <= 14 and (bitis_dt is None or bitis_dt > simdi):
                return True, ""
        except ValueError:
            pass
    return False, mesaj
