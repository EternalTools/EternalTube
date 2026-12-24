# -*- coding: utf-8 -*-
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import tests as T
import EternalTube_core as core
import EternalTube_pagina as pagina


class TestTextos(unittest.TestCase):
    def test_chave_do_nome_do_stacher(self):
        titulo = "Xmal Deutchland Live Bremen Schlachthof 13/10/85"
        self.assertEqual(core.chave_titulo("Xmal Deutchland Live Bremen Schlachthof 13⧸10⧸85"), core.chave_titulo(titulo))
        self.assertEqual(core.chave_titulo("Michael Jackson - Baby Be Mine ｜ Live Victory Tour"),
                         core.chave_titulo("Michael Jackson - Baby Be Mine | Live Victory Tour"))
        self.assertEqual(core.chave_titulo("Show： ＂Ao Vivo＂ 12_34 ？"), core.chave_titulo('Show: "Ao Vivo" 12:34 ?'))
        self.assertEqual(core.chave_titulo("RPM - Louras Geladas (Vídeo ao Vivo)"), "rpmlourasgeladasvideoaovivo")

    def test_chave_igual_a_do_ytdlp_de_verdade(self):
        try:
            from yt_dlp.utils import sanitize_filename
        except ImportError:
            self.skipTest("yt-dlp não instalado")
        for t in ["Xmal Deutchland Live Bremen Schlachthof 13/10/85", 'A: "b" | c * d? <e> f\\g 1:02:03',
                  "Kid Abelha - Fixação - Rock in Rio 1985", "Modjo - lady - Супердискотека 90-х"]:
            self.assertEqual(core.chave_titulo(sanitize_filename(t)), core.chave_titulo(t), t)

    def test_pesquisa_aproximada(self):
        q = "Xmal Deutschland"
        self.assertEqual(core.casa_termo("X-Mal Deutschland - Mondlicht", q), "exato")
        self.assertEqual(core.casa_termo("XMAL DEUTSCHLAND - Polarlicht", q), "exato")
        self.assertEqual(core.casa_termo("Xmal Deutchland Live Bremen", q), "parecido")
        self.assertIsNone(core.casa_termo("The Hoodoo Gurus Munich Alabamahalle", q))
        self.assertIsNone(core.casa_termo("Red Lorry Yellow Lorry", q))
        self.assertIsNone(core.casa_termo("The Cult - Go West", "The Cure"))
        self.assertEqual(core.casa_termo("Ação ao vivo", "acao"), "exato")
        self.assertEqual(core.casa_termo("Qualquer coisa", ""), "exato")
        self.assertEqual(core.casa_termo("X-Mal Deutschland", "Banda; X Mal"), "exato")

    def test_formatos(self):
        self.assertEqual(core.num(46001), "46.001")
        self.assertEqual(core.curto(1248), "1,2 mil")
        self.assertEqual(core.curto(37100), "37,1 mil")
        self.assertEqual(core.curto(46001), "46 mil")
        self.assertEqual(core.curto(371000), "371 mil")
        self.assertEqual(core.curto(2_300_000), "2,3 mi")
        self.assertEqual(core.curto(999), "999")
        self.assertEqual(core.data_curta("20160215"), "15 de fev. de 2016")
        self.assertEqual(core.duracao(4537), "1:15:37")
        self.assertEqual(core.duracao(236), "3:56")
        self.assertEqual(core.duracao_longa(36720), "10 h 12 min")

    def test_enderecos(self):
        self.assertEqual(core.id_do_video("https://www.youtube.com/watch?v=R5IlqTLRHjk&t=10"), "R5IlqTLRHjk")
        self.assertEqual(core.id_do_video("https://youtu.be/R5IlqTLRHjk"), "R5IlqTLRHjk")
        self.assertEqual(core.id_do_video("https://www.youtube.com/shorts/R5IlqTLRHjk"), "R5IlqTLRHjk")
        self.assertEqual(core.tipo_de_endereco("https://www.youtube.com/@TravisBickle1963"), "canal")
        self.assertEqual(core.tipo_de_endereco("@TravisBickle1963"), "canal")
        self.assertEqual(core.tipo_de_endereco("https://www.youtube.com/playlist?list=PLx"), "playlist")
        self.assertEqual(core.tipo_de_endereco("https://www.youtube.com/watch?v=R5IlqTLRHjk&list=PLx"), "video")
        self.assertEqual(core.base_do_canal("https://www.youtube.com/@TravisBickle1963/videos"),
                         "https://www.youtube.com/@TravisBickle1963")
        self.assertEqual(core.base_do_canal("@TravisBickle1963"), "https://www.youtube.com/@TravisBickle1963")
        self.assertEqual(core.base_do_canal("UCM7zMDF4g_bfVCpxyaYOwxg"),
                         "https://www.youtube.com/channel/UCM7zMDF4g_bfVCpxyaYOwxg")
        with self.assertRaises(core.ErroEternalTube):
            core.base_do_canal("https://example.org/x")

    def test_caminho_cabe_no_windows(self):
        for base in ("C:\\Users\\Magnifico\\Videos\\SALVO DO YOUTUBE",
                     "C:\\Users\\Magnifico\\Videos\\SALVO DO YOUTUBE\\uma pasta bem funda\\mais uma"):
            tp, ta = core.larguras_de_titulo(base, True)
            total = len(base) + 1 + core.LARGURA_CANAL + 1 + (13 + tp + 14) + 1 + (ta + 14 + 16)
            self.assertLessEqual(total, 260, base)
            self.assertGreaterEqual(tp, 20)
        tp, ta = core.larguras_de_titulo("C:\\Users\\Magnifico\\Videos\\SALVO DO YOUTUBE", True)
        self.assertEqual(tp, 40)
        self.assertGreaterEqual(ta, 70)                 # o nome do arquivo leva quase todo o título
        _, ta1 = core.larguras_de_titulo("C:\\Users\\Magnifico\\Videos\\SALVO DO YOUTUBE", False)
        self.assertGreaterEqual(ta1, 100)


