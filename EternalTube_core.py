# -*- coding: utf-8 -*-
"""EternalTube — núcleo (sem Qt).

Baixa vídeos do YouTube na maior qualidade que o site entrega, SEM recodificar: o yt-dlp
pega o melhor vídeo e o melhor áudio originais e o FFmpeg só os junta num MKV (cópia
de fluxos, bit a bit). Junto de cada vídeo ficam os metadados completos (.info.json),
a miniatura original, as legendas, uma lista SHA-256 dos arquivos e a página de arquivo
(HTML + TIFF, ver EternalTube_pagina / EternalTube_render).

E acompanha quanto de cada canal — ou de uma pesquisa dentro do canal ("Xmal
Deutschland" no TravisBickle1963) — já foi salvo, reconhecendo também os vídeos baixados
antes por outros programas (Stacher7, yt-dlp puro…): pelo [ID] no nome, pelo .info.json
ao lado, pelo endereço gravado nos metadados do arquivo ou pelo título + duração.

O yt-dlp roda como processo separado (o módulo do Python, o yt-dlp.exe oficial ou o do
PATH): assim ele pode ser atualizado sem refazer o programa — o YouTube muda toda hora.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
import sys
import threading
import time
import unicodedata
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from EternalTube_idioma import VIRGULA, _t, atual

VERSAO = "1.4"
PROGRAMA = "EternalTube"

PASTA_DADOS = Path(os.environ.get("ETERNALTUBE_DADOS") or (Path.home() / ".eternaltube"))
PASTA_BIN = PASTA_DADOS / "bin"
WINDOWS = os.name == "nt"
EXE = ".exe" if WINDOWS else ""

EXT_VIDEO = {".mkv", ".mp4", ".webm", ".mov", ".avi", ".flv", ".m4v", ".ts", ".3gp", ".mpg", ".mpeg", ".wmv"}
EXT_AUDIO = {".flac", ".opus", ".m4a", ".mp3", ".ogg", ".oga", ".wav", ".mka", ".aac", ".wma", ".alac", ".aiff"}
RE_ID = r"[0-9A-Za-z_-]{11}"
RE_ID_COLCHETES = re.compile(r"\[(" + RE_ID + r")\]")
RE_ID_FIM_ANTIGO = re.compile(r"-(" + RE_ID + r")$")       # "título-ID" (youtube-dl antigo)
RE_URL_VIDEO = re.compile(r"(?:youtube\.com/(?:watch\?(?:[^ \"'<>]*?&)?v=|shorts/|live/|embed/)|youtu\.be/)(" + RE_ID + r")")
RE_ID_SOZINHO = re.compile(r"^" + RE_ID + r"$")
RE_CANAL_UC = re.compile(r"^UC[0-9A-Za-z_-]{22}$")

ABAS_DO_CANAL = ("videos", "shorts", "streams")
NOME_ABA = {"videos": _t("Vídeos"), "shorts": "Shorts", "streams": _t("Ao vivo")}

# Modos de download
MODOS = {
    "video": _t("Vídeo na maior qualidade (MKV, sem recodificar)"),
    "audio_original": _t("Só o áudio original (sem recodificar)"),
    "audio_flac": _t("Só o áudio, em FLAC (decodificado, sem perda adicional)"),
}

CONFIG_PADRAO = {
    "pasta": str(Path.home() / ("Videos" if WINDOWS else _t("Vídeos")) / "EternalTube"),
    "pastas_extras": [],          # outras pastas onde procurar vídeos já baixados
    "pasta_por_video": True,      # cada vídeo numa pasta própria (pacote de arquivo)
    "modo": "video",
    "pagina": True,               # gerar a página de arquivo (HTML + TIFF)
    "tema_pagina": "claro",
    "legendas": "enviadas",       # (1.3) "nenhuma", "enviadas" ou "automaticas" (1.0–1.2: True/False)
    "ytdlp": "",                  # caminho escolhido à mão (vazio = automático)
    "remoto_ejs": False,          # deixar o yt-dlp buscar o resolvedor de desafios no GitHub
    "simultaneos": 1,
    "cookies": "",                # "", "waterfox", "firefox", "edge", "chrome", "brave", "arquivo" (1.1.1)
    "cookies_arquivo": "",        # cookies.txt (formato Netscape), quando cookies = "arquivo"
    "ambario": True,              # (1.2) mandar os vídeos (os baixados e os que já estão nas pastas) para o Ambário
    "proxy": "",                  # (1.3) socks5://… ou http://… (VPN/proxy só para o yt-dlp); vazio = conexão normal
    "proxy_so_verificacao": False,  # (1.3) usar o proxy só na verificação do país (--geo-verification-proxy)
}

# (1.3) Legendas
LEGENDAS = {
    "nenhuma": _t("Sem legendas"),
    "enviadas": _t("Legendas enviadas"),
    "automaticas": _t("Legendas enviadas + automáticas"),
}


class ErroEternalTube(Exception):
    """Erro com mensagem já pronta para a pessoa ler."""


# ════════════════════════════════════════════════════════════════════════════
# Configuração
# ════════════════════════════════════════════════════════════════════════════
def _gravar_atomico(caminho: Path, dados: bytes):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    tmp = caminho.with_name(caminho.name + ".tmp")
    with open(tmp, "wb") as f:
        f.write(dados)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, caminho)


class Config(dict):
    def __init__(self, caminho: Path | None = None):
        super().__init__(CONFIG_PADRAO)
        self.caminho = Path(caminho or (PASTA_DADOS / "config.json"))
        try:
            with open(self.caminho, encoding="utf-8") as f:
                dados = json.load(f)
            if isinstance(dados, dict):
                self.update({k: v for k, v in dados.items() if k in CONFIG_PADRAO})
        except (OSError, ValueError):
            pass
        # 1.0–1.2 guardavam as legendas como sim/não
        if self.get("legendas") is True or self.get("legendas") not in LEGENDAS and self.get("legendas"):
            self["legendas"] = "enviadas"
        elif not self.get("legendas"):
            self["legendas"] = "nenhuma"

    def salvar(self):
        _gravar_atomico(self.caminho, json.dumps(dict(self), ensure_ascii=False, indent=2).encode("utf-8"))


# ════════════════════════════════════════════════════════════════════════════
# Textos: chaves de comparação, busca aproximada, formatação em português
# ════════════════════════════════════════════════════════════════════════════
_TROCAS_YTDLP = {"\u29f8": "/", "\u29f9": "\\"}     # ⧸ ⧹ (o resto o NFKC desfaz: ＂＊：＜＞？｜)


def sem_acentos(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def chave_titulo(s: str) -> str:
    """Chave para reconhecer um arquivo pelo título: desfaz as trocas que o yt-dlp faz no
    nome do arquivo (⧸ ： ＂ ｜ ？ ＊ …, 12:34 → 12_34), ignora maiúsculas, acentos,
    espaços e pontuação. 'Xmal Deutchland Live Bremen Schlachthof 13⧸10⧸85.mkv' e o
    título 'Xmal Deutchland Live Bremen Schlachthof 13/10/85' dão a mesma chave."""
    if not s:
        return ""
    s = "".join(_TROCAS_YTDLP.get(c, c) for c in s)
    s = unicodedata.normalize("NFKC", s)
    s = sem_acentos(s).casefold()
    return "".join(c for c in s if c.isalnum())


def chave_busca(s: str) -> str:
    return chave_titulo(s)


def distancia_em_trecho(padrao: str, texto: str) -> int:
    """Menor distância de edição entre `padrao` e qualquer trecho de `texto` (Sellers)."""
    m = len(padrao)
    if m == 0:
        return 0
    ant = list(range(m + 1))
    melhor = ant[m]
    for c in texto:
        atual = [0] * (m + 1)
        for i in range(1, m + 1):
            atual[i] = min(ant[i - 1] + (padrao[i - 1] != c), ant[i] + 1, atual[i - 1] + 1)
        if atual[m] < melhor:
            melhor = atual[m]
            if melhor == 0:
                break
        ant = atual
    return melhor


def tolerancia(q: str) -> int:
    n = len(q)
    return 0 if n < 6 else 1 if n < 12 else 2


def _trigramas(s: str) -> set:
    return {s[i:i + 3] for i in range(len(s) - 2)}


def alternativas_do_termo(termo: str) -> list[str]:
    """'Xmal Deutschland; X-Mal' → ['xmaldeutschland', 'xmal'] (; ou | separam)."""
    return [k for k in (chave_busca(p) for p in re.split(r"[;|]", termo or "")) if k]


def casa_termo(titulo: str, termo_ou_alts) -> str | None:
    """None se o título não casa; 'exato' se contém o termo; 'parecido' se casa com até 1–2
    letras de diferença (Xmal Deutchland × Xmal Deutschland, X-Mal × Xmal)."""
    alts = termo_ou_alts if isinstance(termo_ou_alts, list) else alternativas_do_termo(termo_ou_alts)
    if not alts:
        return "exato"
    t = chave_busca(titulo)
    for q in alts:
        if q in t:
            return "exato"
    for q in alts:
        k = tolerancia(q)
        if not k or len(t) < len(q) - k:
            continue
        tq = _trigramas(q)
        # cada letra trocada estraga no máximo 3 trigramas: filtro barato antes da conta cheia
        if tq and len(tq & _trigramas(t)) < len(tq) - 3 * k:
            continue
        if distancia_em_trecho(q, t) <= k:
            return "parecido"
    return None


MESES = [_t("jan."), _t("fev."), _t("mar."), _t("abr."), _t("mai."), _t("jun."), _t("jul."), _t("ago."), _t("set."), _t("out."), _t("nov."), _t("dez.")]


_MILHAR = "." if VIRGULA == "," else ","      # 1.234,5 em português; 1,234.5 em inglês


def num(n) -> str:
    if n is None:
        return "—"
    return f"{int(n):,}".replace(",", _MILHAR)


def dec(x, casas=1) -> str:
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", VIRGULA).replace("X", _MILHAR)


def curto(n) -> str:
    """46001 → '46 mil'; 1248 → '1,2 mil'; 37100 → '37,1 mil'; 2_300_000 → '2,3 mi'."""
    if n is None:
        return "—"
    n = int(n)
    for div, suf in ((1_000_000_000, _t(" bi")), (1_000_000, _t(" mi")), (1_000, _t(" mil"))):
        if n >= div:
            v = n / div
            if v >= 100:
                return f"{int(v)}{suf}"
            v = int(v * 10) / 10            # o YouTube corta, não arredonda
            return f"{dec(v, 1).rstrip('0').rstrip(VIRGULA)}{suf}"
    return str(n)


def data_curta(yyyymmdd: str | None) -> str:
    """'20160215' → '15 de fev. de 2016' (como o YouTube mostra)."""
    if not yyyymmdd or len(yyyymmdd) != 8 or not yyyymmdd.isdigit():
        return "—"
    a, m, d = int(yyyymmdd[:4]), int(yyyymmdd[4:6]), int(yyyymmdd[6:])
    return _t("{d} de {MESES} de {a}", d=d, MESES=MESES[m - 1], a=a)


def data_br(yyyymmdd: str | None) -> str:
    if not yyyymmdd or len(yyyymmdd) != 8:
        return "—"
    if atual() == "en":
        return f"{yyyymmdd[:4]}-{yyyymmdd[4:6]}-{yyyymmdd[6:]}"
    return f"{yyyymmdd[6:]}/{yyyymmdd[4:6]}/{yyyymmdd[:4]}"


def ts_para_data(ts) -> str | None:
    if ts is None:
        return None
    try:
        return datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y%m%d")
    except (OverflowError, OSError, ValueError):
        return None


def duracao(seg) -> str:
    """4537 → '1:15:37'; 236 → '3:56'."""
    if seg is None:
        return "—"
    seg = int(round(float(seg)))
    h, r = divmod(seg, 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def duracao_longa(seg) -> str:
    """36720 → '10 h 12 min'."""
    seg = int(round(float(seg or 0)))
    h, r = divmod(seg, 3600)
    m = r // 60
    if h:
        return f"{h} h {m:02d} min"
    return f"{m} min" if m else f"{seg} s"


def tamanho(b) -> str:
    if b is None:
        return "—"
    b = float(b)
    for unid in ("B", "KB", "MB", "GB", "TB"):
        if b < 1024 or unid == "TB":
            return f"{dec(b, 0 if unid == 'B' else 1)} {unid}"
        b /= 1024
    return "—"


def agora_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def nome_de_arquivo(s: str, limite=80) -> str:
    """Nome seguro no Windows (para pastas que o EternalTube cria por conta própria)."""
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", s or "").strip().rstrip(". ")
    return (s[:limite].rstrip(". ") or "_")


# ════════════════════════════════════════════════════════════════════════════
# Endereços do YouTube
# ════════════════════════════════════════════════════════════════════════════
def id_do_video(texto: str) -> str | None:
    if not texto:
        return None
    texto = texto.strip()
    m = RE_URL_VIDEO.search(texto)
    if m:
        return m.group(1)
    if RE_ID_SOZINHO.match(texto):
        return texto
    return None


def url_do_video(vid: str) -> str:
    return f"https://www.youtube.com/watch?v={vid}"


RE_YOUTUBE = re.compile(r"^(?:https?://)?(?:[a-z0-9-]+\.)*(?:youtube\.com|youtu\.be|youtube-nocookie\.com)(?:[/:?#]|$)", re.I)


def eh_youtube(texto: str) -> bool:
    """Falso só para um link http(s) de outro site; IDs, @canais e links do YouTube são YouTube."""
    t = (texto or "").strip()
    return not (re.match(r"https?://", t, re.I) and not RE_YOUTUBE.match(t))


def tipo_de_endereco(texto: str) -> str:
    """'video', 'playlist', 'canal', 'outro' (link de outro site: BBC iPlayer, Vimeo… — o yt-dlp
    reconhece mais de 1.800) ou ''."""
    t = (texto or "").strip()
    if not t:
        return ""
    if re.match(r"https?://", t, re.I) and not RE_YOUTUBE.match(t):
        return "outro"
    if "/playlist" in t:
        return "playlist"
    if id_do_video(t):
        return "video"                # vídeo dentro de uma playlist (&list=): só o vídeo
    if re.search(r"[?&]list=", t):
        return "playlist"
    if t.startswith("@") or RE_CANAL_UC.match(t) or re.search(r"youtube\.com/(@|channel/|c/|user/)", t):
        return "canal"
    return ""


def base_do_canal(texto: str) -> str:
    """'@TravisBickle1963', 'https://www.youtube.com/@TravisBickle1963/videos', 'UCM7z…'
    → 'https://www.youtube.com/@TravisBickle1963' (sem a aba)."""
    t = (texto or "").strip()
    if not t:
        raise ErroEternalTube(_t("Escreva o endereço do canal (ou o @nome dele)."))
    if t.startswith("@"):
        return "https://www.youtube.com/" + t.split("/")[0]
    if RE_CANAL_UC.match(t):
        return "https://www.youtube.com/channel/" + t
    if not re.match(r"https?://", t):
        t = "https://" + t
    m = re.match(r"(https?://(?:www\.|m\.)?youtube\.com/(?:@[^/?#]+|channel/[^/?#]+|c/[^/?#]+|user/[^/?#]+))", t)
    if not m:
        raise ErroEternalTube(_t("Isso não parece o endereço de um canal do YouTube.\n"
                              "Exemplos: https://www.youtube.com/@TravisBickle1963  ou  @TravisBickle1963"))
    return m.group(1).replace("://m.", "://www.").replace("://youtube.com", "://www.youtube.com")


# ════════════════════════════════════════════════════════════════════════════
# Motor: o yt-dlp, o JavaScript que ele precisa para o YouTube e o FFmpeg
# ════════════════════════════════════════════════════════════════════════════
# ── Cookies do navegador (1.1.1) ────────────────────────────────────────────
# Quando o YouTube marca o endereço de internet ("Sign in to confirm you're not a bot"), o
# yt-dlp só volta a funcionar com os cookies de um navegador em que a pessoa entrou no YouTube.
NAVEGADORES = {
    "": _t("Sem cookies"),
    "waterfox": _t("Cookies do Waterfox"),
    "firefox": _t("Cookies do Firefox"),
    "edge": _t("Cookies do Edge"),
    "chrome": _t("Cookies do Chrome"),
    "brave": _t("Cookies do Brave"),
    "arquivo": _t("Arquivo cookies.txt…"),
}


def perfil_waterfox() -> str | None:
    """O Waterfox é um Firefox com outra pasta: o perfil usado por último (o que tem o
    cookies.sqlite mais recente) em %APPDATA%\\Waterfox\\Profiles (Linux: ~/.waterfox)."""
    bases = []
    if os.environ.get("APPDATA"):
        bases.append(Path(os.environ["APPDATA"]) / "Waterfox" / "Profiles")
    bases += [Path.home() / "AppData" / "Roaming" / "Waterfox" / "Profiles", Path.home() / ".waterfox"]
    achados = []
    for b in bases:
        if b.is_dir():
            for p in b.iterdir():
                c = p / "cookies.sqlite"
                if c.is_file():
                    achados.append((c.stat().st_mtime, str(p)))
    return max(achados)[1] if achados else None


def args_de_cookies(cfg) -> list[str]:
    escolha = (cfg.get("cookies") or "").strip()
    if not escolha:
        return []
    if escolha == "arquivo":
        arq = cfg.get("cookies_arquivo") or ""
        return ["--cookies", arq] if arq and os.path.exists(arq) else []
    if escolha == "waterfox":
        perfil = perfil_waterfox()
        return ["--cookies-from-browser", f"firefox:{perfil}"] if perfil else []
    return ["--cookies-from-browser", escolha]


# ── Rede: VPN / proxy só para o yt-dlp (1.3) ────────────────────────────────
# Uma VPN que é EXTENSÃO do navegador só desvia o tráfego do próprio navegador: o yt-dlp sai pela
# conexão normal (do Brasil) e o site responde "not available from your location". Ou a VPN cobre o
# computador inteiro (o aplicativo da VPN, não a extensão), ou o yt-dlp recebe o proxy da VPN aqui.
def normalizar_proxy(texto: str) -> str:
    t = (texto or "").strip()
    if t and "://" not in t:
        t = "http://" + t                      # "host:porta" → http://host:porta (como o navegador)
    return t


def args_de_rede(cfg) -> list[str]:
    p = normalizar_proxy(cfg.get("proxy") if cfg else "")
    if not p:
        return []
    return ["--geo-verification-proxy" if cfg.get("proxy_so_verificacao") else "--proxy", p]


def esconder_senha(proxy: str) -> str:
    """socks5://usuario:senha@host:1080 → socks5://usuario:•••@host:1080 (para o registro)."""
    return re.sub(r"(://[^:/@]+:)[^@/]+@", r"\1•••@", proxy or "")


