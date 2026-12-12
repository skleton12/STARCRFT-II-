#!/usr/bin/env python3
"""0.1.26 → 0.1.27: 감염이 여전히 풀림 (사용자 보고 2026-12-12 "아니 감염이 풀리잖아").

원인 후보: 교체 스크립트가 '효과 사용' 이벤트(IH_InfestationComplete)에 걸려 있는데, 행동 초기 효과로 실행되는
빈 ModifyUnit은 이벤트가 오지 않거나 시전자 플레이어가 맞지 않아 교체가 실행되지 않음 → 1초 감염 표시 행동만 보였다 사라짐.
수정: 감염 완료 행동(IH_Infesting)이 건물에 생길 때(행동 생성 이벤트)를 직접 잡아 교체한다. 이 행동은 불결한 존재만 건다.
사용: python3 tools/infested_heart/build_v0127.py <0.1.26 zip> <출력 zip>
"""
import sys
from zipfile import ZIP_DEFLATED, ZipFile

MAP = "zlab01.SC2Map/"
EDITS = [
    ("    target = EventPlayerEffectUsedUnit(c_effectUnitTarget);\r\n",
     "    target = EventUnit();  // 0.1.27: 감염 완료 행동이 생긴 건물\r\n"),
    ("    casterOwner = EventPlayerEffectUsedUnitOwner(c_effectPlayerCaster);\r\n",
     "    casterOwner = IH_PLAYER;  // IH_Infesting은 불결한 존재(플레이어)만 건다\r\n"),
    ('    TriggerAddEventPlayerEffectUsed(conversion, c_playerAny, "IH_InfestationComplete");\r\n',
     '    TriggerAddEventUnitBehaviorChange(conversion, null, "IH_Infesting", c_unitBehaviorChangeCreate);\r\n'),
]


def once(t, a, b):
    assert t.count(a) == 1, a
    return t.replace(a, b)


src, out = sys.argv[1:3]
with ZipFile(src) as z, ZipFile(out, "w", ZIP_DEFLATED) as o:
    for n in z.namelist():
        d = z.read(n)
        if n == "metadata.txt":
            t = d.decode()
            assert "version=0.1.26" in t
            d = t.replace("version=0.1.26", "version=0.1.27").encode()
        elif n == MAP + "mapscript.galaxy":
            t = d.decode("utf-8")
            for a, b in EDITS:
                t = once(t, a, b)
            d = t.encode("utf-8")
        o.writestr(n, d)
print("0.1.27 완료")
