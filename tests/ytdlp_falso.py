# -*- coding: utf-8 -*-
"""yt-dlp de mentira para os testes: responde às chamadas que o EternalTube faz, com os
mesmos formatos de saída do yt-dlp de verdade (linhas do --print, -j, -J, modelos de
progresso), a partir de um JSON (ETERNALTUBE_FALSO_DADOS):

{"canais": {"UC…": {"handle": "@X", "nome": "X", "inscritos": 37100, "avatar": "file:///…",
                    "abas": {"videos": [ {id, title, duration, timestamp, view_count}, … ]}}},
 "videos": {"id": {upload_date, timestamp, like_count, …}},      # detalhes (-j)
 "indisponiveis": ["id", …],
 "busca": {"termo": ["id", …]}}

O download cria um MKV pequeno de verdade com o FFmpeg (se houver) e os arquivos ao lado.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time

ARGS = sys.argv[1:]
DADOS = json.load(open(os.environ["ETERNALTUBE_FALSO_DADOS"], encoding="utf-8")) \
    if os.environ.get("ETERNALTUBE_FALSO_DADOS") else {"canais": {}, "videos": {}}
REGISTRO = os.environ.get("ETERNALTUBE_FALSO_REGISTRO")
if REGISTRO:
    with open(REGISTRO, "a", encoding="utf-8") as f:
        f.write(json.dumps(ARGS, ensure_ascii=False) + "\n")


def out(s):
    sys.stdout.buffer.write((s + "\n").encode("utf-8"))
    sys.stdout.flush()


def err(s):
    sys.stderr.buffer.write((s + "\n").encode("utf-8"))
    sys.stderr.flush()


def valor(opcao, padrao=None):
    vals = [ARGS[i + 1] for i, a in enumerate(ARGS[:-1]) if a == opcao]
    return vals if opcao in ("--print", "--progress-template") else (vals[-1] if vals else padrao)


def urls():
    return [a for a in ARGS if a.startswith("http")]


def achar_canal(url):
    for cid, c in DADOS["canais"].items():
        if f"/channel/{cid}" in url or (c.get("handle") and f"/{c['handle']}" in url):
            return cid, c
    return None, None


def sanitizar(s):
    tabela = {'"': "＂", "*": "＊", ":": "：", "<": "＜", ">": "＞", "?": "？", "|": "｜", "/": "⧸", "\\": "⧹"}
    s = re.sub(r"[0-9]+(?::[0-9]+)+", lambda m: m.group(0).replace(":", "_"), s)
    return "".join(tabela.get(c, c) for c in s)


def info_completa(vid):
    base = None
    for cid, c in DADOS["canais"].items():
        for aba, lista in c.get("abas", {}).items():
            for e in lista:
                if e["id"] == vid:
                    base = dict(e, channel=c["nome"], channel_id=cid, uploader_id=c.get("handle"),
                                channel_url=f"https://www.youtube.com/channel/{cid}",
                                channel_follower_count=c.get("inscritos"))
    if base is None:
        return None
    base.update(DADOS.get("videos", {}).get(vid, {}))
    base.setdefault("upload_date", time.strftime("%Y%m%d", time.gmtime(base.get("timestamp") or 0)))
    base.update(webpage_url=f"https://www.youtube.com/watch?v={vid}", extractor="youtube", extractor_key="Youtube",
                availability="public", live_status="not_live", description=base.get("description", "Descrição de teste\n0:00 Início"),
                tags=["teste"], categories=["Music"])
    return base


# ── bloqueio do YouTube (1.1.1): só passa com cookies ───────────────────────
if os.environ.get("ETERNALTUBE_FALSO_BOT") and "--cookies-from-browser" not in ARGS and "--cookies" not in ARGS \
        and "--version" not in ARGS:
    for u in [a for a in ARGS if a.startswith("http")][-1:]:
        vid_ = u.split("v=", 1)[1][:11] if "v=" in u else "x"
        err(f"ERROR: [youtube] {vid_}: Sign in to confirm you’re not a bot. This helps protect our community. "
            "Use --cookies-from-browser or --cookies for the authentication.")
    sys.exit(1)

# ── --version ───────────────────────────────────────────────────────────────
if "--version" in ARGS:
    out("2026.12.06")
    sys.exit(0)

prints = valor("--print") or []

# ── lista plana (canal, aba, busca, playlist) ───────────────────────────────
if "--flat-playlist" in ARGS:
    url = urls()[-1]
    cid, c = achar_canal(url)
    if c is None:
        err(f"ERROR: [youtube:tab] Unable to recognize tab page: {url}")
        sys.exit(1)
    if "/search?query=" in url:
        from urllib.parse import unquote_plus
        termo = unquote_plus(url.split("query=", 1)[1]).lower()
        ids = DADOS.get("busca", {}).get(termo, [])
        todas = {e["id"]: e for l in c["abas"].values() for e in l}
        entradas = [todas[i] for i in ids if i in todas]
    else:
        aba = url.rstrip("/").rsplit("/", 1)[-1]
        if aba not in c.get("abas", {}):
            err(f"ERROR: [youtube:tab] {c['nome']}: This channel does not have a {aba} tab")
            sys.exit(1)
        entradas = c["abas"][aba]
    canal = {"id": cid, "channel": c["nome"], "channel_id": cid, "uploader_id": c.get("handle"),
             "channel_url": f"https://www.youtube.com/channel/{cid}", "description": c.get("descricao", ""),
             "title": f"{c['nome']} - Videos", "channel_follower_count": None,
             "thumbnails": [{"id": "banner_uncropped", "url": c.get("banner", "file:///nada")},
                            {"id": "avatar_uncropped", "url": c.get("avatar", "file:///nada")}]}
    if "-J" in ARGS:
        n = int(valor("--playlist-items", "0") or 0) or len(entradas)
        canal["entries"] = [dict(e, _type="url") for e in entradas[:n]]
        out(json.dumps(canal, ensure_ascii=False))
        sys.exit(0)
    for i, e in enumerate(entradas):
        for p in prints:
            if p.startswith("ETV\t"):
                d = {k: e.get(k) for k in ("id", "title", "duration", "timestamp", "view_count")}
                d["playlist_index"] = i + 1
                out("ETV\t" + json.dumps(d, ensure_ascii=False))
    for p in prints:
        if p.startswith("playlist:ETCANAL\t"):
            out("ETCANAL\t" + json.dumps(canal, ensure_ascii=False))
    sys.exit(0)

# ── detalhes (-j) ───────────────────────────────────────────────────────────
if "-j" in ARGS:
    rc = 0
    atalho = any("player_skip" in a for a in ARGS)
    if atalho and os.environ.get("ETERNALTUBE_FALSO_FALHA_ATALHO"):
        for u in urls():
            err(f"ERROR: [youtube] {u.split('v=', 1)[1][:11]}: Failed to extract any player response")
        sys.exit(1)
    for u in urls():
        vid = u.split("v=", 1)[1][:11]
        if vid in DADOS.get("indisponiveis", []):
            err(f"ERROR: [youtube] {vid}: Video unavailable. This video has been removed by the uploader")
            rc = 1
            continue
        info = info_completa(vid)
        if info is None:
            err(f"ERROR: [youtube] {vid}: Video unavailable")
            rc = 1
            continue
        out(json.dumps(info, ensure_ascii=False))
    sys.exit(rc)

# ── (1.3) outro site: a BBC iPlayer vista do Brasil ─────────────────────────
if urls() and "bbc.co.uk" in urls()[-1]:
    if "--proxy" in ARGS:
        err("ERROR: [bbc.co.uk] m0035zjr: o falso não sai por proxy")
    else:
        err("ERROR: [bbc.co.uk] m0035zjr: bbc.co.uk returned error: geolocation")
    sys.exit(1)

# ── download ────────────────────────────────────────────────────────────────
vid = urls()[-1].split("v=", 1)[1][:11]
info = info_completa(vid)
if info is None:
    err(f"ERROR: [youtube] {vid}: Video unavailable")
    sys.exit(1)

# ── só os metadados e a miniatura (página de um vídeo que já existe) ────────
if "--skip-download" in ARGS and "--write-info-json" in ARGS:
    pasta, modelo = valor("-P"), valor("-o")
    base = os.path.join(pasta, modelo.replace("%(ext)s", "\0").replace("%%", "%"))
    destino_info = base.replace("\0", "info.json")
    if "--no-overwrites" in ARGS and os.path.exists(destino_info):
        err("ERROR: o falso não sobrescreve .info.json")
        sys.exit(1)
    with open(destino_info, "w", encoding="utf-8") as f:
        # como o yt-dlp de verdade: o .info.json gravado não tem 'requested_formats'
        json.dump(dict(info, format_id="398+251", vcodec="av01.0.05M.08", acodec="opus", formats=[
            {"format_id": "135", "vcodec": "avc1.4D401E", "acodec": "none", "height": 480, "width": 640, "fps": 25},
            {"format_id": "398", "vcodec": "av01.0.05M.08", "acodec": "none", "height": 720, "width": 1280, "fps": 25},
            {"format_id": "251", "vcodec": "none", "acodec": "opus", "abr": 140}]), f, ensure_ascii=False)
    try:
        from PIL import Image
        Image.new("RGB", (480, 360), (90, 60, 140)).save(base.replace("\0", "webp"), "WEBP")
    except Exception:
        pass
    if os.environ.get("ETERNALTUBE_FALSO_AVISO"):
        err(f"WARNING: [youtube] {vid}: n challenge solving failed: Some formats may be missing.")
    sys.exit(0)
if os.environ.get("ETERNALTUBE_FALSO_AVISO"):
    err(f"WARNING: [youtube] {vid}: n challenge solving failed: Some formats may be missing.")
base = valor("-P")
modelo = valor("-o")
audio = "-x" in ARGS
ext = ("flac" if valor("--audio-format") == "flac" else "opus") if audio else "mkv"


def preencher(m):
    campo, fmt = m.group(1), m.group(2)
    if campo.startswith("channel"):
        v = info["channel"]
    elif campo.startswith("upload_date"):
        d = info["upload_date"]
        v = f"{d[:4]}-{d[4:6]}-{d[6:]}"
    elif campo == "title":
        v = info["title"]
    elif campo == "id":
        v = vid
    elif campo == "ext":
        v = ext
    else:
        v = "NA"
    if fmt.startswith(".") and fmt[1:-1].isdigit():
        v = v[:int(fmt[1:-1])]
    return sanitizar(v) if campo != "ext" else v


rel = re.sub(r"%\(([^)]*)\)(\.?\d*s)", preencher, modelo)
destino = os.path.join(base, *rel.split("/"))
os.makedirs(os.path.dirname(destino), exist_ok=True)
fmt_id = "251" if audio else "135+251"
dados_ini = {"id": vid, "title": info["title"], "channel": info["channel"], "channel_id": info["channel_id"],
             "duration": info["duration"], "format_id": fmt_id, "resolution": "audio only" if audio else "64x48",
             "fps": None if audio else 25, "vcodec": "none" if audio else "avc1.4D401E", "acodec": "opus",
             "upload_date": info["upload_date"], "ext": ext}
for p in prints:
    if p.startswith("video:ETINI\t"):
        out("ETINI\t" + json.dumps(dados_ini, ensure_ascii=False))
progresso = [p for p in (valor("--progress-template") or []) if p.startswith("download:")]
for parte in fmt_id.split("+"):
    total = 1000000
    for k in range(0, 11, 2):
        if progresso:
            out("\t".join(["ETPROG", vid, parte, "downloading" if k < 10 else "finished", str(total * k // 10),
                           str(total), "NA", "524288.0", str(10 - k), "NA", "NA"]))
        time.sleep(0.02)
for pp in (["ExtractAudio"] if audio else ["Merger", "FFmpegMetadata", "EmbedThumbnail"]):
    out(f"ETPOS\t{vid}\t{pp}\tstarted")
    out(f"ETPOS\t{vid}\t{pp}\tfinished")
dur = str(info.get("duration") or 2)
ff = shutil.which("ffmpeg")
if ff and os.environ.get("ETERNALTUBE_FALSO_SEM_FFMPEG") != "1":
    if audio:
        cmd = [ff, "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency=440:duration={dur}",
               "-c:a", "flac" if ext == "flac" else "libopus", destino]
    else:
        cmd = [ff, "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=size=64x48:rate=25:duration={dur}",
               "-f", "lavfi", "-i", f"sine=frequency=440:duration={dur}", "-c:v", "libx264", "-preset", "ultrafast",
               "-c:a", "flac", "-metadata", f"purl=https://www.youtube.com/watch?v={vid}", "-shortest", destino]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        open(destino, "wb").write(b"falso")
else:
    open(destino, "wb").write(b"falso")
stem = os.path.splitext(destino)[0]
with open(stem + ".info.json", "w", encoding="utf-8") as f:
    json.dump(dict(info, format_id=fmt_id, formats=[
        {"format_id": "135", "vcodec": "avc1.4D401E", "acodec": "none", "tbr": 838.3},
        {"format_id": "251", "vcodec": "none", "acodec": "opus", "abr": 144.6}]), f, ensure_ascii=False)
try:
    from PIL import Image
    Image.new("RGB", (320, 180), (60, 90, 140)).save(stem + ".webp", "WEBP")
except Exception:
    open(stem + ".jpg", "wb").write(b"\xff\xd8\xff\xe0falso")
for p in prints:
    if p.startswith("after_move:ETFIM\t"):
        out(f"ETFIM\t{vid}\t{destino}")
sys.exit(0)
