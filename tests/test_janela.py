# -*- coding: utf-8 -*-
import os
import shutil
import tempfile
import time
import unittest

import tests as T
import EternalTube_core as core

from PySide6 import QtCore, QtWidgets

APP = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def esperar(condicao, segundos=90):
    fim = time.time() + segundos
    while time.time() < fim:
        APP.processEvents(QtCore.QEventLoop.AllEvents, 50)
        if condicao():
            return True
        time.sleep(0.02)
    return False


class TestJanela(unittest.TestCase):
    def setUp(self):
        import EternalTube_gui as gui
        self.gui = gui
        self.tmp = tempfile.mkdtemp(prefix="et_janela_")
        T.gravar_dados(self.tmp)
        self.cfg = core.Config(os.path.join(self.tmp, "config.json"))
        self.cfg["pasta"] = os.path.join(self.tmp, "EternalTube")
        self.cfg["pastas_extras"] = [os.path.join(self.tmp, "SALVO")]
        self.banco = core.Banco(os.path.join(self.tmp, "b.db"))
        gui.aplicar_tema(APP)
        self.j = gui.Janela(self.cfg, self.banco)
        self.j.show()
        esperar(lambda: not self.j.l_motor.text().startswith("Procurando"), 20)

    def tearDown(self):
        self.j.close()
        self.j.deleteLater()
        APP.processEvents()
        self.banco.fechar()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_motor_na_barra(self):
        self.assertIn("2026.12.06", self.j.l_motor.toolTip())

    def test_ao_abrir_nao_manda_os_salvos_sozinho(self):
        """Os vídeos que já estão nas pastas só vão para o Ambário quando o usuário pede."""
        import glob
        entrada = str(core.ENTRADA_AMBARIO)
        shutil.rmtree(entrada, ignore_errors=True)
        T.mkv(os.path.join(self.tmp, "SALVO", "Tubarão - Feitiço clip (1984).mkv"), 3)
        j2 = self.gui.Janela(self.cfg, self.banco)
        j2.show()
        esperar(lambda: False, 5)
        self.assertEqual(glob.glob(os.path.join(entrada, "*.json")), [])
        # marcar a caixa também não manda os salvos
        j2.baixar.c_ambario.setChecked(False)
        j2.baixar.c_ambario.setChecked(True)
        esperar(lambda: False, 3)
        self.assertEqual(glob.glob(os.path.join(entrada, "*.json")), [])
        j2.close()
        j2.deleteLater()

    def test_ambario_manda_os_salvos_e_o_baixado(self):
        """(1.2) Pelo botão, os vídeos das pastas vão para o Ambário; o vídeo baixado vai assim que fica pronto."""
        import glob
        entrada = str(core.ENTRADA_AMBARIO)
        shutil.rmtree(entrada, ignore_errors=True)
        T.mkv(os.path.join(self.tmp, "SALVO", "Xmal Deutchland Live Bremen Schlachthof 13⧸10⧸85.mkv"), 6)
        self.j.mandar_salvos_ao_ambario(silencioso=True)
        self.assertTrue(esperar(lambda: "✔" in self.j.l_ambario.text(), 60), self.j.l_ambario.text())
        self.assertEqual(len(glob.glob(os.path.join(entrada, "*.json"))), 1)
        b = self.j.baixar
        self.assertTrue(b.c_ambario.isChecked())
        b.endereco.setText(f"https://www.youtube.com/watch?v={T.vid(6)}")
        b.baixar_do_campo()
        it = b.fila[0]
        self.assertTrue(esperar(lambda: it.estado in ("pronto", "erro"), 120), it.estado)
        self.assertEqual(it.estado, "pronto", it.erro)
        self.assertTrue(esperar(lambda: len(glob.glob(os.path.join(entrada, "*.json"))) == 2, 30))
        self.assertIn("→ Ambário", b.registro.toPlainText())
        # desligado: o próximo não vai
        b.c_ambario.setChecked(False)
        self.assertFalse(self.cfg["ambario"])
        shutil.rmtree(entrada, ignore_errors=True)

    def test_baixar_com_pagina_e_tiff(self):
        b = self.j.baixar
        b.endereco.setText(f"https://www.youtube.com/watch?v={T.vid(5)}")
        b.baixar_do_campo()
        self.assertEqual(len(b.fila), 1)
        it = b.fila[0]
        self.assertTrue(esperar(lambda: it.estado in ("pronto", "erro"), 120), it.estado)
        self.assertEqual(it.estado, "pronto", it.erro)
        self.assertTrue(os.path.exists(it.pacote["html"]))
        self.assertTrue(os.path.exists(it.pacote["tiff"]), "TIFF não foi gerado")
        from PIL import Image
        with Image.open(it.pacote["tiff"]) as im:
            self.assertEqual(im.size[0], 1920)
            self.assertEqual(im.info.get("compression"), "tiff_lzw")
            self.assertIn("Teste05xxxx", im.tag_v2.get(270))
        lista = os.path.splitext(it.arquivo)[0] + ".sha256"
        nomes = [n for n, s in core.conferir_lista_sha256(lista) if s == "ok"]
        self.assertTrue(any(n.endswith(".tiff") for n in nomes))
        self.assertIn("✔ Salvo", it.item.text(2))
        # pedir de novo o mesmo vídeo pergunta (responder "não")
        orig = QtWidgets.QMessageBox.question
        QtWidgets.QMessageBox.question = staticmethod(lambda *a, **k: QtWidgets.QMessageBox.No)
        try:
            b.adicionar([f"https://www.youtube.com/watch?v={T.vid(5)}"], perguntar=True)
        finally:
            QtWidgets.QMessageBox.question = orig
        self.assertEqual(len(b.fila), 1)

    def test_canal_com_pesquisa_e_baixar_o_que_falta(self):
        T.mkv(os.path.join(self.tmp, "SALVO", "Xmal Deutchland Live Bremen Schlachthof 13⧸10⧸85.mkv"), 6)
        c = self.j.canais
        c.canal.setText("https://www.youtube.com/@CanalTeste1963")
        c.termo.setText("Xmal Deutschland")
        c.analisar(False)
        self.assertTrue(esperar(lambda: not c.ocupado() and c.aval is not None, 60))
        a = c.aval
        self.assertEqual(a["total"], 5)
        self.assertEqual(a["sem_data_exata"], 0)          # datas exatas buscadas sozinhas
        self.assertEqual(c.tabela.rowCount(), 5)
        self.assertEqual(c.k_salvos.valor.text(), "1")
        self.assertIn("20%", c.anel.texto)
        self.assertEqual(c.salvas.count(), 1)
        self.assertIn("15/02/2016", c.antigos.text())
        # filtro "Faltam"
        c.filtro.setCurrentIndex([k for _, k in c.FILTROS].index("falta"))
        self.assertEqual(c.tabela.rowCount(), 4)
        c.filtro.setCurrentIndex(0)
        # baixar o que falta (confirma "sim")
        orig = QtWidgets.QMessageBox.question
        QtWidgets.QMessageBox.question = staticmethod(lambda *a, **k: QtWidgets.QMessageBox.Yes)
        self.cfg["pagina"] = False
        try:
            c._baixar_faltam()
        finally:
            QtWidgets.QMessageBox.question = orig
        b = self.j.baixar
        self.assertEqual(len(b.fila), 4)
        self.assertTrue(esperar(lambda: all(i.estado in ("pronto", "erro") for i in b.fila), 180))
        self.assertTrue(all(i.estado == "pronto" for i in b.fila), [i.erro for i in b.fila])
        self.assertTrue(esperar(lambda: c.aval["salvos"] == 5, 10))
        self.assertIn("100%", c.anel.texto)

    def test_previa_e_paginas_dos_salvos(self):
        arq = T.mkv(os.path.join(self.tmp, "SALVO", "Xmal Deutchland Live Bremen Schlachthof 13⧸10⧸85.mkv"), 6)
        c = self.j.canais
        vistas = []
        original = c.mostrar
        c.mostrar = lambda a: (vistas.append((bool(a.get("previa")), a["total"])), original(a))
        c.canal.setText("@CanalTeste1963")
        c.termo.setText("Xmal Deutschland")
        c.analisar(None)
        self.assertTrue(esperar(lambda: not c.ocupado() and c.aval is not None and not c.aval.get("previa"), 60))
        self.assertTrue(vistas[0][0], vistas)                    # primeiro a prévia pela busca…
        self.assertEqual(vistas[0][1], 5)
        self.assertFalse(vistas[-1][0])                          # …depois a conta com a lista inteira
        self.assertEqual(c.aval["sem_data_exata"], 0)
        self.assertIn("(1)", c.b_paginas.text())
        orig = QtWidgets.QMessageBox.question
        QtWidgets.QMessageBox.question = staticmethod(lambda *a, **k: QtWidgets.QMessageBox.Yes)
        try:
            c._paginas_dos_salvos()
        finally:
            QtWidgets.QMessageBox.question = orig
        b = self.j.baixar
        self.assertEqual([i.modo for i in b.fila], ["pagina"])
        it = b.fila[0]
        self.assertTrue(esperar(lambda: it.estado in ("pronto", "erro"), 120), it.estado)
        self.assertEqual(it.estado, "pronto", it.erro)
        stem = os.path.splitext(arq)[0]
        for ext in (".html", ".tiff", ".info.json", ".webp", ".sha256"):
            self.assertTrue(os.path.exists(stem + ext), ext)
        self.assertIn("Página pronta", it.item.text(2))
        self.assertTrue(esperar(lambda: c.aval["itens"] and any(i.get("pagina") for i in c.aval["itens"]), 10))
        self.assertIn("(0)", c.b_paginas.text())
        from PIL import Image
        with Image.open(stem + ".tiff") as im:
            self.assertIn("data_do_print", im.tag_v2.get(270))

    def test_atualizacao_rapida_no_botao(self):
        c = self.j.canais
        c.canal.setText("@CanalTeste1963")
        c.analisar(None)
        self.assertTrue(esperar(lambda: not c.ocupado() and c.aval is not None, 60))
        T.gravar_dados(self.tmp, novos=(9,))
        c.analisar("rapido")
        self.assertTrue(esperar(lambda: not c.ocupado(), 60))
        self.assertEqual(c.aval["total"], 9)
        self.assertEqual(c.aval["itens"][-1]["id"], T.vid(9))     # o mais novo por último

    def test_pastas_com_tarefa_rodando(self):
        c = self.j.canais
        c.canal.setText("@CanalTeste1963")
        c.analisar(None)
        self.assertTrue(esperar(lambda: not c.ocupado() and c.aval is not None, 60))
        T.mkv(os.path.join(self.tmp, "OUTRA", "Xmal Deutchland Live The Loft Club Berlin 29⧸09⧸83.mkv"), 3)
        c.analisar("inteira")                                   # deixa a aba ocupada
        self.assertTrue(c.ocupado())
        import EternalTube_gui as gui
        orig = gui.DialogoPastas
        outra = os.path.join(self.tmp, "OUTRA")

        class Falso:
            def __init__(self, *a):
                pass

            def exec(self):
                return True

            def pastas(self):
                return [outra]
        gui.DialogoPastas = Falso
        try:
            c._pastas()
        finally:
            gui.DialogoPastas = orig
        self.assertTrue(c._varrer_depois)
        self.assertTrue(esperar(lambda: not c.ocupado() and not c._varrer_depois, 60))
        self.assertTrue(esperar(lambda: not c.ocupado(), 30))
        salvo = [i for i in c.aval["itens"] if i["id"] == T.vid(6)][0]
        self.assertEqual(salvo["situacao"], "salvo")

    def test_bloqueio_do_youtube_e_cookies(self):
        b = self.j.baixar
        os.environ["ETERNALTUBE_FALSO_BOT"] = "1"
        try:
            b.adicionar([f"https://www.youtube.com/watch?v={T.vid(5)}"])
            it = b.fila[0]
            self.assertTrue(esperar(lambda: it.estado in ("pronto", "erro"), 60))
            self.assertEqual(it.estado, "erro")
            self.assertIn("Bloqueio", it.item.text(2))
            self.assertIn("Cookies do Waterfox", it.erro)
            b.cookies.setCurrentIndex(list(core.NAVEGADORES).index("firefox"))
            b._mudar_cookies(b.cookies.currentIndex())
            self.assertEqual(self.cfg["cookies"], "firefox")
            b._de_novo(it)
            self.assertTrue(esperar(lambda: it.estado in ("pronto", "erro"), 120))
            self.assertEqual(it.estado, "pronto", it.erro)
        finally:
            del os.environ["ETERNALTUBE_FALSO_BOT"]


    # (1.3) outro site na fila, legendas e Conexão…
    def test_link_de_outro_site_e_erro_de_pais(self):
        b = self.j.baixar
        b.endereco.setText("https://www.bbc.co.uk/iplayer/episode/m0035zjr/david-gilmour-whatever-it-takes")
        b.baixar_do_campo()
        self.assertEqual(len(b.fila), 1)
        it = b.fila[0]
        self.assertFalse(it.youtube)
        self.assertIsNone(it.id)
        self.assertTrue(esperar(lambda: it.estado == "erro", 60), it.estado)
        self.assertIn("Outro país", it.item.text(2))
        self.assertIn("EXTENSÃO", it.erro)
        # o mesmo link de novo enquanto um igual está na fila não duplica; dois links diferentes entram os dois
        b.adicionar(["https://vimeo.com/1", "https://vimeo.com/2", "https://vimeo.com/1"])
        self.assertEqual(len(b.fila), 3)
        self.assertTrue(esperar(lambda: not b.ativos() and all(i.estado != "fila" for i in b.fila), 60))

    def test_legendas_e_conexao(self):
        b = self.j.baixar
        self.assertEqual(b.legendas.currentData(), "enviadas")
        b.legendas.setCurrentIndex(list(core.LEGENDAS).index("automaticas"))
        self.assertEqual(core.Config(self.cfg.caminho)["legendas"], "automaticas")
        b.modo.setCurrentIndex(list(core.MODOS).index("audio_flac"))
        self.assertFalse(b.legendas.isEnabled())
        b.modo.setCurrentIndex(0)
        self.assertTrue(b.legendas.isEnabled())
        d = self.gui.DialogoConexao(self.cfg, b)
        d.proxy.setText("socks5://eu:segredo@uk.vpn.teste:1080")
        d.so_pais.setChecked(True)
        d.salvar()
        salvo = core.Config(self.cfg.caminho)
        self.assertEqual(salvo["proxy"], "socks5://eu:segredo@uk.vpn.teste:1080")
        self.assertTrue(salvo["proxy_so_verificacao"])
        b._mostrar_conexao()
        self.assertEqual(b.b_conexao.text(), "Conexão: proxy (país)")
        self.assertIn("--geo-verification-proxy", self.j.motor.args_comuns())
        d.deleteLater()


if __name__ == "__main__":
    unittest.main()
