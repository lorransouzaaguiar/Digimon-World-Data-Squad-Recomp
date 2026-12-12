#!/usr/bin/env bash
# Monta os pacotes de release para Linux em dist/ (sem nenhum arquivo do jogo):
#
#   scripts/package_release.sh vX.Y.Z
#
#   dist/DigimonDataSquad-Recomp-<versão>-x86_64.AppImage      um arquivo só: baixar e abrir
#   dist/DigimonDataSquad-Recomp-<versão>-linux-x86_64.tar.gz  o mesmo conteúdo, para quem não tem FUSE
#   dist/SHA256SUMS-<versão>.txt                               (o scripts/package_win.sh acrescenta o .zip)
#
# Dentro do pacote (mesmo desenho do .zip de Windows):
#   AppRun  DigimonDataSquad-Recomp -> AppRun   dwds-recomp.desktop  dwds-recomp.png
#   launcher/   dwds_launcher.py, ps2iso.py, ps2mc.py, updater.py, qml/, VERSION, ícone
#   python/     CPython portátil (python-build-standalone) + PySide6 oficial (só o que o launcher usa)
#   game/dwds_recomp  game/lib/libSDL2-2.0.so.0   o jogo (libc++ estática) e a SDL2
#   README.txt  LICENSE.txt  licenses/
#
# O build da máquina (Ubuntu 26.04, glibc 2.43) não serve para distribuir: o jogo é compilado
# com o zig (clang + libc++, glibc alvo 2.35) e a SDL2 vem da roda pysdl2-dll (glibc 2.28).
# Ferramentas e bibliotecas são baixadas para tools/ com versão e SHA-256 fixos.
#
# Falha de propósito se achar arquivo do jogo, caminho da máquina de build ou algo que peça
# glibc acima de 2.38.
#   DWDS_URL=<url do projeto>   endereço escrito no README do pacote
#   JOBS=<n>                    paralelismo do build (padrão: nproc)
set -euo pipefail

VERSION="${1:?uso: scripts/package_release.sh vX.Y.Z}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
URL="${DWDS_URL:-https://github.com/lorransouzaaguiar/Digimon-World-Data-Squad-Recomp}"
NAME="DigimonDataSquad-Recomp-$VERSION"
BUILD="$ROOT/build-linux-release"
DIST="$ROOT/dist"
APPDIR="$DIST/$NAME-linux-x86_64"
TOOLS="$ROOT/tools"
DL="$TOOLS/linux-deps"
GLIBC_MAX="2.38"

ZIG_VER=0.17.1
ZIG_SHA=3581863e3cbcfd0fce0efc682ce7e9e93da96668a977791d356a26d2a7e9b17a
GLIBC_TARGET=2.35
SDL_WHEEL=pysdl2_dll-2.32.10-py2.py3-none-manylinux_2_28_x86_64.whl
SDL_URL=https://files.pythonhosted.org/packages/2b/1c/91fb667c3968b420de5dd76e840259b44b876b6fc84c5889151633fcc06e/$SDL_WHEEL
SDL_SHA=1e6139e3ce832d95d8376b77f4c9288bef34d6b131f844f2a5fcc8873ce8e6da
PY_TGZ=cpython-3.12.16+20261123-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz
PY_URL=https://github.com/astral-sh/python-build-standalone/releases/download/20261123/cpython-3.12.16%2B20261123-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz
PY_SHA=c85811d35971d06612585a057db3b71806378df6ea8476275fb16aa5c9fe56a0
# Bibliotecas xcb pequenas que o Qt usa e nem toda distribuição instala (Ubuntu 22.04, glibc antiga).
JAMMY=http://archive.ubuntu.com/ubuntu
XCB_DEBS="
pool/universe/x/xcb-util-cursor/libxcb-cursor0_0.1.1-4ubuntu1_amd64.deb c9b5d1ad4af57397b1bd77e0a92750e34419def134c0282a0836ae9efc07cf64
pool/main/x/xcb-util-wm/libxcb-icccm4_0.4.1-1.1build2_amd64.deb 4dfe14a0ce681b823b740dabb3de84b3ce0958c9a404af61823b11f64047b0ef
pool/main/x/xcb-util-image/libxcb-image0_0.4.0-2_amd64.deb b52babc3b4f2aa5241cac3a7888ce3b37d25a7f18867cae180e8cd11ec945cb9
pool/main/x/xcb-util-keysyms/libxcb-keysyms1_0.4.0-1build3_amd64.deb 1d62f96a793cc1aa0df860de3f7d83edea2fa461d97e2b3d4d7f7e7a10e55f42
pool/main/x/xcb-util-renderutil/libxcb-render-util0_0.3.9-1build3_amd64.deb f87659a2369430ed2acb1cdae54a06fa9d60727a6545594e213173ddb4377727
pool/main/x/xcb-util/libxcb-util1_0.4.0-1build2_amd64.deb 237d51a378b93c1669ff193084ebeb6422fe1e2ea96c2e9a0099eac40992a345
pool/main/libx/libxkbcommon/libxkbcommon-x11-0_1.4.0-1_amd64.deb e29c40fab6e0f055218aee4c7e60cd61ea82283229d7ac7ac02e226e92a5b0d5
pool/main/libx/libxkbcommon/libxkbcommon0_1.4.0-1_amd64.deb a0470edb237d52b71ad41f755c043164abed01423585ed5ea19525b3baaf84f7
"
TOOL="$TOOLS/appimagetool-x86_64.AppImage"

