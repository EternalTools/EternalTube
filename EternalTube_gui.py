# -*- coding: utf-8 -*-
"""EternalTube — janela (PySide6).

Abas: Baixar (fila com progresso, página de arquivo HTML + TIFF de cada vídeo) e Canais
(quanto de um canal — ou de uma pesquisa dentro dele — já foi salvo, os mais antigos,
o que falta, o que saiu do canal). Sobre.
Uso interno: --autoteste [arquivo]   --gerar-icone   --pagina <info.json> <saida.html>   --tiff <html> <tiff>
"""
from __future__ import annotations

import html
import os
import re
import sys
import threading
import traceback

from PySide6 import QtCore, QtGui, QtWidgets

import EternalTube_core as core
import EternalTube_pagina as pagina
import EternalTube_arte as arte
from EternalTube_idioma import _t, seletor_de_idioma

QtCore.QCoreApplication.setOrganizationName("EternalTools")
QtCore.QCoreApplication.setApplicationName("EternalTube")

AQUI = os.path.dirname(os.path.abspath(sys.argv[0] if getattr(sys, "frozen", False) else __file__))
LIMITE_DATAS_AUTOMATICAS = 300
HORAS_PARA_ATUALIZAR = 1          # ao analisar um canal já lido: procura vídeos novos se a lista tem mais que isso


def lista_antiga(canal) -> bool:
    from datetime import datetime, timedelta
    quando = (canal["atualizado_em"] if "atualizado_em" in canal.keys() else None) or canal["listado_em"]
    try:
        d = datetime.fromisoformat(quando)
    except (TypeError, ValueError):
        return True
    return datetime.now(d.tzinfo) - d > timedelta(hours=HORAS_PARA_ATUALIZAR)

# ---------- textos minimos (igual em todos os apps EternalTools): rotulo curto na tela, detalhe no hover
def ui_dica(texto):
    """Tooltip que quebra linha: o Qt so quebra texto rico."""
    t = texto or ""
    if not t or re.search(r"<(b|br|i|span|p|h\d|a|div|qt|table)\b", t):
        return t
    return "<qt>%s</qt>" % html.escape(t, quote=False).replace("\n", "<br>")


def ui_curto(w, texto, detalhe=""):
    """Texto curto no widget; o texto completo vai para o hover e para o leitor de tela."""
    (w.setTitle if hasattr(w, "setTitle") else w.setText)(texto)
    w.setToolTip(ui_dica(detalhe))
    w.setAccessibleName(re.sub(r"<[^>]+>", " ", detalhe).strip() if detalhe else "")
    return w


def ui_rotulo(texto, detalhe=""):
    """Rotulo de formulario (QtWidgets.QLabel) curto, com o completo no hover."""
    return ui_curto(QtWidgets.QLabel(), texto, detalhe)


def ui_opcao(cb, texto, dado=None, detalhe=""):
    """Item curto num QComboBox, com o completo no hover do item."""
    cb.addItem(texto, dado)
    if detalhe:
        cb.setItemData(cb.count() - 1, ui_dica(detalhe), QtCore.Qt.ItemDataRole.ToolTipRole)


def ui_info(detalhe):
    """O lugar de um paragrafo de explicacao: so um "i" com o texto no hover."""
    lb = ui_curto(QtWidgets.QLabel(), "ⓘ", detalhe)
    lb.setStyleSheet("color:#9aa0b4;")
    return lb


def registro_compacto(log, nome=_t("Registro"), abrir=_t("Abrir ou fechar o registro"), copiar=_t("Copiar o registro")):
    """Registro de uma janela: contador + ultima linha; a seta abre tudo e o ⧉ copia. Abre sozinho num erro."""
    w = QtWidgets.QWidget()
    h = QtWidgets.QHBoxLayout(w)
    h.setContentsMargins(0, 0, 0, 0)
    abre = QtWidgets.QToolButton()
    abre.setAutoRaise(True)
    abre.setCheckable(True)
    abre.setToolButtonStyle(QtCore.Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
    ultima = QtWidgets.QLabel()
    ultima.setStyleSheet("color:#9aa0b4;")
    ultima.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored, QtWidgets.QSizePolicy.Policy.Preferred)
    copia = QtWidgets.QToolButton()
    copia.setAutoRaise(True)
    ui_curto(copia, "⧉", copiar)
    copia.clicked.connect(lambda: QtWidgets.QApplication.clipboard().setText(log.toPlainText()))
    h.addWidget(abre)
    h.addWidget(ultima, 1)
    h.addWidget(copia)

    def atualiza(*_):
        doc = log.document()
        n = 0 if doc.isEmpty() else doc.blockCount()
        texto = doc.lastBlock().text().strip() if n else ""
        ui_curto(abre, "%s · %d" % (nome, n) if n else nome, abrir)
        ultima.setText("" if abre.isChecked() else texto)
        ultima.setToolTip(ui_dica(texto))
        copia.setEnabled(n > 0)
        if not abre.isChecked() and re.search(r"ERRO|FALHOU|Traceback", texto):
            abre.setChecked(True)

    def alterna(sim):
        abre.setArrowType(QtCore.Qt.ArrowType.DownArrow if sim else QtCore.Qt.ArrowType.RightArrow)
        log.setVisible(sim)
        atualiza()
    abre.toggled.connect(alterna)
    log.textChanged.connect(atualiza)
    alterna(False)
    return w


def ui_sobre(nav, texto):
    """Aba Sobre: so os titulos (um clique abre ou fecha cada parte); o texto inteiro continua ali."""
    cab, *partes = texto.split("<h3>")
    fim = cab.index("</h2>") + 5
    secoes = [("ⓘ", cab[fim:])] + [tuple(p.split("</h3>", 1)) for p in partes]
    abertas = set()

    def pintar():
        h = [cab[:fim]]
        for i, (titulo, corpo) in enumerate(secoes):
            h.append('<p><a href="#s%d" style="color:#e8e8e8;text-decoration:none">%s&nbsp; <b>%s</b></a></p>' % (
                i, "▾" if i in abertas else "▸", titulo))
            if i in abertas:
                h.append(corpo)
        y = nav.verticalScrollBar().value()
        nav.setHtml("".join(h))
        nav.verticalScrollBar().setValue(y)

    def clicou(url):
        if url.scheme():
            QtGui.QDesktopServices.openUrl(url)
        else:
            abertas.symmetric_difference_update({int(url.fragment()[1:])})
            pintar()
    nav.setOpenExternalLinks(False)
    nav.setOpenLinks(False)
    nav.anchorClicked.connect(clicou)
    pintar()


ESTILO = """
QWidget { background: #15171c; color: #e8e8e8; font-size: 10pt; }
QToolTip { background: #1d2027; color: #e8e8e8; border: 1px solid #4dd0e1; padding: 4px; }
QLineEdit, QPlainTextEdit, QTableWidget, QTreeWidget, QTextBrowser, QListWidget, QComboBox {
    background: #1d2027; border: 1px solid #2c313b; border-radius: 6px; padding: 4px;
    selection-background-color: #2f6fb0; }
QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus { border-color: #4dd0e1; }
QLineEdit { padding: 6px; }
QComboBox { padding: 5px 8px; }
QComboBox QAbstractItemView { background: #1d2027; selection-background-color: #2f6fb0; }
QPushButton { background: #262a33; border: 1px solid #343a46; border-radius: 7px; padding: 7px 14px; }
QPushButton:hover { border-color: #4dd0e1; }
QPushButton:pressed { background: #1f232b; }
QPushButton:disabled { color: #5b616b; border-color: #2a2e36; }
QPushButton#principal { background: #24603f; border-color: #3ddc84; font-weight: bold;
    font-size: 11pt; padding: 8px 24px; }
QPushButton#principal:hover { background: #2b7a4f; }
QPushButton#principal:disabled { background: #1f2a24; color: #5b616b; border-color: #2a3a30; }
QPushButton#parar { background: #4a2428; border-color: #ff5c5c; }
QPushButton#link { background: transparent; border: 0; color: #4dd0e1; padding: 2px; text-align: left; }
QPushButton#link:hover { text-decoration: underline; }
QTabWidget::pane { border: 0; }
QTabBar::tab { background: transparent; padding: 8px 18px; color: #8a8f98;
    border-bottom: 2px solid transparent; font-size: 10.5pt; }
QTabBar::tab:selected { color: #e8e8e8; border-bottom: 2px solid #4dd0e1; }
QTabBar::tab:hover { color: #e8e8e8; }
QProgressBar { background: #1d2027; border: 1px solid #2c313b; border-radius: 6px;
    min-height: 14px; max-height: 14px; text-align: center; font-size: 8pt; }
QProgressBar::chunk { background: #3ddc84; border-radius: 5px; }
QHeaderView::section { background: #1d2027; color: #8a8f98; border: 0;
    border-bottom: 1px solid #2c313b; padding: 5px; }
QTableWidget, QTreeWidget { gridline-color: #262a33; alternate-background-color: #1a1d23; }
QFrame#cartao { background: #1d2027; border: 1px solid #2c313b; border-radius: 10px; }
QFrame#caixa { background: #1a1d23; border: 1px solid #2c313b; border-radius: 10px; }
QLabel#titulo_cartao { color: #8a8f98; font-size: 8.5pt; background: transparent; }
QLabel#valor_cartao { font-size: 16pt; font-weight: bold; background: transparent; }
QLabel#rotulo { color: #8a8f98; }
QLabel#aviso { color: #ffd43b; }
QLabel#canal_nome { font-size: 15pt; font-weight: bold; }
QLabel, QCheckBox { background: transparent; }
QCheckBox { spacing: 8px; }
QCheckBox::indicator { width: 15px; height: 15px; border: 1px solid #5b616b; border-radius: 4px; background: #1d2027; }
QCheckBox::indicator:hover { border-color: #4dd0e1; }
QCheckBox::indicator:checked { background: #3ddc84; border-color: #3ddc84; image: url(@MARCA@); }
QScrollBar:vertical { background: #15171c; width: 10px; }
QScrollBar::handle:vertical { background: #343a46; border-radius: 5px; min-height: 30px; }
QScrollBar:horizontal { background: #15171c; height: 10px; }
QScrollBar::handle:horizontal { background: #343a46; border-radius: 5px; min-width: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QListWidget { outline: 0; }
QListWidget::item { padding: 6px; border-radius: 6px; }
QListWidget::item:selected { background: #24344a; }
QMessageBox QLabel { background: transparent; }
QMenu { background: #1d2027; border: 1px solid #343a46; }
QMenu::item { padding: 6px 20px; }
QMenu::item:selected { background: #2f6fb0; }
"""


def icone_da_miniatura(arquivo, vid):
    """A miniatura original salva junto do vídeo, pequena, ou None."""
    try:
        caminho = core.miniatura_do_pacote(arquivo, vid)
    except OSError:
        return None
    pix = QtGui.QPixmap(caminho) if caminho else QtGui.QPixmap()
    if pix.isNull():
        return None
    return QtGui.QIcon(pix.scaled(96, 54, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))


def abrir_no_sistema(caminho_ou_url: str):
    if not caminho_ou_url:
        return
    if caminho_ou_url.startswith(("http://", "https://")):
        QtGui.QDesktopServices.openUrl(QtCore.QUrl(caminho_ou_url))
    else:
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(caminho_ou_url))


def mostrar_na_pasta(caminho: str):
    if not caminho:
        return
    if core.WINDOWS and os.path.exists(caminho):
        QtCore.QProcess.startDetached("explorer.exe", ["/select,", os.path.normpath(caminho)])
    else:
        abrir_no_sistema(os.path.dirname(caminho) if os.path.isfile(caminho) else caminho)


# ════════════════════════════════════════════════════════════════════════════
class Tarefa(QtCore.QThread):
    """Roda funcao(emitir, parar) fora da janela; eventos voltam por sinais."""
    evento = QtCore.Signal(str, object)
    pronto = QtCore.Signal(object)
    falhou = QtCore.Signal(str)

    def __init__(self, funcao, parent=None):
        super().__init__(parent)
        self.funcao = funcao
        self.parar = threading.Event()

    def emitir(self, tipo, dados=None):
        self.evento.emit(tipo, dados)

    def run(self):
        try:
            self.pronto.emit(self.funcao(self.emitir, self.parar))
        except core.ErroEternalTube as e:
            self.falhou.emit(str(e))
        except Exception:
            self.falhou.emit(_t("Aconteceu um erro inesperado:\n\n") + traceback.format_exc())


