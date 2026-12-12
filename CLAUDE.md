# CLAUDE.md — Digimon Data Squad Recomp

Port nativo de **Digimon World Data Squad (PlayStation 2, NTSC-U, Namco Bandai, 2007)** por
**recompilação estática**: o código do Emotion Engine (EE, R5900/MIPS) do executável do disco
(`SLUS_xxx.xx`, nome exato lido do `SYSTEM.CNF` — **ainda não confirmado**, veja M1) é traduzido
para C++ antes da execução e compilado como programa nativo. O resto do console (GS, VU0/VU1,
IOP, SPU2, IPU, DMA/VIF/GIF, memory card) é reproduzido por um runtime. Não é emulador de CPU no
caminho normal, mas **é recompilação híbrida**: nunca afirme "zero emulação" nem fidelidade total
ao PS2. Responda em português.

Alvo único: a versão **NTSC-U** (Digimon World Data Squad). A versão japonesa (Digimon Savers:
Another Mission) e a PAL são outros executáveis: fora do escopo até o usuário pedir.

**Objetivo: rodar em Linux e Windows** (macOS depois, pelo Vulkan via MoltenVK), com launcher,
pacotes de release e atualização automática no mesmo modelo do port de Digimon World 4
(`lorransouzaaguiar/Digimon-World-4-Recomp`), que é a referência de processo deste projeto.

## Estado (atualize ao mudar)

- **2026-12-11:** M1–M3 concluídos (SLUS-21598, toolkit `36006f7` + patch de Windows). Sem janela,
  o jogo chega à introdução do New Game no Linux e, pelo `.exe` (llvm-mingw), no Wine, com frames
  idênticos. O usuário jogou ~9,5 min no Windows 11 (RTX 5070): imagem ok, 60 fps estáveis, áudio e controle ok.
- **Launcher (M7, 2026-12-11):** `launcher/` no desenho do DW4 (ISO conferida, memory card `.ps2`
  do PCSX2, teclas/atalhos/monitor/vsync/resolução 1–3× por variáveis `PS2_*` do patch, atualização
  pelos releases). Testes no Linux passam; launcher no Windows real **não verificado** (no Wine o Qt 6.12 não abre: falta `icuuc.dll`).
  Aba Gráficos refeita no modelo do DW4 (API Vulkan/OpenGL, 480p–4K = `PS2_SCALE` 1–5, desempenho) e
  visual com as cores da interface do jogo.
- **Widescreen (2026-12-11):** 4:3/16:9/21:9 (só estas têm suporte, decisão do usuário em 2026-12-12;
  16:10 e 32:9 saíram do launcher e do `run.sh`) por `PS2_ASPECT` + `src/hooks/widescreen.cpp`
  (hook por `config/probes.txt` → `ps2::set_probe` na `sceVu0ViewScreenMatrix` 0x1C9420, frustum
  0x368C9C, filtro de primitiva do GS para texto e vídeo). 4:3 idêntico ao original; verificado sem
  janela em ilha, diálogo, logos, vídeo e título. Menus de tela cheia (carregar, △, "Battle Drive"):
  fundo de ponta a ponta e painéis em 4:3 (escolha do usuário). Depois (2026-12-12): "LOAD" e letras da batalha
  corrigidos, caixa de diálogo de ponta a ponta, zoom nas salas da DATS (área em 0x36C120, câmera
  0x5E2950). Detalhes e endereços: PORT_NOTES §4b. Estados úteis (locais):
  `analysis/ws2/island.state` (ilha, frame 4800), `analysis/battle/world.state` (save do usuário no
  mundo), `analysis/battle4/prebattle.state` (frame 5980, encontro logo depois).
