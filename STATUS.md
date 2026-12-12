# STATUS — Digimon World Data Squad (PS2 NTSC-U) → nativo

Última atualização: 2026-12-12 (ambiente no CachyOS com a placa real; falha ao sair sem janela corrigida)

| Marco | Estado |
|---|---|
| **M1** Ambiente & Análise | ✅ |
| **M2** Recompilação Estática | ✅ (pelo `port.sh` do toolkit; ainda sem CMake próprio) |
| **M3** Build Nativo Limpo | ✅ `dwds_recomp` (Linux), sem avisos |
| **M4** Boot & Tela Título | 🟨 sem janela: logos → FMV → título → New Game → diálogos da intro; sem roteiro/golden ainda |
| **M5** Jogável | ⬜ |
| **M6** Windows | 🟨 `.exe` (llvm-mingw) jogado pelo usuário: imagem ok, 60 fps, áudio e controle ok; falta `soak.py --wine --golden` |
| **M7** Launcher & Pacotes | 🟨 launcher (Linux: selftest e testes passam) + pacote `.zip` de Windows de teste; launcher no Windows real **não verificado**; AppImage/tar.gz ainda não |
| **M8** Recursos de PC | ⬜ |

## M1 — Ambiente & Análise

- [x] Ferramentas (Ubuntu 26.04 no WSL2, glibc 2.43): clang 21.1.8, cmake 4.2.3, ninja 1.13.2, SDL2 2.32.10, Vulkan 1.4.341, 7z, unzip; wgpu-native v29.0.1.1 e `eerecomp`/`vurecomp` pelo `setup.sh --native-only`
  - Vulkan no WSL2: só `llvmpipe` (software); `/dev/dri/renderD128` dá *Permission denied* (usuário fora do grupo `render`). Basta para rodadas sem janela; GPU real fica para depois (`sudo usermod -aG render $USER`)
- [x] Submódulo `ps2recomp/` (ps2-web-recomp) fixado em `36006f7001ed00bfb3db56916ec21c93274874c9` (2026-12-08)
- [x] ISO do usuário em `game_data/dwds.iso` (cópia; nunca versionada)

### Identidade do disco (preencher; só hashes e nomes, nenhum byte do jogo)

| Campo | Valor |
|---|---|
| Serial (SYSTEM.CNF) | SLUS-21598 (`BOOT2 = cdrom0:\SLUS_215.98;1`, VER 1.00, VMODE NTSC) |
| ELF de boot | `SLUS_215.98` (2 534 388 bytes; entrada 0x100134; LOAD 0x100000 R-X 0x17e000, 0x27e000 RW 0x164c2c) |
| CRC no estilo PCSX2 (impresso pelo `port.sh`) | `7E582398` (`pnach.py crc`) |
| SHA-1 da ISO | `507f98e24a0b4464c717fa05e7da9eada3b78708` (2 913 435 648 bytes, DVD5, 1 camada) |
| SHA-1 do ELF | `ad54eb85d167093ed3b765108735189b301eea64` |
| Outros executáveis no disco (`LoadExecPS2`) | nenhum visto (só um ELF no disco) |
| IRX carregados | no disco: `IRX/` MCMAN, MCSERV, PADMAN, SIO2MAN; `IOPRP300.IMG` (CDVDMAN, CDVDFSV, …). Citados no ELF, vindos do `FS.BIN`: sdrdrv, libsd, sksound, skhsynth, sksadpcm, modhsyn, modmidi, modmsin, modsesq2, stradpcm, cdvdstm, msifrpc, psk (`data/system/psk.irx`); rede (dev9, smap, inet*, netcnf*) provavelmente não usada |
| FMV / áudio / middleware | FMV: `.PSS` (libmpeg/IPU) — OP, OP_JP, TITLE, DEMO, CITYIN, END; áudio: Sony Standard Kit (libsdr + sk*/mod* IRX); dados: pacote `FS.BIN` + índice `FS.DIR`; `DMY1G.001` = enchimento de 1 GiB |