def conferir_pais(cfg, timeout=20, url="https://ipinfo.io/json") -> dict:
    """Por onde o yt-dlp sai para a internet com a configuração de rede atual: o país e o endereço
    vistos de fora (ipinfo.io), pela mesma biblioteca de rede do yt-dlp (aceita socks5/http)."""
    p = normalizar_proxy(cfg.get("proxy")) if cfg and not cfg.get("proxy_so_verificacao") else ""
    try:
        import yt_dlp
        with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "proxy": p or None,
                               "socket_timeout": timeout}) as y:
            dados = json.loads(y.urlopen(url).read().decode("utf-8", "replace"))
    except ImportError:
        if p.startswith("socks"):
            raise ErroEternalTube(_t("Para conferir um proxy SOCKS é preciso o yt-dlp instalado como módulo do Python."))
        abre = urllib.request.build_opener(urllib.request.ProxyHandler({"http": p, "https": p} if p else {}))
        with abre.open(url, timeout=timeout) as r:
            dados = json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001 — erro de rede/proxy vira mensagem
        raise ErroEternalTube(_t("Não deu para sair para a internet por esse caminho: {e}", e=e))
    return {"pais": dados.get("country") or "", "cidade": dados.get("city") or "",
            "ip": dados.get("ip") or "", "rede": dados.get("org") or ""}


RE_GEO = re.compile(r"not available (?:from|in) your (?:location|country|region)|geo.?restrict|"
                    r"returned error: geo|\bgeolocation\b|"
                    r"available only in|only available in|in your (?:country|region|territory)|geoblock", re.I)

RE_BLOQUEIO = re.compile(r"confirm you.?re not a bot|sign in to confirm|HTTP Error 429|too many requests", re.I)
RE_COOKIES_RUINS = re.compile(r"could not (?:find|copy|decrypt).*cookie|failed to decrypt|cookies database|"
                              r"could not find .* cookies", re.I)


def explicar_erro(msg: str, cfg=None) -> str:
    """Mensagem do yt-dlp → explicação em português (o original vai junto)."""
    if not msg:
        return msg
    if RE_GEO.search(msg) and not RE_BLOQUEIO.search(msg):
        if cfg and normalizar_proxy(cfg.get("proxy")):
            dica = (_t("O proxy configurado em “Conexão…” não bastou: use “Conferir o país” para ver por onde o "
                    "yt-dlp está saindo (tem que dar o país do site, ex.: GB para a BBC). Se der o país certo e "
                    "mesmo assim falhar, o site reconheceu o endereço como VPN — troque de servidor."))
        else:
            dica = (_t("O yt-dlp não passa pela VPN do navegador: uma VPN que é EXTENSÃO (Waterfox/Firefox/Chrome) "
                    "só desvia o tráfego do próprio navegador. Ligue a VPN no aplicativo dela (o computador "
                    "inteiro), ou ponha o endereço do proxy da VPN em “Conexão…” na aba Baixar, e confira com "
                    "“Conferir o país”."))
        return (_t("O site só libera este vídeo para outro país, e o yt-dlp está saindo pela sua conexão normal. ")
                + dica + "\n\n" + msg)
    if RE_COOKIES_RUINS.search(msg):
        return (_t("Não deu para ler os cookies do navegador escolhido (no Windows o Chrome e o Edge novos "
                "protegem os cookies; use Waterfox/Firefox ou um arquivo cookies.txt).\n\n") + msg)
    if RE_BLOQUEIO.search(msg):
        com = bool(cfg and (cfg.get("cookies") or ""))
        dica = (_t("Os cookies escolhidos não bastaram: abra o YouTube nesse navegador, confira que está logado "
                "e tente de novo (ou espere algumas horas).") if com else
                _t("Escolha “Cookies do Waterfox” (ou outro navegador em que você está logado no YouTube) "
                "na aba Baixar e tente de novo — ou espere algumas horas: o bloqueio costuma passar sozinho."))
        return (_t("O YouTube bloqueou temporariamente o seu endereço de internet e pede para confirmar que não "
                "é robô (acontece depois de muitas leituras seguidas). ") + dica + "\n\n" + msg)
    return msg


class Resultado:
    def __init__(self, rc, saida, erros, parado):
        self.rc, self.saida, self.erros, self.parado = rc, saida, erros, parado

    @property
    def ok(self):
        return self.rc == 0 and not self.parado

    def mensagens_de_erro(self):
        return [l[7:].strip() for l in self.erros if l.startswith("ERROR:")]

    def avisos(self):
        return [l[9:].strip() for l in self.erros if l.startswith("WARNING:")]


def _python_de_console() -> str:
    exe = sys.executable or "python"
    if WINDOWS and exe.lower().endswith("pythonw.exe"):
        irmao = exe[:-len("pythonw.exe")] + "python.exe"
        if os.path.exists(irmao):
            return irmao
    return exe


def _versao_de(cmd, args=("--version",), timeout=20) -> str:
    try:
        r = subprocess.run(list(cmd) + list(args), capture_output=True, timeout=timeout,
                           creationflags=0x08000000 if WINDOWS else 0)
        txt = (r.stdout or r.stderr).decode("utf-8", "replace").strip().splitlines()
        return txt[0].strip() if txt else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def _matar_arvore(proc: subprocess.Popen):
    """Para o yt-dlp E o FFmpeg que ele abriu (senão a junção continua sozinha)."""
    try:
        if WINDOWS:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True,
                           creationflags=0x08000000)
        else:
            import signal
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


class Motor:
    """Acha e roda o yt-dlp. Ordem: escolhido à mão → ETERNALTUBE_YTDLP (testes) →
    yt-dlp.exe do EternalTube (~/.eternaltube/bin) → módulo yt_dlp do Python → PATH."""

    def __init__(self, cfg: Config | None = None):
        self.cfg = cfg if cfg is not None else Config()
        self._cmd = None
        self._origem = ""
        self._js = None
        self._ffmpeg = None

    # ── localizar ───────────────────────────────────────────────────────────
    def comando(self) -> list[str] | None:
        if self._cmd is None:
            self._cmd, self._origem = self._achar()
        return self._cmd

    def origem(self) -> str:
        self.comando()
        return self._origem

    def esquecer(self):
        self._cmd = None
        self._js = None
        self._ffmpeg = None

    @staticmethod
    def _cmd_de_caminho(p: str) -> list[str]:
        if p.lower().endswith(".py"):
            return [_python_de_console(), p]
        return [p]

    def _achar(self):
        manual = (self.cfg.get("ytdlp") or "").strip()
        if manual and os.path.exists(manual):
            return self._cmd_de_caminho(manual), "escolhido"
        teste = os.environ.get("ETERNALTUBE_YTDLP")
        if teste:
            return self._cmd_de_caminho(teste), "teste"
        proprio = PASTA_BIN / ("yt-dlp" + EXE)
        if proprio.exists():
            return [str(proprio)], "proprio"
        if not getattr(sys, "frozen", False):
            import importlib.util
            if importlib.util.find_spec("yt_dlp") is not None:
                return [_python_de_console(), "-m", "yt_dlp"], "modulo"
        no_path = shutil.which("yt-dlp")
        if no_path:
            return [no_path], "path"
        return None, ""

    def versao(self) -> str:
        cmd = self.comando()
        return _versao_de(cmd) if cmd else ""

    def ffmpeg(self) -> str | None:
        if self._ffmpeg is None:
            p = PASTA_BIN / ("ffmpeg" + EXE)
            self._ffmpeg = str(p) if p.exists() else (shutil.which("ffmpeg") or "")
        return self._ffmpeg or None

    def ffprobe(self) -> str | None:
        ff = self.ffmpeg()
        if ff:
            irmao = Path(ff).with_name("ffprobe" + EXE)
            if irmao.exists():
                return str(irmao)
        return shutil.which("ffprobe")

    def js_runtimes(self) -> list[tuple[str, str]]:
        """JavaScript para o yt-dlp resolver os desafios do YouTube (sem ele faltam formatos).
        Ordem de preferência do próprio yt-dlp: deno, node, bun."""
        if self._js is None:
            achados = []
            home = Path.home()
            candidatos = {
                "deno": [PASTA_BIN / ("deno" + EXE), shutil.which("deno"), home / ".deno" / "bin" / ("deno" + EXE)],
                "node": [shutil.which("node"),
                         Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "nodejs" / "node.exe" if WINDOWS else None],
                "bun": [shutil.which("bun"), home / ".bun" / "bin" / ("bun" + EXE)],
            }
            for nome, lista in candidatos.items():
                for c in lista:
                    if c and os.path.isfile(str(c)):
                        achados.append((nome, str(c)))
                        break
            self._js = achados
        return self._js

    def args_comuns(self) -> list[str]:
        a = ["--encoding", "utf-8", "--no-colors", "--ignore-config"] + args_de_cookies(self.cfg) \
            + args_de_rede(self.cfg)
        js = self.js_runtimes()
        if js:
            nome, caminho = js[0]
            a += ["--js-runtimes", f"{nome}:{caminho}"]
        if self.cfg.get("remoto_ejs"):
            a += ["--remote-components", "ejs:github"]
        ff = self.ffmpeg()
        if ff and not shutil.which("ffmpeg"):
            a += ["--ffmpeg-location", ff]
        return a

    def descricao(self) -> dict:
        cmd = self.comando()
        return {
            "ytdlp": " ".join(cmd) if cmd else "",
            "origem": self.origem(),
            "versao": self.versao() if cmd else "",
            "js": self.js_runtimes(),
            "ffmpeg": self.ffmpeg(),
            "ffprobe": self.ffprobe(),
        }

    # ── rodar ───────────────────────────────────────────────────────────────
    def rodar(self, args, ao_linha=None, parar: threading.Event | None = None,
              timeout=None, comuns=True) -> Resultado:
        cmd = self.comando()
        if not cmd:
            raise ErroEternalTube(
                _t("O yt-dlp não foi encontrado. Use o botão “Instalar o yt-dlp” (aba Baixar ▸ Motor) "
                "ou rode o Iniciar_EternalTube.bat, que instala os componentes."))
        completo = list(cmd) + (self.args_comuns() if comuns else []) + list(args)
        env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        kw = {}
        if WINDOWS:
            kw["creationflags"] = 0x08000000                 # sem janela preta
        else:
            kw["start_new_session"] = True
        try:
            proc = subprocess.Popen(completo, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    stdin=subprocess.DEVNULL, env=env, **kw)
        except OSError as e:
            raise ErroEternalTube(_t("Não deu para abrir o yt-dlp: {e}", e=e))
        saida, erros = [], []

        def ler(fluxo, destino, nome):
            for bruto in iter(fluxo.readline, b""):
                linha = bruto.decode("utf-8", "replace").rstrip("\r\n")
                destino.append(linha)
                if ao_linha:
                    try:
                        ao_linha(nome, linha)
                    except Exception:
                        pass
            fluxo.close()

        t1 = threading.Thread(target=ler, args=(proc.stdout, saida, "saida"), daemon=True)
        t2 = threading.Thread(target=ler, args=(proc.stderr, erros, "erro"), daemon=True)
        t1.start()
        t2.start()
        parado = False
        inicio = time.monotonic()
        while proc.poll() is None:
            if parar is not None and parar.is_set():
                parado = True
                _matar_arvore(proc)
                break
            if timeout and time.monotonic() - inicio > timeout:
                _matar_arvore(proc)
                erros.append(_t("ERROR: o yt-dlp demorou demais e foi parado"))
                break
            time.sleep(0.1)
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
        t1.join(5)
        t2.join(5)
        return Resultado(proc.returncode, "\n".join(saida), erros, parado)

    # ── atualizar / instalar ────────────────────────────────────────────────
    def comando_de_atualizar(self) -> list[str] | None:
        self.comando()
        if self._origem == "modulo":
            return [_python_de_console(), "-m", "pip", "install", "-U", "yt-dlp[default]"]
        if self._origem in ("proprio", "path", "escolhido") and self._cmd:
            return list(self._cmd) + ["-U"]
        return None


def _baixar(url: str, timeout=60) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": f"{PROGRAMA}/{VERSAO}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def instalar_ytdlp_exe(ao_progresso=None) -> Path:
    """Baixa o yt-dlp.exe oficial (GitHub, última versão) para ~/.eternaltube/bin e confere
    o SHA-256 com a lista publicada na mesma versão. Só no Windows."""
    if not WINDOWS:
        raise ErroEternalTube(_t("O yt-dlp.exe é só para Windows. Aqui use: python -m pip install -U \"yt-dlp[default]\""))
    base = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/"
    if ao_progresso:
        ao_progresso(_t("Baixando a lista de conferência (SHA2-256SUMS)…"))
    somas = _baixar(base + "SHA2-256SUMS").decode("utf-8", "replace")
    esperado = None
    for linha in somas.splitlines():
        partes = linha.split()
        if len(partes) == 2 and partes[1].lstrip("*") == "yt-dlp.exe":
            esperado = partes[0].lower()
    if not esperado:
        raise ErroEternalTube(_t("A lista SHA2-256SUMS do yt-dlp não tem o yt-dlp.exe."))
    if ao_progresso:
        ao_progresso(_t("Baixando o yt-dlp.exe (uns 18 MB)…"))
    dados = _baixar(base + "yt-dlp.exe", timeout=300)
    if hashlib.sha256(dados).hexdigest() != esperado:
        raise ErroEternalTube(_t("O yt-dlp.exe baixado não confere com o SHA-256 publicado. Nada foi instalado."))
    destino = PASTA_BIN / "yt-dlp.exe"
    _gravar_atomico(destino, dados)
    return destino


