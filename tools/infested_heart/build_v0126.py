#!/usr/bin/env python3
"""0.1.25 → 0.1.26: 건물 감염이 느리고, 끝나면 바로 원래대로 돌아오는 버그 (사용자 보고 2026-12-12).

원인: 감염 완료 스크립트가 원래 건물을 숨긴 뒤 같은 자리 배치 검사를 했는데, 숨긴 건물 발판이 남아 검사가 실패하면
'원래 건물 복구'로 빠졌다 → 감염 연출 뒤 그대로 풀림. 배치 검사·위치 비교를 없애고 같은 자리에 배치 무시로 생성한다.
감염 시간: 채널 30초(150×0.2) → 10초(50×0.2, 시험값). 툴팁도 맞춘다.
사용: python3 tools/infested_heart/build_v0126.py <0.1.25 zip> <출력 zip>
"""
import sys
from zipfile import ZIP_DEFLATED, ZipFile

MAP = "zlab01.SC2Map/"
CHANNEL_PERIODS = 50  # 시험값: 50 × 0.2초 = 10초
OLD = """    UnitSetState(target, c_unitStateHidden, true);\r
    spot = UnitTypePlacementTestsFromPoint(kind, casterOwner, center, 0.0, 0);\r
    if (spot == null || PointGetX(spot) != PointGetX(center) || PointGetY(spot) != PointGetY(center)) {\r
        UnitSetState(target, c_unitStateHidden, false);\r
        return true;\r
    }\r
    created = UnitCreate(1, kind, 0, IH_PLAYER, center, facing);\r
    if (UnitGroupCount(created, c_unitCountAlive) != 1) {\r
        UnitSetState(target, c_unitStateHidden, false);\r
        return true;\r
    }\r
    replacement = UnitGroupUnit(created, 1);\r
    spot = UnitGetPosition(replacement);\r
    if (PointGetX(spot) != PointGetX(center) || PointGetY(spot) != PointGetY(center)) {\r
        UnitRemove(replacement);\r
        UnitSetState(target, c_unitStateHidden, false);\r
        return true;\r
    }\r
"""
NEW = """    // 0.1.26: 같은 자리에 배치 무시로 생성 (숨긴 원래 건물 발판 때문에 배치 검사가 실패해 감염이 풀리던 문제)\r
    created = UnitCreate(1, kind, c_unitCreateIgnorePlacement, IH_PLAYER, center, facing);\r
    if (UnitGroupCount(created, c_unitCountAlive) != 1) {\r
        return true;\r
    }\r
    replacement = UnitGroupUnit(created, 1);\r
    UnitSetPosition(replacement, center, false);\r
"""


def once(t, a, b):
    assert t.count(a) == 1, a[:60]
    return t.replace(a, b)


src, out = sys.argv[1:3]
with ZipFile(src) as z, ZipFile(out, "w", ZIP_DEFLATED) as o:
    for n in z.namelist():
        d = z.read(n)
        if n == "metadata.txt":
            t = d.decode()
            assert "version=0.1.25" in t
            d = t.replace("version=0.1.25", "version=0.1.26").encode()
        elif n == MAP + "mapscript.galaxy":
            d = once(d.decode("utf-8"), OLD, NEW).encode("utf-8")
        elif n == MAP + "base.sc2data/gamedata/effectdata.xml":
            t = d.decode("utf-8")
            i = t.index('<CEffectCreatePersistent id="IH_InfestChannel">')
            j = t.index("</CEffectCreatePersistent>", i)
            seg = once(t[i:j], '<PeriodCount value="150" />', f'<PeriodCount value="{CHANNEL_PERIODS}" />')
            d = (t[:i] + seg + t[j:]).encode("utf-8")
        elif n.endswith("localizeddata/gamestrings.txt"):
            t = d.decode("utf-8-sig")
            t = t.replace("30초간 시전을", "10초간 시전을").replace("After a 30-second channel", "After a 10-second channel")
            d = t.encode("utf-8-sig")
        o.writestr(n, d)
print("0.1.26 완료")
