# Novidades

## 1.4 — 22/12/2026

**Português**

- **Interface em inglês.** O programa inteiro (janelas, avisos, registro e relatórios) agora existe em português e inglês. A escolha fica na barra de baixo e vale para todas as ferramentas EternalTools; na primeira vez, segue o idioma do Windows. O EternalDub e o EternalSite continuam com a opção deles.

**English**

- **English interface.** The whole program (windows, messages, log and reports) is now available in Portuguese and English. The choice is in the bottom bar and applies to all EternalTools; the first time, it follows the Windows language. EternalDub and EternalSite keep their own option.

## 1.3 — 21/12/2026

**Português**
- **Interface com texto mínimo (22/12/2026):** rótulos de 1 ou 2 palavras; explicações, codecs e regras aparecem ao parar o mouse (e no leitor de tela). Nada mudou no funcionamento.
- **Outros sites:** a aba Baixar aceita links de qualquer site que o yt-dlp reconhece (BBC iPlayer, Vimeo, Dailymotion, Bandcamp, Internet Archive…), do mesmo jeito: o melhor vídeo e o melhor áudio, sem recodificar, numa pasta com o nome da série/canal ou, se o site não diz, do domínio (`bbc.co.uk\…`), com a página de arquivo, o `.info.json`, a miniatura e a lista SHA-256. A página diz o site e não mostra nada do YouTube.
- **Legendas:** a caixa “Legendas do canal” virou uma escolha — *Sem legendas*, *Legendas enviadas* (todas as publicadas, em todas as línguas) e *Legendas enviadas + automáticas* (também a automática do YouTube no idioma do vídeo; as traduções automáticas ficam de fora). Embutidas no MKV sem recodificar e também ao lado, como vieram. A TTML da BBC entra no MKV convertida para SRT (com o idioma), o `.ttml` original fica ao lado; rodar de novo não duplica. A ficha da página lista as legendas e marca as automáticas.
- **Conexão… (VPN / proxy):** para vídeos liberados só em outro país. Explica que a VPN em extensão do navegador não vale para o yt-dlp; aceita o proxy SOCKS5/HTTP da VPN (para tudo ou só para a verificação do país) e tem **Conferir o país** (por onde o yt-dlp está saindo). A senha do proxy não aparece no registro.
- O erro “not available from your location / geo restriction” aparece explicado em português, com o que fazer.
- No Ambário, só os vídeos do YouTube vão sozinhos; um de outro site vai pelo botão direito.
- 59 testes (11 novos), inclusive o caminho inteiro de um vídeo “da BBC” com o yt-dlp de verdade e um servidor local: pasta pelo domínio, vídeo e áudio idênticos aos baixados (streamhash), legenda TTML embutida como SRT e o original ao lado; e “Conferir o país” passando por um proxy local.

**English**
- **Minimal-text interface (Dec 22, 2026):** one- or two-word labels; explanations, codecs and rules show on hover (and in screen readers). Behavior is unchanged.
- Other sites supported by yt-dlp (BBC iPlayer, Vimeo…), same lossless download and archive page. Subtitle choice: none / uploaded / uploaded + automatic (YouTube original language), embedded without re-encoding and kept next to the video (BBC TTML embedded as SRT, original kept). “Connection…” dialog: VPN proxy (SOCKS5/HTTP, for everything or geo-verification only) with a “check the country” button. Geo-restriction errors explained. 59 tests.

## 1.2 — 12/12/2026