def instalar_deno(ao_progresso=None) -> Path:
    """Baixa o Deno (o JavaScript que o yt-dlp recomenda) para ~/.eternaltube/bin, conferindo
    o .sha256sum publicado junto. Só no Windows."""
    if not WINDOWS:
        raise ErroEternalTube(_t("Instale o Deno pelo gerenciador de pacotes do sistema (deno.com)."))
    nome = "deno-x86_64-pc-windows-msvc.zip"
    base = "https://github.com/denoland/deno/releases/latest/download/"
    if ao_progresso:
        ao_progresso(_t("Baixando o Deno (uns 45 MB)…"))
    dados = _baixar(base + nome, timeout=600)
    try:
        soma = _baixar(base + nome + ".sha256sum").decode("utf-8", "replace")
        esperado = re.search(r"[0-9a-fA-F]{64}", soma).group(0).lower()
    except Exception:
        esperado = None
    if not esperado or hashlib.sha256(dados).hexdigest() != esperado:
        raise ErroEternalTube(_t("O Deno baixado não confere com o SHA-256 publicado. Nada foi instalado."))
    import io
    with zipfile.ZipFile(io.BytesIO(dados)) as z:
        exe = z.read("deno.exe")
    destino = PASTA_BIN / "deno.exe"
    _gravar_atomico(destino, exe)
    return destino


# ════════════════════════════════════════════════════════════════════════════
# Banco (SQLite em ~/.eternaltube/eternaltube.db)
# ════════════════════════════════════════════════════════════════════════════
ESQUEMA = """
CREATE TABLE IF NOT EXISTS canais (
  id TEXT PRIMARY KEY, nome TEXT, handle TEXT, url TEXT, descricao TEXT,
  avatar_url TEXT, banner_url TEXT, avatar_arquivo TEXT, inscritos INTEGER,
  total INTEGER, listado_em TEXT, dados TEXT);
CREATE TABLE IF NOT EXISTS videos (
  id TEXT PRIMARY KEY, canal_id TEXT, titulo TEXT, chave TEXT, duracao REAL, aba TEXT,
  ordem INTEGER, ts_aprox INTEGER, data_exata TEXT, ts_exato INTEGER, views INTEGER,
  likes INTEGER, comentarios INTEGER, visto_primeiro TEXT, visto_ultimo TEXT,
  saiu_em TEXT, situacao TEXT, detalhes_em TEXT);
CREATE INDEX IF NOT EXISTS videos_canal ON videos(canal_id);
CREATE INDEX IF NOT EXISTS videos_chave ON videos(chave);
CREATE TABLE IF NOT EXISTS arquivos (
  caminho TEXT PRIMARY KEY, pasta_raiz TEXT, tamanho INTEGER, mtime REAL, tipo TEXT,
  duracao REAL, chave TEXT, ids TEXT, visto TEXT);
CREATE INDEX IF NOT EXISTS arquivos_chave ON arquivos(chave);
CREATE TABLE IF NOT EXISTS ligacoes (
  video_id TEXT, caminho TEXT, como TEXT, PRIMARY KEY (video_id, caminho));
CREATE INDEX IF NOT EXISTS ligacoes_caminho ON ligacoes(caminho);
CREATE TABLE IF NOT EXISTS colecoes (
  id INTEGER PRIMARY KEY AUTOINCREMENT, canal_id TEXT, termo TEXT, com_busca INTEGER DEFAULT 0,
  criada_em TEXT, aberta_em TEXT, UNIQUE (canal_id, termo));
CREATE TABLE IF NOT EXISTS colecao_manual (
  colecao_id INTEGER, video_id TEXT, incluir INTEGER, PRIMARY KEY (colecao_id, video_id));
CREATE TABLE IF NOT EXISTS busca_youtube (
  colecao_id INTEGER, video_id TEXT, PRIMARY KEY (colecao_id, video_id));
CREATE TABLE IF NOT EXISTS downloads (
  video_id TEXT, arquivo TEXT, pasta TEXT, pagina_html TEXT, pagina_tiff TEXT,
  quando TEXT, modo TEXT, sha256 TEXT, PRIMARY KEY (video_id, arquivo));
CREATE TABLE IF NOT EXISTS marcas (video_id TEXT PRIMARY KEY, baixado INTEGER, nota TEXT, quando TEXT);
CREATE TABLE IF NOT EXISTS paginas (
  video_id TEXT, arquivo TEXT, pagina_html TEXT, pagina_tiff TEXT, quando TEXT,
  PRIMARY KEY (video_id, pagina_html));
CREATE TABLE IF NOT EXISTS ambario (
  caminho TEXT PRIMARY KEY, chave TEXT, video_id TEXT, ficha TEXT, enviado_em TEXT);
"""

# colunas acrescentadas depois da 1.0 (bancos antigos ganham na hora de abrir)
MIGRACOES = {"canais": {"atualizado_em": "TEXT"}}


class Banco:
    def __init__(self, caminho: Path | None = None):
        self.caminho = Path(caminho or (PASTA_DADOS / "eternaltube.db"))
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        self.trava = threading.RLock()
        self.con = sqlite3.connect(str(self.caminho), check_same_thread=False, timeout=30)
        self.con.row_factory = sqlite3.Row
        with self.trava:
            self.con.execute("PRAGMA journal_mode=WAL")
            self.con.executescript(ESQUEMA)
            for tabela, colunas in MIGRACOES.items():
                existentes = {r[1] for r in self.con.execute(f"PRAGMA table_info({tabela})")}
                for nome, tipo in colunas.items():
                    if nome not in existentes:
                        self.con.execute(f"ALTER TABLE {tabela} ADD COLUMN {nome} {tipo}")
            self.con.commit()

    def fechar(self):
        with self.trava:
            self.con.close()

    def q(self, sql, args=()):
        with self.trava:
            return self.con.execute(sql, args).fetchall()

    def um(self, sql, args=()):
        with self.trava:
            return self.con.execute(sql, args).fetchone()

    def x(self, sql, args=()):
        with self.trava:
            self.con.execute(sql, args)
            self.con.commit()

    def varios(self, sql, linhas):
        with self.trava:
            self.con.executemany(sql, linhas)
            self.con.commit()

    # ── canais e vídeos ─────────────────────────────────────────────────────
    def canal(self, canal_id):
        return self.um("SELECT * FROM canais WHERE id=?", (canal_id,))

    def canal_por_url(self, url):
        url = (url or "").rstrip("/")
        for r in self.q("SELECT * FROM canais"):
            if (r["url"] or "").rstrip("/").lower() == url.lower():
                return r
            h = (r["handle"] or "").lower()
            if h and url.lower().endswith("/" + h):
                return r
            if url.lower().endswith("/channel/" + r["id"].lower()):
                return r
        return None

    def videos_do_canal(self, canal_id):
        return self.q("SELECT * FROM videos WHERE canal_id=?", (canal_id,))

    def video(self, vid):
        return self.um("SELECT * FROM videos WHERE id=?", (vid,))


# ════════════════════════════════════════════════════════════════════════════
# Canal: lista completa (com progresso), detalhes (datas exatas), busca do YouTube
# ════════════════════════════════════════════════════════════════════════════
CAMPOS_ENTRADA = "id,title,duration,timestamp,view_count,live_status,availability,playlist_index,channel_id"
CAMPOS_CANAL = ("id,channel,channel_id,uploader,uploader_id,uploader_url,channel_url,description,"
                "thumbnails,channel_follower_count,tags,title")


def _miniatura(thumbs, ident):
    for t in thumbs or []:
        if t.get("id") == ident and t.get("url"):
            return t["url"]
    return None


def _avatar_dos_thumbs(thumbs):
    url = _miniatura(thumbs, "avatar_uncropped")
    if url:
        return url
    quadradas = [t for t in thumbs or [] if t.get("width") and t.get("width") == t.get("height")]
    if quadradas:
        return max(quadradas, key=lambda t: t["width"])["url"]
    return None


class _QualquerUm:
    """Parar quando QUALQUER um dos eventos for ligado (o da pessoa ou o da própria função)."""

    def __init__(self, *eventos):
        self.eventos = [e for e in eventos if e is not None]

    def is_set(self):
        return any(e.is_set() for e in self.eventos)


SEGUIDOS_CONHECIDOS = 30      # atualização rápida: para depois de 30 vídeos já conhecidos em seguida


def listar_aba(motor: Motor, url_aba: str, ao_progresso=None, parar=None, conhecidos=None):
    """Lê uma aba do canal (videos/shorts/streams), uma busca ou uma playlist em fluxo:
    cada vídeo chega numa linha. Com `conhecidos` (ids já guardados), para sozinha depois de
    SEGUIDOS_CONHECIDOS vídeos conhecidos em seguida (a aba vem do mais novo ao mais antigo:
    o que vem depois já está guardado) — a atualização rápida leva segundos.
    Devolve (canal: dict|None, entradas: list, existe: bool)."""
    entradas, canal = [], {}
    proprio = threading.Event()
    seguidos = [0]

    def linha(fonte, l):
        if fonte != "saida":
            return
        if l.startswith("ETV\t"):
            try:
                e = json.loads(l[4:])
            except ValueError:
                return
            entradas.append(e)
            if conhecidos is not None:
                seguidos[0] = seguidos[0] + 1 if e.get("id") in conhecidos else 0
                if seguidos[0] >= SEGUIDOS_CONHECIDOS:
                    proprio.set()
            if ao_progresso and (len(entradas) % 25 == 0 or len(entradas) < 25):
                ao_progresso(len(entradas))
        elif l.startswith("ETCANAL\t"):
            try:
                canal.update(json.loads(l[8:]))
            except ValueError:
                pass

    r = motor.rodar(["--flat-playlist", "--lazy-playlist", "--ignore-errors",
                     "--extractor-args", "youtubetab:approximate_date",
                     "--print", "ETV\t%(.{" + CAMPOS_ENTRADA + "})j",
                     "--print", "playlist:ETCANAL\t%(.{" + CAMPOS_CANAL + "})j",
                     url_aba], ao_linha=linha, parar=_QualquerUm(parar, proprio))
    if r.parado and (parar is None or not parar.is_set()) and proprio.is_set():
        return canal or None, entradas, True          # parada da atualização rápida
    if r.parado:
        raise ErroEternalTube(_t("Parado."))
    erros = " ".join(r.mensagens_de_erro()).lower()
    if not entradas and ("does not have a" in erros or "this channel has no" in erros
                         or "tab" in erros and "not" in erros):
        return canal or None, [], False
    if not entradas and not canal and r.rc != 0:
        msg = "\n".join(r.mensagens_de_erro()) or "\n".join(r.erros[-5:])
        raise ErroEternalTube(_t("O yt-dlp não conseguiu ler {url_aba}:\n{msg}", url_aba=url_aba, msg=msg))
    return canal or None, entradas, True


def abas_conhecidas(banco: Banco, cid: str) -> list[str]:
    c = banco.canal(cid)
    try:
        abas = json.loads(c["dados"] or "{}").get("abas") if c else None
    except ValueError:
        abas = None
    return abas or ["videos"]


def listar_canal(motor: Motor, banco: Banco, texto_canal: str, ao_progresso=None, parar=None,
                 rapido=False) -> str:
    """Lê a lista do canal (Vídeos, Shorts e Ao vivo) e guarda no banco. Devolve o id (UC…).

    Inteira (padrão): todas as abas até o fim; vídeos que estavam na lista anterior e não
    vieram agora ficam marcados como 'saiu do canal'. Uns 50 s para 2.800 vídeos.
    Rápida (`rapido=True`, canal já lido antes): só as abas que o canal tem, e cada uma para
    depois de 30 vídeos já conhecidos em seguida — pega os vídeos novos em poucos segundos
    (não descobre os que saíram)."""
    if tipo_de_endereco(texto_canal) == "video":
        info = detalhes_de_videos(motor, [id_do_video(texto_canal)], parar=parar)
        if not info or not info[0].get("channel_id"):
            raise ErroEternalTube(_t("Não deu para descobrir o canal desse vídeo."))
        texto_canal = info[0]["channel_id"]
    base = base_do_canal(texto_canal)
    if rapido:
        conhecido = banco.canal_por_url(base)
        if conhecido is not None and conhecido["listado_em"]:
            cid = conhecido["id"]
            lidos = 0
            for aba in abas_conhecidas(banco, cid):
                ids = {r["id"] for r in banco.q("SELECT id FROM videos WHERE canal_id=? AND aba=?", (cid, aba))}

                def prog(n, aba=aba, antes=lidos):
                    if ao_progresso:
                        ao_progresso({"fase": "novos", "aba": aba, "lidos": antes + n})

                _, entradas, existe = listar_aba(motor, f"https://www.youtube.com/channel/{cid}/{aba}",
                                                 prog, parar, conhecidos=ids)
                if existe:
                    guardar_novos(banco, cid, aba, entradas)
                lidos += len(entradas)
            religar_por_titulo(banco)
            return cid
    canal_info, todas = None, []
    lidos_antes = 0
    for aba in ABAS_DO_CANAL:
        if ao_progresso:
            ao_progresso({"fase": "lista", "aba": aba, "lidos": lidos_antes})

        def prog(n, aba=aba, antes=lidos_antes):
            if ao_progresso:
                ao_progresso({"fase": "lista", "aba": aba, "lidos": antes + n})

        c, entradas, existe = listar_aba(motor, f"{base}/{aba}", prog, parar)
        if c and (canal_info is None or aba == "videos"):
            canal_info = c
        for i, e in enumerate(entradas):
            e["_aba"] = aba
            e["_pos"] = i
        if existe:
            todas.append((aba, entradas))
        lidos_antes += len(entradas)
    if not canal_info or not canal_info.get("channel_id"):
        ids = [e.get("channel_id") for _, es in todas for e in es if e.get("channel_id")]
        if not canal_info and not ids:
            raise ErroEternalTube(_t("O yt-dlp não devolveu nenhuma informação do canal."))
        canal_info = canal_info or {}
        canal_info.setdefault("channel_id", ids[0] if ids else None)
    cid = canal_info.get("channel_id") or canal_info.get("id")
    guardar_canal(banco, cid, canal_info, base, todas)
    return cid


def guardar_canal(banco: Banco, cid: str, info: dict, base: str, abas):
    agora = agora_iso()
    thumbs = info.get("thumbnails") or []
    handle = info.get("uploader_id") or ""
    if not handle and "/@" in base:
        handle = "@" + base.split("/@", 1)[1].split("/")[0]
    total = sum(len(es) for _, es in abas)
    antigo = banco.canal(cid)
    banco.x("""INSERT INTO canais (id, nome, handle, url, descricao, avatar_url, banner_url, inscritos,
               total, listado_em, dados) VALUES (?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET nome=excluded.nome, handle=excluded.handle,
               url=excluded.url, descricao=excluded.descricao,
               avatar_url=COALESCE(excluded.avatar_url, canais.avatar_url),
               banner_url=COALESCE(excluded.banner_url, canais.banner_url),
               inscritos=COALESCE(excluded.inscritos, canais.inscritos), total=excluded.total,
               listado_em=excluded.listado_em, dados=excluded.dados""",
            (cid, info.get("channel") or info.get("uploader") or (info.get("title") or "").replace(" - Videos", ""),
             handle, f"https://www.youtube.com/channel/{cid}", info.get("description"),
             _avatar_dos_thumbs(thumbs), _miniatura(thumbs, "banner_uncropped"),
             info.get("channel_follower_count"), total, agora,
             json.dumps(dict({k: info.get(k) for k in ("tags", "uploader_url", "channel_url", "title")},
                             abas=[a for a, _ in abas] or ["videos"]), ensure_ascii=False)))
    banco.x("UPDATE canais SET atualizado_em=? WHERE id=?", (agora, cid))
    # vídeos
    vistos = set()
    linhas = []
    for aba, entradas in abas:
        n = len(entradas)
        for e in entradas:
            vid = e.get("id")
            if not vid or vid in vistos:
                continue
            vistos.add(vid)
            ordem = n - e["_pos"]            # 1 = o mais antigo da aba (a aba vem do mais novo ao mais antigo)
            linhas.append((vid, cid, e.get("title") or "", chave_titulo(e.get("title") or ""),
                           e.get("duration"), aba, ordem, e.get("timestamp"), e.get("view_count"),
                           agora, agora, e.get("availability") or e.get("live_status")))
    banco.varios("""INSERT INTO videos (id, canal_id, titulo, chave, duracao, aba, ordem, ts_aprox, views,
                    visto_primeiro, visto_ultimo, situacao) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                    ON CONFLICT(id) DO UPDATE SET canal_id=excluded.canal_id, titulo=excluded.titulo,
                    chave=excluded.chave, duracao=COALESCE(excluded.duracao, videos.duracao),
                    aba=excluded.aba, ordem=excluded.ordem, ts_aprox=excluded.ts_aprox,
                    views=COALESCE(excluded.views, videos.views), visto_ultimo=excluded.visto_ultimo,
                    saiu_em=NULL, situacao=excluded.situacao""", linhas)
    if antigo is not None and antigo["listado_em"] and vistos:
        # o que estava no canal e não veio agora: saiu (apagado, privado ou fora das abas)
        banco.x(f"""UPDATE videos SET saiu_em=? WHERE canal_id=? AND saiu_em IS NULL
                    AND visto_ultimo IS NOT NULL AND id NOT IN ({','.join('?' * len(vistos))})""",
                (agora, cid, *vistos))
    religar_por_titulo(banco)


