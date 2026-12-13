#!/usr/bin/env python3
"""0.1.45 → 0.1.46 (사용자 보고 2026-12-13): "스투코프 사령부처럼 알로 생성 안 됨, 채취 모델 없어 보임".
협동전 의존성이 다시 있으므로(0.1.44~) 감염된 사령부의 건설로봇 생산을 원작 스투코프 방식으로 되돌린다:
SICommandCenterTrain (충전 3/최대 5·16초, 고치 SICocoonInfestedSCV → 스투코프 감염된 SCV SISCV; 채취·건설 연출 포함).
목표 1은 고치 또는 SISCV 생산 완료로 판정.
사용: python3 tools/infested_heart/build_v0146.py <0.1.45 zip> <출력 zip>
"""
import sys
from zipfile import ZIP_DEFLATED, ZipFile

MAP = "zlab01.SC2Map/"
U = MAP + "base.sc2data/gamedata/unitdata.xml"
EDITS_U = [('Face="IH_InfestedSCV" Type="AbilCmd" AbilCmd="IH_TrainSCV,Train1"', 'Face="SISCV" Type="AbilCmd" AbilCmd="SICommandCenterTrain,Train1"'),
           ('<AbilArray Link="IH_TrainSCV"/>', '<AbilArray Link="SICommandCenterTrain"/>')]
EDITS_S = [('UnitGetType(worker) == "IH_InfestedSCV")', '(UnitGetType(worker) == "SICocoonInfestedSCV" || UnitGetType(worker) == "SISCV"))'),
           ('AbilityCommand("IH_TrainSCV", 0)', 'AbilityCommand("SICommandCenterTrain", 0)')]


def once(t, a, b):
    assert t.count(a) == 1, a
    return t.replace(a, b)


def main(src, out):
    with ZipFile(src) as z, ZipFile(out, "w", ZIP_DEFLATED) as o:
        for n in z.namelist():
            d = z.read(n)
            if n == "metadata.txt":
                t = d.decode()
                assert "version=0.1.45" in t
                d = t.replace("version=0.1.45", "version=0.1.46").encode()
            elif n == U:
                t = d.decode("utf-8")
                for a, b in EDITS_U:
                    t = once(t, a, b)
                d = t.encode("utf-8")
            elif n == MAP + "mapscript.galaxy":
                t = d.decode("utf-8")
                for a, b in EDITS_S:
                    t = once(t, a, b)
                d = t.encode("utf-8")
            o.writestr(n, d)
    print("0.1.46 완료")


if __name__ == "__main__":
    main(*sys.argv[1:3])
