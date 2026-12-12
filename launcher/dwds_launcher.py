#!/usr/bin/env python3
"""Launcher do Digimon World Data Squad - Recomp (Qt Quick, PySide6).

    launcher.sh                 abre o launcher
    launcher.sh --play          inicia o jogo direto, com as opções salvas
    launcher.sh --selftest      carrega a interface fora da tela e sai ("selftest ok")
    launcher.sh --wine          (desenvolvimento) inicia o build de Windows no Wine:
                                build-win/dwds_recomp.exe, de scripts/build_win.sh
    launcher.sh --screenshot <página> <arquivo.png> [--lang pt|en] [--size LxA] [--defaults]
                                (documentação/testes; não grava a configuração)

Funciona na raiz do repositório (executável em build/) e dentro de um pacote de
release (executável em game/). A partir do código, tudo o que ele grava fica na
pasta do projeto (config/launcher.json, logs/, backups/, save_data/); no pacote,
em ~/.local/share/dwds-recomp (Linux) ou %APPDATA%\\dwds-recomp (Windows).

Mesmo desenho do launcher do Digimon World 4 - Recomp (mesmo autor), adaptado
ao PS2: o jogo roda direto da imagem do disco (.iso) e os saves ficam num
memory card no formato do PCSX2.
"""
import json
import locale
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))    # o Python embutido do Windows não põe a pasta do script
import updater  # noqa: E402
import ps2iso  # noqa: E402
import ps2mc  # noqa: E402

if "--install-update" in sys.argv[1:]:
    # Ajudante de instalação do Windows (updater.py): roda do pacote novo, numa
    # pasta de preparo, e não abre janela. Antes do Qt de propósito.
    sys.exit(updater.run_install_helper(sys.argv))

from PySide6.QtCore import (Property, QObject, QProcess, QProcessEnvironment, Qt, QTimer, QUrl,
                            Signal, Slot)
from PySide6.QtGui import QDesktopServices, QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow  # noqa: F401  (registra o tipo da janela)

HERE = Path(__file__).resolve().parent          # no pacote congelado: pasta de dados do PyInstaller
ROOT = HERE.parent
FROZEN = bool(getattr(sys, "frozen", False))

WIN = os.name == "nt"
# Pacote de release: congelado pelo PyInstaller (Linux) ou Python embutido
# iniciado pelo DigimonDataSquad-Recomp.exe (Windows, que define DWDS_PACKAGED).
PACKAGED = FROZEN or bool(os.environ.get("DWDS_PACKAGED"))
EXE_NAME = "dwds_recomp.exe" if WIN else "dwds_recomp"
GAME_TITLE = "Digimon World Data Squad - Recomp"


def _user_data_dir() -> Path:
    if WIN:
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / "dwds-recomp"
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "dwds-recomp"


# APP: onde está o executável do jogo (só leitura dentro de um AppImage).
# DATA: tudo o que se grava (opções, logs, memory card, backups, game_data/).
APP = Path(os.environ.get("DWDS_APP_DIR") or (Path(sys.executable).resolve().parent.parent / "game" if FROZEN else ROOT))
DATA = Path(os.environ.get("DWDS_DATA_DIR") or (_user_data_dir() if PACKAGED else ROOT))
# --wine (só a partir do código): este launcher, nativo no Linux, inicia o .exe
# de Windows pelo Wine. Prefixo e memory card próprios, para não tocar no ~/.wine
# nem no cartão do build de Linux.
WINE = "--wine" in sys.argv[1:] and not FROZEN
WINE_EXE = ROOT / "build-win" / "dwds_recomp.exe"
WINE_PREFIX = ROOT / "tools" / "win-deps" / "wineprefix"

CARD_NAME = "dwds.ps2"
KEEP_LOGS = 10
# Resolução interna: altura escolhida -> múltiplo da imagem do PS2 (448 linhas) que a alcança.
RES_SCALE = {480: 1, 720: 2, 1080: 3, 1440: 4, 2160: 5}
ASPECTS = ("4:3", "16:9", "21:9")   # PS2_ASPECT; as únicas com suporte; widescreen próprio: src/hooks/widescreen.cpp

DEFAULTS = {
    "iso": "",               # imagem do disco do usuário; "" = <dados>/game_data/dwds.iso
    "lang": "auto",          # auto | pt | en
    "fullscreen": False,
    "display": "",           # monitor da janela do jogo: nome do Qt (QScreen.name); "" = o principal
    "vsync": False,          # PS2_VSYNC: sem ele o relógio do áudio dita o ritmo (como o toolkit faz)
    "renderer": "vulkan",    # vulkan | opengl (backend do wgpu: PS2_GPU_BACKEND)
    "res": 480,              # altura da imagem: 480 (original) | 720 | 1080 | 1440 | 2160 (PS2_SCALE 1..5)
    "aspect": "4:3",         # proporção: 4:3 (original) | 16:9 | 21:9 (PS2_ASPECT)
    "fov": "hybrid",         # só em 21:9: hybrid = alarga até o 16:9 e o resto é zoom | max = campo máximo (DWDS_WS_FOV)
    "dialog_169": False,     # só em 21:9: caixa de diálogo da largura de uma tela 16:9, no meio (DWDS_WS_DIALOG=16:9)
    "parallel": True,        # emulação, VU1 e GS em threads separadas (padrão do toolkit); off = PS2_ONE_THREAD
    "title_stats": False,    # FPS/CPU/GPU na barra de título da janela (PS2_TITLE_STATS)
    "keyboard": True,
    "keymap": {},            # teclas trocadas do teclado-controle: {comando: tecla}; vazio = padrão
    "quit_keys": "ctrl+q",   # atalho de teclado que fecha o jogo ("" = desligado); PS2_QUIT_KEYS
    "quit_pad": "select+start",  # botões do controle, segurados 1 s ("" = desligado); PS2_QUIT_PAD
    "check_updates": True,   # consulta o GitHub ao abrir (launcher/updater.py)
}

# Nomes de tecla que o runner entende (PS2_KEYMAP / PS2_QUIT_KEYS) e como aparecem na tela.
KEY_NAMES = {Qt.Key_Control: "ctrl", Qt.Key_Shift: "shift", Qt.Key_Alt: "alt", Qt.Key_Escape: "esc",
             Qt.Key_Tab: "tab", Qt.Key_Space: "space", Qt.Key_Return: "enter", Qt.Key_Enter: "enter",
             Qt.Key_Backspace: "backspace", Qt.Key_Up: "up", Qt.Key_Down: "down", Qt.Key_Left: "left",
             Qt.Key_Right: "right", Qt.Key_Home: "home", Qt.Key_End: "end", Qt.Key_PageUp: "pgup",
             Qt.Key_PageDown: "pgdn", Qt.Key_Insert: "ins", Qt.Key_Delete: "del", Qt.Key_Pause: "pause"}
KEY_NAMES = {int(k): v for k, v in KEY_NAMES.items()}
KEY_LABELS = {"ctrl": "Ctrl", "shift": "Shift", "alt": "Alt", "esc": "Esc", "tab": "Tab", "space": "Space",
              "enter": "Enter", "backspace": "Backspace", "up": "↑", "down": "↓", "left": "←", "right": "→",
              "home": "Home", "end": "End", "pgup": "Page Up", "pgdn": "Page Down", "ins": "Insert",
              "del": "Delete", "pause": "Pause"}
KEY_MODS = ("ctrl", "shift", "alt")
QUIT_MAX = 4                 # até 4 teclas / botões por atalho
# Botões do controle para o atalho de fechar (nomes do PS2; o runner usa o layout do SDL: ✕ = A).
PAD_BUTTONS = [("select", "Select"), ("start", "Start"), ("cross", "✕"), ("circle", "○"), ("square", "□"),
               ("triangle", "△"), ("l1", "L1"), ("r1", "R1"), ("l2", "L2"), ("r2", "R2"), ("l3", "L3"), ("r3", "R3")]
# Teclado como controle 1: comando do DualShock 2 (nome do runner), como aparece e a tecla padrão
# ("" = nenhuma; o runner do toolkit não põe L3/R3 no teclado).
KEYMAP_ROWS = [("start", "START", "enter"), ("select", "SELECT", "backspace"),
               ("cross", "✕", "z"), ("circle", "○", "x"), ("square", "□", "a"), ("triangle", "△", "s"),
               ("l1", "L1", "q"), ("r1", "R1", "w"), ("l2", "L2", "1"), ("r2", "R2", "2"),
               ("l3", "L3", ""), ("r3", "R3", ""),
               ("up", "D-pad ↑", "up"), ("down", "D-pad ↓", "down"),
               ("left", "D-pad ←", "left"), ("right", "D-pad →", "right"),
               ("lstick_up", "L stick ↑", "i"), ("lstick_down", "L stick ↓", "k"),
               ("lstick_left", "L stick ←", "j"), ("lstick_right", "L stick →", "l"),
               ("rstick_up", "R stick ↑", "8"), ("rstick_down", "R stick ↓", "5"),
               ("rstick_left", "R stick ←", "4"), ("rstick_right", "R stick →", "6")]
