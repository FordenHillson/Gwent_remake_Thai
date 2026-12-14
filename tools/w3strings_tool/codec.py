"""Binary codec for The Witcher 3 Next-Gen (.w3strings v164 UTF-8) files."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

MAGIC_HEADER = b"RTSW"
VERSION_V164 = 164

# (key1, key2, magic)
LANG_KEYS: dict[str, tuple[int, int, int]] = {
    "en": (0x4397, 0x5139, 0x79321793),
    "de": (0x7588, 0x6138, 0x42791159),
    "es": (0x1879, 0x6651, 0x42387566),
    "fr": (0x2386, 0x3176, 0x75921975),
    "it": (0x4593, 0x1894, 0x12375973),
    "pl": (0x8349, 0x6237, 0x73946816),
    "ru": (0x6348, 0x1486, 0x42386347),
    "br": (0x0000, 0x0000, 0x00000000),
    "esmx": (0x0000, 0x0000, 0x00000000),
    "raw": (0x0000, 0x0000, 0x00000000),
}

KEYID_TO_MAGIC: dict[int, int] = {
    (k1 << 16) | k2: magic for k1, k2, magic in LANG_KEYS.values()
}

MAGIC_TO_LANG: dict[int, str] = {
    0x79321793: "en",
    0x42791159: "de",
    0x42387566: "es",
    0x75921975: "fr",
    0x12375973: "it",
    0x73946816: "pl",
    0x42386347: "ru",
    0x00000000: "raw",
}


@dataclass(slots=True)
class W3StringEntry:
    string_id: int
    key_hash: int | None
    text: str


@dataclass(slots=True)
class W3StringsFile:
    version: int
    key1: int
    key2: int
    magic: int
    entries: list[W3StringEntry]


def read_bit6(data: bytes, pos: int) -> tuple[int, int]:
    """Decode a variable-length Bit6 integer starting at `pos`."""
    b = data[pos]
    pos += 1
    result = b & 0x3F
    shift = 6
    if b & 0x40:
        while True:
            b = data[pos]
            pos += 1
            result |= (b & 0x7F) << shift
            shift += 7
            if not (b & 0x80):
                break
    return result, pos


def write_bit6(value: int) -> bytes:
    """Encode a non-negative integer in Bit6 variable-length format."""
    if value < 0:
        raise ValueError(f"Bit6 value must be non-negative, got {value}")
    if value < 0x40:
        return bytes([value])
    out = bytearray([(value & 0x3F) | 0x40])
    value >>= 6
    while value > 0:
        byte = value & 0x7F
        value >>= 7
        if value > 0:
            byte |= 0x80
        out.append(byte)
    return bytes(out)


def xor_v164(raw: bytes, magic: int) -> bytes:
    """Symmetric byte-level XOR cipher for v164 UTF-8 string payloads."""
    if magic == 0:
        return raw
    sk = (magic >> 8) & 0xFFFF
    n = len(raw)
    out = bytearray(n)
    for i, b in enumerate(raw):
        out[i] = b ^ (((n + 1) * sk) & 0xFF)
        sk = ((sk << 1) | (sk >> 15)) & 0xFFFF
    return bytes(out)


def w3_hash(key: str) -> int:
    """Compute Witcher 3 string key 32-bit FNV-like polynomial hash (base 31)."""
    h = 0
    for b in key.encode("utf-8"):
        h = (h * 31 + b) & 0xFFFFFFFF
    return h


def decode_w3strings(path: str | Path) -> W3StringsFile:
    """Decode a Witcher 3 Next-Gen (.w3strings v164) file into structured entries."""
    data = Path(path).read_bytes()
    if len(data) < 12 or data[:4] != MAGIC_HEADER:
        raise ValueError(f"Invalid .w3strings magic header in {path}")

    version = struct.unpack_from("<I", data, 4)[0]
    if version != VERSION_V164:
        raise ValueError(f"Unsupported .w3strings version {version} (expected {VERSION_V164})")

    key1 = struct.unpack_from("<H", data, 8)[0]
    key2 = struct.unpack_from("<H", data, len(data) - 2)[0]
    key_id = (key1 << 16) | key2
    if key_id not in KEYID_TO_MAGIC:
        raise ValueError(f"Unknown language key pair key1=0x{key1:04x}, key2=0x{key2:04x}")
    magic = KEYID_TO_MAGIC[key_id]

    pos = 10
    c1, pos = read_bit6(data, pos)
    b1 = [struct.unpack_from("<III", data, pos + i * 12) for i in range(c1)]
    pos += c1 * 12

    c2, pos = read_bit6(data, pos)
    b2 = [struct.unpack_from("<II", data, pos + i * 8) for i in range(c2)]
    pos += c2 * 8

    c3, pos = read_bit6(data, pos)
    if pos + c3 + 2 != len(data):
        raise ValueError(
            f"Unexpected file length in {path}: expected {pos + c3 + 2}, got {len(data)}"
        )
    pool = data[pos : pos + c3]

    id_to_hash = {sid_x ^ magic: h for h, sid_x in b2}
    entries: list[W3StringEntry] = []
    for sid_x, off, byte_len in b1:
        sid = sid_x ^ magic
        raw = pool[off : off + byte_len]
        text = xor_v164(raw, magic).decode("utf-8")
        entries.append(W3StringEntry(string_id=sid, key_hash=id_to_hash.get(sid), text=text))

    entries.sort(key=lambda e: e.string_id)
    return W3StringsFile(version=version, key1=key1, key2=key2, magic=magic, entries=entries)


def encode_w3strings(
    entries: list[W3StringEntry],
    out_path: str | Path,
    lang: str = "en",
    key1: int | None = None,
    key2: int | None = None,
    magic: int | None = None,
) -> None:
    """Encode entries into a Witcher 3 Next-Gen (.w3strings v164 UTF-8) file."""
    if key1 is None or key2 is None or magic is None:
        lang_lower = lang.lower()
        if lang_lower not in LANG_KEYS:
            raise ValueError(f"Unknown language {lang!r}; choose from {sorted(LANG_KEYS)}")
        k1, k2, mg = LANG_KEYS[lang_lower]
        key1 = k1 if key1 is None else key1
        key2 = k2 if key2 is None else key2
        magic = mg if magic is None else magic

    pool = bytearray()
    b1_records: list[tuple[int, int, int]] = []
    b2_records: list[tuple[int, int]] = []

    for entry in entries:
        raw = entry.text.encode("utf-8")
        enc = xor_v164(raw, magic)
        off = len(pool)
        pool.extend(enc)
        pool.append(0)  # Unencrypted null terminator
        sid_x = entry.string_id ^ magic
        b1_records.append((sid_x, off, len(raw)))
        if entry.key_hash is not None:
            b2_records.append((entry.key_hash, sid_x))

    b1_records.sort(key=lambda x: x[0])
    b2_records.sort(key=lambda x: x[0])

    out = bytearray()
    out.extend(MAGIC_HEADER)
    out.extend(struct.pack("<IH", VERSION_V164, key1))
    out.extend(write_bit6(len(b1_records)))
    for sid_x, off, byte_len in b1_records:
        out.extend(struct.pack("<III", sid_x, off, byte_len))
    out.extend(write_bit6(len(b2_records)))
    for key_hash, sid_x in b2_records:
        out.extend(struct.pack("<II", key_hash, sid_x))
    out.extend(write_bit6(len(pool)))
    out.extend(pool)
    out.extend(struct.pack("<H", key2))

    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(bytes(out))
