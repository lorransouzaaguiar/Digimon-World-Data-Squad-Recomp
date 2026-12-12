#!/usr/bin/env bash
# Abre o LAUNCHER a partir do código (jogo em build/dwds_recomp, sem gerar pacote): nele se
# escolhem proporção, resolução, monitor, tela cheia, teclas etc. e se aperta Jogar.
#
#   ./run.sh                                  # launcher (opções em config/launcher.json, log em logs/)
#   ./run.sh --direct                         # jogo direto, sem launcher: 16:9, 1080p
#   DWDS_ASPECT=21:9 DWDS_RES=1440 ./run.sh --direct   # proporção (4:3 16:9 21:9) e resolução (480..2160)
#   DWDS_MEMCARD=outro.ps2 ./run.sh --direct  # outro memory card
#   ./run.sh --direct --fullscreen            # argumentos extras vão para o runner
#
# Memory card: o mesmo do launcher de Windows (%APPDATA%\dwds-recomp\save_data\dwds.ps2) quando
# o script roda no WSL e esse arquivo existe; senão save_data/dwds.ps2 do projeto (no CachyOS,
# copie para lá o cartão do Windows; DWDS_MEMCARD=<arquivo> usa outro). Não abra o .exe
# e este ao mesmo tempo com o mesmo cartão.
#
# No WSL2 (WSLg) o Vulkan só tem o llvmpipe (software); a placa de vídeo real aparece pelo OpenGL
# do Mesa sobre o D3D12 (GALLIUM_DRIVER=d3d12), então o jogo usa o backend OpenGL do wgpu ali, numa
# thread só (o contexto EGL não pode trocar de thread).
# Teclado: setas, Z = X, X = bolinha, A = quadrado, S = triângulo, Enter = Start, Backspace = Select,
# Q/W = L1/R1, 1/2 = L2/R2, I/J/K/L = analógico. Ctrl+Q fecha; F11 alterna a tela cheia.
# F5 grava um estado de depuração em save_data/states/ (para reproduzir o ponto sem janela com
# build/dwds_recomp ... --load-state <arquivo>); o memory card não é tocado.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

# F5 grava em save_data/states/ nos dois modos (sem isto iria para a pasta de trabalho do jogo).
mkdir -p "$ROOT/save_data/states"
export PS2_STATE_DIR="${PS2_STATE_DIR:-$ROOT/save_data/states}"
if [ "${1:-}" != "--direct" ]; then
    exec "$ROOT/launcher.sh" "$@"
fi
shift

EXE="$ROOT/build/dwds_recomp"
ELF="$ROOT/games/dwds/disc/SLUS_215.98"
ISO="${DWDS_ISO:-$ROOT/game_data/dwds.iso}"
[ -x "$EXE" ] || { echo "run.sh: falta build/dwds_recomp (cmake --build build)" >&2; exit 1; }
[ -f "$ELF" ] || { echo "run.sh: falta $ELF (scripts/regen.sh)" >&2; exit 1; }
[ -f "$ISO" ] || { echo "run.sh: falta a ISO ($ISO; defina DWDS_ISO)" >&2; exit 1; }

card="${DWDS_MEMCARD:-}"
if [ -z "$card" ] && [ -e /dev/dxg ] && command -v cmd.exe >/dev/null 2>&1; then
    appdata="$(cmd.exe /c 'echo %APPDATA%' 2>/dev/null | tr -d '\r')"
    win="$(wslpath "$appdata" 2>/dev/null || true)/dwds-recomp/save_data/dwds.ps2"
    [ -f "$win" ] && card="$win"
fi
if [ -z "$card" ]; then
    mkdir -p "$ROOT/save_data"
    card="$ROOT/save_data/dwds.ps2"
fi

aspect="${DWDS_ASPECT:-16:9}"
res="${DWDS_RES:-1080}"
case "$aspect" in 4:3|16:9|21:9) ;; *) echo "run.sh: DWDS_ASPECT=$aspect (use 4:3, 16:9 ou 21:9)" >&2; exit 1 ;; esac
case "$res" in 480) scale=1 ;; 720) scale=2 ;; 1080) scale=3 ;; 1440) scale=4 ;; 2160) scale=5 ;;
    *) echo "run.sh: DWDS_RES=$res (use 480, 720, 1080, 1440 ou 2160)" >&2; exit 1 ;; esac
h=$(( res < 1080 ? res * 2 : res ))
w=$(python3 -c "a,b='$aspect'.split(':');print(round($h*int(a)/int(b)))")

export PS2_ASPECT="$aspect" PS2_SCALE="$scale" PS2_WINDOW_SIZE="${w}x${h}"
export PS2_WINDOW_TITLE="Digimon World Data Squad - Recomp (dev)" PS2_TITLE_STATS="${PS2_TITLE_STATS:-1}"
export PS2_QUIT_KEYS="${PS2_QUIT_KEYS:-ctrl+q}" PS2_QUIT_PAD="${PS2_QUIT_PAD:-select+start}"
if [ -e /dev/dxg ] && [ -z "${PS2_GPU_BACKEND:-}" ]; then
    export PS2_GPU_BACKEND=gl GALLIUM_DRIVER="${GALLIUM_DRIVER:-d3d12}"
fi
# O OpenGL do wgpu (EGL) só funciona na thread que criou o contexto: com emulação e desenho em
# threads separadas ele aborta com "EGL BadAccess". Com OpenGL, tudo numa thread só.
# O SDL também abriria um contexto OpenGL para a janela e os dois brigam ("BadAccess"): com o
# OpenGL do jogo, o SDL desenha por software.
if [ "${PS2_GPU_BACKEND:-}" = gl ]; then
    export PS2_ONE_THREAD=1 SDL_RENDER_DRIVER="${SDL_RENDER_DRIVER:-software}"
fi
echo "run.sh: cartão $card | $aspect, ${res}p | log em $ROOT/run.log" >&2
exec "$EXE" "$ELF" --disc "$ISO" --window --memcard "$card" "$@" > "$ROOT/run.log" 2>&1
