# -*- coding: utf-8 -*-
"""EternalTube — a página de arquivo de cada vídeo (sem Qt).

Um HTML autocontido que reconstrói a página do player como ela estava no dia do download:
miniatura original no lugar do player (um clique toca o arquivo baixado, que fica na mesma
pasta), título original, canal com a foto, inscritos, curtidas, visualizações, data de
envio e a descrição completa, com links e marcações de tempo. Ao lado, no lugar das
recomendações, a ficha de preservação: endereço, IDs, data exata, formatos, ficha técnica
do arquivo, SHA-256 e quando/como foi capturado.

A foto do canal e a miniatura vão embutidas (data:), então a página abre sem internet e
não depende de nenhum outro arquivo. Não usa a marca do YouTube: o cabeçalho diz que é
uma cópia de arquivo feita pelo EternalTube. O EternalTube_render tira dela o TIFF.
"""
from __future__ import annotations

import base64
import html
import io
import json
import os
import re
from datetime import datetime, timezone

import EternalTube_core as core
from EternalTube_idioma import _t, atual

ICONE_SVG = """<svg viewBox="0 0 64 64" width="30" height="30" aria-hidden="true"><rect x="1" y="1" width="62" height="62" rx="13" fill="#1d2027"/><rect x="10" y="13" width="44" height="30" rx="5" fill="#14202e" stroke="#4aa3ff" stroke-width="3"/><path d="M27 21 L39 28 L27 35 Z" fill="#ffd43b"/><path d="M12 50 H40" stroke="#ff5c5c" stroke-width="3" stroke-linecap="round"/><circle cx="48" cy="49" r="8" fill="#3ddc84"/><path d="M48 44.5 V52.5 M44.5 49.5 L48 53 L51.5 49.5" stroke="#15171c" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>"""

SVG_CURTIDA = """<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M2 21h3V9H2v12zm19.4-9.3c.4-.6.6-1.3.6-2 0-1.8-1.5-3.2-3.3-3.2h-4.4l.6-3c.1-.6-.1-1.2-.5-1.6L13.7 1 7.6 7.2C7.2 7.6 7 8.1 7 8.6V19c0 1.1.9 2 2 2h8.2c.8 0 1.5-.5 1.8-1.2l2.4-6.2c.1-.3.1-.6.1-.9z" fill="currentColor"/></svg>"""
SVG_ARQUIVO = """<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M12 3v11m0 0l-4.5-4.5M12 14l4.5-4.5M4 17v3h16v-3" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>"""
SVG_VERIFICADO = """<svg viewBox="0 0 24 24" width="14" height="14" aria-label="verificado"><circle cx="12" cy="12" r="10" fill="currentColor"/><path d="M7.5 12.3l3 3 6-6.3" stroke="var(--fundo)" stroke-width="2.2" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>"""

