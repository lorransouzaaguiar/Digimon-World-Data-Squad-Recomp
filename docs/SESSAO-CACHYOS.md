# Sessão no CachyOS: primeiro teste no Linux e a DATS em 4:3

Roteiro deixado em 2026-12-12 pela sessão do WSL. O usuário tem dual boot (Windows 11 + CachyOS,
onde foi feito o port do DW4) e vai testar o jogo com janela no Linux pela primeira vez e terminar
a correção da DATS em 4:3. Apague este arquivo quando as duas tarefas acabarem.

## 1. Arquivos que não estão no git

O usuário traz do Windows (Telegram ou partição do Windows montada):

| Arquivo | Origem no Windows | Destino no projeto |
|---|---|---|
| ISO (SHA-1 `507f98e24a0b4464c717fa05e7da9eada3b78708`) | `Downloads\Digimon World - Data Squad\Digimon World - Data Squad.iso` | `game_data/dwds.iso` |
| `DWDS-para-CachyOS.zip` (Desktop) | estados de depuração, cartões deles, quadros de referência e o memory card do usuário | extrair e espalhar como abaixo |

Do `.zip` (confira com `sha256sum -c SHA256SUMS.txt` dentro da pasta):

- `dwds.ps2` → `save_data/dwds.ps2` (memory card do usuário, cópia do `%APPDATA%\dwds-recomp`; saves
  No1 Walter Island, No2 DATS Headquarters, No3 Sneyato Forest). O que for salvo no Linux não volta
  sozinho para o Windows.
- `analysis/*` → `analysis/` (estados; frames de `--press`/`--save-state` contam a partir do estado):
  `ws2/island.state` (ilha, 4800; use o cartão de `hq/c.ps2`), `battle/world.state` (2900, mundo),
  `battle4/prebattle.state` (5980, encontro), `cmd/cmd.state` (6550, menu de comandos da batalha),
  `menu43/menu.state` (3290, menu do △), `hq/hq.state` (3100, "DATS Menu"),
  `hqtalk/talk.state` (3500, conversa com o Sampson). Cada um com o `c.ps2` da sua pasta.
- `shots/*.ppm` → `analysis/shots-wsl/` (12 quadros do boot em 4:3, a referência de identidade; o
  `regen.sh --explore` regrava `games/dwds/shots`, então compare com esta cópia).

## 2. Montar o ambiente (Arch/CachyOS)

```bash
sudo pacman -S --needed base-devel git cmake ninja clang python sdl2 vulkan-headers \
    vulkan-icd-loader p7zip unzip curl
git clone --recursive https://github.com/lorransouzaaguiar/Digimon-World-Data-Squad-Recomp.git
cd Digimon-World-Data-Squad-Recomp
scripts/setup.sh
# ISO em game_data/dwds.iso, .zip espalhado como acima
scripts/regen.sh --explore
cmake -S . -B build -G Ninja -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_C_COMPILER=clang
cmake --build build -j$(nproc)
python -m venv .venv && .venv/bin/pip install -r launcher/requirements.txt capstone   # launcher e disasm.py
```

O repositório é privado: o `git clone` pede a credencial do GitHub do usuário. No Arch, `sdl2` é o
`sdl2-compat` (sobre a SDL3); se o CMake ou o jogo reclamar, anote em PORT_NOTES. O `run.sh` só usa
os truques do WSL (OpenGL d3d12) quando acha `/dev/dxg`; no CachyOS vai pelo Vulkan da placa real.

## 3. Conferir antes de mexer (sem janela)

Identidade em 4:3, que tem de dar `12 frames, 0 diferentes`:

```bash
d=analysis/ident; rm -rf "${d:?}"; mkdir -p $d; P="--press 300:start"
for f in $(seq 600 300 3300); do P="$P --press $f:cross"; done
build/dwds_recomp games/dwds/disc/SLUS_215.98 --disc game_data/dwds.iso --memcard $d/c.ps2 \
    --frames 3600 $P --frames-dir $d --frame-every 300 > $d/log 2>&1
n=0; for f in $d/*.ppm; do cmp -s $f analysis/shots-wsl/$(basename $f) || n=$((n+1)); done; echo "$n diferentes"
```

