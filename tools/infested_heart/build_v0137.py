#!/usr/bin/env python3
"""0.1.36 → 0.1.37 (사용자 보고 2026-12-13): 메뉴 버튼이 계속 사라짐 (F10은 작동).

진단: 게임 메뉴는 살아 있고 화면의 메뉴 버튼만 빠짐 → 협동전(StarCoop) 의존성이 협동전 화면 배치를 캠페인 위에 덮는 것으로 추정.
메뉴 문제 보고 시점(0.1.22~)과 StarCoop 의존성이 들어간 시점이 같다. 확인용으로 StarCoop 의존성을 다시 뺀다.
그 대신 감염된 건설로봇은 협동전 데이터 없이 만든다: 스투코프식 충전 생산(처음 3·최대 5·16초마다 1, 즉시 생산)을 우리 능력에 넣고,
외형은 SCV + 녹색 색조(스투코프 모델은 협동전 의존성이 있어야 불러올 수 있음).
사용: python3 tools/infested_heart/build_v0137.py <0.1.36 zip> <출력 zip>
"""
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_v0123 import COOP_DEP, DEPENDENCIES, replace_dependencies  # noqa: E402

MAP = "zlab01.SC2Map/"
GD = MAP + "base.sc2data/gamedata/"
TRAIN_OLD = """        <InfoArray index="Train1" Time="17">
            <Button DefaultButtonFace="IH_InfestedSCV" />
            <Unit value="IH_InfestedSCV" />
            <Flags index="InheritRally" value="1" />
        </InfoArray>"""
TRAIN_NEW = """        <InfoArray index="Train1" Time="0">
            <Charge>
                <CountMax value="5"/>
                <CountStart value="3"/>
                <CountUse value="1"/>
                <Location value="Unit"/>
                <TimeStart value="16"/>
                <TimeUse value="16"/>
                <Flags index="EnableChargeTimeQueuing" value="1"/>
            </Charge>
            <Button DefaultButtonFace="IH_InfestedSCV" />
            <Unit value="IH_InfestedSCV" />
            <Flags index="InheritRally" value="1" />
        </InfoArray>"""
ACTOR_OLD = """        <Model value="SCV_Stukov_Coop"/>
        <DeathArray index="Normal" ModelLink="SCV_Stukov_Coop_Death" SoundLink="SCV_Explode"/>
        <PortraitModel value="InfestedGenericUnit_Portrait_Stukov"/>
        <UnitIcon value="Assets\\Textures\\btn-unit-zerg-infestedscv.dds"/>
        <HeroIcon value="Assets\\Textures\\btn-unit-zerg-infestedscv.dds"/>
"""
ACTOR_NEW = """        <Model value="IH_InfestedSCVModel"/>
        <DeathArray index="Normal" ModelLink="SCVDeath" SoundLink="SCV_Explode"/>
        <PortraitModel value="SCVPortrait"/>
        <UnitIcon value="Assets\\Textures\\btn-unit-terran-scv.dds"/>
        <On Terms="ActorCreation" Send="SetTintColor 128,255,128,255"/>
"""
MODEL = """    <CModel id="IH_InfestedSCVModel" parent="SCV">
        <Model value="Assets\\Units\\Terran\\SCV\\SCV.m3"/>
    </CModel>
"""


def once(t, a, b):
    assert t.count(a) == 1, a[:70]
    return t.replace(a, b)


def main(src, out):
    with ZipFile(src) as z:
        files = {n: z.read(n) for n in z.namelist()}
    t = files["metadata.txt"].decode()
    assert "version=0.1.36" in t
    files["metadata.txt"] = t.replace("version=0.1.36", "version=0.1.37").encode()
    files[MAP + "documentheader"] = replace_dependencies(files[MAP + "documentheader"], DEPENDENCIES, DEPENDENCIES[1:])
    files[MAP + "documentinfo"] = once(files[MAP + "documentinfo"].decode("utf-8"), f"        <Value>{COOP_DEP}</Value>\r\n", "").encode("utf-8")
    ab = files[GD + "abildata.xml"].decode("utf-8")
    files[GD + "abildata.xml"] = once(ab, TRAIN_OLD, TRAIN_NEW).encode("utf-8")
    ac = files[GD + "actordata.xml"].decode("utf-8")
    files[GD + "actordata.xml"] = once(ac, ACTOR_OLD, ACTOR_NEW).encode("utf-8")
    md = files[GD + "modeldata.xml"].decode("utf-8")
    k = md.rindex("</Catalog>")
    files[GD + "modeldata.xml"] = (md[:k] + MODEL + md[k:]).encode("utf-8")
    bt = files[GD + "buttondata.xml"].decode("utf-8")
    files[GD + "buttondata.xml"] = once(bt, '<Icon value="Assets\\Textures\\btn-unit-zerg-infestedscv.dds"/>', '<Icon value="Assets\\Textures\\btn-unit-terran-scv.dds"/>').encode("utf-8")
    u = files[GD + "unitdata.xml"].decode("utf-8")
    u = once(u, 'Face="SISCV" Type="AbilCmd" AbilCmd="SICommandCenterTrain,Train1"', 'Face="IH_InfestedSCV" Type="AbilCmd" AbilCmd="IH_TrainSCV,Train1"')
    u = once(u, '<AbilArray Link="SICommandCenterTrain"/>', '<AbilArray Link="IH_TrainSCV"/>')
    files[GD + "unitdata.xml"] = u.encode("utf-8")
    s = files[MAP + "mapscript.galaxy"].decode("utf-8")
    s = once(s, '(UnitGetType(worker) == "SICocoonInfestedSCV" || UnitGetType(worker) == "SISCV"))', 'UnitGetType(worker) == "IH_InfestedSCV")')
    s = once(s, 'AbilityCommand("SICommandCenterTrain", 0)', 'AbilityCommand("IH_TrainSCV", 0)')
    files[MAP + "mapscript.galaxy"] = s.encode("utf-8")
    with ZipFile(out, "w", ZIP_DEFLATED) as o:
        for n, d in files.items():
            o.writestr(n, d)
    print("0.1.37 완료")


if __name__ == "__main__":
    main(*sys.argv[1:3])