CSS = r"""
:root { --fundo:#ffffff; --texto:#0f0f0f; --apagado:#606060; --caixa:#f2f2f2; --borda:#e5e5e5;
        --link:#065fd4; --pilula:#f2f2f2; --topo:#ffffff; --ficha:#f8f8f8; --mono:#3a3a3a; }
:root.escuro { --fundo:#0f0f0f; --texto:#f1f1f1; --apagado:#aaaaaa; --caixa:#272727; --borda:#3f3f3f;
        --link:#3ea6ff; --pilula:#272727; --topo:#0f0f0f; --ficha:#1b1b1b; --mono:#d0d0d0; }
* { box-sizing: border-box; }
html, body { margin:0; background:var(--fundo); color:var(--texto); }
body { font-family: Roboto, "Segoe UI", Arial, "Noto Sans", sans-serif; font-size:14px; line-height:1.43;
       min-width:1280px; -webkit-font-smoothing:antialiased; }
a { color:var(--link); text-decoration:none; }
a:hover { text-decoration:underline; }
.topo { height:56px; display:flex; align-items:center; gap:16px; padding:0 24px; background:var(--topo);
        border-bottom:1px solid var(--borda); }
.marca { display:flex; align-items:center; gap:8px; min-width:250px; }
.marca b { font-size:18px; letter-spacing:-0.3px; }
.marca small { color:var(--apagado); font-size:12px; border:1px solid var(--borda); border-radius:10px; padding:1px 8px; }
.endereco { flex:1; max-width:640px; margin:0 auto; height:40px; border:1px solid var(--borda); border-radius:20px;
            display:flex; align-items:center; padding:0 16px; color:var(--apagado); font-size:14px;
            overflow:hidden; white-space:nowrap; text-overflow:ellipsis; background:var(--fundo); }
.endereco span { overflow:hidden; text-overflow:ellipsis; }
.capturado { min-width:250px; text-align:right; color:var(--apagado); font-size:12px; line-height:1.3; }
.pagina { display:flex; gap:24px; padding:24px 24px 16px; max-width:1280px; margin:0 auto; }
.principal { width:854px; flex:none; }
.lateral { width:354px; flex:none; }
.player { position:relative; width:854px; height:480px; background:#000; border-radius:12px; overflow:hidden; }
.player img.poster, .player video { position:absolute; inset:0; width:100%; height:100%; object-fit:contain; }
.player .tocar { position:absolute; left:50%; top:50%; width:68px; height:68px; margin:-34px 0 0 -34px;
                 border-radius:50%; background:rgba(15,15,15,.72); border:0; cursor:pointer; }
.player .tocar:after { content:""; position:absolute; left:27px; top:20px; border-style:solid;
                       border-width:14px 0 14px 22px; border-color:transparent transparent transparent #fff; }
.player .barra { position:absolute; left:0; right:0; bottom:0; height:48px;
                 background:linear-gradient(transparent, rgba(0,0,0,.6)); }
.player .barra i { position:absolute; left:12px; right:12px; bottom:40px; height:3px; background:rgba(255,255,255,.3); }
.player .barra span { position:absolute; left:14px; bottom:10px; color:#fff; font-size:13px; }
.player .sem-video { position:absolute; inset:0; display:flex; align-items:center; justify-content:center;
                     color:#aaa; font-size:15px; }
.hashtags { margin-top:12px; font-size:14px; }
.hashtags a { margin-right:6px; }
h1.titulo { font-size:20px; line-height:28px; font-weight:700; margin:12px 0 0; word-wrap:break-word; }
.hashtags + h1.titulo { margin-top:4px; }
.linha-canal { display:flex; align-items:center; margin-top:12px; gap:12px; }
.avatar { width:40px; height:40px; border-radius:50%; object-fit:cover; background:var(--caixa); flex:none; }
.avatar.vazio { display:flex; align-items:center; justify-content:center; font-weight:700; color:var(--apagado); }
.canal-nome { font-size:16px; font-weight:600; line-height:22px; display:flex; align-items:center; gap:4px; }
.canal-nome a { color:var(--texto); }
.canal-nome svg { color:var(--apagado); }
.inscritos { color:var(--apagado); font-size:12px; line-height:18px; }
.acoes { margin-left:auto; display:flex; gap:8px; }
.pilula { background:var(--pilula); border-radius:18px; height:36px; display:flex; align-items:center; gap:6px;
          padding:0 16px; font-size:14px; font-weight:500; color:var(--texto); white-space:nowrap; }
a.pilula:hover { text-decoration:none; filter:brightness(.95); }
.descricao { background:var(--caixa); border-radius:12px; padding:12px; margin-top:12px; }
.descricao .info { font-weight:600; }
.descricao .info span { margin-right:10px; }
.descricao .info .tags a { font-weight:600; margin-left:6px; }
.descricao .texto { white-space:pre-wrap; word-wrap:break-word; margin-top:4px; }
.descricao .vazia { color:var(--apagado); font-style:italic; }
.capitulos { margin-top:16px; }
.capitulos h2, .ficha h2, .nota h2 { font-size:16px; margin:0 0 8px; }
.capitulos ol { margin:0; padding:0; list-style:none; }
.capitulos li { display:flex; gap:12px; padding:6px 0; border-bottom:1px solid var(--borda); }
.capitulos li a { min-width:64px; }
.nota { margin-top:16px; color:var(--apagado); font-size:13px; }
.ficha { background:var(--ficha); border:1px solid var(--borda); border-radius:12px; padding:14px 16px; }
.ficha h2 { display:flex; align-items:center; gap:8px; }
.ficha dl { margin:0; display:grid; grid-template-columns: 112px 1fr; gap:7px 10px; font-size:12.5px; line-height:1.4; }
.ficha dt { color:var(--apagado); }
.ficha dd { margin:0; word-break:break-word; }
.ficha .mono { font-family: Consolas, "Cascadia Mono", "DejaVu Sans Mono", monospace; font-size:11.5px;
               color:var(--mono); word-break:normal; overflow-wrap:anywhere; }
.ficha .hash { word-break:break-all; }
.ficha .tags span { display:inline-block; background:var(--caixa); border-radius:8px; padding:1px 7px; margin:0 4px 4px 0; }
.ficha .sep { grid-column:1 / -1; border-top:1px solid var(--borda); margin:3px 0; }
.miniatura-original { margin-top:16px; }
.miniatura-original img { width:100%; border-radius:8px; display:block; }
.miniatura-original div { color:var(--apagado); font-size:12px; margin-top:4px; }
.rodape { max-width:1232px; margin:8px auto 24px; padding:12px 0 0; border-top:1px solid var(--borda);
          color:var(--apagado); font-size:12px; }
"""

JS = r"""
(function(){
  var p = document.getElementById('player');
  function tocar(t){
    var src = p.getAttribute('data-video');
    if (!src) return;
    var v = p.querySelector('video');
    if (!v) {
      p.innerHTML = '';
      v = document.createElement('video');
      v.controls = true; v.autoplay = true; v.src = src;
      v.onerror = function(){ p.innerHTML = '<div class="sem-video">Este navegador não toca o arquivo. Abra o vídeo pelo botão “Arquivo salvo”.</div>'; };
      p.appendChild(v);
    }
    if (t !== undefined) { try { v.currentTime = t; } catch(e) {} v.play(); }
  }
  var b = p.querySelector('.tocar');
  if (b) b.addEventListener('click', function(){ tocar(); });
  document.querySelectorAll('a.tempo').forEach(function(a){
    a.addEventListener('click', function(ev){ ev.preventDefault(); tocar(parseInt(a.getAttribute('data-t'),10)); window.scrollTo(0,0); });
  });
})();
"""

