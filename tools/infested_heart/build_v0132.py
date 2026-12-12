#!/usr/bin/env python3
"""0.1.31 → 0.1.32 (사용자 지시 2026-12-12): "해처리 변이를 사령부 감염으로 바꿔주고 … scv를 감염된 scv로 바꿔줘 스투코프껄로".

1) 원본 실험실 쥐의 '부화장 변이 완료' 진행(gt_HatcheryMutationCompleted)을 '사령부 감염 완료'로 바꾼다.
   사령부가 감염되면 같은 동작(첫 부화장 지정·애벌레·카메라·채취 안내)을 감염된 사령부로 실행하고, 부화장 변이로는 진행되지 않게 한다.
   목표 이름도 '사령부를 감염시키십시오'로 바꾼다(캠페인 목표 문자열 덮어쓰기, 키 미확인 — 게임 확인 필요).
2) 감염된 건설로봇 외형 = 협동전 스투코프 감염된 SCV(SCV_Stukov_Coop, 초상화·아이콘 포함). 외형 에셋을 불러오기 위해
   StarCoop 의존성을 다시 넣는다(외형만; 스투코프 감염 방식·건물은 쓰지 않음).
사용: python3 tools/infested_heart/build_v0132.py <0.1.31 zip> <출력 zip>
"""
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_v0123 import COOP_DEP, DEPENDENCIES, replace_dependencies  # noqa: E402

MAP = "zlab01.SC2Map/"
GD = MAP + "base.sc2data/gamedata/"
BLOCK_OLD = """    TriggerEnable(TriggerGetCurrent(), false);\r
    gv_hatcheryBuildingStarted = false;\r
    gv_firstHatchery = EventUnitProgressUnit();\r
    TriggerEnable(gt_HatcheryCancelled, false);\r
    TriggerEnable(gt_HatcheryPlacementLeftClick, false);\r
    TriggerEnable(gt_DefeatAllUnitsKilled, true);\r
    UnitIssueOrder(EventUnitProgressUnit(), OrderTargetingUnit(AbilityCommand("RallyHatchery", 1), UnitFromId(49)), c_orderQueueReplace);\r
    TriggerExecute(gt_ObjectiveMutateHatcheryComplete, true, true);\r
"""
BLOCK_NEW = """    // 0.1.32: 부화장 변이로는 진행하지 않는다 (사령부 감염이 대신 IH_FirstHatcheryReady를 부른다)\r
    return true;\r
}\r
\r
// 0.1.32: 부화장 변이 완료 진행을 함수로 분리 — 감염된 사령부가 이 진행을 대신한다.\r
void IH_FirstHatcheryReady(unit hatchery) {\r
    TriggerEnable(gt_HatcheryMutationCompleted, false);\r
    gv_hatcheryBuildingStarted = false;\r
    gv_firstHatchery = hatchery;\r
    TriggerEnable(gt_HatcheryCancelled, false);\r
    TriggerEnable(gt_HatcheryPlacementLeftClick, false);\r
    TriggerEnable(gt_DefeatAllUnitsKilled, true);\r
    UnitIssueOrder(hatchery, OrderTargetingUnit(AbilityCommand("Rally", 0), UnitFromId(49)), c_orderQueueReplace);\r
    TriggerExecute(gt_ObjectiveMutateHatcheryComplete, true, true);\r
"""
TAIL_OLD = """    TriggerExecute(gt_HarvestingTeachQ, true, false);\r
    return true;\r
}\r
\r
//--------------------------------------------------------------------------------------------------\r
void gt_HatcheryMutationCompleted_Init () {"""
TAIL_NEW = """    TriggerExecute(gt_HarvestingTeachQ, true, false);\r
}\r
\r
//--------------------------------------------------------------------------------------------------\r
void gt_HatcheryMutationCompleted_Init () {"""
SCV_OLD = """        <Model value="IH_InfestedSCVModel"/>
        <DeathArray index="Normal" ModelLink="SCVDeath"/>
        <PortraitModel value="SCVPortrait"/>
        <UnitIcon value="Assets\\Textures\\btn-unit-terran-scv.dds"/>
        <Wireframe><Image value="Assets\\Textures\\Wireframe-Terran-SCV.dds"/></Wireframe>
        <On Terms="ActorCreation" Send="SetTintColor 128,255,128,255"/>
"""
SCV_NEW = """        <Model value="SCV_Stukov_Coop"/>
        <DeathArray index="Normal" ModelLink="SCV_Stukov_Coop_Death" SoundLink="SCV_Explode"/>
        <PortraitModel value="InfestedGenericUnit_Portrait_Stukov"/>
        <UnitIcon value="Assets\\Textures\\btn-unit-zerg-infestedscv.dds"/>
        <HeroIcon value="Assets\\Textures\\btn-unit-zerg-infestedscv.dds"/>
"""