## M2 — Recompilação Estática

- [x] `port.sh dwds ../game_data/dwds.iso --native-only` completo (toolkit `36006f7`); saídas em `ps2recomp/games/dwds` e `ps2recomp/generated/dwds` (ignoradas)
- [x] Rodadas de exploração estabilizadas: **1 rodada**, 3600 frames, 0 endereços novos, 0 imagens de janela de código
- [x] Números: 95 unidades de C++; 61 programas VU1 coletados (20 alvos de salto); 1 executável, sem código automodificável detectado
- [x] Faltas: **nenhum** `[sys] unhandled syscall` nem `[iop] missing` na rodada de 3600 frames
- 16 módulos de IOP carregados (SIO2MAN, PADMAN, MCMAN, MCSERV, Sound_Device_Library, sdr_driver, cdvd_st_driver, ADPCMstream, StandardKit Foundation/HardwareSynthesizer, Midi_Sequencer, Midi_Message_Input, SE_Sequencer2, SPU2_Synthesizer, ezmidi_driver) + IOPRP300.IMG
- Capturas (frames 300–3600, llvmpipe): logos Bandai Namco/BEC → FMV de abertura → tela título (Load/New Game/Option) → "Now Loading" → diálogos Miki/Megumi da introdução. Imagem, som e controle reais **não verificados**

## M3 — Build nativo

- [x] `CMakeLists.txt` próprio: `add_subdirectory(ps2recomp)` (ps2runtime + ps2game) + `host/main.cpp`/`host/window.cpp` do toolkit + `src/hooks/*` → `dwds_recomp`
- [x] `scripts/setup.sh` (submódulo, patch, eerecomp/vurecomp, links) e `scripts/regen.sh [--explore]`
- [x] Build Linux (clang 21) sem avisos; rodada sem janela de 2400 frames: logos → título → New Game → intro, sem faltas

## M6 — Windows (antecipado: o usuário testa no Windows primeiro)

- [x] `scripts/build_win.sh` + `cmake/toolchain-llvm-mingw.cmake`: llvm-mingw 20261202 (UCRT), wgpu-native v29.0.1.1 `windows-x86_64-gnu`, SDL2 2.32.10 MinGW estático — tudo com SHA-256 fixo em `tools/win-deps/`
- [x] `.exe` de 43 MB, só DLLs do sistema (UCRT do Win10+); Vulkan carregado em tempo de execução (backend padrão no Windows: Vulkan; `PS2_GPU_BACKEND=dx12|primary` troca)
- [x] Wine 10 sem janela, 1200 frames: Vulkan (llvmpipe via winevulkan), frames 300/600/900/1200 **bit a bit iguais** ao Linux
- [x] Com janela no Windows real (usuário, 2026-12-11): RTX 5070 (driver 621.40) por Vulkan; 34 276 frames (~9,5 min) sem faltas; imagem sem bugs aparentes, **60 fps estáveis**, controle e áudio funcionando
- [ ] `scripts/soak.py --wine --golden`

## M7 — Launcher e pacotes