RE_URL = re.compile(r"https?://[^\s<>\"'）)]+[^\s<>\"'.,;:!?）)]")
RE_TEMPO = re.compile(r"(?<![\d:])((?:\d{1,2}:)?\d{1,2}:\d{2})(?![\d:])")
RE_HASHTAG = re.compile(r"(?<![\w&#])#([^\s#.,;:!?()\[\]{}\"']+)")


def _seg(t: str) -> int:
    partes = [int(x) for x in t.split(":")]
    s = 0
    for p in partes:
        s = s * 60 + p
    return s


def texto_com_links(txt: str) -> str:
    """Escapa o texto e transforma em link: endereços, marcações de tempo (tocam o vídeo
    salvo naquele ponto) e #hashtags (como no YouTube, só destacadas)."""
    if not txt:
        return ""
    padrao = re.compile(f"(?P<url>{RE_URL.pattern})|(?P<tempo>{RE_TEMPO.pattern})|(?P<tag>{RE_HASHTAG.pattern})")
    saida, pos = [], 0
    for m in padrao.finditer(txt):
        saida.append(html.escape(txt[pos:m.start()]))
        bruto = m.group(0)
        if m.group("url"):
            saida.append(f'<a href="{html.escape(bruto, True)}">{html.escape(bruto)}</a>')
        elif m.group("tempo"):
            saida.append(f'<a class="tempo" href="#t={_seg(bruto)}" data-t="{_seg(bruto)}">{html.escape(bruto)}</a>')
        else:
            saida.append(f'<a class="hashtag">{html.escape(bruto)}</a>')
        pos = m.end()
    saida.append(html.escape(txt[pos:]))
    return "".join(saida)


def hashtags_da_descricao(txt: str, maximo=3) -> list[str]:
    vistos = []
    for m in RE_HASHTAG.finditer(txt or ""):
        h = "#" + m.group(1)
        if h.lower() not in [v.lower() for v in vistos]:
            vistos.append(h)
    return vistos[:maximo]


def data_uri(dados: bytes, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(dados).decode('ascii')}"


def dimensoes_de_imagem(dados: bytes):
    try:
        from PIL import Image
        with Image.open(io.BytesIO(dados)) as im:
            return im.size
    except Exception:
        return None


def data_e_hora(iso: str | None) -> str:
    """'2026-12-06T14:30:05-03:00' → '06/12/2026 14:30:05 (UTC-03:00)'."""
    if not iso:
        return "—"
    try:
        q = datetime.fromisoformat(iso)
    except ValueError:
        return iso
    txt = q.strftime("%Y-%m-%d %H:%M:%S" if atual() == "en" else "%d/%m/%Y %H:%M:%S")
    if q.tzinfo:
        z = q.strftime("%z")
        txt += f" (UTC{z[:3]}:{z[3:]})"
    return txt


def _quando_publicado(info: dict) -> str:
    ts = info.get("timestamp") or info.get("release_timestamp")
    if ts:
        d = datetime.fromtimestamp(int(ts), tz=timezone.utc)
        return _t("{d:%d/%m/%Y} às {d:%H:%M} (UTC)", d=d)
    return core.data_br(info.get("upload_date"))


def _frase_da_data(info: dict) -> str:
    data = core.data_curta(info.get("upload_date"))
    ls = info.get("live_status")
    if ls in ("was_live", "post_live"):
        return _t("Transmitido ao vivo em {data}", data=data)
    if info.get("was_live"):
        return _t("Transmitido ao vivo em {data}", data=data)
    return data


def _nomes_codec(c: str | None) -> str:
    return {"h264": "H.264", "hevc": "H.265/HEVC", "vp9": "VP9", "av1": "AV1", "vp8": "VP8",
            "opus": "Opus", "aac": "AAC", "eac3": "E-AC-3", "ac3": "AC-3", "vorbis": "Vorbis",
            "flac": "FLAC", "mp3": "MP3", "mpeg4": "MPEG-4", "webvtt": "WebVTT", "subrip": "SRT",
            "ass": "ASS"}.get((c or "").lower(), c or "?")


