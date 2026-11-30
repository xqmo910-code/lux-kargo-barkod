# Lux Kargo Etiketi + Barkod

Bağımsız proje — başka Lux ürününe bağlı değildir. Fatura basma içermez.

Kargo etiketi (A5) ve barkod etiketi (50x25 / 100x50 mm) PDF'leri üretir.
Siparişler Excel (.xlsx) veya manuel girişle eklenir.

## Kurulum (Debian 13)

```bash
sudo apt install python3-pyqt6 python3-venv libgl1 libegl1 libxkbcommon-x11-0 fonts-liberation fonts-dejavu
python3 -m venv .venv && source .venv/bin/activate
pip install PyQt6 openpyxl reportlab platformdirs pyinstaller python-barcode Pillow
```

## Çalıştırma

```bash
python main.py
```

İlk açılışta firma bilgileri sihirbazı açılır. PDF'ler Belgeler/LuxKargoBarkod altında, sabit klasör düzeninde (YIL/AY/siparis_no_kargo.pdf) kaydedilir. Veriler kullanıcı veri klasöründeki kargo.db dosyasında tutulur.

## Windows exe

`.github/workflows/build-windows.yml` (windows-latest, Python 3.13) `pyinstaller --onefile --windowed --name LuxKargoBarkod main.py` ile exe üretir ve artifact olarak yükler.
