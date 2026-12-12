#!/usr/bin/env bash
# Monta o pacote de Windows (x86-64) a partir do Linux.
#
#   scripts/package_win.sh vX.Y.Z
#
# Gera em dist/:
#   DigimonDataSquad-Recomp-<versão>-windows-x86_64.zip        o pacote
#   DigimonDataSquad-Recomp-<versão>-windows-x86_64.debug.exe  o jogo COM símbolos (não publicar)
# e acrescenta a linha do .zip em dist/SHA256SUMS-<versão>.txt (rode DEPOIS do
# scripts/package_release.sh, que recria esse arquivo).
#
# Conteúdo do .zip:
#   DigimonDataSquad-Recomp.exe   entrada: abre o launcher (packaging/windows/launcher_stub.c)
#   launcher/                     dwds_launcher.py, ps2iso.py, ps2mc.py, updater.py, qml/, VERSION, ícone
#   python/                       Python embutível oficial + PySide6 (só o que o launcher usa)
#   game/dwds_recomp.exe          o jogo (sem símbolos; SDL2 e libc++ estáticos)
#   README.txt  LICENSE.txt  licenses/
# Nada é instalado na máquina do jogador. Python e PySide6 são os arquivos
# oficiais, com versão e SHA-256 fixos, baixados para tools/.
#
# Falha de propósito se achar arquivo do jogo, caminho da máquina de build no
# executável ou uma DLL fora da lista do sistema.
set -euo pipefail

VERSION="${1:?uso: scripts/package_win.sh vX.Y.Z}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
URL="${DWDS_URL:-https://github.com/lorransouzaaguiar/Digimon-World-Data-Squad-Recomp}"
BUILD="$ROOT/build-win-release"
DIST="$ROOT/dist"
NAME="DigimonDataSquad-Recomp-$VERSION-windows-x86_64"
PKG="$DIST/$NAME"
DL="$ROOT/tools/win-deps/launcher-dl"

PY_VERSION=3.12.10
PY_ZIP="python-$PY_VERSION-embed-amd64.zip"
PY_SHA256=4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3

die() { echo "package_win: ERRO: $*" >&2; exit 1; }
check_sha() { echo "$1  $2" | sha256sum -c --quiet - || die "SHA-256 não confere: $2"; }

scripts/dist_prune.sh "$VERSION"      # regra do projeto: dist/ só guarda a versão que está sendo criada

# ── 0. Python de Windows ─────────────────────────────────────────────────────
mkdir -p "$DL"
[ -f "$DL/$PY_ZIP" ] || curl -fsSL -o "$DL/$PY_ZIP" "https://www.python.org/ftp/python/$PY_VERSION/$PY_ZIP"
check_sha "$PY_SHA256" "$DL/$PY_ZIP"

# ── 1. Jogo ──────────────────────────────────────────────────────────────────
# Build de release: sem caminhos da máquina de build no executável.
WIN_BUILD_DIR="$BUILD" DWDS_CMAKE_ARGS="-DCMAKE_CXX_FLAGS=-ffile-prefix-map=$ROOT=. -DCMAKE_C_FLAGS=-ffile-prefix-map=$ROOT=." \
    scripts/build_win.sh > "$ROOT/build-win-release.out" 2>&1 ||
    { tail -20 "$ROOT/build-win-release.out" >&2; die "o build falhou (build-win-release.out)"; }
rm -f "$ROOT/build-win-release.out"
LLVM_MINGW="$(ls -d "$ROOT"/tools/win-deps/llvm-mingw-*/ | sort -V | tail -1)"
SDL2_ROOT="$(ls -d "$ROOT"/tools/win-deps/SDL2-*/ | sort -V | tail -1)"
T="$LLVM_MINGW/bin"

rm -rf "$PKG" "$PKG.zip"
mkdir -p "$PKG/game" "$PKG/licenses" "$PKG/launcher/qml" "$PKG/python/Lib/site-packages"
cp "$BUILD/dwds_recomp.exe" "$DIST/$NAME.debug.exe"
"$T/llvm-strip" -o "$PKG/game/dwds_recomp.exe" "$BUILD/dwds_recomp.exe"

# ── 2. Launcher ──────────────────────────────────────────────────────────────
cp launcher/dwds_launcher.py launcher/ps2iso.py launcher/ps2mc.py launcher/updater.py packaging/dwds-recomp.png \
   "$PKG/launcher/"
