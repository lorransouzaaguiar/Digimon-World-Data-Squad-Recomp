"""Memory card de PS2 no formato do PCSX2 (.ps2, 8 MB): lista os saves.

Sem Qt. Só leitura: o launcher nunca escreve dentro do cartão (importar troca o
arquivo inteiro, com backup antes). Aceita o arquivo com e sem os 16 bytes de
ECC por página (8 650 752 ou 8 388 608 bytes).

Formato (superbloco, FAT de dois níveis e entradas de diretório de 512 bytes)
conforme a documentação pública do sistema de arquivos do memory card de PS2.

    python3 ps2mc.py <cartao.ps2>
"""
import datetime
import struct
import sys

MAGIC = b"Sony PS2 Memory Card Format "
DF_DIR = 0x0020
DF_EXISTS = 0x8000
CHAIN_END = 0xFFFFFFFF
SAVE_PREFIX = "BASLUS-21598"        # pasta dos saves do Digimon World Data Squad NTSC-U


class CardError(Exception):
    pass


class Card:
    def __init__(self, data: bytes):
        if data[:len(MAGIC)] != MAGIC:
            raise CardError("not a PS2 memory card")
        (self.page_len, self.pages_per_cluster) = struct.unpack_from("<HH", data, 0x28)
        self.alloc_offset, = struct.unpack_from("<I", data, 0x34)
        self.root_cluster, = struct.unpack_from("<I", data, 0x3C)
        self.ifc = struct.unpack_from("<32I", data, 0x50)
        if self.page_len not in (512, 1024) or not 1 <= self.pages_per_cluster <= 16:
            raise CardError("bad superblock")
        raw_page = self.page_len + 16
        self.stride = raw_page if len(data) % raw_page == 0 and len(data) // raw_page >= 1024 else self.page_len
        self.data = data
        self.cluster_size = self.page_len * self.pages_per_cluster

    def cluster(self, n: int) -> bytes:
        """Cluster absoluto n (páginas sem o ECC)."""
        out = bytearray()
        for p in range(n * self.pages_per_cluster, (n + 1) * self.pages_per_cluster):
            out += self.data[p * self.stride:p * self.stride + self.page_len]
        if len(out) != self.cluster_size:
            raise CardError("truncated card")
        return bytes(out)

    def fat(self, rel: int) -> int:
        per = self.cluster_size // 4
        fat_index = rel // per
        indirect = self.cluster(self.ifc[fat_index // per])
        fat_cluster, = struct.unpack_from("<I", indirect, (fat_index % per) * 4)
        entry, = struct.unpack_from("<I", self.cluster(fat_cluster), (rel % per) * 4)
        return entry

    def chain(self, rel: int):
        seen = set()
        while rel not in seen and len(seen) < 16384:
            seen.add(rel)
            yield rel
            entry = self.fat(rel)
            if entry == CHAIN_END or not entry & 0x80000000:
                return
            rel = entry & 0x7FFFFFFF

    def entries(self, rel: int, count: int):
        per = self.cluster_size // 512
        out = []
        for c in self.chain(rel):
            raw = self.cluster(c + self.alloc_offset)
            for i in range(per):
                if len(out) >= count:
                    return out
                out.append(raw[i * 512:(i + 1) * 512])
        return out

    def root(self):
        first = self.cluster(self.root_cluster + self.alloc_offset)[:512]
        count, = struct.unpack_from("<I", first, 4)
        return self.entries(self.root_cluster, min(count, 4096))


def _name(e: bytes) -> str:
    return e[0x40:0x60].split(b"\0", 1)[0].decode("ascii", "replace")


def _when(e: bytes, off: int) -> str:
    """Hora do PS2 (relógio em JST, UTC+9) no fuso da máquina."""
    sec, minute, hour, day, month = e[off + 1:off + 6]
    year, = struct.unpack_from("<H", e, off + 6)
    try:
        utc = datetime.datetime(year, month, day, hour, minute, sec) - datetime.timedelta(hours=9)
        return utc.replace(tzinfo=datetime.timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return "?"


def saves(data: bytes) -> list:
    """[{name, when, size, ours}] das pastas na raiz do cartão (os saves)."""
    card = Card(data)
    out = []
    for e in card.root()[2:]:                 # "." e ".."
        mode, length = struct.unpack_from("<HxxI", e, 0)
        if not mode & DF_EXISTS or not mode & DF_DIR:
            continue
        first, = struct.unpack_from("<I", e, 0x10)
        size = 0
        try:
            for f in card.entries(first, min(length, 512))[2:]:
                fmode, flen = struct.unpack_from("<HxxI", f, 0)
                if fmode & DF_EXISTS and not fmode & DF_DIR:
                    size += flen
        except (CardError, struct.error, IndexError):
            pass
        name = _name(e)
        out.append({"name": name, "when": _when(e, 0x18), "size": "%d KB" % ((size + 1023) // 1024),
                    "ours": name.startswith(SAVE_PREFIX)})
    return out


def is_card(data: bytes) -> bool:
    try:
        Card(data)
        return True
    except (CardError, struct.error, IndexError):
        return False


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    for s in saves(open(sys.argv[1], "rb").read()):
        print("%-34s %8s  %s%s" % (s["name"], s["size"], s["when"], "  (Data Squad)" if s["ours"] else ""))
