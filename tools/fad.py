"""Parse and repack Genki PS1 .FAD archives (standard headered records + raw records)."""
from __future__ import annotations

import struct
from dataclasses import dataclass

SECTOR_SIZE = 2048

# Archive name -> (SLPS_015.49 file offset of (u16 start_sector, u16 sector_count) table, entry count)
# Verified in docs/re/disc.md. POSE.FAD uses a different internal format.
ARCHIVE_TABLES: dict[str, tuple[int, int]] = {
    "EVENT.FAD": (0x824C8, 161),
    "BGM.FAD": (0x8274C, 53),
    "FILES.FAD": (0x82820, 42),
    "WALL.FAD": (0x828C8, 6),
    "SCENA.FAD": (0x828E0, 42),
    "KBG.FAD": (0x82988, 119),
    "POSE.FAD": (0x82B64, 148),
    "SE.FAD": (0x82DB4, 148),
}

STANDARD_ARCHIVES = tuple(name for name in ARCHIVE_TABLES if name != "POSE.FAD")


@dataclass
class FadEntry:
    dest_addr: int
    data: bytes


@dataclass
class FadRecord:
    entries: list[FadEntry] | None = None
    raw: bytes | None = None

    @property
    def is_raw(self) -> bool:
        return self.raw is not None


def read_table(exe: bytes | bytearray, archive: str) -> list[tuple[int, int]]:
    """Read (start_sector, sector_count) entries for an archive from SLPS_015.49 bytes."""
    off, count = ARCHIVE_TABLES[archive]
    return [struct.unpack_from("<HH", exe, off + i * 4) for i in range(count)]


def write_table(exe: bytearray, archive: str, table: list[tuple[int, int]]) -> None:
    """Write (start_sector, sector_count) entries for an archive back into SLPS_015.49 bytes."""
    off, count = ARCHIVE_TABLES[archive]
    if len(table) != count:
        raise ValueError(f"{archive}: expected {count} table entries, got {len(table)}")
    for i, (start, sectors) in enumerate(table):
        if not (0 <= start <= 0xFFFF and 0 <= sectors <= 0xFFFF):
            raise ValueError(f"{archive}[{i}]: ({start}, {sectors}) out of u16 range")
        struct.pack_into("<HH", exe, off + i * 4, start, sectors)


def _pad_sector(data: bytes) -> bytes:
    rem = len(data) % SECTOR_SIZE
    return data if rem == 0 else data + b"\x00" * (SECTOR_SIZE - rem)


def try_parse_standard_record(rec: bytes) -> FadRecord | None:
    """Return a structured FadRecord if rec strictly matches the standard .FAD layout, else None."""
    if len(rec) < 0x18:
        return None
    hdr_size = struct.unpack_from("<I", rec, 0)[0]
    if hdr_size < 0x18 or hdr_size > len(rec) or (hdr_size - 12) % 12 != 0:
        return None
    if rec[hdr_size - 8 : hdr_size] != b"\x00" * 8:
        return None
    entry_count = (hdr_size - 12) // 12
    entries: list[FadEntry] = []
    pos = hdr_size
    for i in range(entry_count):
        dest, size, nxt = struct.unpack_from("<III", rec, 4 + i * 12)
        end = pos + size
        if end > len(rec):
            return None
        if i < entry_count - 1:
            if nxt != end:
                return None
            entries.append(FadEntry(dest, rec[pos:end]))
            pos = nxt
        else:
            if nxt != 0:
                return None
            if any(rec[end:]):
                return None
            entries.append(FadEntry(dest, rec[pos:end]))
    return FadRecord(entries=entries)


def parse_record(rec: bytes, *, allow_raw: bool = False) -> FadRecord:
    """Parse one sector-aligned .FAD record; raise ValueError if malformed and allow_raw is False."""
    parsed = try_parse_standard_record(rec)
    if parsed is not None:
        return parsed
    if allow_raw:
        return FadRecord(raw=rec)
    raise ValueError(f"record ({len(rec)} bytes) does not match standard .FAD layout")


def build_record(record: FadRecord) -> bytes:
    """Serialize one FadRecord to a 2048-byte sector-aligned byte string."""
    if record.is_raw:
        assert record.raw is not None
        return _pad_sector(record.raw)
    assert record.entries is not None and len(record.entries) > 0
    hdr_size = 4 + len(record.entries) * 12 + 8
    header = bytearray(hdr_size)
    struct.pack_into("<I", header, 0, hdr_size)
    pos = hdr_size
    payloads: list[bytes] = []
    for i, entry in enumerate(record.entries):
        size = len(entry.data)
        nxt = pos + size if i < len(record.entries) - 1 else 0
        struct.pack_into("<III", header, 4 + i * 12, entry.dest_addr, size, nxt)
        payloads.append(entry.data)
        pos += size
    return _pad_sector(bytes(header) + b"".join(payloads))


def unpack_archive(
    data: bytes,
    table: list[tuple[int, int]],
    *,
    allow_raw: bool = False,
) -> list[FadRecord]:
    """Unpack all records listed in table from a .FAD archive's raw bytes."""
    if len(data) % SECTOR_SIZE != 0:
        raise ValueError(f"archive length {len(data)} is not a multiple of {SECTOR_SIZE}")
    records: list[FadRecord] = []
    for i, (start, count) in enumerate(table):
        begin = start * SECTOR_SIZE
        end = (start + count) * SECTOR_SIZE
        if end > len(data):
            raise ValueError(f"record {i}: sectors {start}..{start + count} exceed archive ({len(data) // SECTOR_SIZE})")
        records.append(parse_record(data[begin:end], allow_raw=allow_raw))
    return records


def pack_archive(records: list[FadRecord]) -> tuple[bytes, list[tuple[int, int]]]:
    """Pack a sequence of FadRecords into (archive_bytes, [(start_sector, sector_count), ...])."""
    chunks: list[bytes] = []
    table: list[tuple[int, int]] = []
    sector = 0
    for rec in records:
        blob = build_record(rec)
        count = len(blob) // SECTOR_SIZE
        table.append((sector, count))
        chunks.append(blob)
        sector += count
    return b"".join(chunks), table
