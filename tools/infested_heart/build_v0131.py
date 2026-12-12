#!/usr/bin/env python3
"""0.1.30 → 0.1.31 (사용자 보고 2026-12-12): "점막 없어서 애벌레도 소환 안 됨", "감염이 건물이 변하는 게 아니라 파괴되고 뒤바뀜".

- 감염된 사령부에 부화장과 같은 점막 생성 행동(makeCreep8x6, 자날 기본 모드)을 붙인다.
- 원래 건물을 죽이지 않고(UnitKill → 폭발·잔해 연출) 조용히 없앤다(UnitRemove). 같은 자리에 감염 외형과 함께 바로 바뀐 것처럼 보인다.
사용: python3 tools/infested_heart/build_v0131.py <0.1.30 zip> <출력 zip>
"""
import sys
from zipfile import ZIP_DEFLATED, ZipFile

MAP = "zlab01.SC2Map/"
UNIT = MAP + "base.sc2data/gamedata/unitdata.xml"


def once(t, a, b):
    assert t.count(a) == 1, a[:70]
    return t.replace(a, b)


src, out = sys.argv[1:3]
with ZipFile(src) as z, ZipFile(out, "w", ZIP_DEFLATED) as o:
    for n in z.namelist():
        d = z.read(n)
        if n == "metadata.txt":
            t = d.decode()
            assert "version=0.1.30" in t
            d = t.replace("version=0.1.30", "version=0.1.31").encode()
        elif n == UNIT:
            d = once(d.decode("utf-8"), '        <BehaviorArray Link="SpawnLarva"/>\n',
                     '        <BehaviorArray Link="SpawnLarva"/>\n        <BehaviorArray Link="makeCreep8x6"/>\n').encode("utf-8")
        elif n == MAP + "mapscript.galaxy":
            d = once(d.decode("utf-8"), "    UnitKill(target);\r\n",
                     "    UnitRemove(target);  // 0.1.31: 폭발 없이 감염 건물로 바뀌게\r\n").encode("utf-8")
        o.writestr(n, d)
print("0.1.31 완료")
