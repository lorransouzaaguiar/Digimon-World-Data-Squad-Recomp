#!/usr/bin/env python3
"""Desmonta o SLUS_215.98 (MIPS R5900) num intervalo de endereços, com capstone.

    .venv/bin/python scripts/disasm.py 0x1e24dc [0x1e2640 | +0x100] [--elf caminho]

Para análise (achar funções para hooks); só lê o executável local.
"""
import struct
import sys
from pathlib import Path

import capstone

ROOT = Path(__file__).resolve().parent.parent


def segments(data):
    phoff, = struct.unpack_from("<I", data, 0x1C)
    phnum, = struct.unpack_from("<H", data, 0x2C)
    out = []
    for i in range(phnum):
        typ, off, va, _, filesz = struct.unpack_from("<5I", data, phoff + i * 32)
        if typ == 1:
            out.append((va, off, filesz))
    return out


def read(data, va, n):
    for sva, off, size in segments(data):
        if sva <= va < sva + size:
            return data[off + va - sva: off + min(va - sva + n, size)]
    raise SystemExit("endereço fora do executável: %#x" % va)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    elf = ROOT / "games" / "dwds" / "disc" / "SLUS_215.98"
    if "--elf" in sys.argv:
        elf = Path(sys.argv[sys.argv.index("--elf") + 1])
        args.remove(str(elf)) if str(elf) in args else None
    if not args:
        sys.exit(__doc__)
    start = int(args[0], 16)
    end = start + 0x100
    if len(args) > 1:
        end = start + int(args[1][1:], 16) if args[1].startswith("+") else int(args[1], 16)
    data = elf.read_bytes()
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS64 + capstone.CS_MODE_LITTLE_ENDIAN)
    code = read(data, start, end - start)
    at = start
    for off in range(0, len(code), 4):
        word, = struct.unpack_from("<I", code, off)
        ins = next(md.disasm(code[off:off + 4], at), None)
        text = "%s %s" % (ins.mnemonic, ins.op_str) if ins else ".word"
        print("%08x: %08x  %s" % (at, word, text))
        at += 4


if __name__ == "__main__":
    main()