def guardar_novos(banco: Banco, cid: str, aba: str, entradas):
    """Atualização rápida: os vídeos que ainda não estavam no banco entram no topo da aba
    (ordem cronológica continua certa); os conhecidos só ganham 'visto agora'."""
    agora = agora_iso()
    conhecidos = {r["id"] for r in banco.q("SELECT id FROM videos WHERE canal_id=?", (cid,))}
    novos = [e for e in entradas if e.get("id") and e["id"] not in conhecidos]
    maior = banco.um("SELECT MAX(ordem) m FROM videos WHERE canal_id=? AND aba=?", (cid, aba))["m"] or 0
    linhas = []
    for j, e in enumerate(novos):
        linhas.append((e["id"], cid, e.get("title") or "", chave_titulo(e.get("title") or ""), e.get("duration"),
                       aba, maior + len(novos) - j, e.get("timestamp"), e.get("view_count"), agora, agora,
                       e.get("availability") or e.get("live_status")))
    banco.varios("""INSERT OR IGNORE INTO videos (id, canal_id, titulo, chave, duracao, aba, ordem, ts_aprox, views,
                    visto_primeiro, visto_ultimo, situacao) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""", linhas)
    for e in entradas:
        if e.get("id") in conhecidos:
            banco.x("UPDATE videos SET visto_ultimo=?, saiu_em=NULL, views=COALESCE(?, views) WHERE id=?",
                    (agora, e.get("view_count"), e["id"]))
    banco.x("UPDATE canais SET total=(SELECT COUNT(*) FROM videos WHERE canal_id=? AND saiu_em IS NULL), "
            "atualizado_em=? WHERE id=?", (cid, agora, cid))
    return len(novos)


def previa_pela_busca(motor: Motor, banco: Banco, texto_canal: str, termo: str, parar=None) -> dict | None:
    """A busca do YouTube dentro do canal responde em ~1,5 s: os vídeos dela cujo título casa
    com a pesquisa entram no banco como prévia (o canal fica sem 'listado_em' até a lista
    completa chegar). Devolve {'cid', 'achados': [ids que casam], 'todos': [ids da busca]}."""
    from urllib.parse import quote_plus
    base = base_do_canal(texto_canal)
    canal, entradas, _ = listar_aba(motor, f"{base}/search?query={quote_plus(termo)}", parar=parar)
    cid = (canal or {}).get("channel_id") or next((e.get("channel_id") for e in entradas if e.get("channel_id")), None)
    if not cid:
        return None
    alts = alternativas_do_termo(termo)
    achados = [e for e in entradas if e.get("id") and casa_termo(e.get("title") or "", alts)]
    if banco.canal(cid) is None:
        thumbs = (canal or {}).get("thumbnails") or []
        banco.x("""INSERT OR IGNORE INTO canais (id, nome, handle, url, avatar_url, banner_url) VALUES (?,?,?,?,?,?)""",
                (cid, (canal or {}).get("channel") or (canal or {}).get("uploader") or cid,
                 (canal or {}).get("uploader_id"), f"https://www.youtube.com/channel/{cid}",
                 _avatar_dos_thumbs(thumbs), _miniatura(thumbs, "banner_uncropped")))
    banco.varios("""INSERT OR IGNORE INTO videos (id, canal_id, titulo, chave, duracao, aba, ts_aprox, views,
                    visto_primeiro) VALUES (?,?,?,?,?,?,?,?,?)""",
                 [(e["id"], cid, e.get("title") or "", chave_titulo(e.get("title") or ""), e.get("duration"),
                   "videos", e.get("timestamp"), e.get("view_count"), agora_iso()) for e in achados])
    religar_por_titulo(banco)
    return {"cid": cid, "achados": [e["id"] for e in achados], "todos": [e["id"] for e in entradas if e.get("id")]}


def resumo_de_info(info: dict) -> dict:
    return {k: info.get(k) for k in (
        "id", "title", "channel", "channel_id", "uploader_id", "upload_date", "timestamp",
        "duration", "view_count", "like_count", "comment_count", "availability", "live_status",
        "channel_follower_count", "description")}


# Erros do YouTube que são a situação do vídeo (não adianta tentar de novo)
RE_ERRO_DEFINITIVO = re.compile(
    r"unavailable|private video|removed|terminated|deleted|copyright|not available|members|"
    r"has been blocked|age-restricted|inappropriate|confirm your age|premieres in|live event will begin",
    re.I)

# 1ª tentativa: sem o JavaScript do player (não precisa dele para a data, e é mais rápido).
# Se o YouTube/yt-dlp não devolver nada para algum vídeo, 2ª tentativa sem nenhum atalho.
ATALHO_DETALHES = ["--extractor-args", "youtube:player_skip=js;skip=dash,hls,translated_subs"]


def _detalhes_lote(motor, parte, extra, saida, banco, ao_video, ao_erro, parar, trava):
    vistos, definitivos = set(), set()

    def linha(fonte, l):
        if fonte == "saida" and l.startswith("{"):
            try:
                info = json.loads(l)
            except ValueError:
                return
            r = resumo_de_info(info)
            with trava:
                vistos.add(r["id"])
                saida.append(r)
            if banco is not None:
                guardar_detalhes(banco, r)
            if ao_video:
                ao_video(r)

    res = motor.rodar(["-j", "--skip-download", "--ignore-no-formats-error", "--ignore-errors", "--no-playlist",
                       *extra, *[url_do_video(i) for i in parte]],
                      ao_linha=linha, parar=parar, timeout=90 + 20 * len(parte))
    for msg in res.mensagens_de_erro():
        m = re.search(r"\[youtube\] (" + RE_ID + r"): (.*)", msg)
        if m and m.group(1) not in vistos and RE_ERRO_DEFINITIVO.search(m.group(2)):
            sit = m.group(2).strip()
            definitivos.add(m.group(1))
            r = {"id": m.group(1), "erro": sit}
            with trava:
                saida.append(r)
            if banco is not None:
                banco.x("UPDATE videos SET situacao=?, detalhes_em=? WHERE id=?", (sit[:200], agora_iso(), m.group(1)))
            if ao_video:
                ao_video(r)
        elif ao_erro:
            ao_erro(msg)
    if not vistos and not definitivos and res.rc != 0 and ao_erro and not res.mensagens_de_erro():
        ao_erro("\n".join(res.erros[-4:]) or _t("o yt-dlp terminou com código {rc}", rc=res.rc))
    return [i for i in parte if i not in vistos and i not in definitivos]