def descricao_tecnica(tec: dict, info: dict, formatos_do_info=True) -> dict:
    """Textos curtos da ficha técnica: vídeo, áudio, legendas, contêiner. Os formatos do
    .info.json só valem para o que o próprio EternalTube baixou (num arquivo que já existia,
    são o que o YouTube oferece hoje, não o que está no arquivo)."""
    out = {}
    req = core.formatos_escolhidos(info) if formatos_do_info else []
    fv = next((f for f in req if f.get("vcodec") not in (None, "none")), None)
    fa = next((f for f in req if f.get("acodec") not in (None, "none")), None)
    if tec.get("video"):
        v = tec["video"][0]
        partes = [_nomes_codec(v.get("codec"))]
        if v.get("perfil"):
            partes[0] += f" ({v['perfil']})"
        if v.get("largura"):
            partes.append(f"{v['largura']}×{v['altura']}")
        if v.get("fps"):
            fps = v["fps"]
            partes.append(_t("{rstrip} qps", rstrip=core.dec(fps, 3).rstrip('0').rstrip(',')))
        if v.get("cor") and v["cor"] in ("smpte2084", "arib-std-b67"):
            partes.append("HDR")
        out["video"] = " · ".join(partes)
    elif formatos_do_info and info.get("vcodec") not in (None, "none"):
        out["video"] = f"{info.get('vcodec')} {info.get('resolution') or ''}".strip()
    if fv:
        out["video"] = (out.get("video", "") + _t(" — formato {get}", get=fv.get('format_id'))
                        + (f", {core.dec(fv['tbr'], 0)} kb/s" if fv.get("tbr") else "")).strip(" —")
    if tec.get("audio"):
        a = tec["audio"][0]
        canais = {1: "mono", 2: _t("estéreo"), 6: "5.1", 8: "7.1"}.get(a.get("canais"), _t("{get} canais", get=a.get('canais')))
        taxa = f"{int(a['taxa']) // 1000} kHz" if a.get("taxa") else ""
        out["audio"] = " · ".join(x for x in (_nomes_codec(a.get("codec")), taxa, canais) if x)
        if len(tec["audio"]) > 1:
            out["audio"] += _t(" (+{len} faixa{v})", len=len(tec['audio']) - 1, v='s' if len(tec['audio']) > 2 else '')
    elif formatos_do_info and info.get("acodec") not in (None, "none"):
        out["audio"] = str(info.get("acodec"))
    if fa:
        out["audio"] = (out.get("audio", "") + _t(" — formato {get}", get=fa.get('format_id'))
                        + (f", {core.dec(fa['abr'] or fa.get('tbr') or 0, 0)} kb/s" if (fa.get("abr") or fa.get("tbr")) else "")).strip(" —")
    if tec.get("legendas"):
        out["legendas"] = ", ".join(sorted({f"{s.get('idioma') or '?'} ({_nomes_codec(s.get('codec'))})"
                                            for s in tec["legendas"]}))
    conteiner = (tec.get("conteiner") or "").split(",")[0]
    out["conteiner"] = {"matroska": "MKV (Matroska)", "mov": "MP4", "ogg": "Ogg", "flac": "FLAC",
                        "webm": "WebM"}.get(conteiner, conteiner.upper() if conteiner else "")
    return out


