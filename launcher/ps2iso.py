"""Imagem de disco de PS2 (ISO 9660, setores de 2048 bytes): confere se é o
Digimon World Data Squad NTSC-U e extrai o executável de boot.

Sem Qt (usado pelo launcher e testável sozinho). O jogo lê a ISO direto; o
launcher só precisa do SLUS_215.98 ao lado, que o runner carrega.

    python3 ps2iso.py <imagem.iso> [pasta]   # mostra o que achou e, com pasta, extrai
"""
import hashlib
import os
import struct
import sys
from pathlib import Path

SECTOR = 2048
BOOT = "SLUS_215.98"
SERIAL = "SLUS-21598"
# SHA-1 do executável do disco NTSC-U v1.00: o C++ gerado é a tradução exata dele.
BOOT_SHA1 = "ad54eb85d167093ed3b765108735189b301eea64"


class IsoError(Exception):
    """`code`: notiso (não é imagem de disco), notgame (outro jogo ou versão), io."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__("%s: %s" % (code, detail) if detail else code)
        self.code = code
        self.detail = detail


def _root(f):
    f.seek(16 * SECTOR)
    pvd = f.read(SECTOR)
    if len(pvd) < SECTOR or pvd[:6] != b"\x01CD001":
        raise IsoError("notiso")
    return struct.unpack_from("<I", pvd, 158)[0], struct.unpack_from("<I", pvd, 166)[0]


def _find(f, name: str):
    """(setor, tamanho) de um arquivo na raiz do disco; None se não houver."""
    lba, size = _root(f)
    f.seek(lba * SECTOR)
    data = f.read(size)
    at = 0
    want = name.upper()
    while at < len(data):
        n = data[at]
        if n == 0:                          # o resto do setor é enchimento
            at = (at // SECTOR + 1) * SECTOR
            continue
        rec = data[at:at + n]
        at += n
        if len(rec) < 34:
            break
        ident = rec[33:33 + rec[32]].decode("ascii", "replace").split(";")[0].upper()
        if ident == want and not rec[25] & 2:
            return struct.unpack_from("<I", rec, 2)[0], struct.unpack_from("<I", rec, 10)[0]
    return None


def _read(f, name: str, limit: int = 64 * 1024 * 1024) -> bytes:
    found = _find(f, name)
    if not found or found[1] > limit:
        raise IsoError("notgame", name)
    f.seek(found[0] * SECTOR)
    return f.read(found[1])


def inspect(path) -> dict:
    """{"boot": nome do executável, "ok": é o disco certo}; IsoError se não for ISO de PS2."""
    try:
        with open(path, "rb") as f:
            cnf = _read(f, "SYSTEM.CNF", 4096).decode("ascii", "replace")
            boot = ""
            for line in cnf.splitlines():
                key, _, value = line.partition("=")
                if key.strip().upper() == "BOOT2":
                    boot = value.strip().split("\\")[-1].split(":")[-1].split(";")[0]
            if not boot:
                raise IsoError("notiso", "SYSTEM.CNF sem BOOT2")
            ok = boot.upper() == BOOT and hashlib.sha1(_read(f, boot)).hexdigest() == BOOT_SHA1
            return {"boot": boot, "ok": ok}
    except OSError as e:
        raise IsoError("io", e.strerror or str(e))


def extract_boot(path, dest_dir) -> Path:
    """Confere o disco e grava o SLUS_215.98 em dest_dir (por arquivo temporário)."""
    try:
        with open(path, "rb") as f:
            data = _read(f, BOOT)
    except OSError as e:
        raise IsoError("io", e.strerror or str(e))
    if hashlib.sha1(data).hexdigest() != BOOT_SHA1:
        raise IsoError("notgame", BOOT)
    dest = Path(dest_dir)
    try:
        dest.mkdir(parents=True, exist_ok=True)
        tmp = dest / (BOOT + ".tmp")
        tmp.write_bytes(data)
        os.replace(tmp, dest / BOOT)
    except OSError as e:
        raise IsoError("io", e.strerror or str(e))
    return dest / BOOT


def boot_ok(path) -> bool:
    """O executável extraído existe e é o esperado."""
    try:
        return hashlib.sha1(Path(path).read_bytes()).hexdigest() == BOOT_SHA1
    except OSError:
        return False


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    info = inspect(sys.argv[1])
    print("boot:", info["boot"], "| Digimon World Data Squad NTSC-U:", "sim" if info["ok"] else "não")
    if len(sys.argv) > 2 and info["ok"]:
        print("extraído:", extract_boot(sys.argv[1], sys.argv[2]))
