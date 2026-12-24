# -*- coding: utf-8 -*-
"""(1.2) EternalTube → Ambário: a ficha de cada vídeo, os que já estavam nas pastas, o aviso ao Ambário aberto
e o caminho inteiro com o Ambário de verdade (a pasta Ambario-1.1 ou mais nova ao lado desta)."""
import glob
import json
import os
import re
import shutil
import socket
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import tests as T
import EternalTube_core as core
import EternalTube_pagina as pagina

VTT = "WEBVTT\n\n00:00:01.000 --> 00:00:02.500\nOlá, Bremen!\n\n00:00:03.000 --> 00:00:04.000\nDanke schön\n"


def limpar_entrada():
    shutil.rmtree(str(core.ENTRADA_AMBARIO), ignore_errors=True)
    try:
        os.remove(os.path.join(str(core.PASTA_AMBARIO), "rodando.json"))
    except OSError:
        pass


def fichas():
    return sorted(glob.glob(os.path.join(str(core.ENTRADA_AMBARIO), "*.json")))


def porta_livre():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class BaseAmbario(unittest.TestCase):
    def setUp(self):
        limpar_entrada()
        self.tmp = tempfile.mkdtemp(prefix="et_amb_")
        T.gravar_dados(self.tmp)
        self.cfg = core.Config(os.path.join(self.tmp, "config.json"))
        self.cfg["pasta"] = os.path.join(self.tmp, "EternalTube")
        self.cfg["pastas_extras"] = [os.path.join(self.tmp, "SALVO")]
        self.motor = core.Motor(self.cfg)
        self.banco = core.Banco(os.path.join(self.tmp, "b.db"))

    def tearDown(self):
        self.banco.fechar()
        shutil.rmtree(self.tmp, ignore_errors=True)
        limpar_entrada()

    def baixar(self, n=5):
        core.listar_canal(self.motor, self.banco, "@CanalTeste1963")
        dl = core.Download(core.url_do_video(T.vid(n)), "video")
        r = dl.executar(self.motor, self.cfg)
        self.assertTrue(r.ok, r.erros)
        pac = pagina.depois_do_download(self.cfg, self.motor, self.banco, dl.arquivo, dl.id, "video")
        pagina.fechar_pacote(self.cfg, self.banco, pac, tiff_ok=False)
        with open(os.path.splitext(dl.arquivo)[0] + ".pt.vtt", "w", encoding="utf-8") as f:
            f.write(VTT)
        return dl, pac


