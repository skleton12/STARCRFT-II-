#!/usr/bin/env python3
"""0.17.4 -> 0.17.5 (TZeratul02): 버려진 건물 신호기 제거 (사용자 2026-11-29 "이한리 스킨 모델이 있으니 그럼 그뭐냐 신호기 그것도 필요 없지 않남").
- 0.17.3의 신호기·보이지 않는 수정탑 해금을 뺀다. 원작처럼 수정탑(이한리 외형)이나 다른 플레이어 1 건물의 동력 범위(7.5)에 버려진 건물이 들어가면 원작 동력 트리거로 넘겨받는다.
- 수정탑 없이 건물 동력(PowerSource 부여·배치 동력 0)은 그대로.
Usage: build_v0175.py <0.17.4 zip> <out>"""
import copy, sys, zipfile
from pathlib import Path
OLD, NEW = b'version=0.17.4', b'version=0.17.5'
G = 'TZeratul02.SC2Map/'
REPL = {
 'mapscript.galaxy': [('        if (gv_rm17Beacon[i] == null) {\n            UnitCreate(1, "Beacon_ProtossSmall", c_unitCreateIgnorePlacement, 0, PointWithOffset(UnitGetPosition(b), 0.0, -3.0), 270.0);\n            gv_rm17Beacon[i] = UnitLastCreated();\n        }\n        if (gv_rm17Beacon[i] != null && UnitGroupCount(UnitGroup(null, 1, RegionCircle(UnitGetPosition(gv_rm17Beacon[i]), 4.0), UnitFilter(0, 0, (1 << c_targetFilterStructure) | (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32))), 1), c_unitCountAlive) > 0) {\n            UnitCreate(1, "InvisiblePylon", c_unitCreateIgnorePlacement, 1, UnitGetPosition(b), 270.0);\n            gv_rm17Pylon[i] = UnitLastCreated();\n        }\n', '')],
}


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        for f, pairs in REPL.items():
            t = z.read(G + f).decode('utf-8-sig')
            for a, b in pairs:
                if '\r\n' in t: a, b = a.replace('\n', '\r\n'), b.replace('\n', '\r\n')
                assert t.count(a) == 1, (f, a[:60]); t = t.replace(a, b)
            rep[G + f] = t.encode('utf-8')
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist(): w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out)


if __name__ == '__main__': build(*sys.argv[1:])