cp launcher/qml/*.qml "$PKG/launcher/qml/"
echo "$VERSION" > "$PKG/launcher/VERSION"

python3 -m zipfile -e "$DL/$PY_ZIP" "$PKG/python"
python3 -I scripts/fetch_pyside.py windows "$PKG/python/Lib/site-packages" > /dev/null
# O Python embutível só enxerga o que este arquivo lista.
printf 'python312.zip\r\n.\r\nLib\\site-packages\r\n' > "$PKG/python/python312._pth"

# Do PySide6 fica só o que o launcher usa (QtCore, QtGui, QtQml, QtQuick e
# dependências; controles no estilo Basic).
(
    cd "$PKG/python/Lib/site-packages"
    rm -rf ./*.dist-info
    cd PySide6
    rm -f ./*.exe ./*.lib ./*.pyi opengl32sw.dll
    rm -rf translations resources include lib glue doc metatypes typesystems scripts support \
           plugins/sqldrivers plugins/designer plugins/qmltooling qml/QtTest qml/Qt/labs/assetdownloader
    find . -type d -name 'objects-*' -prune -exec rm -rf {} +
    find . -type f \( -name '*.obj' -o -name '*.pdb' \) -delete
    for m in Concurrent DBus Designer Help LabsStyleKit OpenGLWidgets PrintSupport QmlFeatures \
             QuickControls2 QuickTest QuickWidgets Sql Svg SvgWidgets Test UiTools Widgets Xml; do
        rm -f "Qt$m.pyd"
    done
    rm -f Qt6Designer*.dll Qt6Help.dll Qt6UiTools.dll Qt6Widgets.dll Qt6OpenGLWidgets.dll \
          Qt6PrintSupport.dll Qt6Sql.dll Qt6Test.dll Qt6QuickTest.dll Qt6QuickWidgets.dll \
          Qt6SvgWidgets.dll Qt6Concurrent.dll Qt6DBus.dll Qt6Xml.dll Qt6QmlCompiler.dll \
          Qt6LabsStyleKit*.dll Qt6Lottie*.dll Qt6QuickParticles.dll Qt6QuickTimeline*.dll \
          Qt6QuickVectorImage*.dll
    for st in FluentWinUI3 Imagine Material Universal Fusion; do
        rm -f Qt6QuickControls2$st*.dll
        rm -rf "qml/QtQuick/Controls/$st"
    done
)

# Entrada do pacote, com o ícone do projeto (um .ico pode embutir o PNG de 256).
W="$(mktemp -d)"
python3 - packaging/dwds-recomp.png "$W/app.ico" <<'PY'
import struct, sys
png = open(sys.argv[1], "rb").read()
w, h = struct.unpack(">II", png[16:24])
assert w <= 256 and h <= 256, "o ícone tem de ter até 256x256"
open(sys.argv[2], "wb").write(struct.pack("<HHH", 0, 1, 1) +
    struct.pack("<BBBBHHII", w % 256, h % 256, 0, 0, 1, 32, len(png), 22) + png)
PY
printf '1 ICON "%s"\n' "$W/app.ico" > "$W/app.rc"
"$T/x86_64-w64-mingw32-windres" "$W/app.rc" -O coff -o "$W/app.res"
"$T/x86_64-w64-mingw32-clang" -O2 -municode -mwindows -static -o "$PKG/DigimonDataSquad-Recomp.exe" \
    packaging/windows/launcher_stub.c "$W/app.res"
"$T/llvm-strip" "$PKG/DigimonDataSquad-Recomp.exe"
rm -rf "$W"

# ── 3. Textos e licenças ─────────────────────────────────────────────────────
sed -e "s|@VERSION@|$VERSION|g" -e "s|@URL@|$URL|g" packaging/windows/README.txt | sed 's/$/\r/' > "$PKG/README.txt"
cp LICENSE "$PKG/LICENSE.txt"
cp ps2recomp/LICENSE "$PKG/licenses/ps2-web-recomp-MIT.txt"
cp ps2recomp/runtime/src/ipu/NOTICE "$PKG/licenses/Play-BSD-2-Clause-NOTICE.txt"
cp "$SDL2_ROOT/LICENSE.txt" "$PKG/licenses/SDL2-zlib.txt"
cp "$PKG/python/LICENSE.txt" "$PKG/licenses/Python-PSF.txt"
cp packaging/licenses/wgpu-native-LICENSE.*.txt "$PKG/licenses/"
cat > "$PKG/licenses/llvm-mingw.txt" <<'EOT'
game\dwds_recomp.exe and DigimonDataSquad-Recomp.exe are built with llvm-mingw
(clang, https://github.com/mstorsjo/llvm-mingw) and statically link:
  - LLVM libc++, libc++abi and libunwind, under the Apache License v2.0 with
    LLVM Exceptions, which allows distribution of the compiled program under
    any terms;
  - the MinGW-w64 runtime and winpthreads (https://www.mingw-w64.org/), under
    their permissive licenses (ZPL 2.1 / MIT / BSD-style);
  - SDL 2 (zlib license, see SDL2-zlib.txt);
  - wgpu-native (MIT or Apache-2.0, see wgpu-native-*.txt).
EOT
cat > "$PKG/licenses/Qt-PySide6.txt" <<'EOT'
The launcher uses Qt 6 and PySide6 (Qt for Python), (c) The Qt Company Ltd.,
under the GNU Lesser General Public License v3 (LGPL-3.0). The Qt libraries
are the unmodified official builds from https://pypi.org/project/PySide6-Essentials/
and are shipped as separate files in python\Lib\site-packages\PySide6, so you
may replace them with your own builds. Source code: https://download.qt.io/
License text: https://www.gnu.org/licenses/lgpl-3.0.html
The python\ folder is the unmodified official "embeddable package" of CPython
from https://www.python.org/ (PSF License, see Python-PSF.txt).
EOT

# ── Barreiras ────────────────────────────────────────────────────────────────
# Caminhos curtos: o Windows limita um caminho a 260 caracteres, e a atualização
# extrai o pacote em %APPDATA%\dwds-recomp\update\new\<pasta do pacote>\.
MAXREL=125
LONG="$(cd "$PKG" && find . -type f | awk -v m=$MAXREL '{ if (length($0) - 2 > m) print length($0) - 2, $0 }' | sort -rn | head -3)"
[ -z "$LONG" ] || die "caminho com mais de $MAXREL caracteres dentro do pacote (limite de 260 do Windows): $LONG"

BAD="$(find "$PKG" -type f \( -iname '*.iso' -o -iname 'SLUS_*' -o -iname '*.irx' -o -iname '*.pss' \
        -o -iname '*.ps2' -o -iname 'FS.BIN' -o -iname 'FS.DIR' -o -iname '*.bin' \) | head -5)"
[ -z "$BAD" ] || die "arquivo do jogo ou de save dentro do pacote: $BAD"

for exe in "$PKG/game/dwds_recomp.exe" "$PKG/DigimonDataSquad-Recomp.exe"; do
    LEAK="$(grep -a -c -F -e "$ROOT" -e "$HOME" "$exe" || true)"
    [ "$LEAK" = "0" ] || die "$(basename "$exe") contém caminhos da máquina de build ($LEAK ocorrências)"
done

DLLS="$("$T/llvm-objdump" -p "$PKG/game/dwds_recomp.exe" | sed -n 's/.*DLL Name: //p' | sort -u)"
for d in $DLLS; do
    case "$(echo "$d" | tr 'A-Z' 'a-z')" in
        kernel32.dll|user32.dll|gdi32.dll|shell32.dll|advapi32.dll|imm32.dll|version.dll|winmm.dll|\
        ws2_32.dll|userenv.dll|ole32.dll|oleaut32.dll|opengl32.dll|setupapi.dll|cfgmgr32.dll|combase.dll|\
        rpcrt4.dll|ntdll.dll|bcryptprimitives.dll|psapi.dll|api-ms-win-*.dll) ;;
        *) die "o executável importa $d (DLL que não é do sistema?)" ;;
    esac
done

# zip pelo Python (o programa "zip" não vem em toda distribuição).
(cd "$DIST" && python3 - "$NAME" <<'PY'
import os, sys, zipfile
name = sys.argv[1]
with zipfile.ZipFile(name + ".zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for base, dirs, files in os.walk(name):
        dirs.sort()
        for d in dirs:
            if not os.listdir(os.path.join(base, d)):
                z.write(os.path.join(base, d))
        for f in sorted(files):
            z.write(os.path.join(base, f))
PY
)
# Um arquivo de checksums por versão, dividido com scripts/package_release.sh.
(cd "$DIST" && { grep -v -F "$NAME.zip" "SHA256SUMS-$VERSION.txt" 2>/dev/null || true; } > .sums.tmp &&
    sha256sum "$NAME.zip" >> .sums.tmp && mv .sums.tmp "SHA256SUMS-$VERSION.txt" && cat "SHA256SUMS-$VERSION.txt")
echo "DLLs importadas pelo jogo: $(echo $DLLS)"
echo "pacote: $PKG.zip ($(du -h "$PKG.zip" | cut -f1); extraído: $(du -sh "$PKG" | cut -f1))"
echo "símbolos (não publicar): $DIST/$NAME.debug.exe"