def montar_html(info: dict, *, arquivo: str | None = None, avatar: tuple[bytes, str] | None = None,
                miniatura: str | None = None, tecnico: dict | None = None, sha256: str | None = None,
                quando: str | None = None, versao_ytdlp: str = "", tema: str = "claro",
                modo: str = "video", canal: dict | None = None, origem: str = "eternaltube",
                data_arquivo: str | None = None, como_reconhecido: str | None = None,
                formatos_incompletos: bool = False, legendas_lado: list | None = None) -> str:
    """HTML completo da página de arquivo. `arquivo` é o vídeo salvo (o player aponta para
    ele pelo nome, relativo à pasta onde o HTML fica)."""
    e = lambda s: html.escape(str(s) if s is not None else "")  # noqa: E731
    tec = tecnico or {}
    vid = info.get("id") or ""
    url = info.get("webpage_url") or core.url_do_video(vid)
    site = core.nome_do_site(info)
    youtube = site == "YouTube"
    titulo = info.get("title") or info.get("fulltitle") or _t("(sem título)")
    canal_nome = info.get("channel") or info.get("uploader") or info.get("series") or (canal or {}).get("nome") \
        or ("?" if youtube else site)
    canal_url = info.get("channel_url") or info.get("uploader_url") or ""
    quando = quando or core.agora_iso()
    quando_txt = data_e_hora(quando)
    existente = origem == "existente"
    # imagens embutidas
    mini_uri, mini_dim, mini_nome = "", None, ""
    if miniatura and os.path.exists(miniatura):
        with open(miniatura, "rb") as f:
            dados = f.read()
        mini_uri = data_uri(dados, core.mime_de_imagem(dados))
        mini_dim = dimensoes_de_imagem(dados)
        mini_nome = os.path.basename(miniatura)
    if avatar:
        avatar_html = f'<img class="avatar" src="{data_uri(*avatar)}" alt="">'
    else:
        avatar_html = f'<div class="avatar vazio">{e(canal_nome[:1].upper())}</div>'
    # player
    duracao = info.get("duration") or tec.get("duracao")
    video_rel = os.path.basename(arquivo) if arquivo else ""
    eh_audio = (modo or "").startswith("audio")
    if mini_uri:
        miolo = (_t("<img class=\"poster\" src=\"{mini_uri}\" alt=\"\"><button class=\"tocar\" "
                    "title=\"Tocar o arquivo salvo\"></button><div class=\"barra\"><i></i><span>0:00 "
                    "/ {e}</span></div>", mini_uri=mini_uri, e=e(core.duracao(duracao))))
    else:
        miolo = _t('<div class="sem-video">(sem miniatura)</div><button class="tocar"></button>')
    player = f'<div class="player" id="player" data-video="{e(video_rel)}">{miolo}</div>'
    # canal
    verificado = SVG_VERIFICADO if info.get("channel_is_verified") else ""
    inscritos = info.get("channel_follower_count") or (canal or {}).get("inscritos")
    inscritos_txt = _t("{inscritos} de inscritos", inscritos=core.curto(inscritos)) if inscritos and inscritos >= 1_000_000 else \
        (_t("{inscritos} inscritos", inscritos=core.curto(inscritos)) if inscritos is not None else "")
    nome_canal_html = f'<a href="{e(canal_url)}">{e(canal_nome)}</a>' if canal_url else e(canal_nome)
    likes = info.get("like_count")
    acoes = []
    if likes is not None:
        acoes.append(_t("<span class=\"pilula\" title=\"{e} curtidas\">{SVG_CURTIDA}{e2}</span>", e=e(core.num(likes)), SVG_CURTIDA=SVG_CURTIDA, e2=e(core.curto(likes))))
    if video_rel:
        acoes.append(_t("<a class=\"pilula\" href=\"{video_rel}\" "
                        "title=\"{video_rel}\">{SVG_ARQUIVO}Arquivo salvo</a>", video_rel=e(video_rel), SVG_ARQUIVO=SVG_ARQUIVO))
    # descrição
    desc = info.get("description") or ""
    tags_topo = hashtags_da_descricao(desc)
    views = info.get("view_count")
    linha_info = []
    if views is not None:
        linha_info.append(_t("{views} visualizaç{v}", views=core.num(views), v=_t('ão') if views == 1 else _t('ões')))
    linha_info.append(_frase_da_data(info))
    texto_desc = texto_com_links(desc) if desc.strip() else _t('<span class="vazia">Sem descrição.</span>')
    # capítulos
    capitulos = ""
    if info.get("chapters"):
        itens = "".join(
            f'<li><a class="tempo" href="#t={int(c.get("start_time") or 0)}" data-t="{int(c.get("start_time") or 0)}">'
            f'{e(core.duracao(c.get("start_time") or 0))}</a><span>{e(c.get("title") or "")}</span></li>'
            for c in info["chapters"])
        capitulos = _t("<section class=\"capitulos\"><h2>Capítulos</h2><ol>{itens}</ol></section>", itens=itens)
    comentarios = info.get("comment_count")
    nota = ""
    if comentarios:
        nota = (_t("<section class=\"nota\"><h2>{e} comentário{v}</h2>Os comentários não foram "
                   "guardados nesta captura (o EternalTube 1.0 guarda o vídeo, a página e os "
                   "metadados).</section>", e=e(core.num(comentarios)), v="s" if comentarios != 1 else ""))
    # ficha de preservação
    d = descricao_tecnica(tec, info, formatos_do_info=origem != "existente")
    linhas = []

    def linha(rotulo, valor, cls=""):
        if valor in (None, "", []):
            return
        linhas.append(f'<dt>{e(rotulo)}</dt><dd class="{cls}">{valor}</dd>')

    def sep():
        linhas.append('<div class="sep"></div>')

    linha(_t("Endereço"), f'<a href="{e(url)}">{e(url)}</a>')
    if not youtube:
        linha("Site", e(site + (f" ({info.get('extractor_key')})" if info.get("extractor_key") else "")))
    linha(_t("ID do vídeo"), e(vid), "mono")
    linha(_t("Canal"), f'{nome_canal_html}' + (f' · {e(info.get("uploader_id"))}' if info.get("uploader_id") else ""))
    linha(_t("ID do canal"), e(info.get("channel_id")), "mono")
    linha(_t("Publicado em"), e(_quando_publicado(info)))
    if duracao:
        linha(_t("Duração"), f"{e(core.duracao(duracao))} ({e(core.num(int(round(float(duracao)))))} s)")
    linha(_t("Categoria"), e(", ".join(info.get("categories") or [])))
    linha(_t("Licença"), e(info.get("license") or (_t("Licença padrão do YouTube") if youtube else "")))
    disp = {"public": _t("público"), "unlisted": _t("não listado"), "private": _t("privado"),
            "needs_auth": _t("exige login"), "subscriber_only": _t("só para membros")}.get(info.get("availability"),
                                                                                    info.get("availability"))
    linha(_t("Visibilidade"), e(disp))
    if info.get("age_limit"):
        linha(_t("Idade mínima"), e(_t("{age_limit} anos", age_limit=info['age_limit'])))
    contagens = []
    if views is not None:
        contagens.append(_t("{views} visualizações", views=core.num(views)))
    if likes is not None:
        contagens.append(_t("{likes} curtidas", likes=core.num(likes)))
    if comentarios is not None:
        contagens.append(_t("{comentarios} comentários", comentarios=core.num(comentarios)))
    if inscritos is not None:
        contagens.append(_t("{inscritos} inscritos no canal", inscritos=core.num(inscritos)))
    linha(_t("No dia do print"), e(" · ".join(contagens)))
    tags = info.get("tags") or []
    if tags:
        linha("Tags", '<span class="tags">' + "".join(f"<span>{e(t)}</span>" for t in tags) + "</span>")
    sep()
    if arquivo:
        linha(_t("Arquivo salvo"), e(os.path.basename(arquivo)), "mono")
    linha(_t("Contêiner"), e(d.get("conteiner")) + (f" · {e(core.tamanho(tec.get('tamanho')))}" if tec.get("tamanho") else ""))
    linha(_t("Vídeo"), e(d.get("video")))
    linha(_t("Áudio"), e(d.get("audio")))
    leg = d.get("legendas") or ""
    if legendas_lado:
        ao_lado = ", ".join(f"{x['idioma']}{_t(' (automática)') if x.get('automatica') else ''}" for x in legendas_lado)
        leg = (_t("{leg} no arquivo · ", leg=leg) if leg else "") + _t("ao lado: {ao_lado}", ao_lado=ao_lado)
    linha(_t("Legendas"), e(leg))
    if existente:
        linha(_t("Origem do arquivo"), e(_t("já estava na pasta (baixado antes, por outro programa)")
                                     + (_t("; reconhecido {como_reconhecido}", como_reconhecido=como_reconhecido) if como_reconhecido else "")))
        melhor = core.melhor_formato_hoje(info)
        if melhor:
            partes = []
            if melhor.get("altura"):
                partes.append(f"{melhor['largura']}×{melhor['altura']}")
            if melhor.get("vcodec"):
                partes.append(_nomes_codec(str(melhor["vcodec"]).split(".")[0].replace("avc1", "h264")
                                           .replace("av01", "av1").replace("vp09", "vp9")))
            if melhor.get("acodec"):
                partes.append(_nomes_codec(str(melhor["acodec"]).split(".")[0].replace("mp4a", "aac")))
            texto = " · ".join(partes) + _t(" (formatos {formatos})", formatos=melhor['formatos'])
            meu = (tec.get("video") or [{}])[0].get("altura")
            if melhor.get("altura") and meu:
                if meu < melhor["altura"]:
                    texto += _t(" — o YouTube tem resolução maior que a do arquivo ({meu}p)", meu=meu)
                else:
                    texto += _t(" — o arquivo já tem a maior resolução disponível")
            if formatos_incompletos:
                texto += _t(" (lista de formatos talvez incompleta: o yt-dlp não resolveu o desafio do YouTube)")
            linha(_t("Melhor no YouTube hoje"), e(texto))
    elif not eh_audio:
        linha(_t("Como"), e(_t("melhor vídeo e melhor áudio originais, juntados sem recodificar")))
    if mini_nome:
        linha(_t("Miniatura"), e(mini_nome) + (f" · {mini_dim[0]}×{mini_dim[1]}" if mini_dim else ""), "mono")
    linha("SHA-256", e(sha256), "mono hash")
    sep()
    linha(_t("Data do print"), e(quando_txt))
    if existente:
        linha(_t("Arquivo salvo em"), e(_t("{data_arquivo} (data do arquivo no disco)", data_arquivo=data_e_hora(data_arquivo)) if data_arquivo else "—"))
    else:
        linha(_t("Arquivo salvo em"), e(_t("{quando_txt} (baixado pelo EternalTube)", quando_txt=quando_txt)))
    ferramentas = f"{core.PROGRAMA} {core.VERSAO}" + (f" · yt-dlp {e(versao_ytdlp)}" if versao_ytdlp else "")
    linha(_t("Ferramentas"), ferramentas)
    ficha = (_t("<section class=\"ficha\"><h2>{replace}Ficha de "
                "preservação</h2><dl>{linhas}</dl></section>", replace=ICONE_SVG.replace("30", "20"), linhas="".join(linhas)))
    mini_lateral = ""
    if mini_uri:
        mini_lateral = (_t("<section class=\"miniatura-original\"><img src=\"{mini_uri}\" "
                           "alt=\"\"><div>Miniatura original{v}</div></section>", mini_uri=mini_uri, v=f" ({mini_dim[0]}×{mini_dim[1]})" if mini_dim else ""))
    dados = {
        "programa": f"{core.PROGRAMA} {core.VERSAO}", "data_do_print": quando, "url": url, "id": vid,
        "origem": origem, "arquivo_salvo_em": data_arquivo if existente else quando,
        "titulo": titulo, "canal": canal_nome, "canal_id": info.get("channel_id"),
        "data_de_envio": info.get("upload_date"), "timestamp": info.get("timestamp"),
        "duracao": duracao, "visualizacoes": views, "curtidas": likes, "comentarios": comentarios,
        "arquivo": video_rel, "sha256": sha256, "yt_dlp": versao_ytdlp,
    }
    dados_json = json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")
    tags_html = ""
    if tags_topo:
        tags_html = '<div class="hashtags">' + "".join(f'<a class="hashtag">{e(t)}</a>' for t in tags_topo) + "</div>"
    classe_tema = ' class="escuro"' if tema == "escuro" else ""
    return _t("<!DOCTYPE html>\n<html lang=\"pt-BR\"{classe_tema}>\n<head>\n<meta charset=\"utf-8\">\n"
              "<meta name=\"viewport\" content=\"width=1280\">\n<meta name=\"generator\" "
              "content=\"{PROGRAMA} {VERSAO}\">\n<title>{titulo} — {canal_nome} (cópia de "
              "arquivo)</title>\n<style>{CSS}</style>\n<script type=\"application/json\" "
              "id=\"dados-eternaltube\">{dados_json}</script>\n</head>\n<body>\n<header "
              "class=\"topo\">\n  <div class=\"marca\">{ICONE_SVG}<b>EternalTube</b><small>cópia de "
              "arquivo</small></div>\n  <div class=\"endereco\" "
              "title=\"{url}\"><span>{url}</span></div>\n  <div class=\"capturado\">Data do "
              "print<br>{quando_txt}</div>\n</header>\n<main class=\"pagina\">\n  <div "
              "class=\"principal\">\n    {player}\n    {tags_html}\n    <h1 "
              "class=\"titulo\">{titulo}</h1>\n    <div class=\"linha-canal\">\n      "
              "{avatar_html}\n      <div><div "
              "class=\"canal-nome\">{nome_canal_html}{verificado}</div><div "
              "class=\"inscritos\">{inscritos_txt}</div></div>\n      <div "
              "class=\"acoes\">{acoes}</div>\n    </div>\n    <section class=\"descricao\">\n      <div "
              "class=\"info\">{join}</div>\n      <div class=\"texto\">{texto_desc}</div>\n    "
              "</section>\n    {capitulos}\n    {nota}\n  </div>\n  <aside class=\"lateral\">\n    "
              "{ficha}\n    {mini_lateral}\n  </aside>\n</main>\n<footer class=\"rodape\">Reconstrução "
              "da página do vídeo feita pelo {PROGRAMA} {VERSAO} a partir dos metadados\n"
              "originais (yt-dlp) no dia do print. Não é uma página do {site}: é um registro de "
              "preservação, guardado junto do vídeo,\ndo <code>.info.json</code> completo e da "
              "lista SHA-256.</footer>\n<script>{JS}</script>\n</body>\n</html>\n", classe_tema=classe_tema, PROGRAMA=e(core.PROGRAMA), VERSAO=e(core.VERSAO), titulo=e(titulo), canal_nome=e(canal_nome), CSS=CSS, dados_json=dados_json, ICONE_SVG=ICONE_SVG, url=e(url), quando_txt=e(quando_txt), player=player, tags_html=tags_html, avatar_html=avatar_html, nome_canal_html=nome_canal_html, verificado=verificado, inscritos_txt=e(inscritos_txt), acoes=''.join(acoes), join=''.join(f'<span>{e(x)}</span>' for x in linha_info), texto_desc=texto_desc, capitulos=capitulos, nota=nota, ficha=ficha, mini_lateral=mini_lateral, site=e(site), JS=JS)


