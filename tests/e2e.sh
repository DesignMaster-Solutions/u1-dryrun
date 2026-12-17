#!/bin/bash
# End-to-end: the real firmware on real slices. Usage: tests/e2e.sh [image]
image=${1:-u1-dryrun}
cd "$(dirname "$0")/../examples" || exit 2
run() {  # file expected_exit_code
  out=$(docker run --rm -v "$PWD:/work" "$image" "$1" --out "/tmp/$1")
  rc=$?
  echo "$out" | grep -E "moves|SCAR|CROSSING|ERROR|clean"
  if [ "$rc" != "$2" ]; then echo "FAIL $1: exit $rc, expected $2"; exit 1; fi
}
run sign-orca-2.4.0.gcode.gz 0
run sign-orca-2.4.1.gcode.gz 1
# The slicer fix for the same scar, built by the fork CI and sliced headless on Linux next to the official build.
run sign-orca-2.4.1-linux.gcode.gz 1
run sign-orca-2.4.1-patched-linux.gcode.gz 0
run ring-orcaslicer-2.4.2.gcode.gz 0
# The official 2.4.2-alpha AppImage on the same plate and command: the final purge is gone (finalize() is empty), clean.
run sign-orca-2.4.2-alpha-linux.gcode.gz 0
# A print that really scratched on a real U1 (file shared by its owner, see README): the same move must keep being flagged.
run helado-pipewrx-orca-2.4.1.gcode.gz 1
echo "$out" | grep -q 'SCAR line 130731 ' || { echo "FAIL helado: the scar at line 130731 moved or vanished"; exit 1; }
# Snapmaker/OrcaSlicer#1168 in 15 layers (docs/orca-2.4.1-dock-travel.md): a sliced project read straight from
# the .3mf; the head must keep being caught going through the part on its way from the dock to the tower.
run tower-right-edge-orca-2.4.1.3mf 1
[ "$(echo "$out" | grep -c "^CROSSING line \(9734\|14909\|20512\) ")" = 3 ] || { echo "FAIL tower-right-edge: expected the 3 crossings at lines 9734, 14909, 20512"; exit 1; }
# The same project with "Wall gap" off (the workaround suggested in #1168): not a workaround on 2.4.1, all 15 tool
# changes lower Z at the dock, so the left-side tower entries (lines 2109, 12682) go through the part too.
run tower-right-edge-orca-2.4.1-wall-gap-off.gcode.gz 1
[ "$(echo "$out" | grep -c "^CROSSING line \(2109\|9725\|12682\|14882\) ")" = 4 ] || { echo "FAIL wall-gap-off: expected the crossings at lines 2109, 9725, 12682, 14882"; exit 1; }
# The same plate and tower place (X236.5 Y100) from the official OrcaSlicer 2.5.0-rc, its own U1 profile: no drop at
# the dock, no crossing. Keeps a multicolour upstream slice with a prime tower in the suite.
run tower-right-edge-orcaslicer-2.5.0-rc.gcode.gz 0
# The #1168 project re-sliced with the official 2.4.2-alpha: the final purge scar is gone (#1149), the dock drop is
# not fixed yet (planned for December), so the same 3 crossings and the one scar of the last tool change remain.
run tower-right-edge-orca-2.4.2-alpha.gcode.gz 1
[ "$(echo "$out" | grep -c "^CROSSING line \(9721\|14874\|20457\) ")" = 3 ] || { echo "FAIL tower-right-edge 2.4.2-alpha: expected the 3 crossings at lines 9721, 14874, 20457"; exit 1; }
[ "$(echo "$out" | grep -c "^SCAR ")" = 1 ] || { echo "FAIL tower-right-edge 2.4.2-alpha: expected only the dock-drop scar, the final purge is gone"; exit 1; }
# #1168 fixed: the same project from the official 2.5.0-alpha has no crossing and no scar.
run tower-right-edge-orca-2.5.0-alpha.gcode.gz 0
# "No sparse layers" with the block between the tower and the docks (docs/orca-2.5.0-alpha-status.md): 2.4.2 sends the
# new head through the block at Z1.7, 2.5.0-alpha lifts first.
run no-sparse-layers-tower-in-front-orca-2.4.2.gcode.gz 1
echo "$out" | grep -q '^CROSSING line 18922 ' || { echo "FAIL tower in front 2.4.2: expected the crossing at line 18922"; exit 1; }
run no-sparse-layers-tower-in-front-orca-2.5.0-alpha.gcode.gz 0
run out-of-range.gcode 2
# What if I skip an object mid-print? Clean without the skip; with it the stock firmware (2.0.0 and
# 2.1.0, Snapmaker/u1-klipper#22) drags the head 70 mm across the bed on the E-only chute prime.
run skip-then-toolchange.gcode 0
out=$(docker run --rm -v "$PWD:/work" "$image" skip-then-toolchange.gcode --out /tmp/skip --skip B@80); rc=$?
echo "$out" | grep -E "what if|DRAG"
[ "$rc" = 1 ] && echo "$out" | grep -q 'DRAG line 205 (extruder1): .* 70.7 mm, \[92.7, 300.5\] -> \[82.7, 230.5\]' \
  || { echo "FAIL --skip B@80: exit $rc, expected 1 with the drag at line 205"; exit 1; }
