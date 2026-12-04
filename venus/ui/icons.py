"""Vector-drawn Venus application icon with a Windows ICO export."""
from __future__ import annotations
from io import BytesIO
from PySide6.QtCore import Qt, QBuffer, QIODevice
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap, QRadialGradient, QPen, QBrush

def _pixmap(size: int = 256) -> QPixmap:
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#111827"))
    p.drawEllipse(8, 8, size-16, size-16)
    grad = QRadialGradient(size*.38, size*.34, size*.65)
    grad.setColorAt(0, QColor("#c4f4ff"))
    grad.setColorAt(.38, QColor("#6c7dff"))
    grad.setColorAt(1, QColor("#4b2d8d"))
    p.setBrush(QBrush(grad))
    p.drawEllipse(size*.24, size*.22, size*.52, size*.52)
    p.setPen(QPen(QColor("#a8e9ff"), max(3, size*.018)))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(size*.08, size*.34, size*.84, size*.30)
    p.end()
    return pix

def app_icon() -> QIcon:
    return QIcon(_pixmap())

def export_ico(path: str) -> None:
    from PIL import Image
    pixmap = _pixmap(256)
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not pixmap.save(buffer, "PNG"):
        raise RuntimeError("Qt could not render the Venus icon as PNG.")
    image = Image.open(BytesIO(bytes(buffer.data()))).convert("RGBA")
    image.save(path, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])