def escrever_html(destino: str, conteudo: str):
    core._gravar_atomico(core.Path(destino), conteudo.encode("utf-8"))
    return destino


def depois_do_download(cfg, motor, banco, arquivo: str, vid: str, modo: str, ao_etapa=None,
                       parar=None) -> dict:
    """Roda fora da janela, logo depois do yt-dlp: lê o .info.json, garante a foto do canal,
    mede o arquivo (ffprobe), calcula o SHA-256 e escreve a página HTML. Devolve o que a
    janela precisa para tirar o TIFF e fechar o pacote."""
    etapa = ao_etapa or (lambda t: None)
    info = core.ler_info_json(arquivo, vid) or {"id": vid, "webpage_url": core.url_do_video(vid)}
    lado = core.legendas_do_pacote(arquivo, info)
    core.guardar_detalhes(banco, core.resumo_de_info(info))
    cid = info.get("channel_id")
    avatar = None
    if cid:
        etapa(_t("Guardando a foto do canal…"))
        try:
            core.info_do_canal(motor, banco, cid, parar=parar)
            avatar = core.baixar_avatar(banco, cid)
        except core.ErroEternalTube:
            avatar = None
    etapa(_t("Lendo a ficha técnica do arquivo…"))
    tec = core.tecnico_do_arquivo(motor, arquivo)
    etapa(_t("Calculando o SHA-256 do arquivo…"))
    hashes = {arquivo: core.sha256_de(arquivo, parar=parar)}
    quando = core.agora_iso()
    saida = {"arquivo": arquivo, "id": vid, "info": info, "hashes": hashes, "quando": quando,
             "html": None, "tiff": None, "modo": modo, "canal_id": cid}
    if cfg.get("pagina", True):
        etapa(_t("Montando a página de arquivo…"))
        canal = banco.canal(cid) if cid else None
        h = montar_html(info, arquivo=arquivo, avatar=avatar,
                        miniatura=core.miniatura_do_pacote(arquivo, vid), tecnico=tec,
                        sha256=hashes[arquivo], quando=quando, versao_ytdlp=motor.versao(),
                        tema=cfg.get("tema_pagina", "claro"), modo=modo,
                        canal=dict(canal) if canal else None, legendas_lado=lado)
        base = os.path.splitext(arquivo)[0]
        saida["html"] = escrever_html(base + ".html", h)
        saida["tiff"] = base + ".tiff"
        saida["descricao_tiff"] = resumo_para_tiff(info, quando, hashes[arquivo])
    return saida


