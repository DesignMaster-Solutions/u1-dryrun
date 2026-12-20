Update, 20 December: a U1 owner used one of the checks on an 11-plate project, and it led me to a bug in this tool. v1.3.1 fixes it.

**What they found.** jeffscottmtl ran `tools/dropped_toolchanges.py` on an 11-plate, six-colour project sliced with Snapmaker Orca 2.4.2. [In their words](https://github.com/Snapmaker/OrcaSlicer/issues/1124#issuecomment-7892188900), it "flagged exactly plates 3, 4 and 7 in the broken export", and all 11 corrected files passed. By their count those three plates had lost 20, 7 and 16 tool changes, with no error from Orca. They then [added their own version of the check](https://github.com/jeffscottmtl/bl2u1/commit/64065e5e) to their fork of BL2U1, the Bambu Studio to Orca converter, so it stops the export when that happens. These are their runs. Nothing was printed.

**What I fixed.** They checked 11 separate G-code files. If you had given my tools one `.gcode.3mf` with all 11 plates inside, they would have read only the first plate and said the file was fine. If you checked a multi-plate `.3mf` with an earlier version, please check it again.

- `python3 tools/check.py project.gcode.3mf` now goes through every plate, and the last line names the bad ones: `=== 3 plates: reported on plate 10`.
- The firmware run does one plate at a time, says which one it ran, and takes `--plate N` for the others.

Download: https://github.com/DesignMaster-Solutions/u1-dryrun/releases/tag/v1.3.1
