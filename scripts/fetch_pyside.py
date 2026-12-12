#!/usr/bin/env python3
"""Baixa as rodas oficiais do PySide6 (versão e SHA-256 fixos) e as extrai numa
pasta site-packages, sem precisar de pip (o Ubuntu não traz pip nem ensurepip).

    scripts/fetch_pyside.py linux .venv/lib/python3.X/site-packages
    scripts/fetch_pyside.py windows <pacote>/python/Lib/site-packages

As rodas ficam em tools/wheels/ (ignorado pelo git). abi3: valem para Python 3.10+.
"""
import hashlib
import sys
import urllib.request
import zipfile
from pathlib import Path

VERSION = "6.12.1"
WHEELS = {
    "linux": [
        ("pyside6_essentials-%s-cp310-abi3-manylinux_2_34_x86_64.whl",
         "a00502f8690532b30eb5a40fc2b9268cb43448c668030812f29b542c09f5cec2"),
        ("shiboken6-%s-cp310-abi3-manylinux_2_34_x86_64.whl",
         "d03e14ac31e1c14929ac3962120000165a14d87ffef518c6b06457786c1b6f03"),
    ],
    "windows": [
        ("pyside6_essentials-%s-cp310-abi3-win_amd64.whl",
         "b5b31abbf2d5c64e8b756d81b198744ef62b0a3c47f0e33ca87523fdd369a9ea"),
        ("shiboken6-%s-cp310-abi3-win_amd64.whl",
         "2f1946526681a6b18c5cb9bc3dd40c30d1eb1e074d5ae092ab05ecdd9b50b8ff"),
    ],
}
ROOT = Path(__file__).resolve().parent.parent


def fetch(name: str, sha: str) -> Path:
    dl = ROOT / "tools" / "wheels"
    dl.mkdir(parents=True, exist_ok=True)
    out = dl / name
    if out.is_file() and hashlib.sha256(out.read_bytes()).hexdigest() == sha:
        return out
    # O endereço exato vem da API JSON do PyPI (o caminho dos arquivos tem um hash).
    import json
    project = name.split("-")[0].replace("_", "-")
    with urllib.request.urlopen("https://pypi.org/pypi/%s/%s/json" % (project, VERSION), timeout=30) as r:
        files = json.load(r)["urls"]
    url = next(f["url"] for f in files if f["filename"] == name)
    print("baixando", name)
    with urllib.request.urlopen(url, timeout=120) as r:
        data = r.read()
    if hashlib.sha256(data).hexdigest() != sha:
        sys.exit("SHA-256 não confere: " + name)
    out.write_bytes(data)
    return out


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in WHEELS:
        sys.exit(__doc__)
    dest = Path(sys.argv[2])
    dest.mkdir(parents=True, exist_ok=True)
    for pattern, sha in WHEELS[sys.argv[1]]:
        with zipfile.ZipFile(fetch(pattern % VERSION, sha)) as z:
            for info in z.infolist():
                z.extract(info, dest)
                mode = info.external_attr >> 16
                if mode & 0o111:
                    (dest / info.filename).chmod(mode & 0o777)
    print("PySide6", VERSION, "em", dest)


if __name__ == "__main__":
    main()
