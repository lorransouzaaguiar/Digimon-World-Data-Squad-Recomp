# PORT_NOTES — Digimon Data Squad Recomp

Registro técnico: causa de cada bug corrigido, endereços de funções do jogo usados em hooks,
mudanças no toolkit (`patches/ps2recomp-dwds.patch`) e decisões. Só endereços, nomes e
descrições — nenhum byte do jogo.

## 1. Disco e executável

- SLUS-21598, `SLUS_215.98` (ELF MIPS, entrada 0x100134, texto 0x100000–0x27e000, dados até ~0x3e2c2c). CRC PCSX2 `7E582398`. Hashes no `STATUS.md`.
- Dados num pacote `FS.BIN` indexado por `FS.DIR`; IRX de som vêm de dentro dele (carregados pelo EE por buffer, `[loadfile] buffer at ...`). `DMY1G.001` é enchimento.
- FMV `.PSS` (libmpeg 3000 / IPU); áudio Sony Standard Kit + EzMIDI (libsdr 3000).

## 2. Recompilação

- 2026-12-11: `port.sh` sem opções extras: análise estática já cobriu tudo até a intro do New Game (0 misses na 1ª rodada). Nenhuma semente em `config/` ainda. Rodadas mais longas/roteiros que entrem em mapa e batalha devem revelar código alcançado só por ponteiro.

## 3. Runtime

(syscalls, bibliotecas do IOP, GS, VU, SPU2, IPU)

- **Efeitos sonoros param depois de um tempo (relato do usuário na v0.1.4, menu da DATS):** log com `[iop-tty] sesq2 error Port 1 SeSetNo 0 SeSeqNo 1` / `err : 903d`. Cadeia (achada com dumps da RAM do IOP, `capstone` e `PS2_IOP_PROBE`): o `ezmidi_driver` (0xB4E00) chama `modsesq2` #11 (0x7914C, tocar SE) → devolve 0x8109903D quando não acha faixa livre entre 32 (máscara em ctx+0x14, busca em 0x78E28). A faixa só é liberada (0x7884C) quando a sequência acabou **e** nenhuma nota dela está ativa (0x77FA0 consulta a tabela de donos por voz que o `modhsyn`, 0x81000, reconstrói a cada tick em 0x86750 a partir das listas de notas ativas). O `modhsyn` só tira a nota da lista ao ver o ENDX da voz — que o nosso SPU2 nunca ligava para amostra sem loop (ver §4). Reproduzido sem janela: a partir de `analysis/hq/hq.state`, 27 SEs funcionam e todos os seguintes falham; depois da correção, 300 trocas de opção sem erro. 4:3 idêntico.

## 4. Mudanças no toolkit (ps2recomp)

Cada entrada: arquivo, o que mudou, por quê, se é genérico (candidato a upstream).

Base: `36006f7`. Patch: `patches/ps2recomp-dwds.patch` (2026-12-11, suporte a Windows). Tudo genérico → candidato a upstream (perguntar ao usuário).

