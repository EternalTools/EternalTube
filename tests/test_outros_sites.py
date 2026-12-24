# -*- coding: utf-8 -*-
"""(1.3) Outros sites (BBC iPlayer & cia.), legendas e conexão (VPN/proxy) — sem internet."""
import functools
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, SimpleHTTPRequestHandler, ThreadingHTTPServer

import tests as T
import EternalTube_core as core
import EternalTube_pagina as pagina

BBC = "https://www.bbc.co.uk/iplayer/episode/m0035zjr/david-gilmour-whatever-it-takes"
ERRO_GEO = "[bbc.co.uk] m0035zjr: bbc.co.uk returned error: geolocation"     # a BBC de verdade, vista do Brasil (21/12/2026)
ERRO_GEO_GENERICO = ("[x] 1: This video is not available from your location due to geo restriction. "
                     "You might want to use a VPN or a proxy server (with --proxy) to workaround.")
TTML = """<?xml version="1.0" encoding="utf-8"?>
<tt xmlns="http://www.w3.org/ns/ttml" xmlns:tts="http://www.w3.org/ns/ttml#styling" xml:lang="en">
<body><div>
<p begin="00:00:00.200" end="00:00:01.400">I was born in Cambridge.</p>
<p begin="00:00:01.600" end="00:00:02.800">Música: <span tts:color="yellow">Shine On</span></p>
</div></body></tt>
"""


def tem_ytdlp():
    try:
        import yt_dlp  # noqa: F401
        return True
    except ImportError:
        return False


