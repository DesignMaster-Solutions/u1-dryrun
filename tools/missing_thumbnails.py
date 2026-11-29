#!/usr/bin/env python3
"""Tell whether a sliced file is missing the thumbnails its own settings ask for.

The settings block says which previews the printer gets (`; thumbnails = 48x48/PNG, 300x300/PNG` on the
U1), and the slicer writes each one as a `; thumbnail begin WxH ...` block at the top of the G-code. A
Snapmaker Orca command-line slice on Linux writes none of them (Snapmaker/OrcaSlicer#1298, fix in #1299),
so the file prints fine but shows no preview on the printer's screen or in the web UI.

Usage: python3 missing_thumbnails.py file.gcode|file.gcode.gz|sliced.3mf
Exit code: 0 every asked-for thumbnail is there, 1 some are missing, 2 the file asks for none / not sliced.
"""
import re
import sys

from dock_drops import read_lines

ASKED = re.compile(r"^; thumbnails = (.*)$")
SIZE = re.compile(r"(\d+)x(\d+)")
BLOCK = re.compile(r"^; thumbnail(?:_\w+)? begin (\d+)x(\d+)\b")


def find(lines):
    """Return (sizes the settings ask for, sizes that have a thumbnail block), each as a sorted list of 'WxH'."""
    asked, present = set(), set()
    for line in lines:
        line = line.strip()
        m = BLOCK.match(line)
        if m:
            present.add(f"{m.group(1)}x{m.group(2)}")
            continue
        m = ASKED.match(line)
        if m:
            asked |= {f"{w}x{h}" for w, h in SIZE.findall(m.group(1))}
    return sorted(asked), sorted(present)


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip().split("\n\n")[-1])
        return 2
    try:
        asked, present = find(read_lines(argv[1]))
    except (OSError, ValueError) as e:
        print(f"not a sliced file: {e}")
        return 2
    if not asked:
        print("the settings ask for no thumbnail")
        return 2
    missing = [s for s in asked if s not in present]
    if not missing:
        print(f"thumbnails present: {', '.join(asked)}")
        return 0
    print(f"MISSING thumbnails {', '.join(missing)} (asked for {', '.join(asked)}): the printer screen and the web UI "
          "show no preview of this file. A Snapmaker Orca command-line slice on Linux does this "
          "(Snapmaker/OrcaSlicer#1298); slice in the app, or with a build that has #1299.")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
