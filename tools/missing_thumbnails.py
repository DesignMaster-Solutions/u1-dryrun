#!/usr/bin/env python3
"""Tell whether a sliced file is missing or hiding the thumbnails its own settings ask for.

The settings block says which previews the printer gets (`; thumbnails = 48x48/PNG, 300x300/PNG` on the
U1), and the slicer writes each one as a `; thumbnail begin WxH ...` block at the top of the G-code.
This script checks both that every requested block is present (a Snapmaker Orca Linux CLI slice writes
none of them: Snapmaker/OrcaSlicer#1298, fix in #1299) and that each PNG block actually decodes to a
non-blank, visible render at the declared size (black parts clamped to 0.2 grey fade on the dark U1
screen: forum 44554, fix in Snapmaker/OrcaSlicer#1325).

Usage: python3 missing_thumbnails.py file.gcode|file.gcode.gz|sliced.3mf
Exit code: 0 every asked-for thumbnail is present and visible, 1 missing/broken/blank/dark, 2 none asked / not sliced.
"""
import base64
import binascii
import re
import struct
import sys
import zlib

from dock_drops import read_lines

ASKED = re.compile(r"^; thumbnails = (.*)$")
SIZE = re.compile(r"(\d+)x(\d+)")
BLOCK_BEGIN = re.compile(r"^; thumbnail(?:_(\w+))? begin (\d+)x(\d+)\b")
BLOCK_END = re.compile(r"^; thumbnail(?:_\w+)? end\b")
PNG_SIG = b"\x89PNG\r\n\x1a\n"
DARK_P90_THRESHOLD = 0.25


