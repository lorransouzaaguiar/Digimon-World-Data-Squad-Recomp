#!/usr/bin/env bash
# Prepara o ambiente: submódulo do toolkit, patch do projeto, ferramentas do toolkit
# (eerecomp, vurecomp, wgpu-native para Linux) e os links que o port.sh do toolkit usa.
#
#   scripts/setup.sh
#
# Precisa de git, cmake, ninja, clang (C++20), python3, curl, unzip, SDL2 e Vulkan (dev).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

git submodule update --init ps2recomp
if git -C ps2recomp apply --reverse --check "$ROOT/patches/ps2recomp-dwds.patch" 2>/dev/null; then
    echo "== patch do projeto já aplicado"
else
    echo "== aplicando patches/ps2recomp-dwds.patch"
    git -C ps2recomp apply "$ROOT/patches/ps2recomp-dwds.patch"
fi

ps2recomp/scripts/setup.sh --native-only

# O port.sh do toolkit grava em ps2recomp/games/<nome> e ps2recomp/generated/<nome>: apontamos
# para as pastas do projeto (ambas ignoradas pelo git).
mkdir -p games/dwds src/recompiled ps2recomp/games ps2recomp/generated
[ -L ps2recomp/games/dwds ] || ln -s ../../games/dwds ps2recomp/games/dwds
[ -L ps2recomp/generated/dwds ] || ln -s ../../src/recompiled ps2recomp/generated/dwds
echo "== pronto. Próximo: scripts/regen.sh --explore (com a ISO em game_data/dwds.iso)"
