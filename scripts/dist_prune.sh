#!/usr/bin/env bash
# Apaga de dist/ os pacotes de OUTRAS versões (regra do projeto: ao criar uma
# versão nova, as antigas saem de dist/). Chamado por scripts/package_release.sh
# e scripts/package_win.sh; pode ser rodado à mão.
#
#   scripts/dist_prune.sh vX.Y.Z      # fica só o que é da vX.Y.Z
#
# Só mexe no que estes scripts geram (DigimonDataSquad-Recomp-v* e SHA256SUMS-v*).
# Vai junto o ...windows-x86_64.debug.exe das versões antigas.
set -euo pipefail
VERSION="${1:?uso: scripts/dist_prune.sh vX.Y.Z}"
DIST="$(cd "$(dirname "$0")/.." && pwd)/dist"
[ -d "$DIST" ] || exit 0
for p in "$DIST"/DigimonDataSquad-Recomp-v* "$DIST"/SHA256SUMS-v*; do
    [ -e "$p" ] || continue
    case "$(basename "$p")" in
        "DigimonDataSquad-Recomp-$VERSION-"*|"SHA256SUMS-$VERSION.txt") ;;
        *) echo "dist: removendo $(basename "$p") (outra versão)"; rm -rf "$p" ;;
    esac
done