- **Repositório e v1.0.0 (2026-12-12):** `lorransouzaaguiar/Digimon-World-Data-Squad-Recomp`
  (público desde 2026-12-12). READMEs (en/pt-BR, imagens em `docs/`), `scripts/package_release.sh`
  (AppImage + tar.gz) e notas `docs/releases/v1.0.0.md` prontos. **v1.0.0 publicada em 2026-12-12** (pacotes gerados no CachyOS, script ajustado
  para o Arch). Pacote de Linux conferido fora do projeto
  (selftest; jogo do pacote = referência); pacotes de Linux nunca jogados com janela.
- **CachyOS (2026-12-12):** ambiente montado no Linux real (RTX 5070, NVIDIA 620, KDE/Wayland): ISO em
  `game_data/dwds.iso`, cartão do usuário em `save_data/dwds.ps2`, estados em `analysis/`. Boot sem janela ok;
  referência de identidade desta máquina em `analysis/shots-cachyos/` (a do WSL difere só por
  arredondamento da GPU). Falha de segmentação ao sair sem janela corrigida (patch, PORT_NOTES §4-L).
  O usuário jogou com janela (`./run.sh`, 60 fps no log; imagem/som/controle sem relato) e gravou
  estados em `save_data/states/` (diálogo na ilha, cidade, "Now Loading", cena da DATS). Feito com
  eles, só no código (sem pacote): zoom da DATS também pelo cenário (`0x301E7C` = 7), diálogo no
  arranjo do original (retrato no canto esquerdo) e "Now Loading" de ponta a ponta. O usuário confirmou na
  janela (DATS e mensagens ok). Depois, pelos relatos dele: retrato do Creepymon no canto e clarão
  rosa da cena dele de ponta a ponta — confirmados por ele. O `./run.sh` passou a abrir o launcher (`--direct` = jogo direto) e ele
  joga em 21:9 por ali. Legenda das cenas com o nome por cima da fala corrigida e ultrawide híbrido
  (opção "Campo de visão no ultrawide" no launcher, `DWDS_WS_FOV=hybrid|max`) e "Caixa de diálogo em 16:9"
  (`DWDS_WS_DIALOG=16:9`, só em 21:9); o usuário testou a caixa em 16:9 na janela (ok). Depois da v1.0.0, só no
  código: cenas de câmera baixa fora da ilha e da batalha levam zoom (o céu da cidade acaba na borda do 4:3;
  PORT_NOTES §4b); o usuário conferiu na janela (ok). Para testar sem tocar
  no executável em uso: `build-dev/`.

## Método e base técnica

Decisão inicial (revise com o usuário se M2 mostrar que não serve):