class TestFicha(BaseAmbario):
    def test_ficha_do_video_baixado(self):
        if not shutil.which("ffmpeg"):
            self.skipTest("sem FFmpeg")
        dl, pac = self.baixar(5)
        self.assertFalse(core.ja_mandado_ao_ambario(self.banco, dl.arquivo))
        caminho = core.mandar_ao_ambario(self.banco, dl.arquivo, dl.id, pac)
        self.assertTrue(core.ja_mandado_ao_ambario(self.banco, dl.arquivo))
        self.assertTrue(caminho and os.path.exists(caminho))
        self.assertEqual(os.path.dirname(caminho), str(core.ENTRADA_AMBARIO))
        with open(caminho, encoding="utf-8") as f:
            fi = json.load(f)
        self.assertEqual(fi["formato"], "eternaltube-ambario")
        self.assertEqual(fi["arquivo"], os.path.abspath(dl.arquivo))
        yt = fi["youtube"]
        self.assertEqual(yt["id"], T.vid(5))
        self.assertEqual(yt["titulo"], "Xmal Deutchland Live Bremen Schlachthof 13/10/85")
        self.assertEqual(yt["canal"], "CanalTeste1963")
        self.assertEqual(yt["enviado_em"], "2016-02-15")
        self.assertIn("0:00 Início", yt["descricao"])
        self.assertTrue(fi["miniatura"].endswith(".webp"))
        self.assertEqual([(os.path.basename(l["arquivo"])[-7:], l["idioma"]) for l in fi["legendas"]], [(".pt.vtt", "pt")])
        tipos = sorted(a["tipo"] for a in fi["anexos"])
        self.assertEqual(tipos, ["info", "pagina", "sha256"])
        self.assertEqual(fi["baixado_por"], "EternalTube")
        # o mesmo arquivo, sem mudar, não vai de novo (a não ser pedido)
        self.assertIsNone(core.mandar_ao_ambario(self.banco, dl.arquivo, dl.id, pac))
        self.assertTrue(core.mandar_ao_ambario(self.banco, dl.arquivo, dl.id, pac, forcar=True))
        self.assertEqual(len(fichas()), 2)

    def test_os_que_ja_estavam_nas_pastas(self):
        if not shutil.which("ffprobe"):
            self.skipTest("sem ffprobe")
        s = os.path.join(self.tmp, "SALVO")
        T.mkv(os.path.join(s, "Xmal Deutchland Live Bremen Schlachthof 13⧸10⧸85.mkv"), 6)          # pelo título
        T.mkv(os.path.join(s, "baixado [Teste06xxxx].mkv"), 3)                                     # [ID] no nome
        T.mkv(os.path.join(s, "Incubus Succubus.flac"), 4, audio_so=True)                         # só áudio: fica
        T.mkv(os.path.join(s, "outro canal", "XMAL DEUTSCHLAND - Polarlicht.mkv"), 2)              # sem ID
        with open(os.path.join(s, "outro canal", "XMAL DEUTSCHLAND - Polarlicht.de.srt"), "w", encoding="cp1252") as f:
            f.write("1\n00:00:00,500 --> 00:00:01,500\nPolarlicht über der Stadt\n")
        core.listar_canal(self.motor, self.banco, "@CanalTeste1963")
        core.detalhes_de_videos(self.motor, [T.vid(5), T.vid(6)], banco=self.banco)
        core.varrer_pastas(self.banco, self.motor, core.pastas_de_busca(self.cfg))
        r = core.mandar_salvos(self.banco)
        self.assertEqual((r["total"], r["mandados"], r["erros"]), (3, 3, []))
        self.assertFalse(r["avisado"])                       # nenhum Ambário aberto nos testes
        por_titulo = {}
        for c in fichas():
            with open(c, encoding="utf-8") as f:
                fi = json.load(f)
            por_titulo[fi["youtube"]["titulo"]] = fi
        bremen = por_titulo["Xmal Deutchland Live Bremen Schlachthof 13/10/85"]
        self.assertEqual(bremen["youtube"]["id"], T.vid(5))
        self.assertEqual(bremen["youtube"]["enviado_em"], "2016-02-15")
        self.assertEqual(bremen["baixado_por"], "outro programa (já estava na pasta)")
        self.assertEqual(por_titulo["XMAL DEUTSCHLAND - Polarlicht"]["legendas"][0]["idioma"], "de")
        self.assertNotIn("id", por_titulo["XMAL DEUTSCHLAND - Polarlicht"]["youtube"])
        self.assertEqual(core.mandar_salvos(self.banco)["mandados"], 0)     # nada novo
        os.utime(os.path.join(s, "baixado [Teste06xxxx].mkv"), None)
        time.sleep(1.1)
        os.utime(os.path.join(s, "baixado [Teste06xxxx].mkv"), None)
        core.varrer_pastas(self.banco, self.motor, core.pastas_de_busca(self.cfg))
        self.assertEqual(core.mandar_salvos(self.banco)["mandados"], 1)     # o arquivo mudou: vai de novo

    def test_avisa_o_ambario_aberto_na_porta_dele(self):
        recebidos = []

        class P(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                n = int(self.headers.get("Content-Length") or 0)
                recebidos.append((self.path, self.headers.get("Host"), json.loads(self.rfile.read(n))))
                corpo = b'{"ok": true}'
                self.send_response(200)
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                self.wfile.write(corpo)
        porta = porta_livre()
        srv = ThreadingHTTPServer(("127.0.0.1", porta), P)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            os.makedirs(str(core.PASTA_AMBARIO), exist_ok=True)
            self.assertFalse(core.avisar_ambario(timeout=0.5))           # sem rodando.json: tenta a 47210
            with open(os.path.join(str(core.PASTA_AMBARIO), "rodando.json"), "w", encoding="utf-8") as f:
                json.dump({"porta": porta}, f)
            self.assertEqual(core.porta_do_ambario(), porta)
            self.assertTrue(core.avisar_ambario())
            self.assertEqual(recebidos, [("/api/entrada", f"127.0.0.1:{porta}", {"acao": "receber"})])
        finally:
            srv.shutdown()
            srv.server_close()


def pasta_do_ambario():
    """A versão mais nova do Ambário ao lado do EternalTube (EternalTools\\Ambario-1.1…), se houver."""
    raiz = os.path.dirname(T.RAIZ)
    cands = []
    for p in glob.glob(os.path.join(raiz, "Ambario-*")):
        m = re.match(r"Ambario-(\d+(?:\.\d+)*)$", os.path.basename(p))
        if m and os.path.exists(os.path.join(p, "Ambario_servidor.py")):
            cands.append((tuple(int(x) for x in m.group(1).split(".")), p))
    cands.sort()
    return cands[-1][1] if cands and cands[-1][0] >= (1, 1) else None


class TestComOAmbarioDeVerdade(BaseAmbario):
    """O caminho inteiro: baixa (yt-dlp de mentira), o EternalTube manda, o Ambário aberto recebe e cria o registro."""

    def test_ponta_a_ponta(self):
        amb = pasta_do_ambario()
        if not amb:
            self.skipTest("Ambário 1.1 não está ao lado do EternalTube")
        if not shutil.which("ffmpeg"):
            self.skipTest("sem FFmpeg")
        if amb not in sys.path:
            sys.path.insert(0, amb)
        import importlib
        acore = importlib.import_module("Ambario_core")
        asrv = importlib.import_module("Ambario_servidor")
        self.assertEqual(str(acore.PASTA_ENTRADA), str(core.ENTRADA_AMBARIO))   # os dois olham a mesma caixa
        dl, pac = self.baixar(5)
        cfg = acore.Config(os.path.join(self.tmp, "ambario_config.json"))
        bib = acore.Biblioteca(os.path.join(self.tmp, "Acervo"))
        bib.preparar(acore.SEMENTE)
        porta = porta_livre()
        app = asrv.App(cfg, bib, porta, "teste")
        servidor = asrv.Servidor(app)
        servidor.iniciar()
        try:
            os.makedirs(str(core.PASTA_AMBARIO), exist_ok=True)
            with open(os.path.join(str(core.PASTA_AMBARIO), "rodando.json"), "w", encoding="utf-8") as f:
                json.dump({"porta": porta}, f)
            self.assertTrue(core.mandar_ao_ambario(self.banco, dl.arquivo, dl.id, pac))
            self.assertTrue(core.avisar_ambario())
            fim = time.time() + 60
            while time.time() < fim and (fichas() or not app.entrada_ultimo):
                time.sleep(0.2)
            r = app.entrada_ultimo
            self.assertTrue(r and len(r["novos"]) == 1, r)
            v = app.video(r["novos"][0])
            self.assertEqual(v["youtube"]["id"], T.vid(5))
            self.assertEqual(v["kind"], "ao-vivo")
            self.assertEqual(v["date"], "1985-10-13")
            self.assertTrue(v["revisar"])
            self.assertEqual(v["legendas"][0]["idioma"], "pt")
            local = bib.caminho(v["file"]["local"], ("videos",))
            # (1.2) o Ambário MOVE o vídeo e os anexos para o acervo dele: nada fica duplicado
            self.assertTrue(os.path.isfile(local))
            self.assertFalse(os.path.exists(dl.arquivo))
            self.assertTrue(v["capa"].startswith("media/capas/"))
            self.assertEqual(sorted(a["tipo"] for a in v["anexos"]), ["info", "pagina", "sha256"])
            self.assertEqual(os.listdir(os.path.join(str(core.ENTRADA_AMBARIO), "processadas")).__len__(), 1)
            # e o EternalTube continua sabendo que o vídeo está salvo (e com a página), agora na pasta do Ambário
            with open(os.path.join(str(core.PASTA_AMBARIO), "config.json"), "w", encoding="utf-8") as f:
                json.dump({"biblioteca": str(bib.raiz)}, f)
            self.assertGreaterEqual(core.aplicar_movidos_do_ambario(self.banco), 1)
            self.assertEqual(core.aplicar_movidos_do_ambario(self.banco), 0)         # cada anotação uma vez só
            r_dl = self.banco.um("SELECT arquivo, pagina_html FROM downloads WHERE video_id=?", (T.vid(5),))
            self.assertTrue(os.path.samefile(r_dl["arquivo"], local))
            self.assertTrue(os.path.isfile(r_dl["pagina_html"]))
            self.assertIn(str(bib.videos), core.pastas_de_busca(self.cfg))
            core.varrer_pastas(self.banco, self.motor, core.pastas_de_busca(self.cfg))
            s = core.situacao_dos_videos(self.banco, [T.vid(5)])[T.vid(5)]
            self.assertEqual(s["situacao"], "salvo_aqui")
            self.assertTrue(s["pagina"])
            # "Mandar os salvos" não manda de volta o que já está no acervo do Ambário
            self.assertIsNone(core.mandar_ao_ambario(self.banco, str(local)))
        finally:
            servidor.parar()


if __name__ == "__main__":
    unittest.main()
