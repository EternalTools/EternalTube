# -*- coding: utf-8 -*-
"""EternalTube — desenhos (logo, ícone, anel da porcentagem, avatar redondo), no estilo da
família Eternal: verde / laranja / azul / amarelo + linha vermelha, fundo escuro."""
from PySide6 import QtCore, QtGui

VERDE = QtGui.QColor("#3ddc84")
LARANJA = QtGui.QColor("#ff9f43")
AZUL = QtGui.QColor("#4aa3ff")
AMARELO = QtGui.QColor("#ffd43b")
VERMELHO = QtGui.QColor("#ff5c5c")
CIANO = QtGui.QColor("#4dd0e1")
FUNDO = QtGui.QColor("#15171c")
PAINEL = QtGui.QColor("#1d2027")
TEXTO = QtGui.QColor("#e8e8e8")
APAGADO = QtGui.QColor("#8a8f98")


def desenhar_logo(p: QtGui.QPainter, r: QtCore.QRectF, fundo=True):
    """Tela azul com o triângulo amarelo, a fita de filme laranja embaixo, a linha vermelha
    da família e a bolinha verde com a seta de baixar."""
    p.save()
    p.setRenderHint(QtGui.QPainter.Antialiasing, True)
    s = min(r.width(), r.height())
    q = QtCore.QRectF(r.center().x() - s / 2, r.center().y() - s / 2, s, s)
    if fundo:
        p.setPen(QtCore.Qt.NoPen)
        p.setBrush(PAINEL)
        p.drawRoundedRect(q, s * 0.2, s * 0.2)
    # tela
    t = QtCore.QRectF(q.left() + s * 0.15, q.top() + s * 0.17, s * 0.7, s * 0.47)
    p.setPen(QtGui.QPen(AZUL, max(1.5, s * 0.045)))
    p.setBrush(QtGui.QColor(20, 32, 46))
    p.drawRoundedRect(t, s * 0.07, s * 0.07)
    # triângulo
    c = t.center()
    tri = QtGui.QPolygonF([QtCore.QPointF(c.x() - s * 0.09, c.y() - s * 0.11),
                           QtCore.QPointF(c.x() + s * 0.12, c.y()),
                           QtCore.QPointF(c.x() - s * 0.09, c.y() + s * 0.11)])
    p.setPen(QtCore.Qt.NoPen)
    p.setBrush(AMARELO)
    p.drawPolygon(tri)
    # furinhos de película laranja na borda de baixo da tela
    p.setBrush(LARANJA)
    for i in range(5):
        x = t.left() + s * (0.07 + i * 0.12)
        p.drawRoundedRect(QtCore.QRectF(x, t.bottom() - s * 0.085, s * 0.06, s * 0.04), s * 0.01, s * 0.01)
    # linha vermelha da família
    p.setPen(QtGui.QPen(VERMELHO, max(1.5, s * 0.045), QtCore.Qt.SolidLine, QtCore.Qt.RoundCap))
    y = q.top() + s * 0.79
    p.drawLine(QtCore.QPointF(q.left() + s * 0.17, y), QtCore.QPointF(q.left() + s * 0.6, y))
    # bolinha verde com a seta de baixar
    cc = QtCore.QPointF(q.left() + s * 0.76, q.top() + s * 0.77)
    p.setPen(QtGui.QPen(FUNDO, max(1.0, s * 0.02)))
    p.setBrush(VERDE)
    p.drawEllipse(cc, s * 0.135, s * 0.135)
    p.setPen(QtGui.QPen(FUNDO, max(1.5, s * 0.04), QtCore.Qt.SolidLine, QtCore.Qt.RoundCap,
                        QtCore.Qt.RoundJoin))
    p.setBrush(QtCore.Qt.NoBrush)
    p.drawLine(cc + QtCore.QPointF(0, -s * 0.07), cc + QtCore.QPointF(0, s * 0.06))
    seta = QtGui.QPainterPath()
    seta.moveTo(cc + QtCore.QPointF(-s * 0.055, s * 0.01))
    seta.lineTo(cc + QtCore.QPointF(0, s * 0.065))
    seta.lineTo(cc + QtCore.QPointF(s * 0.055, s * 0.01))
    p.drawPath(seta)
    p.restore()


def icone(tamanhos=(16, 24, 32, 48, 64, 128, 256)):
    ic = QtGui.QIcon()
    for t in tamanhos:
        img = QtGui.QImage(t, t, QtGui.QImage.Format_ARGB32_Premultiplied)
        img.fill(QtCore.Qt.transparent)
        p = QtGui.QPainter(img)
        desenhar_logo(p, QtCore.QRectF(0, 0, t, t))
        p.end()
        ic.addPixmap(QtGui.QPixmap.fromImage(img))
    return ic


