<p align="center">
  <img src="icone.png" alt="EternalTube" width="128">
</p>

# EternalTube

> Baixa vídeos do YouTube (e de outros sites, como a BBC iPlayer) na maior qualidade, sem recodificar (o melhor vídeo e o melhor áudio originais num MKV), guarda junto a página do vídeo em HTML e TIFF, os metadados completos e a lista SHA-256, e mostra quanto de cada canal — ou de uma pesquisa dentro dele — você já salvou.

**⬇️ O jeito mais fácil:** baixe o **[EternalTools-Instalador.exe](https://github.com/EternalTools/EternalTools/releases/latest/download/EternalTools-Instalador.exe)**, abra e clique em **Instalar** no EternalTube. Ele cuida do FFmpeg e das atualizações, e não precisa de Python. Se o Windows avisar, clique em **Mais informações ▸ Executar assim mesmo**. [Conheça o EternalTools](https://github.com/EternalTools/EternalTools).

🇺🇸 **[Read in English](README.md)**

<!-- imagens -->
<p align="center">
  <img src="docs/demo.gif" alt="O EternalTube baixa os vídeos e mostra quanto do canal já foi salvo" width="760">
</p>

<p align="center">
  <a href="docs/canais.png"><img src="docs/canais.png" alt="Quanto de um canal já foi salvo" title="Quanto de um canal já foi salvo" width="380"></a>
  <a href="docs/baixar.png"><img src="docs/baixar.png" alt="Baixados, com a página de cada um" title="Baixados, com a página de cada um" width="380"></a>
</p>

<sub>Nas imagens: um canal de exemplo com <i>Viagem à Lua</i> (Georges Méliès, 1902), em domínio público.</sub>
<!-- /imagens -->

Da família **EternalTools** (EternalDub, EternalCut, EternalFanEdit, EternalRemux, EternalSite, EternalAcervo).

**Idioma:** português ou inglês, na barra de baixo. A escolha vale para todas as ferramentas EternalTools (o EternalDub e o EternalSite têm a opção deles).

---

## Por que existe

Os downloaders comuns (Stacher, yt-dlp puro) salvam o arquivo e mais nada. Para quem preserva, isso é pouco:

- o **título original, a descrição, a data de envio, o canal e a foto dele** se perdem — e somem de vez quando o vídeo é apagado;
- não fica prova de **quando** o vídeo foi salvo nem de que o arquivo **não mudou** depois;
- não dá para saber **quanto de um canal** (ou de uma banda dentro de um canal) já foi salvo, nem o que **saiu do canal** desde a última vez.

## O que fica salvo de cada vídeo

```
Canal\
  _canal\avatar.jpg, canal.json          ← foto do canal e os dados dele no dia
  2016-02-15 - Título do vídeo [ID]\
    Título do vídeo [ID].mkv             ← vídeo + áudio originais, sem recodificar
    Título do vídeo [ID].html            ← a página de arquivo (abre sem internet)
    Título do vídeo [ID].tiff            ← a mesma página em imagem sem perda (1920 px)
    Título do vídeo [ID].info.json       ← todos os metadados que o YouTube entregou
    Título do vídeo [ID].webp            ← a miniatura original
    Título do vídeo [ID].pt.vtt          ← legendas (as enviadas e, se você pedir, a automática)
    Título do vídeo [ID].sha256          ← SHA-256 de tudo (confere com sha256sum -c)
```

- **Sem recodificar:** o yt-dlp escolhe o melhor vídeo e o melhor áudio (resolução, quadros por segundo, codec, taxa) e o FFmpeg só os junta num MKV — os pacotes são copiados bit a bit (os testes conferem com `streamhash`). O MKV aceita qualquer codec (AV1, VP9, H.264, Opus, AAC, E-AC-3) e leva também os capítulos, as legendas, a miniatura e o `.info.json`.
- Também dá para salvar **só o áudio original** (Opus/AAC, sem recodificar) ou **só o áudio em FLAC**.

## A página de arquivo

<p align="center">
  <img src="docs/pagina.png" alt="Página de arquivo" width="760">
</p>

A página do player reconstruída como estava no dia: a miniatura no lugar do player (um clique toca o vídeo salvo, que está na mesma pasta), o título original, o canal com a foto e os inscritos, curtidas, visualizações, a data de envio e a descrição completa, com links e marcações de tempo que pulam para aquele ponto do vídeo. No lugar das recomendações, a **ficha de preservação**: endereço, IDs, data e hora exatas do envio, categoria, licença, tags, formatos baixados, ficha técnica do arquivo, SHA-256 e quando/com que versão do yt-dlp foi capturado.

O HTML é um arquivo só (a foto do canal e a miniatura vão embutidas). O TIFF é fotografado pelo navegador interno, de cima a baixo, sem perda (LZW), com o endereço, o título, o canal, as datas e o SHA-256 do vídeo nas etiquetas do arquivo. A página não usa a marca do YouTube: o cabeçalho diz que é uma cópia de arquivo feita pelo EternalTube.

## Página de um vídeo que você já tem (1.1)

Para os vídeos baixados antes — pelo Stacher7, pelo yt-dlp ou pelo próprio EternalTube — o EternalTube faz o **print da página do YouTube sem baixar o vídeo de novo**: lê agora o `.info.json` e a miniatura e grava, **ao lado do arquivo**, `Nome do vídeo.html`, `.tiff`, `.info.json`, `.webp` e `.sha256`. A página traz a **data do print** e a **data do arquivo** (quando ele foi baixado), a ficha técnica tirada do próprio arquivo, como ele foi reconhecido e o **melhor formato que o YouTube oferece hoje** (avisa se existe uma versão com resolução maior que a sua). Um print novo do mesmo vídeo ganha `- print AAAA-MM-DD` no nome: os anteriores e o `.info.json` original nunca são sobrescritos — dá para guardar como as contagens mudaram com o tempo.

Na aba Canais, **Páginas dos salvos** faz de todos os vídeos da pesquisa que ainda não têm página (ou botão direito ▸ **Gerar a página**); na aba Baixar, **Página de um vídeo que já tenho…** serve para qualquer arquivo.

## Mandar para o Ambário (1.2)

Com **“Mandar para o Ambário”** ligado (aba Baixar; vem ligado), cada vídeo baixado vai sozinho para o acervo do
**Ambário** 1.1. Os que já estão nas pastas (os do Stacher7 e do yt-dlp inclusive) só vão quando você pede: botão
"Mandar os salvos para o Ambário" ou botão direito de um vídeo. Vai uma ficha para `%USERPROFILE%\.ambario\entrada` com o caminho do vídeo e o que se sabe
dele: título original, canal, data de envio, descrição, capítulos, a miniatura, as legendas e a página de arquivo
(HTML + TIFF + .info.json + SHA-256). Com o Ambário aberto, ele recebe na hora; fechado, recebe quando abrir.

- O Ambário **move** o vídeo (e a página, o TIFF, o .info.json) para a pasta do acervo dele: nada fica duplicado.
  Cada mudança fica anotada em `%USERPROFILE%\.ambario\movidos.jsonl`; o EternalTube lê essas anotações e procura
  vídeos também na pasta `videos\` do Ambário, então o vídeo continua contando como salvo (com a página).
- Só vídeos: os arquivos só de áudio ficam de fora.
- **Mandar os salvos para o Ambário** (aba Baixar) procura nas pastas e manda o que falta; “Todos de novo” faz o Ambário
  completar o que faltar nos registros que já existem (página nova, legendas). Botão direito num vídeo pronto ▸
  **Mandar para o Ambário**.
- A barra de baixo mostra quantos foram (“Ambário: ✔ 12 mandados”).

## Canais: quanto já foi salvo

Escreva o canal e, se quiser, uma pesquisa — por exemplo, o canal **TravisBickle1963** e a pesquisa **Xmal Deutschland**. O EternalTube:

1. lê a lista inteira do canal (Vídeos, Shorts e Ao vivo; ~50 s para um canal de 2.800 vídeos) e guarda;
2. procura nas suas pastas o que você **já tem**, inclusive o que foi baixado por outros programas: pelo `[ID]` no nome, pelo `.info.json` ao lado, pelo endereço gravado nos metadados do arquivo ou **pelo título + a duração** (o Stacher7 grava só `Título.mkv`, com `⧸` no lugar de `/`);
3. mostra a **porcentagem salva**, quantos faltam, os que você tem só em áudio, os que precisam de conferência (título igual, duração diferente), **os mais antigos com a data de envio** e os vídeos que **saíram do canal** desde a última leitura.

A pesquisa olha os títulos sem ligar para maiúsculas, acentos, hífens e espaços, e aceita 1–2 letras de diferença: “Xmal Deutschland” acha também “X-Mal Deutschland” e “Xmal **Deutchland**” (erro de digitação comum). Dá para juntar termos com `;`, tirar um vídeo da pesquisa, marcar como salvo o que você tem em outro lugar e somar a busca do próprio YouTube (que olha a descrição, mas traz outras bandas junto).

Com uma pesquisa, a **prévia aparece em segundos** (pela busca do YouTube no canal) enquanto a lista inteira é lida para conferir. Depois da primeira vez, a lista fica guardada: analisar de novo é instantâneo e, se a lista tiver mais de 1 hora, o EternalTube procura sozinho só os **vídeos novos** (poucos segundos). **Atualizar a lista → A lista inteira de novo** descobre também os que saíram do canal.

A lista do canal só diz “há 10 anos”; as **datas exatas** dos vídeos da pesquisa são lidas sozinhas, em vários processos ao mesmo tempo, sem baixar nada. “Baixar os que faltam” manda tudo para a fila.

## Como usar

1. Instale e abra pelo EternalTools (o mais fácil) e pule para o passo 3. Pelo código: instale o [Python 3](https://www.python.org/downloads/) marcando **“Add python.exe to PATH”** e o FFmpeg (`winget install Gyan.FFmpeg`).
2. Abra o **`Iniciar_EternalTube.bat`**. Na primeira vez ele instala o que falta: PySide6 6.12.0, Pillow e o yt-dlp.
3. Na barra de baixo aparecem o yt-dlp, o JavaScript que ele usa para o YouTube (Deno, Node ou Bun) e o FFmpeg. No programa pronto, clique em **Instalar o yt-dlp** na primeira vez. Sem JavaScript, o botão **Instalar o Deno** resolve. Quando o YouTube muda e algo para de funcionar, use **Atualizar o yt-dlp**.
4. Aba **Baixar**: cole o link (vídeo, vários, ou uma playlist) e escolha a pasta. Aba **Canais**: escreva o canal e a pesquisa e clique em **Analisar**; em **Pastas…** adicione as pastas onde você já guardava vídeos.

Para gerar o `.exe`: `Gerar_EXE.bat` (o yt-dlp fica fora do `.exe` e é instalado pelo botão **Instalar o yt-dlp**, para poder ser atualizado).

## Outros sites, legendas e VPN (1.3)

- **Outros sites:** cole o link de qualquer site que o yt-dlp reconhece (BBC iPlayer, Vimeo, Dailymotion, Bandcamp,
  Internet Archive…). O vídeo vem do mesmo jeito — o melhor vídeo e o melhor áudio, sem recodificar — numa pasta com o
  nome da série, do canal ou, se o site não diz (BBC iPlayer), do domínio: `bbc.co.uk\0000-00-00 - Título [ID]\`.
  Junto ficam a página de arquivo (com o site na ficha), o `.info.json`, a miniatura e a lista SHA-256. A aba Canais e o
  Ambário continuam só para o YouTube (no Ambário, um vídeo de outro site só vai pelo botão direito).
- **Legendas:** a caixa ao lado do modo tem *Sem legendas*, *Legendas enviadas* (todas as que o canal/site publicou,
  em todas as línguas) e *Legendas enviadas + automáticas* (também a automática do YouTube no idioma do vídeo; as
  traduções automáticas para outras línguas ficam de fora — são centenas e o YouTube bloqueia por excesso). Elas vão
  embutidas no MKV (sem recodificar nada) e também ao lado, como vieram. A legenda da BBC (TTML) entra no MKV convertida
  para SRT; o `.ttml` original fica ao lado e entra na lista SHA-256. A ficha da página diz quais são automáticas.
- **Conexão… (VPN / proxy):** alguns sites só liberam o vídeo num país (BBC iPlayer: Reino Unido). Uma VPN que é
  **extensão do navegador** só desvia o tráfego do navegador; o yt-dlp sai pela conexão normal e o site responde
  *“not available from your location”*. Ligue a VPN no **aplicativo** dela (o computador inteiro) ou ponha em
  **Conexão…** o proxy SOCKS5/HTTP que a VPN oferece (ex.: `socks5://usuario:senha@uk.servidor.com:1080`), e confira com
  **Conferir o país** (para a BBC precisa dar **GB**). Opção: usar o proxy só na verificação do país
  (`--geo-verification-proxy`) e baixar pela conexão normal — mais rápido, mas nem todo site aceita.
- A BBC iPlayer também pede login: use **Cookies do Waterfox** com a conta da BBC aberta no navegador. Usar VPN para
  ver conteúdo de outro país costuma ir contra os termos do site — uso pessoal, por sua conta.

## Se o YouTube pedir para “confirmar que não é robô”

Depois de muitas leituras seguidas, o YouTube pode bloquear o seu endereço de internet por algumas horas (“Sign in to confirm you’re not a bot”). Na aba Baixar, escolha **Cookies do Waterfox** (ou Firefox, ou um **Arquivo cookies.txt…**) — um navegador em que você está logado no YouTube — e tente de novo. Os cookies não saem do computador. No Windows, o Chrome e o Edge novos protegem os cookies e o yt-dlp não consegue lê-los.

## Testes

```
python -m unittest discover -s tests -t .
```

Sem internet: o yt-dlp é um imitador (`tests/ytdlp_falso.py`) com as mesmas saídas do de verdade. Um teste usa o **yt-dlp de verdade** contra um servidor local (junção, miniatura, `.info.json` embutido, progresso) e confere que os pacotes de vídeo e áudio do MKV são idênticos aos baixados.

## Componentes e licenças

[yt-dlp](https://github.com/yt-dlp/yt-dlp) (Unlicense) · [FFmpeg](https://ffmpeg.org) (LGPL/GPL) · [Deno](https://deno.com) (MIT) · Qt/PySide6 (LGPL) · Pillow (MIT-CMU). EternalTube: licença MIT.

Guarde só o que você tem direito de guardar.