| Arquivo | Mudança | Por quê |
|---|---|---|
| `CMakeLists.txt` | `CMAKE_SOURCE_DIR`/`CMAKE_BINARY_DIR` → `CMAKE_CURRENT_*` | usar o toolkit por `add_subdirectory` |
| `CMakeLists.txt` | no `WIN32`, liga `libwgpu_native.a` com d3dcompiler, ws2_32, userenv, bcrypt, ntdll, opengl32, propsys, runtimeobject, dxgi, d3d12, synchronization… | release `windows-x86_64-gnu` do wgpu-native |
| `runtime/src/gs/gpu/gpu.cpp` | backend Vulkan por padrão no Windows; `PS2_GPU_BACKEND=vulkan\|dx12\|metal\|primary` | mesma API no Linux e no Windows (regra 3) |
| `runtime/src/gs/gpu/gpu.cpp/.hpp`, `include/ps2/system.hpp`, `host/window.cpp` | alvo de superfície `Windows` (HINSTANCE + HWND → `WGPUSurfaceSourceWindowsHWND`) | só havia X11, Wayland, Metal e canvas |
| `runtime/src/gs/queue.cpp` | `WaitOnAddress`/`WakeByAddressAll` no `_WIN32` | equivalente do futex; o `std::atomic::wait` do libc++ no MinGW faz polling |
| `host/window.cpp` | `GetProcessTimes`/`GetProcessMemoryInfo` no lugar de `getrusage`/`/proc/self/statm`; includes POSIX protegidos | estatísticas do OSD de velocidade |
| `host/window.cpp` | opções por ambiente para um launcher: `PS2_KEYBOARD`, `PS2_KEYMAP` (comando=tecla; "" desliga), `PS2_QUIT_KEYS`, `PS2_QUIT_PAD` (≥2 botões, 1 s), `PS2_WINDOW_SIZE` (reduz para caber), `PS2_WINDOW_TITLE`, `PS2_TITLE_STATS`, `PS2_DISPLAY_RANK=i/n` (ordem esquerda→direita, cima→baixo; mesmo esquema do DW4) / `PS2_DISPLAY`; tabela de teclas no lugar da fixa (mesmos padrões); `[speed]` no stderr a cada 5 s | launcher (Controles/Gráficos) e relatório |
| `runtime/src/gs/gpu/gpu.cpp` | `PS2_SCALE` até 6 (era 3), recortado ao que a placa consegue ligar: o maior buffer tem 8 MB × escala² (5× = 200 MB; o llvmpipe aceita só 128 MB → 4×); avisa no log quando reduz. `PS2_GPU_BACKEND=gl` (OpenGL do wgpu, precisa de GL 4.3 por causa dos compute shaders) | resoluções 1440p/4K e API OpenGL do launcher |
| `runtime/include/ps2/generated.hpp`, `runtime/src/dispatch.cpp` | `set_probe(pc, handler)`: o `probe()` que o `eerecomp --probes` insere chama a função do port (hook de entrada) em vez de imprimir | hooks em `src/hooks/` |
| `runtime/include/ps2/gs_filter.hpp`, `runtime/src/gs/gs.cpp`, `gif.cpp` | `set_gs_prim_filter`: antes de desenhar, o port pode mover os vértices na horizontal (cópia; a fila do GS fica intacta). Recebe caminho, PRIM, Q/Z/X/Y, FRAME, XYOFFSET, TEX0 e a extensão X + número de texturas do pacote do caminho 1 em curso (pré-exame do XGKICK no GIF) | interface 2D e menus em widescreen |
| `runtime/src/gs/gs.cpp`, `gif.cpp`, `gs.hpp` | `gs::g_path` (caminho do GIF em curso); a captura `PS2_CAPTURE` registra caminho e faixa de Q/Z por lote | análise de quais primitivas são 2D |
| `runtime/include/ps2/video.hpp`, `system.cpp`, `gpu.cpp`, `host/window.cpp` | `display_aspect()`: `PS2_ASPECT=W:H` (1 a 4) na apresentação e no tamanho padrão da janela; sem ele, 16:9 com `--widescreen` ou 4:3 | proporções 16:9…32:9 |
| `runtime/src/iop/spu2.cpp` | **ENDX de amostra sem loop:** o bloco final é decodificado um bloco à frente e já para a voz (release, ENVX 0), então o laço de reprodução nunca chegava a ele para ligar o ENDX; agora o ENDX liga ali. Também `(delta * level) >> 15` no decaimento exponencial (arredonda para −∞ como o hardware; a divisão parava o envelope num nível pequeno) | **bug dos SEs (relato do usuário, 2026-12-12)** — ver §3 |
| `runtime/src/gs/gpu/gpu.cpp` | `PS2_VSYNC=1` força `Fifo` (o padrão prefere Immediate/Mailbox e o áudio dita o ritmo) | opção de vsync |
| `runtime/src/gs/gif.cpp`, `runtime/src/iop/libs.cpp` | `#include <cstdlib>` | `std::getenv`/`strtol` sem include (libstdc++ traz por tabela, libc++ não) |

Por que llvm-mingw e não o gcc do MinGW: o C++ gerado usa `[[clang::musttail]]` (≈2400 vezes), `__builtin_convertvector` e `__builtin_elementwise_*`. Clang do sistema com o libstdc++ do gcc-mingw deu conflito de seções no link; o llvm-mingw (clang + libc++) funcionou de primeira, `musttail` e `setjmp/longjmp` incluídos.

## 4-F5. Estado de depuração pela janela (2026-12-12)

- `host/window.cpp` (patch): **F5** chama `ps2::request_state_operation` (a mesma fila do
  salvamento rápido da versão web) e grava `$PS2_STATE_DIR/state-<data>-<hora>.state` (o `run.sh`
  aponta para `save_data/states/`); o log recebe `[state] F5: gravado <arquivo>`. Compila no Linux e
  no Windows; **não testado com janela**.

## 4a. Pacote de Linux (2026-12-12)

