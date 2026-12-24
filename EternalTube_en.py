# SPDX-License-Identifier: MIT
# -*- coding: utf-8 -*-
"""EternalTube_en.py - interface em inglês: {texto em português: texto em inglês}.

A chave é o modelo exato passado a _t() no código, com os mesmos campos (%s, %d, {nome}...). Para melhorar uma
tradução, mude só o segundo texto. tests/test_idioma.py (ou rodar este arquivo) confere campos e sobras.
"""

EN = {
    "Vídeos":
        "Videos",
    "Ao vivo":
        "Live",
    "Vídeo na maior qualidade (MKV, sem recodificar)":
        "Video at the highest quality (MKV, no re-encoding)",
    "Só o áudio original (sem recodificar)":
        "Original audio only (no re-encoding)",
    "Só o áudio, em FLAC (decodificado, sem perda adicional)":
        "Audio only, as FLAC (decoded, no further loss)",
    "Sem legendas":
        "No subtitles",
    "Legendas enviadas":
        "Uploaded subtitles",
    "Legendas enviadas + automáticas":
        "Uploaded + automatic subtitles",
    "jan.":
        "Jan",
    "fev.":
        "Feb",
    "mar.":
        "Mar",
    "abr.":
        "Apr",
    "mai.":
        "May",
    "jun.":
        "Jun",
    "jul.":
        "Jul",
    "ago.":
        "Aug",
    "set.":
        "Sep",
    "out.":
        "Oct",
    "nov.":
        "Nov",
    "dez.":
        "Dec",
    "{d} de {MESES} de {a}":
        "{MESES} {d}, {a}",
    "Escreva o endereço do canal (ou o @nome dele).":
        "Type the channel's address (or its @name).",
    "Isso não parece o endereço de um canal do YouTube.\nExemplos: https://www.youtube.com/@TravisBickle1963  "
    "ou  @TravisBickle1963":
        "That does not look like a YouTube channel address.\nExamples: https://www.youtube.com/@TravisBickle1963  "
        "or  @TravisBickle1963",
    "Sem cookies":
        "No cookies",
    "Cookies do Waterfox":
        "Waterfox cookies",
    "Cookies do Firefox":
        "Firefox cookies",
    "Cookies do Edge":
        "Edge cookies",
    "Cookies do Chrome":
        "Chrome cookies",
    "Cookies do Brave":
        "Brave cookies",
    "Arquivo cookies.txt…":
        "cookies.txt file…",
    "Para conferir um proxy SOCKS é preciso o yt-dlp instalado como módulo do Python.":
        "To check a SOCKS proxy, yt-dlp must be installed as a Python module.",
    "Não deu para sair para a internet por esse caminho: {e}":
        "Could not reach the internet through this route: {e}",
    "O proxy configurado em “Conexão…” não bastou: use “Conferir o país” para ver por onde o yt-dlp está "
    "saindo (tem que dar o país do site, ex.: GB para a BBC). Se der o país certo e mesmo assim falhar, o "
    "site reconheceu o endereço como VPN — troque de servidor.":
        "The proxy set in “Connection…” was not enough: use “Check country” to see where yt-dlp is coming out "
        "(it must be the site's country, e.g. GB for the BBC). If the country is right and it still fails, the "
        "site has recognized the address as a VPN — switch servers.",
    "O yt-dlp não passa pela VPN do navegador: uma VPN que é EXTENSÃO (Waterfox/Firefox/Chrome) só desvia o "
    "tráfego do próprio navegador. Ligue a VPN no aplicativo dela (o computador inteiro), ou ponha o "
    "endereço do proxy da VPN em “Conexão…” na aba Baixar, e confira com “Conferir o país”.":
        "yt-dlp does not go through a browser VPN: a VPN that is an EXTENSION (Waterfox/Firefox/Chrome) only "
        "reroutes the browser's own traffic. Turn on the VPN in its own app (the whole computer), or put the "
        "VPN's proxy address in “Connection…” in the Download tab, and check it with “Check country”.",
    "O site só libera este vídeo para outro país, e o yt-dlp está saindo pela sua conexão normal. ":
        "The site only allows this video in another country, and yt-dlp is using your normal connection. ",
    "Não deu para ler os cookies do navegador escolhido (no Windows o Chrome e o Edge novos protegem os "
    "cookies; use Waterfox/Firefox ou um arquivo cookies.txt).\n\n":
        "Could not read the cookies of the chosen browser (on Windows, recent Chrome and Edge protect their "
        "cookies; use Waterfox/Firefox or a cookies.txt file).\n\n",
    "Os cookies escolhidos não bastaram: abra o YouTube nesse navegador, confira que está logado e tente de "
    "novo (ou espere algumas horas).":
        "The chosen cookies were not enough: open YouTube in that browser, check that you are signed in and try "
        "again (or wait a few hours).",
    "Escolha “Cookies do Waterfox” (ou outro navegador em que você está logado no YouTube) na aba Baixar e "
    "tente de novo — ou espere algumas horas: o bloqueio costuma passar sozinho.":
        "Choose “Waterfox cookies” (or another browser where you are signed in to YouTube) in the Download tab "
        "and try again — or wait a few hours: the block usually goes away on its own.",
    "O YouTube bloqueou temporariamente o seu endereço de internet e pede para confirmar que não é robô "
    "(acontece depois de muitas leituras seguidas). ":
        "YouTube has temporarily blocked your internet address and asks you to confirm you are not a robot (it "
        "happens after many reads in a row). ",
    "O yt-dlp não foi encontrado. Use o botão “Instalar o yt-dlp” (aba Baixar ▸ Motor) ou rode o "
    "Iniciar_EternalTube.bat, que instala os componentes.":
        "yt-dlp was not found. Use the “Install yt-dlp” button (Download tab ▸ Engine) or run "
        "Iniciar_EternalTube.bat, which installs the components.",
    "Não deu para abrir o yt-dlp: {e}":
        "Could not open yt-dlp: {e}",
    "ERROR: o yt-dlp demorou demais e foi parado":
        "ERROR: yt-dlp took too long and was stopped",
    "O yt-dlp.exe é só para Windows. Aqui use: python -m pip install -U \"yt-dlp[default]\"":
        "yt-dlp.exe is for Windows only. Here use: python -m pip install -U \"yt-dlp[default]\"",
    "Baixando a lista de conferência (SHA2-256SUMS)…":
        "Downloading the checksum list (SHA2-256SUMS)…",
    "A lista SHA2-256SUMS do yt-dlp não tem o yt-dlp.exe.":
        "yt-dlp's SHA2-256SUMS list does not include yt-dlp.exe.",
    "Baixando o yt-dlp.exe (uns 18 MB)…":
        "Downloading yt-dlp.exe (about 18 MB)…",
    "O yt-dlp.exe baixado não confere com o SHA-256 publicado. Nada foi instalado.":
        "The downloaded yt-dlp.exe does not match the published SHA-256. Nothing was installed.",
    "Instale o Deno pelo gerenciador de pacotes do sistema (deno.com).":
        "Install Deno through the system's package manager (deno.com).",
    "Baixando o Deno (uns 45 MB)…":
        "Downloading Deno (about 45 MB)…",
    "O Deno baixado não confere com o SHA-256 publicado. Nada foi instalado.":
        "The downloaded Deno does not match the published SHA-256. Nothing was installed.",
    "Parado.":
        "Stopped.",
    "O yt-dlp não conseguiu ler {url_aba}:\n{msg}":
        "yt-dlp could not read {url_aba}:\n{msg}",
    "Não deu para descobrir o canal desse vídeo.":
        "Could not find out which channel this video is from.",
    "O yt-dlp não devolveu nenhuma informação do canal.":
        "yt-dlp returned no information about the channel.",
    "o yt-dlp terminou com código {rc}":
        "yt-dlp ended with code {rc}",
    "Salvo":
        "Saved",
    "Salvo pelo EternalTube":
        "Saved by EternalTube",
    "Marcado como salvo":
        "Marked as saved",
    "Só o áudio":
        "Audio only",
    "Conferir (título igual, duração diferente)":
        "Check (same title, different duration)",
    "Falta":
        "Missing",
    "Essa pesquisa não existe mais.":
        "That search no longer exists.",
    "%(channel,uploader|Sem canal).{LARGURA_CANAL}s":
        "%(channel,uploader|No channel).{LARGURA_CANAL}s",
    "%(series,channel,uploader,webpage_url_domain|Outros sites).{LARGURA_CANAL}s":
        "%(series,channel,uploader,webpage_url_domain|Other sites).{LARGURA_CANAL}s",
    "Modo desconhecido: {modo}":
        "Unknown mode: {modo}",
    "O yt-dlp não conseguiu resolver o desafio do YouTube: alguns formatos (às vezes os de maior qualidade) "
    "podem faltar. Atualize o yt-dlp.":
        "yt-dlp could not solve YouTube's challenge: some formats (sometimes the highest-quality ones) may be "
        "missing. Update yt-dlp.",
    "código {rc}":
        "code {rc}",
    "Para embutir legendas TTML é preciso o yt-dlp como módulo do Python (pip install yt-dlp); o arquivo "
    ".ttml original ficou ao lado do vídeo.":
        "Embedding TTML subtitles requires yt-dlp as a Python module (pip install yt-dlp); the original .ttml "
        "file was left next to the video.",
    "Sem o FFmpeg/ffprobe: as legendas ficaram só ao lado do vídeo.":
        "No FFmpeg/ffprobe: the subtitles were only left next to the video.",
    "Legenda vazia ou ilegível: {nome} (ficou ao lado do vídeo).":
        "Empty or unreadable subtitle: {nome} (left next to the video).",
    "Legenda em formato que o MKV não leva ({ext}): {nome} ficou ao lado do vídeo.":
        "Subtitle in a format MKV cannot carry ({ext}): {nome} was left next to the video.",
    "Embutindo as legendas (sem recodificar)…":
        "Embedding the subtitles (no re-encoding)…",
    "Não deu para embutir as legendas (ficaram ao lado do vídeo): ":
        "Could not embed the subtitles (they were left next to the video): ",
    "As legendas não foram embutidas: o arquivo novo não conferiu (faixas ou duração diferentes). Elas "
    "ficaram ao lado do vídeo.":
        "The subtitles were not embedded: the new file did not check out (different tracks or duration). They "
        "were left next to the video.",
    "Juntando vídeo e áudio (sem recodificar)…":
        "Joining video and audio (no re-encoding)…",
    "Passando para MKV (sem recodificar)…":
        "Moving to MKV (no re-encoding)…",
    "Embutindo as legendas…":
        "Embedding the subtitles…",
    "Gravando os metadados no arquivo…":
        "Writing the metadata to the file…",
    "Embutindo a miniatura…":
        "Embedding the thumbnail…",
    "Separando o áudio…":
        "Extracting the audio…",
    "Movendo para a pasta…":
        "Moving to the folder…",
    "Ajustando o contêiner…":
        "Adjusting the container…",
    "O yt-dlp não conseguiu ler os dados do vídeo {vid}:\n{msg}":
        "yt-dlp could not read the data of video {vid}:\n{msg}",
    "diferente":
        "different",
    "outro programa (já estava na pasta)":
        "another program (it was already in the folder)",
    "O arquivo não existe: {arquivo}":
        "The file does not exist: {arquivo}",
    "Registro":
        "Log",
    "Abrir ou fechar o registro":
        "Open or close the log",
    "Copiar o registro":
        "Copy the log",
    "Aconteceu um erro inesperado:\n\n":
        "An unexpected error occurred:\n\n",
    "Vídeos do YouTube na maior qualidade, sem recodificar — com a página, os metadados e a conta de quanto "
    "de cada canal você já salvou":
        "YouTube videos at the highest quality, without re-encoding — with the page, the metadata and a count of "
        "how much of each channel you have already saved",
    "Máxima qualidade · sem recodificar":
        "Highest quality · no re-encoding",
    "Conexão":
        "Connection",
    "<p>Alguns sites só liberam o vídeo para quem está num país (a BBC iPlayer, só no Reino "
    "Unido).</p><p><b>Uma VPN que é extensão do navegador não serve:</b> ela só desvia o tráfego do próprio "
    "navegador, e o yt-dlp sai pela sua conexão normal. Há dois jeitos:</p><ol><li><b>Ligar a VPN no "
    "aplicativo dela</b> (o computador inteiro): deixe o campo abaixo vazio.</li><li><b>Usar o proxy da VPN "
    "só no yt-dlp</b>: muitas VPNs dão um endereço SOCKS5 ou HTTP com usuário e senha (na área do "
    "assinante). Ex.: <code>socks5://usuario:senha@uk.servidor.com:1080</code> ou "
    "<code>http://host:porta</code>.</li></ol><p>Depois, <b>Conferir</b> mostra por onde o yt-dlp está "
    "saindo. Para a BBC precisa dar <b>GB</b>.</p>":
        "<p>Some sites only allow the video for people in a certain country (BBC iPlayer, only in the United "
        "Kingdom).</p><p><b>A VPN that is a browser extension will not do:</b> it only reroutes the browser's "
        "own traffic, and yt-dlp uses your normal connection. There are two ways:</p><ol><li><b>Turn on the VPN "
        "in its own app</b> (the whole computer): leave the field below empty.</li><li><b>Use the VPN's proxy "
        "only in yt-dlp</b>: many VPNs provide a SOCKS5 or HTTP address with a user name and password (in the "
        "subscriber area). E.g. <code>socks5://user:password@uk.server.com:1080</code> or "
        "<code>http://host:port</code>.</li></ol><p>Then <b>Check</b> shows where yt-dlp is coming out. For the "
        "BBC it must say <b>GB</b>.</p>",
    "vazio = normal":
        "empty = normal",
    "Tudo":
        "All",
    "Todo o tráfego do yt-dlp pelo proxy (mais garantido)":
        "All yt-dlp traffic through the proxy (most reliable)",
    "Só o país":
        "Country only",
    "Só a verificação do país (o vídeo vem pela conexão normal, mais rápido; nem todo site aceita)":
        "Only the country check (the video comes through the normal connection, faster; not every site accepts "
        "it)",
    "Conferir":
        "Verify",
    "Conferir o país":
        "Check country",
    "⚠ termos do site · BBC pede login":
        "⚠ site terms · BBC asks for sign-in",
    "A BBC iPlayer também pede login (use “Cookies do Waterfox” com a conta da BBC aberta). Usar VPN para "
    "ver conteúdo de outro país costuma ir contra os termos do site.":
        "BBC iPlayer also asks for sign-in (use “Waterfox cookies” with the BBC account open). Using a VPN to "
        "watch content from another country usually goes against the site's terms.",
    "Conferindo…":
        "Checking…",
    "pelo proxy":
        "through the proxy",
    "pela conexão do computador":
        "through the computer's connection",
    "Título":
        "Title",
    "Canal":
        "Channel",
    "Estado":
        "Status",
    "Link do vídeo ou playlist":
        "Video or playlist link",
    "YouTube (vídeo ou playlist) ou outro site: BBC iPlayer, Vimeo, Dailymotion…\nMais de um: separe com "
    "espaço.":
        "YouTube (video or playlist) or another site: BBC iPlayer, Vimeo, Dailymotion…\nMore than one: separate "
        "them with spaces.",
    "Colar":
        "Paste",
    "Baixar":
        "Download",
    "Vídeo":
        "Video",
    "Áudio":
        "Audio",
    "Áudio FLAC":
        "FLAC audio",
    "Página":
        "Page",
    "Página de arquivo (HTML + TIFF)":
        "Archive page (HTML + TIFF)",
    "Junto de cada vídeo, uma página que reconstrói o player com o título, a descrição,\no canal (com a "
    "foto), as contagens e a ficha de preservação — em HTML e em TIFF.":
        "Next to each video, a page that rebuilds the player with the title, the description,\nthe channel (with "
        "its photo), the counts and the preservation sheet — in HTML and TIFF.",
    "Legendas":
        "Subtitles",
    "Legendas + auto":
        "Subtitles + auto",
    "Junto do vídeo na maior qualidade, as legendas disponíveis — embutidas no MKV (sem recodificar nada)\ne "
    "também em arquivos ao lado, como vieram do site:\n\n• Legendas enviadas: todas as que o canal/site "
    "publicou, em todas as línguas.\n• + automáticas: também a legenda automática do YouTube no idioma do "
    "vídeo (as traduções\n  automáticas para outras línguas ficam de fora: são centenas e o YouTube "
    "bloqueia).\n\nOutros sites (BBC iPlayer): a legenda original (TTML) fica ao lado e entra no MKV "
    "convertida para SRT.\nSó no modo vídeo.":
        "Along with the highest-quality video, the available subtitles — embedded in the MKV (nothing "
        "re-encoded)\nand also as files next to it, as they came from the site:\n\n• Uploaded subtitles: all the "
        "ones the channel/site published, in every language.\n• + automatic: also YouTube's automatic subtitles "
        "in the video's language (automatic translations\n  into other languages are left out: there are hundreds "
        "and YouTube blocks them).\n\nOther sites (BBC iPlayer): the original subtitle (TTML) is left next to the "
        "video and goes into the MKV converted to SRT.\nVideo mode only.",
    "Cada vídeo que você baixar com esta caixa marcada vai para o acervo do Ambário\n(ele MOVE o arquivo para "
    "a pasta dele: nada fica duplicado), com a miniatura, as legendas, a página\nsalva e os capítulos/tempos "
    "da descrição como marcadores. Com o Ambário fechado, ele\nrecebe quando abrir. Só vídeos: os arquivos só "
    "de áudio ficam de fora. Os que já estão\nnas pastas só vão se você pedir (\"→ Ambário\" ou botão direito).":
        "Each video you download with this box ticked goes to the Ambário collection\n(it MOVES the file to its "
        "own folder: nothing is duplicated), with the thumbnail, the subtitles, the saved\npage and the "
        "description's chapters/times as markers. If Ambário is closed, it\nreceives them when it opens. Videos "
        "only: audio-only files are left out. The ones already\nin the folders only go if you ask (\"→ Ambário\" or "
        "right-click).",
    "Pasta própria":
        "Own folder",
    "Uma pasta para cada vídeo":
        "One folder for each video",
    "Canal\\AAAA-MM-DD - Título [ID]\\ com o vídeo, a página, o .info.json, a miniatura,\nas legendas e a lista "
    "SHA-256. Desligado: tudo direto na pasta do canal.":
        "Channel\\YYYY-MM-DD - Title [ID]\\ with the video, the page, the .info.json, the thumbnail,\nthe subtitles "
        "and the SHA-256 list. Off: everything directly in the channel's folder.",
    "Clara":
        "Light",
    "Escura":
        "Dark",
    "Cookies do ":
        " cookies",
    "Arquivo ":
        " file",
    "Se o YouTube pedir para “confirmar que não é robô”, o yt-dlp usa os cookies de um navegador em que\nvocê "
    "entrou no YouTube. Waterfox/Firefox funcionam com o navegador aberto; o Chrome e o Edge novos\nprotegem "
    "os cookies no Windows (use um arquivo cookies.txt exportado). Os cookies não saem do computador.":
        "If YouTube asks you to “confirm you are not a robot”, yt-dlp uses the cookies of a browser where\nyou "
        "are signed in to YouTube. Waterfox/Firefox work with the browser open; recent Chrome and Edge\nprotect "
        "their cookies on Windows (use an exported cookies.txt file). The cookies never leave the computer.",
    "VPN / proxy para o yt-dlp — para vídeos liberados só em outro país (BBC iPlayer: Reino Unido).":
        "VPN / proxy for yt-dlp — for videos only allowed in another country (BBC iPlayer: United Kingdom).",
    "Pasta:":
        "Folder:",
    "Mudar…":
        "Change…",
    "Pasta":
        "Folder",
    "Abrir a pasta":
        "Open the folder",
    "Parar":
        "Stop",
    "Mostrar na pasta":
        "Show in folder",
    "Abrir a página":
        "Open the page",
    "Limpar":
        "Clear",
    "Tirar os prontos da lista":
        "Remove finished items from the list",
    "+ Página…":
        "+ Page…",
    "Página de um vídeo que já tenho…":
        "Page for a video I already have…",
    "Gera o print da página do YouTube (HTML + TIFF, com a data do print) para um vídeo\nque já está no "
    "computador — baixado pelo Stacher7, pelo yt-dlp ou pelo EternalTube —\nsem baixar o vídeo de novo. Os "
    "arquivos ficam ao lado do vídeo.":
        "Makes the snapshot of the YouTube page (HTML + TIFF, with the snapshot date) for a video\nalready on the "
        "computer — downloaded by Stacher7, yt-dlp or EternalTube —\nwithout downloading the video again. The "
        "files are placed next to the video.",
    "Mandar os salvos para o Ambário":
        "Send the saved videos to Ambário",
    "Procura nas pastas e manda para o Ambário os vídeos que ainda não foram\n(os baixados pelo EternalTube e "
    "os que já estavam lá, do Stacher7 ou do yt-dlp).":
        "Searches the folders and sends Ambário the videos that have not gone yet\n(the ones downloaded by "
        "EternalTube and the ones already there, from Stacher7 or yt-dlp).",
    "Só os novos":
        "Only the new ones",
    "Todos de novo":
        "All of them again",
    "Onde salvar os vídeos":
        "Where to save the videos",
    "Arquivo cookies.txt (formato Netscape)":
        "cookies.txt file (Netscape format)",
    "cookies (*.txt);;Todos (*)":
        "cookies (*.txt);;All (*)",
    "Não achei o perfil do Waterfox (%APPDATA%\\Waterfox\\Profiles).\nUse “Arquivo cookies.txt…” ou outro "
    "navegador.":
        "Waterfox profile not found (%APPDATA%\\Waterfox\\Profiles).\nUse “cookies.txt file…” or another browser.",
    "Conexão…":
        "Connection…",
    "Conexão: proxy":
        "Connection: proxy",
    " (país)":
        " (country)",
    "Conexão: ":
        "Connection: ",
    " (só na verificação do país)":
        " (country check only)",
    "normal (sem proxy)":
        "normal (no proxy)",
    "Isso é o endereço de um canal.\n\nAbrir na aba Canais para ver quanto dele já foi salvo (e baixar o que "
    "falta, com ou sem uma pesquisa)?":
        "This is a channel's address.\n\nOpen it in the Channels tab to see how much of it is already saved (and "
        "download what is missing, with or without a search)?",
    "Não reconheci como link (comece com https://):\n\n":
        "Not recognized as a link (start with https://):\n\n",
    "Lendo a playlist {url}…":
        "Reading the playlist {url}…",
    "Playlist: {urls} vídeos.":
        "Playlist: {urls} videos.",
    "Erro na playlist: ":
        "Playlist error: ",
    "{salvos} desses vídeos já estão salvos:\n\n":
        "{salvos} of these videos are already saved:\n\n",
    "\n\nBaixar de novo mesmo assim?":
        "\n\nDownload them again anyway?",
    "Na fila":
        "In queue",
    " (página)":
        " (page)",
    "Vídeo ou áudio (":
        "Video or audio (",
    "Vídeo que você já tem":
        "Video you already have",
    "Link do vídeo no YouTube:\n{arquivo}":
        "YouTube link of the video:\n{arquivo}",
    "Isso não parece o link de um vídeo do YouTube.":
        "That does not look like a YouTube video link.",
    "Começando…":
        "Starting…",
    "O yt-dlp terminou sem gerar o arquivo.":
        "yt-dlp finished without creating the file.",
    "Baixando ":
        "Downloading ",
    "▶ {titulo} — formatos {get} ({info})":
        "▶ {titulo} — formats {get} ({info})",
    "Parado":
        "Stopped",
    "  Legendas embutidas (sem recodificar): ":
        "  Subtitles embedded (no re-encoding): ",
    " — os originais ficaram ao lado do vídeo":
        " — the originals were left next to the video",
    "⚠ TIFF de “{titulo}”: {erro} (o HTML ficou pronto)":
        "⚠ TIFF of “{titulo}”: {erro} (the HTML is ready)",
    " + página":
        " + page",
    " + página (sem TIFF)":
        " + page (no TIFF)",
    "✔ Página pronta":
        "✔ Page ready",
    " (sem TIFF)":
        " (no TIFF)",
    " · ao lado do arquivo":
        " · next to the file",
    "✔ Salvo{extra} · {tam}":
        "✔ Saved{extra} · {tam}",
    "erro":
        "error",
    "Bloqueio · Cookies":
        "Blocked · Cookies",
    "Outro país · Conexão":
        "Other country · Connection",
    "Tirado da fila":
        "Removed from queue",
    "Parando…":
        "Stopping…",
    "Em andamento {baixando}, na fila {fila}, salvos {pronto}, com erro {erro}":
        "In progress {baixando}, in queue {fila}, saved {pronto}, with errors {erro}",
    "Abrir página":
        "Open page",
    "Abrir o TIFF":
        "Open the TIFF",
    "Abrir no navegador":
        "Open in browser",
    "Copiar o link":
        "Copy the link",
    "Tentar de novo":
        "Try again",
    "Ver o erro":
        "See the error",
    "Pastas":
        "Folders",
    "O EternalTube procura nestas pastas (e nas subpastas) os vídeos que você já tem — inclusive os baixados "
    "pelo Stacher7, pelo yt-dlp ou por outros programas — e os reconhece pelo [ID] no nome, pelo .info.json "
    "ao lado, pelo endereço gravado no arquivo ou pelo título + duração.\n\nA pasta onde o EternalTube salva "
    "sempre entra: {get}":
        "EternalTube searches these folders (and subfolders) for videos you already have — including those "
        "downloaded by Stacher7, yt-dlp or other programs — and recognizes them by the [ID] in the name, the "
        ".info.json next to them, the address stored in the file or the title + duration.\n\nThe folder where "
        "EternalTube saves is always included: {get}",
    "+ Pasta":
        "+ Folder",
    "Adicionar pasta…":
        "Add folder…",
    "Tirar":
        "Remove",
    "Tirar da lista":
        "Remove from list",
    "Pasta com vídeos já baixados":
        "Folder with downloaded videos",
    "Todos":
        "All",
    "Salvos":
        "Saved",
    "Faltam":
        "Missing",
    "Só áudio":
        "Audio only",
    "Saíram":
        "Gone",
    "Tirados":
        "Excluded",
    "Data":
        "Date",
    "Duração":
        "Duration",
    "Arquivo":
        "File",
    "Pesquisas":
        "Searches",
    "Pesquisas salvas":
        "Saved searches",
    "Esquecer":
        "Forget",
    "Esquecer a pesquisa":
        "Forget the search",
    "Canal: @nome ou link":
        "Channel: @name or link",
    "Pesquisa (opcional)":
        "Search (optional)",
    "Procura nos títulos dos vídeos do canal, sem ligar para maiúsculas, acentos, hífens e\nespaços, e aceita "
    "1–2 letras de diferença (acha “Xmal Deutchland” e “X-Mal Deutschland”).\nVazio = o canal inteiro.":
        "Searches the titles of the channel's videos, ignoring case, accents, hyphens and\nspaces, and tolerates "
        "1–2 different letters (finds “Xmal Deutchland” and “X-Mal Deutschland”).\nEmpty = the whole channel.",
    "+ Busca YT":
        "+ YT search",
    "Somar a busca do YouTube":
        "Add YouTube's own search",
    "Junta também o que a busca do próprio YouTube dentro do canal encontra (ela olha a descrição,\nmas "
    "costuma trazer vídeos de outras bandas — confira e tire os que não são).":
        "Also adds what YouTube's own search inside the channel finds (it looks at the description,\nbut often "
        "brings videos from other bands — check them and exclude the wrong ones).",
    "Analisar":
        "Analyze",
    "Escolha um canal":
        "Choose a channel",
    "A lista do canal é lida uma vez e fica guardada; “Atualizar a lista” lê de novo.":
        "The channel's list is read once and stored; “Update the list” reads it again.",
    "Filtrar…":
        "Filter…",
    "Baixar os que faltam":
        "Download what is missing",
    "Atualizar":
        "Update",
    "Atualizar a lista":
        "Update the list",
    "Lista inteira":
        "Whole list",
    "Ao analisar um canal já lido, o EternalTube procura sozinho os vídeos novos\nse a lista tiver mais de 1 "
    "hora. A lista inteira descobre também os que saíram.":
        "When analyzing a channel already read, EternalTube looks for new videos on its own\nif the list is more "
        "than 1 hour old. The whole list also finds the ones that are gone.",
    "Páginas":
        "Pages",
    "Páginas dos salvos":
        "Pages for the saved ones",
    "Gera o print da página do YouTube (HTML + TIFF, com a data do print) para os vídeos\nda pesquisa que "
    "você já tem e ainda não têm página — sem baixar os vídeos de novo.\nOs arquivos ficam ao lado de cada "
    "vídeo.":
        "Makes the snapshot of the YouTube page (HTML + TIFF, with the snapshot date) for the videos\nin the "
        "search that you already have and that have no page yet — without downloading the videos again.\nThe "
        "files are placed next to each video.",
    "Pastas…":
        "Folders…",
    "Onde procurar os vídeos que você já tem":
        "Where to look for videos you already have",
    "Procurar":
        "Search",
    "Procurar nas pastas":
        "Search the folders",
    "Datas exatas":
        "Exact dates",
    "A lista do canal só dá a data aproximada (“há 10 anos”). Isto abre cada vídeo da\npesquisa que ainda não "
    "tem data exata (~1 s por vídeo, sem baixar nada).":
        "The channel's list only gives an approximate date (“10 years ago”). This opens each video in the\nsearch "
        "that has no exact date yet (~1 s per video, nothing downloaded).",
    "canal inteiro":
        "whole channel",
    "Esquecer esta pesquisa? (A lista do canal, os vídeos salvos e as marcações continuam.)":
        "Forget this search? (The channel's list, the saved videos and the marks remain.)",
    "O yt-dlp deu {erros_yt} erro(s) ao ler os vídeos — veja o registro na aba Baixar (se for mudança do "
    "YouTube, use “Atualizar o yt-dlp”).":
        "yt-dlp gave {erros_yt} error(s) while reading the videos — see the log in the Download tab (if YouTube "
        "has changed, use “Update yt-dlp”).",
    "Lista · {get} · {num}":
        "List · {get} · {num}",
    "Novos · {num}":
        "New · {num}",
    "Pastas · {num} (+{num2})":
        "Folders · {num} (+{num2})",
    "Datas · {feitos}/{total}":
        "Dates · {feitos}/{total}",
    "Escreva o endereço do canal (ou o @nome).":
        "Type the channel's address (or @name).",
    "Buscando “{termo}” no canal…":
        "Searching for “{termo}” in the channel…",
    "A busca do YouTube falhou: {e}":
        "YouTube's search failed: {e}",
    "Procurando nas pastas…":
        "Searching the folders…",
    "Procurando vídeos novos no canal…":
        "Looking for new videos in the channel…",
    "Buscando no canal pelo YouTube…":
        "Searching the channel through YouTube…",
    "Lendo…":
        "Reading…",
    "Pastas: {num} vídeos/áudios ({num2} novos ou mudados, {num3} que sumiram)":
        "Folders: {num} videos/audio files ({num2} new or changed, {num3} gone)",
    "Todos os vídeos da pesquisa já têm a data exata.":
        "All the videos in the search already have an exact date.",
    "Abrir {num} vídeos para ler a data exata (~{minutos} min)?\nDá para parar no meio; o que já foi lido "
    "fica guardado.":
        "Open {num} videos to read the exact date (~{minutos} min)?\nYou can stop midway; what has been read is "
        "kept.",
    "Datas exatas…":
        "Exact dates…",
    " (depois: procurar nas pastas)":
        " (next: searching the folders)",
    "{curto} inscritos":
        "{curto} subscribers",
    "{num} vídeos no canal":
        "{num} videos in the channel",
    "lista de {d}/{d2}/{d3} {d4}":
        "list from {d3}-{d2}-{d} {d4}",
    "prévia pela busca do YouTube — lendo a lista inteira do canal para conferir":
        "preview from YouTube's search — reading the channel's whole list to check it",
    " · ⟳ prévia":
        " · ⟳ preview",
    " · {num} vídeos":
        " · {num} videos",
    "salvo":
        "saved",
    "do canal":
        "of channel",
    "o canal inteiro":
        "the whole channel",
    "<b>{num}</b> de <b>{n}</b> vídeos de {alvo} salvos ({dec}%) — faltam <b style='color:#ff5c5c'>{num2}</b>":
        "<b>{num}</b> of <b>{n}</b> videos from {alvo} saved ({dec}%) — <b style='color:#ff5c5c'>{num2}</b> "
        "missing",
    "Duração: {duracao_longa} salvos de {duracao_longa2}":
        "Duration: {duracao_longa} saved of {duracao_longa2}",
    " (algumas datas aproximadas)":
        " (some dates are approximate)",
    "Enviados de {data_br} a {data_br2}{aprox}":
        "Uploaded from {data_br} to {data_br2}{aprox}",
    "No canal inteiro: {num} de {num2} salvos ({dec}%)":
        "In the whole channel: {num} of {num2} saved ({dec}%)",
    "Páginas ({num})":
        "Pages ({num})",
    "<b>Mais antigos</b><br>":
        "<b>Oldest</b><br>",
    "Baixar ({num})":
        "Download ({num})",
    " pelo EternalTube":
        " by EternalTube",
    " como salvo":
        " as saved",
    "Só o":
        "Audio only",
    "Só":
        "Audio",
    " · saiu":
        " · gone",
    "Com a página de arquivo (▤).":
        "With the archive page (▤).",
    "Entrou na pesquisa por um título parecido (1–2 letras de diferença).":
        "Included in the search for its similar title (1–2 different letters).",
    "Entrou pela busca do YouTube (o título não tem o termo).":
        "Included through YouTube's search (the title does not have the term).",
    "Posto na pesquisa à mão.":
        "Added to the search by hand.",
    "Não estava mais na lista do canal em {saiu}.":
        "Was no longer in the channel's list on {saiu}.",
    "Data aproximada: a lista do canal só diz “há N anos”. Use “Datas exatas”.":
        "Approximate date: the channel's list only says “N years ago”. Use “Exact dates”.",
    "pelo [ID] no nome":
        "by the [ID] in the name",
    "pelo .info.json":
        "by the .info.json",
    "pelo endereço no arquivo":
        "by the address in the file",
    "pelo título e duração":
        "by title and duration",
    "título igual, duração diferente":
        "same title, different duration",
    "salvo pelo EternalTube":
        "saved by EternalTube",
    "vídeo":
        "video",
    "áudio":
        "audio",
    "Baixar ({ids})":
        "Download ({ids})",
    "Gerar página ({com_arquivo})":
        "Make page ({com_arquivo})",
    "Gerar página":
        "Make page",
    "Pôr de volta":
        "Put back",
    "Tirar da pesquisa":
        "Exclude from search",
    "Marcar como salvo":
        "Mark as saved",
    "Desmarcar":
        "Unmark",
    "Os arquivos desses vídeos não foram encontrados.":
        "The files of these videos were not found.",
    "Todos os vídeos salvos desta pesquisa já têm página.\n(Para um print novo, clique com o botão direito no "
    "vídeo.)":
        "All the saved videos in this search already have a page.\n(For a new snapshot, right-click the video.)",
    "Gerar a página (print do YouTube, HTML + TIFF) de {num} vídeo(s) que você já tem?\n\nOs vídeos não são "
    "baixados de novo: o EternalTube lê os dados no YouTube e grava a página, o .info.json, a miniatura e a "
    "lista SHA-256 ao lado de cada arquivo.":
        "Make the page (snapshot of YouTube, HTML + TIFF) for {num} video(s) you already have?\n\nThe videos are "
        "not downloaded again: EternalTube reads the data from YouTube and writes the page, the .info.json, the "
        "thumbnail and the SHA-256 list next to each file.",
    "Baixar {num} vídeo{v} ({dur}) na maior qualidade para\n{get}?":
        "Download {num} video{v} ({dur}) at the highest quality to\n{get}?",
    "\n<h2>EternalTube {VERSAO}</h2>\n<p>Da família <b>EternalTools</b>. Baixa vídeos do YouTube (e, desde a "
    "1.3, de outros sites) na maior qualidade que o site entrega,\n<b>sem recodificar</b>, e guarda junto "
    "tudo o que um arquivista precisa para saber de onde o vídeo veio.</p>\n<h3>O que fica salvo de cada "
    "vídeo</h3>\n<ul>\n<li><b>O vídeo</b> — o melhor vídeo e o melhor áudio originais, juntados num MKV sem "
    "recodificar (cópia bit a bit dos\nfluxos; o MKV aceita qualquer codec: AV1, VP9, H.264, Opus, AAC, "
    "E-AC-3). Capítulos, legendas do canal, miniatura\ne o .info.json vão também dentro do MKV.</li>\n<li><b>A "
    "página de arquivo</b> (.html e .tiff) — a página do player reconstruída com o título original, a "
    "descrição,\no canal com a foto, as contagens do dia e a ficha de preservação. O TIFF é sem perda (LZW), "
    "com 1920 px de largura.</li>\n<li><b>.info.json</b> — todos os metadados que o YouTube entregou, como "
    "vieram.</li>\n<li><b>A miniatura original</b> no formato em que o YouTube a guarda.</li>\n"
    "<li><b>.sha256</b> — a lista SHA-256 de todos os arquivos (confere com <code>sha256sum -c</code>).</li>\n"
    "<li>Na pasta do canal, <b>_canal</b> com a foto do canal e os dados dele no dia.</li>\n</ul>\n<h3>Página "
    "de um vídeo que você já tem</h3>\n<p>Para vídeos baixados antes (pelo Stacher7, pelo yt-dlp ou pelo "
    "próprio EternalTube), o EternalTube faz o\n<b>print da página do YouTube</b> sem baixar o vídeo de novo: "
    "lê agora o .info.json e a miniatura e grava, ao lado do\narquivo, a página em HTML e TIFF com a <b>data "
    "do print</b> e a data do arquivo, a ficha técnica tirada do próprio\narquivo, o melhor formato que o "
    "YouTube oferece hoje e a lista SHA-256. Prints novos não apagam os antigos (ganham\n“- print AAAA-MM-DD” "
    "no nome). Na aba Canais: “Páginas” ou botão direito ▸ “Gerar página”; na aba Baixar:\n“+ Página…”.</p>\n"
    "<h3>Ambário (1.2)</h3>\n<p>Com “→ Ambário” ligado (aba Baixar), cada vídeo que você baixar vai sozinho "
    "para o acervo do <b>Ambário</b>.\nOs que já estão nas pastas (os do Stacher7 e do yt-dlp inclusive) só "
    "vão quando você pede: botão “→ Ambário” ou botão direito de um vídeo ▸ “→ Ambário”. Vai junto o que\no "
    "EternalTube sabe do vídeo: título original, canal, data de envio, descrição, capítulos (que viram "
    "marcadores de\ntempo no Ambário), a miniatura (vira a capa), as legendas e a página de arquivo (HTML + "
    "TIFF). O vídeo entra no Ambário\nmovendo o arquivo (e a página) para a pasta do acervo — nada fica "
    "duplicado — e o EternalTube continua achando o\nvídeo lá (a pasta <code>videos</code> do Ambário entra "
    "na busca). Com o Ambário fechado, a ficha\nespera em <code>%USERPROFILE%\\.ambario\\entrada</code> e entra "
    "quando ele abrir.</p>\n<h3>Outros sites, legendas e VPN (1.3)</h3>\n<p>Cole o link de qualquer site que o "
    "yt-dlp reconhece (BBC iPlayer, Vimeo, Dailymotion, Bandcamp, Internet Archive…):\no vídeo vem do mesmo "
    "jeito, sem recodificar, numa pasta com o nome da série, do canal ou do site (bbc.co.uk), com a\npágina "
    "de arquivo, o .info.json e a lista SHA-256. <b>Legendas</b>: “Legendas” traz todas as que o canal/site\n"
    "publicou; “+ auto” traz também a automática do YouTube no idioma do vídeo. Elas ficam embutidas no MKV "
    "e também\nao lado, como vieram (a TTML da BBC entra no MKV convertida para SRT; o original fica ao "
    "lado).\n<b>Conexão…</b>: para vídeos liberados só em outro país. Uma VPN que é extensão do navegador não "
    "vale para o yt-dlp;\nligue a VPN no aplicativo dela ou ponha o proxy (SOCKS5/HTTP) da VPN, e confira com "
    "“Conferir”.</p>\n<h3>Canais</h3>\n<p>Escreva o canal e, se quiser, uma pesquisa (por exemplo, o nome de "
    "uma banda). O EternalTube lê a lista inteira do\ncanal, procura nas suas pastas o que você já tem e "
    "mostra a porcentagem salva, o que falta, os mais antigos com a data\nde envio e os vídeos que saíram do "
    "canal desde a última vez. Com uma pesquisa, uma prévia aparece em segundos (pela\nbusca do YouTube) "
    "enquanto a lista inteira é lida; depois, “Atualizar” pega só os vídeos novos em\npoucos segundos (a "
    "lista inteira de novo descobre também os que saíram). Reconhece vídeos baixados por outros programas\n"
    "(Stacher7, yt-dlp): pelo [ID] no nome, pelo .info.json, pelo endereço gravado no arquivo ou pelo título "
    "+ duração.</p>\n<h3>Componentes</h3>\n<p><a href=\"https://github.com/yt-dlp/yt-dlp\">yt-dlp</a> "
    "(Unlicense) · <a href=\"https://ffmpeg.org\">FFmpeg</a> (LGPL/GPL) ·\n<a href=\"https://deno.com\">Deno</a> "
    "(MIT), o JavaScript que o yt-dlp usa para o YouTube ·\nQt / PySide6 (LGPL) · Pillow (MIT-CMU). O yt-dlp "
    "precisa ser atualizado de vez em quando (o YouTube muda): use\n“Atualizar yt-dlp” na barra de baixo.</p>\n"
    "<p style=\"color:#8a8f98\">Guarde só o que você tem direito de guardar. A página de arquivo é uma "
    "reconstrução para\npreservação, marcada como cópia; não usa a marca do YouTube.</p>\n<p "
    "style=\"color:#8a8f98\">Licença MIT · Miguel Lins (arquivodosolitario)</p>\n":
        "\n<h2>EternalTube {VERSAO}</h2>\n<p>From the <b>EternalTools</b> family. Downloads videos from YouTube "
        "(and, since 1.3, from other sites) at the highest quality the site delivers,\n<b>without "
        "re-encoding</b>, and keeps with them everything an archivist needs to know where the video came "
        "from.</p>\n<h3>What is saved for each video</h3>\n<ul>\n<li><b>The video</b> — the best original video and "
        "the best original audio, joined into an MKV without re-encoding (bit-for-bit copy of the\nstreams; MKV "
        "accepts any codec: AV1, VP9, H.264, Opus, AAC, E-AC-3). Chapters, the channel's subtitles, thumbnail\n"
        "and the .info.json also go inside the MKV.</li>\n<li><b>The archive page</b> (.html and .tiff) — the "
        "player page rebuilt with the original title, the description,\nthe channel with its photo, the counts of "
        "the day and the preservation sheet. The TIFF is lossless (LZW), 1920 px wide.</li>\n"
        "<li><b>.info.json</b> — all the metadata YouTube delivered, as it came.</li>\n<li><b>The original "
        "thumbnail</b> in the format YouTube stores it in.</li>\n<li><b>.sha256</b> — the SHA-256 list of all the "
        "files (check it with <code>sha256sum -c</code>).</li>\n<li>In the channel's folder, <b>_canal</b> with "
        "the channel's photo and its data on that day.</li>\n</ul>\n<h3>Page for a video you already have</h3>\n"
        "<p>For videos downloaded earlier (by Stacher7, yt-dlp or EternalTube itself), EternalTube makes the\n"
        "<b>snapshot of the YouTube page</b> without downloading the video again: it reads the .info.json and "
        "the thumbnail now and writes, next to the\nfile, the page in HTML and TIFF with the <b>snapshot date</b> "
        "and the file's date, the technical sheet taken from the file\nitself, the best format YouTube offers "
        "today and the SHA-256 list. New snapshots do not delete the old ones (they get\n“- print YYYY-MM-DD” in "
        "the name). In the Channels tab: “Pages” or right-click ▸ “Make page”; in the Download tab:\n“+ "
        "Page…”.</p>\n<h3>Ambário (1.2)</h3>\n<p>With “→ Ambário” on (Download tab), each video you download goes "
        "to the <b>Ambário</b> collection on its own.\nThe ones already in the folders (including those from "
        "Stacher7 and yt-dlp) only go when you ask: the “→ Ambário” button or right-click a video ▸ “→ Ambário”. "
        "Along goes what\nEternalTube knows about the video: original title, channel, upload date, description, "
        "chapters (which become time\nmarkers in Ambário), the thumbnail (becomes the cover), the subtitles and "
        "the archive page (HTML + TIFF). The video enters Ambário\nby moving the file (and the page) to the "
        "collection's folder — nothing is duplicated — and EternalTube still finds the\nvideo there (Ambário's "
        "<code>videos</code> folder is included in the search). If Ambário is closed, the sheet\nwaits in "
        "<code>%USERPROFILE%\\.ambario\\entrada</code> and goes in when it opens.</p>\n<h3>Other sites, subtitles "
        "and VPN (1.3)</h3>\n<p>Paste the link of any site yt-dlp recognizes (BBC iPlayer, Vimeo, Dailymotion, "
        "Bandcamp, Internet Archive…):\nthe video comes the same way, without re-encoding, in a folder named "
        "after the series, the channel or the site (bbc.co.uk), with the\narchive page, the .info.json and the "
        "SHA-256 list. <b>Subtitles</b>: “Subtitles” brings all the ones the channel/site\npublished; “+ auto” "
        "also brings YouTube's automatic one in the video's language. They are embedded in the MKV and also left\n"
        "next to it, as they came (the BBC's TTML goes into the MKV converted to SRT; the original stays next to "
        "it).\n<b>Connection…</b>: for videos only allowed in another country. A VPN that is a browser extension "
        "does not work for yt-dlp;\nturn on the VPN in its own app or enter the VPN's proxy (SOCKS5/HTTP), and "
        "check it with “Check”.</p>\n<h3>Channels</h3>\n<p>Type the channel and, if you want, a search (for "
        "example, a band's name). EternalTube reads the channel's whole\nlist, searches your folders for what you "
        "already have and shows the percentage saved, what is missing, the oldest ones with their upload\ndate "
        "and the videos that have left the channel since last time. With a search, a preview appears in seconds "
        "(from\nYouTube's search) while the whole list is read; after that, “Update” gets only the new videos in\n"
        "a few seconds (reading the whole list again also finds the ones that are gone). It recognizes videos "
        "downloaded by other programs\n(Stacher7, yt-dlp): by the [ID] in the name, the .info.json, the address "
        "stored in the file or the title + duration.</p>\n<h3>Components</h3>\n<p><a "
        "href=\"https://github.com/yt-dlp/yt-dlp\">yt-dlp</a> (Unlicense) · <a "
        "href=\"https://ffmpeg.org\">FFmpeg</a> (LGPL/GPL) ·\n<a href=\"https://deno.com\">Deno</a> (MIT), the "
        "JavaScript runtime yt-dlp uses for YouTube ·\nQt / PySide6 (LGPL) · Pillow (MIT-CMU). yt-dlp needs to be "
        "updated from time to time (YouTube changes): use\n“Update yt-dlp” on the bottom bar.</p>\n<p "
        "style=\"color:#8a8f98\">Only keep what you have the right to keep. The archive page is a reconstruction "
        "for\npreservation, marked as a copy; it does not use YouTube's brand.</p>\n<p style=\"color:#8a8f98\">MIT "
        "license · Miguel Lins (arquivodosolitario)</p>\n",
    "Canais":
        "Channels",
    "Sobre":
        "About",
    "Procurando…":
        "Searching…",
    "Atualizar yt-dlp":
        "Update yt-dlp",
    "Atualizar o yt-dlp":
        "Update yt-dlp",
    "Instalar yt-dlp":
        "Install yt-dlp",
    "Instalar o yt-dlp":
        "Install yt-dlp",
    "Instalar Deno":
        "Install Deno",
    "Instalar o Deno":
        "Install Deno",
    "O JavaScript que o yt-dlp usa para resolver os desafios do YouTube (sem ele, faltam formatos)":
        "The JavaScript runtime yt-dlp uses to solve YouTube's challenges (without it, formats are missing)",
    "Vídeos mandados para o Ambário (caixa de entrada: %USERPROFILE%\\.ambario\\entrada)":
        "Videos sent to Ambário (inbox: %USERPROFILE%\\.ambario\\entrada)",
    "do Python":
        "from Python",
    "do EternalTube":
        "from EternalTube",
    "do sistema":
        "from the system",
    "de teste":
        "for testing",
    "<span style='color:#ff5c5c'>yt-dlp não encontrado</span>":
        "<span style='color:#ff5c5c'>yt-dlp not found</span>",
    "<span style='color:#ffd43b'>sem JavaScript (Deno) — podem faltar formatos</span>":
        "<span style='color:#ffd43b'>no JavaScript (Deno) — formats may be missing</span>",
    "<span style=color:#ff5c5c>não encontrado</span>":
        "<span style=color:#ff5c5c>not found</span>",
    "⚠ O FFmpeg não foi encontrado: sem ele o vídeo e o áudio não podem ser juntados. No Windows: winget "
    "install Gyan.FFmpeg (ou ponha o ffmpeg.exe em %USERPROFILE%\\.eternaltube\\bin).":
        "⚠ FFmpeg was not found: without it video and audio cannot be joined. On Windows: winget install "
        "Gyan.FFmpeg (or put ffmpeg.exe in %USERPROFILE%\\.eternaltube\\bin).",
    "Espere os downloads em andamento terminarem.":
        "Wait for the downloads in progress to finish.",
    "Atualizando o yt-dlp: ":
        "Updating yt-dlp: ",
    "✔ yt-dlp atualizado.":
        "✔ yt-dlp updated.",
    "A atualização terminou com código {code}.":
        "The update ended with code {code}.",
    "Instalando o {nome}…":
        "Installing {nome}…",
    "✔ {nome} instalado em {p}":
        "✔ {nome} installed at {p}",
    "Baixar o yt-dlp.exe oficial (github.com/yt-dlp, ~18 MB) para a pasta do EternalTube? O arquivo é "
    "conferido pelo SHA-256 publicado.":
        "Download the official yt-dlp.exe (github.com/yt-dlp, ~18 MB) to the EternalTube folder? The file is "
        "checked against the published SHA-256.",
    "Baixar o Deno oficial (github.com/denoland, ~45 MB) para a pasta do EternalTube?\nÉ o JavaScript que o "
    "yt-dlp usa para resolver os desafios do YouTube. O arquivo é conferido pelo SHA-256 publicado.":
        "Download the official Deno (github.com/denoland, ~45 MB) to the EternalTube folder?\nIt is the "
        "JavaScript runtime yt-dlp uses to solve YouTube's challenges. The file is checked against the published "
        "SHA-256.",
    " (o Ambário está aberto: já entra)":
        " (Ambário is open: it goes in now)",
    " (entra quando o Ambário abrir)":
        " (goes in when Ambário opens)",
    "recebido agora":
        "received now",
    "na caixa de entrada":
        "in the inbox",
    "⚠ Não deu para mandar para o Ambário: {m}":
        "⚠ Could not send to Ambário: {m}",
    "O EternalTube já está mandando os vídeos para o Ambário…":
        "EternalTube is already sending the videos to Ambário…",
    "Ambário: procurando os vídeos nas pastas…":
        "Ambário: looking for the videos in the folders…",
    "Ambário: {num} vídeo(s) mandado(s)":
        "Ambário: {num} video(s) sent",
    " — o Ambário está aberto e já está recebendo":
        " — Ambário is open and is already receiving them",
    " — entram quando o Ambário abrir":
        " — they go in when Ambário opens",
    "Ambário: os {num} vídeos das pastas já estavam lá.":
        "Ambário: the {num} videos in the folders were already there.",
    "Ambário: ⚠ erro":
        "Ambário: ⚠ error",
    "Não deu para mandar os vídeos para o Ambário:\n\n":
        "Could not send the videos to Ambário:\n\n",
    "Há downloads ou leituras em andamento. Parar e sair?":
        "There are downloads or reads in progress. Stop and quit?",
    "TIFF: FALHOU ({erro})":
        "TIFF: FAILED ({erro})",
    "TIFF: tamanho estranho":
        "TIFF: strange size",
    "Reconhecer pelo título: {situacao}":
        "Recognized by title: {situacao}",
    "não encontrado":
        "not found",
    "nenhum":
        "none",
    "ícone gerado":
        "icon created",
    "não deu para gerar o ícone":
        "could not create the icon",
    "{d:%d/%m/%Y} às {d:%H:%M} (UTC)":
        "{d:%Y-%m-%d} at {d:%H:%M} (UTC)",
    "Transmitido ao vivo em {data}":
        "Streamed live on {data}",
    "{rstrip} qps":
        "{rstrip} fps",
    " — formato {get}":
        " — format {get}",
    "estéreo":
        "stereo",
    "{get} canais":
        "{get} channels",
    " (+{len} faixa{v})":
        " (+{len} track{v})",
    "(sem título)":
        "(untitled)",
    "<img class=\"poster\" src=\"{mini_uri}\" alt=\"\"><button class=\"tocar\" title=\"Tocar o arquivo "
    "salvo\"></button><div class=\"barra\"><i></i><span>0:00 / {e}</span></div>":
        "<img class=\"poster\" src=\"{mini_uri}\" alt=\"\"><button class=\"tocar\" title=\"Play the saved "
        "file\"></button><div class=\"barra\"><i></i><span>0:00 / {e}</span></div>",
    "<div class=\"sem-video\">(sem miniatura)</div><button class=\"tocar\"></button>":
        "<div class=\"sem-video\">(no thumbnail)</div><button class=\"tocar\"></button>",
    "{inscritos} de inscritos":
        "{inscritos} subscribers",
    "{inscritos} inscritos":
        "{inscritos} subscribers",
    "<span class=\"pilula\" title=\"{e} curtidas\">{SVG_CURTIDA}{e2}</span>":
        "<span class=\"pilula\" title=\"{e} likes\">{SVG_CURTIDA}{e2}</span>",
    "<a class=\"pilula\" href=\"{video_rel}\" title=\"{video_rel}\">{SVG_ARQUIVO}Arquivo salvo</a>":
        "<a class=\"pilula\" href=\"{video_rel}\" title=\"{video_rel}\">{SVG_ARQUIVO}Saved file</a>",
    "{views} visualizaç{v}":
        "{views} view{v}",
    "ão":
        "",
    "ões":
        "s",
    "<span class=\"vazia\">Sem descrição.</span>":
        "<span class=\"vazia\">No description.</span>",
    "<section class=\"capitulos\"><h2>Capítulos</h2><ol>{itens}</ol></section>":
        "<section class=\"capitulos\"><h2>Chapters</h2><ol>{itens}</ol></section>",
    "<section class=\"nota\"><h2>{e} comentário{v}</h2>Os comentários não foram guardados nesta captura (o "
    "EternalTube 1.0 guarda o vídeo, a página e os metadados).</section>":
        "<section class=\"nota\"><h2>{e} comment{v}</h2>The comments were not kept in this capture (EternalTube "
        "1.0 keeps the video, the page and the metadata).</section>",
    "Endereço":
        "Address",
    "ID do vídeo":
        "Video ID",
    "ID do canal":
        "Channel ID",
    "Publicado em":
        "Published on",
    "Categoria":
        "Category",
    "Licença":
        "License",
    "Licença padrão do YouTube":
        "Standard YouTube License",
    "público":
        "public",
    "não listado":
        "unlisted",
    "privado":
        "private",
    "exige login":
        "requires sign-in",
    "só para membros":
        "members only",
    "Visibilidade":
        "Visibility",
    "Idade mínima":
        "Minimum age",
    "{age_limit} anos":
        "{age_limit} years",
    "{views} visualizações":
        "{views} views",
    "{likes} curtidas":
        "{likes} likes",
    "{comentarios} comentários":
        "{comentarios} comments",
    "{inscritos} inscritos no canal":
        "{inscritos} channel subscribers",
    "No dia do print":
        "On the day of the snapshot",
    "Arquivo salvo":
        "Saved file",
    "Contêiner":
        "Container",
    " (automática)":
        " (automatic)",
    "{leg} no arquivo · ":
        "{leg} in the file · ",
    "ao lado: {ao_lado}":
        "next to it: {ao_lado}",
    "Origem do arquivo":
        "File origin",
    "já estava na pasta (baixado antes, por outro programa)":
        "already in the folder (downloaded earlier, by another program)",
    "; reconhecido {como_reconhecido}":
        "; recognized {como_reconhecido}",
    " (formatos {formatos})":
        " (formats {formatos})",
    " — o YouTube tem resolução maior que a do arquivo ({meu}p)":
        " — YouTube has a higher resolution than the file's ({meu}p)",
    " — o arquivo já tem a maior resolução disponível":
        " — the file already has the highest resolution available",
    " (lista de formatos talvez incompleta: o yt-dlp não resolveu o desafio do YouTube)":
        " (format list may be incomplete: yt-dlp did not solve YouTube's challenge)",
    "Melhor no YouTube hoje":
        "Best on YouTube today",
    "Como":
        "How",
    "melhor vídeo e melhor áudio originais, juntados sem recodificar":
        "best original video and best original audio, joined without re-encoding",
    "Miniatura":
        "Thumbnail",
    "Data do print":
        "Snapshot date",
    "Arquivo salvo em":
        "File saved on",
    "{data_arquivo} (data do arquivo no disco)":
        "{data_arquivo} (file date on disk)",
    "{quando_txt} (baixado pelo EternalTube)":
        "{quando_txt} (downloaded by EternalTube)",
    "Ferramentas":
        "Tools",
    "<section class=\"ficha\"><h2>{replace}Ficha de preservação</h2><dl>{linhas}</dl></section>":
        "<section class=\"ficha\"><h2>{replace}Preservation sheet</h2><dl>{linhas}</dl></section>",
    "<section class=\"miniatura-original\"><img src=\"{mini_uri}\" alt=\"\"><div>Miniatura "
    "original{v}</div></section>":
        "<section class=\"miniatura-original\"><img src=\"{mini_uri}\" alt=\"\"><div>Original "
        "thumbnail{v}</div></section>",
    "<!DOCTYPE html>\n<html lang=\"pt-BR\"{classe_tema}>\n<head>\n<meta charset=\"utf-8\">\n<meta name=\"viewport\" "
    "content=\"width=1280\">\n<meta name=\"generator\" content=\"{PROGRAMA} {VERSAO}\">\n<title>{titulo} — "
    "{canal_nome} (cópia de arquivo)</title>\n<style>{CSS}</style>\n<script type=\"application/json\" "
    "id=\"dados-eternaltube\">{dados_json}</script>\n</head>\n<body>\n<header class=\"topo\">\n  <div "
    "class=\"marca\">{ICONE_SVG}<b>EternalTube</b><small>cópia de arquivo</small></div>\n  <div "
    "class=\"endereco\" title=\"{url}\"><span>{url}</span></div>\n  <div class=\"capturado\">Data do "
    "print<br>{quando_txt}</div>\n</header>\n<main class=\"pagina\">\n  <div class=\"principal\">\n    {player}\n    "
    "{tags_html}\n    <h1 class=\"titulo\">{titulo}</h1>\n    <div class=\"linha-canal\">\n      "
    "{avatar_html}\n      <div><div class=\"canal-nome\">{nome_canal_html}{verificado}</div><div "
    "class=\"inscritos\">{inscritos_txt}</div></div>\n      <div class=\"acoes\">{acoes}</div>\n    </div>\n    "
    "<section class=\"descricao\">\n      <div class=\"info\">{join}</div>\n      <div "
    "class=\"texto\">{texto_desc}</div>\n    </section>\n    {capitulos}\n    {nota}\n  </div>\n  <aside "
    "class=\"lateral\">\n    {ficha}\n    {mini_lateral}\n  </aside>\n</main>\n<footer class=\"rodape\">Reconstrução "
    "da página do vídeo feita pelo {PROGRAMA} {VERSAO} a partir dos metadados\noriginais (yt-dlp) no dia do "
    "print. Não é uma página do {site}: é um registro de preservação, guardado junto do vídeo,\ndo "
    "<code>.info.json</code> completo e da lista SHA-256.</footer>\n<script>{JS}</script>\n</body>\n</html>\n":
        "<!DOCTYPE html>\n<html lang=\"en\"{classe_tema}>\n<head>\n<meta charset=\"utf-8\">\n<meta name=\"viewport\" "
        "content=\"width=1280\">\n<meta name=\"generator\" content=\"{PROGRAMA} {VERSAO}\">\n<title>{titulo} — "
        "{canal_nome} (archive copy)</title>\n<style>{CSS}</style>\n<script type=\"application/json\" "
        "id=\"dados-eternaltube\">{dados_json}</script>\n</head>\n<body>\n<header class=\"topo\">\n  <div "
        "class=\"marca\">{ICONE_SVG}<b>EternalTube</b><small>archive copy</small></div>\n  <div class=\"endereco\" "
        "title=\"{url}\"><span>{url}</span></div>\n  <div class=\"capturado\">Snapshot date<br>{quando_txt}</div>\n"
        "</header>\n<main class=\"pagina\">\n  <div class=\"principal\">\n    {player}\n    {tags_html}\n    <h1 "
        "class=\"titulo\">{titulo}</h1>\n    <div class=\"linha-canal\">\n      {avatar_html}\n      <div><div "
        "class=\"canal-nome\">{nome_canal_html}{verificado}</div><div "
        "class=\"inscritos\">{inscritos_txt}</div></div>\n      <div class=\"acoes\">{acoes}</div>\n    </div>\n    "
        "<section class=\"descricao\">\n      <div class=\"info\">{join}</div>\n      <div "
        "class=\"texto\">{texto_desc}</div>\n    </section>\n    {capitulos}\n    {nota}\n  </div>\n  <aside "
        "class=\"lateral\">\n    {ficha}\n    {mini_lateral}\n  </aside>\n</main>\n<footer "
        "class=\"rodape\">Reconstruction of the video page made by {PROGRAMA} {VERSAO} from the original metadata\n"
        "(yt-dlp) on the day of the snapshot. This is not a page from {site}: it is a preservation record, kept "
        "with the video,\nthe full <code>.info.json</code> and the SHA-256 list.</footer>\n<script>{JS}</script>\n"
        "</body>\n</html>\n",
    "Guardando a foto do canal…":
        "Saving the channel's photo…",
    "Lendo a ficha técnica do arquivo…":
        "Reading the file's technical data…",
    "Calculando o SHA-256 do arquivo…":
        "Computing the file's SHA-256…",
    "Montando a página de arquivo…":
        "Building the archive page…",
    "pelo título e pela duração":
        "by title and duration",
    "pelo .info.json ao lado":
        "by the .info.json next to it",
    "pelo endereço gravado no arquivo":
        "by the address stored in the file",
    "pelo título (a duração não bate)":
        "by title (the duration does not match)",
    "à mão":
        "by hand",
    "O arquivo não existe mais:\n{arquivo}":
        "The file no longer exists:\n{arquivo}",
    "Lendo os dados do vídeo no YouTube…":
        "Reading the video's data from YouTube…",
    "Montando a página…":
        "Building the page…",
    "a página demorou demais para abrir":
        "the page took too long to open",
    "o navegador interno não abriu a página":
        "the internal browser did not open the page",
    "as imagens da página não terminaram de carregar":
        "the page's images did not finish loading",
    "não deu para gravar o TIFF: {e}":
        "could not write the TIFF: {e}",
    "o navegador interno devolveu uma imagem vazia":
        "the internal browser returned an empty image",
    "precisa de uma QApplication":
        "requires a QApplication",
    "tempo esgotado":
        "time ran out",
    "Não consegui guardar o idioma: %s":
        "Could not save the language: %s",
    # partes de frase que o programa procura ou monta
    " bi":
        "B",
    " mi":
        "M",
    " mil":
        "K",
}