class TestEnderecosERede(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="et_outros_")
        self.cfg = core.Config(os.path.join(self.tmp, "config.json"))
        self.cfg["pasta"] = os.path.join(self.tmp, "EternalTube")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_enderecos(self):
        self.assertEqual(core.tipo_de_endereco(BBC), "outro")
        self.assertEqual(core.tipo_de_endereco("https://vimeo.com/76979871"), "outro")
        self.assertEqual(core.tipo_de_endereco("https://youtu.be/XhnKHHrcqfs?si=x"), "video")
        self.assertEqual(core.tipo_de_endereco("https://m.youtube.com/watch?v=XhnKHHrcqfs"), "video")
        self.assertEqual(core.tipo_de_endereco("https://music.youtube.com/watch?v=XhnKHHrcqfs"), "video")
        self.assertEqual(core.tipo_de_endereco("@TravisBickle1963"), "canal")
        self.assertFalse(core.eh_youtube(BBC))
        self.assertFalse(core.eh_youtube("https://notyoutube.com/watch?v=XhnKHHrcqfs"))
        for t in ("XhnKHHrcqfs", "https://www.youtube.com/watch?v=XhnKHHrcqfs", "@x", "X"):
            self.assertTrue(core.eh_youtube(t), t)
        self.assertEqual(core.nome_do_site({"webpage_url": BBC, "extractor_key": "BBCCoUk"}), "bbc.co.uk")
        self.assertEqual(core.nome_do_site({"webpage_url": "https://www.youtube.com/watch?v=x"}), "YouTube")

    def test_legendas_na_configuracao_antiga(self):
        for antigo, novo in ((True, "enviadas"), (False, "nenhuma"), ("automaticas", "automaticas")):
            with open(self.cfg.caminho, "w", encoding="utf-8") as f:
                json.dump({"legendas": antigo}, f)
            self.assertEqual(core.Config(self.cfg.caminho)["legendas"], novo)

    def test_argumentos_das_legendas(self):
        yt = "https://www.youtube.com/watch?v=XhnKHHrcqfs"
        self.cfg["legendas"] = "nenhuma"
        a = core.argumentos_de_download(self.cfg, yt)
        self.assertNotIn("--write-subs", a)
        self.cfg["legendas"] = "enviadas"
        a = core.argumentos_de_download(self.cfg, yt)
        self.assertIn("--write-subs", a)
        self.assertIn("--embed-subs", a)
        self.assertNotIn("--write-auto-subs", a)
        self.cfg["legendas"] = "automaticas"
        a = core.argumentos_de_download(self.cfg, yt)
        self.assertIn("--write-auto-subs", a)
        self.assertEqual(a[a.index("--extractor-args") + 1], "youtube:skip=translated_subs")
        b = core.argumentos_de_download(self.cfg, BBC)
        self.assertIn("--write-subs", b)
        self.assertNotIn("--embed-subs", b)          # quem embute é o EternalTube (TTML)
        self.assertNotIn("--extractor-args", b)
        self.assertNotIn("--write-subs", core.argumentos_de_download(self.cfg, yt, "audio_flac"))

    def test_argumentos_de_rede(self):
        self.assertEqual(core.args_de_rede(self.cfg), [])
        self.cfg["proxy"] = "uk.servidor.com:8080"
        self.assertEqual(core.args_de_rede(self.cfg), ["--proxy", "http://uk.servidor.com:8080"])
        self.cfg["proxy"] = "socks5://eu:segredo@uk.servidor.com:1080"
        self.cfg["proxy_so_verificacao"] = True
        self.assertEqual(core.args_de_rede(self.cfg), ["--geo-verification-proxy", "socks5://eu:segredo@uk.servidor.com:1080"])
        self.assertEqual(core.esconder_senha(self.cfg["proxy"]), "socks5://eu:•••@uk.servidor.com:1080")
        self.assertIn("--geo-verification-proxy", core.Motor(self.cfg).args_comuns())

    def test_explicacao_do_erro_de_pais(self):
        m = core.explicar_erro(ERRO_GEO, self.cfg)
        self.assertIn("EXTENSÃO", m)
        self.assertIn("Conexão…", m)
        self.assertTrue(m.endswith(ERRO_GEO))
        self.cfg["proxy"] = "socks5://127.0.0.1:1080"
        self.assertIn("Conferir o país", core.explicar_erro(ERRO_GEO, self.cfg))
        self.assertIn("outro país", core.explicar_erro(ERRO_GEO_GENERICO, self.cfg))
        yt = "The uploader has not made this video available in your country"
        self.assertIn("outro país", core.explicar_erro(yt, self.cfg))
        robo = "Sign in to confirm you're not a bot"
        self.assertNotIn("outro país", core.explicar_erro(robo, self.cfg))
        self.assertEqual(core.explicar_erro("Video unavailable", self.cfg), "Video unavailable")

    @unittest.skipUnless(tem_ytdlp(), "yt-dlp não instalado")
    def test_ytdlp_de_verdade_aceita_o_proxy_e_as_legendas(self):
        """--proxy / --geo-verification-proxy e as 3 escolhas de legenda, com o yt-dlp instalado (--simulate)."""
        info = {"id": "XhnKHHrcqfs", "title": "Teste", "channel": "C", "upload_date": "20160215", "ext": "mkv",
                "extractor": "youtube", "extractor_key": "Youtube", "webpage_url": "https://www.youtube.com/watch?v=XhnKHHrcqfs",
                "formats": [{"format_id": "18", "url": "http://127.0.0.1:9/v", "ext": "mp4", "vcodec": "avc1",
                             "acodec": "mp4a", "protocol": "https"}],
                "subtitles": {"pt": [{"url": "http://127.0.0.1:9/pt.vtt", "ext": "vtt"}]},
                "automatic_captions": {"en": [{"url": "http://127.0.0.1:9/en.vtt", "ext": "vtt"}],
                                       "live_chat": [{"url": "http://127.0.0.1:9/c", "ext": "json"}]}}
        caminho = os.path.join(self.tmp, "i.info.json")
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(info, f)
        esperado = {"nenhuma": set(), "enviadas": {"pt"}, "automaticas": {"pt", "en"}}
        for proxy, so in (("socks5://u:s@127.0.0.1:9", False), ("http://127.0.0.1:9", True)):
            self.cfg["proxy"], self.cfg["proxy_so_verificacao"] = proxy, so
            for leg, langs in esperado.items():
                self.cfg["legendas"] = leg
                args = core.argumentos_de_download(self.cfg, info["webpage_url"])[:-1]
                cmd = [sys.executable, "-m", "yt_dlp", "--ignore-config", "--encoding", "utf-8"] + core.args_de_rede(self.cfg) + \
                      ["--load-info-json", caminho, "--simulate", "--print", "ETSUB\t%(requested_subtitles)j"] + args
                r = subprocess.run(cmd, capture_output=True, timeout=120)
                self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))
                linha = [l for l in r.stdout.decode().splitlines() if l.startswith("ETSUB\t")][0].split("\t", 1)[1]
                pedidas = {} if linha in ("NA", "") else (json.loads(linha) or {})
                self.assertEqual(set(pedidas), langs, (leg, linha))

    @unittest.skipUnless(tem_ytdlp(), "yt-dlp não instalado")
    def test_conferir_o_pais_passa_pelo_proxy(self):
        """'Conferir o país' sai pelo proxy configurado (um proxy HTTP local responde como o ipinfo.io)."""
        pedidos = []

        class Proxy(BaseHTTPRequestHandler):
            def do_GET(self):
                pedidos.append(self.path)
                corpo = json.dumps({"ip": "203.0.113.7", "city": "London", "country": "GB", "org": "VPN Teste"}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                self.wfile.write(corpo)

            def log_message(self, *a):
                pass

        srv = ThreadingHTTPServer(("127.0.0.1", 0), Proxy)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            self.cfg["proxy"] = f"127.0.0.1:{srv.server_address[1]}"
            d = core.conferir_pais(self.cfg, url="http://ipinfo.teste/json")
            self.assertEqual(d["pais"], "GB")
            self.assertEqual(d["cidade"], "London")
            self.assertTrue(pedidos and pedidos[0].startswith("http://ipinfo.teste/"), pedidos)   # pedido de proxy
        finally:
            srv.shutdown()
            srv.server_close()


class TestDownloadDeOutroSite(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="et_bbc_")
        self.cfg = core.Config(os.path.join(self.tmp, "config.json"))
        self.cfg["pasta"] = os.path.join(self.tmp, "EternalTube")
        self.banco = core.Banco(os.path.join(self.tmp, "b.db"))

    def tearDown(self):
        self.banco.fechar()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_bbc_com_ytdlp_de_verdade_e_legenda_ttml(self):
        """O caminho inteiro de um vídeo de outro site, com o yt-dlp de verdade e um servidor local no lugar da
        BBC: pasta pelo domínio, vídeo e áudio sem recodificar (streamhash), a legenda TTML original ao lado e
        embutida no MKV como SRT (idioma eng), sem duplicar ao rodar de novo, e a página sem nada do YouTube."""
        if not tem_ytdlp():
            self.skipTest("yt-dlp não instalado")
        ff, fp = shutil.which("ffmpeg"), shutil.which("ffprobe")
        if not ff or not fp:
            self.skipTest("sem FFmpeg")
        srv_pasta = os.path.join(self.tmp, "servidor")
        os.makedirs(srv_pasta)
        v, a = os.path.join(srv_pasta, "v.mp4"), os.path.join(srv_pasta, "a.m4a")
        subprocess.run([ff, "-v", "error", "-f", "lavfi", "-i", "testsrc=size=160x90:rate=25:duration=3",
                        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", v], check=True)
        subprocess.run([ff, "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=3", "-c:a", "aac", a], check=True)
        with open(os.path.join(srv_pasta, "s.ttml"), "w", encoding="utf-8") as f:
            f.write(TTML)
        from PIL import Image
        Image.new("RGB", (320, 180), (20, 20, 20)).save(os.path.join(srv_pasta, "t.jpg"), "JPEG")
        class Quieto(SimpleHTTPRequestHandler):
            def log_message(self, *x):
                pass
        man = functools.partial(Quieto, directory=srv_pasta)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), man)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}/"
        try:
            info = {"id": "m0035zjr", "title": "David Gilmour: Whatever It Takes",
                    "description": "Documentary following David Gilmour.", "duration": 3,
                    "extractor": "bbc.co.uk", "extractor_key": "BBCCoUk", "webpage_url": BBC,
                    "webpage_url_domain": "bbc.co.uk", "thumbnails": [{"id": "0", "url": base + "t.jpg"}],
                    "subtitles": {"en": [{"url": base + "s.ttml", "ext": "ttml"}]},
                    "formats": [{"format_id": "video=5070000", "url": base + "v.mp4", "ext": "mp4", "vcodec": "avc1.640020",
                                 "acodec": "none", "protocol": "http", "width": 160, "height": 90, "fps": 25},
                                {"format_id": "audio=128000", "url": base + "a.m4a", "ext": "m4a", "vcodec": "none",
                                 "acodec": "mp4a.40.2", "protocol": "http"}]}
            caminho = os.path.join(self.tmp, "bbc.info.json")
            with open(caminho, "w", encoding="utf-8") as f:
                json.dump(info, f)
            antigo = os.environ.pop("ETERNALTUBE_YTDLP")
            try:
                motor = core.Motor(self.cfg)
                eventos = []
                dl = core.Download(BBC, "video", info_json=caminho)
                self.assertFalse(dl.youtube)
                res = dl.executar(motor, self.cfg, ao_evento=lambda t, d: eventos.append((t, d)))
            finally:
                os.environ["ETERNALTUBE_YTDLP"] = antigo
            self.assertTrue(res.ok, "\n".join(res.erros[-15:]))
            self.assertEqual(dl.id, "m0035zjr")
            rel = os.path.relpath(dl.arquivo, self.cfg["pasta"]).replace("\\", "/")
            self.assertEqual(rel, T.caminho_esperado(self.cfg, "bbc.co.uk", "00000000", info["title"], "m0035zjr",
                                                     "mkv", core.FOLGA_ID_OUTROS))
            pasta = os.path.dirname(dl.arquivo)
            ttml = [n for n in os.listdir(pasta) if n.endswith(".en.ttml")]
            self.assertEqual(len(ttml), 1, os.listdir(pasta))                 # o original fica ao lado
            self.assertEqual(T.ler(os.path.join(pasta, ttml[0])), TTML)
            self.assertEqual([x["idioma"] for x in dl.legendas["embutidas"]], ["en"], dl.legendas)
            self.assertIn("Embutindo as legendas (sem recodificar)…", [d for t, d in eventos if t == "etapa"])

            def faixas(arq):
                r = subprocess.run([fp, "-v", "error", "-show_entries", "stream=codec_type,codec_name:stream_tags",
                                    "-of", "json", arq], capture_output=True, check=True)
                return json.loads(r.stdout)["streams"]
            subs = [s for s in faixas(dl.arquivo) if s["codec_type"] == "subtitle"]
            self.assertEqual(len(subs), 1, subs)
            self.assertEqual(subs[0]["codec_name"], "subrip")
            tags = {k.lower(): v for k, v in subs[0]["tags"].items()}
            self.assertEqual(tags["language"], "eng")
            self.assertEqual(tags[core.MARCA_LEGENDA.lower()], ttml[0])
            self.assertTrue(any(s["codec_type"] == "attachment" or (s.get("tags") or {}).get("filename")
                                for s in faixas(dl.arquivo)))                 # miniatura e .info.json continuam dentro
            r = subprocess.run([ff, "-v", "error", "-i", dl.arquivo, "-map", "0:s:0", "-f", "srt", "-"], capture_output=True)
            srt = r.stdout.decode("utf-8")
            self.assertIn("I was born in Cambridge.", srt)
            self.assertIn("00:00:01,600 --> 00:00:02,800", srt)

            def hashes(arq, sel):
                r = subprocess.run([ff, "-v", "error", "-i", arq, "-map", sel, "-c", "copy", "-f", "streamhash",
                                    "-hash", "md5", "-"], capture_output=True, check=True)
                return [l.split(",")[-1] for l in r.stdout.decode().splitlines() if l and not l.startswith("#")]
            self.assertEqual(hashes(v, "0:v:0"), hashes(dl.arquivo, "0:v:0"))          # nada recodificado
            self.assertEqual(hashes(a, "0:a:0"), hashes(dl.arquivo, "0:a:0"))
            # de novo: não duplica
            de_novo = core.embutir_legendas(motor, dl.arquivo)
            self.assertEqual(de_novo["embutidas"], [])
            self.assertEqual(len([s for s in faixas(dl.arquivo) if s["codec_type"] == "subtitle"]), 1)
            # a página
            pac = pagina.depois_do_download(self.cfg, motor, self.banco, dl.arquivo, dl.id, "video")
            h = T.ler(pac["html"])
            self.assertIn("David Gilmour: Whatever It Takes", h)
            self.assertIn("bbc.co.uk (BBCCoUk)", h)
            self.assertIn(BBC, h)
            self.assertIn("Não é uma página do bbc.co.uk", h)
            self.assertNotIn("Licença padrão do YouTube", h)
            self.assertIn("ao lado: en", h)
            self.assertIn("SRT", h)
            pagina.fechar_pacote(self.cfg, self.banco, pac, tiff_ok=False)
            conferido = core.conferir_lista_sha256(os.path.splitext(dl.arquivo)[0] + ".sha256")
            nomes = [n for n, _ in conferido]
            self.assertTrue(any(n.endswith(".en.ttml") for n in nomes), nomes)
            self.assertTrue(all(s == "ok" for _, s in conferido), conferido)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_legenda_automatica_marcada_na_pagina(self):
        arq = T.mkv(os.path.join(self.tmp, "C", "Clip [XhnKHHrcqfs].mkv"), 2)
        for lang in ("pt", "en"):
            with open(os.path.splitext(arq)[0] + f".{lang}.vtt", "w", encoding="utf-8") as f:
                f.write("WEBVTT\n\n00:00.000 --> 00:01.000\nOi\n")
        lado = core.legendas_do_pacote(arq, {"subtitles": {"pt": []}, "automatic_captions": {"en": [], "pt": []}})
        self.assertEqual({x["idioma"]: x["automatica"] for x in lado}, {"en": True, "pt": False})
        h = pagina.montar_html({"id": "XhnKHHrcqfs", "title": "Clip"}, arquivo=arq, legendas_lado=lado)
        self.assertIn("ao lado: en (automática), pt", h)
        self.assertIn("Licença padrão do YouTube", h)


if __name__ == "__main__":
    unittest.main()