# What if the prime tower comes off the bed? (forum topic 44109) The slicer does not label the tower: unlabelled the
# skip is refused; labelled by tools/skippable_tower.py the file stays clean, and the skip runs to the end.
twr=$(mktemp -d); gzip -dc sign-orca-2.4.0.gcode.gz > "$twr/sign.gcode"
docker run --rm -v "$twr:/work" "$image" sign.gcode --out /tmp/t --skip prime_tower@26495 2>&1 | grep -q 'defines no such object' \
  || { echo "FAIL tower: the unlabelled file should have no prime_tower object"; exit 1; }
python3 ../tools/skippable_tower.py "$twr/sign.gcode" | grep -q 'labelled as prime_tower in 30 blocks' || { echo "FAIL tower: not labelled"; exit 1; }
out=$(docker run --rm -v "$twr:/work" "$image" sign.gcode --out /tmp/t); rc=$?
[ "$rc" = 0 ] && echo "$out" | grep -q '^clean' || { echo "FAIL tower: the labelled file is not clean, exit $rc"; exit 1; }
out=$(docker run --rm -v "$twr:/work" "$image" sign.gcode --out /tmp/t --skip prime_tower@26495); rc=$?
echo "$out" | grep -E "what if|SCAR"
# The lift before each tool change stays outside the tower object, so the skip leaves no scar on the way to the dock.
[ "$rc" = 0 ] && echo "$out" | grep -q '15 tool changes' && echo "$out" | grep -q '^clean' \
  && ! echo "$out" | grep -q 'ERROR\|DRAG\|SCAR' || { echo "FAIL tower skip: exit $rc, expected a clean run with 15 tool changes"; exit 1; }
rm -rf "$twr"
# The workaround on the same files: the scar must be gone, on the real firmware.
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
for f in helado-pipewrx-orca-2.4.1 sign-orca-2.4.1; do
  gzip -dc "$f.gcode.gz" > "$tmp/$f.gcode"
  python3 ../tools/lift_final_purge.py "$tmp/$f.gcode" | grep -q 'added a Z-hop' || { echo "FAIL $f: no Z-hop added"; exit 1; }
  docker run --rm -v "$tmp:/work" "$image" "$f.gcode" --out "/tmp/lifted-$f" | grep -E "SCAR|ERROR|clean"
  [ "${PIPESTATUS[0]}" = 0 ] || { echo "FAIL $f: still not clean after lift_final_purge.py"; exit 1; }
done
# Keep the generated report inside the container; validate both G2 and G3 provenance.
docker run --rm -v "$PWD/..:/work:ro" --entrypoint sh "$image" -c \
  'python3 /app/dryrun/run.py examples/arcs.gcode --out /tmp/arcs && python3 tests/check_arcs.py /tmp/arcs' || exit 1
echo e2e ok
