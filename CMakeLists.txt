cmake_minimum_required(VERSION 3.20)
project(dwds_recomp C CXX)

# Digimon World Data Squad (PS2, NTSC-U, SLUS-21598) por recompilação estática.
# O C++ do jogo vem de scripts/regen.sh (src/recompiled/, ignorado pelo git); o runtime e o
# runner vêm do toolkit ps2-web-recomp (submódulo ps2recomp/ + patches/ps2recomp-dwds.patch).

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release CACHE STRING "" FORCE)
endif()

set(DWDS_GENERATED "${CMAKE_CURRENT_SOURCE_DIR}/src/recompiled" CACHE PATH "C++ gerado do SLUS_215.98")
if(NOT EXISTS "${DWDS_GENERATED}/table.cpp")
    message(FATAL_ERROR "falta o C++ gerado em ${DWDS_GENERATED}: rode scripts/regen.sh")
endif()

# O toolkit monta ps2runtime (runtime + wgpu-native) e ps2game (as unidades geradas).
set(PS2_GENERATED "${DWDS_GENERATED}" CACHE PATH "" FORCE)
add_subdirectory(ps2recomp EXCLUDE_FROM_ALL)

# Pacote de Linux: SDL2 de glibc antiga (roda pysdl2-dll), com os cabeçalhos da mesma versão.
set(DWDS_SDL2_LIBRARY "" CACHE FILEPATH "libSDL2-2.0.so.0 a usar no lugar da do sistema")
if(DWDS_SDL2_LIBRARY AND NOT WIN32)
    add_library(SDL2::SDL2 SHARED IMPORTED)
    set_target_properties(SDL2::SDL2 PROPERTIES IMPORTED_LOCATION "${DWDS_SDL2_LIBRARY}"
        IMPORTED_SONAME "libSDL2-2.0.so.0" INTERFACE_INCLUDE_DIRECTORIES "${DWDS_SDL2_INCLUDE_DIR}")
else()
    find_package(SDL2 REQUIRED)
endif()

set(TK "${CMAKE_CURRENT_SOURCE_DIR}/ps2recomp")
file(GLOB DWDS_HOOKS CONFIGURE_DEPENDS
    "${CMAKE_CURRENT_SOURCE_DIR}/src/hooks/*.cpp"
    "${CMAKE_CURRENT_SOURCE_DIR}/src/hooks/*.c")

add_executable(dwds_recomp "${TK}/host/main.cpp" "${TK}/host/window.cpp" ${DWDS_HOOKS})
target_include_directories(dwds_recomp PRIVATE "${TK}/host")
target_compile_definitions(dwds_recomp PRIVATE PS2_WINDOW SDL_MAIN_HANDLED)
target_link_libraries(dwds_recomp PRIVATE ps2game ps2runtime)

if(WIN32)
    # Um .exe só: libc++, winpthread e SDL2 estáticos (SDL2-devel MinGW traz libSDL2.a).
    target_link_libraries(dwds_recomp PRIVATE SDL2::SDL2-static)
    target_link_libraries(dwds_recomp PRIVATE psapi)
    target_link_options(dwds_recomp PRIVATE -static)
else()
    target_link_libraries(dwds_recomp PRIVATE SDL2::SDL2)
    if(DWDS_SDL2_LIBRARY)
        # Pacote: a SDL2 fica em game/lib/, ao lado do executável; nenhum caminho da build no rpath.
        set_target_properties(dwds_recomp PROPERTIES SKIP_BUILD_RPATH ON)
        target_link_options(dwds_recomp PRIVATE "LINKER:-rpath,$ORIGIN/lib")
    endif()
    if(CMAKE_SYSTEM_PROCESSOR MATCHES "x86_64|AMD64")
        target_sources(dwds_recomp PRIVATE "${TK}/host/profile.cpp")
        target_compile_definitions(dwds_recomp PRIVATE PS2_PROFILE)
    endif()
endif()
