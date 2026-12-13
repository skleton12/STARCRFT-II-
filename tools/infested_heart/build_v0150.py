#!/usr/bin/env python3
"""실험실 쥐의 첫 드론, 사령부 건설 튜토리얼, 광물 매장량을 수정한다."""
import argparse
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

from build_v0121 import DATA, LOCALES, MAP, localized
from build_v0148 import INCOME_FN, once

BUILD_ABILITY = "IH_BuildCommandCenter"
BUILD_COST = 250  # 시험값. 시작 광물 300에서 이후 대군주용 50을 남긴다.
BUILD_TIME = 25  # 시험값, 게임 시간 초
REFILL_PER_SECOND = 1  # 시험값, 광물 덩어리 1개 기준
MINERAL_IDS = (45, 46, 47, 48, 49)

STRINGS = {
    "Button/Name/IH_BuildCommandCenter": ("감염된 사령부 건설", "Build Infested Command Center"),
    "Button/Tooltip/IH_BuildCommandCenter": (
        "광물을 반납하는 기지입니다. 애벌레를 생성하고 감염된 건설로봇을 생산합니다.",
        "Resource drop-off structure. Spawns Larvae and trains Infested SCVs."),
    "Objective/Name/ZLab01Objective01": (
        "감염된 사령부를 건설하십시오", "Build an Infested Command Center"),
    "Objective/Name/ZLab01Objective10": (
        "감염된 건설로봇을 선택하십시오", "Select the Infested SCV"),
    "IH/ObjectiveDetails": (
        "감염된 건설로봇으로 사령부를 건설하고, 그 사령부에서 감염된 건설로봇을 생산하십시오.",
        "Build an Infested Command Center with the Infested SCV, then train an Infested SCV from it."),
    "Param/Value/5D30EC5F": ("감염된 사령부 건설 위치", "Build the Infested Command Center here"),
    "Param/Value/6A8E78D3": (
        "자원을 채취하고 감염된 사령부를 건설합니다.", "Gathers resources and builds Infested Command Centers."),
    "Param/Value/7063BC5E": ("감염된 사령부 선택", "Select the Infested Command Center"),
    "Param/Value/AC4C3D7C": ("감염된 사령부 선택", "Select the Infested Command Center"),
    "Param/Value/BE485445": (
        "저그 유닛으로 변태합니다. 감염된 사령부에서 생성됩니다.",
        "Morphs into Zerg units. Spawns from the Infested Command Center."),
}

OBSOLETE_TRIGGERS = (
    "DroneSelectHelpLine01Q", "HatcheryPlacementLeftClick", "HatcheryPlacementLeftClickEnd",
    "ButtonClickedBasicMutation", "ButtonClickedMutateHatchery", "HatcheryBuildHelpLine01Q",
    "HatcheryBuildHelpLine02Q", "HatcheryCancelledQ",
)


def replace_function(script, name, body):
    pattern = rf"(?ms)^(?:bool|void) {name} ?\([^\n]*\) \{{\n.*?^\}}\n"
    return once(script, re.search(pattern, script)[0], body)


