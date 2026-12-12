#!/usr/bin/env bash
# Gera o C++ do jogo em src/recompiled/ a partir do SLUS_215.98.
#
#   scripts/regen.sh             # traduz com as sementes de config/entries.txt e os VU1 já coletados
#   scripts/regen.sh --explore   # roda antes o port.sh do toolkit (rodadas sem janela que acham
#                                # código alcançado por ponteiro e coletam programas VU1) e guarda
#                                # os endereços novos em config/entries.txt
#
# A ISO vem de DWDS_ISO ou game_data/dwds.iso. Nada do jogo é versionado: só endereços.
# config/probes.txt: endereços onde o código gerado chama os hooks de src/hooks/ (set_probe).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
ISO="${DWDS_ISO:-$ROOT/game_data/dwds.iso}"
GAME="$ROOT/games/dwds"
TOOLS="$ROOT/ps2recomp/build/tools"
ELF="$GAME/disc/SLUS_215.98"

[ -f "$ISO" ] || { echo "regen: falta a ISO ($ISO); defina DWDS_ISO" >&2; exit 1; }
[ -x "$TOOLS/eerecomp" ] || { echo "regen: rode scripts/setup.sh antes" >&2; exit 1; }
mkdir -p "$GAME/disc" "$GAME/vu1" src/recompiled
touch config/entries.txt "$GAME/entries.txt"

# As sementes versionadas entram na lista que o port.sh usa.
sort -u config/entries.txt "$GAME/entries.txt" | sed '/^$/d' > "$GAME/entries.tmp" && mv "$GAME/entries.tmp" "$GAME/entries.txt"

if [ "${1:-}" = "--explore" ]; then
    shift
    ps2recomp/scripts/port.sh dwds "$ISO" --native-only "$@"
    sort -u "$GAME/entries.txt" | sed '/^$/d' > config/entries.txt
    echo "== config/entries.txt: $(wc -l < config/entries.txt) sementes"
    # o port.sh traduz sem os probes dos hooks: traduz de novo abaixo
fi

if [ ! -f "$ELF" ]; then
    python3 -I ps2recomp/scripts/disc.py extract "$ISO" "$GAME/disc" SYSTEM.CNF SLUS_215.98 > /dev/null
fi
echo "== EE -> C++"
probes=()
[ -s config/probes.txt ] && probes=(--probes config/probes.txt)
"$TOOLS/eerecomp" "$ELF" --entries "$GAME/entries.txt" "${probes[@]}" --out src/recompiled | tail -1
echo "== VU1"
if compgen -G "$GAME/vu1/*.bin" > /dev/null; then
    "$TOOLS/vurecomp" "$GAME/vu1" src/recompiled | tail -1
else
    echo "nenhum programa VU1 coletado (rode com --explore); o runtime interpreta"
fi
