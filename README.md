# Lux Kargo Etiketi + Barkod

Bağımsız proje — başka Lux ürününe bağlı değildir. Fatura basma içermez.

Kargo etiketi ve barkod etiketi PDF'leri üretir.
Siparişler Excel (.xlsx) veya manuel girişle eklenir.

## Kurulum (Debian 13)

```bash
sudo apt install python3-venv libgl1 libegl1 libxkbcommon-x11-0 fonts-liberation fonts-dejavu
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Çalıştırma

```bash
python main.py
```

İlk açılışta lisans etkinleştirme penceresi gelir; sonra firma bilgileri
sihirbazı açılır. PDF'ler Belgeler/LuxKargoBarkod altında, sabit klasör
düzeninde (YIL/AY/siparis_no_kargo.pdf) kaydedilir. Veriler kullanıcı
veri klasöründeki kargo.db dosyasında tutulur.

## Lisans

- Uygulama: `lux_barkod` (Primespoof Lisans Portalı, kullanıcı 3)
- Açılışta lisans anahtarı sorulur; HWID cihaz kodu pencerede gösterilir.
- İnternet yoksa, son başarılı kontrolün üzerinden 14 gün geçmediyse
  ve lisans süresi dolmadıysa girişe izin verilir.

## Windows exe

`.github/workflows/build-windows.yml` (windows-latest, Python 3.13)
`python -m PyInstaller build.spec` ile exe üretir ve artifact olarak yükler.