def salvar_icone(caminho_ico, caminho_png=None):
    img = QtGui.QImage(256, 256, QtGui.QImage.Format_ARGB32_Premultiplied)
    img.fill(QtCore.Qt.transparent)
    p = QtGui.QPainter(img)
    desenhar_logo(p, QtCore.QRectF(0, 0, 256, 256))
    p.end()
    ok = img.save(caminho_ico, "ICO")
    if caminho_png:
        img.save(caminho_png, "PNG")
    return ok


def desenhar_anel(p: QtGui.QPainter, r: QtCore.QRectF, fracoes, texto, subtexto):
    """Anel da porcentagem: fatias (fração, cor) e o número no meio."""
    p.save()
    p.setRenderHint(QtGui.QPainter.Antialiasing, True)
    s = min(r.width(), r.height())
    q = QtCore.QRectF(r.center().x() - s / 2, r.center().y() - s / 2, s, s)
    esp = s * 0.11
    a = q.adjusted(esp / 2 + 2, esp / 2 + 2, -esp / 2 - 2, -esp / 2 - 2)
    p.setPen(QtGui.QPen(QtGui.QColor("#2a2e37"), esp, QtCore.Qt.SolidLine, QtCore.Qt.FlatCap))
    p.drawArc(a, 0, 360 * 16)
    inicio = 90 * 16
    for frac, cor in fracoes:
        if frac <= 0:
            continue
        span = -int(round(360 * 16 * min(1.0, frac)))
        p.setPen(QtGui.QPen(cor, esp, QtCore.Qt.SolidLine, QtCore.Qt.FlatCap))
        p.drawArc(a, inicio, span)
        inicio += span
    f = QtGui.QFont(p.font())
    f.setPixelSize(max(10, int(s * 0.2)))
    f.setBold(True)
    p.setFont(f)
    p.setPen(TEXTO)
    p.drawText(q.adjusted(0, -s * 0.08, 0, -s * 0.08), QtCore.Qt.AlignCenter, texto)
    f.setPixelSize(max(8, int(s * 0.075)))
    f.setBold(False)
    p.setFont(f)
    p.setPen(APAGADO)
    p.drawText(q.adjusted(s * 0.2, s * 0.2, -s * 0.2, s * 0.2),
               QtCore.Qt.AlignCenter | QtCore.Qt.TextWordWrap, subtexto)
    p.restore()


def avatar_redondo(dados: bytes | None, tamanho: int, letra: str = "?") -> QtGui.QPixmap:
    pm = QtGui.QPixmap(tamanho, tamanho)
    pm.fill(QtCore.Qt.transparent)
    p = QtGui.QPainter(pm)
    p.setRenderHint(QtGui.QPainter.Antialiasing, True)
    p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform, True)
    caminho = QtGui.QPainterPath()
    caminho.addEllipse(QtCore.QRectF(0, 0, tamanho, tamanho))
    img = QtGui.QImage()
    if dados and img.loadFromData(dados):
        p.setClipPath(caminho)
        lado = min(img.width(), img.height())
        rec = QtCore.QRect((img.width() - lado) // 2, (img.height() - lado) // 2, lado, lado)
        p.drawImage(QtCore.QRectF(0, 0, tamanho, tamanho), img, QtCore.QRectF(rec))
    else:
        p.setPen(QtCore.Qt.NoPen)
        p.setBrush(QtGui.QColor("#2a2e37"))
        p.drawPath(caminho)
        f = QtGui.QFont()
        f.setPixelSize(int(tamanho * 0.45))
        f.setBold(True)
        p.setFont(f)
        p.setPen(APAGADO)
        p.drawText(QtCore.QRectF(0, 0, tamanho, tamanho), QtCore.Qt.AlignCenter, (letra or "?")[:1].upper())
    p.end()
    return pm


def marca_de_selecao(pasta):
    """✓ branco para as caixinhas marcadas (arquivo PNG usado no estilo)."""
    import os
    img = QtGui.QImage(32, 32, QtGui.QImage.Format_ARGB32_Premultiplied)
    img.fill(QtCore.Qt.transparent)
    p = QtGui.QPainter(img)
    p.setRenderHint(QtGui.QPainter.Antialiasing)
    p.setPen(QtGui.QPen(QtGui.QColor("#15171c"), 4.5, QtCore.Qt.SolidLine, QtCore.Qt.RoundCap,
                        QtCore.Qt.RoundJoin))
    path = QtGui.QPainterPath()
    path.moveTo(7, 17)
    path.lineTo(13, 23)
    path.lineTo(25, 9)
    p.drawPath(path)
    p.end()
    caminho = os.path.join(pasta, "eternaltube_marca.png")
    img.save(caminho, "PNG")
    return caminho.replace("\\", "/")