Se der diferença só por causa da GPU (llvmpipe no WSL × placa real), diga isso ao usuário e grave
uma referência nova do CachyOS em vez de mexer no código. `.venv/bin/python scripts/test_launcher.py
--iso game_data/dwds.iso` e `scripts/test_updater.py` também devem passar.

## 4. Primeiro teste com janela no Linux (o usuário joga)

Avise antes de abrir a janela (regra 2). `./run.sh` (16:9, 1080p; `DWDS_RES=2160` para 4K) ou o
launcher (`./launcher.sh`). Log em `run.log`. O que só o usuário confirma: imagem, som, controle,
60 fps, tela cheia (F11), Ctrl+Q / Select+Start para fechar. Registre o resultado em STATUS.md e no
"Estado" do CLAUDE.md, e nos READMEs (hoje dizem que o Linux nunca foi jogado com janela).

## 5. Tarefa: a DATS em 4:3 depois do Creepymon

**Relato (v0.1.5, Windows, 4K 16:9):** na primeira ida à sede da DATS, logo depois da luta com o
Creepymon (cena do Sampson, "The boundary between the Digital World..."), o fundo saiu em 4:3 com
faixas pretas. As outras salas da DATS (save No2: "DATS Menu", conversa com o Sampson) saem com zoom.

**Como o zoom funciona hoje** (`src/hooks/widescreen.cpp`, PORT_NOTES §4b): na
`sceVu0ViewScreenMatrix` (0x1C9420), se a câmera é a da sala (`a0 == 0x5E2950`, `kDatsRoomCamera`) e
a área atual (`ld32(0x36C120)`) é 1 (DATS), a projeção ganha zoom em vez de alargar. Hipótese: na
cena de história a área ainda não vale 1 (talvez 0, ilha), ou a cena usa outra câmera.

**Diagnóstico já no código:** o hook escreve no log, quando a área muda ou aparece uma câmera nova,
`[dwds] área A câmera C zoom Z | 302040=… 33CE50=… 301E7C=… 3C3B1C=…` (as quatro últimas são
variáveis candidatas a "sala atual"). Valores conhecidos: na DATS (save No2) `área 1`,
`302040=1 33CE50=3 301E7C=7 3C3B1C=34`; na ilha `área 0`, `302040=7 33CE50=1 301E7C=9 3C3B1C=35`.

**Passos:**

1. O usuário carrega o save No1 (Walter Island), joga até o Creepymon e segue até a cena da DATS
   com `./run.sh`. Na cena em 4:3 ele aperta **F5**: grava `save_data/states/state-<data>-<hora>.state`
   (tecla nova, do patch do toolkit; o cartão não é tocado). Melhor gravar também um estado um pouco
   antes da cena (por exemplo, ainda na luta) para reproduzir a transição.
2. Ler as linhas `[dwds] área` do `run.log` daquele trecho: área, câmera e as candidatas.
3. Reproduzir sem janela: `PS2_ASPECT=16:9 build/dwds_recomp games/dwds/disc/SLUS_215.98 --disc
   game_data/dwds.iso --memcard save_data/dwds.ps2 --load-state <estado> --frames 300 --frames-dir
   <pasta> --frame-every 30` (use uma CÓPIA do cartão em `--memcard`, nunca o do usuário).
4. Ajustar a condição do zoom (`is_scene_camera` / `zoom` em `widescreen.cpp`) para cobrir a cena:
   de preferência pela variável que diz "estou numa sala da DATS" (uma das candidatas ou outra
   achada com `scripts/disasm.py`), não por lista de câmeras.
5. Conferir sem janela: a cena nova com zoom; `hq/hq.state` e `hqtalk/talk.state` iguais ao que
   eram; ilha (`ws2/island.state`), batalha (`battle4`) e menus (`menu43`, `cmd`) sem mudança em 16:9;
   identidade em 4:3 (seção 3). Depois o usuário confirma com janela.
6. Quando estiver resolvido, tirar o diagnóstico `[dwds] área` do hook (ou deixá-lo só com uma
   variável `DWDS_WS_LOG=1`) e registrar endereços e causa em PORT_NOTES §4b.

Regras que valem aqui: commit e push só quando o usuário pedir; pacote (Linux ou Windows) só
quando ele pedir; release só depois que o repositório for público.