class BaseComCanal(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="et_teste_")
        T.gravar_dados(self.tmp)
        self.cfg = core.Config(os.path.join(self.tmp, "config.json"))
        self.cfg["pasta"] = os.path.join(self.tmp, "EternalTube")
        self.cfg["pastas_extras"] = [os.path.join(self.tmp, "SALVO")]
        self.motor = core.Motor(self.cfg)
        self.banco = core.Banco(os.path.join(self.tmp, "b.db"))

    def tearDown(self):
        self.banco.fechar()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def pasta_do_usuario(self):
        s = os.path.join(self.tmp, "SALVO")
        T.mkv(os.path.join(s, "Xmal Deutchland Live Bremen Schlachthof 13⧸10⧸85.mkv"), 6)          # título + duração
        T.mkv(os.path.join(s, "X-Mal Deutschland - Mondlicht Live Munich 1984 (Best Quality).mkv"), 9)  # duração diferente
        T.mkv(os.path.join(s, "Xmal Deutschland - Incubus Succubus Live Bremen 31.11.85.flac"), 4, audio_so=True)
        T.mkv(os.path.join(s, "baixado [Teste06xxxx].mkv"), 3)                                     # [ID] no nome
        T.mkv(os.path.join(s, "sem nome.mkv"), 5, purl="https://www.youtube.com/watch?v=Teste01xxxx")  # endereço gravado
        T.mkv(os.path.join(s, "outro canal", "XMAL DEUTSCHLAND - Polarlicht.mkv"), 2)              # não é deste canal
        return s


class TestCanal(BaseComCanal):
    def test_lista_do_canal(self):
        eventos = []
        cid = core.listar_canal(self.motor, self.banco, "https://www.youtube.com/@CanalTeste1963/videos",
                                ao_progresso=eventos.append)
        self.assertEqual(cid, T.CID)
        c = self.banco.canal(cid)
        self.assertEqual(c["nome"], "CanalTeste1963")
        self.assertEqual(c["handle"], "@CanalTeste1963")
        self.assertEqual(c["total"], 8)
        self.assertTrue(c["avatar_url"].startswith("file://"))
        v = self.banco.video(T.vid(8))
        self.assertEqual(v["ordem"], 1)                       # o mais antigo da aba
        self.assertEqual(self.banco.video(T.vid(1))["ordem"], 8)
        self.assertTrue(any(e.get("lidos") for e in eventos))
        # o canal é achado de novo pelo @nome
        self.assertEqual(self.banco.canal_por_url("https://www.youtube.com/@CanalTeste1963")["id"], cid)
        # a foto do canal
        av = core.baixar_avatar(self.banco, cid)
        self.assertEqual(av[1], "image/png")

    def test_video_que_saiu_do_canal(self):
        cid = core.listar_canal(self.motor, self.banco, "@CanalTeste1963")
        T.gravar_dados(self.tmp, sem=(8,))
        core.listar_canal(self.motor, self.banco, "@CanalTeste1963")
        self.assertIsNotNone(self.banco.video(T.vid(8))["saiu_em"])
        self.assertIsNone(self.banco.video(T.vid(1))["saiu_em"])
        T.gravar_dados(self.tmp)
        core.listar_canal(self.motor, self.banco, "@CanalTeste1963")
        self.assertIsNone(self.banco.video(T.vid(8))["saiu_em"])     # voltou

    def test_datas_exatas_e_indisponivel(self):
        core.listar_canal(self.motor, self.banco, "@CanalTeste1963")
        vistos = []
        core.detalhes_de_videos(self.motor, [T.vid(5), T.vid(4), T.vid(7)], ao_video=vistos.append, banco=self.banco)
        self.assertEqual(self.banco.video(T.vid(5))["data_exata"], "20160215")
        self.assertEqual(self.banco.video(T.vid(5))["likes"], 1248)
        self.assertIn("unavailable", self.banco.video(T.vid(4))["situacao"].lower())
        self.assertEqual(len(vistos), 3)

    def test_busca_do_youtube(self):
        ids = core.busca_no_canal(self.motor, "@CanalTeste1963", "Xmal Deutschland")
        self.assertIn(T.vid(4), ids)          # a busca do YouTube traz outra banda junto


