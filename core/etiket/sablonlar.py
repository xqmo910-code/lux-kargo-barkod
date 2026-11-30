"""Excel örnek şablon üretimi."""
from pathlib import Path

from openpyxl import Workbook

BASLIKLAR = ["Sipariş No", "Tarih", "Ürün Adı", "Ürün SKU", "Adet",
             "Müşteri Ad", "Adres", "İl", "Telefon"]

ORNEK_SATIRLAR = [
    ["SP20260001", "2026-11-30", "Pamuk Tişört (Beyaz, M)", "TSRT-BYZ-M", 2, "Ayşe Yılmaz", "Cumhuriyet Cad. No:12 D:5", "İstanbul", "0532 000 00 01"],
    ["SP20260002", "2026-11-30", "Deri Cüzdan", "", 1, "Mehmet Demir", "Atatürk Mah. No:3", "Ankara", "0532 000 00 02"],
]


def sablon_olustur(yol) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "Siparişler"
    ws.append(BASLIKLAR)
    for satir in ORNEK_SATIRLAR:
        ws.append(list(satir))
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 18
    Path(yol).parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(yol))
    return Path(yol)
