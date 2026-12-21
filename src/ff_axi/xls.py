"""A minimal reader for the numbers in one worksheet of an old .xls (BIFF8) workbook.

Standard library only. It returns stored numbers, and for a formula the value that Excel
stored with it. Text cells are left out, and nothing is evaluated. Formats: [MS-CFB] for the
compound file and [MS-XLS] for the records.
"""

from __future__ import annotations

import struct

from .errors import EXIT_DATA, AxiError

_MAGIC = bytes.fromhex("d0cf11e0a1b11ae1")
_END = 0xFFFFFFFA  # sector numbers from here on are markers, not sectors
_BOF, _EOF, _BOUNDSHEET = 0x0809, 0x000A, 0x0085
_NUMBER, _RK, _MULRK, _FORMULA = 0x0203, 0x027E, 0x00BD, 0x0006


def _workbook_stream(raw: bytes) -> bytes:
    """The bytes of the stream named Workbook inside the compound file."""
    if raw[:8] != _MAGIC:
        raise ValueError("not a compound file")
    size = 1 << struct.unpack_from("<H", raw, 30)[0]

    def sector(n: int) -> bytes:
        block = raw[(n + 1) * size : (n + 2) * size]
        if not block:
            raise ValueError("sector outside the file")
        return block

    def words(block: bytes) -> list[int]:
        return list(struct.unpack(f"<{len(block) // 4}I", block))

    fat_sectors = list(struct.unpack_from("<109I", raw, 76))
    more = struct.unpack_from("<I", raw, 68)[0]
    while more < _END:
        *entries, more = words(sector(more))
        fat_sectors += entries
    fat = [n for s in fat_sectors if s < _END for n in words(sector(s))]

    def chain(first: int) -> bytes:
        out, at, seen = [], first, 0
        while at < _END:
            out.append(sector(at))
            at, seen = fat[at], seen + 1
            if seen > len(fat):
                raise ValueError("loop in the sector chain")
        return b"".join(out)

    directory = chain(struct.unpack_from("<I", raw, 48)[0])
    for i in range(0, len(directory), 128):
        entry = directory[i : i + 128]
        name = entry[: max(struct.unpack_from("<H", entry, 64)[0] - 2, 0)].decode("utf-16-le")
        if name == "Workbook":
            first, length = struct.unpack_from("<II", entry, 116)
            if length < struct.unpack_from("<I", raw, 56)[0]:
                raise ValueError("workbook in the mini stream is not supported")
            return chain(first)[:length]
    raise ValueError("no Workbook stream")


def rk_number(rk: int) -> float:
    """A packed RK number: bit 1 marks an integer, bit 0 a value stored times 100."""
    if rk & 2:
        signed = rk - (1 << 32) if rk & 0x80000000 else rk
        value = float(signed >> 2)
    else:
        value = struct.unpack("<d", struct.pack("<II", 0, rk & 0xFFFFFFFC))[0]
    return value / 100 if rk & 1 else value


def _records(stream: bytes, at: int):
    while at + 4 <= len(stream):
        kind, length = struct.unpack_from("<HH", stream, at)
        yield kind, stream[at + 4 : at + 4 + length]
        at += 4 + length


def _sheet_offset(stream: bytes, sheet: str) -> int:
    found = {}
    for kind, body in _records(stream, 0):
        if kind == _BOUNDSHEET:
            count, wide = body[6], body[7] & 1
            text = body[8 : 8 + count * (1 + wide)]
            name = text.decode("utf-16-le" if wide else "latin-1")
            found[name] = struct.unpack_from("<I", body)[0]
        elif kind == _EOF:
            break
    if sheet not in found:
        raise AxiError("parse_error", f"no worksheet {sheet!r}, found {list(found)}", EXIT_DATA)
    return found[sheet]


def read_numbers(payload: bytes, sheet: str) -> dict[tuple[int, int], float]:
    """Stored numbers of a worksheet by (row, column), both counted from zero."""
    try:
        stream = _workbook_stream(payload)
        out: dict[tuple[int, int], float] = {}
        depth = 0
        for kind, body in _records(stream, _sheet_offset(stream, sheet)):
            if kind == _BOF:
                depth += 1  # an embedded chart has its own BOF and EOF
            elif kind == _EOF:
                depth -= 1
                if depth == 0:
                    break
            elif depth != 1:
                continue
            elif kind == _NUMBER:
                row, col, _, value = struct.unpack("<HHHd", body[:14])
                out[row, col] = value
            elif kind == _RK:
                row, col, _, rk = struct.unpack("<HHHI", body[:10])
                out[row, col] = rk_number(rk)
            elif kind == _MULRK:
                row, first = struct.unpack_from("<HH", body)
                for i in range((len(body) - 6) // 6):
                    out[row, first + i] = rk_number(struct.unpack_from("<I", body, 6 + 6 * i)[0])
            elif kind == _FORMULA:
                row, col = struct.unpack_from("<HH", body)
                if body[12:14] != b"\xff\xff":  # 0xFFFF marks text, a flag or an error
                    out[row, col] = struct.unpack_from("<d", body, 6)[0]
        return out
    except (struct.error, ValueError, IndexError) as exc:
        raise AxiError("bad_archive", f"not a readable .xls workbook: {exc}", EXIT_DATA) from exc