class TestPastasEColecao(BaseComCanal):
    def preparar(self):
        cid = core.listar_canal(self.motor, self.banco, "@CanalTeste1963")
        self.pasta_do_usuario()
        r = core.varrer_pastas(self.banco, self.motor, core.pastas_de_busca(self.cfg))
        return cid, r

    def test_reconhece_o_que_ja_foi_baixado(self):
        if not shutil.which("ffprobe"):
            self.skipTest("sem ffprobe")
        cid, r = self.preparar()
        self.assertEqual(r["arquivos"], 6)
        sit = core.situacao_dos_videos(self.banco, [T.vid(n) for n in range(1, 9)])
        self.assertEqual(sit[T.vid(5)]["situacao"], "salvo")            # Stacher: título + duração
        self.assertEqual(sit[T.vid(5)]["arquivos"][0][2], "titulo")
        self.assertEqual(sit[T.vid(6)]["situacao"], "salvo")            # [ID]
        self.assertEqual(sit[T.vid(6)]["arquivos"][0][2], "id_no_nome")
        self.assertEqual(sit[T.vid(1)]["situacao"], "salvo")            # purl
        self.assertEqual(sit[T.vid(1)]["arquivos"][0][2], "metadados")
        self.assertEqual(sit[T.vid(2)]["situacao"], "conferir")         # duração não bate
        self.assertEqual(sit[T.vid(3)]["situacao"], "so_audio")
        self.assertEqual(sit[T.vid(7)]["situacao"], "falta")
        # segunda varredura não abre nada de novo; arquivo apagado some
        r2 = core.varrer_pastas(self.banco, self.motor, core.pastas_de_busca(self.cfg))
        self.assertEqual(r2["novos"], 0)
        os.remove(os.path.join(self.tmp, "SALVO", "baixado [Teste06xxxx].mkv"))
        r3 = core.varrer_pastas(self.banco, self.motor, core.pastas_de_busca(self.cfg))
        self.assertEqual(r3["sumidos"], 1)
        self.assertEqual(core.situacao_dos_videos(self.banco, [T.vid(6)])[T.vid(6)]["situacao"], "falta")

    def test_colecao_com_pesquisa(self):
        if not shutil.which("ffprobe"):
            self.skipTest("sem ffprobe")
        cid, _ = self.preparar()
        col = core.abrir_colecao(self.banco, cid, "Xmal Deutschland")
        a = core.avaliar_colecao(self.banco, col)
        self.assertEqual(sorted(i["id"] for i in a["itens"]), sorted(T.vid(n) for n in (2, 3, 5, 6, 7)))
        self.assertEqual((a["total"], a["salvos"], a["faltam"], a["so_audio"], a["conferir"]), (5, 2, 1, 1, 1))
        self.assertAlmostEqual(a["porcentagem"], 40.0)
        self.assertEqual(a["canal_total"], 8)
        self.assertEqual(a["canal_salvos"], 3)
        # sem datas exatas, a ordem vem da posição na aba (cronológica)
        self.assertEqual([i["id"] for i in a["mais_antigos"][:3]], [T.vid(5), T.vid(6), T.vid(7)])
        self.assertEqual(a["sem_data_exata"], 5)
        core.detalhes_de_videos(self.motor, [i["id"] for i in a["itens"]], banco=self.banco)
        a = core.avaliar_colecao(self.banco, col)
        self.assertEqual(a["sem_data_exata"], 0)
        self.assertEqual(a["primeira"], "20160215")
        self.assertEqual([i["id"] for i in a["itens"]], [T.vid(n) for n in (5, 6, 7, 2, 3)])
        como = {i["id"]: i["como"] for i in a["itens"]}
        self.assertEqual(como[T.vid(5)], "parecido")
        self.assertEqual(como[T.vid(2)], "exato")
        # tirar da pesquisa e marcar à mão
        core.incluir_manual(self.banco, col, T.vid(2), False)
        core.marcar_baixado(self.banco, T.vid(7), True)
        a = core.avaliar_colecao(self.banco, col)
        self.assertEqual((a["total"], a["salvos"], a["faltam"]), (4, 3, 0))
        self.assertEqual([v["id"] for v in a["fora"]], [T.vid(2)])
        # somar a busca do YouTube (traz o Red Lorry junto)
        col2 = core.abrir_colecao(self.banco, cid, "Xmal Deutschland", com_busca=True)
        core.guardar_busca_youtube(self.banco, col2, core.busca_no_canal(self.motor, "@CanalTeste1963", "Xmal Deutschland"))
        a = core.avaliar_colecao(self.banco, col2)
        self.assertIn(T.vid(4), [i["id"] for i in a["itens"] if i["como"] == "busca"])

    def test_canal_inteiro(self):
        if not shutil.which("ffprobe"):
            self.skipTest("sem ffprobe")
        cid, _ = self.preparar()
        a = core.avaliar_colecao(self.banco, core.abrir_colecao(self.banco, cid, ""))
        self.assertEqual(a["total"], 8)
        self.assertEqual(a["salvos"], 3)
        self.assertEqual(a["mais_antigos"][0]["id"], T.vid(8))