def decode_png_lumas(raw):
    """Decode an 8-bit non-interlaced PNG (stdlib only) -> (width, height, sorted visible Rec.709 lumas)."""
    if len(raw) < 33 or raw[:8] != PNG_SIG:
        raise ValueError("not a PNG")
    pos = 8
    w = h = depth = ctype = interlace = None
    idat = bytearray()
    plte = trns = None
    saw_iend = False
    while pos + 8 <= len(raw):
        length, kind = struct.unpack(">I4s", raw[pos:pos + 8])
        end = pos + 8 + length
        if end + 4 > len(raw):
            raise ValueError("truncated PNG chunk")
        chunk = raw[pos + 8:end]
        pos = end + 4
        if kind == b"IHDR":
            if length != 13:
                raise ValueError("bad IHDR")
            w, h, depth, ctype, comp, flt, interlace = struct.unpack(">IIBBBBB", chunk)
            if comp != 0 or flt != 0:
                raise ValueError("unsupported PNG compression/filter")
        elif kind == b"IDAT":
            idat.extend(chunk)
        elif kind == b"PLTE":
            plte = chunk
        elif kind == b"tRNS":
            trns = chunk
        elif kind == b"IEND":
            saw_iend = True
            break
    if not saw_iend or not w or not h:
        raise ValueError("incomplete PNG")
    if depth != 8 or interlace != 0 or ctype not in (0, 2, 3, 4, 6):
        raise ValueError(f"unsupported PNG format depth={depth} ctype={ctype} interlace={interlace}")
    bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    stride = w * bpp
    data = zlib.decompress(bytes(idat))
    if len(data) < h * (stride + 1):
        raise ValueError("truncated PNG image data")
    prev = bytearray(stride)
    lumas = []
    idx = 0
    for _ in range(h):
        ftype = data[idx]
        idx += 1
        row = bytearray(data[idx:idx + stride])
        idx += stride
        if ftype == 1:
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row[i] = (row[i] + pr) & 0xFF
        elif ftype != 0:
            raise ValueError(f"unknown PNG filter {ftype}")
        prev = row
        for x in range(0, stride, bpp):
            if ctype == 6:
                r, g, b, a = row[x], row[x + 1], row[x + 2], row[x + 3]
            elif ctype == 2:
                r, g, b, a = row[x], row[x + 1], row[x + 2], 255
            elif ctype == 0:
                r = g = b = row[x]
                a = 255
            elif ctype == 4:
                r = g = b = row[x]
                a = row[x + 1]
            else:
                pi = row[x]
                if plte is None or pi * 3 + 2 >= len(plte):
                    raise ValueError("palette index out of range")
                r, g, b = plte[pi * 3], plte[pi * 3 + 1], plte[pi * 3 + 2]
                a = trns[pi] if (trns and pi < len(trns)) else 255
            if a >= 16:
                lumas.append((0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0)
    lumas.sort()
    return w, h, lumas


def inspect(lines):
    """Return (asked_sizes, blocks) where blocks maps 'WxH' -> dict(fmt, status, detail)."""
    asked = set()
    blocks = {}
    cur = None  # (size, fmt, w, h, chunks)
    for raw_line in lines:
        line = raw_line.strip()
        if cur is not None:
            if BLOCK_END.match(line):
                size, fmt, dw, dh, chunks = cur
                cur = None
                blocks[size] = _audit_block(fmt, dw, dh, "".join(chunks))
                continue
            if line.startswith(";") and not ASKED.match(line) and not BLOCK_BEGIN.match(line):
                cur[4].append(line[1:].strip())
                continue
            # Directive, next block, or non-comment line before end marker means truncated block
            size, fmt, dw, dh, _ = cur
            cur = None
            blocks[size] = {"fmt": fmt, "status": "broken", "detail": "missing end marker"}
        m = BLOCK_BEGIN.match(line)
        if m:
            fmt = (m.group(1) or "PNG").upper()
            dw, dh = int(m.group(2)), int(m.group(3))
            cur = (f"{dw}x{dh}", fmt, dw, dh, [])
            continue
        m = ASKED.match(line)
        if m:
            asked |= {f"{w}x{h}" for w, h in SIZE.findall(m.group(1))}
    if cur is not None:
        size, fmt, _, _, _ = cur
        blocks[size] = {"fmt": fmt, "status": "broken", "detail": "unterminated block"}
    return sorted(asked), blocks


def _audit_block(fmt, dw, dh, b64):
    try:
        raw = base64.b64decode(b64, validate=True)
    except (binascii.Error, ValueError) as e:
        return {"fmt": fmt, "status": "broken", "detail": f"invalid base64 ({e})"}
    if fmt == "JPG":
        if raw[:3] != b"\xff\xd8\xff":
            return {"fmt": fmt, "status": "broken", "detail": "not a JPEG"}
        return {"fmt": fmt, "status": "ok", "detail": f"{dw}x{dh} JPEG ({len(raw)} B)"}
    try:
        w, h, lumas = decode_png_lumas(raw)
    except (ValueError, zlib.error) as e:
        return {"fmt": fmt, "status": "broken", "detail": str(e)}
    if (w, h) != (dw, dh):
        return {"fmt": fmt, "status": "broken", "detail": f"PNG is {w}x{h}, header says {dw}x{dh}"}
    if not lumas:
        return {"fmt": fmt, "status": "blank", "detail": "0 opaque pixels (fully transparent)"}
    p90 = lumas[int((len(lumas) - 1) * 0.9)]
    pct = 100.0 * len(lumas) / (w * h)
    if p90 < DARK_P90_THRESHOLD:
        return {"fmt": fmt, "status": "dark", "detail": f"p90 luma {p90:.2f} ({pct:.1f}% opaque)"}
    return {"fmt": fmt, "status": "ok", "detail": f"p90 luma {p90:.2f} ({pct:.1f}% opaque)"}


def find(lines):
    """Return (sizes the settings ask for, sizes that have a thumbnail block), each as a sorted list of 'WxH'."""
    asked, blocks = inspect(lines)
    return asked, sorted(blocks)


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip().split("\n\n")[-1])
        return 2
    try:
        asked, blocks = inspect(read_lines(argv[1]))
    except (OSError, ValueError) as e:
        print(f"not a sliced file: {e}")
        return 2
    if not asked:
        print("the settings ask for no thumbnail")
        return 2
    missing = [s for s in asked if s not in blocks]
    problems = []
    if missing:
        problems.append(
            f"MISSING thumbnails {', '.join(missing)} (asked for {', '.join(asked)}): the printer screen and the web UI "
            "show no preview of this file. A Snapmaker Orca command-line slice on Linux does this "
            "(Snapmaker/OrcaSlicer#1298); slice in the app, or with a build that has #1299."
        )
    for s in asked:
        info = blocks.get(s)
        if not info or info["status"] == "ok":
            continue
        if info["status"] == "broken":
            problems.append(f"BROKEN thumbnail {s}: {info['detail']}")
        elif info["status"] == "blank":
            problems.append(f"BLANK thumbnail {s}: {info['detail']}")
        elif info["status"] == "dark":
            problems.append(
                f"DARK thumbnail {s} ({info['detail']}): black parts clamped to 0.2 grey fade into the dark U1 screen "
                "(forum 44554, fix in Snapmaker/OrcaSlicer#1325)."
            )
    if problems:
        for line in problems:
            print(line)
        return 1
    summary = ", ".join(f"{s} ({blocks[s]['detail']})" for s in asked)
    print(f"thumbnails ok: {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