COMO_RECONHECIDO = {"titulo": _t("pelo título e pela duração"), "id_no_nome": _t("pelo [ID] no nome"),
                    "info_json": _t("pelo .info.json ao lado"), "metadados": _t("pelo endereço gravado no arquivo"),
                    "titulo_duracao_diferente": _t("pelo título (a duração não bate)"), "eternaltube": "",
                    "pagina": "", "manual": _t("à mão")}


def pagina_de_arquivo_existente(cfg, motor, banco, arquivo: str, vid: str, ao_etapa=None, parar=None,
                                como: str | None = None) -> dict:
    """Print da página para um vídeo que JÁ ESTÁ na pasta (baixado pelo Stacher7, pelo yt-dlp
    ou pelo próprio EternalTube): lê agora no YouTube o .info.json e a miniatura (sem baixar o
    vídeo de novo), monta o HTML com a data do print e a data do arquivo, e deixa tudo ao
    lado do arquivo: '<nome>.html/.tiff/.info.json/.webp/.sha256'. Um print novo de um vídeo
    que já tem página ganha ' - print AAAA-MM-DD' no nome: os anteriores ficam."""
    etapa = ao_etapa or (lambda t: None)
    if not os.path.exists(arquivo):
        raise core.ErroEternalTube(_t("O arquivo não existe mais:\n{arquivo}", arquivo=arquivo))
    agora = datetime.now().astimezone()
    base = core.base_livre_para_print(arquivo, agora)
    pasta = os.path.dirname(arquivo)
    etapa(_t("Lendo os dados do vídeo no YouTube…"))
    meta = core.metadados_para_pagina(motor, vid, pasta, os.path.basename(base), parar=parar)
    with open(meta["info"], encoding="utf-8") as f:
        info = json.load(f)
    core.guardar_detalhes(banco, core.resumo_de_info(info))
    cid = info.get("channel_id")
    avatar = None
    if cid:
        etapa(_t("Guardando a foto do canal…"))
        try:
            core.info_do_canal(motor, banco, cid, parar=parar)
            avatar = core.baixar_avatar(banco, cid)
        except core.ErroEternalTube:
            avatar = None
    etapa(_t("Lendo a ficha técnica do arquivo…"))
    tec = core.tecnico_do_arquivo(motor, arquivo)
    etapa(_t("Calculando o SHA-256 do arquivo…"))
    hashes = {arquivo: core.sha256_de(arquivo, parar=parar)}
    data_arquivo = datetime.fromtimestamp(os.path.getmtime(arquivo)).astimezone().isoformat(timespec="seconds")
    if como is None:
        r = banco.um("SELECT como FROM ligacoes WHERE video_id=? AND caminho=?", (vid, arquivo))
        como = r["como"] if r else None
    quando = agora.isoformat(timespec="seconds")
    etapa(_t("Montando a página…"))
    canal = banco.canal(cid) if cid else None
    h = montar_html(info, arquivo=arquivo, avatar=avatar, miniatura=meta["miniatura"], tecnico=tec,
                    sha256=hashes[arquivo], quando=quando, versao_ytdlp=motor.versao(),
                    tema=cfg.get("tema_pagina", "claro"), modo="video" if tec.get("video") else "audio_original",
                    canal=dict(canal) if canal else None, origem="existente", data_arquivo=data_arquivo,
                    como_reconhecido=COMO_RECONHECIDO.get(como or "", None) or None,
                    formatos_incompletos=meta["formatos_incompletos"],
                    legendas_lado=core.legendas_do_pacote(arquivo, info))
    return {"arquivo": arquivo, "id": vid, "info": info, "hashes": hashes, "quando": quando,
            "html": escrever_html(base + ".html", h), "tiff": base + ".tiff",
            "descricao_tiff": resumo_para_tiff(info, quando, hashes[arquivo]), "modo": "pagina",
            "canal_id": cid, "existente": True, "base": base,
            "extras": [meta["info"], meta["miniatura"]]}