- A máquina de build (Ubuntu 26.04) tem glibc 2.43: o `dwds_recomp` dela pedia `GLIBC_2.43` (sinhf, acosf, atan2f…) e `2.39` (pidfd). O pacote usa o **zig 0.17.1** como compilador (`cmake/toolchain-zig-linux.cmake`, alvo `x86_64-linux-gnu.2.35`): clang com `musttail` e libc++ estática; o `libwgpu_native.a` de Linux liga sem problema. Resultado: `GLIBC_2.35` no máximo; quadros do boot idênticos ao build de clang do sistema.
- SDL2: roda `pysdl2-dll` 2.32.10 (manylinux_2_28) em `game/lib/`, rpath `$ORIGIN/lib` (`DWDS_SDL2_LIBRARY` no CMake). Cabeçalhos: os do sistema (mesma 2.32.10) com o `_real_SDL_config.h` multiarch copiado para `SDL_config.h`, e os do X11 (o zig não procura em `/usr/include/x86_64-linux-gnu`).
- Launcher: Python 3.12 da python-build-standalone + PySide6 6.12.1 oficial, como no Windows. Com o Python 3.12 o `backend` era destruído antes do motor de QML ao sair (erros "Cannot read property … of null"); agora fica numa global até o fim do processo.

## 4b. Widescreen (pesquisa, 2026-12-11)

