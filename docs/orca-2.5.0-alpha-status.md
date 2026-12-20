# Snapmaker Orca 2.5.0-alpha: the dock travel and the "No sparse layers" tower

Checked on 17 Dec 2026 with the official `Snapmaker_Orca_mac_arm_v2.5.0-alpha.dmg` (SHA-256
`052c6cd4bc3138baeab68aabdad67655dd33975f0c55dcfd75932d61f18d871b`), command line
(`--allow-newer-file --slice <plate>`), macOS, Apple silicon. The 2.4.2 column is the November release, sliced from the same
projects on the same machine. "Firmware" is the U1 firmware 2.1.0 replay of this repository. Nothing was printed.

## Dock travel, [#1168](https://github.com/Snapmaker/OrcaSlicer/issues/1168): fixed in every project we have

Tool changes that lower Z at the dock (`tools/dock_drops.py`):

| Project | 2.4.2 | 2.5.0-alpha | 2.5.0-alpha on the firmware |
|---|---|---|---|
| KOI Fish (owner's project, tower left back) | 222 of 453 | 0 of 453 | first 6 layers: 0 `CROSSING` (2.4.2, first 4 layers: 1 `CROSSING` and 1 `SCAR` from the dock) |
| Bounding Bunny, plate 3 (owner's project, tower right back) | 94 of 186 | 0 of 186 | first 4 layers: 0 `CROSSING` (2.4.2: 1 `CROSSING` and 1 `SCAR` from the dock) |
| `tower-right-edge-orca-2.4.1.3mf`, tower at X236.5 | 8 of 15 | 0 of 15 | clean (2.4.2: 3 `CROSSING`, 1 `SCAR`) |
| same, "Wall gap" off | 15 of 15 | 0 of 15 | clean |
| same, "Wall gap" off, rectangle tower at X225 | 15 of 15 | 0 of 15 | clean (2.4.2: 1 `SCAR`, 7 `CROSSING`) |

The two owner projects are too large to replay whole here (about 220 MB of G-code each), so only their first layers went through the
firmware; the counts of tool changes are for the whole file. Cutting a file leaves its last layers uncovered, so these replays also
list `SCAR` lines for short travels inside the part, in both versions (KOI at 4 layers 59 and 70, bunny 51 and 83). On the KOI plate
the ones at Z0.85 went away when two more layers were kept; 9 at Z0.65 stayed and were not looked into. None starts at the dock on
2.5.0-alpha.

The tower is in the same place in both versions (X231.6..269.1 on the small plate). The new head now goes to the tower at the
lifted height, lowers there, and only then un-retracts, also with "Wall gap" off:

```
G1 X259.092 Y121.9 F30000
G1 Z.45 F1200
G1 E10 F1800
```

The final purge scar ([#1149](https://github.com/Snapmaker/OrcaSlicer/issues/1149)) stays fixed: the two-colour sign is clean on the firmware.

## "No sparse layers", [#966](https://github.com/Snapmaker/OrcaSlicer/issues/966): unsafe layouts are refused

The tower is still printed at its own low height (Z0.2 with the part at Z37.85); that is how the option works. What is new is that
the slicer checks the layout, as it does for by-object printing. Same 40 x 40 x 38 mm block, colour change at Z38:

| Tower | 2.4.2 | 2.5.0-alpha |
|---|---|---|
| 18 mm beside the block | slices, no warning | refused |
| 93 mm away, same Y band (the rod would meet the block) | slices, no warning | refused |
| 104 mm away, no shared Y band (`no-sparse-layers-project.3mf`) | slices | slices, clean on the firmware |
| in front, block between the tower and the docks (`no-sparse-layers-tower-in-front-project.3mf`) | slices; on the firmware the new head goes through the block at Z1.7 | slices; the head rises to Z38.05 before it leaves the tower, clean on the firmware |

The refusal reads: *The relative position of the model and the prime tower does not meet the requirements of the "No sparse layers"
feature. Please adjust their relative positions, lower the model height, or turn off "No sparse layers".*

`tools/tower_below_print.py` still reports the two layouts that slice, because it only compares heights. On a file from 2.5.0-alpha
or later, read its clearance lines and run the firmware replay before taking it as a problem.

## Still there

Dropped tool changes, [#1124](https://github.com/Snapmaker/OrcaSlicer/issues/1124): not fixed. Re-sliced on 20 Dec 2026 from the
reporter's gist, unchanged, with the 2.4.2 release and this alpha (same command line as the issue):

| run | 2.4.2 | 2.5.0-alpha |
|---|---|---|
| `process.json` + `original.3mf` | `0.00, 0.00, 0.00, 6.88` g, `T3` only, no `; toolchange #N` | same |
| `check-categories.json` (all four `filament_adhesiveness_category` entries) | `0.00, 0.00, 5.91, 1.09` g, `T2` and `T3`, 9 tool changes | same |

All four runs exit 0. `tools/dropped_toolchanges.py` exits 1 on both broken files and 0 on both workaround files; the alpha file is
[`examples/dropped-toolchanges-orca-2.5.0-alpha.gcode.gz`](../examples/dropped-toolchanges-orca-2.5.0-alpha.gcode.gz) and runs in
the tests. On 20 Dec another U1 owner [reported the same on 2.4.2](https://github.com/Snapmaker/OrcaSlicer/issues/1124) with an
11-plate project: the full six-entry array brought back 43 tool changes on three plates, and `tools/dropped_toolchanges.py` [flagged exactly those three](https://github.com/Snapmaker/OrcaSlicer/issues/1124#issuecomment-7892188900) out of 11. The fix proposed in #1139 is not in this
alpha.

`tools/check.py` on the KOI project still reports the brim of an object printed by another head than the object itself
([forum 44193](https://forum.snapmaker.com/t/44193)).

Not checked on this build: the other rows of [orca-2.4.2-alpha-status.md](orca-2.4.2-alpha-status.md), Windows and Linux builds, the
GUI, and a printed part. It is an alpha.