KEYMAP_DEFAULT = {c: k for c, _, k in KEYMAP_ROWS}
COMBO_KEYS = ("quit_keys",)         # opções que guardam um atalho de teclado
COMBO_PADS = ("quit_pad",)          # ... e de controle
UPDATE_EVERY = 6 * 3600      # consulta automática: no máximo uma a cada 6 h


def key_valid(name: str) -> bool:
    return (name in KEY_LABELS or (len(name) == 1 and name.isascii() and name.isalnum() and name == name.lower())
            or bool(re.fullmatch(r"f([1-9]|1[0-2])", name)))


def key_label(name: str) -> str:
    return KEY_LABELS.get(name) or name.upper() or "—"


def clean_combo(text, valid) -> str:
    """"Ctrl+Q" gravado à mão -> "ctrl+q"; "" se houver nome que o runner não entende."""
    parts = [x.strip().lower() for x in str(text or "").split("+") if x.strip()]
    parts = list(dict.fromkeys(parts))
    return "+".join(parts) if parts and len(parts) <= QUIT_MAX and all(valid(x) for x in parts) else ""


STR = {
    "pt": {
        "missing_short": "Falta a imagem do disco. Escolha o .iso do seu Digimon World Data Squad acima.",
        "play": "Jogar", "graphics": "Gráficos", "controls": "Controles", "saves": "Saves e dados",
        "support": "Suporte",
        "game_folder": "Disco do jogo", "choose_iso": "Escolher imagem do disco (.iso)…",
        "use_default": "Usar a imagem padrão",
        "iso_working": "Conferindo a imagem do disco…", "iso_done": "Disco conferido. Pronto para jogar.",
        "iso_bad": "Este arquivo não é uma imagem de disco de PS2 (.iso).",
        "iso_other": "Esta imagem não é do Digimon World Data Squad americano (NTSC-U, SLUS-21598, v1.00): o disco "
                     "tem %s. Só essa versão funciona com este port.",
        "iso_io": "Não foi possível ler ou gravar: ",
        "gpu": "Placa de vídeo", "version": "Versão", "status": "Situação", "disc": "Disco",
        "ready": "Pronto para jogar", "running": "O jogo está aberto…",
        "no_exe": "Executável não encontrado. Compile o projeto (veja o README).",
        "no_iso": "A imagem escolhida não está mais lá: ",
        "need_files": "O jogo não vem junto. Aponte para a imagem (.iso) do seu próprio disco de Digimon World "
                      "Data Squad (PS2, NTSC-U, SLUS-21598). O jogo lê direto dela; nada é copiado além do "
                      "executável do disco (2,5 MB).",
        "btn_play": "JOGAR", "btn_running": "EM EXECUÇÃO",
        "ended_ok": "O jogo foi fechado.",
        "ended_crash": "O jogo fechou com erro. O log foi guardado em: ",
        "display": "Monitor", "display_auto": "Automático (monitor principal)",
        "display_d": "Em qual monitor o jogo abre, em janela ou em tela cheia. Se o monitor escolhido não "
                     "estiver ligado, o jogo abre no principal.",
        "display_gone": "(desligado)",
        "window": "Janela", "fullscreen": "Tela cheia",
        "fullscreen_d": "Tela cheia sem borda, na resolução da área de trabalho. F11 alterna durante o jogo.",
        "window_d": "Fora da tela cheia, a janela abre do tamanho da resolução interna escolhida acima (em 480p e "
                    "720p, no dobro, para não ficar pequena). Se não couber no monitor, é reduzida mantendo a forma.",
        "vsync": "Sincronização vertical",
        "vsync_d": "Espera o monitor para mostrar cada quadro: tira o \"rasgo\" horizontal da imagem em movimento. "
                   "Desligada, o ritmo vem do áudio, como no PS2. Se o jogo engasgar com ela ligada, desligue.",
        "image": "Imagem",
        "res": "Resolução interna", "res_orig": "480p (original)",
        "res_d": "Altura em que o jogo é desenhado. Use a do seu monitor para a imagem mais nítida; valores altos "
                 "pedem mais da placa de vídeo. O PS2 desenha 448 linhas: o jogo usa o múltiplo delas que chega "
                 "na altura escolhida (720p = 2×, 1080p = 3×, 1440p = 4×, 4K = 5×).",
        "aspect": "Proporção", "aspect_orig": "4:3 (original)",
        "aspect_d": "Em 16:9 ou 21:9 (ultrawide) o cenário 3D aparece mais largo, "
                    "sem esticar. Diálogos, menus, textos e vídeos continuam em 4:3 no meio da tela.",
        "fov": "Campo de visão no ultrawide", "fov_hybrid": "Híbrido — padrão", "fov_max": "Máximo",
        "fov_d": "Os cenários do jogo não foram feitos para uma visão tão "
                 "larga. Híbrido: a cena alarga até o campo de visão do 16:9 e o resto vira zoom (corta um pouco "
                 "em cima e embaixo). Máximo: mostra tudo o que cabe; em alguns lugares aparece o fim do cenário "
                 "nas laterais.",
        "renderer": "API gráfica", "r_vk": "Vulkan — padrão", "r_gl": "OpenGL",
        "renderer_d": "É a forma como o jogo fala com a placa de vídeo. Vulkan e OpenGL desenham a mesma imagem; "
                      "o Vulkan é o mais rápido, principalmente em resolução alta.",
        "api_vk": "Vulkan (padrão) — o mais rápido e o mais testado: foi com ele que o jogo rodou a 60 fps numa "
                  "RTX 5070. Precisa de um driver com Vulkan (NVIDIA, AMD ou Intel dos últimos anos).",
        "api_gl": "OpenGL — reserva para placas ou drivers sem Vulkan. Precisa de OpenGL 4.3 (o jogo desenha com "
                  "shaders de computação). Mais lento em resolução alta e menos testado.",
        "api_note": "Se a API escolhida não estiver disponível, o jogo abre com a outra.",
        "vk_missing": "Vulkan não foi encontrado neste sistema: o jogo vai abrir com OpenGL.",
        "dialog_169": "Caixa de diálogo em 16:9",
        "dialog_169_d": "Em 21:9 a caixa de diálogo vai de ponta a ponta da tela. Ligado, ela fica no meio com a "
                        "largura que teria numa tela 16:9, com o retrato no canto dela.",
        "perf": "Desempenho", "parallel": "Emulação e placa de vídeo em paralelo",
        "parallel_d": "Ligado (padrão), o jogo, a unidade vetorial do PS2 (VU1) e o desenho rodam ao mesmo tempo em "
                      "núcleos diferentes do processador, com folga para manter os 60 quadros por segundo. Desligado, "
                      "tudo roda num núcleo só: a imagem é a mesma, mas esse núcleo trabalha perto do limite e o jogo "
                      "pode ficar lento num processador mais fraco. Deixe ligado; desligue só para testar se a imagem "
                      "falhar ou o jogo travar com o seu driver de vídeo.",
        "title_stats": "FPS na barra de título",
        "title_stats_d": "Mostra no título da janela os quadros por segundo e o uso de processador (CPU) e placa de "
                         "vídeo (GPU). Não aparece em tela cheia.",
        "keyboard": "Teclado como controle 1", "keyboard_d": "Um controle conectado continua funcionando junto.",
        "pad_note": "Qualquer controle que o sistema reconheça (Xbox, PlayStation, Switch Pro, Steam Deck) funciona "
                    "sem configuração: o primeiro é o controle 1 e o segundo, o 2, como as duas portas do PS2. "
                    "No controle de Xbox, A = ✕, B = ○, X = □, Y = △; gatilhos = L2/R2, com pressão.",
        "key": "Tecla",
        "keymap_d": "Clique numa tecla e aperte a nova. Se ela já estiver em outro comando, os dois trocam. "
                    "Esc deixa o comando sem tecla.",
        "keymap_reset": "Restaurar o padrão",
        "quit": "Fechar o jogo", "quit_d": "Em tela cheia não há botão de fechar: use um destes atalhos durante o jogo. "
                                           "O que não foi salvo no jogo é perdido, como ao fechar a janela.",
        "quit_keys": "Atalho do teclado", "quit_keys_d": "As teclas apertadas ao mesmo tempo fecham o jogo na hora.",
        "quit_set": "Definir…", "quit_clear": "Desligar", "quit_off": "Desligado",
        "quit_press": "Aperte a tecla ou a combinação (até 4 teclas) e solte…",
        "quit_pad": "Atalho do controle",
        "quit_pad_d": "Marque de 2 a 4 botões. Segurados juntos por 1 segundo, em qualquer controle, fecham o jogo.",
        "quit_pad_one": "Um botão sozinho não vale como atalho: marque pelo menos dois.",
        "updates": "Atualizações", "upd_check": "Procurar atualização", "upd_install": "Atualizar agora",
        "upd_page": "Abrir a página de download", "upd_notes": "Novidades da versão", "upd_cancel": "Cancelar",
        "upd_auto": "Procurar atualizações ao abrir",
        "upd_auto_d": "Uma consulta ao GitHub quando o launcher abre, no máximo a cada 6 horas. "
                      "Nada é instalado sem você pedir.",
        "upd_checking": "Procurando atualização…", "upd_current": "Você já está na versão mais recente (%s).",
        "upd_available": "Nova versão disponível: %s", "upd_dev": "Versão mais recente publicada: %s.",
        "upd_downloading": "Baixando %s…", "upd_installing": "Instalando %s: o launcher vai fechar e abrir de novo.",
        "upd_manual_d": "Esta instalação (pacote .tar.gz ou código-fonte) não se atualiza sozinha: "
                        "baixe o pacote novo na página do projeto. Saves e opções são mantidos.",
        "upd_self_d": "O launcher baixa o pacote, confere e se reabre na versão nova. Saves e opções são mantidos.",
        "upd_running": "Feche o jogo antes de atualizar.", "upd_cancelled": "Atualização cancelada.",
        "upd_err_net": "Não foi possível falar com o GitHub. Confira a conexão com a internet.",
        "upd_err_rate": "O GitHub limitou as consultas deste endereço por agora. Tente de novo mais tarde.",
        "upd_err_http": "O GitHub respondeu com erro. Tente de novo mais tarde.",
        "upd_err_bad": "Resposta inesperada do GitHub; nada foi instalado.",
        "upd_err_hash": "O arquivo baixado não confere com o do release; nada foi instalado. Tente de novo.",
        "upd_err_write": "Não foi possível gravar a atualização: ",
        "upd_err_noasset": "Esta versão não tem pacote para a sua instalação. Baixe pela página do projeto.",
        "save_folder": "Memory card", "open_folder": "Abrir pasta", "backup": "Fazer backup",
        "export": "Exportar cartão (.ps2)…", "import": "Importar cartão ou backup…",
        "card_d": "Os saves ficam num memory card de 8 MB no formato do PCSX2 (.ps2), no slot 1. Dá para trazer o "
                  "cartão do PCSX2 (Mcd001.ps2) ou levar este para ele.",
        "no_saves": "Nenhum save ainda.", "no_card": "Ainda não há memory card: ele é criado quando o jogo salva.",
        "save_list": "Saves no cartão", "backup_done": "Backup gravado em: ",
        "export_done": "Memory card exportado para: ",
        "import_done": "Memory card importado. O backup do anterior está em: ",
        "import_bad": "Este arquivo não é um memory card de PS2 (.ps2 do PCSX2) nem um backup deste launcher.",
        "import_nogame": "Aviso: este cartão não tem save do Digimon World Data Squad americano (BASLUS-21598).",
        "not_while_running": "Feche o jogo antes de mexer nos saves.",
        "other_save": "outro jogo",
        "slow": "Se o jogo estiver lento",
        "slow_1": "Use a API gráfica Vulkan (Gráficos): o OpenGL é a reserva, mais lento em resolução alta.",
        "slow_2": "Baixe a resolução interna (Gráficos → Imagem). É o que mais alivia a placa de vídeo.",
        "slow_3": "Deixe ligado \"Emulação e placa de vídeo em paralelo\" (Gráficos → Desempenho) e a sincronização vertical desligada.",
        "slow_4": "Continua lento? Jogue um pouco na área lenta, feche o jogo e gere o relatório abaixo: o log anota a "
                  "cada 5 segundos os quadros por segundo e onde o tempo foi gasto.",
        "logs": "Logs", "open_logs": "Abrir pasta de logs", "report": "Gerar relatório",
        "report_d": "Junta versão, sistema, processador, placa de vídeo, opções, um resumo dos quadros por segundo e "
                    "o fim do último log em um arquivo de texto, sem o nome da sua pasta pessoal. Nenhum arquivo do "
                    "jogo entra.",
        "report_done": "Relatório gravado em: ", "no_log": "Ainda não há log: jogue uma vez pelo launcher.",
        "bug": "Relatar um problema",
        "bug_d": "Achou um erro? O botão abre no navegador um relato novo na página do projeto no GitHub, já com os "
                 "dados do seu computador, e grava um arquivo .zip com o relatório e o log do jogo.\n"
                 "1. Descreva o que aconteceu e como repetir.\n"
                 "2. Arraste o arquivo .zip da pasta que o launcher abriu para dentro da caixa de texto do relato "
                 "(ou clique na barra embaixo dela e escolha o arquivo). Sem o log quase nunca dá para achar a causa.\n"
                 "3. Confira e envie com a sua conta do GitHub. Nada é enviado sozinho.",
        "bug_done": "Relato aberto no navegador. Antes de enviar, arraste para a caixa de texto dele o arquivo: ",
        "bug_title": "[Bug] ",
        "bug_what": "### O que aconteceu\n(descreva o problema e em que parte do jogo)",
        "bug_steps": "### Como repetir\n(o que você fez antes de acontecer)",
        "bug_machine": "### Computador e opções",
        "bug_attach": "> **Antes de enviar, anexe o log:** arraste o arquivo `%s` para dentro desta caixa de texto. "
                      "Ele está na pasta de logs que o launcher acabou de abrir. Também dá para clicar na barra "
                      "embaixo da caixa e escolher o arquivo. Espere o nome dele aparecer no texto e só então envie.",
        "bug_full": "### Log\n(o arquivo `%s` arrastado aparece aqui)",
        "language": "Idioma do launcher", "l_auto": "Automático", "freeze_tip":
            "Se o jogo travar, espere uns 10 segundos antes de fechar: o log registra onde ele parou.",
    },
    "en": {
        "missing_short": "The disc image is missing. Choose the .iso of your Digimon World Data Squad above.",
        "play": "Play", "graphics": "Graphics", "controls": "Controls", "saves": "Saves & data",
        "support": "Support",
        "game_folder": "Game disc", "choose_iso": "Choose disc image (.iso)…",
        "use_default": "Use the default image",
        "iso_working": "Checking the disc image…", "iso_done": "Disc checked. Ready to play.",
        "iso_bad": "This file is not a PS2 disc image (.iso).",
        "iso_other": "This image is not the US Digimon World Data Squad (NTSC-U, SLUS-21598, v1.00): the disc "
                     "holds %s. Only that version works with this port.",
        "iso_io": "Could not read or write: ",
        "gpu": "Graphics card", "version": "Version", "status": "Status", "disc": "Disc",
        "ready": "Ready to play", "running": "The game is running…",
        "no_exe": "Executable not found. Build the project (see the README).",
        "no_iso": "The chosen image is no longer there: ",
        "need_files": "The game is not included. Point to the image (.iso) of your own Digimon World Data Squad "
                      "disc (PS2, NTSC-U, SLUS-21598). The game reads straight from it; nothing is copied but the "
                      "disc's executable (2.5 MB).",
        "btn_play": "PLAY", "btn_running": "RUNNING",
        "ended_ok": "The game was closed.",
        "ended_crash": "The game closed with an error. The log was kept at: ",
        "display": "Display", "display_auto": "Automatic (primary display)",
        "display_d": "Which display the game opens on, windowed or fullscreen. If the chosen display is not "
                     "connected, the game opens on the primary one.",
        "display_gone": "(disconnected)",
        "window": "Window", "fullscreen": "Fullscreen",
        "fullscreen_d": "Borderless fullscreen at the desktop resolution. F11 toggles it while playing.",
        "window_d": "Outside fullscreen, the window opens at the internal resolution chosen above (doubled at 480p "
                    "and 720p, so it is not tiny). If it does not fit the display it is shrunk, keeping its shape.",
        "vsync": "Vertical sync",
        "vsync_d": "Waits for the display before showing each frame: removes the horizontal \"tear\" in moving "
                   "pictures. When off, the audio sets the pace, as on the PS2. If the game stutters with it on, "
                   "turn it off.",
        "image": "Picture",
        "res": "Internal resolution", "res_orig": "480p (original)",
        "res_d": "The height the game is drawn at. Use your display's for the sharpest picture; high values ask "
                 "more of the graphics card. The PS2 draws 448 lines: the game uses the multiple of them that "
                 "reaches the chosen height (720p = 2×, 1080p = 3×, 1440p = 4×, 4K = 5×).",
        "aspect": "Aspect ratio", "aspect_orig": "4:3 (original)",
        "aspect_d": "At 16:9 or 21:9 (ultrawide) the 3D scenery gets wider, "
                    "without stretching. Dialogue, menus, text and movies stay 4:3 in the middle of the screen.",
        "fov": "Ultrawide field of view", "fov_hybrid": "Hybrid — default", "fov_max": "Maximum",
        "fov_d": "The game's scenery was not built for such a wide "
                 "view. Hybrid: the scene widens up to the 16:9 field of view and the rest becomes zoom (a little "
                 "is cut at the top and bottom). Maximum: shows everything that fits; in some places the end of "
                 "the scenery shows at the sides.",
        "renderer": "Graphics API", "r_vk": "Vulkan — default", "r_gl": "OpenGL",
        "renderer_d": "This is how the game talks to your graphics card. Vulkan and OpenGL draw the same picture; "
                      "Vulkan is the faster one, mostly at high resolutions.",
        "api_vk": "Vulkan (default) — the fastest and most tested: the game ran at 60 fps with it on an RTX 5070. "
                  "Needs a driver with Vulkan (NVIDIA, AMD or Intel from recent years).",
        "api_gl": "OpenGL — a fallback for cards or drivers without Vulkan. Needs OpenGL 4.3 (the game draws with "
                  "compute shaders). Slower at high resolutions and less tested.",
        "api_note": "If the chosen API is unavailable, the game starts with the other.",
        "vk_missing": "Vulkan was not found on this system: the game will start with OpenGL.",
        "dialog_169": "Dialogue box at 16:9",
        "dialog_169_d": "At 21:9 the dialogue box goes from edge to edge of the screen. On, it stays in the middle "
                        "as wide as it would be on a 16:9 screen, with the portrait at its corner.",
        "perf": "Performance", "parallel": "Emulation and graphics card in parallel",
        "parallel_d": "On (default), the game, the PS2's vector unit (VU1) and drawing run at the same time on "
                      "different processor cores, with headroom to hold 60 frames per second. Off, everything runs "
                      "on a single core: the picture is the same, but that core works close to its limit and the "
                      "game may slow down on a weaker processor. Leave it on; turn it off only as a test if the "
                      "picture breaks or the game hangs with your graphics driver.",
        "title_stats": "FPS in the title bar",
        "title_stats_d": "Shows frames per second and processor (CPU) and graphics card (GPU) use in the window "
                         "title. Not visible in fullscreen.",
        "keyboard": "Keyboard as controller 1", "keyboard_d": "A connected controller keeps working alongside it.",
        "pad_note": "Any controller the system recognizes (Xbox, PlayStation, Switch Pro, Steam Deck) works with no "
                    "setup: the first is controller 1 and the second, controller 2, like the PS2's two ports. "
                    "On an Xbox controller, A = ✕, B = ○, X = □, Y = △; triggers = L2/R2, pressure included.",
        "key": "Key",
        "keymap_d": "Click a key and press the new one. If it is already on another control, the two swap. "
                    "Esc leaves the control without a key.",
        "keymap_reset": "Restore defaults",
        "quit": "Quit the game", "quit_d": "Fullscreen has no close button: use one of these shortcuts while playing. "
                                           "Anything not saved in the game is lost, as when closing the window.",
        "quit_keys": "Keyboard shortcut", "quit_keys_d": "The keys pressed together quit the game at once.",
        "quit_set": "Set…", "quit_clear": "Turn off", "quit_off": "Off",
        "quit_press": "Press the key or combination (up to 4 keys) and release…",
        "quit_pad": "Controller shortcut",
        "quit_pad_d": "Tick 2 to 4 buttons. Held together for 1 second, on any controller, they quit the game.",
        "quit_pad_one": "A single button is not accepted as a shortcut: tick at least two.",
        "updates": "Updates", "upd_check": "Check for updates", "upd_install": "Update now",
        "upd_page": "Open the download page", "upd_notes": "What's new", "upd_cancel": "Cancel",
        "upd_auto": "Check for updates on start",
        "upd_auto_d": "One request to GitHub when the launcher opens, at most every 6 hours. "
                      "Nothing is installed unless you ask.",
        "upd_checking": "Checking for updates…", "upd_current": "You already have the latest version (%s).",
        "upd_available": "New version available: %s", "upd_dev": "Latest published version: %s.",
        "upd_downloading": "Downloading %s…", "upd_installing": "Installing %s: the launcher will close and open again.",
        "upd_manual_d": "This install (.tar.gz package or source code) does not update itself: "
                        "download the new package from the project page. Saves and options are kept.",
        "upd_self_d": "The launcher downloads the package, verifies it and reopens on the new version. "
                      "Saves and options are kept.",
        "upd_running": "Close the game before updating.", "upd_cancelled": "Update cancelled.",
        "upd_err_net": "Could not reach GitHub. Check your internet connection.",
        "upd_err_rate": "GitHub is limiting requests from this address for now. Try again later.",
        "upd_err_http": "GitHub answered with an error. Try again later.",
        "upd_err_bad": "Unexpected answer from GitHub; nothing was installed.",
        "upd_err_hash": "The downloaded file does not match the release; nothing was installed. Try again.",
        "upd_err_write": "Could not write the update: ",
        "upd_err_noasset": "This version has no package for your install. Download it from the project page.",
        "save_folder": "Memory card", "open_folder": "Open folder", "backup": "Back up",
        "export": "Export card (.ps2)…", "import": "Import card or backup…",
        "card_d": "Saves live on an 8 MB memory card in PCSX2's format (.ps2), in slot 1. You can bring your "
                  "PCSX2 card (Mcd001.ps2) here or take this one there.",
        "no_saves": "No saves yet.", "no_card": "No memory card yet: it is created when the game saves.",
        "save_list": "Saves on the card", "backup_done": "Backup written to: ",
        "export_done": "Memory card exported to: ",
        "import_done": "Memory card imported. The previous one was backed up to: ",
        "import_bad": "This file is neither a PS2 memory card (PCSX2 .ps2) nor a backup from this launcher.",
        "import_nogame": "Note: this card has no save of the US Digimon World Data Squad (BASLUS-21598).",
        "not_while_running": "Close the game before touching the saves.",
        "other_save": "another game",
        "slow": "If the game is slow",
        "slow_1": "Use the Vulkan graphics API (Graphics): OpenGL is the fallback, slower at high resolutions.",
        "slow_2": "Lower the internal resolution (Graphics → Picture). It is what relieves the graphics card the most.",
        "slow_3": "Keep \"Emulation and graphics card in parallel\" on (Graphics → Performance) and vertical sync off.",
        "slow_4": "Still slow? Play a little in the slow area, close the game and create the report below: every 5 "
                  "seconds the log records the frames per second and where the time went.",
        "logs": "Logs", "open_logs": "Open log folder", "report": "Create report",
        "report_d": "Collects version, system, processor, graphics card, options, a frames-per-second summary and "
                    "the end of the last log into a text file, without your home folder's name. No game file is "
                    "included.",
        "report_done": "Report written to: ", "no_log": "No log yet: play once through the launcher.",
        "bug": "Report a problem",
        "bug_d": "Found a bug? The button opens a new report on the project's GitHub page in your browser, already "
                 "holding your computer's details, and writes a .zip file with the report and the game's log.\n"
                 "1. Describe what happened and how to repeat it.\n"
                 "2. Drag the .zip file from the folder the launcher opened into the report's text box (or click "
                 "the bar under it and pick the file). Without the log the cause can rarely be found.\n"
                 "3. Check it and send it with your GitHub account. Nothing is sent on its own.",
        "bug_done": "Report opened in the browser. Before sending, drag this file into its text box: ",
        "bug_title": "[Bug] ",
        "bug_what": "### What happened\n(describe the problem and where in the game)",
        "bug_steps": "### How to repeat it\n(what you did before it happened)",
        "bug_machine": "### Computer and options",
        "bug_attach": "> **Before sending, attach the log:** drag the file `%s` into this text box. It is in the "
                      "log folder the launcher has just opened. You can also click the bar under the box and "
                      "pick the file. Wait for its name to show up in the text, then send.",
        "bug_full": "### Log\n(the dragged file `%s` shows up here)",
        "language": "Launcher language", "l_auto": "Automatic", "freeze_tip":
            "If the game freezes, wait about 10 seconds before closing: the log records where it stopped.",
    },
}


