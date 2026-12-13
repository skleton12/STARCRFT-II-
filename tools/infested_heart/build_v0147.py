#!/usr/bin/env python3
"""0.1.46 → 0.1.47 (사용자 보고 2026-12-13): 감염된 사령부 랠리가 일꾼 랠리(사령부식)가 아니라 하얀 일반 랠리로 나옴.
감염된 사령부(IH_InfestedCC)의 Rally를 사령부와 같은 RallyCommand(일꾼 자동 채취 랠리)로 바꾼다. 초기 랠리 명령도 맞춘다.
사용: python3 tools/infested_heart/build_v0147.py <0.1.46 zip> <출력 zip>
"""
import sys
from zipfile import ZIP_DEFLATED, ZipFile

MAP = "zlab01.SC2Map/"
U = MAP + "base.sc2data/gamedata/unitdata.xml"


def once(t, a, b):
    assert t.count(a) == 1, a
    return t.replace(a, b)


def main(src, out):
    with ZipFile(src) as z, ZipFile(out, "w", ZIP_DEFLATED) as o:
        for n in z.namelist():
            d = z.read(n)
            if n == "metadata.txt":
                t = d.decode()
                assert "version=0.1.46" in t
                d = t.replace("version=0.1.46", "version=0.1.47").encode()
            elif n == U:
                t = d.decode("utf-8")
                i = t.index('<CUnit id="IH_InfestedCC">')
                j = t.index("</CUnit>", i)
                seg = once(t[i:j], '<AbilArray Link="Rally"/>', '<AbilArray Link="RallyCommand"/>')
                seg = once(seg, 'AbilCmd="Rally,Rally1"', 'AbilCmd="RallyCommand,Rally1"')
                d = (t[:i] + seg + t[j:]).encode("utf-8")
            elif n == MAP + "mapscript.galaxy":
                t = d.decode("utf-8")
                d = once(t, 'OrderTargetingUnit(AbilityCommand("Rally", 0), UnitFromId(49))',
                         'OrderTargetingUnit(AbilityCommand("RallyCommand", 0), UnitFromId(49))').encode("utf-8")
            o.writestr(n, d)
    print("0.1.47 완료")


if __name__ == "__main__":
    main(*sys.argv[1:3])