def patch_tutorial(script):
    script = script.replace("\r\n", "\n")
    for name in OBSOLETE_TRIGGERS:
        trigger = f"gt_{name}"
        script = replace_function(script, trigger + "_Func", "")
        script = replace_function(script, trigger + "_Init", "")
        script = once(script, f"trigger {trigger};\n", "")
        script = once(script, f"    {trigger}_Init();\n", "")
    script = once(script, "    TriggerStop(gt_DroneSelectHelpLine01Q);\n", "")
    script = replace_function(script, "gt_DroneOpeningEventQ_Func", """bool gt_DroneOpeningEventQ_Func (bool testConds, bool runActions) {
    if (!runActions || gv_gameOver || gv_inCinematic) {
        return true;
    }
    if (!gv_droneSelected) {
        gf_CreateFirstDroneHelper(true);
    }
    return true;
}
""")
    # 선택 직후 건설 단계로 이어진다. 원래 rescue와 변수 기반 선택 이벤트를 사용한다.
    script = once(script, "    gf_CreateInfoText(gv_startingDrone);\n", """    gf_DestroyFirstDroneHelper();
    gf_CreateInfoText(gv_startingDrone);
""")
    script = once(script, "    TriggerExecute(gt_ObjectiveSelectDroneComplete, true, false);\n", """    TriggerExecute(gt_ObjectiveSelectDroneComplete, true, false);
    TriggerExecute(gt_HatcheryTeachtoMutate, true, false);
""")
    script = once(script, '    else if (autoD12EAE3B_val == "Drone") {', """    else if (autoD12EAE3B_val == "SISCV") {
        libSwaC_gf_SetUnitInfoTextCampaign(lp_cHOSEN_UNIT, StringExternal("Param/Value/6A8E78D3"), UnitTypeGetName("SISCV"), null);
    }
    else if (autoD12EAE3B_val == "Drone") {""")
    script = replace_function(script, "gt_HatcheryTeachtoMutate_Func", """bool gt_HatcheryTeachtoMutate_Func (bool testConds, bool runActions) {
    if (!runActions || gv_gameOver || gv_inCinematic || gv_firstHatchery != null) {
        return true;
    }
    TriggerEnable(TriggerGetCurrent(), false);
    TriggerExecute(gt_ObjectiveMutateHatcheryCreateQ, true, true);
    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("IH_BuildCommandCenter", 0), true);
    if (libHots_gf_DifficultyValueSwarmBoolean(true, true, false)) {
        UISetButtonHighlighted(PlayerGroupAll(), AbilityCommand("IH_BuildCommandCenter", 0), true);
    }
    TriggerExecute(gt_HatcheryMutationUIUpdate, true, false);
    return true;
}
""")
    script = replace_function(script, "gt_HatcheryCancelled_Func", """bool gt_HatcheryCancelled_Func (bool testConds, bool runActions) {
    if (runActions && gv_firstHatchery == null && EventUnit() != null
        && UnitGetOwner(EventUnit()) == gv_pLAYER_01_USER && UnitGetType(EventUnit()) == "IH_InfestedCC") {
        gv_hatcheryBuildingStarted = false;
    }
    return true;
}
""")
    for stage, action in (
        ("StartedQ", """    gv_hatcheryBuildingStarted = true;
    gf_DestroyFirstDroneHelper();
    TriggerExecute(gt_HatcheryPlacementRemove, true, true);"""),
        ("Completed", "    IH_FirstHatcheryReady(structure);"),
    ):
        script = replace_function(script, f"gt_HatcheryMutation{stage}_Func", f"""bool gt_HatcheryMutation{stage}_Func (bool testConds, bool runActions) {{
    unit structure = EventUnitProgressUnit();
    if (!runActions || gv_firstHatchery != null || structure == null
        || UnitGetOwner(structure) != gv_pLAYER_01_USER || UnitGetType(structure) != "IH_InfestedCC") {{
        return true;
    }}
{action}
    return true;
}}
""")
    for name in OBSOLETE_TRIGGERS:
        # 완료 함수 안에서 이전 안내 트리거를 끄던 코드도 제거한다.
        script = script.replace(f"    TriggerEnable(gt_{name}, false);\n", "")
        assert not re.search(rf"\bgt_{name}\b", script), name
    script = once(script, "    gv_firstHatchery = hatchery;\n", """    gv_firstHatchery = hatchery;
    IH_commandCenterBuilt = true;
    gf_CreateInfoText(hatchery);
    gf_DestroyFirstDroneHelper();
    TriggerExecute(gt_HatcheryPlacementRemove, true, true);
    UnitBehaviorAdd(hatchery, "InfestedVisual", hatchery, 1);
""")
    script = once(script, '            UISetButtonHighlighted(PlayerGroupAll(), AbilityCommand("ZergBuild", 0), false);\n',
                  '            UISetButtonHighlighted(PlayerGroupAll(), AbilityCommand("IH_BuildCommandCenter", 0), false);\n')
    script = once(script, '    libSwaC_gf_AddMissionTipUserData("Hatchery");\n', "")
    script = once(script, '    libSwaC_gf_AddMissionTipUserData("Zerg Structure");\n', "")
    script = once(script, '    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("ZergBuild", 0), true);\n', "")
    # 이후 애벌레 선택 안내는 갱신한 화면 표식을 사용한다.
    script, count = re.subn(r'(?m)^            libSwaC_gf_SendTransmissionCampaign\(null, "zMission_Lab01\|Line00136"[^\n]*\n'
                            r'            gv_adjutantSelectHatchery = TransmissionLastSent\(\);\n'
                            r'            TransmissionWait\(gv_adjutantSelectHatchery, 0.0\);\n', "", script)
    assert count == 2
    return script.replace("\n", "\r\n")


