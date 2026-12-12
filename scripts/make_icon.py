#!/usr/bin/env python3
"""Desenha o ícone do projeto (packaging/dwds-recomp.png, 256x256) com o Qt.

Arte própria (nada do jogo), no estilo da interface do Data Squad: hexágono com
moldura prateada, espaço azul-marinho com estrelas e piso de grade ciano, "DS"
amarelo com contorno azul (as cores do logo) e uma placa vermelha (a do "Action"). Rode de novo só se quiser mudar o desenho.

    .venv/bin/python scripts/make_icon.py
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (QBrush, QColor, QFont, QGuiApplication, QImage, QLinearGradient, QPainter,  # noqa: E402
                           QPainterPath, QPen, QRadialGradient)

OUT = Path(__file__).resolve().parent.parent / "packaging" / "dwds-recomp.png"


def main():
    app = QGuiApplication(sys.argv[:1])  # noqa: F841
    img = QImage(256, 256, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    # escudo: hexágono com moldura prateada
    def hexagon(m):
        pts = [(128, 6 + m), (238 - m, 66 + m * 0.5), (238 - m, 190 - m * 0.5), (128, 250 - m),
               (18 + m, 190 - m * 0.5), (18 + m, 66 + m * 0.5)]
        path = QPainterPath()
        path.moveTo(*pts[0])
        for x, y in pts[1:]:
            path.lineTo(x, y)
        path.closeSubpath()
        return path
    rim = QLinearGradient(0, 0, 0, 256)
    rim.setColorAt(0, QColor("#f4f7fc"))
    rim.setColorAt(0.5, QColor("#cfd7e6"))
    rim.setColorAt(1, QColor("#56627c"))
    p.fillPath(hexagon(0), QBrush(rim))
    inner = hexagon(9)
    g = QLinearGradient(0, 0, 0, 256)
    g.setColorAt(0, QColor("#02040b"))
    g.setColorAt(0.6, QColor("#061533"))
    g.setColorAt(1, QColor("#0a2a55"))
    p.fillPath(inner, QBrush(g))
    p.save()
    p.setClipPath(inner)
    seed = 7
    for _ in range(70):                    # estrelas
        seed = seed * 16807 % 2147483647
        x = seed % 256
        seed = seed * 16807 % 2147483647
        y = seed % 150
        p.fillRect(QRectF(x, y, 2, 2), QColor(200, 230, 255, 170))
    glow = QRadialGradient(QPointF(128, 210), 150)
    glow.setColorAt(0, QColor(40, 210, 240, 110))
    glow.setColorAt(1, QColor(40, 210, 240, 0))
    p.fillRect(0, 0, 256, 256, QBrush(glow))
    p.setPen(QPen(QColor(63, 230, 255, 90), 2))
    for k in range(6):                     # piso de grade
        y = 170 + 80 * (k / 5) ** 1.8
        p.drawLine(QPointF(0, y), QPointF(256, y))
    for a in range(-6, 7):
        p.drawLine(QPointF(128 + a * 4, 170), QPointF(128 + a * 40, 256))
    p.restore()
    p.setPen(QPen(QColor("#3fe6ff"), 2))
    p.drawPath(inner)
    # letras no estilo do logo
    f = QFont("DejaVu Sans", 86)
    f.setBold(True)
    f.setItalic(True)
    text = QPainterPath()
    text.addText(QPointF(46, 146), f, "DS")
    p.setPen(QPen(QColor("#0d2f7a"), 12, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPath(text)
    tg = QLinearGradient(0, 60, 0, 150)
    tg.setColorAt(0, QColor("#fff27a"))
    tg.setColorAt(1, QColor("#ffc21f"))
    p.fillPath(text, QBrush(tg))
    # placa vermelha com moldura prateada
    def plate(m, x0, y0, x1, y1):
        h = (y1 - y0) / 2
        path = QPainterPath()
        path.moveTo(x0 + h * 0.6 + m, y0 + m)
        path.lineTo(x1 - h * 0.6 - m, y0 + m)
        path.lineTo(x1 - m, y0 + h)
        path.lineTo(x1 - h * 0.6 - m, y1 - m)
        path.lineTo(x0 + h * 0.6 + m, y1 - m)
        path.lineTo(x0 + m, y0 + h)
        path.closeSubpath()
        return path
    p.fillPath(plate(0, 40, 168, 216, 204), QBrush(rim))
    red = QLinearGradient(0, 168, 0, 204)
    red.setColorAt(0, QColor("#e6394a"))
    red.setColorAt(1, QColor("#8a1020"))
    p.fillPath(plate(3, 40, 168, 216, 204), QBrush(red))
    for x in range(72, 190, 20):           # "dados" na placa
        p.fillRect(QRectF(x, 183, 11, 6), QColor(255, 255, 255, 210))
    p.end()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(OUT))
    print(OUT)


if __name__ == "__main__":
    main()
