#!/usr/bin/env bash
# Compila o port para Windows (x86-64) a partir do Linux.
#
#   scripts/build_win.sh            # -> build-win/dwds_recomp.exe
#   scripts/build_win.sh --clean    # apaga build-win/ antes
#   JOBS=8 scripts/build_win.sh
#
# Traz sozinho para tools/win-deps/ (ignorado pelo git), com versão e SHA-256 fixos:
#   - llvm-mingw (clang + libc++ + mingw-w64 UCRT): o código gerado exige clang (musttail);
#   - wgpu-native "windows-x86_64-gnu" (o mesmo v29.0.1.1 que o toolkit usa no Linux);
#   - SDL2 de desenvolvimento para MinGW.
# Precisa de cmake, ninja, curl, tar, unzip e do C++ gerado em src/recompiled/ (scripts/regen.sh).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BUILD="${WIN_BUILD_DIR:-$ROOT/build-win}"
DEPS="$ROOT/tools/win-deps"
JOBS="${JOBS:-$(nproc)}"

LLVM_MINGW_VERSION=20261202
LLVM_MINGW_SHA256=a6e2251b0e80035795726afe6b8f5be7c095826ff28434188ce18c4b82f0802b
LLVM_MINGW_NAME="llvm-mingw-$LLVM_MINGW_VERSION-ucrt-ubuntu-22.04-x86_64"
LLVM_MINGW_URL="https://github.com/mstorsjo/llvm-mingw/releases/download/$LLVM_MINGW_VERSION/$LLVM_MINGW_NAME.tar.xz"

WGPU_VERSION=v29.0.1.1
WGPU_SHA256=d471e3614733c1d4ddd61bfd19868356477d0d37bf531bf8c6cb64a7f579bd2a
WGPU_URL="https://github.com/gfx-rs/wgpu-native/releases/download/$WGPU_VERSION/wgpu-windows-x86_64-gnu-release.zip"

SDL2_VERSION=2.32.10
SDL2_SHA256=83a5d74012311edc3c0d40ea6faecbe57ad692aa033fa5dc273cc937e3938ff2
SDL2_URL="https://github.com/libsdl-org/SDL/releases/download/release-$SDL2_VERSION/SDL2-devel-$SDL2_VERSION-mingw.tar.gz"

die() { echo "build_win: $*" >&2; exit 1; }

[ "${1:-}" = "--clean" ] && rm -rf "$BUILD"

for t in cmake ninja curl tar unzip sha256sum; do command -v "$t" >/dev/null || die "falta o $t"; done
[ -f "$ROOT/src/recompiled/table.cpp" ] || die "falta o C++ gerado em src/recompiled/ (rode scripts/regen.sh)"

fetch() {  # url sha256 destino
    local url="$1" sum="$2" out="$3"
    if [ ! -f "$out" ] || ! echo "$sum  $out" | sha256sum -c --status; then
        echo "== baixando $(basename "$out")"
        curl -fL --retry 3 -o "$out.part" "$url"
        echo "$sum  $out.part" | sha256sum -c --status || die "SHA-256 não confere: $url"
        mv "$out.part" "$out"
    fi
}

mkdir -p "$DEPS"
LLVM_MINGW="$DEPS/$LLVM_MINGW_NAME"
if [ ! -x "$LLVM_MINGW/bin/x86_64-w64-mingw32-clang++" ]; then
    fetch "$LLVM_MINGW_URL" "$LLVM_MINGW_SHA256" "$DEPS/$LLVM_MINGW_NAME.tar.xz"
    tar -xf "$DEPS/$LLVM_MINGW_NAME.tar.xz" -C "$DEPS"
    rm "$DEPS/$LLVM_MINGW_NAME.tar.xz"
fi

WGPU="$DEPS/wgpu-native-$WGPU_VERSION-windows-gnu"
if [ ! -f "$WGPU/lib/libwgpu_native.a" ]; then
    fetch "$WGPU_URL" "$WGPU_SHA256" "$DEPS/wgpu-windows-gnu.zip"
    rm -rf "$WGPU"; mkdir -p "$WGPU"
    unzip -o -q "$DEPS/wgpu-windows-gnu.zip" -d "$WGPU"
    rm "$DEPS/wgpu-windows-gnu.zip"
fi
[ -f "$WGPU/lib/libwgpu_native.a" ] || die "wgpu-native sem lib/libwgpu_native.a em $WGPU"

SDL2_ROOT="$DEPS/SDL2-$SDL2_VERSION/x86_64-w64-mingw32"
if [ ! -f "$SDL2_ROOT/lib/cmake/SDL2/sdl2-config.cmake" ]; then
    fetch "$SDL2_URL" "$SDL2_SHA256" "$DEPS/SDL2-mingw.tar.gz"
    tar -xzf "$DEPS/SDL2-mingw.tar.gz" -C "$DEPS"
    rm "$DEPS/SDL2-mingw.tar.gz"
fi

if [ ! -f "$BUILD/build.ninja" ]; then
    cmake -S "$ROOT" -B "$BUILD" -G Ninja \
        -DCMAKE_TOOLCHAIN_FILE="$ROOT/cmake/toolchain-llvm-mingw.cmake" \
        -DLLVM_MINGW="$LLVM_MINGW" \
        -DCMAKE_BUILD_TYPE=Release \
        -DPS2_WGPU_DIR="$WGPU" \
        -DSDL2_DIR="$SDL2_ROOT/lib/cmake/SDL2" \
        ${DWDS_CMAKE_ARGS:-}
fi
set +e
ninja -C "$BUILD" -j "$JOBS" -k 0 dwds_recomp 2>&1 | tee "$BUILD/build.log" | grep -E "^FAILED|error:|warning:|Linking" 
status=${PIPESTATUS[0]}
set -e
[ "$status" = 0 ] || die "falhou; log completo em ${BUILD#$ROOT/}/build.log"
echo "== pronto: ${BUILD#$ROOT/}/dwds_recomp.exe ($(du -h "$BUILD/dwds_recomp.exe" | cut -f1))"
