#!/usr/bin/env python3
"""0.1.50의 시작 일꾼을 독립 카탈로그와 명령 카드를 갖춘 감염 SCV로 교체한다."""
import argparse
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

from build_v0148 import once
from build_v0150 import BUILD_ABILITY, DATA, MAP, append_records

WORKER = "IH_TutorialSCV"
STARCOOP_DATA = Path("mods/starcoop/starcoop.sc2mod/base.sc2data/GameData")
BUILD_ALLOW = f'TechTreeAbilityAllow(IH_PLAYER, AbilityCommand("{BUILD_ABILITY}", 0), true);'
CC_ALLOW = 'TechTreeUnitAllow(IH_PLAYER, "IH_InfestedCC", true);'
WORKER_ALLOW = f'TechTreeUnitAllow(IH_PLAYER, "{WORKER}", true);'
HARVEST_EVENT = ('    TriggerAddEventUnitAbility(gt_HarvestingStarted, null, '
                 'AbilityCommand("DroneHarvest", 0), c_abilHarvestStageWaitAtResource, false);')


def patch_tutorial(script):
    for point in (2, 24):
        original = f'"Drone", c_unitCreateIgnorePlacement, gv_pLAYER_02_DOMINION2, PointFromId({point})'
        script = once(script, original, original.replace('"Drone"', f'"{WORKER}"'))
    for old in ('autoD12EAE3B_val == "SISCV"', 'UnitTypeGetName("SISCV"), null'):
        script = once(script, old, old.replace("SISCV", WORKER))
    script = once(script,
                  f'    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("{BUILD_ABILITY}", 0), true);\r\n',
                  "")
    return once(script, HARVEST_EVENT, HARVEST_EVENT + "\r\n" + HARVEST_EVENT.replace("DroneHarvest", "SCVHarvest"))


def patch_module(script):
    start = script.index("void IH_ReplaceStartingDrone() {")
    end = script.index("const int IH_MINERAL_REFILL", start)
    script = script[:start] + script[end:]
    script = once(script, "    IH_ReplaceStartingDrone();\r\n", "")
    return once(script, f'    {BUILD_ALLOW.replace("true", "false")}\r\n'
                '    TechTreeUnitAllow(IH_PLAYER, "IH_InfestedSCV", true);',
                f"    {CC_ALLOW}\r\n    {WORKER_ALLOW}\r\n    {BUILD_ALLOW}\r\n"
                '    TechTreeUnitAllow(IH_PLAYER, "SISCV", true);')


def make_worker(reference):
    unit = ET.parse(reference / STARCOOP_DATA / "UnitData.xml").find('./CUnit[@id="SISCV"]')
    unit.set("id", WORKER)
    unit.find("Race").set("value", "Terr")
    ET.SubElement(unit, "Name", value="Unit/Name/SISCV")
    # 튜토리얼 일꾼에는 이동·공격·수리·채취와 전용 건설만 제공한다.
    abilities = {"stop", "attack", "move", "Repair", "SCVHarvest"}
    for ability in unit.findall("AbilArray"):
        if ability.get("Link") not in abilities:
            unit.remove(ability)
    ET.SubElement(unit, "AbilArray", Link=BUILD_ABILITY)
    card, *submenus = unit.findall("CardLayouts")
    for submenu in submenus:
        unit.remove(submenu)
    for button in list(card):
        if button.get("AbilCmd", "").partition(",")[0] not in abilities:
            card.remove(button)
    ET.SubElement(card, "LayoutButtons", Face=BUILD_ABILITY, Type="AbilCmd",
                  AbilCmd=f"{BUILD_ABILITY},Build1", Row="2", Column="0")
    ET.SubElement(card, "LayoutButtons", Face="Halt", Type="AbilCmd",
                  AbilCmd=f"{BUILD_ABILITY},Halt", Row="2", Column="4")

    actor = ET.parse(reference / STARCOOP_DATA / "ActorData.xml").find('./CActorUnit[@id="SISCV"]')
    actor.set("id", WORKER)
    actor.set("unitName", WORKER)
    for node in actor.findall("On"):
        if terms := node.get("Terms"):
            node.set("Terms", terms.replace("Confirmation.SISCV.", f"Confirmation.{WORKER}."))
    return unit, actor


def main(src, out, reference):
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    if b"version=0.1.50" not in files["metadata.txt"].splitlines():
        raise ValueError("입력 ZIP 버전은 0.1.50이어야 함")
    files["metadata.txt"] = files["metadata.txt"].replace(b"version=0.1.50", b"version=0.1.51", 1)

    script = MAP + "mapscript.galaxy"
    files[script] = patch_tutorial(patch_module(files[script].decode())).encode()
    unit, actor = make_worker(reference)
    units = DATA + "unitdata.xml"
    old_patch = re.search(rb'\n    <CUnit id="SISCV">.*?</CUnit>', files[units], re.S)
    if old_patch is None or BUILD_ABILITY.encode() not in old_patch[0]:
        raise ValueError("0.1.50 SISCV 덮어쓰기 레코드를 찾을 수 없음")
    files[units] = files[units][:old_patch.start()] + files[units][old_patch.end():]
    for kind, record in (("unit", unit), ("actor", actor)):
        path = DATA + kind + "data.xml"
        ET.indent(record, space="    ", level=1)
        files[path] = append_records(files[path], "\n    " + ET.tostring(record, encoding="unicode"))

    abils = DATA + "abildata.xml"
    files[abils] = once(files[abils].decode(), '        <ConstructionMover value="Construction"/>',
                        '        <FlagArray index="PeonMaintained" value="1"/>\n'
                        '        <ConstructionMover value="Construction"/>').encode()
    with ZipFile(out, "w", ZIP_DEFLATED) as release:
        for name, data in files.items():
            release.writestr(name, data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--reference", type=Path, required=True, help="SC2Mapster/SC2GameData 루트")
    args = parser.parse_args()
    main(args.src, args.out, args.reference)