def once(t, a, b):
    assert t.count(a) == 1, a[:70]
    return t.replace(a, b)


def main(src, out):
    with ZipFile(src) as z:
        files = {n: z.read(n) for n in z.namelist()}
    t = files["metadata.txt"].decode()
    assert "version=0.1.31" in t
    files["metadata.txt"] = t.replace("version=0.1.31", "version=0.1.32").encode()

    s = files[MAP + "mapscript.galaxy"].decode("utf-8")
    s = once(s, BLOCK_OLD, BLOCK_NEW)
    s = once(s, TAIL_OLD, TAIL_NEW)
    # 함수 선언을 IH 모듈(앞쪽)에서 쓰므로 전방 선언을 IH 모듈 앞에 둔다
    s = once(s, "string IH_BuildingType(string original) {", "void IH_FirstHatcheryReady(unit hatchery);\r\n\r\nstring IH_BuildingType(string original) {")
    s = once(s, "        IH_commandCenterConverted = true;\r\n",
             "        IH_commandCenterConverted = true;\r\n        IH_FirstHatcheryReady(replacement);  // 사령부 감염 = 원본 부화장 변이 완료\r\n")
    files[MAP + "mapscript.galaxy"] = s.encode("utf-8")

    b = files[GD + "buttondata.xml"].decode("utf-8")
    b = once(b, '<Icon value="Assets\\Textures\\btn-unit-terran-scv.dds"/>', '<Icon value="Assets\\Textures\\btn-unit-zerg-infestedscv.dds"/>')
    files[GD + "buttondata.xml"] = b.encode("utf-8")
    a = files[GD + "actordata.xml"].decode("utf-8")
    files[GD + "actordata.xml"] = once(a, SCV_OLD, SCV_NEW).encode("utf-8")
    m = files[GD + "modeldata.xml"].decode("utf-8")
    i = m.index('    <CModel id="IH_InfestedSCVModel"')
    j = m.index("</CModel>\n", i) + len("</CModel>\n")
    files[GD + "modeldata.xml"] = (m[:i] + m[j:]).encode("utf-8")

    hdr = MAP + "documentheader"
    files[hdr] = replace_dependencies(files[hdr], DEPENDENCIES[1:], DEPENDENCIES)
    doc = MAP + "documentinfo"
    swarm = b"        <Value>bnet:Swarm Story (Campaign)/0.0/999,file:Campaigns/SwarmStory.SC2Campaign</Value>"
    d = files[doc]
    assert d.count(swarm) == 1
    files[doc] = d.replace(swarm, f"        <Value>{COOP_DEP}</Value>\r\n".encode() + swarm)

    for n in list(files):
        if n.endswith("localizeddata/gamestrings.txt"):
            kokr = "/kokr.sc2data/" in n
            g = files[n].decode("utf-8-sig").rstrip("\r\n")
            g += "\r\nObjective/Name/ZLab01Objective01=" + ("사령부를 감염시키십시오 /// Infest the Command Center" if kokr else "Infest the Command Center")
            files[n] = (g + "\r\n").encode("utf-8-sig")
    with ZipFile(out, "w", ZIP_DEFLATED) as o:
        for n, dd in files.items():
            o.writestr(n, dd)
    print("0.1.32 완료")


if __name__ == "__main__":
    main(*sys.argv[1:3])
