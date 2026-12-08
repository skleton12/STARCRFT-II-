#!/usr/bin/env python3
"""0.24.7 -> 0.24.8: second rich geyser at the Raynor main of Maw of the Void (TTychus05).

User 2026-12-07/08: "가스1개더 추가해줘" (target confirmed: TTychus05, main had one geyser).
- New RichVespeneGeyser at (213.5,60.5), north of the CC on the CC x-axis, same reserve as the
  existing main geyser (Id 84, 3000). Spot chosen by Codex from terrain data
  (height 2551 = CC, cliff level 2, walkable, no painted override, 1-cell gap to minerals).
- SupplyDepot Id 372 (215,61) overlaps the spot -> moved to (214,57) (verified flat/free).
  The stage-2 cinematic only uses its position as a build target, so moving it is safe.
Usage: build_v0_24_8.py <0.24.7 zip> <new out zip>
"""
import copy, re, sys, zipfile, xml.etree.ElementTree as E
from pathlib import Path

OLD, NEW = b'version=0.24.7', b'version=0.24.8'
OBJ = 'TTychus05.SC2Map/objects'
POS = '213.5,60.5,0'


def patch(raw):
    t = raw.decode('utf-8')
    g = re.search(r'    <ObjectUnit Id="84" Position="213\.5,76\.5,0"[^>]*UnitType="RichVespeneGeyser"[^>]*/>\n', t)
    assert g and POS not in t
    d = '<ObjectUnit Id="372" Position="215,61,0" Rotation="5.4975" Scale="1,1,1" UnitType="SupplyDepot" Player="1" />'
    assert t.count(d) == 1
    t = t.replace(d, d.replace('Position="215,61,0"', 'Position="214,57,0"'))
    ids = [int(x) for x in re.findall(r' Id="(\d+)"', t)]
    new = g.group(0).replace('Id="84"', f'Id="{max(ids) + 1}"', 1).replace('Position="213.5,76.5,0"', f'Position="{POS}"', 1)
    return (t[:g.end()] + new + t[g.end():]).encode('utf-8')


def build(src, out):
    if out.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(src) as prev:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt')
        files = {k: prev.read(k) for k in prev.namelist()}
        files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
        files[OBJ] = patch(files[OBJ]); E.fromstring(files[OBJ])
        changed = {'metadata.txt', OBJ}
        with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for info in prev.infolist(): z.writestr(copy.copy(info), files[info.filename])
        with zipfile.ZipFile(out) as z:
            assert z.testzip() is None and z.namelist() == prev.namelist()
            for k in prev.namelist():
                if k not in changed: assert z.read(k) == prev.read(k), k
    print(out)


if __name__ == '__main__':
    build(Path(sys.argv[1]), Path(sys.argv[2]))