- [x] Launcher Qt Quick (`launcher/dwds_launcher.py`, `qml/Main.qml`), mesmo desenho do DW4: Jogar (ISO conferida por SYSTEM.CNF + SHA-1 do SLUS; só o executável é extraído), Gráficos (resolução interna 1×/2×/3×, monitor, tela cheia, vsync, FPS no título), Controles (teclado on/off, teclas trocáveis, atalhos de fechar teclado/controle), Saves e dados (memory card `.ps2` do PCSX2: lista os saves, importa `.ps2`/backup, exporta, backup `.zip`), Suporte (relatório com faixa de FPS, logs), atualização pelos releases (`updater.py` do DW4)
- [x] Opções viram variáveis genéricas do runner (patch do toolkit): `PS2_KEYBOARD`, `PS2_KEYMAP`, `PS2_QUIT_KEYS`, `PS2_QUIT_PAD`, `PS2_WINDOW_SIZE`, `PS2_WINDOW_TITLE`, `PS2_TITLE_STATS`, `PS2_DISPLAY_RANK`/`PS2_DISPLAY`, `PS2_VSYNC`; linha `[speed]` no log a cada 5 s
- [x] `./launcher.sh --selftest`, `scripts/test_launcher.py --iso ... --card ...` (24 verificações, com o cartão real do usuário), `scripts/test_updater.py` — todos passam no Linux
- [x] `scripts/package_win.sh vX.Y.Z`: `.zip` com stub `.exe` (llvm-mingw), Python 3.12.10 embutível, PySide6 6.12.1, jogo sem símbolos; barreiras de arquivo do jogo, caminho da máquina de build, DLLs e caminho longo passam. Teste `v0.1.0-teste` copiado para `Desktop\DigimonDataSquad-Recomp-v0.1.0-teste-windows-x86_64\`
- [x] Aba Gráficos no modelo do DW4 (2026-12-11): API (Vulkan/OpenGL), resolução 480p/720p/1080p/1440p/2160p (→ `PS2_SCALE` 1–5), proporção (só 4:3 até o widescreen), janela (monitor, tela cheia, vsync, FPS no título), desempenho (paralelo ↔ `PS2_ONE_THREAD`). Visual refeito com as cores da interface do jogo (placas hexagonais prateadas, cores do menu de batalha, rótulos verde-limão, piso de grade ciano); ícone novo
- [x] Sem janela: 4× (2048×1792) no Linux e no Wine; OpenGL no Linux e no Wine (llvmpipe). 5× não cabe no llvmpipe (limite 128 MB); numa placa real não verificado
- [x] Widescreen próprio (2026-12-11): 4:3, 16:9, 16:10, 21:9, 32:9 no launcher (`PS2_ASPECT`). Hook na `sceVu0ViewScreenMatrix` (0x1C9420) + frustum alargado; texto e vídeo de volta a 4:3 pelo filtro de primitiva do GS; caixas e menus já saem 4:3 pela projeção. Sem janela: ilha (16:9/21:9/32:9, sem objetos sumindo nas bordas), diálogo (16:9/21:9), logos/vídeo/título (16:9); 4:3 idêntico ao original; `.exe` no Wine = Linux. Usuário jogou em widescreen (v0.1.2): funcionou, mas menus de tela cheia ficavam numa coluna 4:3 → corrigido na `v0.1.3-teste` (fundo de ponta a ponta, escolha dele): tela de carregar, menu do △ e aviso "Battle Drive" verificados sem janela em 16:9, sem regressão em diálogo/HUD/mundo; 4:3 idêntico; `.exe` no Wine = Linux. Relatos na v0.1.3 (2026-12-12): "LOAD" fora do quadrado no menu do △ e letras embaralhadas nos painéis de comando da batalha → corrigidos no código (sem pacote novo; o usuário pede quando quiser): verificado sem janela em 16:9 (menu do △, tela de carregar, menu de comandos da batalha, diálogo igual ao anterior); 4:3 idêntico. Caixa de diálogo de ponta a ponta (pedido de 2026-12-12) feita e verificada no diálogo da introdução; menus, batalha e tela de carregar sem mudança. Pacote `v0.1.4-teste` (2026-12-12, pedido do usuário) com tudo isto; `.exe` no Wine = Linux na conversa da DATS. Salas da DATS: zoom (escolha do usuário) — verificado sem janela no "DATS Menu" e na conversa com o Sampson; ilha, batalha e 4:3 sem mudança. Bug dos efeitos sonoros que paravam (relato na v0.1.4): causa no SPU2 do toolkit (ENDX de amostra sem loop), corrigido e verificado sem janela (300 trocas no menu da DATS, 0 erros; antes falhava após 27); som em si não ouvido por mim; pacote `v0.1.5-teste` (no Wine: 64 trocas, 0 erros). `run.sh` no WSL: aborta com `EGL BadAccess` (OpenGL do wgpu + SDL); ajustes `PS2_ONE_THREAD=1` e `SDL_RENDER_DRIVER=software`, o último ainda não testado com janela. Relatos v0.1.5: som dos menus confirmado normal pelo usuário; nuvens quadriculadas = arte do jogo (ver PORT_NOTES §4b); primeira chegada à DATS em 4:3 → diagnóstico no log (próximo pacote). **Não visto:** HUD durante os ataques, Evolution Map, lojas, outros vídeos
- [ ] Launcher no Windows real (no Wine não abre: o Qt 6.12 usa a `icuuc.dll` do Windows 10 1903+, que o Wine não tem)
- [ ] Janela do jogo com as opções novas (teclas trocadas, atalhos de fechar, monitor, vsync, tamanho da janela) — só com janela, não verificado
- [x] `scripts/package_release.sh` (2026-12-12): AppImage + tar.gz; jogo pelo zig (glibc 2.35, libc++ estática), SDL2 da `pysdl2-dll`, launcher com Python portátil + PySide6 (sem PyInstaller), xcb-util do Ubuntu 22.04; glibc mínima do pacote 2.35. Conferido fora do projeto: `--selftest` do AppImage (com pasta de dados temporária) e 12 quadros do boot do jogo do pacote = referência
- [x] Pacotes da v1.0.0 gerados no CachyOS (2026-12-12; `package_release.sh` ajustado para o Arch: `SDL_config.h` do sistema e `.deb` abertos pelo `bsdtar` sem `dpkg-deb`). Conferidos fora do projeto: checksums; `--selftest` do AppImage e do `.tar.gz`; jogo do pacote de Linux e `.exe` do `.zip` no Wine com os 12 quadros do boot em 4:3 iguais à referência. Launcher de Windows no Wine não abre (Qt/ICU), não conferido; nenhum pacote jogado com janela até então
- [x] AppImage da v1.0.0 aberto e jogado pelo usuário no CachyOS (2026-12-12): funcionou
- [x] Canto preto no céu das cenas da cidade em 16:9/21:9 (relato do usuário, depois da v1.0.0; só no código): o céu do cenário acaba na borda do 4:3; cenas de câmera baixa fora da ilha e da batalha levam o zoom das salas da DATS. Sem janela: as 3 gravações da cena sem preto em 16:9 e 21:9; as outras 28 gravações iguais ao build anterior em 16:9 e 21:9; boot em 16:9 igual; 4:3 idêntico à referência. O usuário conferiu na janela: ficou bom; em 21:9 o zoom corta bastante em cima e embaixo
- [x] **v1.0.0 publicada** (2026-12-12, repositório público): release com AppImage, `.tar.gz`, `.zip` de Windows e `SHA256SUMS`; tamanho e SHA-256 dos anexos conferidos contra o `dist/`; âncoras de idioma das notas presentes
- [x] F5 na janela grava estado de depuração (para reproduzir um ponto sem janela); usado pelo usuário no CachyOS (2026-12-12)
- [x] READMEs (en/pt-BR) com capturas em `docs/`, notas `docs/releases/v1.0.0.md` (release ainda não publicado: repositório privado)
- Ícone próprio (`packaging/dwds-recomp.png`, `scripts/make_icon.py`); `LICENSE` MIT criado

## Linux real (CachyOS, 2026-12-12)

- [x] Ambiente: CachyOS, RTX 5070 (NVIDIA 620.85.02, Vulkan), clang 23.1.5, sdl2-compat; `setup.sh`, `regen.sh --explore` (95 unidades, 61 programas VU1, 0 endereços novos) e build sem avisos
- [x] Boot sem janela na placa real: 3600 quadros em ~7 s, sem faltas; quadros iguais entre rodadas; contra o WSL só arredondamento da GPU (≤ 5/255) → referência local `analysis/shots-cachyos/`
- [x] Falha de segmentação ao sair sem janela (driver NVIDIA) corrigida no patch do toolkit (PORT_NOTES §4-L)
- [x] Estados do Windows carregam aqui; ilha, encontro, menu do △, comandos da batalha, "DATS Menu" e conversa com o Sampson conferidos em 16:9
- [x] `./launcher.sh --selftest`, `test_launcher.py` (com o cartão do usuário) e `test_updater.py` passam
- [x] Com janela: o usuário jogou pelo `./run.sh` (16:9, 1080p) e gravou 5 estados com F5; o log marca 59,8–59,9 fps, sem faltas. Imagem, som e controle: sem relato dele ainda
- [x] DATS em 4:3 depois do Creepymon: zoom também quando o cenário (`0x301E7C`) é 7; conferido sem janela no estado do usuário (16:9). Falta ele ver na janela
- [x] Diálogo no arranjo do original (retrato no canto esquerdo, texto ao lado, brilho azul sem esticar) e tela "Now Loading" de ponta a ponta com logo e texto nos cantos: conferidos sem janela em 16:9, 16:10, 21:9 e 32:9 (diálogo) e 16:9 (carregamento); ilha, encontro, menus e "DATS Menu" bit a bit iguais ao build anterior; 4:3 idêntico à referência. O usuário confirmou na janela: DATS e mensagens ok
- [x] Relatos da mesma sessão corrigidos e conferidos sem janela em 16:9 (falta ele ver): retrato do Creepymon por cima do texto (retrato maior que o das pessoas) e clarão rosa da cena dele em 4:3 (sprite liso tratado como vídeo); boot em 16:9 com vídeo, estados e 4:3 sem mudança. Confirmado pelo usuário na janela
- [x] `./run.sh` abre o launcher (`--direct` para o jogo sem launcher); o usuário jogou em 21:9, 1440p, pelo launcher no CachyOS
- [x] Legenda das cenas com o nome por cima da fala ("Marcus", 16:9 e 21:9): nome e fala são textos separados na mesma linha; conferido sem janela em 21:9 nas 4 gravações dele; boot em 16:9, estados e 4:3 sem mudança. Falta ele ver
- [x] Ultrawide híbrido (padrão) × campo máximo, opção nova na aba Gráficos (`DWDS_WS_FOV`): em 21:9 a borda do mapa na Sneyato Forest some; conferido sem janela em floresta, ilha, batalha, cenas e menu do △; 16:9 e 4:3 bit a bit iguais, 21:9 "máximo" igual ao de antes; testes do launcher passam. Falta ele ver
- [x] Proporções com suporte: só 4:3, 16:9 e 21:9 (decisão do usuário); 16:10 e 32:9 saíram do launcher, do `run.sh --direct`, dos READMEs e das notas da v1.0.0. A opção do campo de visão só aparece com 21:9 escolhido (conferido por captura fora da tela)
- [x] "Caixa de diálogo em 16:9" (opção do launcher, só em 21:9; `DWDS_WS_DIALOG`): conferida sem janela na conversa com o Sampson em 21:9; desligada, 21:9 igual a antes; 16:9 e 4:3 sem mudança; testes do launcher passam. O usuário testou na janela: ficou bom
- [x] Texto de ajuda da opção "em paralelo" reescrito (medido: numa thread só, ela fica ~90% ocupada na floresta em 21:9/1440p; em paralelo sobra folga)
- [x] Suporte → "Relatar um problema": grava um `.zip` (relatório + log inteiro, sem a pasta pessoal), abre a pasta dele e abre no navegador um issue novo do repositório já preenchido só com os dados da máquina e as opções (o log não vai no texto, decisão do usuário); o `.zip` é arrastado para o issue pela pessoa, porque o GitHub não aceita anexo pelo endereço. Nada é enviado sozinho e não há credencial no launcher. Testes passam; o navegador abrindo de verdade **não verificado**, e o issue só funciona para terceiros quando o repositório for público

## Não testado / limites conhecidos

- Pacotes de Linux (AppImage, tar.gz) nunca jogados com janela; no Linux, som e controle sem relato explícito do usuário.
- GPU real no WSL2: sem acesso a `/dev/dri/renderD128` (grupo `render`); testes daqui usam llvmpipe.
