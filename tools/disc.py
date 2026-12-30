"""Fixed-LBA unpack/repack for The Airs, single raw MODE2/2352 track."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
import os
from pathlib import Path
import shutil

RAW = 2352
DATA = 2048
SYNC = b"\x00" + b"\xff" * 10 + b"\x00"


def _edc_entry(value: int) -> int:
    for _ in range(8):
        value = (value >> 1) ^ (0xD8018001 if value & 1 else 0)
    return value


EDC = tuple(map(_edc_entry, range(256)))
# CD-ROM Reed-Solomon arithmetic over GF(256), primitive polynomial 0x11D.
DOUBLE = bytes((x << 1) ^ (0x11D if x & 128 else 0) for x in range(256))
_times_three = bytes(x ^ DOUBLE[x] for x in range(256))
DIV_THREE = bytes(_times_three.index(x) for x in range(256))


def _parity(src: bytes, columns: int, rows: int, step: int, stride: int) -> bytes:
    """Two check bytes per column, interleaved even/odd byte planes."""
    result = bytearray(columns * 2)
    for col in range(columns):
        index = (col // 2) * step + (col & 1)
        a = b = 0
        for _ in range(rows):
            value = src[index]
            a = DOUBLE[a ^ value]
            b ^= value
            index += stride
            if index >= len(src):
                index -= len(src)
        a = DIV_THREE[DOUBLE[a] ^ b]
        result[col] = a
        result[col + columns] = a ^ b
    return bytes(result)


def form1(header: bytes, payload: bytes) -> bytes:
    """Keep the original sync, address, mode and both XA subheaders."""
    if (len(header) != 24 or header[:12] != SYNC or header[15] != 2
            or header[16:20] != header[20:24] or header[18] & 0x20):
        raise ValueError("expected a Mode 2 Form 1 sector")
    if len(payload) != DATA:
        raise ValueError("expected 2048 bytes of user data")
    body = header[16:] + payload
    edc = 0
    for value in body:
        edc = (edc >> 8) ^ EDC[(edc ^ value) & 255]
    # Mode 2 treats the address and mode as zero for ECC. Q also covers P.
    src = bytes(4) + body + edc.to_bytes(4, "little")
    p = _parity(src, 86, 24, 2, 86)
    q = _parity(src + p, 52, 43, 86, 88)
    return header[:16] + src[4:] + p + q


@dataclass(frozen=True)
class Extent:
    name: str
    lba: int
    sectors: int

    def read(self, image: Path) -> bytearray:
        with image.open("rb") as f:
            f.seek(self.lba * RAW)
            raw = f.read(self.sectors * RAW)
        if len(raw) != self.sectors * RAW:
            raise ValueError(f"truncated {self.name}")
        return bytearray().join(raw[i + 24:i + 24 + DATA] for i in range(0, len(raw), RAW))


CDIMG = Extent("CDIMG.BIN", 265044, 13213)
EXE = Extent("SLPS_019.16", 278257, 416)


def unpack(image: Path) -> dict[Extent, bytearray]:
    return {file: file.read(image) for file in (CDIMG, EXE)}


def repack(original: Path, output: Path, files: dict[Extent, bytearray]) -> None:
    """Rewrite both data extents in full. Keep XA, movies and all other sectors intact."""
    if files.keys() != {CDIMG, EXE}:
        raise ValueError("expected CDIMG.BIN and SLPS_019.16")
    for file, data in files.items():
        if len(data) != file.sectors * DATA:
            raise ValueError(f"{file.name} must occupy exactly {file.sectors} sectors")
    shutil.copyfile(original, output)
    with output.open("r+b") as f, ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
        for file, data in files.items():
            f.seek(file.lba * RAW)
            raw = f.read(file.sectors * RAW)
            f.seek(file.lba * RAW)
            headers = [raw[i:i + 24] for i in range(0, len(raw), RAW)]
            payloads = [bytes(data[i:i + DATA]) for i in range(0, len(data), DATA)]
            for sector in pool.map(form1, headers, payloads, chunksize=256):
                f.write(sector)
