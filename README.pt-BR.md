# Digimon World Data Squad — Recomp

[English](README.md) · **Português (Brasil)**

**Recompilação estática experimental de Digimon World Data Squad (PlayStation 2, NTSC-U, 2007)**
num programa nativo x86-64 para Linux e Windows, feito sobre o
[ps2-web-recomp](https://github.com/snuri00/ps2-web-recomp).
O código do processador principal do PS2 (o Emotion Engine, uma CPU MIPS) é traduzido para C++
antes da execução e compilado de forma nativa. O resto do console (sintetizador gráfico, unidades
vetoriais, o processador de E/S rodando os módulos do próprio disco, som, decodificador de vídeo,
memory card) é reproduzido pelo runtime do toolkit. É um port híbrido, não um emulador de CPU, e
não promete fidelidade total ao PS2.

> Este repositório **não contém código nem dados do jogo**. Você precisa da sua própria cópia de
> Digimon World Data Squad para PS2, obtida legalmente (NTSC-U, `SLUS-21598`). O C++ é gerado na
> sua máquina a partir do seu disco e nunca vai para o git.

> **Roda no Linux e no Windows**, com o mesmo launcher e um download para cada sistema na
> [página de releases](https://github.com/lorransouzaaguiar/Digimon-World-Data-Squad-Recomp/releases).
>
> **Jogável de um novo jogo até a terceira área** (Walter Island, sede da DATS, Sneyato Forest),
> com batalhas, menus, save e load, no Windows 11 e no Linux (CachyOS): 60 fps em 1440p e 4K, em
> 4:3, 16:9 e 21:9, no computador do autor. O resto do jogo ainda não foi jogado.

![Tela título, 16:9](docs/title_screen.png)

## Estado

| Marco | |
|---|---|
| Recompilação: 1 executável, 95 unidades de C++, 61 programas de VU1; nenhuma chamada de sistema sem tratamento nem módulo de E/S faltando | ✅ |
| Boot, logos, vídeo de abertura, tela título | ✅ |
| Novo jogo, Walter Island, primeiras batalhas, sede da DATS, Sneyato Forest | ✅ jogado no Windows 11 e no CachyOS |
| Save e load (memory card no formato `.ps2` do PCSX2) | ✅ |
| Efeitos sonoros, música, vozes | ✅ |
| Controle e teclado | ✅ |
| Resolução interna de 480p a 4K | ✅ jogado em 1440p e 4K |
| Widescreen (16:9 e 21:9) por hooks próprios do port | ✅ jogado em 4:3, 16:9 e 21:9 |
| Launcher no estilo do jogo, em português (Brasil) e inglês | ✅ |
| Atualização pelo launcher (AppImage e `.zip` de Windows) | ✅ testada contra um servidor local no lugar do GitHub |
| Windows 10/11 (`.zip`) | ✅ onde o autor joga |
| Linux (AppImage e `.tar.gz`) | ✅ jogado no CachyOS, pelo AppImage e a partir do código |
| O resto do jogo, o final | ⬜ ainda não jogado |
| macOS | ⬜ planejado |

Detalhes completos: [STATUS.md](STATUS.md).

### O que foi testado, e como

- **Windows 11 e Linux (CachyOS, KDE no Wayland)**, no computador do autor (NVIDIA GeForce RTX
  5070, Vulkan): jogado de um novo jogo até a Sneyato Forest, em 1440p e 4K, em 4:3, 16:9 e 21:9,
  a 60 fps estáveis, com controle. Imagem, som e controles foram conferidos jogando; os menus em
  widescreen, a caixa de diálogo e as telas de batalha foram conferidos um a um.
- **Testes automáticos, sem janela** (Linux e o build de Windows no Wine): do boot ao diálogo de
  abertura, os quadros batem bit a bit com os de referência em 4:3; com widescreen, a ilha, uma
  batalha, os menus, as salas da DATS e a caixa de diálogo foram comparados quadro a quadro. Onde
  o build de Windows rodou no Wine (boot, ilha, batalha, uma conversa na DATS), ele desenhou os
  mesmos quadros que o build de Linux.
- **Linux**: os pacotes de release são conferidos fora do projeto (o autoteste do launcher e o jogo
  do pacote batendo com os quadros de referência). No CachyOS o jogo foi jogado pelo AppImage da
  v1.0.0 e a partir do código; o `.tar.gz` tem o mesmo conteúdo e só foi conferido sem janela.
  Relatos de outras distribuições Linux são bem-vindos.
- Só um computador foi usado. Placas de vídeo AMD e Intel não foram experimentadas.

## Jogando um release

Um download para o seu sistema, nada para instalar. Os dados do jogo **não** vêm junto: vêm do
seu próprio disco.

### Windows

1. Baixe `DigimonDataSquad-Recomp-<versão>-windows-x86_64.zip` da
   [página de releases](https://github.com/lorransouzaaguiar/Digimon-World-Data-Squad-Recomp/releases)
   e extraia **tudo** para uma pasta qualquer.
2. Abra `DigimonDataSquad-Recomp.exe` (o launcher). Na primeira vez o Windows pode avisar que o
   programa é desconhecido (SmartScreen): **Mais informações → Executar assim mesmo**.
3. Na tela **Jogar**, escolha a imagem (`.iso`) do seu disco de Digimon World Data Squad.
4. Clique em **JOGAR**.

Requisitos: Windows 10 ou 11, 64 bits, e placa de vídeo com driver Vulkan (o OpenGL pode ser
escolhido no launcher). O `.zip` traz o launcher (com Python e Qt próprios) e o jogo.

Memory card, opções e logs ficam em `%APPDATA%\dwds-recomp\` (cole isso na barra de endereços do
Explorador), fora da pasta extraída, então uma versão nova os mantém.

### Linux

1. Baixe `DigimonDataSquad-Recomp-<versão>-x86_64.AppImage` da
   [página de releases](https://github.com/lorransouzaaguiar/Digimon-World-Data-Squad-Recomp/releases).
2. Torne-o executável e abra: `chmod +x DigimonDataSquad-Recomp-*.AppImage`, depois dois cliques
   (ou `./DigimonDataSquad-Recomp-*.AppImage`).
3. Na tela **Jogar**, escolha a imagem (`.iso`) do seu disco.
4. Clique em **JOGAR**.

Requisitos: Linux x86-64 com glibc 2.35 ou mais nova (Ubuntu 22.04+, Fedora 36+, Arch, SteamOS) e
placa de vídeo com driver Vulkan (ou OpenGL, escolhido no launcher). Se o AppImage não abrir por
falta de FUSE, rode com `--appimage-extract-and-run` ou use o `.tar.gz` (mesmo conteúdo: extraia e
rode `./DigimonDataSquad-Recomp`).

Memory card, opções e logs ficam em `~/.local/share/dwds-recomp/`, fora do AppImage.

## Arquivos do jogo

Você precisa do seu próprio disco de Digimon World Data Squad para PS2, **NTSC-U** (`SLUS-21598`).
A versão japonesa (Digimon Savers: Another Mission) e a PAL são outros executáveis e não são
suportadas. O launcher confere a imagem do disco (`SYSTEM.CNF` e o SHA-1 do executável) e lê o
jogo direto do `.iso`; só o executável (2,5 MB) é copiado para fora dela.

Nunca compartilhe arquivos do jogo, nem os anexe a relatos de bug.

## Launcher

É o mesmo no Linux e no Windows. Num release, é o que o download abre; a partir do código-fonte,
`./launcher.sh` (e `./launcher.sh --play` inicia o jogo com as opções salvas).

![Launcher, tela Jogar](docs/launcher.pt-BR.png)

![Launcher, tela Gráficos](docs/launcher_graphics.pt-BR.png)

| Tela | O que faz |
|---|---|
| Jogar | a imagem do disco (`.iso`), placa de vídeo detectada, versão, botão Jogar; atualizações (veja abaixo) |
| Gráficos | API gráfica (Vulkan ou OpenGL); resolução interna (480p a 4K); proporção (4:3, 16:9, 21:9); em 21:9, o campo de visão (híbrido ou máximo) e a caixa de diálogo na largura do 16:9; o monitor em que o jogo abre, tela cheia, sincronização vertical, FPS na barra de título; o modo paralelo |
| Controles | teclado como controle 1 (liga/desliga) e suas teclas; atalhos que fecham o jogo (teclado e controle) |
| Saves e dados | os saves do memory card, backup, exportação em `.zip`, importação de cartão `.ps2` do PCSX2 (o cartão atual ganha um backup antes) |
| Suporte | o que tentar se o jogo estiver lento, pasta de logs, relatório de problema (sistema, placa de vídeo, opções, resumo de FPS) sem o nome da sua pasta pessoal; um botão que abre um issue novo no GitHub já preenchido com os dados do computador e grava um `.zip` com o relatório e o log para você arrastar para ele (você confere e envia com a sua conta) |

A interface fica em português (Brasil) ou inglês, conforme o idioma do sistema; dá para trocar na
barra lateral.

### Atualizações

O launcher procura uma versão nova nos releases do GitHub ao abrir (no máximo uma consulta a cada
6 horas; dá para desligar) ou pelo botão **Procurar atualização** na tela Jogar.

- **AppImage** (numa pasta em que você pode gravar) e o **`.zip` de Windows**: **Atualizar agora**
  baixa o pacote, confere o SHA-256 publicado no release e reabre o launcher na versão nova. O
  memory card e as opções continuam onde estão.
- **`.tar.gz` de Linux e código-fonte**: o launcher só avisa e abre a página do release.

## Widescreen

O widescreen é trabalho próprio do port, não um patch do PCSX2: hooks na projeção do jogo
(`sceVu0ViewScreenMatrix`) e um filtro no que é enviado ao sintetizador gráfico.

- O cenário 3D fica mais largo, sem esticar, e nada some nas bordas da tela.
- Vídeos ficam em 4:3 no meio da tela; os fundos dos menus de tela cheia vão de ponta a ponta e
  os painéis dos menus ficam em 4:3.
- A caixa de diálogo vai de ponta a ponta no arranjo do original: retrato no canto esquerdo, nome
  e fala ao lado. Nas cenas com faixas pretas, a legenda (nome e fala) fica no lugar certo.
- A tela "Now Loading" e os clarões das cenas vão de ponta a ponta.
- As salas da DATS, desenhadas para tela 4:3, ganham um zoom para as bordas não aparecerem. As
  cenas de história com câmera baixa fora da ilha levam o mesmo zoom: o céu delas acaba na borda
  do 4:3.
- Em **4:3** a imagem é idêntica à original (conferido quadro a quadro).

As proporções com suporte são **4:3, 16:9 e 21:9**. Em 21:9 o launcher mostra duas opções a mais:

- **Campo de visão no ultrawide**: os cenários não foram feitos para uma visão tão larga. No modo
  **híbrido** (padrão) a cena alarga até o campo de visão do 16:9 e o resto vira zoom (corta um
  pouco em cima e embaixo); no **máximo** aparece tudo o que cabe, e em alguns lugares dá para ver
  o fim do cenário nas laterais.
- **Caixa de diálogo em 16:9**: em vez de ir de ponta a ponta, a caixa fica no meio com a largura
  que teria numa tela 16:9.

## Controles

Qualquer controle que a SDL2 reconheça (Xbox, PlayStation e parecidos) funciona, nos dois
sistemas. O teclado age como controle 1; as teclas abaixo são as padrão e podem ser trocadas no
launcher (**Controles**):

| Tecla | Comando do PS2 |
|---|---|
| Enter / Backspace | START / SELECT |
| Z / X / A / S | ✕ / ○ / □ / △ |
| Q / W | L1 / R1 |
| 1 / 2 | L2 / R2 |
| Setas | Direcional |
| I J K L | Analógico esquerdo |
| 8 4 5 6 | Analógico direito |

A tela cheia não tem botão de fechar: **Ctrl+Q** fecha na hora, ou segure **Select+Start**
(Back+Start no controle de Xbox) por 1 segundo. Os dois podem ser trocados ou desligados em
**Controles**. **F11** alterna a tela cheia. O que não foi salvo dentro do jogo se perde, como ao
fechar a janela.

## Compilando a partir do código

A máquina de build é Linux (as usadas são Ubuntu 26.04 no WSL2 e CachyOS, baseado no Arch); o
build de Windows é compilação cruzada a partir dela.

```bash
# Ubuntu / Debian
sudo apt install git cmake ninja-build clang python3 python3-venv curl unzip p7zip-full \
    libsdl2-dev libvulkan-dev libx11-dev
# Arch / CachyOS
sudo pacman -S --needed git cmake ninja clang python curl unzip 7zip sdl2-compat \
    vulkan-icd-loader libx11

git clone --recursive https://github.com/lorransouzaaguiar/Digimon-World-Data-Squad-Recomp.git
cd Digimon-World-Data-Squad-Recomp
scripts/setup.sh                 # submódulo do toolkit, patch do projeto, ferramentas do recompilador, wgpu-native

# copie a imagem do seu disco para game_data/dwds.iso

scripts/regen.sh --explore       # gera src/recompiled/ a partir do seu disco
cmake -S . -B build -G Ninja -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_C_COMPILER=clang
cmake --build build -j$(nproc)
./run.sh                         # abre o launcher (./run.sh --direct: o jogo numa janela)
```

Compilar o código gerado pede vários GB de RAM; diminua o `-j` se faltar memória. O código gerado
precisa do clang (usa `musttail`); o GCC não serve.

`DWDS_RES=1440 DWDS_ASPECT=21:9 ./run.sh --direct` escolhe a resolução interna e a proporção sem o
launcher. Rodando a partir do código, **F5** grava um estado de depuração em `save_data/states/`,
para repetir aquele ponto do jogo sem janela (`--load-state`).

### Build de Windows (compilação cruzada no Linux)

```bash
scripts/build_win.sh             # -> build-win/dwds_recomp.exe
```

Ele baixa o [llvm-mingw](https://github.com/mstorsjo/llvm-mingw), a SDL2 e o wgpu-native para
`tools/win-deps/`, com versões e checksums fixos. O resultado importa só DLLs do próprio Windows.

### Pacotes de release

```bash
scripts/package_release.sh vX.Y.Z     # Linux: .AppImage e .tar.gz
scripts/package_win.sh vX.Y.Z         # Windows: .zip (rode depois do de Linux)
```

Os dois gravam em `dist/`, com um arquivo `SHA256SUMS` para os três downloads. O jogo de Linux é
compilado com o [zig](https://ziglang.org/) como compilador, para rodar com glibc 2.35 ou mais
nova. Os scripts se recusam a terminar se um pacote tiver arquivo do jogo, caminho da máquina de
build, biblioteca que peça glibc acima da 2.38 ou (Windows) uma DLL inesperada ou caminho longo
demais para o Windows. Os executáveis empacotados contêm o código recompilado do jogo; dados do
disco nunca entram.

## Relatando um problema

No launcher: **Suporte → Relatar um problema**. O botão abre no navegador uma
[issue](https://github.com/lorransouzaaguiar/Digimon-World-Data-Squad-Recomp/issues) nova, já
preenchida com o sistema, a placa de vídeo e as opções, e grava um arquivo `relato-….zip` com o
relatório e o log inteiro do jogo (sem o nome da sua pasta pessoal), abrindo a pasta dele.

1. Descreva o que aconteceu e em que ponto do jogo.
2. Arraste o `.zip` para dentro da caixa de texto da issue: é o log que permite achar a causa.
3. Confira e envie com a sua conta do GitHub. O launcher não envia nada sozinho.

Um save do memory card perto do lugar ajuda. Nunca anexe arquivos do jogo.

## Para desenvolvedores

- [STATUS.md](STATUS.md): o que funciona, o que falta, marco a marco.
- [PORT_NOTES.md](PORT_NOTES.md): endereços, hooks, patches do toolkit, como cada bug foi achado.
- [docs/REFERENCIAS.md](docs/REFERENCIAS.md): os outros ports de onde este aprendeu.
- `src/hooks/` tem todo o código próprio do runtime (widescreen e seus filtros); o C++ gerado
  nunca é editado.
- As mudanças no toolkit ficam em `patches/ps2recomp-dwds.patch`, aplicado pelo `scripts/setup.sh`.
- `build/dwds_recomp ... --frames N --press F:cross --frames-dir D` roda o jogo sem janela com
  entrada por roteiro; `--save-state` / `--load-state` pulam para um ponto salvo.
- `scripts/test_launcher.py` e `scripts/test_updater.py` testam o launcher e o atualizador (contra
  um servidor local).

## Créditos

- [snuri00/ps2-web-recomp](https://github.com/snuri00/ps2-web-recomp) (MIT): o recompilador e o
  runtime sobre os quais este port é feito.
- [moesuito/gt4-staticrecomp](https://github.com/moesuito/gt4-staticrecomp): ideias de processo
  (portões de identidade, canais de release), no mesmo toolkit.
- [danielalves96/gow-pc-port](https://github.com/danielalves96/gow-pc-port) e
  [FridiNaTor1/SafeHouse](https://github.com/FridiNaTor1/SafeHouse): estudados por ideias de
  overrides, launchers e recursos de PC; nenhum código copiado.
- PCSX2: referência de como o console se comporta; nenhum código dele é usado.
- O launcher e o processo de release seguem o
  [Digimon World 4 — Recomp](https://github.com/lorransouzaaguiar/Digimon-World-4-Recomp), do mesmo autor.

## Aviso legal

Projeto de fãs, não oficial, sem vínculo com Bandai Namco, Toei Animation ou Sony nem endossado
por elas. Digimon World Data Squad e todos os nomes e artes relacionados pertencem aos seus donos.
As capturas de tela aqui servem para documentar o port; a licença do projeto não as cobre.

## Licença

O código deste projeto está sob a [Licença MIT](LICENSE). Ela cobre o que está neste repositório:
os hooks, o launcher, os scripts e os patches.

Ela não cobre o jogo. Digimon World Data Squad, seu código, dados, nomes e artes pertencem aos seus
donos; nada disso está neste repositório, e o C++ gerado a partir do seu disco é seu para manter
na sua máquina, não para redistribuir. O toolkit ps2-web-recomp (um submódulo) é MIT; veja o
`LICENSE` dele. As licenças de terceiros que vão nos pacotes estão na pasta `licenses/` de cada um.