def patch_module(script):
    script = once(script, "const int IH_NEUTRAL = 0;\r\n", "")
    script = once(script, '    IH_Spawn("CommandCenter", IH_NEUTRAL, Point(43.5, 76.5), IH_SPAWN_RADIUS, 270.0);\r\n', "")
    script = once(script, """    if (kind == "IH_InfestedCC") {
        IH_commandCenterConverted = true;
        IH_FirstHatcheryReady(replacement);  // 사령부 감염 = 원본 부화장 변이 완료
    }
""".replace("\n", "\r\n"), "")
    script = script.replace("IH_commandCenterConverted", "IH_commandCenterBuilt")
    allowance = '    TechTreeAbilityAllow(IH_PLAYER, AbilityCommand("IH_InfestStructure", 0), '
    script = once(script, allowance + "false);  // 0.1.36: 부화장 안내 단계에서 연다\r\n",
                  allowance + 'true);\r\n    TechTreeAbilityAllow(IH_PLAYER, AbilityCommand("IH_BuildCommandCenter", 0), false);\r\n')
    refill = f"""const int IH_MINERAL_REFILL = {REFILL_PER_SECOND};
const int IH_MINERAL_FIELD_COUNT = {len(MINERAL_IDS)};
unit[IH_MINERAL_FIELD_COUNT] IH_mineralFields;
int[IH_MINERAL_FIELD_COUNT] IH_mineralCapacity;

void IH_InitMineralFields() {{
    int i = 0;
{chr(10).join(f'    IH_mineralFields[{i}] = UnitFromId({uid});' for i, uid in enumerate(MINERAL_IDS))}
    while (i < IH_MINERAL_FIELD_COUNT) {{
        IH_mineralCapacity[i] = UnitGetPropertyInt(IH_mineralFields[i], c_unitPropResources, true);
        i += 1;
    }}
}}

bool IH_RefillMineralFields(bool testConds, bool runActions) {{
    int i = 0;
    int amount;
    unit field;
    if (!runActions || gv_gameOver || gv_inCinematic) {{
        return true;
    }}
    while (i < IH_MINERAL_FIELD_COUNT) {{
        field = IH_mineralFields[i];
        if (UnitIsAlive(field)) {{
            amount = UnitGetPropertyInt(field, c_unitPropResources, true);
            if (amount < IH_mineralCapacity[i]) {{
                UnitSetPropertyInt(field, c_unitPropResources, MinI(amount + IH_MINERAL_REFILL, IH_mineralCapacity[i]));
            }}
        }}
        i += 1;
    }}
    return true;
}}

void IH_Start() {{"""
    replace_worker = """void IH_ReplaceStartingDrone() {
    unit drone = gv_startingDrone;
    unit worker;
    bool selected = UnitIsSelected(drone, IH_PLAYER);
    UnitSetState(drone, c_unitStateHidden, true);
    worker = IH_Spawn("SISCV", UnitGetOwner(drone), UnitGetPosition(drone), 2.0, UnitGetFacing(drone));
    if (worker == null) {
        UnitSetState(drone, c_unitStateHidden, false);
        return;
    }
    gv_startingDrone = worker;
    UnitRemove(drone);
    UnitSetState(worker, c_unitStateSelectable, true);
    UnitSetState(worker, c_unitStateTooltipable, true);
    libSwaC_gf_SetUnitInfoTextCampaign(worker, StringExternal("Param/Value/6A8E78D3"), UnitTypeGetName("SISCV"), null);
    if (selected) {
        UnitSelect(worker, IH_PLAYER, true);
    }
}

"""
    script = once(script, INCOME_FN, (replace_worker + refill).replace("\n", "\r\n"))
    script = once(script, "    AchievementsDisable(IH_PLAYER);\r\n",
                  "    AchievementsDisable(IH_PLAYER);\r\n    IH_ReplaceStartingDrone();\r\n")
    return once(script, '    TriggerAddEventTimePeriodic(TriggerCreate("IH_Income"), 1.0, c_timeGame);\r\n',
                '    IH_InitMineralFields();\r\n    TriggerAddEventTimePeriodic(TriggerCreate("IH_RefillMineralFields"), 1.0, c_timeGame);\r\n')