def fechar_pacote(cfg, banco, pacote: dict, tiff_ok: bool) -> dict:
    """Depois do TIFF: lista SHA-256 de tudo, registro no banco e a pasta _canal."""
    arquivo, vid = pacote["arquivo"], pacote["id"]
    if pacote.get("existente"):
        arquivos = [arquivo] + list(pacote.get("extras") or []) + [pacote.get("html")] + \
            ([pacote.get("tiff")] if tiff_ok else [])
        pacote["sha256_lista"] = core.escrever_lista_sha256_de(pacote["base"] + ".sha256", arquivos,
                                                               pacote.get("hashes"))
        core.registrar_pagina(banco, vid, arquivo, pacote.get("html"), pacote.get("tiff") if tiff_ok else None)
        return pacote
    lista = core.escrever_lista_sha256(arquivo, vid, pacote.get("hashes"))
    core.registrar_download(banco, vid, arquivo, pacote.get("modo"), pacote.get("html"),
                            pacote.get("tiff") if tiff_ok else None, pacote["hashes"].get(arquivo))
    if pacote.get("canal_id"):
        core.guardar_canal_no_pacote(cfg, banco, pacote["canal_id"], arquivo)
    pacote["sha256_lista"] = lista
    return pacote


def resumo_para_tiff(info: dict, quando: str, sha256: str | None) -> str:
    """Texto curto para a etiqueta ImageDescription do TIFF."""
    return json.dumps({
        "fonte": info.get("webpage_url") or core.url_do_video(info.get("id") or ""),
        "titulo": info.get("title"), "canal": info.get("channel") or info.get("uploader"),
        "canal_id": info.get("channel_id"), "data_de_envio": info.get("upload_date"),
        "data_do_print": quando, "sha256_do_video": sha256,
        "programa": f"{core.PROGRAMA} {core.VERSAO}",
    }, ensure_ascii=False)
