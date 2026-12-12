#!/usr/bin/env python3
"""Testa o launcher fora da tela (Qt offscreen), numa pasta de dados temporária.

    scripts/test_launcher.py --iso game_data/dwds.iso [--card um_cartao.ps2]

Confere: escolher a imagem do disco (e recusar arquivo errado), o comando e as
variáveis que o jogo recebe, importar/listar/exportar/backup do memory card e o
relatório. Não abre janela nem inicia o jogo; não toca nos dados do usuário.
"""
import argparse
import os
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "launcher"))
fails = 0


def check(cond, what):
    global fails
    print("  %s    %s" % ("ok" if cond else "FALHOU", what))
    fails += not cond


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iso", required=True)
    ap.add_argument("--card", help="memory card .ps2 com um save do jogo (opcional)")
    a = ap.parse_args()
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    with tempfile.TemporaryDirectory(prefix="dwds-launcher-test-") as tmp:
        tmp = Path(tmp)
        os.environ["DWDS_DATA_DIR"] = str(tmp / "data")
        import dwds_launcher as L
        from PySide6.QtCore import QEventLoop, QTimer, QUrl
        from PySide6.QtGui import QGuiApplication
        app = QGuiApplication.instance() or QGuiApplication([])
        msgs = []
        b = L.Backend()
        b.message.connect(msgs.append)

        def wait(until, ms=20000):
            loop, poll = QEventLoop(), QTimer()
            poll.timeout.connect(lambda: until() and loop.quit())
            poll.start(20)
            QTimer.singleShot(ms, loop.quit)
            if not until():
                loop.exec()
            poll.stop()

        print("disco")
        check(not b.canPlay and b.disc_problem(), "sem disco: não deixa jogar")
        bad = tmp / "outro.iso"
        bad.write_bytes(b"\0" * 40000)
        b.chooseIso(QUrl.fromLocalFile(str(bad)))
        wait(lambda: not b.importing and msgs)
        check(msgs and msgs[-1] == L.STR[b._lang()]["iso_bad"], "arquivo que não é ISO é recusado")
        check(b.cfg["iso"] == "", "... e não fica gravado")
        msgs.clear()
        b.chooseIso(QUrl.fromLocalFile(str(Path(a.iso).resolve())))
        wait(lambda: not b.importing and msgs)
        check(b.cfg["iso"] == str(Path(a.iso).resolve()), "ISO certa fica gravada")
        check((tmp / "data" / "game_data" / "SLUS_215.98").is_file(), "SLUS_215.98 extraído para game_data/")
        check(b.exe() is None or b.canPlay, "pronto para jogar (com o executável compilado)")

        print("comando e ambiente")
        b.setOpt("res", 720)
        b.setOpt("fullscreen", True)
        b.setOpt("vsync", True)
        b.setKeymap("cross", "space")
        b.setKeymap("circle", "space")          # space já era do cross: o cross fica com o "x" do circle
        cmd, env = b.command(), b.game_env()
        check(cmd[1].endswith("SLUS_215.98") and "--disc" in cmd and "--window" in cmd and "--memcard" in cmd,
              "comando: executável do disco, --disc, --window, --memcard")
        check("--fullscreen" in cmd, "tela cheia vira --fullscreen")
        check(env["PS2_SCALE"] == "2" and env["PS2_WINDOW_SIZE"] == "1920x1440", "720p: PS2_SCALE=2 e janela no dobro, 1920x1440")
        check(env["PS2_GPU_BACKEND"] == ("vulkan" if b._vulkan else "gl"), "API padrão: Vulkan (OpenGL se não houver)")
        check("PS2_ONE_THREAD" not in env, "em paralelo por padrão")
        check(env["DWDS_WS_FOV"] == "hybrid", "ultrawide híbrido por padrão")
        check(env["DWDS_WS_DIALOG"] == "full", "caixa de diálogo de ponta a ponta por padrão")
        b.setOpt("renderer", "opengl")
        b.setOpt("res", 2160)
        b.setOpt("parallel", False)
        b.setOpt("aspect", "21:9")
        b.setOpt("fov", "max")
        b.setOpt("dialog_169", True)
        e2 = b.game_env()
        check(e2["DWDS_WS_FOV"] == "max", "campo de visão máximo no ultrawide")
        check(e2["DWDS_WS_DIALOG"] == "16:9", "caixa de diálogo em 16:9 no ultrawide")
        check(e2["PS2_GPU_BACKEND"] == "gl" and e2["PS2_SCALE"] == "5" and e2["PS2_WINDOW_SIZE"] == "5040x2160"
              and e2.get("PS2_ONE_THREAD") == "1" and e2["PS2_ASPECT"] == "21:9", "OpenGL, 4K, 21:9 e uma thread só")
        check(env.get("PS2_VSYNC") == "1", "vsync ligado")
        km = dict(x.split("=") for x in env["PS2_KEYMAP"].split(";"))
        check(km == {"cross": "x", "circle": "space"}, "teclas trocadas: as duas trocam (%s)" % env["PS2_KEYMAP"])
        b.setKeymap("l3", "")
        check(b._keymap()["l3"] == "", "comando sem tecla aceito")
        check(env["PS2_QUIT_KEYS"] == "ctrl+q" and env["PS2_QUIT_PAD"] == "select+start", "atalhos de fechar padrão")
        b.togglePad("quit_pad", "start")
        check(b.game_env()["PS2_QUIT_PAD"] == "", "um botão sozinho não vale como atalho")
        b.resetKeymap()
        check("PS2_KEYMAP" not in b.game_env(), "restaurar o padrão tira o PS2_KEYMAP")

        print("memory card")
        check(not b.hasCard and b.saves == [], "sem cartão ainda")
        b.importSaves(QUrl.fromLocalFile(str(ROOT / "README.md" if (ROOT / "README.md").is_file() else bad)))
        check(msgs[-1] == L.STR[b._lang()]["import_bad"], "arquivo qualquer é recusado")
        if a.card:
            src = tmp / "Mcd001.ps2"
            shutil.copyfile(a.card, src)
            b.importSaves(QUrl.fromLocalFile(str(src)))
            check(b.hasCard and any(s["ours"] for s in b.saves), "cartão do PCSX2 importado; save do jogo listado")
            b.backupSaves()
            zips = list((tmp / "data" / "backups").glob("card-*.zip"))
            check(len(zips) == 1 and "save_data/dwds.ps2" in zipfile.ZipFile(zips[0]).namelist(), "backup .zip")
            out = tmp / "exportado"
            b.exportSaves(QUrl.fromLocalFile(str(out)))
            check((tmp / "exportado.ps2").read_bytes() == src.read_bytes(), "exportar grava o .ps2 igual")
            (tmp / "data" / "save_data" / "dwds.ps2").unlink()
            b.importSaves(QUrl.fromLocalFile(str(zips[0])))
            check(b.hasCard and any(s["ours"] for s in b.saves), "backup .zip importado de volta")
        else:
            print("  pulado: sem --card")

        print("relatório")
        logs = tmp / "data" / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        (logs / "run-20260101-000000.log").write_text(
            "[gpu] Teste\n[speed] 60.0 fps  CPU 10%\n[speed] 57.5 fps  CPU 12%\n" + str(Path.home()) + "/x\n")
        b.makeReport()
        rep = sorted(logs.glob("report-*.txt"))
        text = rep[-1].read_text() if rep else ""
        check("min 57.5" in text and "median 60.0" in text, "faixa de fps no relatório")
        check(str(Path.home()) not in text, "sem o nome da pasta pessoal")
        from urllib.parse import unquote
        (logs / "run-20260101-000001.log").write_text(
            "".join("[x] linha %d %s\n" % (i, "y" * 60) for i in range(400)) + str(Path.home()) + "/x\n[speed] 60.0 fps\n")
        head, tail, last = b._report_lines()
        z = b._write_bug_zip(head, tail, last)
        with zipfile.ZipFile(z) as zf:
            names, whole = zf.namelist(), zf.read(last.name).decode()
        check(names == ["report.txt", last.name] and "linha 0 " in whole and str(Path.home()) not in whole,
              "relato: anexo .zip com o relatório e o log inteiro, sem a pasta pessoal")
        url = b.issue_url(head, z.name)
        body = unquote(url)
        check(url.startswith("https://github.com/lorransouzaaguiar/Digimon-World-Data-Squad-Recomp/issues/new?title="),
              "relato: abre um issue novo no repositório do projeto")
        check("system: " in body and "gpu: " in body and "options: " in body and z.name in body,
              "relato: leva sistema, placa, opções e o nome do arquivo a arrastar")
        check("linha 399" not in body and len(url) < 4000 and str(Path.home()) not in body,
              "relato: o log não vai no texto, só no anexo (%d caracteres)" % len(url))
        for f in logs.glob("run-*.log"):
            f.unlink()
        head, tail, last = b._report_lines()
        z = b._write_bug_zip(head, tail, last)
        check(last is None and z.exists() and "issues/new" in b.issue_url(head, z.name), "relato: funciona sem log nenhum")
        del app
    print("launcher ok" if not fails else "%d FALHA(S)" % fails)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
