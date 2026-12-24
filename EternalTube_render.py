# -*- coding: utf-8 -*-
"""EternalTube — tira o TIFF da página de arquivo (PySide6 + QtWebEngine).

A página é aberta num navegador escondido (o mesmo Chromium do QtWebEngine), na largura
de 1280 px com escala 1,5 (o TIFF sai com 1920 px de largura, texto nítido), e fotografada
inteira — de cima a baixo, não só a parte da tela. Páginas muito compridas são
fotografadas em pedaços e emendadas. O TIFF é gravado sem perda (LZW) com as etiquetas
ImageDescription (endereço, título, canal, datas, SHA-256 do vídeo), Software e DateTime.
"""
from __future__ import annotations

import io
import os
from datetime import datetime

from PySide6 import QtCore, QtGui, QtWidgets
from EternalTube_idioma import _t

LARGURA_CSS = 1280
ESCALA = 1.5
ALTURA_MAX_UMA_FOTO = 12000          # px do TIFF; acima disso, em pedaços
PEDACO_CSS = 2400


def _imagem_vazia(img: QtGui.QImage) -> bool:
    """Foto toda de uma cor só (o navegador ainda não desenhou)."""
    if img.isNull() or img.width() < 4 or img.height() < 4:
        return True
    c0 = img.pixel(img.width() // 2, 30)
    amostras = [(img.width() // 4, img.height() // 4), (img.width() // 2, img.height() // 3),
                (3 * img.width() // 4, img.height() // 2), (40, img.height() - 40), (img.width() // 3, 120)]
    return all(img.pixel(x, y) == c0 for x, y in amostras)


def qimage_para_pil(img: QtGui.QImage):
    from PIL import Image
    img = img.convertToFormat(QtGui.QImage.Format_RGB888)
    w, h, bpl = img.width(), img.height(), img.bytesPerLine()
    dados = bytes(img.constBits())[: bpl * h]
    return Image.frombuffer("RGB", (w, h), dados, "raw", "RGB", bpl, 1).copy()


def gravar_tiff(imagem_pil, destino: str, descricao: str = "", documento: str = "", software: str = "",
                dpi: int = 144):
    from PIL import TiffImagePlugin
    info = TiffImagePlugin.ImageFileDirectory_v2()
    if descricao:
        info[270] = descricao                    # ImageDescription
    if documento:
        info[269] = documento                    # DocumentName
    if software:
        info[305] = software                     # Software
    info[306] = datetime.now().strftime("%Y:%m:%d %H:%M:%S")   # DateTime
    tmp = destino + ".tmp"
    imagem_pil.save(tmp, format="TIFF", compression="tiff_lzw", tiffinfo=info, dpi=(dpi, dpi))
    os.replace(tmp, destino)
    return destino


class Fotografo(QtCore.QObject):
    """Fotografa um HTML inteiro e grava o TIFF. Uso assíncrono:
        f = Fotografo(); f.pronto.connect(...); f.fotografar(html, tiff, descricao=...)
    `pronto(tiff, erro)` — erro vazio quando deu certo."""
    pronto = QtCore.Signal(str, str)

    def __init__(self, parent=None, escala=ESCALA, largura=LARGURA_CSS):
        super().__init__(parent)
        self.escala = escala
        self.largura = largura
        self.view = None
        self._fila = []
        self._atual = None
        self._tentativa = 0
        self._pedacos = []

    # ── fila ────────────────────────────────────────────────────────────────
    def fotografar(self, html_path: str, tiff_path: str, descricao="", documento="", software=""):
        self._fila.append(dict(html=html_path, tiff=tiff_path, descricao=descricao, documento=documento,
                               software=software))
        if self._atual is None:
            self._proximo()

    def ocupado(self):
        return self._atual is not None or bool(self._fila)

    def _proximo(self):
        if not self._fila:
            self._atual = None
            return
        self._atual = self._fila.pop(0)
        self._tentativa = 0
        self._abrir()

    def _criar_view(self, visivel_fora_da_tela=False):
        from PySide6.QtWebEngineWidgets import QWebEngineView
        from PySide6.QtWebEngineCore import QWebEngineSettings
        if self.view is not None:
            self.view.deleteLater()
        v = QWebEngineView()
        if visivel_fora_da_tela:
            # plano B: janela de verdade, longe da área visível (algumas placas de vídeo só
            # desenham o que está numa janela mostrada)
            v.setWindowFlags(QtCore.Qt.Tool | QtCore.Qt.FramelessWindowHint | QtCore.Qt.WindowDoesNotAcceptFocus)
            v.setAttribute(QtCore.Qt.WA_ShowWithoutActivating, True)
            v.move(-30000, -30000)
        else:
            v.setAttribute(QtCore.Qt.WA_DontShowOnScreen, True)
        s = v.settings()
        s.setAttribute(QWebEngineSettings.LocalContentCanAccessFileUrls, True)
        s.setAttribute(QWebEngineSettings.ShowScrollBars, False)
        s.setAttribute(QWebEngineSettings.JavascriptEnabled, True)
        v.page().setBackgroundColor(QtCore.Qt.white)
        v.setZoomFactor(self.escala)
        v.resize(int(self.largura * self.escala), 900)
        v.loadFinished.connect(self._carregou)
        v.show()
        self.view = v

    def _abrir(self):
        self._criar_view(visivel_fora_da_tela=self._tentativa >= 1)
        self.view.load(QtCore.QUrl.fromLocalFile(os.path.abspath(self._atual["html"])))
        self._vigia = QtCore.QTimer(self)
        self._vigia.setSingleShot(True)
        self._vigia.timeout.connect(lambda: self._falhou(_t("a página demorou demais para abrir")))
        self._vigia.start(60000)

    def _carregou(self, ok):
        if not ok:
            return self._falhou(_t("o navegador interno não abriu a página"))
        self._esperar_imagens(0)

    def _esperar_imagens(self, voltas):
        js = ("(function(){document.documentElement.classList.add('captura');"
              "var ok=document.readyState=='complete';"
              "document.querySelectorAll('img').forEach(function(i){ if(!i.complete) ok=false; });"
              "return ok ? Math.ceil(Math.max(document.documentElement.scrollHeight, document.body.scrollHeight)) : -1;})()")

        def volta(h):
            if h is None or h < 0:
                if voltas > 100:
                    return self._falhou(_t("as imagens da página não terminaram de carregar"))
                QtCore.QTimer.singleShot(100, lambda: self._esperar_imagens(voltas + 1))
                return
            self._altura_css = int(h)
            self._preparar()
        self.view.page().runJavaScript(js, 0, volta)

    def _preparar(self):
        altura_px = int(self._altura_css * self.escala)
        if altura_px <= ALTURA_MAX_UMA_FOTO:
            self.view.resize(int(self.largura * self.escala), altura_px)
            QtCore.QTimer.singleShot(700, self._foto_inteira)
        else:
            self._pedacos = []
            self.view.resize(int(self.largura * self.escala), int(PEDACO_CSS * self.escala))
            QtCore.QTimer.singleShot(500, lambda: self._pedaco(0))

    def _foto_inteira(self):
        img = self.view.grab().toImage()
        if _imagem_vazia(img):
            return self._tentar_de_novo()
        self._gravar([img], [0])

    def _pedaco(self, y_css):
        self.view.page().runJavaScript(f"window.scrollTo(0,{y_css}); window.scrollY", 0,
                                       lambda real: QtCore.QTimer.singleShot(450, lambda: self._foto_pedaco(y_css, real)))

    def _foto_pedaco(self, y_css, real):
        img = self.view.grab().toImage()
        if _imagem_vazia(img) and not self._pedacos:
            return self._tentar_de_novo()
        self._pedacos.append((float(real if real is not None else y_css), img))
        prox = y_css + PEDACO_CSS
        if prox >= self._altura_css:
            imgs = [i for _, i in self._pedacos]
            ys = [int(round(y * self.escala)) for y, _ in self._pedacos]
            return self._gravar(imgs, ys)
        self._pedaco(prox)

    def _gravar(self, imagens, ys):
        try:
            from PIL import Image
            largura = imagens[0].width()
            altura = int(self._altura_css * self.escala)
            if len(imagens) == 1:
                final = qimage_para_pil(imagens[0])
            else:
                final = Image.new("RGB", (largura, altura), "white")
                for y, img in zip(ys, imagens):
                    final.paste(qimage_para_pil(img), (0, y))
            a = self._atual
            gravar_tiff(final, a["tiff"], a["descricao"], a["documento"], a["software"])
        except Exception as e:      # noqa: BLE001
            return self._falhou(_t("não deu para gravar o TIFF: {e}", e=e))
        self._terminar(a["tiff"], "")

    def _tentar_de_novo(self):
        self._tentativa += 1
        if self._tentativa > 2:
            return self._falhou(_t("o navegador interno devolveu uma imagem vazia"))
        self._abrir()

    def _falhou(self, msg):
        if self._atual is None:
            return
        self._terminar(self._atual["tiff"], msg)

    def _terminar(self, tiff, erro):
        try:
            self._vigia.stop()
        except Exception:
            pass
        self._atual = None
        self._descartar_view()
        self.pronto.emit(tiff, erro)
        QtCore.QTimer.singleShot(0, self._proximo)

    def _descartar_view(self):
        """A página do navegador precisa sumir ANTES do perfil (e da QApplication); senão o
        Chromium derruba o processo ao fechar ('Release of profile requested but
        WebEnginePage still not deleted')."""
        if self.view is None:
            return
        v, self.view = self.view, None
        try:
            v.loadFinished.disconnect(self._carregou)
        except (RuntimeError, TypeError):
            pass
        v.hide()
        pagina = v.page()
        if pagina is not None:
            pagina.deleteLater()          # a página primeiro, depois a janela dela
        v.deleteLater()

    def encerrar(self):
        """Chamar antes de fechar o programa."""
        self._fila.clear()
        self._atual = None
        self._descartar_view()
        apagar_pendentes()


def apagar_pendentes():
    """Apaga agora os objetos marcados com deleteLater (navegador incluído)."""
    for _ in range(3):
        QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)
        QtCore.QCoreApplication.processEvents(QtCore.QEventLoop.AllEvents, 50)


def fotografar_e_esperar(html_path: str, tiff_path: str, descricao="", documento="", software="",
                         timeout_ms=120000) -> str:
    """Versão que bloqueia (para autoteste e linha de comando). Precisa de QApplication."""
    app = QtWidgets.QApplication.instance()
    if app is None:
        raise RuntimeError(_t("precisa de uma QApplication"))
    f = Fotografo()
    resultado = {}
    laco = QtCore.QEventLoop()

    def fim(t, erro):
        resultado["erro"] = erro
        laco.quit()
    f.pronto.connect(fim)
    QtCore.QTimer.singleShot(timeout_ms, laco.quit)
    f.fotografar(html_path, tiff_path, descricao, documento, software)
    laco.exec()
    f.encerrar()
    f.deleteLater()
    apagar_pendentes()
    if "erro" not in resultado:
        return _t("tempo esgotado")
    return resultado["erro"]