die() { echo "package_release: ERRO: $*" >&2; exit 1; }
fetch() {   # fetch <url> <arquivo> <sha256>
    [ -f "$2" ] && echo "$3  $2" | sha256sum -c --quiet - 2>/dev/null && return 0
    curl -fsSL -o "$2" "$1" || die "download falhou: $1"
    echo "$3  $2" | sha256sum -c --quiet - || die "SHA-256 não confere: $2"
}

[ -f src/recompiled/table.cpp ] || die "sem código gerado; rode antes: scripts/regen.sh"
[ -f /usr/include/SDL2/SDL_version.h ] && grep -q "SDL_MINOR_VERSION *32" /usr/include/SDL2/SDL_version.h ||
    die "faltam os cabeçalhos da SDL 2.32 (libsdl2-dev)"
[ -f /usr/include/X11/Xlib.h ] || die "faltam os cabeçalhos do X11 (libx11-dev)"
scripts/dist_prune.sh "$VERSION"      # regra do projeto: dist/ só guarda a versão que está sendo criada
mkdir -p "$DL" "$DIST"

# ── 0. Ferramentas ───────────────────────────────────────────────────────────
ZIG="$TOOLS/zig-x86_64-linux-$ZIG_VER/zig"
if [ ! -x "$ZIG" ]; then
    fetch "https://ziglang.org/download/$ZIG_VER/zig-x86_64-linux-$ZIG_VER.tar.xz" "$DL/zig.tar.xz" "$ZIG_SHA"
    tar -xf "$DL/zig.tar.xz" -C "$TOOLS"
fi
W="$TOOLS/zigcc"; mkdir -p "$W"
printf '#!/bin/sh\nexec "%s" cc -target x86_64-linux-gnu.%s "$@"\n' "$ZIG" "$GLIBC_TARGET" > "$W/zig-cc"
printf '#!/bin/sh\nexec "%s" c++ -target x86_64-linux-gnu.%s "$@"\n' "$ZIG" "$GLIBC_TARGET" > "$W/zig-c++"
printf '#!/bin/sh\nexec "%s" ar "$@"\n' "$ZIG" > "$W/zig-ar"
printf '#!/bin/sh\nexec "%s" ranlib "$@"\n' "$ZIG" > "$W/zig-ranlib"
chmod +x "$W"/zig-*