class TestDownload(BaseComCanal):
    def test_argumentos_sem_recodificar(self):
        a = core.argumentos_de_download(self.cfg, "https://www.youtube.com/watch?v=Teste07xxxx")
        self.assertEqual(a[a.index("-f") + 1], "bv*+ba/b")
        self.assertEqual(a[a.index("--merge-output-format") + 1], "mkv")
        for proibido in ("--recode-video", "-S", "--audio-quality", "--postprocessor-args"):
            self.assertNotIn(proibido, a)
        self.assertIn("--embed-info-json", a)
        self.assertIn("--write-info-json", a)
        flac = core.argumentos_de_download(self.cfg, "https://www.youtube.com/watch?v=x", "audio_flac")
        self.assertEqual(flac[flac.index("--audio-format") + 1], "flac")
        orig = core.argumentos_de_download(self.cfg, "https://www.youtube.com/watch?v=x", "audio_original")
        self.assertEqual(orig[orig.index("--audio-format") + 1], "best")

    def test_opcoes_aceitas_pelo_ytdlp_de_verdade(self):
        """Confere as opções e o modelo de nome com o yt-dlp instalado, sem internet
        (--load-info-json + --simulate)."""
        try:
            import yt_dlp  # noqa: F401
        except ImportError:
            self.skipTest("yt-dlp não instalado")
        info = {"id": "R5IlqTLRHjk", "title": "Xmal Deutchland Live Bremen Schlachthof 13/10/85",
                "channel": "TravisBickle1963", "uploader": "TravisBickle1963", "channel_id": "UCM7zMDF4g_bfVCpxyaYOwxg",
                "upload_date": "20160215", "duration": 4537, "ext": "mkv", "extractor": "youtube",
                "extractor_key": "Youtube", "webpage_url": "https://www.youtube.com/watch?v=R5IlqTLRHjk",
                "formats": [{"format_id": "135", "url": "http://127.0.0.1:9/v", "ext": "mp4", "vcodec": "avc1",
                             "acodec": "none", "protocol": "https", "height": 480, "width": 640},
                            {"format_id": "251", "url": "http://127.0.0.1:9/a", "ext": "webm", "vcodec": "none",
                             "acodec": "opus", "protocol": "https"}]}
        caminho = os.path.join(self.tmp, "info.json")
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(info, f)
        for modo in core.MODOS:
            args = core.argumentos_de_download(self.cfg, "X", modo)[:-1]
            args = [a for a in args]
            cmd = [sys.executable, "-m", "yt_dlp", "--ignore-config", "--no-colors", "--encoding", "utf-8",
                   "--load-info-json", caminho, "--simulate", "--print", "ETNOME\t%(filename)s"] + args
            r = subprocess.run(cmd, capture_output=True, timeout=120)
            saida = r.stdout.decode("utf-8", "replace")
            erro = r.stderr.decode("utf-8", "replace")
            self.assertEqual(r.returncode, 0, erro)
            self.assertNotIn("no such option", erro)
            self.assertIn("ETINI\t", saida, erro)
            nome = [l for l in saida.splitlines() if l.startswith("ETNOME\t")][0].split("\t", 1)[1]
            rel = os.path.relpath(nome, self.cfg["pasta"]).replace("\\", "/")
            esperado = T.caminho_esperado(self.cfg, "TravisBickle1963", "20160215", info["title"], "R5IlqTLRHjk", "x")
            self.assertEqual(os.path.splitext(rel)[0], os.path.splitext(esperado)[0])
            ini = json.loads([l for l in saida.splitlines() if l.startswith("ETINI\t")][0].split("\t", 1)[1])
            if modo == "video":
                self.assertEqual(ini["format_id"], "135+251")

    def test_ytdlp_de_verdade_com_servidor_local(self):
        """O caminho inteiro com o yt-dlp de verdade (sem YouTube): formatos servidos por um
        servidor local, junção pelo FFmpeg, miniatura, .info.json embutido, modelos de
        progresso e o --print after_move. E a prova de que nada foi recodificado: os pacotes
        de vídeo e de áudio do MKV são idênticos aos baixados (streamhash)."""
        import functools
        import threading
        from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
        try:
            import yt_dlp  # noqa: F401
        except ImportError:
            self.skipTest("yt-dlp não instalado")
        ff = shutil.which("ffmpeg")
        if not ff:
            self.skipTest("sem FFmpeg")
        srv_pasta = os.path.join(self.tmp, "servidor")
        os.makedirs(srv_pasta)
        v = os.path.join(srv_pasta, "v.mp4")
        a = os.path.join(srv_pasta, "a.webm")
        subprocess.run([ff, "-v", "error", "-f", "lavfi", "-i", "testsrc=size=160x120:rate=25:duration=3",
                        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", v], check=True)
        r = subprocess.run([ff, "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=3", "-c:a", "libopus", a])
        if r.returncode != 0:
            self.skipTest("FFmpeg sem libopus")
        from PIL import Image
        Image.new("RGB", (320, 180), (30, 60, 90)).save(os.path.join(srv_pasta, "t.webp"), "WEBP")
        manipulador = functools.partial(SimpleHTTPRequestHandler, directory=srv_pasta)
        manipulador.log_message = lambda *x: None
        srv = ThreadingHTTPServer(("127.0.0.1", 0), manipulador)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        porta = srv.server_address[1]
        try:
            base = f"http://127.0.0.1:{porta}/"
            info = {"id": "LocalTeste1", "title": "Show: Ao Vivo 13/10/85", "channel": "Canal Local",
                    "uploader": "Canal Local", "channel_id": "UC" + "l" * 22, "upload_date": "20160215",
                    "duration": 3, "extractor": "youtube", "extractor_key": "Youtube",
                    "webpage_url": "https://www.youtube.com/watch?v=LocalTeste1",
                    "thumbnails": [{"id": "0", "url": base + "t.webp"}],
                    "formats": [{"format_id": "135", "url": base + "v.mp4", "ext": "mp4", "vcodec": "avc1.42c00d",
                                 "acodec": "none", "protocol": "http", "width": 160, "height": 120, "fps": 25,
                                 "filesize": os.path.getsize(v)},
                                {"format_id": "251", "url": base + "a.webm", "ext": "webm", "vcodec": "none",
                                 "acodec": "opus", "protocol": "http", "filesize": os.path.getsize(a)}]}
            caminho = os.path.join(self.tmp, "local.info.json")
            with open(caminho, "w", encoding="utf-8") as f:
                json.dump(info, f)
            antigo = os.environ.pop("ETERNALTUBE_YTDLP")
            try:
                motor = core.Motor(self.cfg)
                self.assertEqual(motor.origem(), "modulo")
                eventos = []
                dl = core.Download("https://www.youtube.com/watch?v=LocalTeste1", "video", info_json=caminho)
                res = dl.executar(motor, self.cfg, ao_evento=lambda t, d: eventos.append((t, d)))
            finally:
                os.environ["ETERNALTUBE_YTDLP"] = antigo
            self.assertTrue(res.ok, "\n".join(res.erros[-15:]))
            self.assertTrue(dl.arquivo and os.path.exists(dl.arquivo), dl.arquivo)
            rel = os.path.relpath(dl.arquivo, self.cfg["pasta"]).replace("\\", "/")
            self.assertEqual(rel, T.caminho_esperado(self.cfg, "Canal Local", "20160215", info["title"],
                                                     "LocalTeste1", "mkv"))       # o yt-dlp de verdade concorda
            tipos = {t for t, _ in eventos}
            self.assertTrue({"inicio", "progresso", "etapa"} <= tipos, tipos)
            self.assertEqual(dl.info_inicio.get("format_id"), "135+251")
            pasta = os.path.dirname(dl.arquivo)
            nomes = os.listdir(pasta)
            self.assertTrue(any(n.endswith(".info.json") for n in nomes), nomes)
            self.assertTrue(any(n.endswith(".webp") for n in nomes), nomes)
            # nada recodificado: pacotes idênticos
            def hashes(arq, sel):
                r = subprocess.run([ff, "-v", "error", "-i", arq, "-map", sel, "-c", "copy", "-f", "streamhash",
                                    "-hash", "md5", "-"], capture_output=True, check=True)
                return [l.split(",")[-1].strip().replace("MD5=", "") for l in r.stdout.decode().splitlines()
                        if l and not l.startswith("#")]
            self.assertEqual(hashes(v, "0:v:0"), hashes(dl.arquivo, "0:v:0"))
            self.assertEqual(hashes(a, "0:a:0"), hashes(dl.arquivo, "0:a:0"))
            tec = core.tecnico_do_arquivo(motor, dl.arquivo)
            self.assertEqual(tec["video"][0]["codec"], "h264")
            self.assertEqual(tec["audio"][0]["codec"], "opus")
            pr = subprocess.run([shutil.which("ffprobe"), "-v", "error", "-show_entries", "stream_tags=filename",
                                 "-of", "csv=p=0", dl.arquivo], capture_output=True)
            self.assertIn("info.json", pr.stdout.decode())            # o .info.json vai dentro do MKV
            # a página com os dados técnicos do arquivo de verdade
            pac = pagina.depois_do_download(self.cfg, motor, self.banco, dl.arquivo, dl.id, "video")
            h = T.ler(pac["html"])
            self.assertIn("H.264", h)
            self.assertIn("160×120", h)
            self.assertIn("Opus", h)
            with open(os.path.splitext(dl.arquivo)[0] + ".info.json", encoding="utf-8") as f:
                self.assertNotIn("requested_formats", json.load(f))     # o yt-dlp de verdade tira ao gravar
            self.assertIn("formato 135", h)
            self.assertIn("formato 251", h)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_download_completo_com_o_falso(self):
        cid = core.listar_canal(self.motor, self.banco, "@CanalTeste1963")
        eventos = []
        dl = core.Download(core.url_do_video(T.vid(5)), "video")
        r = dl.executar(self.motor, self.cfg, ao_evento=lambda t, d: eventos.append((t, d)))
        self.assertTrue(r.ok, r.erros)
        self.assertTrue(os.path.exists(dl.arquivo), dl.arquivo)
        rel = os.path.relpath(dl.arquivo, self.cfg["pasta"]).replace("\\", "/")
        self.assertEqual(rel, T.caminho_esperado(self.cfg, "CanalTeste1963", "20160215",
                                                 "Xmal Deutchland Live Bremen Schlachthof 13/10/85", T.vid(5), "mkv"))
        tipos = [t for t, _ in eventos]
        self.assertIn("inicio", tipos)
        self.assertIn("progresso", tipos)
        self.assertIn("etapa", tipos)
        fr = [d["fracao"] for t, d in eventos if t == "progresso" and d["fracao"] is not None]
        self.assertEqual(fr[-1], 1.0)
        pac = pagina.depois_do_download(self.cfg, self.motor, self.banco, dl.arquivo, dl.id, "video")
        self.assertTrue(os.path.exists(pac["html"]))
        h = T.ler(pac["html"])
        self.assertIn("Xmal Deutchland Live Bremen Schlachthof 13/10/85", h)
        self.assertIn("data:image/png;base64", h)          # foto do canal embutida
        self.assertIn("data:image/webp;base64", h)         # miniatura embutida
        self.assertIn("15 de fev. de 2016", h)
        self.assertIn(pac["hashes"][dl.arquivo], h)
        self.assertIn("formato 135, 838 kb/s", h)               # achado pelo format_id (o .info.json não traz requested_formats)
        self.assertIn("formato 251, 145 kb/s", h)
        pagina.fechar_pacote(self.cfg, self.banco, pac, tiff_ok=False)
        lista = os.path.splitext(dl.arquivo)[0] + ".sha256"
        conferido = core.conferir_lista_sha256(lista)
        self.assertTrue(conferido and all(s == "ok" for _, s in conferido), conferido)
        nomes = [n for n, _ in conferido]
        self.assertTrue(any(n.endswith(".info.json") for n in nomes))
        self.assertTrue(any(n.endswith(".html") for n in nomes))
        sit = core.situacao_dos_videos(self.banco, [T.vid(5)])[T.vid(5)]
        self.assertEqual(sit["situacao"], "salvo_aqui")
        self.assertTrue(os.path.exists(os.path.join(self.cfg["pasta"], "CanalTeste1963", "_canal", "canal.json")))
        # adulterar um byte → a conferência acusa
        with open(dl.arquivo, "r+b") as f:
            f.seek(10)
            b = f.read(1)
            f.seek(10)
            f.write(bytes([b[0] ^ 0xFF]))
        self.assertIn(("diferente"), [s for _, s in core.conferir_lista_sha256(lista)])

    def test_download_so_audio_e_tudo_junto(self):
        self.cfg["pasta_por_video"] = False
        core.listar_canal(self.motor, self.banco, "@CanalTeste1963")
        dl = core.Download(core.url_do_video(T.vid(6)), "audio_flac")
        r = dl.executar(self.motor, self.cfg)
        self.assertTrue(r.ok)
        rel = os.path.relpath(dl.arquivo, self.cfg["pasta"]).replace("\\", "/")
        self.assertEqual(rel, T.caminho_esperado(self.cfg, "CanalTeste1963", "20160301",
                                                 "Xmal Deutchland Live The Loft Club Berlin 29/09/83", T.vid(6), "flac"))
        self.assertIn("29⧸09⧸83 [Teste06xxxx].flac", rel)
        pac = pagina.depois_do_download(self.cfg, self.motor, self.banco, dl.arquivo, dl.id, "audio_flac")
        pagina.fechar_pacote(self.cfg, self.banco, pac, tiff_ok=False)
        self.assertEqual(core.situacao_dos_videos(self.banco, [T.vid(6)])[T.vid(6)]["situacao"], "so_audio")

    def test_erro_do_ytdlp(self):
        dl = core.Download(core.url_do_video("Inexistente"), "video")
        r = dl.executar(self.motor, self.cfg)
        self.assertFalse(r.ok)
        self.assertIn("unavailable", dl.erro.lower())

    def test_aviso_do_desafio(self):
        core.listar_canal(self.motor, self.banco, "@CanalTeste1963")
        os.environ["ETERNALTUBE_FALSO_AVISO"] = "1"
        try:
            avisos = []
            dl = core.Download(core.url_do_video(T.vid(7)), "video")
            dl.executar(self.motor, self.cfg, ao_evento=lambda t, d: t == "aviso" and avisos.append(d))
            self.assertTrue(avisos and "Atualize o yt-dlp" in avisos[0])
        finally:
            del os.environ["ETERNALTUBE_FALSO_AVISO"]


class TestNovidades11(BaseComCanal):
    """1.1: prévia pela busca, atualização rápida, datas em paralelo com 2ª tentativa,
    página (print) de um vídeo que já existe, banco da 1.0."""

    def test_previa_pela_busca_e_depois_a_lista_inteira(self):
        r = core.previa_pela_busca(self.motor, self.banco, "@CanalTeste1963", "Xmal Deutschland")
        self.assertEqual(r["cid"], T.CID)
        self.assertEqual(sorted(r["achados"]), sorted(T.vid(n) for n in (2, 3, 5, 6, 7)))   # sem o Red Lorry
        self.assertIn(T.vid(4), r["todos"])
        self.assertIsNone(self.banco.canal(T.CID)["listado_em"])
        col = core.abrir_colecao(self.banco, T.CID, "Xmal Deutschland")
        a = core.avaliar_colecao(self.banco, col)
        self.assertEqual(a["total"], 5)
        core.listar_canal(self.motor, self.banco, "@CanalTeste1963")
        self.assertIsNotNone(self.banco.canal(T.CID)["listado_em"])
        self.assertEqual(self.banco.um("SELECT COUNT(*) n FROM videos WHERE saiu_em IS NOT NULL")["n"], 0)
        self.assertEqual(self.banco.video(T.vid(5))["ordem"], 2)     # a lista inteira põe a ordem certa
        self.assertEqual(core.avaliar_colecao(self.banco, col)["total"], 5)

    def test_atualizacao_rapida(self):
        core.listar_canal(self.motor, self.banco, "@CanalTeste1963")
        T.gravar_dados(self.tmp, novos=(9, 10), sem=(8,))
        antes = core.SEGUIDOS_CONHECIDOS
        core.SEGUIDOS_CONHECIDOS = 2
        try:
            core.listar_canal(self.motor, self.banco, "@CanalTeste1963", rapido=True)
        finally:
            core.SEGUIDOS_CONHECIDOS = antes
        self.assertEqual(self.banco.video(T.vid(9))["ordem"], 10)
        self.assertEqual(self.banco.video(T.vid(10))["ordem"], 9)
        self.assertEqual(self.banco.canal(T.CID)["total"], 10)
        self.assertIsNone(self.banco.video(T.vid(8))["saiu_em"])      # a rápida não descobre os que saíram
        self.assertIsNotNone(self.banco.canal(T.CID)["atualizado_em"])
        core.listar_canal(self.motor, self.banco, "@CanalTeste1963")   # a inteira descobre
        self.assertIsNotNone(self.banco.video(T.vid(8))["saiu_em"])

    def test_datas_com_segunda_tentativa(self):
        core.listar_canal(self.motor, self.banco, "@CanalTeste1963")
        erros, vistos = [], []
        os.environ["ETERNALTUBE_FALSO_FALHA_ATALHO"] = "1"
        try:
            core.detalhes_de_videos(self.motor, [T.vid(n) for n in (2, 3, 5, 6, 7, 4)], ao_video=vistos.append,
                                    banco=self.banco, ao_erro=erros.append)
        finally:
            del os.environ["ETERNALTUBE_FALSO_FALHA_ATALHO"]
        self.assertEqual(self.banco.video(T.vid(5))["data_exata"], "20160215")
        self.assertEqual(self.banco.video(T.vid(3))["data_exata"], "20210620")
        self.assertTrue(any("player response" in e for e in erros), erros)
        self.assertIn("unavailable", (self.banco.video(T.vid(4))["situacao"] or "").lower())
        self.assertEqual(len({v["id"] for v in vistos}), 6)

    def test_datas_em_paralelo(self):
        core.listar_canal(self.motor, self.banco, "@CanalTeste1963")
        reg = os.path.join(self.tmp, "chamadas.txt")
        os.environ["ETERNALTUBE_FALSO_REGISTRO"] = reg
        try:
            core.detalhes_de_videos(self.motor, [T.vid(n) for n in range(1, 9)], banco=self.banco)
        finally:
            del os.environ["ETERNALTUBE_FALSO_REGISTRO"]
        chamadas = [json.loads(l) for l in T.ler(reg).splitlines()]
        self.assertEqual(len(chamadas), 2)                              # 2 processos com 4 vídeos cada (1.1.1)
        self.assertTrue(all(sum(a.startswith("http") for a in c) == 4 for c in chamadas))
        self.assertEqual(self.banco.um("SELECT COUNT(*) n FROM videos WHERE data_exata IS NOT NULL")["n"], 7)
        self.assertIn("unavailable", self.banco.video(T.vid(4))["situacao"].lower())     # o indisponível do canal

    def test_pagina_de_arquivo_que_ja_existe(self):
        if not shutil.which("ffprobe"):
            self.skipTest("sem ffprobe")
        core.listar_canal(self.motor, self.banco, "@CanalTeste1963")
        arq = T.mkv(os.path.join(self.tmp, "SALVO", "Xmal Deutchland Live Bremen Schlachthof 13⧸10⧸85.mkv"), 6)
        os.utime(arq, (1764600000, 1764600000))                         # 01/12/2025: a data do arquivo
        core.varrer_pastas(self.banco, self.motor, core.pastas_de_busca(self.cfg))
        etapas = []
        pac = pagina.pagina_de_arquivo_existente(self.cfg, self.motor, self.banco, arq, T.vid(5),
                                                 ao_etapa=etapas.append)
        stem = os.path.splitext(arq)[0]
        self.assertEqual(pac["html"], stem + ".html")
        self.assertTrue(os.path.exists(stem + ".info.json"))
        self.assertTrue(os.path.exists(stem + ".webp"))
        h = T.ler(pac["html"])
        for trecho in ("Data do print", "Arquivo salvo em", "data do arquivo no disco", "já estava na pasta",
                       "pelo título e pela duração", "Melhor no YouTube hoje", "1280×720", "(formatos 398+251)",
                       "o YouTube tem resolução maior que a do arquivo (48p)", "/12/2025"):
            self.assertIn(trecho, h)
        self.assertNotIn("juntados sem recodificar", h)                 # não sabemos como foi baixado
        dados = json.loads(h.split('id="dados-eternaltube">', 1)[1].split("</script>", 1)[0])
        self.assertEqual(dados["origem"], "existente")
        self.assertTrue(dados["data_do_print"].startswith(core.agora_iso()[:10]))
        self.assertTrue(dados["arquivo_salvo_em"].startswith("2025-12-01"))
        pagina.fechar_pacote(self.cfg, self.banco, pac, tiff_ok=False)
        conf = dict(core.conferir_lista_sha256(stem + ".sha256"))
        self.assertEqual(set(conf.values()), {"ok"})
        self.assertEqual(set(conf), {os.path.basename(stem) + e for e in (".mkv", ".info.json", ".webp", ".html")})
        sit = core.situacao_dos_videos(self.banco, [T.vid(5)])[T.vid(5)]
        self.assertEqual(sit["pagina"], pac["html"])
        self.assertEqual(sit["situacao"], "salvo")
        # um print novo não apaga nem sobrescreve o anterior
        antes = core.sha256_de(stem + ".info.json")
        pac2 = pagina.pagina_de_arquivo_existente(self.cfg, self.motor, self.banco, arq, T.vid(5))
        self.assertIn(" - print ", pac2["html"])
        self.assertEqual(core.sha256_de(stem + ".info.json"), antes)
        self.assertTrue(os.path.exists(pac2["base"] + ".info.json"))
        pagina.fechar_pacote(self.cfg, self.banco, pac2, tiff_ok=False)
        self.assertEqual(core.situacao_dos_videos(self.banco, [T.vid(5)])[T.vid(5)]["pagina"], pac2["html"])
        # a próxima varredura liga o arquivo pelo .info.json ao lado (mais forte que o título)
        os.utime(arq, None)
        core.varrer_pastas(self.banco, self.motor, core.pastas_de_busca(self.cfg))
        como = self.banco.um("SELECT como FROM ligacoes WHERE caminho=? AND video_id=?", (arq, T.vid(5)))["como"]
        self.assertEqual(como, "info_json")

    def test_pagina_de_audio_flac(self):
        if not shutil.which("ffprobe"):
            self.skipTest("sem ffprobe")
        core.listar_canal(self.motor, self.banco, "@CanalTeste1963")
        arq = T.mkv(os.path.join(self.tmp, "SALVO", "Xmal Deutschland - Incubus Succubus Live Bremen 31.11.85.flac"),
                    4, audio_so=True)
        pac = pagina.pagina_de_arquivo_existente(self.cfg, self.motor, self.banco, arq, T.vid(3))
        h = T.ler(pac["html"])
        self.assertIn("FLAC", h)
        self.assertNotIn("Vídeo</dt>", h)

    def test_banco_da_versao_1_0_ganha_as_colunas_novas(self):
        import sqlite3
        caminho = os.path.join(self.tmp, "antigo.db")
        con = sqlite3.connect(caminho)
        con.executescript("CREATE TABLE canais (id TEXT PRIMARY KEY, nome TEXT, handle TEXT, url TEXT, descricao TEXT,"
                          " avatar_url TEXT, banner_url TEXT, avatar_arquivo TEXT, inscritos INTEGER, total INTEGER,"
                          " listado_em TEXT, dados TEXT); INSERT INTO canais (id, nome) VALUES ('UCx', 'X');")
        con.commit()
        con.close()
        b = core.Banco(caminho)
        try:
            self.assertIn("atualizado_em", b.canal("UCx").keys())
            self.assertEqual(b.canal("UCx")["nome"], "X")
        finally:
            b.fechar()

    def test_nome_livre_para_print(self):
        from datetime import datetime
        arq = os.path.join(self.tmp, "Show [abcdefghijk].mkv")
        open(arq, "wb").close()
        quando = datetime(2026, 12, 6, 14, 30)
        self.assertEqual(core.base_livre_para_print(arq, quando), os.path.join(self.tmp, "Show [abcdefghijk]"))
        open(os.path.join(self.tmp, "Show [abcdefghijk].sha256"), "w").close()      # pacote do EternalTube
        self.assertEqual(core.base_livre_para_print(arq, quando),
                         os.path.join(self.tmp, "Show [abcdefghijk] - print 2026-12-06"))
        open(os.path.join(self.tmp, "Show [abcdefghijk] - print 2026-12-06.html"), "w").close()
        self.assertEqual(core.base_livre_para_print(arq, quando),
                         os.path.join(self.tmp, "Show [abcdefghijk] - print 2026-12-06 14h30"))


class TestCookies111(BaseComCanal):
    """1.1.1: bloqueio "Sign in to confirm you're not a bot" e os cookies do navegador."""

    def perfil_firefox(self, pasta):
        import sqlite3
        os.makedirs(pasta, exist_ok=True)
        con = sqlite3.connect(os.path.join(pasta, "cookies.sqlite"))
        con.execute("CREATE TABLE moz_cookies (id INTEGER PRIMARY KEY, originAttributes TEXT DEFAULT '', name TEXT,"
                    " value TEXT, host TEXT, path TEXT, expiry INTEGER, lastAccessed INTEGER, creationTime INTEGER,"
                    " isSecure INTEGER, isHttpOnly INTEGER)")
        con.execute("INSERT INTO moz_cookies (name, value, host, path, expiry, isSecure, isHttpOnly) VALUES "
                    "('PREF', 'tz=America.Bahia', '.youtube.com', '/', 4102444800, 1, 0)")
        con.commit()
        con.close()
        return pasta

    def test_argumentos_dos_cookies(self):
        self.assertEqual(core.args_de_cookies(self.cfg), [])
        self.cfg["cookies"] = "firefox"
        self.assertEqual(core.args_de_cookies(self.cfg), ["--cookies-from-browser", "firefox"])
        self.cfg["cookies"] = "arquivo"
        self.cfg["cookies_arquivo"] = os.path.join(self.tmp, "nao_existe.txt")
        self.assertEqual(core.args_de_cookies(self.cfg), [])
        open(self.cfg["cookies_arquivo"], "w").close()
        self.assertEqual(core.args_de_cookies(self.cfg), ["--cookies", self.cfg["cookies_arquivo"]])
        self.assertIn("--cookies", core.Motor(self.cfg).args_comuns())

    def test_perfil_do_waterfox(self):
        appdata = os.path.join(self.tmp, "Roaming")
        velho = self.perfil_firefox(os.path.join(appdata, "Waterfox", "Profiles", "abc.default"))
        novo = self.perfil_firefox(os.path.join(appdata, "Waterfox", "Profiles", "xyz.default-release"))
        os.utime(os.path.join(velho, "cookies.sqlite"), (1, 1))
        antes = os.environ.get("APPDATA")
        os.environ["APPDATA"] = appdata
        try:
            self.assertEqual(core.perfil_waterfox(), novo)
            self.cfg["cookies"] = "waterfox"
            self.assertEqual(core.args_de_cookies(self.cfg), ["--cookies-from-browser", f"firefox:{novo}"])
        finally:
            if antes is None:
                del os.environ["APPDATA"]
            else:
                os.environ["APPDATA"] = antes

    def test_explicacao_do_bloqueio(self):
        msg = "[youtube] XhnKHHrcqfs: Sign in to confirm you’re not a bot. This helps protect our community."
        e = core.explicar_erro(msg, self.cfg)
        self.assertIn("não é robô", e)
        self.assertIn("Cookies do Waterfox", e)
        self.assertTrue(e.endswith(msg))
        self.cfg["cookies"] = "waterfox"
        self.assertIn("não bastaram", core.explicar_erro(msg, self.cfg))
        self.assertEqual(core.explicar_erro("outro erro", self.cfg), "outro erro")

    def test_bloqueio_e_cookies_no_download(self):
        core.listar_canal(self.motor, self.banco, "@CanalTeste1963")
        os.environ["ETERNALTUBE_FALSO_BOT"] = "1"
        try:
            dl = core.Download(core.url_do_video(T.vid(7)), "video")
            self.assertFalse(dl.executar(self.motor, self.cfg).ok)
            self.assertIn("not a bot", dl.erro)
            self.cfg["cookies"] = "firefox"
            dl = core.Download(core.url_do_video(T.vid(7)), "video")
            self.assertTrue(dl.executar(core.Motor(self.cfg), self.cfg).ok)
        finally:
            del os.environ["ETERNALTUBE_FALSO_BOT"]

    def test_ytdlp_de_verdade_le_o_perfil(self):
        """O yt-dlp de verdade aceita '--cookies-from-browser firefox:<pasta do perfil>' (o caminho do Waterfox)."""
        try:
            import yt_dlp  # noqa: F401
        except ImportError:
            self.skipTest("yt-dlp não instalado")
        perfil = self.perfil_firefox(os.path.join(self.tmp, "perfil"))
        info = {"id": "R5IlqTLRHjk", "title": "t", "extractor": "youtube", "extractor_key": "Youtube",
                "webpage_url": "https://www.youtube.com/watch?v=R5IlqTLRHjk",
                "formats": [{"format_id": "18", "url": "http://127.0.0.1:9/x", "ext": "mp4", "vcodec": "avc1",
                             "acodec": "mp4a", "protocol": "https"}]}
        caminho = os.path.join(self.tmp, "i.json")
        with open(caminho, "w") as f:
            json.dump(info, f)
        r = subprocess.run([sys.executable, "-m", "yt_dlp", "--ignore-config", "--cookies-from-browser",
                            f"firefox:{perfil}", "--load-info-json", caminho, "--simulate"],
                           capture_output=True, timeout=120)
        erro = r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")
        self.assertEqual(r.returncode, 0, erro)
        self.assertIn("Extracted 1 cookies from firefox", erro)

class TestPagina(unittest.TestCase):
    def test_links_na_descricao(self):
        h = pagina.texto_com_links("Veja https://example.org/a?b=1&c=2. Aos 1:02:30 e 4:12 #aovivo <b>")
        self.assertIn('href="https://example.org/a?b=1&amp;c=2"', h)
        self.assertIn('data-t="3750"', h)
        self.assertIn('data-t="252"', h)
        self.assertIn('class="hashtag">#aovivo', h)
        self.assertIn("&lt;b&gt;", h)

    def test_pagina_sem_marca_do_youtube(self):
        h = pagina.montar_html({"id": "abcdefghijk", "title": "<script>x</script>", "channel": "C",
                                "description": "", "view_count": 1})
        self.assertNotIn("<script>x</script>", h)
        self.assertIn("cópia de arquivo", h)
        self.assertIn("1 visualização", h)
        self.assertNotIn("youtube logo", h.lower())
        dados = h.split('id="dados-eternaltube">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(dados)["id"], "abcdefghijk")


if __name__ == "__main__":
    unittest.main()
