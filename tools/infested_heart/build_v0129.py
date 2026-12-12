#!/usr/bin/env python3
"""0.1.28 → 0.1.29: 감염된 사령부에서 애벌레가 나온다 (사용자 확정 2026-12-12 "ㅇㅇ").

부화장과 같은 원작 애벌레 생성 행동(SpawnLarva, 자날 기본 모드: 최대 3, 15초마다)을 감염된 사령부에 붙이고,
애벌레 선택 버튼을 넣는다. 애벌레에서 뽑을 수 있는 유닛은 원작 애벌레 그대로이며 미션 기술 허용을 따른다.
사용: python3 tools/infested_heart/build_v0129.py <0.1.28 zip> <출력 zip>
"""
import sys
from zipfile import ZIP_DEFLATED, ZipFile

UNIT = "zlab01.SC2Map/base.sc2data/gamedata/unitdata.xml"
OLD = '''            <LayoutButtons Face="IH_InfestedSCV" Type="AbilCmd" AbilCmd="IH_TrainSCV,Train1" Row="0" Column="0"/>
        </CardLayouts>
        <AbilArray Link="IH_TrainSCV"/>
'''
NEW = '''            <LayoutButtons Face="IH_InfestedSCV" Type="AbilCmd" AbilCmd="IH_TrainSCV,Train1" Row="0" Column="0"/>
            <LayoutButtons Face="Larva" Type="SelectLarva" Row="0" Column="1"/>
        </CardLayouts>
        <AbilArray Link="IH_TrainSCV"/>
        <BehaviorArray Link="SpawnLarva"/>
        <TechTreeProducedUnitArray value="Larva"/>
'''
src, out = sys.argv[1:3]
with ZipFile(src) as z, ZipFile(out, "w", ZIP_DEFLATED) as o:
    for n in z.namelist():
        d = z.read(n)
        if n == "metadata.txt":
            t = d.decode()
            assert "version=0.1.28" in t
            d = t.replace("version=0.1.28", "version=0.1.29").encode()
        elif n == UNIT:
            t = d.decode("utf-8")
            assert t.count(OLD) == 1
            d = t.replace(OLD, NEW).encode("utf-8")
        o.writestr(n, d)
print("0.1.29 완료")
