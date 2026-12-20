#!/usr/bin/env python3
"""Count the tool changes where the new head is lowered to layer height before it moves.

After `T<n>` the U1 leaves the new head at its dock exit. Snapmaker Orca 2.4.1 sometimes writes
`G1 Z<layer>` as the first move after it, so the head comes down at the dock and travels to the
prime tower at the height of the layer in progress, through whatever is in the way
(https://github.com/Snapmaker/OrcaSlicer/issues/1168, docs/orca-2.4.1-dock-travel.md).
This reads the G-code as text, in a second, without the firmware. It tells you whether the file
has such tool changes, not whether the head touches the part: that needs the dry run.

Usage: python3 dock_drops.py file.gcode|file.gcode.gz|sliced.3mf
Exit code: 0 none at the height already printed, 1 at least one, 2 not a sliced file.
"""
import gzip
import os
import re
import sys
import tempfile
import zipfile

TOOL = re.compile(r"^T\d+\s*(;.*)?$")
MOVE = re.compile(r"^G[0-3]\s")
AXIS = re.compile(r"\b([XYZ])-?[\d.]")
PLATE = re.compile(r"Metadata/plate_(\d+)\.gcode$")


def plates(path):
    """Numbers of the sliced plates in a .3mf, in order; empty for a plain G-code file."""
    if not zipfile.is_zipfile(path):
        return []
    with zipfile.ZipFile(path) as z:
        return sorted(int(m.group(1)) for m in (PLATE.match(n) for n in z.namelist()) if m)


def each_plate(path, run):
    """Call run(gcode path) for every plate of a .3mf; 1 if any plate is reported, else the worst code."""
    codes = {}
    for n in plates(path):
        print(f"=== plate {n}")
        with tempfile.TemporaryDirectory() as d, zipfile.ZipFile(path) as z:
            one = os.path.join(d, f"plate_{n}.gcode")
            with open(one, "wb") as f:
                f.write(z.read(f"Metadata/plate_{n}.gcode"))
            codes[n] = run(one)
    bad = [str(n) for n, rc in codes.items() if rc == 1]
    unread = [str(n) for n, rc in codes.items() if rc not in (0, 1)]
    print(f"=== {len(codes)} plates: " + (f"reported on plate {', '.join(bad)}" if bad else "none reported")
          + (f"; could not check plate {', '.join(unread)}" if unread else ""))
    return 1 if bad else 2 if unread else 0


def read_lines(path):
    if zipfile.is_zipfile(path):
        found = plates(path)
        if not found:
            raise ValueError("no sliced plate in this .3mf (slice it and export the plate first)")
        if len(found) > 1:  # reading one and staying quiet about the rest would call them fine
            raise ValueError(f"{len(found)} sliced plates in this .3mf: run tools/check.py, which reads them all, "
                             "or export one plate")
        with zipfile.ZipFile(path) as z:
            return z.read(f"Metadata/plate_{found[0]}.gcode").decode("utf-8", "replace").split("\n")
    with open(path, "rb") as f:
        raw = f.read()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return raw.decode("utf-8", "replace").split("\n")


def find(lines):
    """Return (tool changes, [(line number of the Z move, text)] for those that lower Z first).

    Tool changes are counted from the first layer change on: the head selected in the start
    G-code is primed by the start macro, not sent to the tower.
    """
    total, drops, waiting, started = 0, [], False, False
    for n, line in enumerate(lines, 1):
        line = line.strip()
        if line.startswith(";LAYER_CHANGE"):
            started = True
        elif started and TOOL.match(line):
            total, waiting = total + 1, True
        elif waiting and MOVE.match(line):
            axes = set(AXIS.findall(line.split(";")[0]))
            if not axes:
                continue  # extruder only
            if axes == {"Z"}:
                drops.append((n, line))
            waiting = False
    return total, drops


def at_printed_height(lines, drops, clearance=0.05):
    """The drops that end within `clearance` mm of the highest point extruded so far, or below it.
    A drop that stops a hop above everything printed (OrcaSlicer 2.5.0-rc, by object) cannot touch."""
    at, out, z, top = dict(drops), [], 0.0, 0.0
    for n, line in enumerate(lines, 1):
        code = line.split(";")[0]
        if not MOVE.match(code):
            continue
        mz = re.search(r"\bZ(-?\d*\.?\d+)", code)
        if mz:
            z = float(mz.group(1))
            if n in at and z <= top + clearance:
                out.append((n, at[n]))
        e = re.search(r"\bE(\d*\.?\d+)", code)  # positive E with XY: plastic laid at this height
        if e and float(e.group(1)) > 0 and re.search(r"[XY]-?[\d.]", code):
            top = max(top, z)
    return out


def primes(lines, drops):
    """[(line number, mm)] of the un-retracts pushed out at the dock: after a Z drop, an
    extruder-only move with positive E that comes before the first XY move. That plastic comes
    out in the air and rides to the prime tower on the nozzle."""
    out = []
    for n, _ in drops:
        for k in range(n, min(n + 20, len(lines))):   # lines[n] is the line after the drop
            code = lines[k].split(";")[0].strip()
            if not MOVE.match(code):
                continue
            if AXIS.search(code):
                break
            e = re.search(r"\bE(\d*\.?\d+)", code)
            if e:
                out.append((k + 1, float(e.group(1))))
                break
    return out


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip())
        return 2
    try:
        lines = read_lines(argv[1])
    except (OSError, ValueError) as e:
        print("dock_drops: %s" % e)
        return 2
    total, drops = find(lines)
    if not total:
        print("dock_drops: no tool change after the first layer in this file")
        return 2
    print("%d of %d tool changes lower Z before the first XY move" % (len(drops), total))
    for n, line in drops[:5]:
        print("  line %d: %s" % (n, line))
    if len(drops) > 5:
        print("  ... and %d more, last at line %d" % (len(drops) - 5, drops[-1][0]))
    low = at_printed_height(lines, drops)
    if len(low) < len(drops):
        print("%d of those %d end above everything printed so far (a hop, as when printing by object), not counted"
              % (len(drops) - len(low), len(drops)))
    drops = low
    pr = primes(lines, drops)
    if pr:
        print("%d of those %d also un-retract at the dock, before the head moves (first: line %d, %g mm; %g mm in total)"
              % (len(pr), len(drops), pr[0][0], pr[0][1], round(sum(mm for _, mm in pr), 2)))
    return 1 if drops else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