# SDL2 da roda pysdl2-dll; cabeçalhos do sistema (mesma versão 2.32) com o SDL_config real.
SDL="$TOOLS/sdl2-linux"
fetch "$SDL_URL" "$DL/$SDL_WHEEL" "$SDL_SHA"
rm -rf "$SDL"; mkdir -p "$SDL/include"
python3 -I -c 'import sys, zipfile; open(sys.argv[2], "wb").write(zipfile.ZipFile(sys.argv[1]).read("sdl2dll/dll/libSDL2-2.0.so"))' \
    "$DL/$SDL_WHEEL" "$SDL/libSDL2-2.0.so.0"
cp -r /usr/include/SDL2 /usr/include/X11 "$SDL/include/"
# No Debian/Ubuntu o SDL_config.h do sistema só redireciona para o da arquitetura; no Arch ele já é o real.
REAL_CFG=/usr/include/x86_64-linux-gnu/SDL2/_real_SDL_config.h
if [ -f "$REAL_CFG" ]; then cp "$REAL_CFG" "$SDL/include/SDL2/SDL_config.h"; fi

fetch "$PY_URL" "$DL/$PY_TGZ" "$PY_SHA"
if [ ! -x "$TOOL" ]; then
    curl -fsSL -o "$TOOL" https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
    chmod +x "$TOOL"
fi

# ── 1. Jogo ──────────────────────────────────────────────────────────────────
PREFIX_MAP="-ffile-prefix-map=$ROOT=. -ffile-prefix-map=$TOOLS=tools"
cmake -S . -B "$BUILD" -G Ninja -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_TOOLCHAIN_FILE="$ROOT/cmake/toolchain-zig-linux.cmake" -DZIG_WRAPPERS="$W" \
      -DDWDS_SDL2_LIBRARY="$SDL/libSDL2-2.0.so.0" "-DDWDS_SDL2_INCLUDE_DIR=$SDL/include/SDL2;$SDL/include" \
      "-DCMAKE_C_FLAGS=$PREFIX_MAP" "-DCMAKE_CXX_FLAGS=$PREFIX_MAP" > /dev/null
cmake --build "$BUILD" --target dwds_recomp -j"${JOBS:-$(nproc)}" > "$ROOT/build-linux-release.out" 2>&1 ||
    { tail -20 "$ROOT/build-linux-release.out" >&2; die "o build falhou (build-linux-release.out)"; }
rm -f "$ROOT/build-linux-release.out"

rm -rf "$APPDIR"
mkdir -p "$APPDIR/game/lib" "$APPDIR/launcher/qml" "$APPDIR/licenses" "$APPDIR/python"
strip -o "$APPDIR/game/dwds_recomp" "$BUILD/dwds_recomp"
cp "$SDL/libSDL2-2.0.so.0" "$APPDIR/game/lib/"

# ── 2. Launcher: Python portátil + PySide6 ───────────────────────────────────
tar -xzf "$DL/$PY_TGZ" -C "$APPDIR/python" --strip-components=1
PYV="$(ls -d "$APPDIR"/python/lib/python3.* | head -1)"
SITE="$PYV/site-packages"
python3 -I scripts/fetch_pyside.py linux "$SITE" > /dev/null
# Do Python sai o que o launcher não usa.
rm -rf "$APPDIR"/python/include "$APPDIR"/python/share "$PYV"/{test,idlelib,tkinter,turtledemo,ensurepip,lib2to3} \
       "$PYV"/lib-dynload/_tkinter* "$APPDIR"/python/lib/{libtcl,libtk,tcl,tk,itcl,thread}* "$SITE"/pip*