- O jogo **ignora** a configuração de TV do PS2: com `--widescreen` (OSD config 16:9) os frames 300–3600 são idênticos aos de 4:3. Não há texto "wide/16:9" no ELF.
- Não há constante 4/3, 640/448 ou 16/9 em dados nem como `lui` no código.
- **Câmera (achada por análise estática, `scripts/disasm.py`):** struct de câmera com `+0 scrz, +4 ax, +8 ay, +0xC cx, +0x10 cy, +0x14 zmin, +0x18 zmax, +0x1C nearz, +0x20 farz`, `+0x24` ângulo, `+0x28` = 1,1636 (0x368C94), planos do frustum em `+0x70`/`+0x80`. Rotinas: `0x1E2530`/`0x1E24DC`/`0x1E25F8` (setters), `0x1E2584` (scrz → ângulo via `0x1E15CC`), `0x1E26A4` (planos), `0x1E2760` (teste de esfera contra o frustum), `0x1E297C` → `0x1C9420`.
- **`0x1C9420` = `sceVu0ViewScreenMatrix(m, scrz, ax=$f13, ay, cx, cy, zmin, zmax, nearz, farz)`** (só um chamador, `0x1E29B0`); câmera padrão: scrz 512, ax 1, ay 0,47, cx = cy = 2048 (0x368CAC…0x368CC4). Multiplica por `sceVu0MulMatrix` (`0x1C96F4`).
- **Frustum:** `0x368C9C` = −426,67 (−320 × 4/3), meia-largura do plano lateral; −320 (`0x368CA0`) é o vertical. Usada só em `0x1E26CC`.
- **Interface 2D (capturas `PS2_CAPTURE`, com caminho, Q e Z por lote):** caixas/retratos/menus vêm pelo VU1 como faixas STQ numa camada plana (w = 1/Q ≈ 32000, Z ≈ 0x7C00) **projetada pela mesma matriz** → com o ax estreitado já ficam 4:3 no meio. Texto: sprites UV pelo VU1, Q = 1, Z = FFFFFD, em pixels; a origem de cada linha já vem projetada, só o avanço das letras é de 4:3. Vídeo: faixas de sprite de 16 linhas pelo caminho 2 com Z = FFFF00. Pós-processamento (blur/brilho): caminho 2, sprites de tela cheia com Z = 0, buffer `fbp150`; limpeza e cópia de tela pelo caminho 3. O scissor do jogo vai até 639, mas a imagem visível tem 512 (FBW 8): o meio é 256.
- **Menus de tela cheia (2026-12-11, escolha do usuário: "fundo de ponta a ponta"):** tela de carregar, menu do △ e o aviso "Battle Drive" vêm na camada 2D projetada e ficavam numa coluna 4:3 com o mundo 3D dos lados. Regras: (a) peça que encosta na borda da coluna e é fundo (≥ 90% da largura) ou barra (≤ 64 px de altura) → só os vértices da borda vão até a borda da tela; (b) textura "de tela cheia": algum pacote do VU1 (XGKICK) **de uma textura só** cobriu a coluna inteira nos últimos 30 quadros → toda peça com essa textura é esticada ×f em torno do meio. A grade do "Battle Drive" é desenhada em vários pacotes, cada um com um pedaço (medido com `DWDS_WS_DEBUG`-temporário); sem (b) ela desalinhava. Diálogos e HUD vêm num pacote só com várias texturas (caixa, retrato, fundo) — por isso o "uma textura só". Textos de menu e dos painéis de comando da batalha são faixas (prim 0x154, Q = 1, uma letra por XGKICK) **já projetadas pelo jogo** (em 16:9 saem 0,75x mais estreitas sozinhas: 12,4 → 9,3 px no menu do △, 7,9 → 5,9 px na batalha) — não são espremidas; espremê-las embolava as letras da batalha (relato do usuário, 2026-12-12). Só os sprites de texto do diálogo (Z = FFFFFD) vêm em pixels de 4:3. Barras: além de baixas (≤ 64 px), precisam ter ≥ 25% da largura — o rótulo "LOAD" do menu do △ (65 × 20 px, começa em x = −9 no original) era esticado (relato do usuário). Os quadros de `--press/--axis/--save-state` contam a partir do estado carregado.
- **Caixa de diálogo de ponta a ponta (pedido do usuário, 2026-12-12):** cada peça do diálogo vem num XGKICK próprio; o corpo da caixa (faixas na faixa y 286..446 cobrindo ≥ 80% da coluna) marca "há diálogo" no quadro; então peças largas e baixas (linha do nome em 3 partes, logo "MESSAGE", botão X) e as pontas da caixa (colunas estreitas inteiras nos 15% da ponta) têm os vértices à esquerda do meio levados à borda esquerda e os da direita à direita; o retrato (alto, mais para dentro) fica. Sem o corpo da caixa nada muda (a tela de carregar tem slots largos na mesma faixa).
- **Salas da DATS (relato do usuário):** os cenários 3D das cenas na DATS só têm geometria para o enquadramento 4:3; com o campo de visão largo a câmera vê além das paredes → preto dos lados (na câmera de evento do diálogo coincide com a coluna 4:3). Escolha do usuário: zoom só nessas salas. **Área atual em `0x36C120`** (0 Walter Island, 1 DATS Headquarters, 2 Sneyato Forest; achada comparando dumps de RAM em 3 áreas, 2 momentos cada, + conversa na DATS + batalha na ilha; "DATS Headquarters" fica em 0x36C554). **Câmeras** (structs passados em `$a0` à 0x1C9420): `0x5E3B50` = padrão (scrz 512, ax 1, ay 0,47) = camada 2D; `0x5E2950` = sala da DATS; `0x5E3550` = painel do "DATS Menu"; outras (0x304AB0, 0x5E2C50…0x5E3850, 0x994910, 0x997810, 0xD2DD90 na ilha) sem papel identificado. Na área 1, a câmera 0x5E2950 recebe `ay × f` (zoom; mesmo campo horizontal do 4:3) e o frustum volta a −426,67; as outras seguem estreitadas. Estados: `analysis/hq/hq.state` (frame 3100, "DATS Menu"), `analysis/hqtalk/talk.state` (frame 3500, conversa com o Sampson).
- **Relato v0.1.5 (2026-12-12):** a primeira chegada à DATS (logo depois do Creepymon) ainda saiu em 4:3 — hipótese: nesse evento de história a área (0x36C120) ainda não vale 1. Sem save para reproduzir; o hook agora registra no log `[dwds] área … câmera … zoom … | 302040 33CE50 301E7C 3C3B1C` quando a área muda ou aparece câmera nova, para ajustar a detecção com o próximo log.
- **Nuvens "quadriculadas" em 4K (relato):** a retícula de pontos é da arte do jogo — já aparece em 1× e numa captura do console (RPGFan s007); a resolução alta só deixa mais nítida. Não é defeito do renderizador.
- **Widescreen (`src/hooks/widescreen.cpp`, `config/probes.txt`):** `PS2_ASPECT=W:H` estica a apresentação; hook em `0x1C9420` divide `ax` por f = (W/H)/(4/3) e troca −426,67 por −426,67·f; filtro de primitiva do GS espreme texto (em torno do começo de cada linha) e vídeo (em torno de 256) por 1/f. `DWDS_WS_3D=0` / `DWDS_WS_2D=0` desligam cada parte. 4:3: frames idênticos ao original (boot 300–3600 e estado da ilha). Verificado sem janela: ilha em 16:9/21:9/32:9, diálogo da introdução em 16:9/21:9, logos/vídeo/título em 16:9; `.exe` no Wine = Linux.

## 5. Hooks do jogo (`src/hooks/`)

| Endereço | Função (nome nosso) | Hook | Motivo |
|---|---|---|---|