**Português**
- **Mandar para o Ambário** (nova opção na aba Baixar, ligada): cada vídeo que você baixa com a caixa marcada vai sozinho para o acervo do Ambário 1.1. Os que já estavam nas pastas (Stacher7, yt-dlp) só vão quando você pede (botão "Mandar os salvos para o Ambário" ou botão direito de um vídeo) — correção: antes eles iam todos sozinhos ao abrir o EternalTube. Vai uma ficha para `%USERPROFILE%\.ambario\entrada` com o caminho do vídeo, o título original, o canal, a data de envio, a descrição, os capítulos, a miniatura, as legendas e a página de arquivo (HTML + TIFF + .info.json + SHA-256). Para os vídeos que já estavam na pasta, o que se sabe vem do .info.json ao lado e do banco do EternalTube (reconhecidos pelo [ID], pelo título + duração etc.).
- Com o Ambário aberto, ele é avisado na hora (só no próprio computador, 127.0.0.1) e o vídeo entra em segundos; fechado, entra quando ele abrir. O Ambário MOVE o vídeo (e a página) para a pasta do acervo dele — nada fica duplicado — e anota em `~/.ambario/movidos.jsonl`; o EternalTube lê essas anotações, atualiza os caminhos e procura também na pasta `videos\` do Ambário (o vídeo continua salvo, com página).
- Botão **Mandar os salvos para o Ambário** (os que ainda não foram, ou todos de novo para completar página/legendas) e, no botão direito de um vídeo pronto, **Mandar para o Ambário**. A barra de baixo mostra quantos foram.
- Um arquivo que não mudou não é mandado de novo; se mudar (novo download por cima), vai outra vez. Arquivos só de áudio ficam de fora.
- 47 testes (5 novos), inclusive o caminho inteiro com o Ambário de verdade: baixa, manda, o Ambário aberto recebe e o vídeo é movido para o acervo e o EternalTube continua achando ele lá.

**English**
- **Send to Ambário** (new option, on by default): every video you download with the box ticked goes (videos already in your folders only when you ask) to the Ambário archive inbox with its metadata, thumbnail, subtitles, chapters and archive page. A running Ambário is notified on 127.0.0.1; otherwise it picks them up when it opens. Ambário hard-links the file (no extra space) and never touches it. 47 tests.

## 1.1.1 — 06/12/2026

**Português**
- **Bloqueio do YouTube (“Sign in to confirm you’re not a bot”):** depois de muitas leituras seguidas, o YouTube pode bloquear por algumas horas o endereço de internet e pedir login. Nova opção na aba Baixar: **Cookies do Waterfox / Firefox / Edge / Chrome / Brave** ou **Arquivo cookies.txt…** — o yt-dlp usa os cookies do navegador em que você está logado no YouTube (eles não saem do computador). O Waterfox é achado sozinho (o perfil usado por último). No Windows, o Chrome e o Edge novos protegem os cookies: prefira Waterfox/Firefox ou um cookies.txt exportado.
- O erro aparece explicado em português (na fila, na barra de baixo e no registro), com o que fazer.
- As datas exatas agora usam 2 processos ao mesmo tempo (eram 4), para pedir menos ao YouTube de uma vez.
- 42 testes (o yt-dlp de verdade lê um perfil do Firefox pelo caminho, como o do Waterfox).

**English**
- **YouTube block (“Sign in to confirm you’re not a bot”):** new option in the Download tab to use the cookies of a browser where you are signed in to YouTube (Waterfox — found automatically —, Firefox, Edge, Chrome, Brave or a cookies.txt file). The error is explained in Portuguese with what to do. Exact dates now use 2 parallel processes (was 4). 42 tests.

## 1.1 — 06/12/2026

**Português**
- **Página de um vídeo que você já tem:** o print da página do YouTube (HTML + TIFF) para vídeos baixados antes — pelo Stacher7, pelo yt-dlp ou pelo próprio EternalTube — sem baixar o vídeo de novo. Ao lado do arquivo ficam a página, o TIFF, o `.info.json` lido agora, a miniatura original e a lista SHA-256. Na aba Canais: **Páginas dos salvos** (todos os da pesquisa que ainda não têm página) ou botão direito ▸ **Gerar a página**; na aba Baixar: **Página de um vídeo que já tenho…** (qualquer arquivo + o link).
- **Data do print** na página (no topo e na ficha), separada da **data do arquivo** (quando ele foi baixado). A ficha diz de onde veio o arquivo (baixado pelo EternalTube ou já estava na pasta, e como foi reconhecido), traz a ficha técnica tirada do próprio arquivo e o **melhor formato que o YouTube oferece hoje** — avisa quando existe resolução maior que a do seu arquivo.
- Prints novos nunca apagam os antigos nem o `.info.json` original: ganham `- print AAAA-MM-DD` no nome. Dá para guardar como as visualizações e curtidas mudaram.
- **Análise mais rápida:** com uma pesquisa, a prévia aparece em segundos (pela busca do YouTube no canal) enquanto a lista inteira é lida para conferir; as datas exatas vêm ao mesmo tempo, em vários processos (8 vídeos em poucos segundos). Num canal já lido, o EternalTube procura sozinho só os vídeos novos se a lista tiver mais de 1 hora; **Atualizar a lista** tem “Só os vídeos novos” (segundos) e “A lista inteira de novo” (descobre os que saíram).
- **Datas exatas mais firmes:** se a primeira leitura não trouxer um vídeo, ele é lido de novo do jeito completo; os erros do yt-dlp aparecem no registro da aba Baixar e na barra de baixo (na 1.0 sumiam, e as datas podiam ficar aproximadas sem aviso).
- **Correção:** escolher as **Pastas…** enquanto outra leitura rodava não procurava nada (a 1.0 pulava em silêncio); agora procura assim que a leitura termina.
- A situação mostra “· com página” nos vídeos que já têm página. Bancos da 1.0 são atualizados sozinhos.
- 36 testes.

**English**
- **Archive page for videos you already have:** the YouTube page “print” (HTML + TIFF) for files downloaded earlier — by Stacher7, yt-dlp or EternalTube — without downloading the video again. Next to the file: the page, the TIFF, a fresh `.info.json`, the original thumbnail and a SHA-256 list. Channels tab: **Páginas dos salvos** or right-click ▸ **Gerar a página**; Download tab: **Página de um vídeo que já tenho…**.
- **Print date** on the page, separate from the **file date**; where the file came from and how it was recognised; specs read from the file itself; the **best format YouTube offers today**, flagging when a higher resolution exists.
- New prints never overwrite older ones or the original `.info.json` (they get `- print YYYY-MM-DD`).
- **Faster analysis:** a preview in seconds from the channel search while the full list loads; exact dates fetched in parallel; quick refresh of new videos only (automatic when the list is older than 1 hour); full refresh still finds removed videos.
- **Sturdier exact dates:** a second, full attempt for videos the first pass missed; yt-dlp errors are shown in the log.
- **Fix:** choosing **Pastas…** while a read was running did nothing; it now scans when the read finishes.
- 36 tests.

## 1.0 — 06/12/2026

**Português**
- Primeira versão. Baixa vídeos do YouTube na maior qualidade sem recodificar: o melhor vídeo e o melhor áudio originais juntados num MKV (cópia dos fluxos, bit a bit), com capítulos, legendas do canal, miniatura e `.info.json` dentro. Também só o áudio original ou em FLAC.
- **Página de arquivo** de cada vídeo, em HTML (abre sem internet) e TIFF sem perda: a página do player reconstruída com o título original, a descrição, o canal com a foto, as contagens do dia e a ficha de preservação (IDs, data exata, formatos, ficha técnica, SHA-256, quando e como foi capturado).
- Cada vídeo numa pasta própria (`Canal\AAAA-MM-DD - Título [ID]\`) com o `.info.json`, a miniatura original, as legendas e a lista SHA-256; na pasta do canal, `_canal` com a foto e os dados do canal.
- **Aba Canais:** lê a lista inteira do canal, reconhece o que você já tem (pelo `[ID]`, `.info.json`, endereço gravado no arquivo ou título + duração — funciona com os vídeos baixados pelo Stacher7) e mostra a porcentagem salva, o que falta, os mais antigos com a data de envio e os vídeos que saíram do canal. Pesquisa dentro do canal tolerante a erros de digitação, datas exatas lidas sozinhas, pesquisas salvas, “Baixar os que faltam”.
- Barra do motor: versão do yt-dlp, JavaScript (Deno/Node/Bun) e FFmpeg, com Atualizar o yt-dlp, Instalar o yt-dlp e Instalar o Deno (conferidos pelo SHA-256 publicado).
- 25 testes, incluindo o yt-dlp de verdade contra um servidor local (a prova de que nada é recodificado) e a janela inteira.

**English**
- First release. Downloads YouTube videos at the highest quality without re-encoding: the best original video and audio muxed into MKV (stream copy), with chapters, the channel's subtitles, thumbnail and `.info.json` inside. Audio-only (original or FLAC) too.
- **Archive page** for each video, as HTML (works offline) and lossless TIFF: the player page rebuilt with the original title, description, channel with picture, counts on that day and a preservation record (IDs, exact date, formats, file specs, SHA-256, capture details).
- One folder per video with the `.info.json`, original thumbnail, subtitles and SHA-256 list; `_canal` in the channel folder with its picture and data.
- **Channels tab:** reads a channel's full list, recognises what you already have (by `[ID]`, `.info.json`, URL in the file's metadata, or title + duration — works with Stacher7 downloads) and shows the percentage saved, what is missing, the oldest uploads with their dates and videos that left the channel. Typo-tolerant search inside the channel, exact dates fetched automatically, saved searches, “download the missing ones”.
- Engine bar: yt-dlp version, JavaScript runtime and FFmpeg, with update/install buttons (checked against the published SHA-256).
- 25 tests, including the real yt-dlp against a local server (proving nothing is re-encoded) and the whole window.