find "$APPDIR/python" -name __pycache__ -prune -exec rm -rf {} +
# Do PySide6 fica só o que o launcher usa (QtCore, QtGui, QtQml, QtQuick e dependências;
# controles no estilo Basic), como no pacote de Windows.
(
    cd "$SITE"
    rm -rf ./*.dist-info
    cd PySide6
    rm -f ./*.pyi assistant designer linguist lrelease lupdate qmlformat qmllint qmlls qmlcachegen qmltyperegistrar \
          balsam balsamui svgtoqml uic rcc
    rm -rf include glue doc typesystems scripts support Qt/translations Qt/resources/qtwebengine* Qt/metatypes \
           Qt/plugins/{sqldrivers,designer,qmltooling,assetimporters} Qt/qml/QtTest Qt/qml/Qt/labs/assetdownloader
    for m in Concurrent DBus Designer Help LabsStyleKit OpenGLWidgets PrintSupport QmlFeatures QuickControls2 \
             QuickTest QuickWidgets Sql Svg SvgWidgets Test UiTools Widgets Xml; do
        rm -f "Qt$m".*.so "Qt$m.abi3.so"
    done
    rm -f Qt/lib/libQt6{Designer,DesignerComponents,Help,UiTools,Widgets,OpenGLWidgets,PrintSupport,Sql,Test,QuickTest,QuickWidgets,SvgWidgets,Concurrent,Xml,QmlCompiler,QuickParticles,WaylandCompositor,WaylandEglCompositorHwIntegration,WlShellIntegration}.so.6 \
          Qt/lib/libQt6LabsStyleKit*.so.6 Qt/lib/libQt6Lottie*.so.6 Qt/lib/libQt6QuickTimeline*.so.6 \
          Qt/lib/libQt6QuickVectorImage*.so.6
    for st in FluentWinUI3 Imagine Material Universal Fusion; do
        rm -f Qt/lib/libQt6QuickControls2$st*.so.6
        rm -rf "Qt/qml/QtQuick/Controls/$st"
    done
)
echo "$XCB_DEBS" | while read -r path sha; do
    [ -n "$path" ] || continue
    deb="$DL/$(basename "$path")"
    fetch "$JAMMY/$path" "$deb" "$sha"
    X="$(mktemp -d)"
    # .deb = arquivo "ar" com um data.tar.*; sem dpkg-deb (Arch), o bsdtar abre os dois.
    if command -v dpkg-deb >/dev/null; then dpkg-deb -x "$deb" "$X"
    else bsdtar -xOf "$deb" 'data.tar.*' | bsdtar -xf - -C "$X"; fi
    cp -L "$X"/usr/lib/x86_64-linux-gnu/*.so.[0-9] "$SITE/PySide6/Qt/lib/"
    rm -rf "$X"
done

cp launcher/dwds_launcher.py launcher/ps2iso.py launcher/ps2mc.py launcher/updater.py packaging/dwds-recomp.png \
   "$APPDIR/launcher/"
cp launcher/qml/*.qml "$APPDIR/launcher/qml/"
echo "$VERSION" > "$APPDIR/launcher/VERSION"

# ── 3. AppDir, textos e licenças ─────────────────────────────────────────────
cp packaging/linux/AppRun "$APPDIR/AppRun"; chmod +x "$APPDIR/AppRun"
cp packaging/linux/dwds-recomp.desktop packaging/dwds-recomp.png "$APPDIR/"
ln -s dwds-recomp.png "$APPDIR/.DirIcon"
ln -s AppRun "$APPDIR/DigimonDataSquad-Recomp"
GLIBC="$(find "$APPDIR" -type f \( -name '*.so*' -o -perm -u+x \) -exec objdump -T {} + 2>/dev/null |
         grep -o 'GLIBC_[0-9.]*' | sort -uV | tail -1 || true)"
GLIBC="${GLIBC#GLIBC_}"
sed -e "s|@VERSION@|$VERSION|g" -e "s|@URL@|$URL|g" -e "s|@GLIBC@|$GLIBC|g" packaging/linux/README.txt > "$APPDIR/README.txt"
cp LICENSE "$APPDIR/LICENSE.txt"
cp ps2recomp/LICENSE "$APPDIR/licenses/ps2-web-recomp-MIT.txt"
cp ps2recomp/runtime/src/ipu/NOTICE "$APPDIR/licenses/Play-BSD-2-Clause-NOTICE.txt"
cp "$APPDIR/python/lib/python3"*/LICENSE.txt "$APPDIR/licenses/Python-PSF.txt" 2>/dev/null ||
    cp "$PYV/LICENSE.txt" "$APPDIR/licenses/Python-PSF.txt"
cp packaging/licenses/wgpu-native-LICENSE.*.txt "$APPDIR/licenses/"
cat > "$APPDIR/licenses/third-party.txt" <<'EOT'
game/dwds_recomp is built with zig (clang, https://ziglang.org/) and statically links
LLVM libc++, libc++abi and libunwind (Apache License v2.0 with LLVM Exceptions) and
wgpu-native (MIT or Apache-2.0, see wgpu-native-*.txt).

game/lib/libSDL2-2.0.so.0 is SDL 2 (zlib license, https://www.libsdl.org/), the
unmodified build from https://pypi.org/project/pysdl2-dll/.

The launcher uses Qt 6 and PySide6 (Qt for Python), (c) The Qt Company Ltd., under the
GNU Lesser General Public License v3 (LGPL-3.0). The Qt libraries are the unmodified
official builds from https://pypi.org/project/PySide6-Essentials/ and are shipped as
separate files in python/lib/python3.12/site-packages/PySide6, so you may replace them.
Source code: https://download.qt.io/  License: https://www.gnu.org/licenses/lgpl-3.0.html
The xcb-util and libxkbcommon libraries next to Qt (MIT/X11 licenses) are the unmodified
Ubuntu 22.04 builds.

python/ is CPython from https://github.com/astral-sh/python-build-standalone
(PSF License, see Python-PSF.txt).
EOT

# ── Barreiras ────────────────────────────────────────────────────────────────
ver_gt() { [ "$(printf '%s\n%s\n' "$1" "$2" | sort -V | tail -1)" != "$2" ]; }
if ver_gt "$GLIBC" "$GLIBC_MAX"; then
    echo "package_release: ERRO: algo no pacote pede glibc $GLIBC (limite $GLIBC_MAX):" >&2
    find "$APPDIR" -type f \( -name '*.so*' -o -perm -u+x \) | while read -r f; do
        v="$(objdump -T "$f" 2>/dev/null | grep -o 'GLIBC_[0-9.]*' | sort -uV | tail -1 || true)"
        [ -n "$v" ] && ver_gt "${v#GLIBC_}" "$GLIBC_MAX" && echo "  ${v#GLIBC_}  ${f#"$APPDIR"/}" >&2
    done
    exit 1
fi
BAD="$(find "$APPDIR" -type f \( -iname '*.iso' -o -iname 'SLUS_*' -o -iname '*.irx' -o -iname '*.pss' \
        -o -iname '*.ps2' -o -iname 'FS.BIN' -o -iname 'FS.DIR' \) | head -5)"
[ -z "$BAD" ] || die "arquivo do jogo ou de save dentro do pacote: $BAD"
LEAK="$(grep -rl -a -F -e "$ROOT" -e "$HOME" "$APPDIR" | head -5 || true)"
[ -z "$LEAK" ] || die "caminho da máquina de build dentro do pacote: $LEAK"
readelf -d "$APPDIR/game/dwds_recomp" | grep -q 'R.*PATH.*\$ORIGIN/lib' || die "o jogo não procura a SDL2 em game/lib"

# ── 4. Pacotes ───────────────────────────────────────────────────────────────
rm -f "$DIST/$NAME-x86_64.AppImage" "$APPDIR.tar.gz"
ARCH=x86_64 "$TOOL" --appimage-extract-and-run --no-appstream "$APPDIR" "$DIST/$NAME-x86_64.AppImage" > /dev/null 2>&1 ||
    die "appimagetool falhou"
tar -C "$DIST" --owner=0 --group=0 -czf "$APPDIR.tar.gz" "$(basename "$APPDIR")"
(cd "$DIST" && sha256sum "$NAME-x86_64.AppImage" "$(basename "$APPDIR").tar.gz" > "SHA256SUMS-$VERSION.txt" &&
    cat "SHA256SUMS-$VERSION.txt")
du -h "$DIST/$NAME-x86_64.AppImage" "$APPDIR.tar.gz" | awk '{print "pacote:", $2, "(" $1 ")"}'
echo "glibc mínima: $GLIBC"