# ════════════════════════════════════════════════════════════════════════════
class Cabecalho(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(78)
        self.setToolTip(ui_dica(_t("Vídeos do YouTube na maior qualidade, sem recodificar — com a página, os metadados e a "
                                "conta de quanto de cada canal você já salvou")))

    def paintEvent(self, ev):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        arte.desenhar_logo(p, QtCore.QRectF(16, 9, 60, 60))
        f = QtGui.QFont(self.font())
        f.setPixelSize(26)
        f.setBold(True)
        p.setFont(f)
        p.setPen(arte.TEXTO)
        p.drawText(QtCore.QRectF(90, 10, 600, 34), QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter, "EternalTube")
        f.setPixelSize(13)
        f.setBold(False)
        p.setFont(f)
        p.setPen(arte.APAGADO)
        largura = max(100, self.width() - 91 - 170)
        p.drawText(QtCore.QRectF(91, 42, largura, 22), QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter,
                   p.fontMetrics().elidedText(_t("Máxima qualidade · sem recodificar"), QtCore.Qt.ElideRight, largura))
        p.drawText(QtCore.QRectF(self.width() - 220, 10, 200, 30),
                   QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter, core.VERSAO)
        p.setPen(QtGui.QPen(QtGui.QColor("#262a33"), 1))
        p.drawLine(0, self.height() - 1, self.width(), self.height() - 1)
        p.end()


class Cartao(QtWidgets.QFrame):
    def __init__(self, titulo, cor):
        super().__init__()
        self.setObjectName("cartao")
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(0)
        t = QtWidgets.QLabel(titulo)
        t.setObjectName("titulo_cartao")
        self.valor = QtWidgets.QLabel("—")
        self.valor.setObjectName("valor_cartao")
        self.valor.setStyleSheet(f"color: {cor};")
        lay.addWidget(t)
        lay.addWidget(self.valor)

    def definir(self, v):
        self.valor.setText(v)


class Anel(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(150, 150)
        self.fracoes = []
        self.texto = "—"
        self.sub = ""

    def definir(self, fracoes, texto, sub):
        self.fracoes, self.texto, self.sub = fracoes, texto, sub
        self.update()

    def paintEvent(self, ev):
        p = QtGui.QPainter(self)
        arte.desenhar_anel(p, QtCore.QRectF(self.rect()), self.fracoes, self.texto, self.sub)
        p.end()


class ItemOrdenavel(QtWidgets.QTableWidgetItem):
    def __init__(self, texto, chave=None):
        super().__init__(texto)
        self.chave = chave if chave is not None else texto

    def __lt__(self, outro):
        try:
            return self.chave < outro.chave
        except TypeError:
            return str(self.chave) < str(outro.chave)


# ════════════════════════════════════════════════════════════════════════════
# Conexão: VPN / proxy para o yt-dlp (1.3)
# ════════════════════════════════════════════════════════════════════════════
class DialogoConexao(QtWidgets.QDialog):
    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.setWindowTitle(_t("Conexão"))
        self.setMinimumWidth(620)
        lay = QtWidgets.QVBoxLayout(self)
        expl = ui_info(
            _t("<p>Alguns sites só liberam o vídeo para quem está num país (a BBC iPlayer, só no Reino Unido).</p>"
            "<p><b>Uma VPN que é extensão do navegador não serve:</b> ela só desvia o tráfego do próprio navegador, "
            "e o yt-dlp sai pela sua conexão normal. Há dois jeitos:</p>"
            "<ol><li><b>Ligar a VPN no aplicativo dela</b> (o computador inteiro): deixe o campo abaixo vazio.</li>"
            "<li><b>Usar o proxy da VPN só no yt-dlp</b>: muitas VPNs dão um endereço SOCKS5 ou HTTP com usuário e senha "
            "(na área do assinante). Ex.: <code>socks5://usuario:senha@uk.servidor.com:1080</code> ou "
            "<code>http://host:porta</code>.</li></ol>"
            "<p>Depois, <b>Conferir</b> mostra por onde o yt-dlp está saindo. Para a BBC precisa dar <b>GB</b>.</p>"))
        form = QtWidgets.QFormLayout()
        self.proxy = QtWidgets.QLineEdit(self.cfg.get("proxy") or "")
        self.proxy.setPlaceholderText(_t("vazio = normal"))
        self.proxy.setEchoMode(QtWidgets.QLineEdit.PasswordEchoOnEdit)
        form.addRow("Proxy:", self.proxy)
        self.tudo = ui_curto(QtWidgets.QRadioButton(""), _t("Tudo"), _t("Todo o tráfego do yt-dlp pelo proxy (mais garantido)"))
        self.so_pais = ui_curto(QtWidgets.QRadioButton(""), _t("Só o país"), _t("Só a verificação do país (o vídeo vem pela conexão normal, mais rápido;"
                                              " nem todo site aceita)"))
        (self.so_pais if self.cfg.get("proxy_so_verificacao") else self.tudo).setChecked(True)
        form.addRow("", self.tudo)
        form.addRow("", self.so_pais)
        lay.addLayout(form)
        linha = QtWidgets.QHBoxLayout()
        self.b_conferir = ui_curto(QtWidgets.QPushButton(""), _t("Conferir"), _t("Conferir o país"))
        self.b_conferir.clicked.connect(self.conferir)
        self.resultado = QtWidgets.QLabel("")
        self.resultado.setWordWrap(True)
        self.resultado.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        linha.addWidget(self.b_conferir)
        linha.addWidget(self.resultado, 1)
        lay.addLayout(linha)
        aviso = ui_curto(QtWidgets.QLabel(), _t("⚠ termos do site · BBC pede login"), _t("A BBC iPlayer também pede login (use “Cookies do Waterfox” com a conta da BBC aberta). "
                                 "Usar VPN para ver conteúdo de outro país costuma ir contra os termos do site."))
        aviso.setWordWrap(True)
        aviso.setObjectName("rotulo")
        rod = QtWidgets.QHBoxLayout()
        rod.addWidget(aviso, 1)
        rod.addWidget(expl)
        lay.addLayout(rod)
        botoes = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        botoes.accepted.connect(self.salvar)
        botoes.rejected.connect(self.reject)
        lay.addWidget(botoes)
        self._tarefa = None

    def _valores(self):
        return {"proxy": core.normalizar_proxy(self.proxy.text()), "proxy_so_verificacao": self.so_pais.isChecked()}

    def conferir(self):
        cfg = dict(self.cfg)
        cfg.update(self._valores())
        self.b_conferir.setEnabled(False)
        self.resultado.setText(_t("Conferindo…"))
        t = Tarefa(lambda emitir, parar: core.conferir_pais(cfg), self)

        def pronto(d):
            self.b_conferir.setEnabled(True)
            via = _t("pelo proxy") if cfg["proxy"] and not cfg["proxy_so_verificacao"] else _t("pela conexão do computador")
            ui_curto(self.resultado, f"<b>{html.escape(d['pais'] or '?')}</b> · {html.escape(d['cidade'])}",
                     f"{d['ip']} · {d['rede']} ({via})")

        def falhou(m):
            self.b_conferir.setEnabled(True)
            self.resultado.setText("✖ " + html.escape(m))

        t.pronto.connect(pronto)
        t.falhou.connect(falhou)
        t.start()
        self._tarefa = t

    def salvar(self):
        self.cfg.update(self._valores())
        self.cfg.salvar()
        self.accept()


# ════════════════════════════════════════════════════════════════════════════
# Aba Baixar
# ════════════════════════════════════════════════════════════════════════════
class ItemFila:
    def __init__(self, url, modo, arquivo_existente=None, como=None):
        self.url = url
        self.modo = modo                      # video / audio_* / pagina (print de um arquivo que já existe)
        self.arquivo_existente = arquivo_existente
        self.como = como
        self.estado = "fila"
        self.youtube = core.eh_youtube(url)          # (1.3) outros sites: o id vem do yt-dlp
        self.id = core.id_do_video(url) if self.youtube else None
        self.titulo = ""
        self.canal = ""
        self.partes = 1
        self.tarefa = None
        self.pacote = None
        self.arquivo = None
        self.erro = ""
        self.avisos = []
        self.item = None
        self.barra = None


class AbaBaixar(QtWidgets.QWidget):
    concluido = QtCore.Signal(str)          # id do vídeo salvo
    pedir_canal = QtCore.Signal(str)

    COLUNAS = [_t("Título"), _t("Canal"), _t("Estado"), "%", "MB/s", _t("Falta")]

    def __init__(self, janela):
        super().__init__()
        self.janela = janela
        self.cfg = janela.cfg
        self.fila: list[ItemFila] = []
        self.fotografo = None
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 10)
        lay.setSpacing(10)

        linha = QtWidgets.QHBoxLayout()
        self.endereco = QtWidgets.QLineEdit()
        self.endereco.setPlaceholderText(_t("Link do vídeo ou playlist"))
        self.endereco.setToolTip(ui_dica(_t("YouTube (vídeo ou playlist) ou outro site: BBC iPlayer, Vimeo, Dailymotion…\n"
                                         "Mais de um: separe com espaço.")))
        self.endereco.returnPressed.connect(self.baixar_do_campo)
        colar = QtWidgets.QPushButton(_t("Colar"))
        colar.clicked.connect(self._colar)
        self.botao = QtWidgets.QPushButton(_t("Baixar"))
        self.botao.setObjectName("principal")
        self.botao.clicked.connect(self.baixar_do_campo)
        linha.addWidget(self.endereco, 1)
        linha.addWidget(colar)
        linha.addWidget(self.botao)
        lay.addLayout(linha)

        opcoes = QtWidgets.QHBoxLayout()
        self.modo = QtWidgets.QComboBox()
        for k, v in core.MODOS.items():
            ui_opcao(self.modo, {"video": _t("Vídeo"), "audio_original": _t("Áudio"), "audio_flac": _t("Áudio FLAC")}.get(k, v), k, v)
        self.modo.setCurrentIndex(max(0, list(core.MODOS).index(self.cfg.get("modo", "video"))))
        self.modo.currentIndexChanged.connect(self._salvar_opcoes)
        self.c_pagina = ui_curto(QtWidgets.QCheckBox(""), _t("Página"), _t("Página de arquivo (HTML + TIFF)"))
        self.c_pagina.setChecked(self.cfg.get("pagina", True))
        self.c_pagina.setToolTip(ui_dica((_t("Página de arquivo (HTML + TIFF)")) + "\n" + (_t("Junto de cada vídeo, uma página que reconstrói o player com o título, a descrição,\n"
                                 "o canal (com a foto), as contagens e a ficha de preservação — em HTML e em TIFF."))))
        self.legendas = QtWidgets.QComboBox()
        for k, v in core.LEGENDAS.items():
            ui_opcao(self.legendas, {"nenhuma": _t("Sem legendas"), "enviadas": _t("Legendas"),
                                     "automaticas": _t("Legendas + auto")}.get(k, v), k, v)
        self.legendas.setCurrentIndex(max(0, list(core.LEGENDAS).index(self.cfg.get("legendas", "enviadas"))
                                          if self.cfg.get("legendas") in core.LEGENDAS else 1))
        self.legendas.setToolTip(
            ui_dica(_t("Junto do vídeo na maior qualidade, as legendas disponíveis — embutidas no MKV (sem recodificar nada)\n"
            "e também em arquivos ao lado, como vieram do site:\n\n"
            "• Legendas enviadas: todas as que o canal/site publicou, em todas as línguas.\n"
            "• + automáticas: também a legenda automática do YouTube no idioma do vídeo (as traduções\n"
            "  automáticas para outras línguas ficam de fora: são centenas e o YouTube bloqueia).\n\n"
            "Outros sites (BBC iPlayer): a legenda original (TTML) fica ao lado e entra no MKV convertida para SRT.\n"
            "Só no modo vídeo.")))
        self.legendas.currentIndexChanged.connect(self._salvar_opcoes)
        self.c_ambario = QtWidgets.QCheckBox("→ Ambário")
        self.c_ambario.setChecked(self.cfg.get("ambario", True))
        self.c_ambario.setToolTip(ui_dica(_t("Cada vídeo que você baixar com esta caixa marcada vai para o acervo do Ambário\n"
                                  "(ele MOVE o arquivo para a pasta dele: nada fica duplicado), com a miniatura, as legendas, a página\n"
                                  "salva e os capítulos/tempos da descrição como marcadores. Com o Ambário fechado, ele\n"
                                  "recebe quando abrir. Só vídeos: os arquivos só de áudio ficam de fora. Os que já estão\n"
                                  "nas pastas só vão se você pedir (\"→ Ambário\" ou botão direito).")))
        self.c_pasta = ui_curto(QtWidgets.QCheckBox(""), _t("Pasta própria"), _t("Uma pasta para cada vídeo"))
        self.c_pasta.setChecked(self.cfg.get("pasta_por_video", True))
        self.c_pasta.setToolTip(ui_dica((_t("Uma pasta para cada vídeo")) + "\n" + (_t("Canal\\AAAA-MM-DD - Título [ID]\\ com o vídeo, a página, o .info.json, a miniatura,\n"
                                "as legendas e a lista SHA-256. Desligado: tudo direto na pasta do canal."))))
        self.tema = QtWidgets.QComboBox()
        self.tema.addItem(_t("Clara"), "claro")
        self.tema.addItem(_t("Escura"), "escuro")
        self.tema.setCurrentIndex(1 if self.cfg.get("tema_pagina") == "escuro" else 0)
        for w in (self.c_pagina, self.c_pasta, self.c_ambario):
            w.toggled.connect(self._salvar_opcoes)
        self.tema.currentIndexChanged.connect(self._salvar_opcoes)
        self.legendas.setEnabled(self.cfg.get("modo", "video") == "video")
        self.cookies = QtWidgets.QComboBox()
        for k, v in core.NAVEGADORES.items():
            ui_opcao(self.cookies, v.replace(_t("Cookies do "), "").replace(_t("Arquivo "), ""), k, v)
        self.cookies.setCurrentIndex(max(0, list(core.NAVEGADORES).index(self.cfg.get("cookies", "") or "")))
        self.cookies.setToolTip(
            ui_dica(_t("Se o YouTube pedir para “confirmar que não é robô”, o yt-dlp usa os cookies de um navegador em que\n"
            "você entrou no YouTube. Waterfox/Firefox funcionam com o navegador aberto; o Chrome e o Edge novos\n"
            "protegem os cookies no Windows (use um arquivo cookies.txt exportado). Os cookies não saem do computador.")))
        self.cookies.activated.connect(self._mudar_cookies)
        opcoes.addWidget(self.modo)
        opcoes.addSpacing(8)
        opcoes.addWidget(self.c_pagina)
        opcoes.addWidget(self.tema)
        opcoes.addWidget(self.legendas)
        opcoes.addWidget(self.c_pasta)
        opcoes.addWidget(self.c_ambario)
        opcoes.addSpacing(8)
        opcoes.addWidget(self.cookies)
        self.b_conexao = QtWidgets.QPushButton()
        self.b_conexao.setToolTip(ui_dica(_t("VPN / proxy para o yt-dlp — para vídeos liberados só em outro país (BBC iPlayer: Reino Unido).")))
        self.b_conexao.clicked.connect(self.abrir_conexao)
        self._mostrar_conexao()
        opcoes.addWidget(self.b_conexao)
        opcoes.addStretch(1)
        lay.addLayout(opcoes)

        pasta = QtWidgets.QHBoxLayout()
        r = QtWidgets.QLabel(_t("Pasta:"))
        r.setObjectName("rotulo")
        self.l_pasta = QtWidgets.QLabel()
        self.l_pasta.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        mudar = QtWidgets.QPushButton(_t("Mudar…"))
        mudar.clicked.connect(self._mudar_pasta)
        abrir = ui_curto(QtWidgets.QPushButton(""), _t("Pasta"), _t("Abrir a pasta"))
        abrir.clicked.connect(lambda: (os.makedirs(self.cfg["pasta"], exist_ok=True), abrir_no_sistema(self.cfg["pasta"])))
        pasta.addWidget(r)
        pasta.addWidget(self.l_pasta, 1)
        pasta.addWidget(mudar)
        pasta.addWidget(abrir)
        lay.addLayout(pasta)
        self._mostrar_pasta()

        self.arvore = QtWidgets.QTreeWidget()
        self.arvore.setColumnCount(len(self.COLUNAS))
        self.arvore.setHeaderLabels(self.COLUNAS)
        self.arvore.setRootIsDecorated(False)
        self.arvore.setIconSize(QtCore.QSize(48, 27))
        self.arvore.setAlternatingRowColors(True)
        self.arvore.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        h = self.arvore.header()
        h.setSectionResizeMode(0, QtWidgets.QHeaderView.Stretch)
        for i, w in ((1, 150), (2, 230), (3, 170), (4, 90), (5, 70)):
            h.setSectionResizeMode(i, QtWidgets.QHeaderView.Interactive)
            self.arvore.setColumnWidth(i, w)
        h.setStretchLastSection(False)
        self.arvore.itemDoubleClicked.connect(lambda it, c: self._abrir_item(self._de_item(it)))
        self.arvore.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.arvore.customContextMenuRequested.connect(self._menu)
        lay.addWidget(self.arvore, 1)

        botoes = QtWidgets.QHBoxLayout()
        self.b_parar = QtWidgets.QPushButton(_t("Parar"))
        self.b_parar.setObjectName("parar")
        self.b_parar.clicked.connect(self.parar_selecionados)
        self.b_pasta_video = QtWidgets.QPushButton(_t("Pasta"))
        self.b_pasta_video.setToolTip(_t("Mostrar na pasta"))
        self.b_pasta_video.clicked.connect(lambda: [mostrar_na_pasta(i.arquivo) for i in self.selecionados() if i.arquivo])
        self.b_pagina = ui_curto(QtWidgets.QPushButton(""), _t("Página"), _t("Abrir a página"))
        self.b_pagina.clicked.connect(lambda: [abrir_no_sistema(i.pacote["html"]) for i in self.selecionados()
                                               if i.pacote and i.pacote.get("html")])
        limpar = ui_curto(QtWidgets.QPushButton(""), _t("Limpar"), _t("Tirar os prontos da lista"))
        limpar.clicked.connect(self.tirar_prontos)
        self.b_print = ui_curto(QtWidgets.QPushButton(""), _t("+ Página…"), _t("Página de um vídeo que já tenho…"))
        self.b_print.setToolTip(ui_dica((_t("Página de um vídeo que já tenho…")) + "\n" + (_t("Gera o print da página do YouTube (HTML + TIFF, com a data do print) para um vídeo\n"
                                "que já está no computador — baixado pelo Stacher7, pelo yt-dlp ou pelo EternalTube —\n"
                                "sem baixar o vídeo de novo. Os arquivos ficam ao lado do vídeo."))))
        self.b_print.clicked.connect(self.pagina_de_arquivo)
        self.b_ambario = ui_curto(QtWidgets.QPushButton(""), "→ Ambário", _t("Mandar os salvos para o Ambário"))
        self.b_ambario.setToolTip(ui_dica((_t("Mandar os salvos para o Ambário")) + "\n" + (_t("Procura nas pastas e manda para o Ambário os vídeos que ainda não foram\n"
                                  "(os baixados pelo EternalTube e os que já estavam lá, do Stacher7 ou do yt-dlp)."))))
        m_amb = QtWidgets.QMenu(self.b_ambario)
        m_amb.addAction(_t("Só os novos"), lambda: self.janela.mandar_salvos_ao_ambario())
        m_amb.addAction(_t("Todos de novo"),
                        lambda: self.janela.mandar_salvos_ao_ambario(forcar=True))
        self.b_ambario.setMenu(m_amb)
        self.resumo = QtWidgets.QLabel("")
        self.resumo.setObjectName("rotulo")
        for b in (self.b_parar, self.b_pasta_video, self.b_pagina, limpar, self.b_print, self.b_ambario):
            botoes.addWidget(b)
        botoes.addStretch(1)
        botoes.addWidget(self.resumo)
        lay.addLayout(botoes)

        self.registro = QtWidgets.QPlainTextEdit()
        self.registro.setReadOnly(True)
        self.registro.setMaximumBlockCount(3000)
        self.registro.setFixedHeight(110)
        self.registro.setStyleSheet("font-family: Consolas, 'DejaVu Sans Mono', monospace; font-size: 8.5pt;")
        lay.addWidget(registro_compacto(self.registro))
        lay.addWidget(self.registro)

    # ── opções ──────────────────────────────────────────────────────────────
    def _mostrar_pasta(self):
        p = self.cfg.get("pasta") or ""
        ui_curto(self.l_pasta, os.path.basename(os.path.normpath(p)) or p, p)

    def _mudar_pasta(self):
        p = QtWidgets.QFileDialog.getExistingDirectory(self, _t("Onde salvar os vídeos"), self.cfg.get("pasta"))
        if p:
            self.cfg["pasta"] = os.path.normpath(p)
            self.cfg.salvar()
            self._mostrar_pasta()
            self.janela.canais.pastas_mudaram()

    def _salvar_opcoes(self, *a):
        self.cfg["modo"] = self.modo.currentData()
        self.cfg["pagina"] = self.c_pagina.isChecked()
        self.cfg["legendas"] = self.legendas.currentData()
        self.legendas.setEnabled(self.modo.currentData() == "video")
        self.cfg["pasta_por_video"] = self.c_pasta.isChecked()
        self.cfg["ambario"] = self.c_ambario.isChecked()
        self.cfg["tema_pagina"] = self.tema.currentData()
        self.tema.setEnabled(self.c_pagina.isChecked())
        self.cfg.salvar()

    def _mudar_cookies(self, i):
        escolha = self.cookies.itemData(i)
        if escolha == "arquivo":
            arq, _ = QtWidgets.QFileDialog.getOpenFileName(self, _t("Arquivo cookies.txt (formato Netscape)"),
                                                           self.cfg.get("cookies_arquivo") or "", _t("cookies (*.txt);;Todos (*)"))
            if not arq:
                self.cookies.setCurrentIndex(max(0, list(core.NAVEGADORES).index(self.cfg.get("cookies", "") or "")))
                return
            self.cfg["cookies_arquivo"] = os.path.normpath(arq)
        elif escolha == "waterfox" and not core.perfil_waterfox():
            QtWidgets.QMessageBox.warning(self, "EternalTube", _t("Não achei o perfil do Waterfox (%APPDATA%\\Waterfox\\Profiles).\n"
                                          "Use “Arquivo cookies.txt…” ou outro navegador."))
            self.cookies.setCurrentIndex(max(0, list(core.NAVEGADORES).index(self.cfg.get("cookies", "") or "")))
            return
        self.cfg["cookies"] = escolha
        self.cfg.salvar()
        self.log(f"Cookies: {core.NAVEGADORES[escolha]}" + (f" ({self.cfg['cookies_arquivo']})" if escolha == "arquivo" else ""))

    def _mostrar_conexao(self):
        p = core.normalizar_proxy(self.cfg.get("proxy"))
        if not p:
            self.b_conexao.setText(_t("Conexão…"))
        else:
            self.b_conexao.setText(_t("Conexão: proxy") + (_t(" (país)") if self.cfg.get("proxy_so_verificacao") else ""))

    def abrir_conexao(self):
        d = DialogoConexao(self.cfg, self)
        if d.exec() == QtWidgets.QDialog.Accepted:
            self._mostrar_conexao()
            p = core.normalizar_proxy(self.cfg.get("proxy"))
            self.log(_t("Conexão: ") + (f"{core.esconder_senha(p)}"
                                    + (_t(" (só na verificação do país)") if self.cfg.get("proxy_so_verificacao") else "")
                                    if p else _t("normal (sem proxy)")))

    def _colar(self):
        self.endereco.setText(QtWidgets.QApplication.clipboard().text().strip())
        self.endereco.setFocus()

    def log(self, texto):
        self.registro.appendPlainText(texto)

    # ── fila ────────────────────────────────────────────────────────────────
    def baixar_do_campo(self):
        texto = self.endereco.text().strip()
        if not texto:
            return
        partes = [p for p in texto.replace(",", " ").split() if p.strip()]
        videos, playlists, canais, outros, nada = [], [], [], [], []
        for p in partes:
            t = core.tipo_de_endereco(p)
            (videos if t == "video" else playlists if t == "playlist" else canais if t == "canal"
             else outros if t == "outro" else nada).append(p)
        if canais and not videos and not playlists and not outros:
            r = QtWidgets.QMessageBox.question(
                self, "EternalTube", _t("Isso é o endereço de um canal.\n\nAbrir na aba Canais para ver quanto dele "
                "já foi salvo (e baixar o que falta, com ou sem uma pesquisa)?"))
            if r == QtWidgets.QMessageBox.Yes:
                self.pedir_canal.emit(canais[0])
            return
        if nada:
            QtWidgets.QMessageBox.warning(self, "EternalTube", _t("Não reconheci como link (comece com https://):\n\n")
                                          + "\n".join(nada[:5]))
        for p in playlists:
            self._expandir_playlist(p)
        if videos:
            self.adicionar([core.url_do_video(core.id_do_video(v)) for v in videos], perguntar=True)
        if outros:
            self.adicionar(outros)
        self.endereco.clear()

    def _expandir_playlist(self, url):
        self.log(_t("Lendo a playlist {url}…", url=url))

        def tarefa(emitir, parar):
            _, entradas, _ = core.listar_aba(self.janela.motor, url, parar=parar)
            return [core.url_do_video(e["id"]) for e in entradas if e.get("id")]

        t = Tarefa(tarefa, self)
        t.pronto.connect(lambda urls: (self.log(_t("Playlist: {urls} vídeos.", urls=len(urls))), self.adicionar(urls)))
        t.falhou.connect(lambda m: self.log(_t("Erro na playlist: ") + m))
        t.start()
        self._tarefa_playlist = t

    def adicionar(self, urls, modo=None, perguntar=False):
        modo = modo or self.cfg.get("modo", "video")
        chave = lambda u: core.id_do_video(u) if core.eh_youtube(u) else u.strip()   # noqa: E731
        ja_na_fila = {i.id if i.youtube else i.url.strip() for i in self.fila
                      if i.estado in ("fila", "baixando", "pagina") and i.modo != "pagina"}
        novos = []
        for u in urls:
            k = chave(u)
            if k in ja_na_fila:
                continue
            novos.append(u)
            ja_na_fila.add(k)
        if perguntar and any(core.eh_youtube(u) for u in novos):
            sit = core.situacao_dos_videos(self.janela.banco, [core.id_do_video(u) for u in novos if core.eh_youtube(u)])
            salvos = [v for v, s in sit.items() if s["situacao"] in core.CONTA_COMO_SALVO]
            if salvos:
                exemplos = []
                for v in salvos[:4]:
                    arqs = [a[0] for a in sit[v]["arquivos"]] or [sit[v].get("eternaltube") or ""]
                    exemplos.append(f"• {os.path.basename(arqs[0]) if arqs and arqs[0] else v}")
                r = QtWidgets.QMessageBox.question(
                    self, "EternalTube",
                    _t("{salvos} desses vídeos já estão salvos:\n\n", salvos=len(salvos)) + "\n".join(exemplos) +
                    _t("\n\nBaixar de novo mesmo assim?"))
                if r != QtWidgets.QMessageBox.Yes:
                    novos = [u for u in novos if not core.eh_youtube(u) or core.id_do_video(u) not in salvos]
        for u in novos:
            self._por_na_fila(ItemFila(u, modo))
        self._proximo()
        self._atualizar_resumo()

    def _por_na_fila(self, it):
        texto = os.path.basename(it.arquivo_existente) if it.arquivo_existente else it.url
        it.item = QtWidgets.QTreeWidgetItem([texto, "", _t("Na fila") + (_t(" (página)") if it.modo == "pagina" else ""),
                                             "", "", ""])
        it.item.setData(0, QtCore.Qt.UserRole, id(it))
        it.item.setSizeHint(0, QtCore.QSize(0, 30))
        it.item.setToolTip(0, it.arquivo_existente or it.url)
        self.arvore.addTopLevelItem(it.item)
        it.barra = QtWidgets.QProgressBar()
        it.barra.setRange(0, 1000)
        it.barra.setValue(0)
        it.barra.setFormat("")
        self.arvore.setItemWidget(it.item, 3, it.barra)
        self.fila.append(it)

    def adicionar_paginas(self, pedidos):
        """pedidos: [(id do vídeo, arquivo que já existe, como foi reconhecido)]"""
        ja = {(i.id, i.arquivo_existente) for i in self.fila if i.modo == "pagina" and i.estado in ("fila", "baixando", "pagina")}
        for vid, arquivo, como in pedidos:
            if (vid, arquivo) in ja or not arquivo:
                continue
            it = ItemFila(core.url_do_video(vid), "pagina", arquivo_existente=arquivo, como=como)
            it.id = vid
            self._por_na_fila(it)
        self._proximo()
        self._atualizar_resumo()

    def pagina_de_arquivo(self):
        filtro = _t("Vídeo ou áudio (") + " ".join("*" + e for e in sorted(core.EXT_VIDEO | core.EXT_AUDIO)) + ")"
        arquivo, _ = QtWidgets.QFileDialog.getOpenFileName(self, _t("Vídeo que você já tem"), self.cfg.get("pasta"), filtro)
        if not arquivo:
            return
        arquivo = os.path.normpath(arquivo)
        sugestao = ""
        m = core.RE_ID_COLCHETES.search(os.path.basename(arquivo))
        if m:
            sugestao = core.url_do_video(m.group(1))
        else:
            r = self.janela.banco.um("SELECT video_id FROM ligacoes WHERE caminho=?", (arquivo,))
            if r:
                sugestao = core.url_do_video(r["video_id"])
        texto, ok = QtWidgets.QInputDialog.getText(
            self, "EternalTube", _t("Link do vídeo no YouTube:\n{arquivo}", arquivo=os.path.basename(arquivo)),
            QtWidgets.QLineEdit.Normal, sugestao)
        if not ok:
            return
        vid = core.id_do_video(texto)
        if not vid:
            QtWidgets.QMessageBox.warning(self, "EternalTube", _t("Isso não parece o link de um vídeo do YouTube."))
            return
        self.adicionar_paginas([(vid, arquivo, None)])

    def _de_item(self, qitem):
        k = qitem.data(0, QtCore.Qt.UserRole)
        for i in self.fila:
            if id(i) == k:
                return i
        return None

    def selecionados(self):
        return [x for x in (self._de_item(q) for q in self.arvore.selectedItems()) if x]

    def ativos(self):
        return [i for i in self.fila if i.estado in ("baixando", "pagina")]

    def _proximo(self):
        limite = max(1, int(self.cfg.get("simultaneos", 1)))
        for it in self.fila:
            if len(self.ativos()) >= limite:
                break
            if it.estado == "fila":
                self._iniciar(it)
        self._atualizar_resumo()

    def _situacao(self, it, texto, cor=None):
        it.item.setText(2, texto)
        it.item.setToolTip(2, texto)
        if cor:
            it.item.setForeground(2, QtGui.QColor(cor))

    def _iniciar(self, it: ItemFila):
        it.estado = "baixando"
        self._situacao(it, _t("Começando…"), "#c9cdd4")
        motor, cfg, banco = self.janela.motor, self.cfg, self.janela.banco

        if it.modo == "pagina":
            def tarefa(emitir, parar):
                pac = pagina.pagina_de_arquivo_existente(cfg, motor, banco, it.arquivo_existente, it.id,
                                                         ao_etapa=lambda t: emitir("etapa", t), parar=parar,
                                                         como=it.como)
                emitir("inicio", {"title": pac["info"].get("title"), "channel": pac["info"].get("channel"),
                                  "id": it.id, "pagina": True})
                return {"pacote": pac}
        else:
            def tarefa(emitir, parar):
                return baixar(emitir, parar)

        def baixar(emitir, parar):
            dl = core.Download(it.url, it.modo)
            r = dl.executar(motor, cfg, ao_evento=emitir, parar=parar)
            if r.parado:
                return {"parado": True}
            if not dl.arquivo or not os.path.exists(dl.arquivo):
                raise core.ErroEternalTube(dl.erro or _t("O yt-dlp terminou sem gerar o arquivo."))
            emitir("baixado", {"arquivo": dl.arquivo, "avisos": dl.avisos})
            pac = pagina.depois_do_download(cfg, motor, banco, dl.arquivo, dl.id, it.modo,
                                            ao_etapa=lambda t: emitir("etapa", t), parar=parar)
            return {"pacote": pac, "erro_parcial": dl.erro if r.rc != 0 else None, "legendas": dl.legendas}

        if it.modo == "pagina":
            it.barra.setRange(0, 0)               # sem porcentagem: barra andando
        t = Tarefa(tarefa, self)
        it.tarefa = t
        t.evento.connect(lambda tipo, d, it=it: self._evento(it, tipo, d))
        t.pronto.connect(lambda res, it=it: self._baixou(it, res))
        t.falhou.connect(lambda msg, it=it: self._falhou(it, msg))
        t.start()

    def _evento(self, it, tipo, d):
        if tipo == "inicio" and d.get("pagina"):
            it.titulo = d.get("title") or it.url
            it.canal = d.get("channel") or ""
            it.item.setText(1, it.canal)
            it.item.setToolTip(0, f"{it.titulo}\n{it.arquivo_existente}")
        elif tipo == "inicio":
            it.titulo = d.get("title") or it.url
            it.canal = d.get("channel") or ""
            it.id = d.get("id") or it.id
            it.partes = max(1, str(d.get("format_id") or "").count("+") + 1)
            it.item.setText(0, it.titulo)
            it.item.setToolTip(0, f"{it.titulo}\n{it.url}")
            it.item.setText(1, it.canal)
            info = [x for x in (d.get("resolution"), d.get("vcodec"), d.get("acodec")) if x and x != "none"]
            self._situacao(it, _t("Baixando ") + " · ".join(info), "#c9cdd4")
            self.log(_t("▶ {titulo} — formatos {get} ({info})", titulo=it.titulo, get=d.get('format_id'), info=' · '.join(info)))
        elif tipo == "progresso":
            frac = d.get("fracao")
            partes = d.get("partes") or []
            k = max(0, len(partes) - 1)
            if frac is not None:
                total = min(1.0, (min(k, it.partes - 1) + frac) / it.partes)
                it.barra.setValue(int(total * 1000))
                it.barra.setFormat(f"{core.dec(total * 100, 0)}%")
            if d.get("velocidade"):
                it.item.setText(4, core.tamanho(d["velocidade"]) + "/s")
            if d.get("falta") is not None:
                it.item.setText(5, core.duracao(d["falta"]))
        elif tipo == "etapa":
            if it.estado == "baixando" and it.modo != "pagina":
                it.barra.setValue(1000)
                it.barra.setFormat("100%")
            self._situacao(it, d, "#4dd0e1")
            it.item.setText(4, "")
            it.item.setText(5, "")
        elif tipo == "aviso":
            if d not in it.avisos:
                it.avisos.append(d)
                self.log("⚠ " + d)
                self.janela.avisar_motor(d)
        elif tipo == "baixado":
            it.arquivo = d["arquivo"]

    def _baixou(self, it, res):
        if res.get("parado"):
            it.estado = "parado"
            self._situacao(it, _t("Parado"), "#ffd43b")
            self._proximo()
            return
        pac = res["pacote"]
        it.pacote = pac
        it.arquivo = pac["arquivo"]
        emb = (res.get("legendas") or {}).get("embutidas") or []
        if emb:
            self.log(_t("  Legendas embutidas (sem recodificar): ") + ", ".join(f"{x['idioma']} ({x['como']})" for x in emb)
                     + _t(" — os originais ficaram ao lado do vídeo"))
        if pac.get("html"):
            it.estado = "pagina"
            self._situacao(it, "TIFF…", "#4dd0e1")
            self._fotografo().fotografar(pac["html"], pac["tiff"], pac.get("descricao_tiff", ""),
                                         pac["info"].get("webpage_url", ""), f"{core.PROGRAMA} {core.VERSAO}")
        else:
            self._fechar(it, tiff_ok=False)

    def _fotografo(self):
        if self.fotografo is None:
            import EternalTube_render as render
            self.fotografo = render.Fotografo(self)
            self.fotografo.pronto.connect(self._tiff_pronto)
        return self.fotografo

    def _tiff_pronto(self, tiff, erro):
        for it in self.fila:
            if it.pacote and it.pacote.get("tiff") == tiff and it.estado == "pagina":
                if erro:
                    self.log(_t("⚠ TIFF de “{titulo}”: {erro} (o HTML ficou pronto)", titulo=it.titulo, erro=erro))
                self._fechar(it, tiff_ok=not erro)
                return

    def _fechar(self, it, tiff_ok):
        self._situacao(it, "SHA-256…", "#4dd0e1")
        cfg, banco = self.cfg, self.janela.banco

        def tarefa(emitir, parar):
            return pagina.fechar_pacote(cfg, banco, it.pacote, tiff_ok)

        t = Tarefa(tarefa, self)
        it.tarefa = t
        t.pronto.connect(lambda pac, it=it: self._pronto(it, tiff_ok))
        t.falhou.connect(lambda msg, it=it: self._falhou(it, msg))
        t.start()

    def _pronto(self, it, tiff_ok):
        it.estado = "pronto"
        it.barra.setRange(0, 1000)
        tam = core.tamanho(os.path.getsize(it.arquivo)) if it.arquivo and os.path.exists(it.arquivo) else ""
        extra = _t(" + página") if (it.pacote or {}).get("html") else ""
        if it.pacote and it.pacote.get("html") and not tiff_ok:
            extra = _t(" + página (sem TIFF)")
        if it.modo == "pagina":
            self._situacao(it, _t("✔ Página pronta") + ("" if tiff_ok else _t(" (sem TIFF)")) + _t(" · ao lado do arquivo"), "#3ddc84")
        else:
            self._situacao(it, _t("✔ Salvo{extra} · {tam}", extra=extra, tam=tam), "#3ddc84")
        it.item.setToolTip(2, it.arquivo or "")
        mini = icone_da_miniatura(it.arquivo, it.id) if it.arquivo and it.id else None
        if mini is not None:
            it.item.setIcon(0, mini)
        it.barra.setValue(1000)
        it.barra.setFormat("100%")
        self.log(f"✔ {it.titulo} → " + ((it.pacote or {}).get("html") if it.modo == "pagina" else it.arquivo))
        if it.id:
            self.concluido.emit(it.id)
        # só o que foi baixado agora com a caixa marcada; a "página de um vídeo que já tenho" só vai se aquele
        # vídeo já tinha sido mandado antes (aí o Ambário completa o registro com a página nova)
        if self.cfg.get("ambario", True) and it.youtube and it.arquivo \
                and os.path.splitext(it.arquivo)[1].lower() in core.EXT_VIDEO \
                and not str(it.modo).startswith("audio") \
                and (it.modo != "pagina" or core.ja_mandado_ao_ambario(self.janela.banco, it.arquivo)):
            self.janela.mandar_ao_ambario(it.arquivo, it.id, it.pacote, forcar=(it.modo == "pagina"),
                                          titulo=it.titulo)
        self._proximo()

    def _falhou(self, it, msg):
        msg = core.explicar_erro(msg, self.cfg)
        it.estado = "erro"
        it.barra.setRange(0, 1000)
        it.erro = msg
        curto = msg.strip().splitlines()[-1] if msg.strip() else _t("erro")
        if core.RE_BLOQUEIO.search(msg):
            curto = _t("Bloqueio · Cookies")
            self.janela.statusBar().showMessage(msg.split("\n\n")[0], 30000)
        elif core.RE_GEO.search(msg):
            curto = _t("Outro país · Conexão")
            self.janela.statusBar().showMessage(msg.split("\n\n")[0], 30000)
        self._situacao(it, "✖ " + curto[:120], "#ff5c5c")
        it.item.setToolTip(2, msg)
        self.log(f"✖ {it.titulo or it.url}: {msg}")
        self._proximo()

    def parar_selecionados(self):
        alvo = self.selecionados() or self.ativos()
        for it in alvo:
            if it.estado == "fila":
                it.estado = "parado"
                self._situacao(it, _t("Tirado da fila"), "#8a8f98")
            elif it.estado == "baixando" and it.tarefa is not None:
                it.tarefa.parar.set()
                self._situacao(it, _t("Parando…"), "#ffd43b")
        self._atualizar_resumo()

    def tirar_prontos(self):
        for it in list(self.fila):
            if it.estado in ("pronto", "erro", "parado"):
                i = self.arvore.indexOfTopLevelItem(it.item)
                if i >= 0:
                    self.arvore.takeTopLevelItem(i)
                self.fila.remove(it)
        self._atualizar_resumo()

    def _atualizar_resumo(self):
        n = {k: sum(1 for i in self.fila if i.estado == k) for k in ("fila", "baixando", "pagina", "pronto", "erro")}
        partes = []
        if n["baixando"] or n["pagina"]:
            partes.append(f"⟳ {n['baixando'] + n['pagina']}")
        if n["fila"]:
            partes.append(f"… {n['fila']}")
        if n["pronto"]:
            partes.append(f"✔ {n['pronto']}")
        if n["erro"]:
            partes.append(f"✖ {n['erro']}")
        ui_curto(self.resumo, " · ".join(partes),
                 _t("Em andamento {baixando}, na fila {fila}, salvos {pronto}, com erro {erro}").format(
                     **dict(n, baixando=n["baixando"] + n["pagina"])) if partes else "")

    def _abrir_item(self, it):
        if it is None:
            return
        if it.pacote and it.pacote.get("html"):
            abrir_no_sistema(it.pacote["html"])
        elif it.arquivo:
            mostrar_na_pasta(it.arquivo)

    def _menu(self, pos):
        it = self._de_item(self.arvore.itemAt(pos)) if self.arvore.itemAt(pos) else None
        if it is None:
            return
        m = QtWidgets.QMenu(self)
        if it.pacote and it.pacote.get("html"):
            m.addAction(_t("Abrir página"), lambda: abrir_no_sistema(it.pacote["html"]))
        if it.pacote and it.pacote.get("tiff") and os.path.exists(it.pacote["tiff"]):
            m.addAction(_t("Abrir o TIFF"), lambda: abrir_no_sistema(it.pacote["tiff"]))
        if it.arquivo:
            m.addAction(_t("Mostrar na pasta"), lambda: mostrar_na_pasta(it.arquivo))
        if it.estado == "pronto" and it.arquivo and os.path.splitext(it.arquivo)[1].lower() in core.EXT_VIDEO:
            m.addAction("→ Ambário", lambda: self.janela.mandar_ao_ambario(it.arquivo, it.id, it.pacote,
                                                                                    forcar=True, titulo=it.titulo))
        m.addAction(_t("Abrir no navegador"), lambda: abrir_no_sistema(it.url))
        m.addAction(_t("Copiar o link"), lambda: QtWidgets.QApplication.clipboard().setText(it.url))
        if it.estado in ("erro", "parado"):
            m.addAction(_t("Tentar de novo"), lambda: self._de_novo(it))
        if it.erro:
            m.addAction(_t("Ver o erro"), lambda: QtWidgets.QMessageBox.information(self, "EternalTube", it.erro))
        m.exec(self.arvore.viewport().mapToGlobal(pos))

    def _de_novo(self, it):
        it.estado = "fila"
        it.barra.setRange(0, 1000)
        it.erro = ""
        it.barra.setValue(0)
        it.barra.setFormat("")
        self._situacao(it, _t("Na fila"), "#c9cdd4")
        self._proximo()

    def ocupado(self):
        return bool(self.ativos()) or any(i.estado == "fila" for i in self.fila)

    def parar_tudo(self):
        for it in self.fila:
            if it.tarefa is not None and it.tarefa.isRunning():
                it.tarefa.parar.set()
        for it in self.fila:
            if it.tarefa is not None:
                it.tarefa.wait(15000)


# ════════════════════════════════════════════════════════════════════════════
# Aba Canais
# ════════════════════════════════════════════════════════════════════════════
class DialogoPastas(QtWidgets.QDialog):
    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.setWindowTitle(_t("Pastas"))
        self.resize(640, 380)
        lay = QtWidgets.QVBoxLayout(self)
        t = ui_curto(
            QtWidgets.QLabel(), "ⓘ + " + (os.path.basename(os.path.normpath(cfg.get("pasta") or "")) or "?"),
            _t("O EternalTube procura nestas pastas (e nas subpastas) os vídeos que você já tem "
               "— inclusive os baixados pelo Stacher7, pelo yt-dlp ou por outros programas — e "
               "os reconhece pelo [ID] no nome, pelo .info.json ao lado, pelo endereço gravado "
               "no arquivo ou pelo título + duração.\n\nA pasta onde o EternalTube salva sempre "
               "entra: {get}", get=cfg.get('pasta')))
        t.setWordWrap(True)
        lay.addWidget(t)
        self.lista = QtWidgets.QListWidget()
        for p in cfg.get("pastas_extras") or []:
            self.lista.addItem(p)
        lay.addWidget(self.lista, 1)
        b = QtWidgets.QHBoxLayout()
        add = ui_curto(QtWidgets.QPushButton(""), _t("+ Pasta"), _t("Adicionar pasta…"))
        add.clicked.connect(self._add)
        rem = ui_curto(QtWidgets.QPushButton(""), _t("Tirar"), _t("Tirar da lista"))
        rem.clicked.connect(lambda: [self.lista.takeItem(self.lista.row(i)) for i in self.lista.selectedItems()])
        b.addWidget(add)
        b.addWidget(rem)
        b.addStretch(1)
        ok = QtWidgets.QPushButton("OK")
        ok.setObjectName("principal")
        ok.clicked.connect(self.accept)
        b.addWidget(ok)
        lay.addLayout(b)

    def _add(self):
        p = QtWidgets.QFileDialog.getExistingDirectory(self, _t("Pasta com vídeos já baixados"))
        if p:
            self.lista.addItem(os.path.normpath(p))

    def pastas(self):
        return [self.lista.item(i).text() for i in range(self.lista.count())]


class AbaCanais(QtWidgets.QWidget):
    FILTROS = [(_t("Todos"), None), (_t("Salvos"), "salvos"), (_t("Faltam"), "falta"), (_t("Só áudio"), "so_audio"),
               (_t("Conferir"), "conferir"), (_t("Saíram"), "saiu"), (_t("Tirados"), "fora")]
    COLUNAS = [_t("Estado"), _t("Data"), _t("Título"), _t("Duração"), "Views", _t("Arquivo")]

    def __init__(self, janela):
        super().__init__()
        self.janela = janela
        self.cfg = janela.cfg
        self.banco = janela.banco
        self.aval = None
        self.colecao_id = None
        self.tarefa = None
        self._pastas_varridas = False

        raiz = QtWidgets.QHBoxLayout(self)
        raiz.setContentsMargins(14, 12, 14, 10)
        raiz.setSpacing(12)

        # esquerda: pesquisas salvas
        esq = QtWidgets.QVBoxLayout()
        r = ui_curto(QtWidgets.QLabel(""), _t("Pesquisas"), _t("Pesquisas salvas"))
        r.setObjectName("rotulo")
        esq.addWidget(r)
        self.salvas = QtWidgets.QListWidget()
        self.salvas.setFixedWidth(250)
        self.salvas.itemClicked.connect(self._abrir_salva)
        esq.addWidget(self.salvas, 1)
        apagar = ui_curto(QtWidgets.QPushButton(""), _t("Esquecer"), _t("Esquecer a pesquisa"))
        apagar.clicked.connect(self._apagar_salva)
        esq.addWidget(apagar)
        raiz.addLayout(esq)

        # direita
        dir_ = QtWidgets.QVBoxLayout()
        dir_.setSpacing(10)
        form = QtWidgets.QHBoxLayout()
        self.canal = QtWidgets.QLineEdit()
        self.canal.setPlaceholderText(_t("Canal: @nome ou link"))
        self.termo = QtWidgets.QLineEdit()
        self.termo.setPlaceholderText(_t("Pesquisa (opcional)"))
        self.termo.setToolTip(ui_dica(_t("Procura nos títulos dos vídeos do canal, sem ligar para maiúsculas, acentos, hífens e\n"
                              "espaços, e aceita 1–2 letras de diferença (acha “Xmal Deutchland” e “X-Mal Deutschland”).\n"
                              "Vazio = o canal inteiro.")))
        for w in (self.canal, self.termo):
            w.returnPressed.connect(lambda: self.analisar(None))
        self.c_busca = ui_curto(QtWidgets.QCheckBox(""), _t("+ Busca YT"), _t("Somar a busca do YouTube"))
        self.c_busca.setToolTip(ui_dica((_t("Somar a busca do YouTube")) + "\n" + (_t("Junta também o que a busca do próprio YouTube dentro do canal encontra (ela olha a descrição,\n"
                                "mas costuma trazer vídeos de outras bandas — confira e tire os que não são)."))))
        self.b_analisar = QtWidgets.QPushButton(_t("Analisar"))
        self.b_analisar.setObjectName("principal")
        self.b_analisar.clicked.connect(lambda: self.analisar(None))
        form.addWidget(self.canal, 5)
        form.addWidget(self.termo, 4)
        form.addWidget(self.c_busca)
        form.addWidget(self.b_analisar)
        dir_.addLayout(form)

        # cabeçalho do canal + números
        topo = QtWidgets.QHBoxLayout()
        topo.setSpacing(14)
        self.avatar = QtWidgets.QLabel()
        self.avatar.setFixedSize(72, 72)
        topo.addWidget(self.avatar, 0, QtCore.Qt.AlignTop)
        info = QtWidgets.QVBoxLayout()
        info.setSpacing(2)
        self.l_nome = QtWidgets.QLabel(_t("Escolha um canal"))
        self.l_nome.setObjectName("canal_nome")
        self.l_sub = ui_curto(QtWidgets.QLabel(""), "", _t("A lista do canal é lida uma vez e fica guardada; “Atualizar a lista” lê de novo."))
        self.l_sub.setObjectName("rotulo")
        self.l_sub.setWordWrap(True)
        self.l_extra = QtWidgets.QLabel("")
        self.l_extra.setWordWrap(True)
        self.l_extra.setTextFormat(QtCore.Qt.RichText)
        info.addWidget(self.l_nome)
        info.addWidget(self.l_sub)
        info.addWidget(self.l_extra)
        info.addStretch(1)
        topo.addLayout(info, 1)
        self.anel = Anel()
        topo.addWidget(self.anel)
        cartoes = QtWidgets.QGridLayout()
        cartoes.setSpacing(8)
        self.k_total = Cartao("Total", "#e8e8e8")
        self.k_salvos = Cartao(_t("Salvos"), "#3ddc84")
        self.k_faltam = Cartao(_t("Faltam"), "#ff5c5c")
        self.k_audio = Cartao(_t("Só áudio"), "#4dd0e1")
        self.k_conferir = Cartao(_t("Conferir"), "#ffd43b")
        self.k_sairam = Cartao(_t("Saíram"), "#ff9f43")
        for i, k in enumerate((self.k_total, self.k_salvos, self.k_faltam, self.k_audio, self.k_conferir, self.k_sairam)):
            k.setMinimumWidth(110)
            cartoes.addWidget(k, i // 3, i % 3)
        topo.addLayout(cartoes)
        dir_.addLayout(topo)

        # mais antigos
        self.antigos = QtWidgets.QLabel("")
        self.antigos.setTextFormat(QtCore.Qt.RichText)
        self.antigos.setWordWrap(True)
        caixa = QtWidgets.QFrame()
        caixa.setObjectName("caixa")
        cl = QtWidgets.QVBoxLayout(caixa)
        cl.setContentsMargins(12, 8, 12, 8)
        cl.addWidget(self.antigos)
        self.caixa_antigos = caixa
        caixa.hide()
        dir_.addWidget(caixa)

        # filtro + tabela
        barra = QtWidgets.QHBoxLayout()
        self.filtro = QtWidgets.QComboBox()
        for nome, chave in self.FILTROS:
            self.filtro.addItem(nome, chave)
        self.filtro.currentIndexChanged.connect(self._preencher_tabela)
        self.procura = QtWidgets.QLineEdit()
        self.procura.setPlaceholderText(_t("Filtrar…"))
        self.procura.textChanged.connect(self._preencher_tabela)
        self.l_lista = QtWidgets.QLabel("")
        self.l_lista.setObjectName("rotulo")
        barra.addWidget(self.filtro)
        barra.addWidget(self.procura, 1)
        barra.addWidget(self.l_lista)
        dir_.addLayout(barra)

        self.tabela = QtWidgets.QTableWidget(0, len(self.COLUNAS))
        self.tabela.setHorizontalHeaderLabels(self.COLUNAS)
        self.tabela.verticalHeader().hide()
        self.tabela.setAlternatingRowColors(True)
        self.tabela.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.tabela.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.tabela.setIconSize(QtCore.QSize(48, 27))
        self._minis = {}
        self.tabela.setSortingEnabled(True)
        self.tabela.sortByColumn(1, QtCore.Qt.AscendingOrder)       # do mais antigo ao mais novo
        h = self.tabela.horizontalHeader()
        for i, w in enumerate((215, 110, 400, 75, 105, 240)):
            self.tabela.setColumnWidth(i, w)
        h.setSectionResizeMode(2, QtWidgets.QHeaderView.Stretch)
        self.tabela.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.tabela.customContextMenuRequested.connect(self._menu)
        self.tabela.cellDoubleClicked.connect(self._duplo)
        dir_.addWidget(self.tabela, 1)

        acoes = QtWidgets.QHBoxLayout()
        self.b_baixar = ui_curto(QtWidgets.QPushButton(""), _t("Baixar"), _t("Baixar os que faltam"))
        self.b_baixar.setObjectName("principal")
        self.b_baixar.clicked.connect(self._baixar_faltam)
        self.b_atualizar = ui_curto(QtWidgets.QPushButton(""), _t("Atualizar"), _t("Atualizar a lista"))
        menu = QtWidgets.QMenu(self.b_atualizar)
        menu.addAction(_t("Só os novos"), lambda: self.analisar("rapido"))
        menu.addAction(_t("Lista inteira"), lambda: self.analisar("inteira"))
        self.b_atualizar.setMenu(menu)
        self.b_atualizar.setToolTip(ui_dica((_t("Atualizar a lista")) + "\n" + (_t("Ao analisar um canal já lido, o EternalTube procura sozinho os vídeos novos\n"
                                    "se a lista tiver mais de 1 hora. A lista inteira descobre também os que saíram."))))
        self.b_paginas = ui_curto(QtWidgets.QPushButton(""), _t("Páginas"), _t("Páginas dos salvos"))
        self.b_paginas.setToolTip(ui_dica((_t("Páginas dos salvos")) + "\n" + (_t("Gera o print da página do YouTube (HTML + TIFF, com a data do print) para os vídeos\n"
                                  "da pesquisa que você já tem e ainda não têm página — sem baixar os vídeos de novo.\n"
                                  "Os arquivos ficam ao lado de cada vídeo."))))
        self.b_paginas.clicked.connect(self._paginas_dos_salvos)
        self.b_pastas = QtWidgets.QPushButton(_t("Pastas…"))
        self.b_pastas.setToolTip(_t("Onde procurar os vídeos que você já tem"))
        self.b_pastas.clicked.connect(self._pastas)
        self.b_procurar = ui_curto(QtWidgets.QPushButton(""), _t("Procurar"), _t("Procurar nas pastas"))
        self.b_procurar.clicked.connect(self._procurar_de_novo)
        self.b_datas = QtWidgets.QPushButton(_t("Datas exatas"))
        self.b_datas.setToolTip(_t("A lista do canal só dá a data aproximada (“há 10 anos”). Isto abre cada vídeo da\n"
                                "pesquisa que ainda não tem data exata (~1 s por vídeo, sem baixar nada)."))
        self.b_datas.clicked.connect(self._datas_exatas)
        self.b_parar = QtWidgets.QPushButton(_t("Parar"))
        self.b_parar.setObjectName("parar")
        self.b_parar.clicked.connect(self.parar)
        self.b_parar.hide()
        self.progresso = QtWidgets.QLabel("")
        self.progresso.setObjectName("rotulo")
        for b in (self.b_baixar, self.b_paginas, self.b_atualizar, self.b_pastas, self.b_procurar, self.b_datas):
            acoes.addWidget(b)
        acoes.addStretch(1)
        acoes.addWidget(self.progresso)
        acoes.addWidget(self.b_parar)
        dir_.addLayout(acoes)
        raiz.addLayout(dir_, 1)

        self._habilitar(False)
        self.recarregar_salvas()

    # ── pesquisas salvas ────────────────────────────────────────────────────
    def recarregar_salvas(self):
        self.salvas.clear()
        for c in core.colecoes(self.banco):
            nome = c["canal_nome"] or c["canal_id"]
            termo = c["termo"] or _t("canal inteiro")
            it = QtWidgets.QListWidgetItem(f"{nome}\n{termo}")
            it.setData(QtCore.Qt.UserRole, c["id"])
            it.setToolTip(f"{nome} — {termo}")
            self.salvas.addItem(it)
            if c["id"] == self.colecao_id:
                it.setSelected(True)

    def _abrir_salva(self, item):
        cid = item.data(QtCore.Qt.UserRole)
        c = self.banco.um("SELECT c.*, k.handle, k.url FROM colecoes c LEFT JOIN canais k ON k.id=c.canal_id WHERE c.id=?", (cid,))
        if not c:
            return
        self.canal.setText(c["handle"] or c["url"] or c["canal_id"])
        self.termo.setText(c["termo"] or "")
        self.c_busca.setChecked(bool(c["com_busca"]))
        self.analisar(False)

    def _apagar_salva(self):
        item = self.salvas.currentItem()
        if not item:
            return
        if QtWidgets.QMessageBox.question(self, "EternalTube", _t("Esquecer esta pesquisa? (A lista do canal, os vídeos "
                                          "salvos e as marcações continuam.)")) == QtWidgets.QMessageBox.Yes:
            core.apagar_colecao(self.banco, item.data(QtCore.Qt.UserRole))
            self.recarregar_salvas()

    # ── análise ─────────────────────────────────────────────────────────────
    def ocupado(self):
        return self.tarefa is not None and self.tarefa.isRunning()

    def _habilitar(self, tem_dados):
        for b in (self.b_baixar, self.b_atualizar, self.b_datas, self.b_paginas):
            b.setEnabled(tem_dados and not self.ocupado())
        self.b_analisar.setEnabled(not self.ocupado())
        self.b_procurar.setEnabled(not self.ocupado())

    def pastas_mudaram(self):
        self._pastas_varridas = False

    def _rodar(self, funcao, ao_pronto, texto):
        if self.ocupado():
            return
        self._prog = {}
        self._erros_yt = 0
        self.progresso.setText(texto)
        self.b_parar.show()
        t = Tarefa(funcao, self)
        self.tarefa = t
        t.evento.connect(self._evento)
        t.pronto.connect(lambda r: (self._fim_tarefa(), ao_pronto(r)))
        t.falhou.connect(lambda m: (self._fim_tarefa(), self._erro(m)))
        t.start()
        self._habilitar(self.aval is not None)

    def _fim_tarefa(self):
        self.b_parar.hide()
        self.progresso.setText("")
        self.tarefa = None
        self._habilitar(self.aval is not None)
        if getattr(self, "_erros_yt", 0):
            self.janela.statusBar().showMessage(
                _t("O yt-dlp deu {erros_yt} erro(s) ao ler os vídeos — veja o registro na aba "
                   "Baixar (se for mudança do YouTube, use “Atualizar o yt-dlp”).", erros_yt=self._erros_yt), 20000)
        if getattr(self, "_varrer_depois", False):
            self._varrer_depois = False
            QtCore.QTimer.singleShot(0, self._procurar_de_novo)

    def _erro(self, m):
        if m.strip() == _t("Parado."):
            return
        QtWidgets.QMessageBox.warning(self, "EternalTube", core.explicar_erro(m, self.cfg))

    def parar(self):
        if self.tarefa is not None:
            self.tarefa.parar.set()
            self.progresso.setText(_t("Parando…"))

    def _evento(self, tipo, d):
        prog = getattr(self, "_prog", {})
        if tipo == "progresso":
            fase = d.get("fase")
            if fase == "lista":
                prog["lista"] = _t("Lista · {get} · {num}", get=core.NOME_ABA.get(d['aba'], d['aba']), num=core.num(d['lidos']))
            elif fase == "novos":
                prog["lista"] = _t("Novos · {num}", num=core.num(d['lidos']))
            elif fase == "pastas":
                prog["lista"] = _t("Pastas · {num} (+{num2})", num=core.num(d['lidos']), num2=core.num(d['novos']))
            elif fase == "datas":
                prog["datas"] = (_t("Datas · {feitos}/{total}", feitos=d['feitos'], total=d['total'])
                                 if d["feitos"] < d["total"] else "")
            prog.pop("etapa", None)
        elif tipo == "etapa":
            prog.clear()
            prog["etapa"] = d
        elif tipo == "erro_yt":
            self._erros_yt = getattr(self, "_erros_yt", 0) + 1
            self.janela.baixar.log("⚠ yt-dlp: " + core.explicar_erro(str(d), self.cfg).replace("\n\n", " — "))
            return
        elif tipo == "avaliacao":
            self.mostrar(d)
            return
        self._prog = prog
        self.progresso.setText(" · ".join(v for k, v in prog.items() if v) or "…")

    def analisar(self, modo_lista=None):
        """modo_lista: None (automático: lista inteira na 1ª vez; depois, a rápida se a última
        leitura tem mais de 1 hora), "rapido" ou "inteira"."""
        if modo_lista is True:
            modo_lista = "inteira"
        texto = self.canal.text().strip()
        if not texto:
            QtWidgets.QMessageBox.information(self, "EternalTube", _t("Escreva o endereço do canal (ou o @nome)."))
            return
        termo = self.termo.text().strip()
        com_busca = self.c_busca.isChecked() and bool(termo)
        motor, banco, cfg = self.janela.motor, self.banco, self.cfg
        varrer = modo_lista == "inteira" or not self._pastas_varridas

        def tarefa(emitir, parar):
            tipo = core.tipo_de_endereco(texto)
            conhecido = banco.canal_por_url(core.base_do_canal(texto)) if tipo != "video" else None
            lista_lida = conhecido is not None and bool(conhecido["listado_em"])
            cid = conhecido["id"] if conhecido is not None else None
            ao_erro = lambda m: emitir("erro_yt", m)  # noqa: E731
            feitos = [0]

            def datas(ids):
                feitos[0] = 0
                emitir("progresso", {"fase": "datas", "feitos": 0, "total": len(ids)})

                def um(r):
                    feitos[0] += 1
                    emitir("progresso", {"fase": "datas", "feitos": feitos[0], "total": len(ids)})
                core.detalhes_de_videos(motor, ids, ao_video=um, parar=parar, banco=banco, ao_erro=ao_erro)

            # 1. prévia em segundos pela busca do YouTube (canal ainda não lido + pesquisa)
            previa, fio_datas = None, None
            if not lista_lida and termo and tipo != "video":
                emitir("etapa", _t("Buscando “{termo}” no canal…", termo=termo))
                try:
                    previa = core.previa_pela_busca(motor, banco, texto, termo, parar=parar)
                except core.ErroEternalTube as e:
                    if str(e) == _t("Parado."):
                        raise
                    ao_erro(_t("A busca do YouTube falhou: {e}", e=e))
                if previa:
                    cid = previa["cid"]
            if varrer:
                emitir("etapa", _t("Procurando nas pastas…"))
                core.varrer_pastas(banco, motor, core.pastas_de_busca(cfg),
                                   ao_progresso=lambda d: emitir("progresso", d), parar=parar)
            if previa:
                col = core.abrir_colecao(banco, cid, termo, com_busca)
                if com_busca:
                    core.guardar_busca_youtube(banco, col, previa["todos"])
                aval = core.avaliar_colecao(banco, col)
                aval["previa"] = True
                emitir("avaliacao", aval)
                faltam = [i["id"] for i in aval["itens"] if not i["exata"]]
                if faltam:          # as datas exatas vêm junto com a leitura da lista inteira
                    fio_datas = threading.Thread(target=datas, args=(faltam,), daemon=True)
                    fio_datas.start()
            # 2. a lista do canal: inteira na 1ª vez (ou se pedida); senão a rápida
            try:
                if not lista_lida or modo_lista == "inteira":
                    cid = core.listar_canal(motor, banco, texto, ao_progresso=lambda d: emitir("progresso", d),
                                            parar=parar)
                elif modo_lista == "rapido" or lista_antiga(conhecido):
                    emitir("etapa", _t("Procurando vídeos novos no canal…"))
                    core.listar_canal(motor, banco, texto, ao_progresso=lambda d: emitir("progresso", d),
                                      parar=parar, rapido=True)
            finally:
                if fio_datas is not None:
                    fio_datas.join()
            # 3. a conta, e as datas exatas que ainda faltarem
            col = core.abrir_colecao(banco, cid, termo, com_busca)
            if com_busca and not previa:
                emitir("etapa", _t("Buscando no canal pelo YouTube…"))
                try:
                    core.guardar_busca_youtube(banco, col, core.busca_no_canal(motor, banco.canal(cid)["url"], termo,
                                                                               parar=parar))
                except core.ErroEternalTube as e:
                    if str(e) == _t("Parado."):
                        raise
                    ao_erro(_t("A busca do YouTube falhou: {e}", e=e))
            aval = core.avaliar_colecao(banco, col)
            emitir("avaliacao", aval)
            faltam = [i["id"] for i in aval["itens"] if not i["exata"] and not i["saiu"]]
            if faltam and len(faltam) <= LIMITE_DATAS_AUTOMATICAS:
                datas(faltam)
                aval = core.avaliar_colecao(banco, col)
            return aval

        def pronto(aval):
            self._pastas_varridas = self._pastas_varridas or varrer
            self.mostrar(aval)
            self.recarregar_salvas()

        self._rodar(tarefa, pronto, _t("Lendo…"))

    def reavaliar(self):
        if self.colecao_id is None or self.ocupado():
            return
        try:
            self.mostrar(core.avaliar_colecao(self.banco, self.colecao_id))
        except core.ErroEternalTube:
            pass

    def _procurar_de_novo(self):
        motor, banco, cfg = self.janela.motor, self.banco, self.cfg
        col = self.colecao_id

        def tarefa(emitir, parar):
            r = core.varrer_pastas(banco, motor, core.pastas_de_busca(cfg),
                                   ao_progresso=lambda d: emitir("progresso", d), parar=parar)
            return r, (core.avaliar_colecao(banco, col) if col is not None else None)

        def pronto(res):
            r, aval = res
            self._pastas_varridas = True
            if aval:
                self.mostrar(aval)
            self.janela.statusBar().showMessage(
                _t("Pastas: {num} vídeos/áudios ({num2} novos ou mudados, {num3} que sumiram)", num=core.num(r['arquivos']), num2=core.num(r['novos']), num3=core.num(r['sumidos'])), 8000)
        self._rodar(tarefa, pronto, _t("Procurando nas pastas…"))

    def _datas_exatas(self):
        if not self.aval:
            return
        faltam = [i["id"] for i in self.aval["itens"] if not i["exata"] and not i["saiu"]]
        if not faltam:
            QtWidgets.QMessageBox.information(self, "EternalTube", _t("Todos os vídeos da pesquisa já têm a data exata."))
            return
        if len(faltam) > 60:
            minutos = max(1, round(len(faltam) * 1.1 / 60))
            if QtWidgets.QMessageBox.question(
                    self, "EternalTube", _t("Abrir {num} vídeos para ler a data exata "
                                            "(~{minutos} min)?\nDá para parar no meio; o que já "
                                            "foi lido fica guardado.", num=core.num(len(faltam)), minutos=minutos)) != QtWidgets.QMessageBox.Yes:
                return
        motor, banco, col = self.janela.motor, self.banco, self.colecao_id

        def tarefa(emitir, parar):
            feitos = [0]

            def um(r):
                feitos[0] += 1
                emitir("progresso", {"fase": "datas", "feitos": feitos[0], "total": len(faltam)})
            core.detalhes_de_videos(motor, faltam, ao_video=um, parar=parar, banco=banco)
            return core.avaliar_colecao(banco, col)
        self._rodar(tarefa, self.mostrar, _t("Datas exatas…"))

    def _pastas(self):
        d = DialogoPastas(self.cfg, self)
        if d.exec():
            self.cfg["pastas_extras"] = d.pastas()
            self.cfg.salvar()
            self._pastas_varridas = False
            if self.colecao_id is not None:
                if self.ocupado():
                    self._varrer_depois = True        # 1.0 pulava em silêncio; agora espera a tarefa acabar
                    self.progresso.setText(self.progresso.text() + _t(" (depois: procurar nas pastas)"))
                else:
                    self._procurar_de_novo()

    # ── mostrar ─────────────────────────────────────────────────────────────
    def mostrar(self, aval):
        self.aval = aval
        self.colecao_id = aval["colecao"]["id"]
        c = aval["canal"]
        nome = c.get("nome") or c.get("id")
        self.l_nome.setText(nome)
        previa = bool(aval.get("previa"))
        partes = [p for p in (c.get("handle"), _t("{curto} inscritos", curto=core.curto(c['inscritos'])) if c.get("inscritos") else None,
                              None if previa else _t("{num} vídeos no canal", num=core.num(aval['canal_total']))) if p]
        d = c.get("atualizado_em") or c.get("listado_em")
        if d and not previa:
            partes.append(_t("lista de {d}/{d2}/{d3} {d4}", d=d[8:10], d2=d[5:7], d3=d[:4], d4=d[11:16]))
        if previa:
            partes.append(_t("prévia pela busca do YouTube — lendo a lista inteira do canal para conferir"))
        ui_curto(self.l_sub, (c.get("handle") or "") + (_t(" · ⟳ prévia") if previa else
                                                        _t(" · {num} vídeos", num=core.num(aval['canal_total']))), "\n".join(partes))
        av = None
        try:
            av = core.baixar_avatar(self.banco, c["id"]) if c.get("id") else None
        except Exception:
            av = None
        self.avatar.setPixmap(arte.avatar_redondo(av[0] if av else None, 72, nome))
        n = aval["total"]
        termo = aval["termo"]
        self.k_total.definir(core.num(n))
        self.k_salvos.definir(core.num(aval["salvos"]))
        self.k_faltam.definir(core.num(aval["faltam"]))
        self.k_audio.definir(core.num(aval["so_audio"]))
        self.k_conferir.definir(core.num(aval["conferir"]))
        self.k_sairam.definir(core.num(len(aval["sairam"])))
        frac = [(aval["salvos"] / n, arte.VERDE), (aval["so_audio"] / n, arte.CIANO),
                (aval["conferir"] / n, arte.AMARELO)] if n else []
        self.anel.definir(frac, f"{core.dec(aval['porcentagem'], 0)}%",
                          _t("salvo") if termo else _t("do canal"))
        extra = []
        alvo = f"“{html.escape(termo)}”" if termo else _t("o canal inteiro")
        extra.append(_t("<b>{num}</b> de <b>{n}</b> vídeos de {alvo} salvos ({dec}%) — faltam <b "
                        "style='color:#ff5c5c'>{num2}</b>", num=core.num(aval['salvos']), n=core.num(n), alvo=alvo, dec=core.dec(aval['porcentagem']), num2=core.num(aval['faltam'])))
        if n:
            extra.append(_t("Duração: {duracao_longa} salvos de {duracao_longa2}", duracao_longa=core.duracao_longa(aval['duracao_salva']), duracao_longa2=core.duracao_longa(aval['duracao_total'])))
        if aval["primeira"]:
            aprox = _t(" (algumas datas aproximadas)") if aval["sem_data_exata"] else ""
            extra.append(_t("Enviados de {data_br} a {data_br2}{aprox}", data_br=core.data_br(aval['primeira']), data_br2=core.data_br(aval['ultima']), aprox=aprox))
        if termo and not previa:
            extra.append(_t("No canal inteiro: {num} de {num2} salvos ({dec}%)", num=core.num(aval['canal_salvos']), num2=core.num(aval['canal_total']), dec=core.dec(aval['canal_porcentagem'])))
        sem_pagina = [i for i in aval["itens"] if i["arquivos"] and not i.get("pagina")]
        self.b_paginas.setText(_t("Páginas ({num})", num=core.num(len(sem_pagina))))
        ui_curto(self.l_extra, f"{core.num(aval['salvos'])} / {core.num(n)} · −<b style='color:#ff5c5c'>"
                               f"{core.num(aval['faltam'])}</b>", "<br>".join(extra))
        # mais antigos
        if aval["mais_antigos"]:
            linhas = []
            for i in aval["mais_antigos"]:
                nome_s, cor = core.SITUACOES[i["situacao"]]
                data = core.data_br(i["data"]) if i["exata"] else (f"≈ {i['data'][:4]}" if i["data"] else "—")
                simbolo = "✔" if i["situacao"] in core.CONTA_COMO_SALVO else ("♪" if i["situacao"] == "so_audio" else
                                                                             "?" if i["situacao"] == "conferir" else "✖")
                linhas.append(f"<span style='color:{cor}'>{simbolo}</span>&nbsp; <span style='color:#8a8f98'>{data}</span>"
                              f"&nbsp; {html.escape(i['titulo'])}")
            self.antigos.setText(_t("<b>Mais antigos</b><br>") + "<br>".join(linhas))
            self.caixa_antigos.show()
        else:
            self.caixa_antigos.hide()
        self.b_baixar.setText(_t("Baixar ({num})", num=core.num(aval['faltam'])))
        self._preencher_tabela()
        self._habilitar(True)
        self.b_baixar.setEnabled(aval["faltam"] > 0 and not self.ocupado())

    def _itens_filtrados(self):
        if not self.aval:
            return []
        chave = self.filtro.currentData()
        texto = core.chave_busca(self.procura.text())
        if chave == "fora":
            itens = [{"id": v["id"], "titulo": v["titulo"], "duracao": v["duracao"],
                      "data": v["data_exata"] or core.ts_para_data(v["ts_aprox"]), "exata": bool(v["data_exata"]),
                      "views": v["views"], "situacao": "falta", "arquivos": [], "como": "fora", "saiu": v["saiu_em"],
                      "pagina": None, "erro": v["situacao"], "ordem": v["ordem"]}
                     for v in self.aval["fora"]]
        else:
            itens = self.aval["itens"]
        saida = []
        for i in itens:
            if chave == "salvos" and i["situacao"] not in core.CONTA_COMO_SALVO:
                continue
            if chave in ("falta", "so_audio", "conferir") and i["situacao"] != chave:
                continue
            if chave == "saiu" and not i["saiu"]:
                continue
            if texto and texto not in core.chave_busca(i["titulo"]):
                continue
            saida.append(i)
        return saida

    def _preencher_tabela(self):
        itens = self._itens_filtrados()
        t = self.tabela
        t.setSortingEnabled(False)
        t.setRowCount(len(itens))
        for r, i in enumerate(itens):
            nome_s, cor = core.SITUACOES[i["situacao"]]
            nome_s = nome_s.split(" (")[0].replace(_t(" pelo EternalTube"), "").replace(_t(" como salvo"), "").replace(_t("Só o"), _t("Só"))
            if i.get("pagina"):
                nome_s += " · ▤"
            if i["saiu"]:
                nome_s += _t(" · saiu")
            a = ItemOrdenavel(nome_s, (list(core.SITUACOES).index(i["situacao"]), i["titulo"]))
            a.setForeground(QtGui.QColor(cor))
            a.setData(QtCore.Qt.UserRole, i["id"])
            dicas = [core.SITUACOES[i["situacao"]][0]]
            if i.get("pagina"):
                dicas.append(_t("Com a página de arquivo (▤)."))
            if i["como"] == "parecido":
                dicas.append(_t("Entrou na pesquisa por um título parecido (1–2 letras de diferença)."))
            elif i["como"] == "busca":
                dicas.append(_t("Entrou pela busca do YouTube (o título não tem o termo)."))
            elif i["como"] == "manual":
                dicas.append(_t("Posto na pesquisa à mão."))
            if i.get("erro") and i["erro"] not in ("public", "None", None):
                dicas.append(f"YouTube: {i['erro']}")
            if i["saiu"]:
                dicas.append(_t("Não estava mais na lista do canal em {saiu}.", saiu=i['saiu'][:10]))
            a.setToolTip("\n".join(dicas) or nome_s)
            t.setItem(r, 0, a)
            if i["data"]:
                txt = core.data_br(i["data"]) if i["exata"] else f"≈ {i['data'][:4]}"
            else:
                txt = "—"
            d = ItemOrdenavel(txt, (i["data"] or "", i.get("ordem") or 0))
            if not i["exata"]:
                d.setForeground(QtGui.QColor("#8a8f98"))
                d.setToolTip(_t("Data aproximada: a lista do canal só diz “há N anos”. Use “Datas exatas”."))
            t.setItem(r, 1, d)
            tt = ItemOrdenavel(i["titulo"], core.chave_busca(i["titulo"]))
            if i["como"] in ("parecido", "busca", "manual"):
                f = tt.font()
                f.setItalic(True)
                tt.setFont(f)
            tt.setToolTip(i["titulo"])
            mini = self._mini(i)
            if mini is not None:
                tt.setIcon(mini)
            t.setItem(r, 2, tt)
            du = ItemOrdenavel(core.duracao(i["duracao"]), i["duracao"] or 0)
            du.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
            t.setItem(r, 3, du)
            vi = ItemOrdenavel(core.num(i["views"]) if i["views"] is not None else "—", i["views"] or 0)
            vi.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
            t.setItem(r, 4, vi)
            arqs = i["arquivos"]
            como_txt = {"id_no_nome": _t("pelo [ID] no nome"), "info_json": _t("pelo .info.json"), "metadados": _t("pelo endereço no arquivo"),
                        "titulo": _t("pelo título e duração"), "titulo_duracao_diferente": _t("título igual, duração diferente"),
                        "eternaltube": _t("salvo pelo EternalTube")}
            if arqs:
                o = ItemOrdenavel(os.path.basename(arqs[0][0]) + (f"  (+{len(arqs) - 1})" if len(arqs) > 1 else ""),
                                  arqs[0][0])
                o.setToolTip("\n".join(f"{c}\n   ({como_txt.get(cm, cm)}, {_t('vídeo') if tp == 'video' else _t('áudio')})"
                                       for c, tp, cm in arqs))
            else:
                o = ItemOrdenavel("", "")
            t.setItem(r, 5, o)
        t.setSortingEnabled(True)
        self.l_lista.setText(core.num(len(itens)))

    def _mini(self, i):
        """A miniatura guardada ao lado do arquivo salvo (só do disco: nada é baixado para isso)."""
        if not i["arquivos"] or len(self._minis) > 400:
            return self._minis.get(i["id"])
        if i["id"] not in self._minis:
            self._minis[i["id"]] = icone_da_miniatura(i["arquivos"][0][0], i["id"])
        return self._minis[i["id"]]

    def _id_da_linha(self, linha):
        it = self.tabela.item(linha, 0)
        return it.data(QtCore.Qt.UserRole) if it else None

    def _item(self, vid):
        for i in (self.aval or {}).get("itens", []):
            if i["id"] == vid:
                return i
        return None

    def _duplo(self, linha, col):
        i = self._item(self._id_da_linha(linha))
        if not i:
            return
        if i.get("pagina"):
            abrir_no_sistema(i["pagina"])
        elif i["arquivos"]:
            mostrar_na_pasta(i["arquivos"][0][0])
        else:
            abrir_no_sistema(core.url_do_video(i["id"]))

    def _menu(self, pos):
        linhas = sorted({ix.row() for ix in self.tabela.selectedIndexes()})
        if not linhas:
            return
        ids = [self._id_da_linha(r) for r in linhas]
        um = self._item(ids[0]) if len(ids) == 1 else None
        fora = self.filtro.currentData() == "fora"
        m = QtWidgets.QMenu(self)
        m.addAction(_t("Baixar ({ids})", ids=len(ids)) if len(ids) > 1 else _t("Baixar"),
                    lambda: self._baixar_ids(ids))
        if um:
            m.addAction(_t("Abrir no navegador"), lambda: abrir_no_sistema(core.url_do_video(um["id"])))
            if um.get("pagina"):
                m.addAction(_t("Abrir página"), lambda: abrir_no_sistema(um["pagina"]))
            if um["arquivos"]:
                m.addAction(_t("Mostrar na pasta"), lambda: mostrar_na_pasta(um["arquivos"][0][0]))
        com_arquivo = [self._item(i) for i in ids if self._item(i) and self._item(i)["arquivos"]]
        if com_arquivo:
            m.addAction(_t("Gerar página ({com_arquivo})", com_arquivo=len(com_arquivo)) if len(com_arquivo) > 1
                        else _t("Gerar página"), lambda: self._gerar_paginas(com_arquivo))
        m.addAction(_t("Copiar o link") + ("s" if len(ids) > 1 else ""),
                    lambda: QtWidgets.QApplication.clipboard().setText("\n".join(core.url_do_video(i) for i in ids)))
        m.addSeparator()
        if fora:
            m.addAction(_t("Pôr de volta"), lambda: self._manual(ids, None))
        elif self.aval and self.aval["termo"]:
            m.addAction(_t("Tirar da pesquisa"), lambda: self._manual(ids, False))
        m.addAction(_t("Marcar como salvo"), lambda: self._marcar(ids, True))
        m.addAction(_t("Desmarcar"), lambda: self._marcar(ids, None))
        m.exec(self.tabela.viewport().mapToGlobal(pos))

    def _gerar_paginas(self, itens):
        pedidos = []
        for i in itens:
            arq = core.arquivo_preferido(i["arquivos"])
            if arq:
                como = next((cm for c, tp, cm in i["arquivos"] if c == arq), None)
                pedidos.append((i["id"], arq, como))
        if not pedidos:
            QtWidgets.QMessageBox.information(self, "EternalTube", _t("Os arquivos desses vídeos não foram encontrados."))
            return
        self.janela.baixar.adicionar_paginas(pedidos)
        self.janela.abas.setCurrentWidget(self.janela.baixar)

    def _paginas_dos_salvos(self):
        if not self.aval:
            return
        itens = [i for i in self.aval["itens"] if i["arquivos"] and not i.get("pagina")]
        if not itens:
            QtWidgets.QMessageBox.information(self, "EternalTube", _t("Todos os vídeos salvos desta pesquisa já têm página.\n"
                                              "(Para um print novo, clique com o botão direito no vídeo.)"))
            return
        if QtWidgets.QMessageBox.question(
                self, "EternalTube", _t("Gerar a página (print do YouTube, HTML + TIFF) de {num} "
                                        "vídeo(s) que você já tem?\n\nOs vídeos não são baixados "
                                        "de novo: o EternalTube lê os dados no YouTube e grava a "
                                        "página, o .info.json, a miniatura e a lista SHA-256 ao "
                                        "lado de cada arquivo.", num=core.num(len(itens)))
        ) != QtWidgets.QMessageBox.Yes:
            return
        self._gerar_paginas(itens)

    def _manual(self, ids, incluir):
        for i in ids:
            core.incluir_manual(self.banco, self.colecao_id, i, incluir)
        self.reavaliar()

    def _marcar(self, ids, valor):
        for i in ids:
            core.marcar_baixado(self.banco, i, valor)
        self.reavaliar()

    def _baixar_ids(self, ids):
        self.janela.baixar.adicionar([core.url_do_video(i) for i in ids], perguntar=True)
        self.janela.abas.setCurrentWidget(self.janela.baixar)

    def _baixar_faltam(self):
        if not self.aval:
            return
        ids = [i["id"] for i in self.aval["itens"] if i["situacao"] == "falta"]
        if not ids:
            return
        dur = sum(i["duracao"] or 0 for i in self.aval["itens"] if i["situacao"] == "falta")
        if QtWidgets.QMessageBox.question(
                self, "EternalTube", _t("Baixar {num} vídeo{v} ({dur}) na maior qualidade para\n"
                                        "{get}?", num=core.num(len(ids)), v='s' if len(ids) > 1 else '', dur=core.duracao_longa(dur), get=self.cfg.get('pasta'))) != QtWidgets.QMessageBox.Yes:
            return
        self.janela.baixar.adicionar([core.url_do_video(i) for i in ids])
        self.janela.abas.setCurrentWidget(self.janela.baixar)


# ════════════════════════════════════════════════════════════════════════════
class AbaSobre(QtWidgets.QTextBrowser):
    def __init__(self):
        super().__init__()
        self.setOpenExternalLinks(True)
        self.setStyleSheet("QTextBrowser { border: 0; padding: 18px; font-size: 10.5pt; }")
        ui_sobre(self, _t("\n<h2>EternalTube {VERSAO}</h2>\n<p>Da família <b>EternalTools</b>. "
                          "Baixa vídeos do YouTube (e, desde a 1.3, de outros sites) na maior "
                          "qualidade que o site entrega,\n<b>sem recodificar</b>, e guarda junto "
                          "tudo o que um arquivista precisa para saber de onde o vídeo veio.</p>\n"
                          "<h3>O que fica salvo de cada vídeo</h3>\n<ul>\n<li><b>O vídeo</b> — o "
                          "melhor vídeo e o melhor áudio originais, juntados num MKV sem "
                          "recodificar (cópia bit a bit dos\nfluxos; o MKV aceita qualquer codec: "
                          "AV1, VP9, H.264, Opus, AAC, E-AC-3). Capítulos, legendas do canal, "
                          "miniatura\ne o .info.json vão também dentro do MKV.</li>\n<li><b>A "
                          "página de arquivo</b> (.html e .tiff) — a página do player "
                          "reconstruída com o título original, a descrição,\no canal com a foto, "
                          "as contagens do dia e a ficha de preservação. O TIFF é sem perda "
                          "(LZW), com 1920 px de largura.</li>\n<li><b>.info.json</b> — todos os "
                          "metadados que o YouTube entregou, como vieram.</li>\n<li><b>A "
                          "miniatura original</b> no formato em que o YouTube a guarda.</li>\n"
                          "<li><b>.sha256</b> — a lista SHA-256 de todos os arquivos (confere "
                          "com <code>sha256sum -c</code>).</li>\n<li>Na pasta do canal, "
                          "<b>_canal</b> com a foto do canal e os dados dele no dia.</li>\n</ul>\n"
                          "<h3>Página de um vídeo que você já tem</h3>\n<p>Para vídeos baixados "
                          "antes (pelo Stacher7, pelo yt-dlp ou pelo próprio EternalTube), o "
                          "EternalTube faz o\n<b>print da página do YouTube</b> sem baixar o "
                          "vídeo de novo: lê agora o .info.json e a miniatura e grava, ao lado "
                          "do\narquivo, a página em HTML e TIFF com a <b>data do print</b> e a "
                          "data do arquivo, a ficha técnica tirada do próprio\narquivo, o melhor "
                          "formato que o YouTube oferece hoje e a lista SHA-256. Prints novos "
                          "não apagam os antigos (ganham\n“- print AAAA-MM-DD” no nome). Na aba "
                          "Canais: “Páginas” ou botão direito ▸ “Gerar página”; na aba Baixar:\n"
                          "“+ Página…”.</p>\n<h3>Ambário (1.2)</h3>\n<p>Com “→ Ambário” ligado "
                          "(aba Baixar), cada vídeo que você baixar vai sozinho para o acervo do "
                          "<b>Ambário</b>.\nOs que já estão nas pastas (os do Stacher7 e do "
                          "yt-dlp inclusive) só vão quando você pede: botão “→ Ambário” ou botão "
                          "direito de um vídeo ▸ “→ Ambário”. Vai junto o que\no EternalTube sabe "
                          "do vídeo: título original, canal, data de envio, descrição, capítulos "
                          "(que viram marcadores de\ntempo no Ambário), a miniatura (vira a "
                          "capa), as legendas e a página de arquivo (HTML + TIFF). O vídeo entra "
                          "no Ambário\nmovendo o arquivo (e a página) para a pasta do acervo — "
                          "nada fica duplicado — e o EternalTube continua achando o\nvídeo lá (a "
                          "pasta <code>videos</code> do Ambário entra na busca). Com o Ambário "
                          "fechado, a ficha\nespera em "
                          "<code>%USERPROFILE%\\.ambario\\entrada</code> e entra quando ele "
                          "abrir.</p>\n<h3>Outros sites, legendas e VPN (1.3)</h3>\n<p>Cole o link "
                          "de qualquer site que o yt-dlp reconhece (BBC iPlayer, Vimeo, "
                          "Dailymotion, Bandcamp, Internet Archive…):\no vídeo vem do mesmo "
                          "jeito, sem recodificar, numa pasta com o nome da série, do canal ou "
                          "do site (bbc.co.uk), com a\npágina de arquivo, o .info.json e a lista "
                          "SHA-256. <b>Legendas</b>: “Legendas” traz todas as que o canal/site\n"
                          "publicou; “+ auto” traz também a automática do YouTube no idioma do "
                          "vídeo. Elas ficam embutidas no MKV e também\nao lado, como vieram (a "
                          "TTML da BBC entra no MKV convertida para SRT; o original fica ao "
                          "lado).\n<b>Conexão…</b>: para vídeos liberados só em outro país. Uma "
                          "VPN que é extensão do navegador não vale para o yt-dlp;\nligue a VPN "
                          "no aplicativo dela ou ponha o proxy (SOCKS5/HTTP) da VPN, e confira "
                          "com “Conferir”.</p>\n<h3>Canais</h3>\n<p>Escreva o canal e, se quiser, "
                          "uma pesquisa (por exemplo, o nome de uma banda). O EternalTube lê a "
                          "lista inteira do\ncanal, procura nas suas pastas o que você já tem e "
                          "mostra a porcentagem salva, o que falta, os mais antigos com a data\n"
                          "de envio e os vídeos que saíram do canal desde a última vez. Com uma "
                          "pesquisa, uma prévia aparece em segundos (pela\nbusca do YouTube) "
                          "enquanto a lista inteira é lida; depois, “Atualizar” pega só os "
                          "vídeos novos em\npoucos segundos (a lista inteira de novo descobre "
                          "também os que saíram). Reconhece vídeos baixados por outros programas\n"
                          "(Stacher7, yt-dlp): pelo [ID] no nome, pelo .info.json, pelo endereço "
                          "gravado no arquivo ou pelo título + duração.</p>\n<h3>Componentes</h3>\n"
                          "<p><a href=\"https://github.com/yt-dlp/yt-dlp\">yt-dlp</a> (Unlicense) "
                          "· <a href=\"https://ffmpeg.org\">FFmpeg</a> (LGPL/GPL) ·\n<a "
                          "href=\"https://deno.com\">Deno</a> (MIT), o JavaScript que o yt-dlp usa "
                          "para o YouTube ·\nQt / PySide6 (LGPL) · Pillow (MIT-CMU). O yt-dlp "
                          "precisa ser atualizado de vez em quando (o YouTube muda): use\n"
                          "“Atualizar yt-dlp” na barra de baixo.</p>\n<p "
                          "style=\"color:#8a8f98\">Guarde só o que você tem direito de guardar. A "
                          "página de arquivo é uma reconstrução para\npreservação, marcada como "
                          "cópia; não usa a marca do YouTube.</p>\n<p "
                          "style=\"color:#8a8f98\">Licença MIT · Miguel Lins "
                          "(arquivodosolitario)</p>\n", VERSAO=core.VERSAO))


# ════════════════════════════════════════════════════════════════════════════
class Janela(QtWidgets.QMainWindow):
    motor_pronto = QtCore.Signal(object)

    def __init__(self, cfg=None, banco=None):
        super().__init__()
        self.cfg = cfg if cfg is not None else core.Config()
        self.banco = banco if banco is not None else core.Banco()
        self.motor = core.Motor(self.cfg)
        self.setWindowTitle(f"EternalTube {core.VERSAO}")
        self.setWindowIcon(arte.icone())
        self.resize(1260, 860)
        central = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(central)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(Cabecalho())
        self.abas = QtWidgets.QTabWidget()
        self.baixar = AbaBaixar(self)
        self.canais = AbaCanais(self)
        self.abas.addTab(self.baixar, _t("Baixar"))
        self.abas.addTab(self.canais, _t("Canais"))
        self.abas.addTab(AbaSobre(), _t("Sobre"))
        lay.addWidget(self.abas, 1)
        self.setCentralWidget(central)
        self.baixar.concluido.connect(self._video_salvo)
        self.baixar.pedir_canal.connect(self._abrir_canal)

        sb = self.statusBar()
        sb.setStyleSheet("QStatusBar { border-top: 1px solid #262a33; } QStatusBar QLabel { color: #8a8f98; }")
        self.l_motor = QtWidgets.QLabel(_t("Procurando…"))
        sb.addWidget(self.l_motor, 1)
        self.b_atualizar = ui_curto(QtWidgets.QPushButton(""), _t("Atualizar yt-dlp"), _t("Atualizar o yt-dlp"))
        self.b_atualizar.clicked.connect(self.atualizar_ytdlp)
        self.b_instalar = ui_curto(QtWidgets.QPushButton(""), _t("Instalar yt-dlp"), _t("Instalar o yt-dlp"))
        self.b_instalar.clicked.connect(self.instalar_ytdlp)
        self.b_deno = ui_curto(QtWidgets.QPushButton(""), _t("Instalar Deno"), _t("Instalar o Deno"))
        self.b_deno.setToolTip(ui_dica((_t("Instalar o Deno")) + "\n" + (_t("O JavaScript que o yt-dlp usa para resolver os desafios do YouTube (sem ele, faltam formatos)"))))
        self.b_deno.clicked.connect(self.instalar_deno)
        for b in (self.b_instalar, self.b_deno, self.b_atualizar):
            b.hide()
            sb.addPermanentWidget(b)
        self.l_ambario = QtWidgets.QLabel("")
        self.l_ambario.setToolTip(ui_dica(_t("Vídeos mandados para o Ambário (caixa de entrada: %USERPROFILE%\\.ambario\\entrada)")))
        sb.addPermanentWidget(self.l_ambario)
        self.cb_idioma = seletor_de_idioma(self)
        sb.addPermanentWidget(self.cb_idioma)
        self.motor_pronto.connect(self._mostrar_motor)
        self.conferir_motor()
        self._tarefa_ambario = None
        self._fila_ambario = []
        # (1.2) os vídeos que já estão nas pastas NÃO vão sozinhos para o Ambário: só pelo botão
        # "Mandar os salvos para o Ambário" ou pelo botão direito de um vídeo

    # ── motor ───────────────────────────────────────────────────────────────
    def conferir_motor(self):
        self.motor.esquecer()
        threading.Thread(target=lambda: self.motor_pronto.emit(self.motor.descricao()), daemon=True).start()

    def _mostrar_motor(self, d):
        partes, curtos = [], []
        if d["ytdlp"]:
            origem = {"modulo": _t("do Python"), "proprio": _t("do EternalTube"), "path": _t("do sistema"),
                      "escolhido": "escolhido", "teste": _t("de teste")}.get(d["origem"], "")
            partes.append(f"yt-dlp {d['versao'] or '?'} ({origem})")
        else:
            partes.append(_t("<span style='color:#ff5c5c'>yt-dlp não encontrado</span>"))
        if d["js"]:
            partes.append(f"JavaScript: {d['js'][0][0]}")
        else:
            partes.append(_t("<span style='color:#ffd43b'>sem JavaScript (Deno) — podem faltar formatos</span>"))
        partes.append(f"FFmpeg: {'ok' if d['ffmpeg'] else _t('<span style=color:#ff5c5c>não encontrado</span>')}")
        for nome, tem, cor in (("yt-dlp", d["ytdlp"], "#ff5c5c"), ("JS", d["js"], "#ffd43b"), ("FFmpeg", d["ffmpeg"], "#ff5c5c")):
            curtos.append(f"✔ {nome}" if tem else f"<span style='color:{cor}'>✖ {nome}</span>")
        ui_curto(self.l_motor, " · ".join(curtos), "<br>".join(partes))
        self.b_instalar.setVisible(not d["ytdlp"] and core.WINDOWS)
        self.b_atualizar.setVisible(bool(d["ytdlp"]) and self.motor.comando_de_atualizar() is not None)
        self.b_deno.setVisible(not d["js"] and core.WINDOWS)
        if d["ytdlp"] and not d["ffmpeg"]:
            self.baixar.log(_t("⚠ O FFmpeg não foi encontrado: sem ele o vídeo e o áudio não podem ser juntados. "
                            "No Windows: winget install Gyan.FFmpeg (ou ponha o ffmpeg.exe em %USERPROFILE%\\.eternaltube\\bin)."))

    def avisar_motor(self, texto):
        self.statusBar().showMessage(texto, 15000)

    def atualizar_ytdlp(self):
        cmd = self.motor.comando_de_atualizar()
        if not cmd:
            return
        if self.baixar.ativos():
            QtWidgets.QMessageBox.information(self, "EternalTube", _t("Espere os downloads em andamento terminarem."))
            return
        self.b_atualizar.setEnabled(False)
        self.baixar.log(_t("Atualizando o yt-dlp: ") + " ".join(cmd))
        self.abas.setCurrentWidget(self.baixar)
        proc = QtCore.QProcess(self)
        proc.setProcessChannelMode(QtCore.QProcess.MergedChannels)
        proc.readyReadStandardOutput.connect(
            lambda: [self.baixar.log(l) for l in bytes(proc.readAllStandardOutput()).decode("utf-8", "replace").splitlines() if l.strip()])

        def fim(code, status):
            self.b_atualizar.setEnabled(True)
            self.baixar.log(_t("✔ yt-dlp atualizado.") if code == 0 else _t("A atualização terminou com código "
                                                                        "{code}.", code=code))
            self.conferir_motor()
        proc.finished.connect(fim)
        proc.start(cmd[0], cmd[1:])
        self._proc_atualizar = proc

    def _instalar(self, funcao, nome):
        self.baixar.log(_t("Instalando o {nome}…", nome=nome))

        def tarefa(emitir, parar):
            return funcao(lambda t: emitir("etapa", t))
        t = Tarefa(tarefa, self)
        t.evento.connect(lambda tipo, d: self.baixar.log(d))
        t.pronto.connect(lambda p: (self.baixar.log(_t("✔ {nome} instalado em {p}", nome=nome, p=p)), self.conferir_motor()))
        t.falhou.connect(lambda m: QtWidgets.QMessageBox.warning(self, "EternalTube", m))
        t.start()
        self._tarefa_instalar = t

    def instalar_ytdlp(self):
        if QtWidgets.QMessageBox.question(
                self, "EternalTube", _t("Baixar o yt-dlp.exe oficial (github.com/yt-dlp, ~18 MB) para a pasta do "
                "EternalTube? O arquivo é conferido pelo SHA-256 publicado.")) == QtWidgets.QMessageBox.Yes:
            self._instalar(core.instalar_ytdlp_exe, "yt-dlp")

    def instalar_deno(self):
        if QtWidgets.QMessageBox.question(
                self, "EternalTube", _t("Baixar o Deno oficial (github.com/denoland, ~45 MB) para a pasta do EternalTube?\n"
                "É o JavaScript que o yt-dlp usa para resolver os desafios do YouTube. O arquivo é conferido pelo "
                "SHA-256 publicado.")) == QtWidgets.QMessageBox.Yes:
            self._instalar(core.instalar_deno, "Deno")

    # ── Ambário (1.2) ───────────────────────────────────────────────────────
    def mandar_ao_ambario(self, arquivo, vid=None, pacote=None, forcar=False, titulo=""):
        """Um vídeo que acabou de ficar pronto (ou pedido pelo menu) vai para o Ambário, sem travar a janela."""
        banco = self.banco

        def tarefa(emitir, parar):
            ficha = core.mandar_ao_ambario(banco, arquivo, vid, pacote, forcar=forcar)
            return {"ficha": ficha, "avisado": core.avisar_ambario() if ficha else False}

        def pronto(r):
            nome = titulo or os.path.basename(arquivo)
            if r["ficha"]:
                self.baixar.log(f"→ Ambário: {nome}" + (_t(" (o Ambário está aberto: já entra)") if r["avisado"]
                                                        else _t(" (entra quando o Ambário abrir)")))
                self.l_ambario.setText("Ambário: ✔ " + (_t("recebido agora") if r["avisado"] else _t("na caixa de entrada")))
        t = Tarefa(tarefa, self)
        t.pronto.connect(pronto)
        t.falhou.connect(lambda m: self.baixar.log(_t("⚠ Não deu para mandar para o Ambário: {m}", m=m)))
        self._fila_ambario.append(t)
        t.finished.connect(lambda t=t: self._fila_ambario.remove(t) if t in self._fila_ambario else None)
        t.start()

    def mandar_salvos_ao_ambario(self, forcar=False, silencioso=False):
        """Procura nas pastas (rápido: só abre o que é novo) e manda o que ainda não foi para o Ambário."""
        if self._tarefa_ambario is not None and self._tarefa_ambario.isRunning():
            if not silencioso:
                self.statusBar().showMessage(_t("O EternalTube já está mandando os vídeos para o Ambário…"), 6000)
            return
        motor, banco, cfg = self.motor, self.banco, self.cfg

        def tarefa(emitir, parar):
            emitir("etapa", _t("Ambário: procurando os vídeos nas pastas…"))
            core.varrer_pastas(banco, motor, core.pastas_de_busca(cfg), parar=parar)
            return core.mandar_salvos(banco, ao_progresso=lambda d: emitir("progresso", d), parar=parar, forcar=forcar)

        def evento(tipo, d):
            if tipo == "etapa":
                self.l_ambario.setText(d)
            elif tipo == "progresso" and d.get("total"):
                self.l_ambario.setText(f"Ambário {core.num(d['feitos'])}/{core.num(d['total'])}")

        def pronto(r):
            self._tarefa_ambario = None
            if r["mandados"]:
                txt = (_t("Ambário: {num} vídeo(s) mandado(s)", num=core.num(r['mandados']))
                       + (_t(" — o Ambário está aberto e já está recebendo") if r["avisado"] else _t(" — entram quando o Ambário abrir")))
                self.baixar.log("→ " + txt)
                self.statusBar().showMessage(txt, 12000)
                self.l_ambario.setText(f"Ambário: ✔ +{core.num(r['mandados'])}")
            else:
                self.l_ambario.setText(f"Ambário: ✔ {core.num(r['total'])}")
                if not silencioso:
                    self.statusBar().showMessage(_t("Ambário: os {num} vídeos das pastas já "
                                                    "estavam lá.", num=core.num(r['total'])), 8000)
            for c, e in r["erros"][:5]:
                self.baixar.log(f"⚠ Ambário: {os.path.basename(c)}: {e}")

        def falhou(m):
            self._tarefa_ambario = None
            self.l_ambario.setText("Ambário: ⚠ " + m.splitlines()[-1][:80] if m.strip() else _t("Ambário: ⚠ erro"))
            if not silencioso:
                QtWidgets.QMessageBox.warning(self, "EternalTube", _t("Não deu para mandar os vídeos para o Ambário:\n\n") + m)
        t = Tarefa(tarefa, self)
        t.evento.connect(evento)
        t.pronto.connect(pronto)
        t.falhou.connect(falhou)
        self._tarefa_ambario = t
        t.start()

    # ── ligações entre abas ─────────────────────────────────────────────────
    def _video_salvo(self, vid):
        if self.canais.aval and any(i["id"] == vid for i in self.canais.aval["itens"]):
            self.canais.reavaliar()

    def _abrir_canal(self, url):
        self.canais.canal.setText(url)
        self.canais.termo.clear()
        self.abas.setCurrentWidget(self.canais)
        self.canais.analisar(False)

    def closeEvent(self, ev):
        if self.baixar.ativos() or self.canais.ocupado():
            r = QtWidgets.QMessageBox.question(self, "EternalTube", _t("Há downloads ou leituras em andamento. Parar e sair?"))
            if r != QtWidgets.QMessageBox.Yes:
                ev.ignore()
                return
            self.canais.parar()
            self.baixar.parar_tudo()
            if self.canais.tarefa is not None:
                self.canais.tarefa.wait(15000)
        if self._tarefa_ambario is not None and self._tarefa_ambario.isRunning():
            self._tarefa_ambario.parar.set()
            self._tarefa_ambario.wait(10000)
        for t in list(self._fila_ambario):
            t.wait(5000)
        if self.baixar.fotografo is not None:
            self.baixar.fotografo.encerrar()     # o navegador interno sai antes do programa
        ev.accept()


# ════════════════════════════════════════════════════════════════════════════
def aplicar_tema(app):
    import tempfile
    app.setStyle("Fusion")
    pal = QtGui.QPalette()
    pal.setColor(QtGui.QPalette.Window, arte.FUNDO)
    pal.setColor(QtGui.QPalette.WindowText, arte.TEXTO)
    pal.setColor(QtGui.QPalette.Base, arte.PAINEL)
    pal.setColor(QtGui.QPalette.AlternateBase, QtGui.QColor("#1a1d23"))
    pal.setColor(QtGui.QPalette.Text, arte.TEXTO)
    pal.setColor(QtGui.QPalette.Button, QtGui.QColor("#262a33"))
    pal.setColor(QtGui.QPalette.ButtonText, arte.TEXTO)
    pal.setColor(QtGui.QPalette.Highlight, QtGui.QColor("#2f6fb0"))
    pal.setColor(QtGui.QPalette.HighlightedText, QtGui.QColor("#ffffff"))
    pal.setColor(QtGui.QPalette.ToolTipBase, arte.PAINEL)
    pal.setColor(QtGui.QPalette.ToolTipText, arte.TEXTO)
    app.setPalette(pal)
    if os.name == "nt":
        app.setFont(QtGui.QFont("Segoe UI", 10))
    pasta = os.path.join(tempfile.gettempdir(), "eternaltube_estilo")
    os.makedirs(pasta, exist_ok=True)
    app.setStyleSheet(ESTILO.replace("@MARCA@", arte.marca_de_selecao(pasta)))


def autoteste(arquivo_saida=None):
    """Teste do programa (também do .exe): página e TIFF de um vídeo de mentira, banco,
    reconhecimento por título e o que o computador tem (yt-dlp, JavaScript, FFmpeg)."""
    import tempfile
    import shutil
    linhas, ok = [], True
    tmp = tempfile.mkdtemp(prefix="eternaltube_autoteste_")
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    try:
        import EternalTube_render as render
        img = QtGui.QImage(1280, 720, QtGui.QImage.Format_RGB32)
        img.fill(QtGui.QColor("#305070"))
        p = QtGui.QPainter(img)
        p.fillRect(400, 250, 480, 220, QtGui.QColor("#ff9f43"))
        p.end()
        vid = "AutoTeste01"
        mini = os.path.join(tmp, f"Teste [{vid}].jpg")
        img.save(mini, "JPG", 95)
        arquivo = os.path.join(tmp, f"Teste [{vid}].mkv")
        with open(arquivo, "wb") as f:
            f.write(b"\x1a\x45\xdf\xa3teste")
        av = QtGui.QImage(200, 200, QtGui.QImage.Format_RGB32)
        av.fill(QtGui.QColor("#ff5c5c"))
        buf = QtCore.QBuffer()
        buf.open(QtCore.QIODevice.WriteOnly)
        av.save(buf, "PNG")
        info = {"id": vid, "title": "Autoteste do EternalTube — Ação 13/10/85", "channel": "Canal de Teste",
                "channel_id": "UC" + "x" * 22, "upload_date": "20160215", "timestamp": 1455514686,
                "duration": 125, "view_count": 46001, "like_count": 1248, "description": "0:00 Início\nhttps://example.org",
                "webpage_url": f"https://www.youtube.com/watch?v={vid}"}
        h = pagina.montar_html(info, arquivo=arquivo, avatar=(bytes(buf.data()), "image/png"), miniatura=mini,
                               sha256=core.sha256_de(arquivo))
        html_p = pagina.escrever_html(os.path.join(tmp, f"Teste [{vid}].html"), h)
        tiff = os.path.join(tmp, f"Teste [{vid}].tiff")
        erro = render.fotografar_e_esperar(html_p, tiff, descricao=pagina.resumo_para_tiff(info, core.agora_iso(), "x"),
                                           documento=info["webpage_url"], software="EternalTube autoteste")
        if erro or not os.path.exists(tiff):
            ok = False
            linhas.append(_t("TIFF: FALHOU ({erro})", erro=erro))
        else:
            from PIL import Image
            with Image.open(tiff) as im:
                linhas.append(f"TIFF: ok ({im.size[0]}×{im.size[1]}, {im.info.get('compression')})")
                if im.size[0] < 1200 or im.size[1] < 600:
                    ok = False
                    linhas.append(_t("TIFF: tamanho estranho"))
        banco = core.Banco(os.path.join(tmp, "teste.db"))
        core.guardar_detalhes(banco, info)
        banco.x("UPDATE videos SET chave=? WHERE id=?", (core.chave_titulo(info["title"]), vid))
        stacher = os.path.join(tmp, "Autoteste do EternalTube — Ação 13⧸10⧸85.mkv")
        shutil.copyfile(arquivo, stacher)
        os.remove(arquivo)
        cfg = core.Config(os.path.join(tmp, "config.json"))
        motor = core.Motor(cfg)
        core.varrer_pastas(banco, motor, [tmp])
        sit = core.situacao_dos_videos(banco, [vid])[vid]
        linhas.append(_t("Reconhecer pelo título: {situacao}", situacao=sit['situacao']))
        if not sit["arquivos"]:
            ok = False
        banco.fechar()
        d = motor.descricao()
        linhas.append(f"yt-dlp: {d['ytdlp'] or _t('não encontrado')} {d['versao']}")
        linhas.append(f"JavaScript: {d['js'] or _t('nenhum')}")
        linhas.append(f"FFmpeg: {d['ffmpeg'] or _t('não encontrado')}")
    except Exception:
        ok = False
        linhas.append(traceback.format_exc())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    linhas.insert(0, "AUTOTESTE OK" if ok else "AUTOTESTE FALHOU")
    texto = "\n".join(linhas)
    if arquivo_saida:
        with open(arquivo_saida, "w", encoding="utf-8") as f:
            f.write(texto + "\n")
    print(texto)
    return 0 if ok else 1



def tela_cheia_eternaltools(janela, atalho=True):
    r"""Abre a janela em tela cheia, como todos os apps EternalTools: sem a barra de título e por cima da barra de
    tarefas do Windows. F11 alterna entre tela cheia e janela maximizada; Alt+F4 fecha.
    Para voltar a abrir em janela: %USERPROFILE%\.eternaltools\tela.json com {"tela_cheia": false}."""
    import json as _json
    from pathlib import Path as _Path
    from PySide6.QtCore import Qt as _Qt
    from PySide6.QtGui import QKeySequence as _Seq, QShortcut as _Atalho
    try:
        cfg = _json.loads((_Path.home() / ".eternaltools" / "tela.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cfg = {}
    if atalho:
        def alternar():
            if janela.isFullScreen():
                janela.showMaximized()
            else:
                janela.showFullScreen()
        a = _Atalho(_Seq("F11"), janela)
        a.setContext(_Qt.ShortcutContext.ApplicationShortcut)
        a.activated.connect(alternar)
        janela._atalho_tela_cheia = a
    if isinstance(cfg, dict) and cfg.get("tela_cheia") is False:
        janela.show()
    else:
        janela.showFullScreen()


def main():
    args = sys.argv[1:]
    if args and args[0] == "--autoteste":
        return autoteste(args[1] if len(args) > 1 else None)
    if args and args[0] == "--gerar-icone":
        app = QtWidgets.QApplication(sys.argv)
        ok = arte.salvar_icone(os.path.join(AQUI, "EternalTube.ico"), os.path.join(AQUI, "icone.png"))
        print(_t("ícone gerado") if ok else _t("não deu para gerar o ícone"))
        return 0 if ok else 1
    if args and args[0] == "--tiff" and len(args) >= 3:
        app = QtWidgets.QApplication(sys.argv)
        import EternalTube_render as render
        erro = render.fotografar_e_esperar(args[1], args[2], software=f"{core.PROGRAMA} {core.VERSAO}")
        print(erro or "ok")
        return 1 if erro else 0
    if hasattr(QtCore.Qt, "HighDpiScaleFactorRoundingPolicy"):
        QtWidgets.QApplication.setHighDpiScaleFactorRoundingPolicy(
            QtCore.Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QtWidgets.QApplication(sys.argv)
    aplicar_tema(app)
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("EternalTools.EternalTube")
        except Exception:
            pass
    j = Janela()
    if args and args[0] == "--prints":
        from tests.prints import tirar_prints  # só na pasta do código
        return tirar_prints(app, j, args[1] if len(args) > 1 else "prints")
    if args and args[0].startswith(("http://", "https://", "@")):
        if core.tipo_de_endereco(args[0]) == "canal":
            j._abrir_canal(args[0])
        else:
            j.baixar.endereco.setText(args[0])
    tela_cheia_eternaltools(j)
    rc = app.exec()
    if j.baixar.fotografo is not None:
        j.baixar.fotografo.encerrar()
    j.deleteLater()
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)
    return rc


if __name__ == "__main__":
    sys.exit(main())