def scrub(text: str) -> str:
    home = str(Path.home())
    return text.replace(home, "~") if home and home != "/" else text


def wine_path(p) -> str:
    """Caminho do Linux como o programa de Windows vê no Wine (unidade Z:)."""
    return "Z:" + str(Path(p).resolve()).replace("/", "\\")


class Backend(QObject):
    changed = Signal()
    langChanged = Signal()
    runningChanged = Signal()
    message = Signal(str)

    def __init__(self):
        super().__init__()
        self.cfg_path = DATA / "config" / "launcher.json"
        self.cfg = dict(DEFAULTS)
        try:
            saved = json.loads(self.cfg_path.read_text())
            saved = saved if isinstance(saved, dict) else {}
        except (OSError, ValueError):
            saved = {}
        self.cfg.update({k: v for k, v in saved.items() if k in DEFAULTS})
        if "scale" in saved and "res" not in saved:     # "scale" do pacote de teste v0.1.0-teste
            self.cfg["res"] = {1: 480, 2: 720, 3: 1080}.get(saved["scale"], 480)
        if self.cfg["res"] not in RES_SCALE:
            self.cfg["res"] = 480
        if self.cfg["aspect"] not in ASPECTS:
            self.cfg["aspect"] = "4:3"
        if self.cfg["fov"] not in ("hybrid", "max"):
            self.cfg["fov"] = "hybrid"
        if self.cfg["renderer"] not in ("vulkan", "opengl"):
            self.cfg["renderer"] = "vulkan"
        for k in COMBO_KEYS:
            self.cfg[k] = clean_combo(self.cfg[k], key_valid)
        for k in COMBO_PADS:
            self.cfg[k] = clean_combo(self.cfg[k], dict(PAD_BUTTONS).__contains__)
        for k in ("fullscreen", "vsync", "title_stats", "keyboard", "check_updates", "parallel", "dialog_169"):
            self.cfg[k] = bool(self.cfg[k])
        for k in ("display", "iso"):
            if not isinstance(self.cfg[k], str):
                self.cfg[k] = ""
        km = self.cfg["keymap"] if isinstance(self.cfg["keymap"], dict) else {}
        self.cfg["keymap"] = {c: k for c, k in km.items()
                              if c in KEYMAP_DEFAULT and isinstance(k, str) and (k == "" or key_valid(k))
                              and k != KEYMAP_DEFAULT[c]}
        self._vulkan = self._detect_vulkan()
        self._upd_kind = updater.install_kind(FROZEN, PACKAGED, APP)
        self._upd = {"state": "idle", "tag": "", "page": updater.RELEASES_PAGE, "progress": 0.0, "err": ""}
        self._upd_busy = False
        self._upd_cancel = False
        self._updDone.connect(self._upd_finished)
        self._updProgress.connect(self._upd_set_progress)
        self._upd_load_cache()
        self.proc = None
        self.last_log = None
        self._gpu = self._detect_gpu()

    # ── caminhos ────────────────────────────────────────────────────────────
    def exe(self):
        if WINE:
            return WINE_EXE if WINE_EXE.is_file() and shutil.which("wine") else None
        for p in (APP / EXE_NAME, APP / "build" / EXE_NAME):
            if p.is_file() and os.access(p, os.X_OK):
                return p
        return None

    def iso_path(self) -> Path:
        return Path(self.cfg["iso"]) if self.cfg["iso"] else DATA / "game_data" / "dwds.iso"

    def boot_path(self) -> Path:
        return DATA / "game_data" / ps2iso.BOOT

    def save_dir(self) -> Path:
        return ROOT / "build-win" / "save_data" if WINE else DATA / "save_data"

    def card_path(self) -> Path:
        return self.save_dir() / CARD_NAME

    def log_dir(self) -> Path:
        return DATA / "logs"

    def _arg_path(self, p) -> str:
        return wine_path(p) if WINE else str(p)

    def command(self) -> list:
        """Programa e argumentos que iniciam o jogo."""
        cmd = [str(self.exe()), self._arg_path(self.boot_path()), "--disc", self._arg_path(self.iso_path()),
               "--window", "--memcard", self._arg_path(self.card_path())]
        if self.cfg["fullscreen"]:
            cmd.append("--fullscreen")
        return ["wine"] + cmd if WINE else cmd

    def disc_problem(self) -> str:
        """"" se o disco está pronto; senão, o texto do que falta."""
        t = STR[self._lang()]
        iso = self.iso_path()
        if not iso.is_file():
            return t["no_iso"] + scrub(str(iso)) if self.cfg["iso"] else t["missing_short"]
        if not ps2iso.boot_ok(self.boot_path()):
            return t["missing_short"]
        return ""

    # ── detecção ────────────────────────────────────────────────────────────
    @staticmethod
    def _win_reg(key: str, value: str) -> str:
        """Um valor de texto do registro (HKLM); "" se não existir."""
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as k:
                return str(winreg.QueryValueEx(k, value)[0]).strip()
        except (OSError, ImportError):
            return ""

    @staticmethod
    def _detect_gpu() -> str:
        if WIN:
            # Adaptadores de vídeo instalados; o "básico" da Microsoft só se não houver outro.
            base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
            names = [Backend._win_reg(base + "\\%04d" % i, "DriverDesc") for i in range(8)]
            names = [n for n in names if n]
            real = [n for n in names if "Microsoft" not in n]
            return (real or names or ["—"])[0]
        for cmd, rx in ((["glxinfo", "-B"], r"OpenGL renderer string:\s*(.+)"),
                        (["vulkaninfo", "--summary"], r"deviceName\s*=\s*(.+)"),
                        (["lspci"], r"(?:VGA compatible controller|3D controller):\s*(.+)")):
            try:
                out = subprocess.run(cmd, capture_output=True, text=True, timeout=4).stdout
            except (OSError, subprocess.SubprocessError):
                continue
            m = re.search(rx, out)
            if m:
                return m.group(1).strip()
        return "—"

    @staticmethod
    def _detect_vulkan() -> bool:
        """O sistema tem o carregador do Vulkan (o jogo desenha só com ele)."""
        try:
            import ctypes
            ctypes.WinDLL("vulkan-1.dll") if WIN else ctypes.CDLL("libvulkan.so.1")
            return True
        except (OSError, AttributeError):
            return WINE                         # no --wine quem carrega é o Wine

    def _save(self):
        self.cfg_path.parent.mkdir(parents=True, exist_ok=True)
        self.cfg_path.write_text(json.dumps(self.cfg, indent=2) + "\n")

    def _lang(self) -> str:
        if self.cfg["lang"] in STR:
            return self.cfg["lang"]
        loc = (os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG")
               or (locale.getlocale()[0] or ""))
        # No Windows o Python devolve "Portuguese_Brazil"; o Qt, "pt_BR" em todo sistema.
        loc = loc.lower()
        return "pt" if loc.startswith("pt") or loc.startswith("portuguese") else "en"

    # ── propriedades para o QML ─────────────────────────────────────────────
    @Property("QVariantMap", notify=langChanged)
    def t(self):
        return STR[self._lang()]

    @Property(str, constant=True)
    def gpu(self):
        return self._gpu

    @Property(bool, constant=True)
    def vulkanAvailable(self):
        return self._vulkan

    @Property(str, constant=True)
    def version(self):
        try:
            return (HERE / "VERSION").read_text().strip()
        except OSError:
            return "dev"

    @Property(str, notify=changed)
    def isoPath(self):
        return scrub(str(self.iso_path()))      # só para exibir

    @Property(str, notify=changed)
    def saveDir(self):
        return scrub(str(self.card_path()))

    @Property(bool, notify=changed)
    def canPlay(self):
        return self.exe() is not None and not self.disc_problem()

    @Property(str, notify=changed)
    def statusText(self):
        if self.exe() is None:
            return STR[self._lang()]["no_exe"]
        return self.disc_problem() or STR[self._lang()]["ready"]

    @Property(bool, notify=runningChanged)
    def running(self):
        return self.proc is not None

    @Property(bool, notify=changed)
    def hasCard(self):
        return self.card_path().is_file()

    @Property("QVariantList", notify=changed)
    def saves(self):
        try:
            return ps2mc.saves(self.card_path().read_bytes())
        except (OSError, ps2mc.CardError, ValueError, IndexError):
            return []

    @Slot(str, result="QVariant")
    def opt(self, key):
        return self.cfg.get(key)

    @Slot(str, "QVariant")
    def setOpt(self, key, value):
        if key not in DEFAULTS or self.cfg.get(key) == value:
            return
        self.cfg[key] = value
        self._rev = getattr(self, "_rev", 0) + 1
        self._save()
        if key == "lang":
            self.langChanged.emit()
        self.changed.emit()

    # ── monitor ─────────────────────────────────────────────────────────────
    @staticmethod
    def _screens() -> list:
        app = QGuiApplication.instance()
        return list(app.screens()) if app else []

    @Slot(result="QVariantList")
    def displays(self):
        """Monitores ligados agora: [{name, label}], na ordem do sistema."""
        out = []
        for i, s in enumerate(self._screens()):
            g, r = s.geometry(), s.devicePixelRatio()
            model = " ".join(x for x in (s.manufacturer(), s.model()) if x).strip()
            out.append({"name": s.name(),
                        "label": "%d: %s (%d×%d)" % (i + 1, model if model and model != s.name()
                                                     else s.name(), round(g.width() * r), round(g.height() * r))})
        return out

    def _display_env(self) -> dict:
        """Pista para o runner achar o monitor (PS2_DISPLAY_RANK).

        O Qt daqui e o SDL do jogo não combinam em nome nem em numeração; o que
        os dois veem igual é a disposição dos monitores. Vai a posição na ordem
        esquerda->direita, cima->baixo, e o total (se mudou, o runner usa o principal)."""
        name, screens = self.cfg["display"], self._screens()
        geo = [s.geometry() for s in screens]
        for i, s in enumerate(screens):
            if name and s.name() == name:
                order = sorted(range(len(geo)), key=lambda j: (geo[j].x(), geo[j].y(), j))
                return {"PS2_DISPLAY_RANK": "%d/%d" % (order.index(i), len(geo))}
        return {}                       # automático, ou o monitor escolhido não está ligado

    # ── atalhos e teclas ────────────────────────────────────────────────────
    @Slot(int, result=str)
    def keyName(self, key):
        """Tecla do Qt -> nome que o runner entende; "" se não serve."""
        if key in KEY_NAMES:
            return KEY_NAMES[key]
        if int(Qt.Key_A) <= key <= int(Qt.Key_Z) or int(Qt.Key_0) <= key <= int(Qt.Key_9):
            return chr(key).lower()
        if int(Qt.Key_F1) <= key <= int(Qt.Key_F12):
            return "f%d" % (key - int(Qt.Key_F1) + 1)
        return ""

    @Slot("QVariantList", result=str)
    def keysLabel(self, names):
        return " + ".join(key_label(str(n)) for n in names)

    def _keymap(self) -> dict:
        return dict(KEYMAP_DEFAULT, **self.cfg["keymap"])

    @Slot(result="QVariantList")
    def keymapRows(self):
        km = self._keymap()
        return [{"control": c, "label": lb, "key": key_label(km[c]), "changed": km[c] != KEYMAP_DEFAULT[c]}
                for c, lb, _ in KEYMAP_ROWS]

    @Slot(str, str)
    def setKeymap(self, control, name):
        """Põe a tecla `name` no comando ("" = nenhuma); se ela já era de outro, os dois trocam."""
        if control not in KEYMAP_DEFAULT or not (name == "" or key_valid(name)):
            return
        km = self._keymap()
        if name:
            for other, k in km.items():
                if k == name and other != control:
                    km[other] = km[control]
        km[control] = name
        self.setOpt("keymap", {c: k for c, k in km.items() if k != KEYMAP_DEFAULT[c]})

    @Slot()
    def resetKeymap(self):
        self.setOpt("keymap", {})

    @Slot(str, "QVariantList")
    def setComboKeys(self, opt, names):
        if opt not in COMBO_KEYS:
            return
        names = [str(n) for n in names if key_valid(str(n))]
        names = list(dict.fromkeys(names))[:QUIT_MAX]
        names.sort(key=lambda n: KEY_MODS.index(n) if n in KEY_MODS else len(KEY_MODS))     # Ctrl + Q, não Q + Ctrl
        self.setOpt(opt, "+".join(names))

    @Property(int, notify=changed)
    def rev(self):
        """Muda a cada opção gravada: o QML refaz o que lê por função (comboLabel...)."""
        return getattr(self, "_rev", 0)

    @Slot(str, result=str)
    def comboLabel(self, opt):
        k = self.cfg.get(opt, "") if opt in COMBO_KEYS else ""
        return self.keysLabel(k.split("+")) if k else STR[self._lang()]["quit_off"]

    @Slot(str, result="QVariantList")
    def padButtons(self, opt):
        on = self.cfg.get(opt, "").split("+") if opt in COMBO_PADS else []
        return [{"name": n, "label": lb, "on": n in on} for n, lb in PAD_BUTTONS]

    @Slot(str, result=int)
    def padCount(self, opt):
        return len([n for n in self.cfg.get(opt, "").split("+") if n]) if opt in COMBO_PADS else 0

    @Slot(str, str)
    def togglePad(self, opt, name):
        if opt not in COMBO_PADS:
            return
        on = [n for n in self.cfg[opt].split("+") if n]
        if name in on:
            on.remove(name)
        elif name in dict(PAD_BUTTONS) and len(on) < QUIT_MAX:
            on.append(name)
        self.setOpt(opt, "+".join(n for n, _ in PAD_BUTTONS if n in on))

    # ── atualização (launcher/updater.py) ───────────────────────────────────
    updChanged = Signal()
    _updDone = Signal(str, object)
    _updProgress = Signal(float)

    def _upd_cache_path(self) -> Path:
        return DATA / "config" / "update.json"

    def _upd_load_cache(self):
        """A última resposta do GitHub: mostra "nova versão" sem consultar de novo."""
        self._upd_checked = 0.0
        try:
            c = json.loads(self._upd_cache_path().read_text())
            self._upd_checked = float(c.get("checked") or 0)
            tag = str(c.get("tag") or "")
        except (OSError, ValueError, TypeError, AttributeError):
            return
        if updater.is_newer(tag, self.version):
            self._upd.update(state="available", tag=tag, page=updater.RELEASES_PAGE)

    def _upd_api(self) -> str:
        # Só para os testes, e só para um servidor nesta mesma máquina.
        api = os.environ.get("DWDS_UPDATE_API", "")
        return api if api.startswith("http://127.0.0.1:") else ""

    @Property(str, notify=updChanged)
    def updateState(self):
        return self._upd["state"]

    @Property(float, notify=updChanged)
    def updateProgress(self):
        return self._upd["progress"]

    @Property(bool, constant=True)
    def updateSelf(self):
        """Esta instalação se atualiza sozinha (AppImage, .zip de Windows)."""
        return self._upd_kind != "manual"

    @Property(str, notify=updChanged)
    def updateText(self):
        t, u = STR[self._lang()], self._upd
        st = u["state"]
        if st == "error":
            return u["err"]
        if st == "available" and updater.parse_version(self.version) is None:
            return t["upd_dev"] % u["tag"]
        if st in ("current", "available", "downloading", "installing"):
            text = t["upd_" + st] % (self.version if st == "current" else u["tag"])
            return text + ("  %d%%" % round(u["progress"] * 100) if st == "downloading" else "")
        return t["upd_checking"] if st == "checking" else ""

    def _upd_set(self, **kw):
        self._upd.update(kw)
        self.updChanged.emit()

    def _upd_set_progress(self, v):
        if self._upd["state"] == "downloading":
            self._upd_set(progress=v)

    def _upd_error(self, e) -> str:
        t = STR[self._lang()]
        text = t.get("upd_err_" + e.code, t["upd_err_bad"])
        return text + scrub(e.detail) if e.code == "write" else text

    def autoCheckUpdate(self):
        """Ao abrir: só no pacote, com a opção ligada e se a última consulta é antiga."""
        if (PACKAGED and self.cfg["check_updates"] and updater.parse_version(self.version)
                and time.time() - self._upd_checked >= UPDATE_EVERY):
            self.checkUpdate()

    @Slot()
    def checkUpdate(self):
        if self._upd_busy:
            return
        import threading
        self._upd_busy = True
        self._upd_set(state="checking", err="")
        kind, api = self._upd_kind, self._upd_api()

        def work():
            try:
                self._updDone.emit("checked", updater.check(kind, api))
            except updater.UpdateError as e:
                self._updDone.emit("error", e)
        threading.Thread(target=work, daemon=True).start()

    @Slot()
    def installUpdate(self):
        """Baixa, confere e instala; no fim o launcher fecha e o novo abre."""
        t = STR[self._lang()]
        if self._upd_busy:
            return
        if self.proc is not None:
            self.message.emit(t["upd_running"])
            return
        if self._upd_kind == "manual":
            self.openUpdatePage()
            return
        import threading
        self._upd_busy, self._upd_cancel = True, False
        self._upd_set(state="downloading", progress=0.0, err="")
        kind, api, version = self._upd_kind, self._upd_api(), self.version
        current = Path(os.path.realpath(os.environ.get("APPIMAGE") or "."))

        def work():
            try:
                rel = updater.check(kind, api)
                if not rel.asset_name:
                    raise updater.UpdateError("noasset")
                if not updater.is_newer(rel.tag, version):
                    self._updDone.emit("checked", rel)
                    return
                self._updDone.emit("tag", rel)
                cancelled = lambda: self._upd_cancel        # noqa: E731
                if kind == "appimage":
                    got = updater.download(rel, current.parent / (".dwds-update-" + rel.asset_name),
                                           self._updProgress.emit, cancelled)
                    self._updDone.emit("installing", rel)
                    self._updDone.emit("appimage", updater.apply_appimage(got, current, version, rel.tag))
                else:
                    work_dir = DATA / "update"
                    got = updater.download(rel, work_dir / rel.asset_name, self._updProgress.emit, cancelled)
                    self._updDone.emit("installing", rel)
                    root = updater.stage_windows(got, work_dir / "new")
                    got.unlink(missing_ok=True)
                    self._updDone.emit("windows", root)
            except updater.Cancelled:
                self._updDone.emit("cancelled", None)
            except updater.UpdateError as e:
                self._updDone.emit("error", e)
        threading.Thread(target=work, daemon=True).start()

    @Slot()
    def cancelUpdate(self):
        self._upd_cancel = True

    @Slot()
    def openUpdatePage(self):
        QDesktopServices.openUrl(QUrl(self._upd["page"] or updater.RELEASES_PAGE))

    def _upd_finished(self, what, arg):
        t = STR[self._lang()]
        if what == "tag":                   # o download vai começar: já se sabe a versão
            self._upd_set(tag=arg.tag, page=arg.page or updater.RELEASES_PAGE)
            return
        if what == "installing":
            self._upd_set(state="installing", progress=1.0)
            return
        self._upd_busy = False
        if what == "checked":
            self._upd_checked = time.time()
            try:
                self._upd_cache_path().parent.mkdir(parents=True, exist_ok=True)
                self._upd_cache_path().write_text(json.dumps({"checked": self._upd_checked, "tag": arg.tag}) + "\n")
            except OSError:
                pass
            newer = updater.is_newer(arg.tag, self.version) or updater.parse_version(self.version) is None
            self._upd_set(state="available" if newer else "current", tag=arg.tag,
                          page=arg.page or updater.RELEASES_PAGE)
        elif what == "error":
            self._upd_set(state="error", err=self._upd_error(arg))
        elif what == "cancelled":
            self._upd_set(state="available")
            self.message.emit(t["upd_cancelled"])
        elif what == "appimage":
            updater.relaunch_appimage(arg)
            QGuiApplication.quit()
        elif what == "windows":
            try:
                updater.start_windows_install(arg, APP.parent, os.getpid())
            except OSError as e:
                self._upd_set(state="error", err=t["upd_err_write"] + scrub(str(e)))
                return
            QGuiApplication.quit()

    # ── imagem de disco ─────────────────────────────────────────────────────
    isoChanged = Signal()
    _isoDone = Signal(str, str)

    @Property(bool, notify=isoChanged)
    def importing(self):
        return getattr(self, "_importing", False)

    @Slot(QUrl)
    def chooseIso(self, url):
        self._use_iso(url.toLocalFile())

    @Slot()
    def resetIso(self):
        self._use_iso("")

    def _use_iso(self, path: str):
        """Confere a imagem (SYSTEM.CNF e SHA-1 do executável) e extrai o SLUS_215.98."""
        if self.importing or self.proc is not None:
            return
        import threading
        self._importing = True
        self.isoChanged.emit()
        src = Path(path) if path else DATA / "game_data" / "dwds.iso"

        def work():
            t = STR[self._lang()]
            msg = ""
            try:
                info = ps2iso.inspect(src)
                if info["ok"]:
                    ps2iso.extract_boot(src, self.boot_path().parent)
                else:
                    msg = t["iso_other"] % info["boot"]
            except ps2iso.IsoError as e:
                msg = t["iso_io"] + e.detail if e.code == "io" else t["iso_bad"]
            self._isoDone.emit(path, msg)
        if not getattr(self, "_iso_wired", False):
            self._isoDone.connect(self._iso_finished)
            self._iso_wired = True
        threading.Thread(target=work, daemon=True).start()

    def _iso_finished(self, path, err):
        self._importing = False
        self.isoChanged.emit()
        if err:
            self.message.emit(err)
            return
        self.cfg["iso"] = path
        self._save()
        self.changed.emit()
        self.message.emit(STR[self._lang()]["iso_done"])

    @Slot(str)
    def openFolder(self, which):
        d = {"saves": self.save_dir(), "logs": self.log_dir()}.get(which)
        if d:
            d.mkdir(parents=True, exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(d)))

    # ── jogar ───────────────────────────────────────────────────────────────
    def game_env(self) -> dict:
        env = dict(os.environ)
        c = self.cfg
        for k in ("PS2_DISPLAY_RANK", "PS2_DISPLAY", "PS2_KEYMAP", "PS2_VSYNC", "PS2_ONE_THREAD"):
            env.pop(k, None)
        env.update(self._display_env())
        env["PS2_WINDOW_TITLE"] = GAME_TITLE
        env["PS2_TITLE_STATS"] = "1" if c["title_stats"] else "0"
        # API: se o Vulkan não existe aqui, o jogo abre com OpenGL (como no DW4).
        env["PS2_GPU_BACKEND"] = "gl" if c["renderer"] == "opengl" or not self._vulkan else "vulkan"
        env["PS2_SCALE"] = str(RES_SCALE[int(c["res"])])
        # Janela do tamanho da resolução interna (o runner reduz se não couber); 480p e 720p abrem no dobro.
        h = int(c["res"]) * (2 if int(c["res"]) < 1080 else 1)
        aw, ah = (int(x) for x in c["aspect"].split(":"))
        env["PS2_WINDOW_SIZE"] = "%dx%d" % (round(h * aw / ah), h)
        env["PS2_ASPECT"] = c["aspect"]
        env["DWDS_WS_FOV"] = c["fov"]
        env["DWDS_WS_DIALOG"] = "16:9" if c["dialog_169"] else "full"
        if not c["parallel"]:
            env["PS2_ONE_THREAD"] = "1"
        if c["vsync"]:
            env["PS2_VSYNC"] = "1"
        env["PS2_KEYBOARD"] = "1" if c["keyboard"] else "0"
        if c["keymap"]:
            env["PS2_KEYMAP"] = ";".join("%s=%s" % (ctl, k) for ctl, k in c["keymap"].items())
        env["PS2_QUIT_KEYS"] = c["quit_keys"]
        env["PS2_QUIT_PAD"] = c["quit_pad"] if c["quit_pad"].count("+") >= 1 else ""
        # O launcher congelado roda com o LD_LIBRARY_PATH do PyInstaller (Qt etc.);
        # o jogo não pode herdar isso: volta ao valor original do usuário.
        if FROZEN:
            orig = env.pop("LD_LIBRARY_PATH_ORIG", None)
            if orig is not None:
                env["LD_LIBRARY_PATH"] = orig
            else:
                env.pop("LD_LIBRARY_PATH", None)
        if WINE:
            env.setdefault("WINEPREFIX", str(WINE_PREFIX))
            env.setdefault("WINEDEBUG", "-all")
            env.setdefault("WINEDLLOVERRIDES", "mscoree,mshtml=")
        lib = APP / "lib"                       # pacote de Linux: SDL2 embutida
        if lib.is_dir():
            env["LD_LIBRARY_PATH"] = str(lib) + (":" + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else "")
        return env

    def _new_log(self) -> Path:
        d = self.log_dir()
        d.mkdir(parents=True, exist_ok=True)
        old = sorted(d.glob("run-*.log"))
        for p in old[:max(0, len(old) - (KEEP_LOGS - 1))]:
            p.unlink(missing_ok=True)
        return d / time.strftime("run-%Y%m%d-%H%M%S.log")

    def _config_header(self) -> str:
        c = self.cfg
        return ("Config: launcher %s | renderer=%s res=%s aspect=%s fov=%s dialog169=%s parallel=%s fullscreen=%s vsync=%s title_stats=%s "
                "keyboard=%s keymap=%s quit=%s/%s display=%s | GPU: %s\n"
                % (self.version, c["renderer"], c["res"], c["aspect"], c["fov"], c["dialog_169"], c["parallel"], c["fullscreen"], c["vsync"], c["title_stats"], c["keyboard"],
                   len(c["keymap"]), c["quit_keys"] or "off", c["quit_pad"] or "off", "auto" if not c["display"] else "set",
                   self._gpu))

    @Slot()
    def play(self):
        if self.proc is not None or not self.canPlay:
            return
        self.save_dir().mkdir(parents=True, exist_ok=True)
        log = self._new_log()
        log.write_text(self._config_header())
        proc = QProcess(self)
        qenv = QProcessEnvironment()
        for k, v in self.game_env().items():
            qenv.insert(k, v)
        proc.setProcessEnvironment(qenv)
        proc.setWorkingDirectory(str(DATA))
        proc.setProcessChannelMode(QProcess.MergedChannels)
        proc.setStandardOutputFile(str(log), QProcess.Append)
        proc.finished.connect(self._finished)
        proc.errorOccurred.connect(self._proc_error)
        self.proc, self.last_log = proc, log
        self.runningChanged.emit()
        cmd = self.command()
        proc.start(cmd[0], cmd[1:])

    def _proc_error(self, err):
        if err == QProcess.FailedToStart:
            self._finished(-1, QProcess.CrashExit)

    def _finished(self, code, status):
        if self.proc is None:
            return
        self.proc.deleteLater()
        self.proc = None
        t = STR[self._lang()]
        crashed = status == QProcess.CrashExit or code != 0
        self.message.emit(t["ended_crash"] + scrub(str(self.last_log)) if crashed else t["ended_ok"])
        self.runningChanged.emit()
        self.changed.emit()

    # ── saves (memory card) ─────────────────────────────────────────────────
    def _backup_path(self) -> Path:
        return DATA / "backups" / time.strftime("card-%Y%m%d-%H%M%S.zip")

    def _zip_card(self, dest: Path) -> bool:
        card = self.card_path()
        if not card.is_file():
            return False
        dest.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("dwds-recomp-card.txt", GAME_TITLE + " memory card backup\n")
            z.write(card, "save_data/" + CARD_NAME)
        return True

    @Slot()
    def backupSaves(self):
        t = STR[self._lang()]
        dest = self._backup_path()
        self.message.emit(t["backup_done"] + scrub(str(dest)) if self._zip_card(dest) else t["no_card"])

    @Slot(QUrl)
    def exportSaves(self, url):
        t = STR[self._lang()]
        dest = Path(url.toLocalFile())
        if dest.suffix.lower() != ".ps2":
            dest = dest.with_name(dest.name + ".ps2")
        if not self.card_path().is_file():
            self.message.emit(t["no_card"])
            return
        try:
            shutil.copyfile(self.card_path(), dest)
        except OSError as e:
            self.message.emit(t["iso_io"] + scrub(e.strerror or str(e)))
            return
        self.message.emit(t["export_done"] + scrub(str(dest)))

    @Slot(QUrl)
    def importSaves(self, url):
        """Um .ps2 do PCSX2 (ou de outro launcher) ou um backup .zip deste launcher."""
        t = STR[self._lang()]
        if self.proc is not None:
            self.message.emit(t["not_while_running"])
            return
        src = Path(url.toLocalFile())
        try:
            if zipfile.is_zipfile(src):
                with zipfile.ZipFile(src) as z:
                    if "dwds-recomp-card.txt" not in z.namelist():
                        raise ValueError
                    data = z.read("save_data/" + CARD_NAME)
            else:
                data = src.read_bytes()
            if len(data) > 16 * 1024 * 1024 or not ps2mc.is_card(data):
                raise ValueError
        except (OSError, KeyError, ValueError, zipfile.BadZipFile):
            self.message.emit(t["import_bad"])
            return
        try:
            backup = self._backup_path()
            had = self._zip_card(backup)
            self.save_dir().mkdir(parents=True, exist_ok=True)
            tmp = self.card_path().with_suffix(".tmp")
            tmp.write_bytes(data)
            os.replace(tmp, self.card_path())
        except OSError as e:
            self.message.emit(t["iso_io"] + scrub(e.strerror or str(e)))
            return
        ours = any(s["ours"] for s in self.saves)
        self.message.emit(t["import_done"] + (scrub(str(backup)) if had else "—")
                          + ("" if ours else "\n" + t["import_nogame"]))
        self.changed.emit()

    # ── suporte ─────────────────────────────────────────────────────────────
    @staticmethod
    def _perf_lines(log: Path) -> list:
        """Do log inteiro: a faixa de fps das linhas "[speed]" (uma a cada 5 s)."""
        fps, worst, gpu = [], "", ""
        try:
            for ln in open(log, encoding="utf-8", errors="replace"):
                if ln.startswith("[gpu] ") and not gpu:
                    gpu = ln.strip()
                m = re.match(r"\[speed\]\s+([\d.]+) fps", ln)
                if m:
                    v = float(m.group(1))
                    if not fps or v < min(fps):
                        worst = ln.strip()
                    fps.append(v)
        except OSError:
            return []
        out = ["renderer: " + (gpu or "?")]
        if fps:
            out.append("fps (5 s samples): min %.1f, median %.1f, max %.1f, n=%d"
                       % (min(fps), sorted(fps)[len(fps) // 2], max(fps), len(fps)))
            out.append("slowest sample: " + worst)
        return out

    @staticmethod
    def _cpu_name() -> str:
        if WIN:
            return (Backend._win_reg(r"HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString")
                    or platform.processor() or "?")
        try:
            for ln in open("/proc/cpuinfo", encoding="utf-8", errors="replace"):
                if ln.startswith("model name"):
                    return ln.split(":", 1)[1].strip()
        except OSError:
            pass
        return platform.processor() or platform.machine() or "?"

    def _report_lines(self):
        """(cabeçalho, fim do último log) do relatório, já sem o nome da pasta pessoal; log None se não há."""
        logs = sorted(self.log_dir().glob("run-*.log"))
        last = logs[-1] if logs else None
        tail = []
        if last is not None:
            with open(last, "rb") as f:
                f.seek(max(0, last.stat().st_size - 60000))
                tail = f.read().decode("utf-8", "replace").splitlines()[-300:]
        if WIN:
            system = "%s | cpu: %s, %s threads" % (platform.platform(), self._cpu_name(), os.cpu_count() or "?")
        else:
            try:
                osr = platform.freedesktop_os_release().get("PRETTY_NAME", "?")
            except (OSError, AttributeError):
                osr = "?"
            system = ("%s | kernel %s | glibc %s | cpu: %s, %s threads"
                      % (osr, platform.release(), platform.libc_ver()[1], self._cpu_name(), os.cpu_count() or "?"))
        head = [GAME_TITLE + ": report", "version: " + self.version, "system: " + system,
                "gpu: " + self._gpu, "options: " + json.dumps({k: v for k, v in self.cfg.items() if k != "iso"}),
                "disc ok: %s" % (not self.disc_problem()), "log: " + (last.name if last else "none")]
        if last is not None:
            head += self._perf_lines(last)
        return [scrub(x) for x in head], [scrub(x) for x in tail], last

    def _write_report(self, head, tail) -> Path:
        dest = self.log_dir() / time.strftime("report-%Y%m%d-%H%M%S.txt")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text("\n".join(head + ["-" * 70] + tail) + "\n")
        return dest

    @Slot()
    def makeReport(self):
        t = STR[self._lang()]
        head, tail, last = self._report_lines()
        if last is None:
            self.message.emit(t["no_log"])
            return
        self.message.emit(t["report_done"] + scrub(str(self._write_report(head, tail))))

    def _write_bug_zip(self, head, tail, last) -> Path:
        """Anexo do relato: o relatório e o último log inteiro (sem o nome da pasta pessoal) num .zip,
        formato que o GitHub aceita arrastado para dentro do issue."""
        dest = self.log_dir() / time.strftime("relato-%Y%m%d-%H%M%S.zip")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("report.txt", "\n".join(head + ["-" * 70] + tail) + "\n")
            if last is not None:
                with open(last, "rb") as f:
                    f.seek(max(0, last.stat().st_size - 20 * 1024 * 1024))     # no máximo os últimos 20 MB
                    z.writestr(last.name, scrub(f.read().decode("utf-8", "replace")))
        return dest

    def issue_url(self, head, attachment="") -> str:
        """Endereço de "novo issue" no GitHub com o texto já preenchido: o que aconteceu (para a pessoa
        escrever), os dados da máquina e o pedido de arrastar o anexo. O log não vai no texto: vai
        como arquivo, no .zip."""
        from urllib.parse import quote
        t = STR[self._lang()]
        body = [t["bug_attach"] % attachment, "", t["bug_what"], "", "", t["bug_steps"], "", "", t["bug_machine"], "```"] + head[1:] + ["```", "",
                t["bug_full"] % attachment]
        return "https://github.com/%s/issues/new?title=%s&body=%s" % (updater.REPO, quote(t["bug_title"]), quote("\n".join(body)))

    @Slot()
    def reportBug(self):
        """Grava o anexo (.zip com o relatório e o log inteiro), abre a pasta dele e o issue preenchido
        no navegador. O GitHub não aceita arquivo pelo endereço: a pessoa arrasta o .zip para o issue.
        Nada é enviado sozinho: ela revisa o texto e envia com a própria conta do GitHub."""
        t = STR[self._lang()]
        head, tail, last = self._report_lines()
        dest = self._write_bug_zip(head, tail, last)
        self.openFolder("logs")                       # a pasta com o anexo, para arrastar
        QDesktopServices.openUrl(QUrl(self.issue_url(head, dest.name)))
        self.message.emit(t["bug_done"] + scrub(str(dest)))


def play_direct() -> int:
    b = Backend()
    if not b.canPlay:
        print(b.statusText, file=sys.stderr)
        return 1
    b.save_dir().mkdir(parents=True, exist_ok=True)
    log = b._new_log()
    with open(log, "w") as f:
        f.write(b._config_header())
        f.flush()
        return subprocess.call(b.command(), env=b.game_env(), cwd=DATA, stdout=f, stderr=subprocess.STDOUT)


def main() -> int:
    args = sys.argv[1:]
    if "--play" in args:
        return play_direct()
    offscreen = "--selftest" in args or "--screenshot" in args
    if os.environ.get("DWDS_QPA"):
        # Teste do pacote de Windows no Wine: ele não repassa variáveis QT_* ao
        # programa, e a plataforma "offscreen" do Qt no Windows não tem fontes.
        os.environ["QT_QPA_PLATFORM"] = os.environ["DWDS_QPA"]
    if offscreen:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        os.environ.setdefault("QT_QUICK_BACKEND", "software")
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    if WIN:
        # Sem isto a barra de tarefas agrupa a janela com o "pythonw.exe" que a abriu
        # e mostra o ícone dele, não o do projeto.
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("dwdsrecomp.launcher")
        except (OSError, AttributeError):
            pass
    app = QGuiApplication(sys.argv[:1])
    app.setApplicationName(GAME_TITLE)
    for icon in (HERE / "dwds-recomp.png", ROOT / "packaging" / "dwds-recomp.png"):
        if icon.is_file():              # ícone da janela (no Windows vinha o genérico)
            app.setWindowIcon(QIcon(str(icon)))
            break
    app.setDesktopFileName("dwds-recomp-launcher")
    global _BACKEND                     # vive até o fim do processo: ao sair, o motor de QML (local)
    backend = _BACKEND = Backend()      # é destruído antes e não lê um "app" já apagado
    if "--screenshot" in args:          # só para a captura; nada disto é gravado
        if "--defaults" in args:        # opções de fábrica, sem o disco do usuário
            backend.cfg = dict(DEFAULTS)
        if "--lang" in args:
            backend.cfg["lang"] = args[args.index("--lang") + 1]
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("app", backend)
    engine.load(QUrl.fromLocalFile(str(HERE / "qml" / "Main.qml")))
    if not engine.rootObjects():
        print("selftest FAILED: QML did not load", file=sys.stderr)
        return 1
    win = engine.rootObjects()[0]
    if "--selftest" in args:
        assert set(STR["pt"]) == set(STR["en"]), "tabelas de texto diferentes entre idiomas"
        import ssl  # noqa: F401  (a atualização precisa de HTTPS)
        assert all(key_valid(k) for k in KEY_NAMES.values())
        assert all(k == "" or key_valid(k) for k in KEYMAP_DEFAULT.values())
        exe = backend.exe()
        print("app:", "frozen" if FROZEN else "packaged" if PACKAGED else "source", "| wine:" if WINE else "|",
              "game exe:", "ok" if exe else "MISSING", "| disc:", "ok" if not backend.disc_problem() else "missing",
              "| data:", scrub(str(DATA)))
        print("selftest ok")
        return 0
    if "--screenshot" in args:
        i = args.index("--screenshot")
        win.setProperty("page", int(args[i + 1]))
        if "--size" in args:            # a tela "offscreen" é pequena e limitaria a janela
            w, _, h = args[args.index("--size") + 1].partition("x")
            win.setProperty("width", int(w))
            win.setProperty("height", int(h))

        def grab():
            try:
                win.grabWindow().save(args[i + 2])
            finally:
                app.quit()
        QTimer.singleShot(400, grab)
    else:
        if PACKAGED:                    # restos de uma atualização anterior (pasta de preparo)
            import threading
            threading.Thread(target=updater.cleanup, args=(DATA / "update",), daemon=True).start()
        QTimer.singleShot(1200, backend.autoCheckUpdate)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
