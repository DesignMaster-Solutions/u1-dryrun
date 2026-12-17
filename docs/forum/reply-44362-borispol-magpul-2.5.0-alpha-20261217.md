@Mr.Borispol, @magpul, I promised you this in the [2.4.1 topic](https://forum.snapmaker.com/t/43745), which is archived now, so I am posting it here. The December build is out, Snapmaker Orca 2.5.0-alpha, and the head no longer comes down at the dock. I sliced the same projects again, unchanged (macOS, command line). Tool changes where the new head is lowered before it moves to the tower, 2.4.2 against 2.5.0-alpha:

- KOI Fish: 222 of 453, now 0 of 453
- Bounding Bunny, plate 3: 94 of 186, now 0 of 186
- Small plate, tower at the right edge: 8 of 15, now 0 of 15
- Small plate, "Wall gap" off and rectangle tower, as magpul uses it: 15 of 15, now 0 of 15

The head now goes to the tower first, lowers there, and only then un-retracts, so that filament no longer comes out at the dock either.

On the U1 firmware replay both small plates run clean. The KOI and Bunny files are too big to replay whole, so I ran only their first layers: the pass through the part on the way to the tower that 2.4.2 shows is gone.

Is it safe to leave 2.4.0? For this problem, yes, with 2.5.0-alpha. Not with 2.4.1 or 2.4.2, which still have it. But it is an alpha with many other changes and I have not printed anything, so I would run one short plate with the tower in its usual place before a long job, and keep 2.4.0 installed until the stable release.

To check your own file: `python3 dock_drops.py yourfile.gcode`, and "0 of N" is the safe answer. Full results: https://github.com/DesignMaster-Solutions/u1-dryrun/blob/main/docs/orca-2.5.0-alpha-status.md
