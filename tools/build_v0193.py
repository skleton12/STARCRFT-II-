#!/usr/bin/env python3
"""0.19.2 -> 0.19.3: 암흑 속에서(TZeratul04) 수정탑 '앞' = 침공 경로 쪽 (사용자 2026-12-02 "침공 경로쪽을 향하면 됨").

원본 저그 공세는 북서(P04 집결 40,94)·북동(P05 집결 94,92)에서 모여 내려오고(남동 P06은 따로), 두 집결지 가운데가
기록 보관소(65,61) 정북쪽이다. 그래서 '앞'을 북쪽으로 잡는다: 앞 65,69, 왼쪽(서) 57,61, 오른쪽(동) 73,61 — 모두 중심에서 8칸.
동맹 집결지도 앞쪽으로: 프로토스는 자기 수정탑에서 북쪽 4칸, 테란 61,72·원시저그 69,72, 못 지나가면 65,66 (시험값).
시작 불멸자 2기(오브젝트 65·17)가 앞·오른쪽 수정탑 자리와 겹쳐 63,71·75,59로 조금 옮긴다(코덱스 지적).
Game not run.

Usage: python3 tools/build_v0193.py <0.19.2 zip> <new output zip>
"""
import copy, re, sys, zipfile
from pathlib import Path

OLD, NEW = b'version=0.19.2', b'version=0.19.3'
M = 'TZeratul04.SC2Map/'
REP = [
    ('        else { p = Point(65.0, 53.0); }\n', '        else { p = Point(65.0, 69.0); }\n'),
    ('        if (a == 11) { home = Point(62.0, 51.0); }\n', '        if (a == 11) { home = Point(61.0, 72.0); }\n'),
    ('        else if (a == 12) { home = Point(68.0, 51.0); }\n', '        else if (a == 12) { home = Point(69.0, 72.0); }\n'),
    ('UnitGetPosition(gv_rm19Pylon[a - 12]), 4.0, 270.0); }\n', 'UnitGetPosition(gv_rm19Pylon[a - 12]), 4.0, 90.0); }\n'),
    ('        else { home = Point(65.0, 54.0); }\n', '        else { home = Point(65.0, 66.0); }\n'),
    ('        if (!PointPathingPassable(home)) { home = Point(65.0, 54.0); }\n', '        if (!PointPathingPassable(home)) { home = Point(65.0, 66.0); }\n'),
]


def script(raw):
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    for a, b in REP:
        assert t.count(a) == 1, a; t = t.replace(a, b)
    return t.replace('\n', '\r\n').encode('utf-8')


MOVE = {'65': '63,71', '17': '75,59'}


def objects(raw):
    t = raw.decode('utf-8')
    for i, xy in MOVE.items():
        pat = re.compile(r'(<ObjectUnit Id="%s" Position=")([-0-9.]+),([-0-9.]+)(,[^"]*" [^>]*UnitType="Immortal")' % i)
        t, n = pat.subn(lambda m: m.group(1) + xy + m.group(4), t)
        assert n == 1, i
    return t.encode('utf-8')


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert z.testzip() is None and OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW), M + 'mapscript.galaxy': script(z.read(M + 'mapscript.galaxy')),
               M + 'objects': objects(z.read(M + 'objects'))}
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist():
                    w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out)


if __name__ == '__main__':
    build(*sys.argv[1:])