def append_records(data, records):
    suffix = b"</Catalog>"
    return data.replace(suffix, records.encode() + b"\n" + suffix, 1)


def set_strings(data, updates):
    rows = data.decode("utf-8-sig").splitlines()
    kept = [row for row in rows if row.partition("=")[0] not in updates]
    return ("\ufeff" + "\r\n".join(kept + [f"{key}={value}" for key, value in updates.items()]) + "\r\n").encode()


def main(src, out):
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    if b"version=0.1.49" not in files["metadata.txt"].splitlines():
        raise ValueError("입력 ZIP 버전은 0.1.49이어야 함")
    files["metadata.txt"] = files["metadata.txt"].replace(b"version=0.1.49", b"version=0.1.50", 1)
    objects = ET.fromstring(files[MAP + "objects"])
    assert tuple(int(u.get("Id")) for u in objects.iter("ObjectUnit")
                 if "MineralField" in u.get("UnitType", "")) == MINERAL_IDS
    script = MAP + "mapscript.galaxy"
    files[script] = patch_tutorial(patch_module(files[script].decode("utf-8"))).encode("utf-8")
    abil = DATA + "abildata.xml"
    files[abil] = append_records(files[abil], f"""
    <CAbilBuild id="{BUILD_ABILITY}">
        <FlagArray index="Interruptible" value="1"/>
        <FlagArray index="PeonDisableCollision" value="1"/>
        <ConstructionMover value="Construction"/>
        <InfoArray index="Build1" Unit="IH_InfestedCC" Time="{BUILD_TIME}">
            <Button DefaultButtonFace="{BUILD_ABILITY}"/>
        </InfoArray>
    </CAbilBuild>""")
    button = DATA + "buttondata.xml"
    files[button] = append_records(files[button], r"""
    <CButton id="IH_BuildCommandCenter">
        <Icon value="Assets\Textures\btn-building-terran-commandcenter.dds"/>
    </CButton>""")
    unit = DATA + "unitdata.xml"
    units = files[unit].decode()
    start = units.index('<CUnit id="IH_InfestedCC">')
    end = units.index("</CUnit>", start)
    units = units[:start] + once(units[start:end], '<CostResource index="Minerals" value="400"/>',
                                 f'<CostResource index="Minerals" value="{BUILD_COST}"/>') + units[end:]
    files[unit] = append_records(units.encode(), """
    <CUnit id="SISCV">
        <AbilArray Link="SIAdvancedBuild" removed="1"/>
        <AbilArray Link="IH_BuildCommandCenter"/>
        <CardLayouts>
            <LayoutButtons index="9" Face="IH_BuildCommandCenter" Type="AbilCmd" AbilCmd="IH_BuildCommandCenter,Build1" SubmenuCardId="" Row="2" Column="0"/>
            <LayoutButtons index="10" removed="1"/>
            <LayoutButtons index="11" Face="Halt" Type="AbilCmd" AbilCmd="IH_BuildCommandCenter,Halt" Row="2" Column="4"/>
        </CardLayouts>
    </CUnit>""")
    actor = DATA + "actordata.xml"
    marker = '<CActorUnit id="IH_InfestedCC" parent="GenericUnitStandardNoAutoSoundLinks" unitName="IH_InfestedCC">'
    files[actor] = once(files[actor].decode(), marker, marker + """
        <PlacementModel value="CommandCenterPlacement"/>
        <On Terms="UnitConstruction.IH_InfestedCC.Start" Send="Create IH_InfestedCCBuild"/>""").encode()
    files[actor] = append_records(files[actor], """
    <CActorModel id="IH_InfestedCCBuild" parent="TerranBuildingBuild">
        <Model value="CommandCenterBuild"/>
    </CActorModel>""")
    for lang in ("kokr", *LOCALES):
        path = localized(lang, "gamestrings")
        files[path] = set_strings(files[path], {
            key: f"{ko} /// {en}" if lang == "kokr" else en for key, (ko, en) in STRINGS.items()
        })
        path = localized(lang, "gamehotkeys")
        files[path] = set_strings(files[path], {"Button/Hotkey/IH_BuildCommandCenter": "C"})
    with ZipFile(out, "w", ZIP_DEFLATED) as release:
        for name, data in files.items():
            release.writestr(name, data)
    print("0.1.50 완료")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    main(args.src, args.out)
