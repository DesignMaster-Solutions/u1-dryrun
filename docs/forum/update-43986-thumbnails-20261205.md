Update, 5 December: thumbnail check (`tools/missing_thumbnails.py`) now decodes the PNG inside each preview block instead of stopping at the header line.

Two U1 screen preview issues came up recently:
1. Command-line slices on Linux omit the `; thumbnail begin WxH` blocks even when `; thumbnails = 48x48/PNG, 300x300/PNG` is set ([Snapmaker/OrcaSlicer#1298](https://github.com/Snapmaker/OrcaSlicer/issues/1298); open PR [#1299](https://github.com/Snapmaker/OrcaSlicer/pull/1299)).
2. Black parts rendered on a transparent background stay at Orca's 0.2 grey floor (`#333333`) and blend into the U1's dark screen ([forum 44554](https://forum.snapmaker.com/t/44554); open PR [Snapmaker/OrcaSlicer#1325](https://github.com/Snapmaker/OrcaSlicer/pull/1325)).

What `tools/missing_thumbnails.py` now checks (pure Python standard library, no extra packages):
- Missing blocks compared to `; thumbnails = ...` (`MISSING`, exit 1).
- Corrupt base64, invalid PNG header, truncated chunks, or IHDR dimensions that do not match the block header (`BROKEN`, exit 1).
- Valid PNG with zero opaque pixels, i.e. a blank transparent frame (`BLANK`, exit 1).
- Valid PNG whose 90th-percentile Rec. 709 luminance across opaque pixels is below 0.25, catching black parts stuck at the 0.2 floor (`DARK`, exit 1).

Tested results:
- Owner's real app-sliced file (`examples/helado-pipewrx-orca-2.4.1.gcode.gz`): exits 0, `300x300 (p90 luma 0.45, 24.8% opaque)` and `48x48 (p90 luma 0.45, 25.8% opaque)`.
- Linux command-line slice (`examples/sign-orca-2.4.1-linux.gcode.gz`): exits 1 (`MISSING thumbnails 300x300, 48x48`).
- Unit tests (`tests/test_missing_thumbnails.py`, 6/6 passing): corrupt payload, wrong IHDR size, fully transparent PNG, and a dark `#333333` render all exit 1; a `#666666` render at the 0.4 floor exits 0.

Limits: pixel decoding covers 8-bit non-interlaced PNGs (JPEG blocks check signature only), the dark and blank checks were verified against synthetic PNGs in unit tests rather than photographed on a physical U1 screen, and both `#1299` and `#1325` are still open PRs awaiting upstream review. This tool stays outside `tools/check.py` because our Linux CLI examples intentionally trigger the missing-block warning.

Repo: https://github.com/DesignMaster-Solutions/u1-dryrun
