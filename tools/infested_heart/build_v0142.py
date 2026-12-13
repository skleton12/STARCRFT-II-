#!/usr/bin/env python3
"""0.1.41 → 0.1.42 (사용자 지시 2026-12-13): 협동전 의존성 없이 스투코프 감염된 SCV 외형 데이터만 맵으로 옮긴다.

협동전 모델 레코드(SCV_Stukov_Coop, _Death, 초상화)를 맵 modeldata에 복사하고 감염된 SCV 액터가 쓰게 한다.
모델 파일(.m3)은 복사하지 않는다 — 게임이 협동전 묶음 밖에서 이 파일을 찾지 못하면 오류 구가 나온다(시험판).
사용: python3 tools/infested_heart/build_v0142.py <0.1.41 zip> <출력 zip> <SC2GameData 사본>
"""
import re
import sys
from zipfile import ZIP_DEFLATED, ZipFile

GD = "zlab01.SC2Map/base.sc2data/gamedata/"
IDS = ("SCV_Stukov_Coop", "SCV_Stukov_Coop_Death", "InfestedGenericUnit_Portrait_Stukov")
ACTOR_OLD = """        <Model value="IH_InfestedSCVModel"/>
        <DeathArray index="Normal" ModelLink="SCVDeath" SoundLink="SCV_Explode"/>
        <PortraitModel value="SCVPortrait"/>
        <UnitIcon value="Assets\\Textures\\btn-unit-terran-scv.dds"/>
        <On Terms="ActorCreation" Send="SetTintColor 128,255,128,255"/>
"""
ACTOR_NEW = """        <Model value="SCV_Stukov_Coop"/>
        <DeathArray index="Normal" ModelLink="SCV_Stukov_Coop_Death" SoundLink="SCV_Explode"/>
        <PortraitModel value="InfestedGenericUnit_Portrait_Stukov"/>
        <UnitIcon value="Assets\\Textures\\btn-unit-zerg-infestedscv.dds"/>
"""


def main(src, out, ref):
    md = open(f"{ref}/mods/starcoop/starcoop.sc2mod/base.sc2data/GameData/ModelData.xml", encoding="utf-8").read()
    block = ""
    for rid in IDS:
        m = re.search(rf'\n    <CModel id="{rid}"[^>]*?(?:/>|>.*?\n    </CModel>)', md, re.S)
        block += m.group(0).lstrip("\n") + "\n"
    with ZipFile(src) as z, ZipFile(out, "w", ZIP_DEFLATED) as o:
        for n in z.namelist():
            d = z.read(n)
            if n == "metadata.txt":
                t = d.decode()
                assert "version=0.1.41" in t
                d = t.replace("version=0.1.41", "version=0.1.42").encode()
            elif n == GD + "modeldata.xml":
                t = d.decode("utf-8")
                k = t.rindex("</Catalog>")
                d = (t[:k] + block + t[k:]).encode("utf-8")
            elif n == GD + "actordata.xml":
                t = d.decode("utf-8")
                assert t.count(ACTOR_OLD) == 1
                d = t.replace(ACTOR_OLD, ACTOR_NEW).encode("utf-8")
            o.writestr(n, d)
    print("0.1.42 완료")


if __name__ == "__main__":
    main(*sys.argv[1:4])