def detalhes_de_videos(motor: Motor, ids, ao_video=None, parar=None, banco: Banco | None = None,
                       paralelo=2, ao_erro=None) -> list[dict]:
    """Abre cada vídeo só para ler os dados (sem baixar): data e hora exatas de envio,
    curtidas, comentários, visualizações. Vários processos do yt-dlp ao mesmo tempo (até
    `paralelo`), cada um com uma parte da lista: 8 vídeos em ~3–4 s em vez de ~10 s.
    O que não vier na 1ª tentativa é tentado de novo sem atalhos; erros que não são do
    vídeo (bloqueio, mudança do YouTube) vão para `ao_erro`."""
    from concurrent.futures import ThreadPoolExecutor
    ids = list(dict.fromkeys(i for i in ids if i))
    saida = []
    trava = threading.Lock()
    if not ids:
        return saida
    for extra in (ATALHO_DETALHES, []):
        if not ids or (parar is not None and parar.is_set()):
            break
        n = max(1, min(paralelo, len(ids)))
        tamanho_lote = max(1, min(15, -(-len(ids) // n)))
        partes = [ids[k:k + tamanho_lote] for k in range(0, len(ids), tamanho_lote)]
        with ThreadPoolExecutor(max_workers=n) as ex:
            faltaram = list(ex.map(lambda p: _detalhes_lote(motor, p, extra, saida, banco, ao_video, ao_erro,
                                                            parar, trava), partes))
        ids = [i for f in faltaram for i in f]
    return saida


def guardar_detalhes(banco: Banco, r: dict):
    if not r.get("id"):
        return
    data = r.get("upload_date") or ts_para_data(r.get("timestamp"))
    existe = banco.video(r["id"])
    if existe is None and r.get("channel_id"):
        banco.x("""INSERT OR IGNORE INTO videos (id, canal_id, titulo, chave, duracao, visto_primeiro)
                   VALUES (?,?,?,?,?,?)""",
                (r["id"], r["channel_id"], r.get("title") or "", chave_titulo(r.get("title") or ""),
                 r.get("duration"), agora_iso()))
    banco.x("""UPDATE videos SET data_exata=COALESCE(?, data_exata), ts_exato=COALESCE(?, ts_exato),
               views=COALESCE(?, views), likes=COALESCE(?, likes), comentarios=COALESCE(?, comentarios),
               duracao=COALESCE(?, duracao), detalhes_em=?, situacao=COALESCE(?, situacao)
               WHERE id=?""",
            (data, r.get("timestamp"), r.get("view_count"), r.get("like_count"), r.get("comment_count"),
             r.get("duration"), agora_iso(), r.get("availability"), r["id"]))
    if r.get("channel_follower_count") and r.get("channel_id"):
        banco.x("UPDATE canais SET inscritos=? WHERE id=?", (r["channel_follower_count"], r["channel_id"]))


def busca_no_canal(motor: Motor, base_ou_cid: str, termo: str, parar=None) -> list[str]:
    """A busca do próprio YouTube dentro do canal (acha também pela descrição, mas traz
    resultados de outras bandas: no TravisBickle1963, 'xmal deutschland' devolve 16, 8 delas)."""
    base = base_do_canal(base_ou_cid)
    from urllib.parse import quote_plus
    _, entradas, _ = listar_aba(motor, f"{base}/search?query={quote_plus(termo)}", parar=parar)
    return [e["id"] for e in entradas if e.get("id")]


def baixar_avatar(banco: Banco, cid: str) -> tuple[bytes, str] | None:
    """Foto do canal (original, sem corte), guardada em ~/.eternaltube/canais/<id>/."""
    c = banco.canal(cid)
    pasta = PASTA_DADOS / "canais" / cid
    if c and c["avatar_arquivo"] and os.path.exists(c["avatar_arquivo"]):
        dados = Path(c["avatar_arquivo"]).read_bytes()
        return dados, mime_de_imagem(dados)
    if not c or not c["avatar_url"]:
        return None
    try:
        dados = _baixar(c["avatar_url"], timeout=30)
    except Exception:
        return None
    mime = mime_de_imagem(dados)
    ext = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}.get(mime, ".img")
    destino = pasta / ("avatar" + ext)
    _gravar_atomico(destino, dados)
    banco.x("UPDATE canais SET avatar_arquivo=? WHERE id=?", (str(destino), cid))
    return dados, mime


def info_do_canal(motor: Motor, banco: Banco, cid: str, parar=None):
    """Dados do canal sem ler a lista toda (1ª página da aba Vídeos): foto, descrição."""
    c = banco.canal(cid)
    if c and c["avatar_url"]:
        return c
    r = motor.rodar(["--flat-playlist", "--playlist-items", "1", "-J",
                     f"https://www.youtube.com/channel/{cid}/videos"], parar=parar)
    try:
        info = json.loads(r.saida)
    except ValueError:
        return c
    if not isinstance(info, dict):
        return c                         # sem internet / canal fora do ar: segue sem a foto
    thumbs = info.get("thumbnails") or []
    banco.x("""INSERT INTO canais (id, nome, handle, url, descricao, avatar_url, banner_url)
               VALUES (?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
               avatar_url=COALESCE(excluded.avatar_url, canais.avatar_url),
               banner_url=COALESCE(excluded.banner_url, canais.banner_url),
               descricao=COALESCE(canais.descricao, excluded.descricao),
               handle=COALESCE(canais.handle, excluded.handle), nome=COALESCE(canais.nome, excluded.nome)""",
            (cid, info.get("channel") or info.get("uploader"), info.get("uploader_id"),
             f"https://www.youtube.com/channel/{cid}", info.get("description"),
             _avatar_dos_thumbs(thumbs), _miniatura(thumbs, "banner_uncropped")))
    return banco.canal(cid)


def mime_de_imagem(dados: bytes) -> str:
    if dados[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if dados[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if dados[:4] == b"RIFF" and dados[8:12] == b"WEBP":
        return "image/webp"
    if dados[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    return "application/octet-stream"


# ════════════════════════════════════════════════════════════════════════════
# Biblioteca: reconhecer o que já está baixado nas pastas
# ════════════════════════════════════════════════════════════════════════════
def sondar(ffprobe: str | None, caminho: str) -> dict:
    """Tipo (vídeo/áudio), duração e ids do YouTube gravados nos metadados do arquivo."""
    if not ffprobe:
        return {}
    try:
        r = subprocess.run([ffprobe, "-v", "error", "-show_entries",
                            "format=duration:format_tags:stream=codec_type,codec_name:stream_disposition=attached_pic:stream_tags",
                            "-of", "json", caminho], capture_output=True, timeout=60,
                           creationflags=0x08000000 if WINDOWS else 0)
        d = json.loads(r.stdout.decode("utf-8", "replace") or "{}")
    except (OSError, ValueError, subprocess.SubprocessError):
        return {}
    fmt = d.get("format") or {}
    streams = d.get("streams") or []
    tem_video = any(s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")
                    and s.get("codec_name") not in ("mjpeg", "png", "webp", "bmp", "gif")
                    for s in streams)
    tem_audio = any(s.get("codec_type") == "audio" for s in streams)
    textos = list((fmt.get("tags") or {}).values())
    for s in streams:
        textos += list((s.get("tags") or {}).values())
    ids = []
    for t in textos:
        for m in RE_URL_VIDEO.finditer(str(t)):
            if m.group(1) not in ids:
                ids.append(m.group(1))
    try:
        dur = float(fmt.get("duration"))
    except (TypeError, ValueError):
        dur = None
    return {"tipo": "video" if tem_video else ("audio" if tem_audio else None), "duracao": dur, "ids": ids}


def _ids_do_info_json(caminho: Path) -> list[str]:
    try:
        with open(caminho, encoding="utf-8") as f:
            d = json.load(f)
        if d.get("extractor_key", "Youtube").lower().startswith("youtube") and d.get("id"):
            return [d["id"]]
    except (OSError, ValueError, AttributeError):
        pass
    return []


def varrer_pastas(banco: Banco, motor: Motor, pastas, ao_progresso=None, parar=None) -> dict:
    """Percorre as pastas (com subpastas) e registra cada vídeo/áudio: tipo, duração e de
    onde vem o ID (nome com [ID], .info.json ao lado, endereço nos metadados). Arquivos já
    vistos com o mesmo tamanho e data não são abertos de novo. Depois religa pelo título."""
    aplicar_movidos_do_ambario(banco)              # (1.2) o que o Ambário moveu continua sendo nosso
    ffprobe = motor.ffprobe()
    agora = agora_iso()
    vistos = set()
    novos = 0
    contados = 0
    for raiz in pastas:
        if not raiz or not os.path.isdir(raiz):
            continue
        for dirpath, dirnames, filenames in os.walk(raiz):
            dirnames[:] = [d for d in dirnames if not d.startswith((".", "_canal"))]
            infos = {f[:-10]: os.path.join(dirpath, f) for f in filenames if f.endswith(".info.json")}
            for f in filenames:
                if parar is not None and parar.is_set():
                    raise ErroEternalTube(_t("Parado."))
                ext = os.path.splitext(f)[1].lower()
                if ext not in EXT_VIDEO and ext not in EXT_AUDIO:
                    continue
                if f.endswith((".part", ".ytdl")) or ".temp." in f or re.search(r"\.f\d+\.", f):
                    continue
                cam = os.path.join(dirpath, f)
                try:
                    st = os.stat(cam)
                except OSError:
                    continue
                vistos.add(cam)
                contados += 1
                ant = banco.um("SELECT tamanho, mtime FROM arquivos WHERE caminho=?", (cam,))
                if ant and ant["tamanho"] == st.st_size and abs((ant["mtime"] or 0) - st.st_mtime) < 1:
                    banco.x("UPDATE arquivos SET visto=? WHERE caminho=?", (agora, cam))
                    continue
                stem = os.path.splitext(f)[0]
                ids, como = [], {}
                for m in RE_ID_COLCHETES.finditer(stem):
                    ids.append(m.group(1))
                    como[m.group(1)] = "id_no_nome"
                if stem in infos:
                    for i in _ids_do_info_json(Path(infos[stem])):
                        if i not in ids:
                            ids.append(i)
                            como[i] = "info_json"
                info = sondar(ffprobe, cam)
                for i in info.get("ids", []):
                    if i not in ids:
                        ids.append(i)
                        como[i] = "metadados"
                m = RE_ID_FIM_ANTIGO.search(stem)
                if m and m.group(1) not in ids and banco.video(m.group(1)):
                    ids.append(m.group(1))
                    como[m.group(1)] = "id_no_nome"
                tipo = info.get("tipo") or ("audio" if ext in EXT_AUDIO else "video")
                chave = chave_titulo(RE_ID_COLCHETES.sub("", stem))
                banco.x("""INSERT INTO arquivos (caminho, pasta_raiz, tamanho, mtime, tipo, duracao, chave, ids, visto)
                           VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(caminho) DO UPDATE SET
                           pasta_raiz=excluded.pasta_raiz, tamanho=excluded.tamanho, mtime=excluded.mtime,
                           tipo=excluded.tipo, duracao=excluded.duracao, chave=excluded.chave,
                           ids=excluded.ids, visto=excluded.visto""",
                        (cam, str(raiz), st.st_size, st.st_mtime, tipo, info.get("duracao"), chave,
                         json.dumps(ids), agora))
                banco.x("DELETE FROM ligacoes WHERE caminho=?", (cam,))
                for i in ids:
                    banco.x("INSERT OR REPLACE INTO ligacoes (video_id, caminho, como) VALUES (?,?,?)",
                            (i, cam, como[i]))
                novos += 1
                if ao_progresso and novos % 5 == 0:
                    ao_progresso({"fase": "pastas", "lidos": contados, "novos": novos})
    # arquivos que sumiram das pastas varridas
    raizes = [str(r) for r in pastas if r and os.path.isdir(r)]
    sumidos = 0
    for r in banco.q("SELECT caminho, pasta_raiz FROM arquivos"):
        if r["caminho"] in vistos:
            continue
        if r["pasta_raiz"] in raizes or not os.path.exists(r["caminho"]):
            banco.x("DELETE FROM arquivos WHERE caminho=?", (r["caminho"],))
            banco.x("DELETE FROM ligacoes WHERE caminho=?", (r["caminho"],))
            sumidos += 1
    religar_por_titulo(banco)
    return {"arquivos": contados, "novos": novos, "sumidos": sumidos}


TOLERANCIA_DURACAO = 2.5


def duracao_bate(arq_dur, vid_dur) -> bool | None:
    if arq_dur is None or vid_dur is None:
        return None
    return abs(float(arq_dur) - float(vid_dur)) <= max(TOLERANCIA_DURACAO, 0.005 * float(vid_dur))


def religar_por_titulo(banco: Banco):
    """Liga arquivos sem ID (Stacher7 e afins gravam só '<título>.mkv') aos vídeos com o
    mesmo título (chave_titulo). A duração confirma; se não bater, fica 'conferir'."""
    with banco.trava:
        banco.con.execute("DELETE FROM ligacoes WHERE como IN ('titulo', 'titulo_duracao_diferente')")
        linhas = banco.con.execute("""
            SELECT a.caminho, a.duracao AS adur, v.id, v.duracao AS vdur
            FROM arquivos a JOIN videos v ON v.chave = a.chave
            WHERE a.chave <> '' AND length(a.chave) >= 4
              AND NOT EXISTS (SELECT 1 FROM ligacoes l WHERE l.caminho = a.caminho)""").fetchall()
        por_arquivo = {}
        for r in linhas:
            por_arquivo.setdefault(r["caminho"], []).append(r)
        novos = []
        for cam, rs in por_arquivo.items():
            bons = [r for r in rs if duracao_bate(r["adur"], r["vdur"]) is not False]
            if len(rs) > 1 and bons:
                # mesmo título em vários vídeos: só os de duração compatível
                exatos = [r for r in bons if duracao_bate(r["adur"], r["vdur"])]
                bons = exatos or bons
            if bons:
                for r in bons:
                    novos.append((r["id"], cam, "titulo"))
            else:
                for r in rs:
                    novos.append((r["id"], cam, "titulo_duracao_diferente"))
        banco.con.executemany("INSERT OR IGNORE INTO ligacoes (video_id, caminho, como) VALUES (?,?,?)", novos)
        banco.con.commit()


def pasta_videos_do_ambario() -> str:
    """A pasta videos\\ do acervo do Ambário (para onde ele move os vídeos que recebe), se existir."""
    try:
        with open(PASTA_AMBARIO / "config.json", encoding="utf-8") as f:
            bib = (json.load(f) or {}).get("biblioteca") or ""
    except (OSError, ValueError, AttributeError):
        bib = ""
    if not bib:
        bib = str(Path.home() / "Videos" / "Ambário")
    p = os.path.join(bib, "videos")
    return p if os.path.isdir(p) else ""


def aplicar_movidos_do_ambario(banco: "Banco") -> int:
    """(1.2) Lê ~/.ambario/movidos.jsonl (o que o Ambário moveu para o acervo dele) a partir de onde parou e troca
    os caminhos no banco: downloads, páginas, arquivos, ligações e a tabela do Ambário. Devolve quantos trocou."""
    arq = Path(os.environ.get("AMBARIO_MOVIDOS") or (PASTA_AMBARIO / "movidos.jsonl"))
    marca = PASTA_DADOS / "ambario_movidos.pos"
    try:
        tam = arq.stat().st_size
    except OSError:
        return 0
    try:
        pos = int(marca.read_text(encoding="ascii").strip() or 0)
    except (OSError, ValueError):
        pos = 0
    if pos > tam:
        pos = 0                                       # o arquivo foi recomeçado
    if pos == tam:
        return 0
    with open(arq, "rb") as f:
        f.seek(pos)
        bruto = f.read()
    ultimo = bruto.rfind(b"\n")
    if ultimo < 0:
        return 0                                      # linha ainda sendo escrita
    linhas = bruto[:ultimo + 1].decode("utf-8", "replace").splitlines()
    n = 0
    raiz_amb = pasta_videos_do_ambario()
    with banco.trava:
        con = banco.con
        for linha in linhas:
            try:
                m = json.loads(linha)
                de, para = str(m["de"]), str(m["para"])
            except (ValueError, KeyError, TypeError):
                continue
            mudou = 0
            for tabela, colunas in (("downloads", ("arquivo", "pagina_html", "pagina_tiff")),
                                    ("paginas", ("arquivo", "pagina_html", "pagina_tiff"))):
                for c in colunas:
                    mudou += con.execute(f"UPDATE OR REPLACE {tabela} SET {c}=? WHERE {c}=?", (para, de)).rowcount
            mudou += con.execute("UPDATE OR REPLACE arquivos SET caminho=?, pasta_raiz=? WHERE caminho=?",
                                 (para, raiz_amb or os.path.dirname(para), de)).rowcount
            mudou += con.execute("UPDATE OR REPLACE ligacoes SET caminho=? WHERE caminho=?", (para, de)).rowcount
            mudou += con.execute("UPDATE OR REPLACE ambario SET caminho=? WHERE caminho=?", (para, de)).rowcount
            n += 1 if mudou else 0
        con.commit()
    try:
        marca.parent.mkdir(parents=True, exist_ok=True)
        marca.write_text(str(pos + ultimo + 1), encoding="ascii")
    except OSError:
        pass
    return n


def pastas_de_busca(cfg: Config) -> list[str]:
    lista = [cfg.get("pasta")] + list(cfg.get("pastas_extras") or []) + [pasta_videos_do_ambario()]
    vistos, saida = set(), []
    for p in lista:
        if p and os.path.normcase(os.path.abspath(p)) not in vistos:
            vistos.add(os.path.normcase(os.path.abspath(p)))
            saida.append(p)
    return saida


# ════════════════════════════════════════════════════════════════════════════
# Coleções (um canal + uma pesquisa) e a conta de quanto já foi salvo
# ════════════════════════════════════════════════════════════════════════════
def abrir_colecao(banco: Banco, cid: str, termo: str, com_busca=False) -> int:
    termo = (termo or "").strip()
    banco.x("""INSERT INTO colecoes (canal_id, termo, com_busca, criada_em, aberta_em) VALUES (?,?,?,?,?)
               ON CONFLICT(canal_id, termo) DO UPDATE SET aberta_em=excluded.aberta_em,
               com_busca=excluded.com_busca""",
            (cid, termo, 1 if com_busca else 0, agora_iso(), agora_iso()))
    return banco.um("SELECT id FROM colecoes WHERE canal_id=? AND termo=?", (cid, termo))["id"]


def colecoes(banco: Banco):
    return banco.q("""SELECT c.*, k.nome AS canal_nome FROM colecoes c LEFT JOIN canais k ON k.id = c.canal_id
                      ORDER BY c.aberta_em DESC""")


def apagar_colecao(banco: Banco, colecao_id: int):
    banco.x("DELETE FROM colecoes WHERE id=?", (colecao_id,))
    banco.x("DELETE FROM colecao_manual WHERE colecao_id=?", (colecao_id,))
    banco.x("DELETE FROM busca_youtube WHERE colecao_id=?", (colecao_id,))


def guardar_busca_youtube(banco: Banco, colecao_id: int, ids):
    banco.x("DELETE FROM busca_youtube WHERE colecao_id=?", (colecao_id,))
    banco.varios("INSERT OR IGNORE INTO busca_youtube (colecao_id, video_id) VALUES (?,?)",
                 [(colecao_id, i) for i in ids])


def incluir_manual(banco: Banco, colecao_id: int, vid: str, incluir: bool | None):
    if incluir is None:
        banco.x("DELETE FROM colecao_manual WHERE colecao_id=? AND video_id=?", (colecao_id, vid))
    else:
        banco.x("INSERT OR REPLACE INTO colecao_manual (colecao_id, video_id, incluir) VALUES (?,?,?)",
                (colecao_id, vid, 1 if incluir else 0))


def marcar_baixado(banco: Banco, vid: str, baixado: bool | None, nota=""):
    if baixado is None:
        banco.x("DELETE FROM marcas WHERE video_id=?", (vid,))
    else:
        banco.x("INSERT OR REPLACE INTO marcas (video_id, baixado, nota, quando) VALUES (?,?,?,?)",
                (vid, 1 if baixado else 0, nota, agora_iso()))


def data_do_video(v) -> tuple[str | None, bool]:
    """(AAAAMMDD, exata?)"""
    if v["data_exata"]:
        return v["data_exata"], True
    return ts_para_data(v["ts_aprox"]), False


SITUACOES = {
    "salvo": (_t("Salvo"), "#3ddc84"),
    "salvo_aqui": (_t("Salvo pelo EternalTube"), "#3ddc84"),
    "marcado": (_t("Marcado como salvo"), "#3ddc84"),
    "so_audio": (_t("Só o áudio"), "#4dd0e1"),
    "conferir": (_t("Conferir (título igual, duração diferente)"), "#ffd43b"),
    "falta": (_t("Falta"), "#ff5c5c"),
}
CONTA_COMO_SALVO = {"salvo", "salvo_aqui", "marcado"}


def situacao_dos_videos(banco: Banco, ids) -> dict:
    """id → {'situacao', 'arquivos': [(caminho, tipo, como)], 'pagina': bool}"""
    ids = list(ids)
    saida = {i: {"situacao": "falta", "arquivos": [], "pagina": False} for i in ids}
    if not ids:
        return saida
    aplicar_movidos_do_ambario(banco)
    for k in range(0, len(ids), 500):
        parte = ids[k:k + 500]
        marcas = "(" + ",".join("?" * len(parte)) + ")"
        for r in banco.q(f"""SELECT l.video_id, l.caminho, l.como, a.tipo FROM ligacoes l
                             JOIN arquivos a ON a.caminho = l.caminho WHERE l.video_id IN {marcas}""", parte):
            saida[r["video_id"]]["arquivos"].append((r["caminho"], r["tipo"], r["como"]))
        for r in banco.q(f"SELECT video_id, arquivo, pagina_html, pagina_tiff FROM downloads WHERE video_id IN {marcas}", parte):
            s = saida[r["video_id"]]
            if r["arquivo"] and os.path.exists(r["arquivo"]):
                s["eternaltube"] = r["arquivo"]
                if (r["pagina_html"] and os.path.exists(r["pagina_html"])):
                    s["pagina"] = r["pagina_html"]
        for r in banco.q(f"SELECT video_id, pagina_html, quando FROM paginas WHERE video_id IN {marcas} ORDER BY quando, rowid", parte):
            if r["pagina_html"] and os.path.exists(r["pagina_html"]):
                saida[r["video_id"]]["pagina"] = r["pagina_html"]          # o print mais recente
        for r in banco.q(f"SELECT video_id, baixado FROM marcas WHERE video_id IN {marcas}", parte):
            saida[r["video_id"]]["marca"] = bool(r["baixado"])
    for vid, s in saida.items():
        boas = [a for a in s["arquivos"] if a[2] != "titulo_duracao_diferente"]
        if s.get("eternaltube") and any(a[1] == "video" for a in boas):
            s["situacao"] = "salvo_aqui"
        elif any(a[1] == "video" for a in boas):
            s["situacao"] = "salvo"
        elif s.get("marca") is True:
            s["situacao"] = "marcado"
        elif any(a[1] == "audio" for a in boas):
            s["situacao"] = "so_audio"
        elif s["arquivos"]:
            s["situacao"] = "conferir"
        if s.get("marca") is False and s["situacao"] == "marcado":
            s["situacao"] = "falta"
    return saida


def avaliar_colecao(banco: Banco, colecao_id: int) -> dict:
    col = banco.um("SELECT * FROM colecoes WHERE id=?", (colecao_id,))
    if col is None:
        raise ErroEternalTube(_t("Essa pesquisa não existe mais."))
    cid, termo = col["canal_id"], col["termo"] or ""
    canal = banco.canal(cid)
    todos = banco.videos_do_canal(cid)
    alts = alternativas_do_termo(termo)
    manual = {r["video_id"]: bool(r["incluir"]) for r in
              banco.q("SELECT video_id, incluir FROM colecao_manual WHERE colecao_id=?", (colecao_id,))}
    pela_busca = {r["video_id"] for r in banco.q("SELECT video_id FROM busca_youtube WHERE colecao_id=?",
                                                 (colecao_id,))} if col["com_busca"] else set()
    membros, fora = [], []
    for v in todos:
        como = casa_termo(v["titulo"], alts) if alts else "exato"
        if not como and v["id"] in pela_busca:
            como = "busca"
        if v["id"] in manual:
            if manual[v["id"]]:
                como = como or "manual"
            else:
                fora.append(v)
                continue
        if como:
            membros.append((v, como))
    sit = situacao_dos_videos(banco, [v["id"] for v, _ in membros])
    itens = []
    for v, como in membros:
        data, exata = data_do_video(v)
        s = sit[v["id"]]
        itens.append({
            "id": v["id"], "titulo": v["titulo"], "duracao": v["duracao"], "data": data, "exata": exata,
            "views": v["views"], "aba": v["aba"], "ordem": v["ordem"], "saiu": v["saiu_em"],
            "situacao": s["situacao"], "arquivos": s["arquivos"], "pagina": s.get("pagina"),
            "como": como, "ts": v["ts_exato"] or v["ts_aprox"] or 0, "erro": v["situacao"],
        })
    # mais antigo primeiro: data exata quando há; senão a posição na aba (que é cronológica)
    itens.sort(key=lambda i: (i["ts"] if i["exata"] else (i["ts"] or 0), i["ordem"] or 0))
    n = len(itens)
    salvos = [i for i in itens if i["situacao"] in CONTA_COMO_SALVO]
    contagem = {k: sum(1 for i in itens if i["situacao"] == k) for k in SITUACOES}
    dur_total = sum(i["duracao"] or 0 for i in itens)
    dur_salva = sum(i["duracao"] or 0 for i in salvos)
    datas = [i["data"] for i in itens if i["data"]]
    sit_canal = situacao_dos_videos(banco, [v["id"] for v in todos]) if alts else sit
    salvos_canal = sum(1 for s in sit_canal.values() if s["situacao"] in CONTA_COMO_SALVO)
    return {
        "colecao": dict(col), "canal": dict(canal) if canal else {"id": cid, "nome": cid},
        "termo": termo, "itens": itens, "fora": [dict(v) for v in fora],
        "total": n, "salvos": len(salvos), "faltam": contagem["falta"],
        "so_audio": contagem["so_audio"], "conferir": contagem["conferir"], "contagem": contagem,
        "porcentagem": (100.0 * len(salvos) / n) if n else 0.0,
        "duracao_total": dur_total, "duracao_salva": dur_salva,
        "primeira": min(datas) if datas else None, "ultima": max(datas) if datas else None,
        "sem_data_exata": sum(1 for i in itens if not i["exata"]),
        "mais_antigos": itens[:5], "sairam": [i for i in itens if i["saiu"]],
        "canal_total": len(todos), "canal_salvos": salvos_canal,
        "canal_porcentagem": (100.0 * salvos_canal / len(todos)) if todos else 0.0,
    }


# ════════════════════════════════════════════════════════════════════════════
# Download
# ════════════════════════════════════════════════════════════════════════════
LIMITE_CAMINHO = 245          # o Windows tropeça perto de 260


LARGURA_CANAL = 30


def larguras_de_titulo(base: str, pasta_por_video: bool, folga_id: int = 0) -> tuple[int, int]:
    """Quantos caracteres do título cabem no nome da pasta e do arquivo sem passar do limite
    de caminho do Windows (contando o canal, a data, o [ID] e a extensão mais longa).
    A pasta leva só o começo do título (até 40) para sobrar espaço ao nome do arquivo, que é
    o que os players mostram: com 'C:\\Users\\…\\Videos\\SALVO DO YOUTUBE', 73 caracteres."""
    absoluto = base if re.match(r"^[A-Za-z]:[\\/]|^\\\\", base or "") else os.path.abspath(base or ".")
    sobra = LIMITE_CAMINHO - len(absoluto) - 1 - LARGURA_CANAL - 1
    sobra -= folga_id * (2 if pasta_por_video else 1)      # (1.3) outros sites: IDs mais longos que os 11 do YouTube
    t_pasta = 0
    if pasta_por_video:
        sobra -= 13 + 14 + 1          # 'AAAA-MM-DD - ' + ' [ID]' da pasta + '/'
        t_pasta = max(20, min(40, sobra - 70))
        sobra -= t_pasta
    sobra -= 14 + 16                  # ' [ID]' + '.info.json'/'.f251.webm.part'
    return t_pasta, max(25, min(100 if pasta_por_video else 120, sobra))


FOLGA_ID_OUTROS = 20


def modelo_de_saida(cfg: Config, youtube: bool = True) -> str:
    """YouTube: Canal/AAAA-MM-DD - Título [ID]/Título [ID].mkv.
    (1.3) Outros sites: a série, o canal ou quem enviou — e, se o site não diz (BBC iPlayer), o
    domínio (bbc.co.uk) — no lugar do canal; a data de envio ou de lançamento."""
    base = cfg.get("pasta")
    t_pasta, t_arq = larguras_de_titulo(base, cfg.get("pasta_por_video", True), 0 if youtube else FOLGA_ID_OUTROS)
    if youtube:
        canal = _t("%(channel,uploader|Sem canal).{LARGURA_CANAL}s", LARGURA_CANAL=LARGURA_CANAL)
        data = "%(upload_date>%Y-%m-%d|0000-00-00)s"
    else:
        canal = _t("%(series,channel,uploader,webpage_url_domain|Outros sites).{LARGURA_CANAL}s", LARGURA_CANAL=LARGURA_CANAL)
        data = "%(upload_date>%Y-%m-%d,release_date>%Y-%m-%d|0000-00-00)s"
    arquivo = f"%(title).{t_arq}s [%(id)s].%(ext)s"
    if cfg.get("pasta_por_video", True):
        pasta = f"{data} - %(title).{t_pasta}s [%(id)s]"
        return f"{canal}/{pasta}/{arquivo}"
    return f"{canal}/{arquivo}"


def args_de_legendas(cfg: Config, youtube: bool = True) -> list[str]:
    """(1.3) 'enviadas': as legendas que o canal/site publicou (todas as línguas).
    'automaticas': + a legenda automática do YouTube no idioma do vídeo — as traduções automáticas
    para outras línguas (centenas de arquivos, e o YouTube bloqueia por excesso) ficam de fora.
    No YouTube o yt-dlp embute no MKV; nos outros sites quem embute é o EternalTube
    (embutir_legendas), porque o TTML da BBC & cia. não entra direto no MKV — o original fica ao lado."""
    escolha = cfg.get("legendas", "enviadas")
    if escolha not in ("enviadas", "automaticas"):
        return []
    a = ["--write-subs", "--sub-langs", "all,-live_chat"]
    if escolha == "automaticas":
        a += ["--write-auto-subs"]
        if youtube:
            a += ["--extractor-args", "youtube:skip=translated_subs"]
    if youtube:
        a += ["--embed-subs"]
    return a


PROGRESSO = ("download:ETPROG\t%(info.id)s\t%(info.format_id)s\t%(progress.status)s\t"
             "%(progress.downloaded_bytes)s\t%(progress.total_bytes)s\t%(progress.total_bytes_estimate)s\t"
             "%(progress.speed)s\t%(progress.eta)s\t%(progress.fragment_index)s\t%(progress.fragment_count)s")
POS = "postprocess:ETPOS\t%(info.id)s\t%(progress.postprocessor)s\t%(progress.status)s"
INICIO = ("video:ETINI\t%(.{id,title,channel,channel_id,duration,format_id,resolution,fps,vcodec,acodec,"
          "filesize,filesize_approx,upload_date,ext})j")
FIM = "after_move:ETFIM\t%(id)s\t%(filepath)s"


def argumentos_de_download(cfg: Config, url: str, modo: str | None = None, youtube: bool | None = None) -> list[str]:
    modo = modo or cfg.get("modo", "video")
    youtube = eh_youtube(url) if youtube is None else youtube
    a = ["--newline", "--progress", "--no-playlist", "--ignore-errors",
         "--retries", "10", "--fragment-retries", "10", "--concurrent-fragments", "4",
         "--write-info-json", "--write-thumbnail", "--no-write-playlist-metafiles",
         "--embed-metadata", "--embed-thumbnail",
         "-P", cfg.get("pasta"), "-o", modelo_de_saida(cfg, youtube),
         "--progress-template", PROGRESSO, "--progress-template", POS,
         "--print", INICIO, "--print", FIM]
    if modo == "video":
        # o melhor vídeo + o melhor áudio, juntados sem recodificar; o MKV aceita qualquer codec
        a += ["-f", "bv*+ba/b", "--merge-output-format", "mkv", "--remux-video", "mkv",
              "--embed-chapters", "--embed-info-json"]
        a += args_de_legendas(cfg, youtube)
    elif modo == "audio_original":
        a += ["-f", "ba/b", "-x", "--audio-format", "best", "--embed-chapters"]
    elif modo == "audio_flac":
        a += ["-f", "ba/b", "-x", "--audio-format", "flac", "--embed-chapters"]
    else:
        raise ErroEternalTube(_t("Modo desconhecido: {modo}", modo=modo))
    return a + [url]


class Download:
    """Um vídeo na fila. `executar` roda o yt-dlp e chama ao_evento(tipo, dados):
    'inicio' (dados do vídeo), 'progresso' (fração, velocidade, falta, parte),
    'etapa' (texto), 'aviso' (texto)."""

    def __init__(self, url: str, modo: str = "video", info_json: str | None = None, youtube: bool | None = None):
        self.url = url
        self.modo = modo
        self.info_json = info_json          # testes: --load-info-json no lugar do endereço
        self.youtube = eh_youtube(url) if youtube is None else youtube      # (1.3) outros sites
        self.id = id_do_video(url) if self.youtube else None
        self.legendas = {}                  # (1.3) o que o EternalTube embutiu (outros sites)
        self.info_inicio = {}
        self.arquivo = None
        self.avisos = []
        self.erro = None
        self.partes_vistas = []

    def executar(self, motor: Motor, cfg: Config, ao_evento=None, parar=None) -> Resultado:
        ev = ao_evento or (lambda *a: None)

        def linha(fonte, l):
            if l.startswith("ETINI\t"):
                try:
                    self.info_inicio = json.loads(l[6:])
                    self.id = self.info_inicio.get("id") or self.id
                except ValueError:
                    pass
                ev("inicio", self.info_inicio)
            elif l.startswith("ETPROG\t"):
                p = l.split("\t")
                if len(p) < 11:
                    return
                _, vid, fmt, status, baixado, total, estimado, vel, eta, fi, fc = p[:11]
                if fmt not in self.partes_vistas:
                    self.partes_vistas.append(fmt)
                f = lambda x: float(x) if x not in ("NA", "None", "") else None  # noqa: E731
                tot = f(total) or f(estimado)
                frac = (f(baixado) / tot) if tot and f(baixado) is not None else None
                if frac is None and f(fi) and f(fc):
                    frac = f(fi) / f(fc)
                ev("progresso", {"fracao": frac, "velocidade": f(vel), "falta": f(eta), "parte": fmt,
                                 "partes": list(self.partes_vistas), "baixado": f(baixado), "total": tot,
                                 "status": status})
            elif l.startswith("ETPOS\t"):
                p = l.split("\t")
                if len(p) >= 4 and p[3] == "started":
                    ev("etapa", NOMES_POS.get(p[2], p[2]))
            elif l.startswith("ETFIM\t"):
                p = l.split("\t", 2)
                if len(p) == 3:
                    self.arquivo = p[2]
            elif l.startswith("WARNING:"):
                txt = l[8:].strip()
                self.avisos.append(txt)
                if "challenge solving failed" in txt or "JavaScript runtime" in txt:
                    ev("aviso", _t("O yt-dlp não conseguiu resolver o desafio do YouTube: alguns formatos "
                                "(às vezes os de maior qualidade) podem faltar. Atualize o yt-dlp."))
            elif l.startswith("ERROR:"):
                self.erro = l[6:].strip()

        args = argumentos_de_download(cfg, self.url, self.modo, self.youtube)
        if self.info_json:
            args = args[:-1] + ["--load-info-json", self.info_json]
        r = motor.rodar(args, ao_linha=linha, parar=parar)
        if r.ok and not self.arquivo:
            # já estava baixado (o yt-dlp não move nada) ou o print não veio: procurar pelo [ID]
            self.arquivo = procurar_arquivo_do_video(cfg, self.id)
        if r.ok and self.arquivo and not self.youtube and self.modo == "video" \
                and cfg.get("legendas", "enviadas") != "nenhuma" and os.path.exists(self.arquivo):
            try:
                self.legendas = embutir_legendas(motor, self.arquivo, ao_etapa=lambda t: ev("etapa", t), parar=parar)
            except ErroEternalTube as e:
                self.legendas = {"embutidas": [], "avisos": [str(e)]}
            for a in self.legendas.get("avisos") or []:
                self.avisos.append(a)
                ev("aviso", a)
        if not self.erro and r.rc != 0 and not r.parado:
            self.erro = "\n".join(r.mensagens_de_erro()) or "\n".join(r.erros[-3:]) or _t("código {rc}", rc=r.rc)
        return r


# ── Legendas de outros sites (1.3) ──────────────────────────────────────────
EXT_LEGENDA_DIRETA = {".srt", ".vtt", ".ass", ".ssa"}          # entram no MKV como estão
EXT_LEGENDA_TTML = {".ttml", ".dfxp", ".xml"}                   # BBC & cia.: convertidas para SRT só dentro do MKV
EXT_LEGENDA_TODAS = EXT_LEGENDA_DIRETA | EXT_LEGENDA_TTML | {".json3", ".srv1", ".srv2", ".srv3", ".lrc"}
MARCA_LEGENDA = "ETERNALTUBE_ORIGEM"


def legendas_ao_lado(arquivo: str) -> list[tuple[str, str]]:
    """[(caminho, idioma)] das legendas '<nome do vídeo>.<idioma>.<ext>' ao lado do vídeo."""
    pasta = os.path.dirname(arquivo) or "."
    stem = os.path.splitext(os.path.basename(arquivo))[0]
    achadas = []
    for f in sorted(os.listdir(pasta)):
        ext = os.path.splitext(f)[1].lower()
        if ext in EXT_LEGENDA_TODAS and f.startswith(stem + ".") and not f.endswith(".info.json"):
            idioma = f[len(stem) + 1:-len(ext)]
            if idioma and "." not in idioma:
                achadas.append((os.path.join(pasta, f), idioma))
    return achadas


def idioma_iso639_2(codigo: str) -> str:
    base = (codigo or "").split("-")[0].lower()
    if len(base) == 3:
        return base
    try:
        from yt_dlp.utils import ISO639Utils
        return ISO639Utils.short2long(base) or "und"
    except Exception:  # noqa: BLE001 — sem o módulo: tabela curta
        return {"en": "eng", "pt": "por", "es": "spa", "fr": "fra", "de": "deu", "it": "ita", "ja": "jpn",
                "nl": "nld", "cy": "cym", "gd": "gla", "ga": "gle"}.get(base, "und")


def _ttml_para_srt(dados: bytes) -> str:
    try:
        from yt_dlp.utils import dfxp2srt
    except ImportError:
        raise ErroEternalTube(_t("Para embutir legendas TTML é preciso o yt-dlp como módulo do Python "
                              "(pip install yt-dlp); o arquivo .ttml original ficou ao lado do vídeo."))
    return dfxp2srt(dados)


def _streams(ffprobe: str, caminho: str) -> tuple[list, float | None]:
    r = subprocess.run([ffprobe, "-v", "error", "-show_entries", "stream=index,codec_type:stream_tags:format=duration",
                        "-of", "json", caminho], capture_output=True, timeout=120,
                       creationflags=0x08000000 if WINDOWS else 0)
    d = json.loads(r.stdout.decode("utf-8", "replace") or "{}")
    try:
        dur = float((d.get("format") or {}).get("duration"))
    except (TypeError, ValueError):
        dur = None
    return d.get("streams") or [], dur


def legendas_do_pacote(arquivo: str, info: dict | None = None) -> list[dict]:
    """As legendas ao lado do vídeo, para a ficha: idioma, arquivo e se é a automática."""
    info = info or {}
    enviadas = set((info.get("subtitles") or {}).keys())
    automaticas = set((info.get("automatic_captions") or {}).keys())
    return [{"arquivo": os.path.basename(c), "idioma": i,
             "automatica": i in automaticas and i not in enviadas}
            for c, i in legendas_ao_lado(arquivo)]


def nome_do_site(info: dict) -> str:
    """'YouTube' ou o domínio do site (bbc.co.uk, vimeo.com…)."""
    ek = (info or {}).get("extractor_key") or (info or {}).get("extractor") or ""
    url = (info or {}).get("webpage_url") or ""
    if ek.lower().startswith("youtube") or RE_YOUTUBE.match(url) or (not url and not ek):
        return "YouTube"
    dom = (info or {}).get("webpage_url_domain")
    if not dom:
        m = re.match(r"https?://(?:www\.)?([^/:?#]+)", url)
        dom = m.group(1) if m else ""
    return dom or ek or "site"


def embutir_legendas(motor: Motor, arquivo: str, ao_etapa=None, parar=None) -> dict:
    """Embute no MKV, SEM RECODIFICAR o vídeo e o áudio (-c copy), as legendas que o yt-dlp
    deixou ao lado (outros sites). SRT/VTT/ASS entram como estão; TTML (BBC iPlayer) entra
    convertido para SRT, e o .ttml original continua ao lado do vídeo. Cada faixa leva o idioma
    e a marca do arquivo de origem — rodar de novo não duplica. Confere a contagem de faixas e a
    duração antes de trocar o arquivo."""
    etapa = ao_etapa or (lambda t: None)
    res = {"embutidas": [], "avisos": []}
    if os.path.splitext(arquivo)[1].lower() != ".mkv":
        return res
    ff, fp = motor.ffmpeg() or shutil.which("ffmpeg"), motor.ffprobe()
    lado = legendas_ao_lado(arquivo)
    if not lado:
        return res
    if not ff or not fp:
        res["avisos"].append(_t("Sem o FFmpeg/ffprobe: as legendas ficaram só ao lado do vídeo."))
        return res
    antes, dur_antes = _streams(fp, arquivo)
    ja = {(s.get("tags") or {}).get(MARCA_LEGENDA) for s in antes if s.get("codec_type") == "subtitle"}
    n_leg = sum(1 for s in antes if s.get("codec_type") == "subtitle")
    entradas = []
    tmp = tempfile.mkdtemp(prefix="eternaltube_legendas_")
    try:
        for caminho, idioma in lado:
            nome = os.path.basename(caminho)
            ext = os.path.splitext(nome)[1].lower()
            if nome in ja:
                continue
            if ext in EXT_LEGENDA_DIRETA:
                entradas.append((caminho, idioma, nome, ext[1:].upper()))
            elif ext in EXT_LEGENDA_TTML:
                with open(caminho, "rb") as f:
                    srt = _ttml_para_srt(f.read())
                if not srt.strip():
                    res["avisos"].append(_t("Legenda vazia ou ilegível: {nome} (ficou ao lado do "
                                            "vídeo).", nome=nome))
                    continue
                conv = os.path.join(tmp, f"{len(entradas)}.srt")
                with open(conv, "w", encoding="utf-8") as f:
                    f.write(srt)
                entradas.append((conv, idioma, nome, "TTML→SRT"))
            else:
                res["avisos"].append(_t("Legenda em formato que o MKV não leva ({ext}): {nome} "
                                        "ficou ao lado do vídeo.", ext=ext[1:], nome=nome))
        if not entradas:
            return res
        if parar is not None and parar.is_set():
            raise ErroEternalTube(_t("Parado."))
        etapa(_t("Embutindo as legendas (sem recodificar)…"))
        saida = os.path.splitext(arquivo)[0] + ".legendas.temp.mkv"
        cmd = [ff, "-v", "error", "-nostdin", "-y", "-i", arquivo]
        for c, *_ in entradas:
            cmd += ["-i", c]
        cmd += ["-map", "0"] + sum((["-map", f"{k + 1}:0"] for k in range(len(entradas))), [])
        cmd += ["-c", "copy", "-map_metadata", "0", "-map_chapters", "0"]
        for k, (_, idioma, nome, como) in enumerate(entradas):
            n = n_leg + k
            cmd += [f"-metadata:s:s:{n}", f"language={idioma_iso639_2(idioma)}",
                    f"-metadata:s:s:{n}", f"title={idioma} ({como})",
                    f"-metadata:s:s:{n}", f"{MARCA_LEGENDA}={nome}"]
        cmd.append(saida)
        r = subprocess.run(cmd, capture_output=True, timeout=3600, creationflags=0x08000000 if WINDOWS else 0)
        if r.returncode != 0 or not os.path.exists(saida):
            if os.path.exists(saida):
                os.remove(saida)
            res["avisos"].append(_t("Não deu para embutir as legendas (ficaram ao lado do vídeo): ")
                                 + r.stderr.decode("utf-8", "replace").strip()[-300:])
            return res
        depois, dur_depois = _streams(fp, saida)
        if len(depois) != len(antes) + len(entradas) or \
                (dur_antes and dur_depois and abs(dur_depois - dur_antes) > 0.5):
            os.remove(saida)
            res["avisos"].append(_t("As legendas não foram embutidas: o arquivo novo não conferiu "
                                 "(faixas ou duração diferentes). Elas ficaram ao lado do vídeo."))
            return res
        os.replace(saida, arquivo)
        res["embutidas"] = [{"arquivo": nome, "idioma": idioma, "como": como} for _, idioma, nome, como in entradas]
        return res
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


NOMES_POS = {
    "Merger": _t("Juntando vídeo e áudio (sem recodificar)…"),
    "FFmpegMerger": _t("Juntando vídeo e áudio (sem recodificar)…"),
    "FFmpegVideoRemuxer": _t("Passando para MKV (sem recodificar)…"),
    "VideoRemuxer": _t("Passando para MKV (sem recodificar)…"),
    "FFmpegEmbedSubtitle": _t("Embutindo as legendas…"),
    "EmbedSubtitle": _t("Embutindo as legendas…"),
    "FFmpegMetadata": _t("Gravando os metadados no arquivo…"),
    "Metadata": _t("Gravando os metadados no arquivo…"),
    "EmbedThumbnail": _t("Embutindo a miniatura…"),
    "FFmpegExtractAudio": _t("Separando o áudio…"),
    "ExtractAudio": _t("Separando o áudio…"),
    "MoveFiles": _t("Movendo para a pasta…"),
    "FFmpegFixupM4a": _t("Ajustando o contêiner…"),
}


def procurar_arquivo_do_video(cfg: Config, vid: str) -> str | None:
    if not vid:
        return None
    base = cfg.get("pasta")
    marca = f"[{vid}]"
    melhor = None
    for dirpath, dirnames, filenames in os.walk(base):
        for f in filenames:
            ext = os.path.splitext(f)[1].lower()
            if marca in f and (ext in EXT_VIDEO or ext in EXT_AUDIO) and ".temp." not in f \
                    and not re.search(r"\.f\d+\.", f):
                c = os.path.join(dirpath, f)
                if melhor is None or os.path.getsize(c) > os.path.getsize(melhor):
                    melhor = c
    return melhor


def arquivos_do_pacote(arquivo_principal: str, vid: str) -> list[str]:
    """Tudo o que pertence ao vídeo na mesma pasta: mídia, .info.json, miniatura, legendas,
    página (o [ID] está no nome de todos)."""
    pasta = os.path.dirname(arquivo_principal)
    marca = f"[{vid}]"
    return sorted(os.path.join(pasta, f) for f in os.listdir(pasta)
                  if marca in f and not f.endswith((".part", ".ytdl", ".tmp", ".sha256")))


def sha256_de(caminho: str, bloco=4 * 1024 * 1024, parar=None) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        while True:
            if parar is not None and parar.is_set():
                raise ErroEternalTube(_t("Parado."))
            b = f.read(bloco)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def escrever_lista_sha256(arquivo_principal: str, vid: str, ja_calculados: dict | None = None) -> str:
    """'<título> [ID].sha256' no formato do sha256sum (dá para conferir com
    `sha256sum -c` ou com o próprio EternalTube): a prova de que nada mudou depois."""
    pasta = os.path.dirname(arquivo_principal)
    ja = dict(ja_calculados or {})
    linhas = []
    for c in arquivos_do_pacote(arquivo_principal, vid):
        h = ja.get(c) or sha256_de(c)
        ja[c] = h
        linhas.append(f"{h}  {os.path.basename(c)}")
    destino = os.path.splitext(arquivo_principal)[0] + ".sha256"
    _gravar_atomico(Path(destino), ("\n".join(linhas) + "\n").encode("utf-8"))
    return destino


def escrever_lista_sha256_de(destino: str, arquivos, ja_calculados: dict | None = None) -> str:
    """Lista SHA-256 (formato do sha256sum) de arquivos da mesma pasta do `destino`."""
    ja = dict(ja_calculados or {})
    linhas = []
    for c in arquivos:
        if not c or not os.path.exists(c):
            continue
        h = ja.get(c) or sha256_de(c)
        linhas.append(f"{h}  {os.path.basename(c)}")
    _gravar_atomico(Path(destino), ("\n".join(linhas) + "\n").encode("utf-8"))
    return destino


def base_livre_para_print(arquivo: str, quando: datetime | None = None) -> str:
    """Nome (sem extensão, com a pasta) para a página de um arquivo que já existe:
    o próprio nome do arquivo, se ainda não houver página nem .info.json com ele; senão
    '<nome> - print AAAA-MM-DD' (e a hora, se no mesmo dia). Prints anteriores e o .info.json
    original nunca são sobrescritos."""
    quando = quando or datetime.now()
    stem = os.path.splitext(arquivo)[0]

    def livre(b):
        return not any(os.path.exists(b + ext) for ext in (".html", ".tiff", ".info.json", ".sha256"))

    def curto(b, sufixo):
        sobra = LIMITE_CAMINHO - len(sufixo) - len(".info.json")
        return (b[:sobra] if len(b) > sobra else b) + sufixo

    if livre(stem) and len(stem) + 10 <= LIMITE_CAMINHO:
        return stem
    for sufixo in (f" - print {quando:%Y-%m-%d}", f" - print {quando:%Y-%m-%d %Hh%M}",
                   f" - print {quando:%Y-%m-%d %Hh%Mm%S}"):
        b = curto(stem, sufixo)
        if livre(b):
            return b
    return curto(stem, f" - print {quando:%Y%m%d%H%M%S%f}")


RE_MINIATURA = (".webp", ".jpg", ".jpeg", ".png")


def metadados_para_pagina(motor: Motor, vid: str, pasta: str, base_nome: str, parar=None) -> dict:
    """Lê AGORA no YouTube (sem baixar o vídeo) o .info.json completo e a miniatura original,
    gravados como '<base>.info.json' e '<base>.<ext>' na pasta do arquivo."""
    r = motor.rodar(["--skip-download", "--write-info-json", "--write-thumbnail", "--ignore-no-formats-error",
                     "--no-playlist", "--no-overwrites", "-P", pasta, "-o", base_nome.replace("%", "%%") + ".%(ext)s",
                     url_do_video(vid)], parar=parar, timeout=240)
    if r.parado:
        raise ErroEternalTube(_t("Parado."))
    info = os.path.join(pasta, base_nome + ".info.json")
    if not os.path.exists(info):
        msg = "\n".join(r.mensagens_de_erro()) or "\n".join(r.erros[-4:]) or _t("código {rc}", rc=r.rc)
        raise ErroEternalTube(_t("O yt-dlp não conseguiu ler os dados do vídeo {vid}:\n{msg}", vid=vid, msg=msg))
    mini = next((os.path.join(pasta, base_nome + e) for e in RE_MINIATURA
                 if os.path.exists(os.path.join(pasta, base_nome + e))), None)
    incompletos = any("challenge" in a.lower() or "javascript runtime" in a.lower() for a in r.avisos())
    return {"info": info, "miniatura": mini, "formatos_incompletos": incompletos}


def formatos_escolhidos(info: dict) -> list[dict]:
    """Os formatos que o yt-dlp escolheu (vídeo, áudio). O .info.json gravado pelo yt-dlp NÃO
    traz 'requested_formats' (ele tira ao gravar; só o -J tem): procura cada parte do
    'format_id' (135+251) na lista 'formats'."""
    if info.get("requested_formats"):
        return list(info["requested_formats"])
    por_id = {str(f.get("format_id")): f for f in info.get("formats") or []}
    return [por_id[i] for i in str(info.get("format_id") or "").split("+") if i in por_id]


def melhor_formato_hoje(info: dict) -> dict | None:
    """O que o yt-dlp escolheria baixar hoje (melhor vídeo + melhor áudio)."""
    esc = formatos_escolhidos(info)
    if esc:
        fv = next((f for f in esc if f.get("vcodec") not in (None, "none")), None)
        fa = next((f for f in esc if f.get("acodec") not in (None, "none")), None)
    else:
        fv = info if info.get("vcodec") not in (None, "none") else None
        fa = info if info.get("acodec") not in (None, "none") else None
    if not fv and not fa:
        return None
    return {"altura": (fv or {}).get("height"), "largura": (fv or {}).get("width"), "fps": (fv or {}).get("fps"),
            "vcodec": (fv or {}).get("vcodec"), "acodec": (fa or {}).get("acodec"),
            "formatos": info.get("format_id") or "+".join(str(f.get("format_id")) for f in (fv, fa) if f)}


def registrar_pagina(banco: Banco, vid: str, arquivo: str, html: str | None, tiff: str | None):
    banco.x("INSERT OR REPLACE INTO paginas (video_id, arquivo, pagina_html, pagina_tiff, quando) VALUES (?,?,?,?,?)",
            (vid, arquivo, html, tiff, agora_iso()))
    if not banco.um("SELECT 1 FROM ligacoes WHERE video_id=? AND caminho=?", (vid, arquivo)):
        banco.x("INSERT OR REPLACE INTO ligacoes (video_id, caminho, como) VALUES (?,?,?)", (vid, arquivo, "pagina"))


def arquivo_preferido(arquivos) -> str | None:
    """Dos arquivos ligados a um vídeo [(caminho, tipo, como)], o que vai na página: vídeo
    antes de áudio, e o que existe."""
    bons = [a for a in arquivos if a[0] and os.path.exists(a[0])]
    bons.sort(key=lambda a: (a[1] != "video", a[2] == "titulo_duracao_diferente"))
    return bons[0][0] if bons else None


def conferir_lista_sha256(caminho_lista: str) -> list[tuple[str, str]]:
    """[(arquivo, 'ok'|'diferente'|'faltando')]"""
    pasta = os.path.dirname(caminho_lista)
    saida = []
    with open(caminho_lista, encoding="utf-8") as f:
        for linha in f:
            partes = linha.rstrip("\n").split("  ", 1)
            if len(partes) != 2:
                continue
            h, nome = partes
            c = os.path.join(pasta, nome)
            if not os.path.exists(c):
                saida.append((nome, "faltando"))
            else:
                saida.append((nome, "ok" if sha256_de(c) == h else _t("diferente")))
    return saida


def ler_info_json(arquivo_principal: str, vid: str) -> dict | None:
    pasta = os.path.dirname(arquivo_principal)
    for f in os.listdir(pasta):
        if f"[{vid}]" in f and f.endswith(".info.json"):
            with open(os.path.join(pasta, f), encoding="utf-8") as h:
                return json.load(h)
    return None


def miniatura_do_pacote(arquivo_principal: str, vid: str) -> str | None:
    pasta = os.path.dirname(arquivo_principal)
    for f in sorted(os.listdir(pasta)):
        if f"[{vid}]" in f and os.path.splitext(f)[1].lower() in (".webp", ".jpg", ".jpeg", ".png"):
            return os.path.join(pasta, f)
    return None


def tecnico_do_arquivo(motor: Motor, caminho: str) -> dict:
    """Ficha técnica do arquivo salvo (para a página): contêiner, vídeo, áudio, legendas."""
    ffprobe = motor.ffprobe()
    if not ffprobe:
        return {}
    try:
        r = subprocess.run([ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", caminho],
                           capture_output=True, timeout=60, creationflags=0x08000000 if WINDOWS else 0)
        d = json.loads(r.stdout.decode("utf-8", "replace") or "{}")
    except (OSError, ValueError, subprocess.SubprocessError):
        return {}
    fmt = d.get("format") or {}
    v, a, s = [], [], []
    for st in d.get("streams") or []:
        t = st.get("codec_type")
        if t == "video" and not (st.get("disposition") or {}).get("attached_pic") \
                and st.get("codec_name") not in ("mjpeg", "png", "webp"):
            fps = st.get("avg_frame_rate") or st.get("r_frame_rate") or ""
            try:
                n, d_ = fps.split("/")
                fps = float(n) / float(d_) if float(d_) else None
            except (ValueError, ZeroDivisionError):
                fps = None
            v.append({"codec": st.get("codec_name"), "perfil": st.get("profile"), "largura": st.get("width"),
                      "altura": st.get("height"), "fps": fps, "pix": st.get("pix_fmt"),
                      "cor": st.get("color_transfer"), "bits": st.get("bits_per_raw_sample")})
        elif t == "audio":
            a.append({"codec": st.get("codec_name"), "taxa": st.get("sample_rate"),
                      "canais": st.get("channels"), "layout": st.get("channel_layout"),
                      "idioma": (st.get("tags") or {}).get("language")})
        elif t == "subtitle":
            s.append({"codec": st.get("codec_name"), "idioma": (st.get("tags") or {}).get("language")})
    try:
        dur = float(fmt.get("duration"))
    except (TypeError, ValueError):
        dur = None
    return {"conteiner": fmt.get("format_name"), "tamanho": int(fmt.get("size") or 0) or None,
            "duracao": dur, "video": v, "audio": a, "legendas": s}


def registrar_download(banco: Banco, vid: str, arquivo: str, modo: str, html=None, tiff=None, sha=None):
    banco.x("""INSERT OR REPLACE INTO downloads (video_id, arquivo, pasta, pagina_html, pagina_tiff, quando, modo, sha256)
               VALUES (?,?,?,?,?,?,?,?)""",
            (vid, arquivo, os.path.dirname(arquivo), html, tiff, agora_iso(), modo, sha))
    try:
        st = os.stat(arquivo)
    except OSError:
        return
    ext = os.path.splitext(arquivo)[1].lower()
    tipo = "audio" if (modo or "").startswith("audio") or ext in EXT_AUDIO else "video"
    raiz = None
    for r in banco.q("SELECT DISTINCT pasta_raiz FROM arquivos"):
        if r["pasta_raiz"] and os.path.normcase(arquivo).startswith(os.path.normcase(r["pasta_raiz"])):
            raiz = r["pasta_raiz"]
    banco.x("""INSERT OR REPLACE INTO arquivos (caminho, pasta_raiz, tamanho, mtime, tipo, duracao, chave, ids, visto)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (arquivo, raiz, st.st_size, st.st_mtime, tipo, None,
             chave_titulo(RE_ID_COLCHETES.sub("", Path(arquivo).stem)), json.dumps([vid]), agora_iso()))
    banco.x("INSERT OR REPLACE INTO ligacoes (video_id, caminho, como) VALUES (?,?,?)", (vid, arquivo, "eternaltube"))


def guardar_canal_no_pacote(cfg: Config, banco: Banco, cid: str, arquivo_principal: str) -> str | None:
    """Na pasta do canal: _canal/avatar.<ext> e _canal/canal.json (dados do canal no dia)."""
    c = banco.canal(cid)
    if not c:
        return None
    if cfg.get("pasta_por_video", True):
        pasta_canal = Path(arquivo_principal).parent.parent
    else:
        pasta_canal = Path(arquivo_principal).parent
    destino = pasta_canal / "_canal"
    try:
        destino.mkdir(parents=True, exist_ok=True)
        if c["avatar_arquivo"] and os.path.exists(c["avatar_arquivo"]):
            ext = os.path.splitext(c["avatar_arquivo"])[1]
            alvo = destino / ("avatar" + ext)
            if not alvo.exists() or alvo.stat().st_size != os.path.getsize(c["avatar_arquivo"]):
                shutil.copyfile(c["avatar_arquivo"], alvo)
        dados = {k: c[k] for k in c.keys() if k not in ("avatar_arquivo",)}
        dados["gravado_em"] = agora_iso()
        dados["programa"] = f"{PROGRAMA} {VERSAO}"
        _gravar_atomico(destino / "canal.json", json.dumps(dados, ensure_ascii=False, indent=2).encode("utf-8"))
        return str(destino)
    except OSError:
        return None



# ════════════════════════════════════════════════════════════════════════════
# (1.2) Ambário: cada vídeo salvo vai para o acervo do Ambário
# ════════════════════════════════════════════════════════════════════════════
# O EternalTube escreve uma "ficha" (JSON) por vídeo na caixa de entrada do Ambário (~/.ambario/entrada):
# o caminho do arquivo, os dados do YouTube (do .info.json ou do banco), a miniatura, as legendas e a página
# salva. Se o Ambário estiver aberto, ele é avisado na hora (127.0.0.1); se estiver fechado, recebe ao abrir.
# O Ambário MOVE o vídeo (e a página, o TIFF, o .info.json) para a pasta do acervo dele — nada fica duplicado — e
# anota cada mudança em ~/.ambario/movidos.jsonl. O EternalTube lê essas anotações e atualiza os caminhos dele,
# e procura vídeos também na pasta videos\ do acervo: o vídeo continua contando como salvo.
PASTA_AMBARIO = Path(os.environ.get("AMBARIO_PASTA") or (Path.home() / ".ambario"))
ENTRADA_AMBARIO = Path(os.environ.get("AMBARIO_ENTRADA") or (PASTA_AMBARIO / "entrada"))
FORMATO_FICHA = "eternaltube-ambario"
EXT_LEGENDA = (".vtt", ".srt")
RE_IDIOMA = re.compile(r"\.([a-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,2})$", re.I)


def _chave_arquivo(caminho: str) -> str:
    try:
        st = os.stat(caminho)
        return f"{st.st_size}-{int(st.st_mtime)}"
    except OSError:
        return ""


def _iso_da_data(yyyymmdd) -> str | None:
    t = str(yyyymmdd or "")
    if re.fullmatch(r"\d{8}", t):
        return f"{t[:4]}-{t[4:6]}-{t[6:]}"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", t):
        return t
    return None


def vizinhos_do_arquivo(arquivo: str) -> list[str]:
    """Os arquivos que acompanham um vídeo na mesma pasta: '<nome>.info.json', '<nome>.pt.vtt', '<nome>.webp',
    '<nome>.html', '<nome> - print 2026-12-06.html'… (o nome do vídeo sem a extensão é o começo de todos)."""
    pasta, nome = os.path.split(arquivo)
    stem = os.path.splitext(nome)[0]
    try:
        todos = os.listdir(pasta)
    except OSError:
        return []
    return sorted(os.path.join(pasta, f) for f in todos
                  if f != nome and (f.startswith(stem + ".") or f.startswith(stem + " - print"))
                  and not f.endswith((".part", ".ytdl", ".tmp")))


def _mais_novo(caminhos):
    caminhos = [c for c in caminhos if c and os.path.exists(c)]
    return max(caminhos, key=os.path.getmtime) if caminhos else None


def ficha_para_ambario(banco: Banco, arquivo: str, vid: str | None = None, pacote: dict | None = None) -> dict:
    """A ficha que o Ambário lê. Serve para o vídeo que acabou de baixar (com o pacote da página) e para os que já
    estavam nas pastas (Stacher7, yt-dlp): aí o que se sabe vem do .info.json ao lado e do banco do EternalTube."""
    arquivo = os.path.abspath(arquivo)
    viz = vizinhos_do_arquivo(arquivo)
    if vid and f"[{vid}]" in os.path.basename(arquivo):
        viz = sorted(set(viz) | set(c for c in arquivos_do_pacote(arquivo, vid) if c != arquivo))
    info = (pacote or {}).get("info") if pacote else None
    if not info:
        jsons = [c for c in viz if c.endswith(".info.json")]
        j = _mais_novo(jsons)
        if j:
            try:
                with open(j, encoding="utf-8") as f:
                    info = json.load(f)
            except (OSError, ValueError):
                info = None
    if not vid:
        vid = (info or {}).get("id")
    if not vid:
        r = banco.um("""SELECT video_id FROM ligacoes WHERE caminho=? ORDER BY
                        CASE como WHEN 'eternaltube' THEN 0 WHEN 'id_no_nome' THEN 1 WHEN 'info_json' THEN 2
                        WHEN 'metadados' THEN 3 WHEN 'pagina' THEN 4 WHEN 'titulo' THEN 5 ELSE 6 END""", (arquivo,))
        vid = r["video_id"] if r else None
    linha = banco.video(vid) if vid else None
    canal = banco.canal((info or {}).get("channel_id") or (linha["canal_id"] if linha else None) or "") if (info or linha) else None
    info = info or {}
    yt = {}
    if vid:
        yt["id"] = vid
        yt["url"] = info.get("webpage_url") or url_do_video(vid)
    titulo = info.get("title") or (linha["titulo"] if linha else None)
    if not titulo:
        titulo = RE_ID_COLCHETES.sub("", Path(arquivo).stem).strip()
    yt["titulo"] = titulo
    nome_canal = info.get("channel") or info.get("uploader") or (canal["nome"] if canal else None)
    if nome_canal:
        yt["canal"] = nome_canal
    cid = info.get("channel_id") or (linha["canal_id"] if linha else None)
    if cid:
        yt["canal_id"] = cid
    curl = info.get("channel_url") or info.get("uploader_url") or (canal["url"] if canal else None)
    if curl:
        yt["canal_url"] = curl
    enviado = _iso_da_data(info.get("upload_date")) or _iso_da_data(linha["data_exata"] if linha else None)
    if enviado:
        yt["enviado_em"] = enviado
    dur = info.get("duration") or (linha["duracao"] if linha else None)
    if dur:
        yt["duracao"] = dur
    if info.get("description"):
        yt["descricao"] = info["description"]
    caps = [{"t": c.get("start_time"), "fim": c.get("end_time"), "titulo": c.get("title") or ""}
            for c in info.get("chapters") or [] if isinstance(c, dict) and c.get("start_time") is not None]
    if caps:
        yt["capitulos"] = caps
    for k_info, k in (("view_count", "visualizacoes"), ("like_count", "curtidas")):
        if info.get(k_info) is not None:
            yt[k] = info[k_info]
    # miniatura, legendas e o que fica junto
    mini = (pacote or {}).get("miniatura") if pacote else None
    if not mini:
        imgs = [c for c in viz if os.path.splitext(c)[1].lower() in RE_MINIATURA and " - print" not in os.path.basename(c)]
        mini = imgs[0] if imgs else _mais_novo([c for c in viz if os.path.splitext(c)[1].lower() in RE_MINIATURA])
    legendas = []
    for c in viz:
        if os.path.splitext(c)[1].lower() in EXT_LEGENDA:
            m = RE_IDIOMA.search(os.path.splitext(os.path.basename(c))[0])
            legendas.append({"arquivo": c, "idioma": m.group(1) if m else ""})
    anexos = []
    htmls = [c for c in viz if c.lower().endswith(".html")]
    tiffs = [c for c in viz if c.lower().endswith((".tiff", ".tif"))]
    shas = [c for c in viz if c.lower().endswith(".sha256")]
    jsons = [c for c in viz if c.endswith(".info.json")]
    for lista, tipo in ((htmls, "pagina"), (tiffs, "tiff"), (jsons, "info"), (shas, "sha256")):
        for c in lista:
            anexos.append({"arquivo": c, "tipo": tipo})
    if pacote:
        for k, tipo in (("html", "pagina"), ("tiff", "tiff"), ("sha256_lista", "sha256")):
            c = pacote.get(k)
            if c and os.path.exists(c) and not any(a["arquivo"] == c for a in anexos):
                anexos.append({"arquivo": c, "tipo": tipo})
    baixado = banco.um("SELECT quando FROM downloads WHERE arquivo=? ORDER BY quando DESC", (arquivo,))
    ficha = {"formato": FORMATO_FICHA, "versao": 1, "programa": f"{PROGRAMA} {VERSAO}", "criada_em": agora_iso(),
             "arquivo": arquivo, "tamanho": os.path.getsize(arquivo) if os.path.exists(arquivo) else None,
             "youtube": yt, "miniatura": mini, "legendas": legendas, "anexos": anexos,
             "baixado_em": baixado["quando"] if baixado else None,
             "baixado_por": "EternalTube" if baixado else _t("outro programa (já estava na pasta)")}
    return ficha


def mandar_ao_ambario(banco: Banco, arquivo: str, vid: str | None = None, pacote: dict | None = None,
                      forcar: bool = False) -> str | None:
    """Escreve a ficha na caixa de entrada do Ambário. Sem forcar, não manda de novo um arquivo que não mudou.
    Devolve o caminho da ficha (ou None se já tinha mandado)."""
    arquivo = os.path.abspath(arquivo)
    chave = _chave_arquivo(arquivo)
    if not chave:
        raise ErroEternalTube(_t("O arquivo não existe: {arquivo}", arquivo=arquivo))
    amb = pasta_videos_do_ambario()
    if not forcar and amb and os.path.normcase(arquivo).startswith(os.path.normcase(os.path.abspath(amb)) + os.sep):
        return None                                   # já está no acervo do Ambário (foi movido para lá)
    if not forcar:
        r = banco.um("SELECT chave FROM ambario WHERE caminho=?", (arquivo,))
        if r and r["chave"] == chave:
            return None
    ficha = ficha_para_ambario(banco, arquivo, vid, pacote)
    ident = (ficha["youtube"].get("id") or hashlib.sha1(arquivo.encode("utf-8")).hexdigest()[:11])
    nome = datetime.now().strftime("%Y%m%d-%H%M%S-%f") + "-" + re.sub(r"[^0-9A-Za-z_-]", "_", ident) + ".json"
    destino = ENTRADA_AMBARIO / nome
    _gravar_atomico(destino, json.dumps(ficha, ensure_ascii=False, indent=1).encode("utf-8"))
    banco.x("INSERT OR REPLACE INTO ambario (caminho, chave, video_id, ficha, enviado_em) VALUES (?,?,?,?,?)",
            (arquivo, chave, ficha["youtube"].get("id"), str(destino), agora_iso()))
    return str(destino)


def ja_mandado_ao_ambario(banco: Banco, arquivo: str) -> bool:
    """Este arquivo já foi mandado ao Ambário alguma vez?"""
    try:
        return banco.um("SELECT 1 AS x FROM ambario WHERE caminho=?", (os.path.abspath(arquivo),)) is not None
    except Exception:
        return False


def porta_do_ambario() -> int:
    for nome in ("rodando.json", "config.json"):
        try:
            with open(PASTA_AMBARIO / nome, encoding="utf-8") as f:
                p = int((json.load(f) or {}).get("porta") or 0)
            if 1024 < p < 65535:
                return p
        except (OSError, ValueError, TypeError, AttributeError):
            continue
    return 47210


def avisar_ambario(timeout: float = 1.5) -> bool:
    """O Ambário está aberto? Então já recebe agora (senão, recebe quando abrir)."""
    import urllib.request
    porta = porta_do_ambario()
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{porta}/api/entrada", data=b'{"acao": "receber"}',
                                     headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


def mandar_salvos(banco: Banco, ao_progresso=None, parar=None, forcar: bool = False) -> dict:
    """Todos os vídeos que estão nas pastas (os baixados e os que já estavam) que ainda não foram para o Ambário.
    Só vídeo: os arquivos só de áudio ficam de fora (o Ambário é de vídeos)."""
    linhas = banco.q("SELECT caminho FROM arquivos WHERE tipo='video' ORDER BY caminho")
    mandados, ja, erros = 0, 0, []
    for i, r in enumerate(linhas):
        if parar is not None and parar.is_set():
            break
        c = r["caminho"]
        if not os.path.exists(c):
            continue
        try:
            if mandar_ao_ambario(banco, c, forcar=forcar):
                mandados += 1
            else:
                ja += 1
        except (OSError, ValueError, ErroEternalTube) as e:
            erros.append((c, str(e)))
        if ao_progresso:
            ao_progresso({"fase": "ambario", "feitos": i + 1, "total": len(linhas), "mandados": mandados})
    avisado = avisar_ambario() if mandados else False
    return {"total": len(linhas), "mandados": mandados, "ja": ja, "erros": erros, "avisado": avisado}
