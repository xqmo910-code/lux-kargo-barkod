"""Windows uyarlı yazıcı yardımcıları.

Yöntemler:
1. Qt (QPrinterInfo) ile yazıcı listeleme — Windows'ta yazıcıları görür.
2. Windows Shell "print" fiili (ShellExecuteW) ile PDF'i varsayılan
yazıcıya doğrudan gönderme — PDF görüntüleyici açmadan basar.
   os.startfile(..., "print") aynı işi yapar; ctypes fallback olarak durur.

Not: Bu modül QtPdf gerektirmez; PDF render QtPdf olmadığı için
sistem yazdırma kullanılır. Linux kaldırıldığında bu dosya kalır.
"""
import ctypes
import os
import sys
from pathlib import Path


def yazicilari_listele() -> list[str]:
    """Windows'taki yazıcı adlarını listeler."""
    try:
        from PyQt6.QtPrintSupport import QPrinterInfo
        return [p.printerName() for p in QPrinterInfo.availablePrinters()]
    except Exception:
        return []


def pdf_yazdir(pdf_yolu) -> bool:
    """PDF'yi Windows varsayılan yazıcıya gönderir. Başarılıysa True.

    Windows: ShellExecuteW(..., "print", ...) — PDF uygulaması açmadan basar.
    Diğer: os.startfile / ShellExecute fallback (test ortamında False dönebilir).
    """
    yol = Path(pdf_yolu)
    if not yol.exists():
        return False
    # 1) Windows ShellExecuteW "print"
    if sys.platform == "win32":
        try:
            h = ctypes.windll.shell32.ShellExecuteW(None, "print", str(yol), None, None, 0)
            return int(h) > 32
        except Exception:
            pass
    # 2) Genelleştirilmiş fallback (Windows'ta os.startfile da print fiilini kullanır)
    try:
        if sys.platform == "win32":
            os.startfile(str(yol), "print")  # noqa: S606 - kullanıcı PDF'i
            return True
    except Exception:
        return False
    return False
