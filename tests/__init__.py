# -*- coding: utf-8 -*-
"""Testes do EternalTube: `python -m unittest discover -s tests -t .` na pasta do programa.

Nada sai para a internet: o yt-dlp é o tests/ytdlp_falso.py (mesmas saídas do de verdade)
e os dados ficam numa pasta temporária (ETERNALTUBE_DADOS)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

_DADOS = tempfile.mkdtemp(prefix="eternaltube_testes_")
os.environ["ETERNALTUBE_DADOS"] = _DADOS
# (1.2) o Ambário dos testes fica numa pasta temporária: nada vai para a caixa de entrada de verdade
os.environ["AMBARIO_PASTA"] = os.path.join(_DADOS, "ambario")
os.environ["AMBARIO_ENTRADA"] = os.path.join(_DADOS, "ambario", "entrada")
os.environ["AMBARIO_MOVIDOS"] = os.path.join(_DADOS, "ambario", "movidos.jsonl")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
os.environ["ETERNALTUBE_YTDLP"] = os.path.join(AQUI, "ytdlp_falso.py")

CID = "UC" + "teste" + "0" * 16 + "1"          # 24 caracteres, como um id de canal de verdade
ANO = 365 * 86400


def _ts(a, m=12, d=7):
    import calendar
    return calendar.timegm((a, m, d, 0, 0, 0))


def vid(n):
    return f"Teste{n:02d}xxxx"


def dados_do_canal(pasta, sem=(), novos=()):
    """Canal de mentira com os casos do TravisBickle1963 (Xmal × X-Mal × Deutchland)."""
    from PIL import Image
    avatar = os.path.join(pasta, "avatar_falso.png")
    if not os.path.exists(avatar):
        Image.new("RGB", (120, 120), (200, 40, 40)).save(avatar)
    lista = [  # do mais novo ao mais antigo, como a aba Vídeos
        (1, "The Cure - A Forest Live 1985", 5, _ts(2026)),
        (3, "Xmal Deutschland - Incubus Succubus Live Bremen 31.11.85", 4, _ts(2021)),
        (2, "X-Mal Deutschland - Mondlicht Live Munich 1984 (Best Quality)", 5, _ts(2021)),
        (4, "Red Lorry Yellow Lorry - Live 1989", 3, _ts(2019)),
        (7, "Xmal Deutschland Live Munich Alabamahalle 1984", 4, _ts(2016)),
        (6, "Xmal Deutchland Live The Loft Club Berlin 29/09/83", 3, _ts(2016)),
        (5, "Xmal Deutchland Live Bremen Schlachthof 13/10/85", 6, _ts(2016)),
        (8, "The Cult Go West Music Convoy 27/08/84", 3, _ts(2010)),
    ]
    lista = [(n, f"Vídeo novo número {n}", 2, _ts(2026)) for n in novos] + lista   # novos entram no topo
    videos = [{"id": vid(n), "title": t, "duration": d, "timestamp": ts, "view_count": 1000 * n,
               "channel_id": CID} for n, t, d, ts in lista if n not in sem]
    return {
        "canais": {CID: {"handle": "@CanalTeste1963", "nome": "CanalTeste1963", "inscritos": 37100,
                         "avatar": "file://" + avatar.replace("\\", "/") if os.name != "nt" else "file:///" + avatar.replace("\\", "/"),
                         "descricao": "Saving the past", "abas": {"videos": videos}}},
        "videos": {vid(5): {"upload_date": "20160215", "timestamp": 1455514686, "like_count": 1248, "comment_count": 122},
                   vid(6): {"upload_date": "20160301", "timestamp": 1456790400},
                   vid(7): {"upload_date": "20161105", "timestamp": 1478304000},
                   vid(2): {"upload_date": "20210512", "timestamp": 1620777600},
                   vid(3): {"upload_date": "20210620", "timestamp": 1624147200},
                   vid(1): {"upload_date": "20261130", "timestamp": 1796000000},
                   vid(8): {"upload_date": "20101207", "timestamp": 1291680000}},
        "indisponiveis": [vid(4)],
        "busca": {"xmal deutschland": [vid(3), vid(2), vid(4), vid(7), vid(6), vid(5)]},
    }


def gravar_dados(pasta, **kw):
    caminho = os.path.join(pasta, "falso.json")
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados_do_canal(pasta, **kw), f, ensure_ascii=False)
    os.environ["ETERNALTUBE_FALSO_DADOS"] = caminho
    return caminho


def mkv(caminho, duracao, purl=None, audio_so=False):
    """Arquivo de mídia de verdade (pequeno) com a duração pedida."""
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    ff = shutil.which("ffmpeg")
    if not ff:
        with open(caminho, "wb") as f:
            f.write(b"falso")
        return caminho
    cmd = [ff, "-v", "error", "-y"]
    if not audio_so:
        cmd += ["-f", "lavfi", "-i", f"testsrc=size=64x48:rate=25:duration={duracao}"]
    cmd += ["-f", "lavfi", "-i", f"sine=frequency=330:duration={duracao}"]
    if not audio_so:
        cmd += ["-c:v", "libx264", "-preset", "ultrafast"]
    cmd += ["-c:a", "flac"]
    if purl:
        cmd += ["-metadata", f"purl={purl}"]
    cmd += [caminho]
    subprocess.run(cmd, check=True, capture_output=True)
    return caminho


def sanitizar(s):
    """As trocas que o yt-dlp faz nos nomes no Windows (o suficiente para os testes)."""
    import re
    tabela = {'"': "＂", "*": "＊", ":": "：", "<": "＜", ">": "＞", "?": "？", "|": "｜", "/": "⧸", "\\": "⧹"}
    s = re.sub(r"[0-9]+(?::[0-9]+)+", lambda m: m.group(0).replace(":", "_"), s)
    return "".join(tabela.get(c, c) for c in s)


def caminho_esperado(cfg, canal, data, titulo, vid_, ext, folga=0):
    """Caminho relativo que o modelo de saída do EternalTube produz."""
    import EternalTube_core as core
    tp, ta = core.larguras_de_titulo(cfg["pasta"], cfg.get("pasta_por_video", True), folga)
    arquivo = f"{sanitizar(titulo[:ta])} [{vid_}].{ext}"
    canal = sanitizar(canal[:core.LARGURA_CANAL])
    if cfg.get("pasta_por_video", True):
        return f"{canal}/{data[:4]}-{data[4:6]}-{data[6:]} - {sanitizar(titulo[:tp])} [{vid_}]/{arquivo}"
    return f"{canal}/{arquivo}"


def ler(caminho, modo="r"):
    with open(caminho, modo, **({} if "b" in modo else {"encoding": "utf-8"})) as f:
        return f.read()

import os

os.environ.setdefault("ETERNALTOOLS_IDIOMA", "pt")          # os testes conferem os textos originais
