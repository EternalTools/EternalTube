# -*- coding: utf-8 -*-
"""Fotos das telas para o README e para conferir o visual (uso interno):
    python EternalTube_gui.py --prints <pasta>      (com o yt-dlp de mentira dos testes)"""
import os
import tempfile

from PySide6 import QtCore, QtWidgets

import tests as T
import EternalTube_core as core


def _esperar(app, cond, segundos=120):
    import time
    fim = time.time() + segundos
    while time.time() < fim:
        app.processEvents(QtCore.QEventLoop.AllEvents, 50)
        if cond():
            return True
        time.sleep(0.02)
    return False


def tirar_prints(app, janela, pasta):
    os.makedirs(pasta, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="et_prints_")
    T.gravar_dados(tmp)
    cfg = core.Config(os.path.join(tmp, "config.json"))
    cfg["pasta"] = os.path.join(tmp, "EternalTube")
    cfg["pastas_extras"] = [os.path.join(tmp, "SALVO")]
    banco = core.Banco(os.path.join(tmp, "b.db"))
    janela.close()
    from EternalTube_gui import Janela
    j = Janela(cfg, banco)
    j.resize(1360, 900)
    j.show()
    for nome, dur in (("Xmal Deutchland Live Bremen Schlachthof 13⧸10⧸85.mkv", 6),
                      ("X-Mal Deutschland - Mondlicht Live Munich 1984 (Best Quality).mkv", 5)):
        T.mkv(os.path.join(tmp, "SALVO", nome), dur)
    T.mkv(os.path.join(tmp, "SALVO", "Xmal Deutschland - Incubus Succubus Live Bremen 31.11.85.flac"), 4, audio_so=True)
    _esperar(app, lambda: not j.l_motor.text().startswith("Procurando"), 20)
    c = j.canais
    j.abas.setCurrentWidget(c)
    c.canal.setText("https://www.youtube.com/@CanalTeste1963")
    c.termo.setText("Xmal Deutschland")
    c.analisar(False)
    _esperar(app, lambda: not c.ocupado() and c.aval is not None)
    _esperar(app, lambda: False, 0.5)
    j.grab().save(os.path.join(pasta, "canais.png"))
    b = j.baixar
    b.adicionar([core.url_do_video(T.vid(n)) for n in (7, 6, 1)])
    j.abas.setCurrentWidget(b)
    _esperar(app, lambda: any(i.estado == "pronto" for i in b.fila))
    _esperar(app, lambda: False, 0.3)
    j.grab().save(os.path.join(pasta, "baixar.png"))
    _esperar(app, lambda: all(i.estado in ("pronto", "erro") for i in b.fila))
    it = b.fila[0]
    if it.pacote and it.pacote.get("tiff") and os.path.exists(it.pacote["tiff"]):
        from PIL import Image
        with Image.open(it.pacote["tiff"]) as im:
            im.convert("RGB").save(os.path.join(pasta, "pagina.png"))
    j.abas.setCurrentWidget(c)
    _esperar(app, lambda: False, 0.5)
    j.grab().save(os.path.join(pasta, "canais_depois.png"))
    j.close()
    banco.fechar()
    print("prints em", pasta)
    return 0
