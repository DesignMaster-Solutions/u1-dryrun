# Snapmaker Orca 2.4.2-alpha: which of these problems are still in the sliced file

Checked on 17 Nov 2026 with the official `Snapmaker_Orca_Mac_universal_V2.4.2-alpha.dmg` (command line, macOS, Apple silicon),
re-running the same inputs that were sliced with 2.4.1. Sliced files read as text; nothing was printed.

| Issue | What the file shows | 2.4.1 | 2.4.2-alpha | Check |
|---|---|---|---|---|
| [#1064](https://github.com/Snapmaker/OrcaSlicer/issues/1064) | "Small area flow compensation" on, moves identical to off | 444 short lines at full flow | same, 444 | `tools/small_area_flow.py` |
| [#1066](https://github.com/Snapmaker/OrcaSlicer/issues/1066) | `z_offset` 0.05 lost on the first move down (no tower / tower) | 204 of 4,512 / 4 of 25,338 moves | same counts | `tools/z_offset_lost.py` |
| [#1073](https://github.com/Snapmaker/OrcaSlicer/issues/1073) | bed heated for a support filament that is not on the first layer | `M190 S80` in both cases | same | `tools/bed_hotter_than_first_layer.py` |
| [#1083](https://github.com/Snapmaker/OrcaSlicer/issues/1083) | no tower: the new head comes down before the XY move | 50 of 50 tool changes | same, 50 of 50 | `tools/dock_drops.py` |
| [#1119](https://github.com/Snapmaker/OrcaSlicer/issues/1119) | project + two filament files with one name: tower switched off | `enable_prime_tower = 0`, 2.16 / 2.11 g | same | settings block |
| [#1124](https://github.com/Snapmaker/OrcaSlicer/issues/1124) | reporter's gist: two colours, one head selected | `0, 0, 0, 6.88` g, `T3` only | same; workaround file gives 5.91 / 1.09 g on `T2`, `T3` | `tools/dropped_toolchanges.py` |
| [#1085](https://github.com/Snapmaker/OrcaSlicer/issues/1085) | tool-change retraction taken from another slot | 3 wrong rows | 2 of the 3 fixed (the filament's own value is used); a nil value on a shifted slot is still wrong, and a head with no filament value now gets head 1's printer value (new). Same fallback measured for `wipe_distance` and `z_hop_types` on 2.4.1 and 2.4.2-alpha (not new) | `tools/toolchange_retraction.py` |
| [#966](https://github.com/Snapmaker/OrcaSlicer/issues/966) | "No sparse layers": colour change at Z38 on a 38 mm block, the tower is printed far below the part (forum topic 44225) | `G1 Z.2` with the part at Z37.85 | same, `G1 Z.2` with the part at Z37.85; no warning in the slice log | `tools/tower_below_print.py` |
| [#1149](https://github.com/Snapmaker/OrcaSlicer/issues/1149) | final purge travel without a lift | present | gone | `tools/lift_final_purge.py` |
| [#717](https://github.com/Snapmaker/OrcaSlicer/issues/717) | gradient mixed filament, 80% to 20% on a whole cube: share of filament 1 in five height bands | 57, 50, 50, 50, 44 % by default; 78, 62, 50, 38, 25 % with the three sub-layer options | same in all four rows; the options are still off by default on the command line | `tools/mix_by_height.py` |

Example files from the alpha: `examples/small-area-flow-orca-2.4.2-alpha.gcode.gz`, `examples/dropped-toolchanges-orca-2.4.2-alpha.gcode.gz`,
`examples/toolchange-retraction-printer-value-orca-2.4.2-alpha.gcode.gz`, `examples/no-sparse-layers-orca-2.4.2-alpha.gcode.gz`, `examples/sign-orca-2.4.2-alpha-linux.gcode.gz`.

Not checked on the alpha: #1068, #1103, #1117, #1118, #1130, the forum topic on brim, the fixed-ratio mixed filament case of release note 9, Windows and Linux builds (except the sign), and the GUI.

## The 2.4.2 release (27 Nov 2026), two of the rows re-checked

Checked on 4 Dec 2026 with the official `Snapmaker_Orca_Mac_universal_V2.4.2.dmg` (SHA-256 `4fcac3352090892a7f7c497483843dd60675bfdd9d51a04371ece1ef60d79549`), command line
(`--allow-newer-file --slice 0`), macOS, Apple silicon, from the same two projects in `examples/`. Text only; neither file was run
through the firmware or printed.

| Issue | Project | 2.4.1 | 2.4.2-alpha | 2.4.2 | Check |
|---|---|---|---|---|---|
| [#1168](https://github.com/Snapmaker/OrcaSlicer/issues/1168) | `tower-right-edge-orca-2.4.1.3mf`, tower at X236.5 Y100 | 8 of 15 tool changes lower Z at the dock | 8 of 15 | 8 of 15, all 8 also un-retract there (80 mm) | `tools/dock_drops.py` |
| [#966](https://github.com/Snapmaker/OrcaSlicer/issues/966) | `no-sparse-layers-project.3mf`, colour change at Z38 | tower at Z0.2 with the part at Z37.85 | same | same, 37.65 mm below the part, no warning | `tools/tower_below_print.py` |

Snapmaker wrote on #1168 (12 Nov) that the December version would fix it; 2.4.2 is the November release and does not. Until it ships,
the workaround in [orca-2.4.1-dock-travel.md](orca-2.4.1-dock-travel.md) (tower 5.6 mm further from the right edge on this plate) still
applies. Files: `examples/tower-right-edge-orca-2.4.2.gcode.gz`, `examples/no-sparse-layers-orca-2.4.2.gcode.gz`. The other rows were not
re-checked on the release.
