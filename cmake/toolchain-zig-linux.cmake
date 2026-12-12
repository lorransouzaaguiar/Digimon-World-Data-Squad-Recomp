# Build de release para Linux com o zig como compilador (clang + libc++): o código gerado exige
# clang (musttail) e o zig deixa escolher a glibc mínima do executável (stubs da versão pedida), de
# modo que o pacote rode em distribuições mais antigas que a máquina de build (regra: <= 2.38).
# ZIG_WRAPPERS aponta para a pasta com zig-cc / zig-c++ (scripts/package_release.sh cria).
if(NOT ZIG_WRAPPERS)
    set(ZIG_WRAPPERS "$ENV{ZIG_WRAPPERS}")
endif()
set(CMAKE_C_COMPILER "${ZIG_WRAPPERS}/zig-cc")
set(CMAKE_CXX_COMPILER "${ZIG_WRAPPERS}/zig-c++")
set(CMAKE_AR "${ZIG_WRAPPERS}/zig-ar")
set(CMAKE_RANLIB "${ZIG_WRAPPERS}/zig-ranlib")
