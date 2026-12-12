# Digimon World Data Squad — Recomp

**English** · [Português (Brasil)](README.pt-BR.md)

Experimental **static recompilation of Digimon World Data Squad (PlayStation 2, NTSC-U, 2007)**
into a native x86-64 program for Linux and Windows, built on
[ps2-web-recomp](https://github.com/snuri00/ps2-web-recomp).
The code of the PS2's main processor (the Emotion Engine, a MIPS CPU) is translated to C++ ahead
of time and compiled natively. The rest of the console (graphics synthesizer, vector units, the
I/O processor running the disc's own modules, sound, video decoder, memory card) is reproduced by
the toolkit's runtime. It is a hybrid port, not a CPU emulator, and it does not claim perfect
fidelity to the PS2.

> This repository contains **no game code and no game data**. You need your own, legally obtained
> copy of Digimon World Data Squad for the PS2 (NTSC-U, `SLUS-21598`). The C++ code is generated on
> your machine from your disc and is never committed.

> **Runs on Linux and Windows**, with the same launcher and one download for each system on the
> [releases page](https://github.com/lorransouzaaguiar/Digimon-World-Data-Squad-Recomp/releases).
>
> **Playable from a new game into the third area** (Walter Island, DATS headquarters, Sneyato
> Forest), with battles, menus, saving and loading, on Windows 11 and on Linux (CachyOS): 60 fps
> at 1440p and 4K, in 4:3, 16:9 and 21:9, on the author's desktop. The rest of the game has not
> been played yet.

![Title screen, 16:9](docs/title_screen.png)

## Status

| Milestone | |
|---|---|
| Recompilation: 1 executable, 95 C++ units, 61 VU1 programs; no unhandled system call or missing I/O module | ✅ |
| Boot, logos, intro movie, title screen | ✅ |
| New game, Walter Island, first battles, DATS headquarters, Sneyato Forest | ✅ played on Windows 11 and CachyOS |
| Saving and loading (memory card in PCSX2's `.ps2` format) | ✅ |
| Sound effects, music, voices | ✅ |
| Controller and keyboard | ✅ |
| Internal resolution 480p to 4K | ✅ played at 1440p and 4K |
| Widescreen (16:9 and 21:9) by the port's own hooks | ✅ played at 4:3, 16:9 and 21:9 |
| Launcher in the game's style, English and Portuguese (Brazil) | ✅ |
| Updates from the launcher (AppImage and Windows `.zip`) | ✅ tested against a local server standing in for GitHub |
| Windows 10/11 (`.zip`) | ✅ where the author plays |
| Linux (AppImage and `.tar.gz`) | ✅ played on CachyOS, from the AppImage and from a source build |
| The rest of the game, the ending | ⬜ not played yet |
| macOS | ⬜ planned |

Full details: [STATUS.md](STATUS.md) (Portuguese).

### What was tested, and how

- **Windows 11 and Linux (CachyOS, KDE on Wayland)**, on the author's desktop (NVIDIA GeForce
  RTX 5070, Vulkan): played from a new game into Sneyato Forest, at 1440p and 4K, in 4:3, 16:9
  and 21:9, at a steady 60 fps, with a controller. Picture, sound and controls were checked by
  playing; widescreen menus, the dialogue box and the battle screens were checked one by one.
- **Automated checks, no window** (Linux and the Windows build under Wine): boot to the opening
  dialogue matches the reference frames bit for bit in 4:3; with widescreen on, the island, a
  battle, the menus, the DATS rooms and the dialogue box were compared frame by frame. Where the
  Windows build was run under Wine (boot, island, battle, a DATS conversation) it drew the same
  frames as the Linux build.
- **Linux**: the release packages are checked outside the project (the launcher's self-test and
  the game from the package matching the reference frames). On CachyOS the game was played from
  the v1.0.0 AppImage and from a source build; the `.tar.gz` has the same contents and was only
  checked without a window. Reports from other Linux distributions are welcome.
- Only one computer has been tried. AMD and Intel graphics cards have not been tried.

## Playing a release

One download for your system, nothing to install. The game data is **not** included: it comes
from your own disc.

### Windows

1. Download `DigimonDataSquad-Recomp-<version>-windows-x86_64.zip` from the
   [releases page](https://github.com/lorransouzaaguiar/Digimon-World-Data-Squad-Recomp/releases)
   and extract **all of it** to any folder.
2. Open `DigimonDataSquad-Recomp.exe` (the launcher). The first time, Windows may warn that the
   program is unknown (SmartScreen): **More info → Run anyway**.
3. On the **Play** screen, choose the image (`.iso`) of your own Digimon World Data Squad disc.
4. Click **PLAY**.

Requirements: Windows 10 or 11, 64-bit, and a GPU with a Vulkan driver (OpenGL can be picked in
the launcher). The `.zip` carries the launcher (with its own Python and Qt) and the game.

Memory card, settings and logs live in `%APPDATA%\dwds-recomp\` (paste that in the Explorer
address bar), outside the extracted folder, so a newer version keeps them.

### Linux

1. Download `DigimonDataSquad-Recomp-<version>-x86_64.AppImage` from the
   [releases page](https://github.com/lorransouzaaguiar/Digimon-World-Data-Squad-Recomp/releases).
2. Make it executable and open it: `chmod +x DigimonDataSquad-Recomp-*.AppImage`, then
   double-click it (or `./DigimonDataSquad-Recomp-*.AppImage`).
3. On the **Play** screen, choose the image (`.iso`) of your own disc.
4. Click **PLAY**.

Requirements: Linux x86-64 with glibc 2.35 or newer (Ubuntu 22.04+, Fedora 36+, Arch, SteamOS) and
a GPU with a Vulkan driver (or OpenGL, picked in the launcher). If the AppImage does not start
because FUSE is missing, run it with `--appimage-extract-and-run`, or use the `.tar.gz` (same
content: unpack it and run `./DigimonDataSquad-Recomp`).

Memory card, settings and logs live in `~/.local/share/dwds-recomp/`, outside the AppImage.

## Game files

You need your own Digimon World Data Squad disc for the PS2, **NTSC-U** (`SLUS-21598`). The
Japanese version (Digimon Savers: Another Mission) and the PAL version are other executables and
are not supported. The launcher checks the disc image (`SYSTEM.CNF` and the SHA-1 of the
executable) and reads the game straight from the `.iso`; only the executable (2.5 MB) is copied
out of it.

Never share game files, and do not attach them to bug reports.

## Launcher

The same on Linux and Windows. In a release it is what the download opens; from a source checkout,
`./launcher.sh` (and `./launcher.sh --play` starts the game with the saved options).

![Launcher, Play screen](docs/launcher.png)

![Launcher, Graphics screen](docs/launcher_graphics.png)

| Screen | What it does |
|---|---|
| Play | the disc image (`.iso`), detected graphics card, version, Play button; updates (see below) |
| Graphics | graphics API (Vulkan or OpenGL); internal resolution (480p to 4K); aspect ratio (4:3, 16:9, 21:9); at 21:9, the field of view (hybrid or maximum) and a 16:9-wide dialogue box; the display the game opens on, fullscreen, vertical sync, FPS in the title bar; the parallel mode |
| Controls | keyboard as controller 1 on/off and its keys; shortcuts that quit the game (keyboard and controller) |
| Saves & data | the memory card's saves, backup, `.zip` export, import of a PCSX2 `.ps2` card (the current card is backed up first) |
| Support | what to try if the game is slow, log folder, a problem report (system, graphics card, options, frame-rate summary) without your home folder's name; a button that opens a new GitHub issue already filled in with your computer's details and writes a `.zip` with the report and the log for you to drag into it (you review and send it with your own account) |

The interface is in Portuguese (Brazil) or English, chosen from the system language; it can be
changed in the sidebar.

### Updates

The launcher looks for a newer version in the GitHub releases when it opens (at most one request
every 6 hours; it can be turned off) or with **Check for updates** on the Play screen.

- **AppImage** (in a folder you can write to) and the **Windows `.zip`**: **Update now** downloads
  the package, checks its SHA-256 against the release and reopens the launcher on the new version.
  The memory card and settings stay where they are.
- **Linux `.tar.gz` and source checkouts**: the launcher only tells you and opens the release page.

## Widescreen

Widescreen is the port's own work, not a PCSX2 patch: hooks on the game's projection
(`sceVu0ViewScreenMatrix`) and a filter on what is sent to the graphics synthesizer.

- The 3D scenery gets wider, without stretching, and nothing disappears at the screen edges.
- Movies stay 4:3 in the middle of the screen; full-screen menu backgrounds go from edge to edge
  and menu panels stay 4:3.
- The dialogue box goes from edge to edge in the original's layout: portrait in the left corner,
  name and line beside it. In scenes with black bars, the subtitle (name and line) sits in the
  right place.
- The "Now Loading" screen and scene flashes go from edge to edge.
- The DATS rooms, drawn for a 4:3 screen, are zoomed in so their edges do not show. Story scenes
  shot from a low camera outside the island get the same zoom: their sky ends at the 4:3 edge.
- With **4:3** the picture is identical to the original (checked frame by frame).

The supported aspect ratios are **4:3, 16:9 and 21:9**. At 21:9 the launcher shows two more options:

- **Ultrawide field of view**: the scenery was not made for such a wide view. In **hybrid** mode
  (default) the scene widens up to the 16:9 field of view and the rest becomes zoom (a little is
  cut at the top and bottom); **maximum** shows everything that fits, and in some places the end
  of the scenery is visible at the sides.
- **16:9 dialogue box**: instead of going from edge to edge, the box sits in the middle with the
  width it would have on a 16:9 screen.

## Controls

Any controller SDL2 recognises (Xbox, PlayStation and similar) works, on both systems. The
keyboard acts as controller 1; the keys below are the defaults and can be changed in the launcher
(**Controls**):

| Key | PS2 control |
|---|---|
| Enter / Backspace | START / SELECT |
| Z / X / A / S | ✕ / ○ / □ / △ |
| Q / W | L1 / R1 |
| 1 / 2 | L2 / R2 |
| Arrow keys | D-pad |
| I J K L | Left stick |
| 8 4 5 6 | Right stick |

Fullscreen has no close button: **Ctrl+Q** quits at once, or hold **Select+Start** (Back+Start on
an Xbox pad) for 1 second. Both can be changed or turned off under **Controls**. **F11** toggles
fullscreen. Anything not saved inside the game is lost, as when closing the window.

## Building from source

The build machine is Linux (Ubuntu 26.04 on WSL2 and CachyOS, Arch-based, are what is used); the
Windows build is cross-compiled from it.

```bash
# Ubuntu / Debian
sudo apt install git cmake ninja-build clang python3 python3-venv curl unzip p7zip-full \
    libsdl2-dev libvulkan-dev libx11-dev
# Arch / CachyOS
sudo pacman -S --needed git cmake ninja clang python curl unzip 7zip sdl2-compat \
    vulkan-icd-loader libx11

git clone --recursive https://github.com/lorransouzaaguiar/Digimon-World-Data-Squad-Recomp.git
cd Digimon-World-Data-Squad-Recomp
scripts/setup.sh                 # toolkit submodule, this project's patch, recompiler tools, wgpu-native

# copy your disc image to game_data/dwds.iso

scripts/regen.sh --explore       # generates src/recompiled/ from your disc
cmake -S . -B build -G Ninja -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_C_COMPILER=clang
cmake --build build -j$(nproc)
./run.sh                         # opens the launcher (./run.sh --direct: the game in a window)
```

Compiling the generated code needs several GB of RAM; lower `-j` if the build runs out of memory.
The generated code needs clang (it uses `musttail`); GCC does not work.

`DWDS_RES=1440 DWDS_ASPECT=21:9 ./run.sh --direct` sets the internal resolution and the aspect ratio
without the launcher. When running from source, **F5** writes a debugging state to
`save_data/states/`, to repeat that point of the game without a window (`--load-state`).

### Windows build (cross-compiled on Linux)

```bash
scripts/build_win.sh             # -> build-win/dwds_recomp.exe
```

It fetches [llvm-mingw](https://github.com/mstorsjo/llvm-mingw), SDL2 and wgpu-native into
`tools/win-deps/` with pinned versions and checksums. The result imports only Windows' own DLLs.

### Release packages

```bash
scripts/package_release.sh vX.Y.Z     # Linux: .AppImage and .tar.gz
scripts/package_win.sh vX.Y.Z         # Windows: .zip (run it after the Linux one)
```

Both write to `dist/`, with one `SHA256SUMS` file for the three downloads. The Linux game is built
with [zig](https://ziglang.org/) as the compiler so it runs on glibc 2.35 or newer. The scripts
refuse to finish if a package contains a game file, a path from the build machine, a library that
needs a glibc newer than 2.38, or (Windows) an unexpected DLL import or a path too long for
Windows. The packaged executables contain the recompiled game code; disc data is never included.

## Reporting a problem

In the launcher: **Support → Report a problem**. The button opens a new
[issue](https://github.com/lorransouzaaguiar/Digimon-World-Data-Squad-Recomp/issues) in your
browser, already filled in with the system, the graphics card and the options, and writes a
`relato-….zip` file with the report and the game's whole log (without your home folder's name),
opening its folder.

1. Describe what happened and where in the game.
2. Drag the `.zip` into the issue's text box: the log is what lets the cause be found.
3. Check it and send it with your GitHub account. The launcher sends nothing on its own.

A memory card save near the spot helps. Never attach game files.

## For developers

- [STATUS.md](STATUS.md): what works, what is missing, milestone by milestone.
- [PORT_NOTES.md](PORT_NOTES.md): addresses, hooks, toolkit patches, how each bug was found.
- [docs/REFERENCIAS.md](docs/REFERENCIAS.md): the other ports this one learned from.
- `src/hooks/` holds all of this project's runtime code (widescreen and its filters); the
  generated C++ is never edited.
- Toolkit changes live in `patches/ps2recomp-dwds.patch` and are applied by `scripts/setup.sh`.
- `build/dwds_recomp ... --frames N --press F:cross --frames-dir D` runs the game without a window
  from scripted input; `--save-state` / `--load-state` jump to a saved point.
- `scripts/test_launcher.py` and `scripts/test_updater.py` test the launcher and its updater
  (against a local server).

These documents are in Portuguese for now.

## Credits

- [snuri00/ps2-web-recomp](https://github.com/snuri00/ps2-web-recomp) (MIT): the recompiler and
  runtime this port is built on.
- [moesuito/gt4-staticrecomp](https://github.com/moesuito/gt4-staticrecomp): process ideas
  (identity gates, release channels), on the same toolkit.
- [danielalves96/gow-pc-port](https://github.com/danielalves96/gow-pc-port) and
  [FridiNaTor1/SafeHouse](https://github.com/FridiNaTor1/SafeHouse): studied for ideas on overrides,
  launchers and PC features; no code copied.
- PCSX2: a reference for how the console behaves; none of its code is used.
- The launcher and release process follow this author's
  [Digimon World 4 — Recomp](https://github.com/lorransouzaaguiar/Digimon-World-4-Recomp).

## Legal

Unofficial fan project, not affiliated with or endorsed by Bandai Namco, Toei Animation or Sony.
Digimon World Data Squad and all related names and artwork belong to their owners. The screenshots
here are shown to document the port; the project license does not cover them.

## License

The code of this project is under the [MIT License](LICENSE). That covers what is in this
repository: the hooks, the launcher, the scripts and the patches.

It does not cover the game. Digimon World Data Squad, its code, data, names and artwork belong to
their owners; nothing of it is in this repository, and the C++ generated from your disc is yours to
keep on your machine, not to redistribute. The ps2-web-recomp toolkit (a submodule) is MIT; see its
`LICENSE`. Third-party licenses shipped with the packages are in their `licenses/` folder.
