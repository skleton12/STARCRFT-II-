#!/usr/bin/env python3
"""0.25.1 -> 0.25.2: Char (TValerian01) second rich geyser + rich-gas automated refinery.

User 2026-12-08: "아니 가스 한개 어디가고 왜 풍부한 가스에 자동 정제소 업글되면 다시 로 처감".
- 0.25.1 copied the mod layer from THanson03B but missed the 0.21.4/0.21.5 rich-spot block
  (gf_rmRichRemember / gt_rmRichAuto / gf_rmRichAutoInit) that sits before InitTriggers, so
  automated refineries on rich gas fell back to the stock +4. Port that block verbatim.
- Raynor's main had one geyser. New RichVespeneGeyser at (65.5,56.5), 7 cells west of the CC
  (Codex terrain check: same cliff level / height as the CC, clear flags, 2-cell gap to minerals),
  same reserve as the existing one (4824). Two MarSaraCrack decals (1829, 1836) inside the
  footprint are removed.
Usage: build_v0_25_2.py <0.25.1 zip> <new out zip>
"""
import copy, re, sys, zipfile, xml.etree.ElementTree as E
from pathlib import Path

OLD, NEW = b'version=0.25.1', b'version=0.25.2'
OBJ = 'TValerian01.SC2Map/objects'
SCR = 'TValerian01.SC2Map/mapscript.galaxy'
DONOR = 'THanson03B.SC2Map/mapscript.galaxy'
POS = '65.5,56.5,0'


def objects(raw):
    t = raw.decode('utf-8')
    g = re.search(r'    <ObjectUnit Id="1183" Position="78\.5,50\.5,0"[^>]*UnitType="RichVespeneGeyser"[^>]*/>\n', t)
    assert g and POS not in t
    for i in ('1829', '1836'):
        m = re.search(r'    <ObjectDoodad Id="%s" [^>]*Type="MarSaraCrack"(?: />\n|>\n.*?</ObjectDoodad>\n)' % i, t, re.S)
        assert m, i
        t = t[:m.start()] + t[m.end():]
    g = re.search(r'    <ObjectUnit Id="1183" Position="78\.5,50\.5,0"[^>]*/>\n', t)
    ids = [int(x) for x in re.findall(r' Id="(\d+)"', t)]
    new = g.group(0).replace('Id="1183"', f'Id="{max(ids) + 1}"', 1).replace('Position="78.5,50.5,0"', f'Position="{POS}"', 1)
    return (t[:g.end()] + new + t[g.end():]).encode('utf-8')


def script(raw, donor):
    t = raw.decode('utf-8'); d = donor.decode('utf-8')
    assert 'gf_rmRichRemember' not in t
    a = d.index('// 0.21.4 (user "rich gas gives the normal amount")')
    b = d.index('void InitTriggers () {', a)
    blk = d[a:b]
    assert 'gf_rmRichAutoInit' in blk and 'RM21_AutoRichMF' in blk
    nl = '\r\n' if 'void InitTriggers () {\r\n' in t else '\n'
    k = t.index('void InitTriggers () {')
    t = t[:k] + blk.replace('\r\n', '\n').replace('\n', nl) + 'void InitTriggers () {' + nl + '    gf_rmRichAutoInit();' + t[k + len('void InitTriggers () {'):]
    return t.encode('utf-8')


def build(src, out):
    if out.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(src) as prev:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt')
        files = {k: prev.read(k) for k in prev.namelist()}
        files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
        files[OBJ] = objects(files[OBJ]); E.fromstring(files[OBJ])
        files[SCR] = script(files[SCR], files[DONOR])
        changed = {'metadata.txt', OBJ, SCR}
        with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for info in prev.infolist(): z.writestr(copy.copy(info), files[info.filename])
        with zipfile.ZipFile(out) as z:
            assert z.testzip() is None and z.namelist() == prev.namelist()
            for k in prev.namelist():
                if k not in changed: assert z.read(k) == prev.read(k), k
    print(out)


if __name__ == '__main__':
    build(Path(sys.argv[1]), Path(sys.argv[2]))