| Peça | Escolha | Por quê |
|---|---|---|
| Recompilador + runtime PS2 | [`snuri00/ps2-web-recomp`](https://github.com/snuri00/ps2-web-recomp) (MIT) como submódulo em `ps2recomp/`, fixado num commit | Genérico: `scripts/port.sh` vai da ISO ao executável e já levou GT4 e God of War II sem código específico do jogo. Tem runner nativo (`ps2run`: wgpu-native sobre Vulkan + SDL2), IOP rodando os IRX do próprio disco, VU1 AOT, SPU2, IPU e memory card no formato do PCSX2. É a base do `gt4-staticrecomp`. |
| Mudanças no toolkit | `patches/ps2recomp-dwds.patch` | Mesmo modelo do `patches/xboxrecomp-dw4.patch` do DW4. |
| Código próprio | `src/hooks/` (overrides de funções do jogo, widescreen, atalhos, OSD) | Nunca editar o C++ gerado. |
| Launcher | Python + PySide6/Qt Quick, como no DW4 (`launcher/`) | Já resolvido no DW4: updater pelos releases, importação de save, pacote congelado. |

Referências que **não** são base de código (detalhes em `docs/REFERENCIAS.md`):

- `danielalves96/gow-pc-port` — **GPL-3.0**: só leitura de ideias (overrides com retomada por
  `ctx->pc`, VU1 AOT, IRX compilados, launcher). **Nunca copiar código** para cá (o projeto é MIT
  e o executável contém código do jogo).
- `moesuito/gt4-staticrecomp` (MIT) — processo: tarefas numeradas, notas de release curtas no
  launcher, canais Stable/Beta, portões de identidade ("com a opção desligada, o jogo é idêntico
  à referência"), patches de comunidade refeitos como hooks próprios.
- `FridiNaTor1/SafeHouse` — port por **descompilação** (outro método); referência só de launcher,
  empacotamento multiplataforma e recursos de PC (ultrawide, FPS alto, ícones de controle).
- PCSX2 e patches `.pnach` — referência de comportamento apenas; nenhum código GPL entra no
  executável. Patches de comunidade (widescreen etc.) são refeitos como hooks próprios.

## Marcos (detalhes e checklist em `STATUS.md`)

| Marco | Conteúdo |
|---|---|
| **M1** Ambiente e análise | Ferramentas (clang, cmake, ninja, python3, SDL2, Vulkan); ISO do usuário em `game_data/`; ler `SYSTEM.CNF` → nome do ELF, serial e CRC (o que o `port.sh` imprime); SHA-1 da ISO e do ELF anotados em `STATUS.md`; IRX do disco, formatos de arquivo e middleware (FMV: PSS/IPU? áudio: qual driver?) |
| **M2** Recompilação | `ps2recomp/scripts/port.sh dwds game_data/<iso> --native-only`; repetir as rodadas de exploração até não surgirem endereços novos; registrar funções, unidades, VU1 coletado, `[sys] unhandled syscall` e `[iop] missing ...` |
| **M3** Build nativo limpo | `CMakeLists.txt` próprio que liga o C++ gerado + runtime + `src/hooks/` em `dwds_recomp`; build sem avisos novos; `run.sh` |
| **M4** Boot e tela título | Logos, FMV de abertura, tela título; roteiro de entrada sem janela + capturas de referência (`tests/scenarios/`, `scripts/soak.py --golden`) |
| **M5** Jogável | Novo jogo, primeira área, batalha, save/load no memory card, áudio sem cortes, 60/30 fps na velocidade certa |
| **M6** Windows | Compilação cruzada MinGW-w64 (`scripts/build_win.sh`), testes no Wine |
| **M7** Launcher e pacotes | Launcher bilíngue, AppImage + `.tar.gz` + `.zip` de Windows, atualização pelos releases |
| **M8** Recursos de PC | Resolução interna, widescreen por hook próprio, atalhos, OSD de FPS, importação de memory card do PCSX2 |

## Estrutura do repositório

```
ps2recomp/                    submódulo ps2-web-recomp (fixado); mudanças só via patches/
patches/ps2recomp-dwds.patch  todas as mudanças no toolkit
src/hooks/                    todo o código próprio do runtime (overrides, widescreen, OSD, atalhos)
config/                       sementes de funções/entradas, lista de VU1, patches de instrução próprios
launcher/                     launcher Qt Quick (Linux e Windows), updater.py, VERSION
packaging/                    AppRun, .desktop, ícone, README do pacote; windows/
scripts/                      setup, regen, soak, golden, triage, build_win, package_release, package_win, dist_prune
tests/scenarios/              roteiros de entrada ancorados em frame
docs/                         REFERENCIAS.md, releases/vX.Y.Z.md (notas bilíngues), imagens dos READMEs
STATUS.md  PORT_NOTES.md      estado por marco / causas de bugs, endereços, patches
game_data/ games/ src/recompiled/ analysis/ save_data/ build*/ dist/ tools/ refs/ .venv/   locais, ignorados
```

## Comandos

Existem (✅) e lista-alvo (o resto):

```bash
scripts/setup.sh                                 # ✅ submódulo, patch, eerecomp/vurecomp, wgpu-native, links
scripts/regen.sh [--explore]                     # ✅ C++ em src/recompiled/ (--explore: port.sh + sementes em config/entries.txt)
cmake -S . -B build -G Ninja -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_C_COMPILER=clang   # ✅ 1ª vez
cmake --build build -j$(nproc)                   # ✅ -> build/dwds_recomp
./run.sh                                         # ✅ abre o LAUNCHER a partir do código (AVISE antes); F5 grava em save_data/states/
./run.sh --direct                                # ✅ jogo com janela sem launcher; no WSL usa a GPU pelo GL d3d12; DWDS_ASPECT/DWDS_RES
scripts/soak.py --golden                         # sem janela, roteiro + frames de referência
scripts/triage.py <log>                          # resumo e veredito de um log
scripts/build_win.sh                             # ✅ .exe por llvm-mingw (clang; gcc não serve: musttail) -> build-win/
scripts/soak.py --wine --golden                  # o .exe no Wine, sem tela
./launcher.sh --selftest                         # ✅ launcher fora da tela
./launcher.sh --screenshot <página> <png> --lang pt --size 1120x900   # ✅ captura sem janela
scripts/test_launcher.py --iso game_data/dwds.iso [--card x.ps2]     # ✅ disco, ambiente do jogo, memory card, relatório
scripts/test_updater.py                          # ✅ atualização contra servidor local
scripts/fetch_pyside.py linux|windows <site-packages>   # ✅ PySide6 sem pip (o Ubuntu não tem ensurepip)
.venv/bin/python scripts/disasm.py 0x1c9420 +0x80        # ✅ desmonta o SLUS_215.98 (capstone no .venv)
PS2_ONE_THREAD=1 PS2_CAPTURE=<frame>,<pasta>,2 build/dwds_recomp ...   # ✅ lotes do GS com caminho, Q e Z
build/dwds_recomp ... --save-state N:x.state / --load-state x.state     # ✅ estados (ex.: ilha, frame 4800)
scripts/package_release.sh vX.Y.Z                # ✅ AppImage + tar.gz + SHA256SUMS em dist/ (jogo pelo zig, glibc 2.35)
scripts/package_win.sh vX.Y.Z                    # ✅ .zip de Windows em dist/ (depois do package_release.sh)
```

Do toolkit, já disponíveis depois do submódulo: `scripts/port.sh <nome> <iso> [--native-only]
[--no-explore] [--press 900:cross] [--frames N] [--pnach ...]`, `scripts/regress.sh record|<vazio>`,
e o runner `build/native-<nome>/ps2run <ELF> --disc <iso> --window --memcard <arquivo>.ps2`
(`PS2_SCALE=2|3`, `PS2_ONE_THREAD=1`, `--widescreen`). Variáveis próprias deste projeto usam o
prefixo `DWDS_`.

## Regras

1. **Nada do jogo no git, nunca:** ISO, ELF, IRX, arquivos extraídos, `games/`, `src/recompiled/`,
   `analysis/`, memory cards, capturas de referência. Hashes, endereços, nomes de função e
   listas de entrada podem; bytes não. Confira `git status` antes de commitar.
2. **Não abrir janela do jogo nem do launcher sem avisar o usuário.** Teste sem janela
   (`soak.py`, `ps2run` sem `--window`, `--selftest`). O que só o usuário pode confirmar (imagem,
   som, controle, jogar até um ponto) é dito como "não verificado", nunca como "funciona".
3. **Código portável:** SDL2, Vulkan (via wgpu-native do toolkit) e C/C++ padrão; o que é de um
   sistema fica isolado (`src/hooks/host_os_*.c`). Nada de DirectX.
4. **Código próprio em `src/hooks/`.** Não edite C++ gerado: corrija com override, semente em
   `config/` ou patch no toolkit. Override chama a função original para tudo o que não substitui
   e respeita retomada (se `ctx->pc` não é a entrada, chame a original imediatamente).
5. **Mudou algo em `ps2recomp/`?** Atualize o patch
   (`git -C ps2recomp add -N . && git -C ps2recomp diff > patches/ps2recomp-dwds.patch`; o `add -N`
   põe os arquivos novos no patch) e descreva em `PORT_NOTES.md`.
   Correção genérica (bug do recompilador, VU, IOP) pode virar contribuição upstream: pergunte ao usuário.
6. **Licenças:** projeto MIT. Nada de GPL dentro do executável do jogo (PCSX2, gow-pc-port):
   são referência de comportamento. Código de terceiros entra só com a licença em `licenses/`.
7. **Comportamento original por padrão:** lógica, tempo e saves do jogo não mudam. Melhorias
   (widescreen, resolução, FPS de apresentação) são opções; com a opção desligada, o resultado é
   idêntico à referência (`soak.py --golden`). Nunca acelerar a lógica sem o usuário escolher.
8. **Dois idiomas:** textos do launcher, READMEs (`README.md` en-US e `README.pt-BR.md`, sempre em
   sincronia) e notas de release em pt-BR e en-US.
9. **Pacotes:** nenhum caminho da máquina de build e nenhuma biblioteca acima da glibc 2.38
   (`package_release.sh` verifica). Dados do usuário em `~/.local/share/dwds-recomp/` (Linux) e
   `%APPDATA%\dwds-recomp\` (Windows). Memory card no formato `.ps2` do PCSX2.
10. **`dist/` só guarda a versão mais nova** (`scripts/dist_prune.sh vX.Y.Z`, chamado pelos
    scripts de pacote). Os publicados continuam no GitHub.
11. **Título do release: só a versão, `vX.Y.Z`.** O que mudou vai nas notas.
12. **Commits e push só quando o usuário pedir.** Release publicado é ação externa: confirme antes.
    Processo completo na skill `criar-release`.
13. **Nunca encerre processos por nome** (pode matar o jogo aberto do usuário): só o PID que o
    próprio script iniciou.

## Releases (modelo do DW4)

- Versão `vX.Y.Z`; recurso novo sobe o minor, correção sobe o patch; o usuário escolhe o número
  quando quiser (como no DW4 1.0.0).
- Todo release leva **Linux e Windows**: `DigimonDataSquad-Recomp-vX.Y.Z-x86_64.AppImage`,
  `...-linux-x86_64.tar.gz`, `...-windows-x86_64.zip` e `SHA256SUMS-vX.Y.Z.txt`. O `.debug.exe`
  com símbolos fica em `dist/` e **não é publicado**.
- Notas em `docs/releases/vX.Y.Z.md`: links de idioma no topo com âncora própria da versão
  (`#user-content-en-vX-Y-Z` / `#user-content-pt-br-vX-Y-Z`), seção English e seção Português
  (Brasil) com o mesmo conteúdo: o que mudou, como atualizar, como começar, testado, como
  relatar, checksums. Só o que foi verificado. Sem seções "Não testado"/"Problemas conhecidos"
  (ficam no `STATUS.md` e na conversa). Sempre o aviso de que os arquivos do jogo não vêm junto e
  qual disco é exigido (serial NTSC-U).
- Sem `gh` na máquina: release pela API do GitHub com a credencial do git (nunca imprimir o token).

## Ao terminar uma tarefa

- Rode os testes sem janela que existirem (`soak.py --golden`; `--wine --golden` se mexeu em
  código de sistema, CMake ou toolkit). Se a imagem mudou de propósito, confira e atualize as
  referências.
- Atualize `STATUS.md` e o "Estado" acima; em `PORT_NOTES.md` registre causa de bug, patch ou
  endereço novo.
- Diga o que foi verificado e o que não foi.

## Procedimentos (skills em `.claude/skills/`)

- `criar-release` — empacotar, escrever as notas bilíngues e publicar uma versão.
- A criar quando houver o que diagnosticar: `bug-de-imagem` (GS/VU1), `crash-ou-travamento`
  (syscall/IOP faltando, código não traduzido, loop de espera).
