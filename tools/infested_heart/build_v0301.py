#!/usr/bin/env python3
"""감염된 심장 0.2.4에 원본 약속 지점 맵을 패치하여 0.3.1을 만든다."""

import argparse
from copy import deepcopy
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_v0121 import LOCALES, MAP, localized, restore
from build_v0123 import COOP_DEP, DEPENDENCIES, SWARM_DEP, patch_docinfo, replace_dependencies
from build_v0155 import enemy_function
from build_v0160 import (BASE, DATA_PATH, HERO, HERO_NAME, catalog_delta, catalog_index,
                         function, replace_once, strings, strings_bytes, xml_bytes)

MAP3 = "zlab03.SC2Map/"
SOURCE = Path("/tmp/ih-original-03/zlab03.SC2Map")
REFERENCE = Path("/tmp/ih-ref")
WORKERS = ("41", "86", "194", "476")
DEFENSES = ("70", "287", "119")
BUNKER_LIFE = 75  # 시험값
WAVE_PERCENT = 20  # 시험값
REFILL = 1
MINERAL_CAPACITY = 1950
GAS_CAPACITY = 3000
CC = "IH_InfestedCC"
BARRACKS = "IH_InfestedBarracks"
ENGINEERING = "IH_InfestedEngBay"
TECH_LAB = "IH_InfestedTechLab"
BUILD = "IH_BuildCommandCenter"
ADDON = "IH_BarracksAddon"
LAB_RESEARCH = "IH_InfantryResearch"
BAY_RESEARCH = "IH_StructureResearch"
RANGED_WEAPONS = {"InfestedTerranCampaign": "InfestedTerranCampaign",
                  "InfestedGuassRifle": "InfestedGuassRifle"}
RANGED_UNITS = ("InfestedTerranCampaign", "InfestedTerranCampaignBurrowed", "InfestorTerran")
BUILDINGS = (CC, BARRACKS, ENGINEERING, TECH_LAB, "IH_InfestedFactory", "IH_InfestedStarport",
             "IH_InfestedBunker", "IH_InfestedSupply", "IH_InfestedArmory", "IH_InfestedMissileTurret")
RESEARCH = {
    "SIMarineTrooperRange": ("망막 증강", "Retinal Augmentation", "감염된 해병과 감염된 테란의 공격 사거리 +1.",
                            "Infested Marines and Infested Terrans gain +1 attack range.", "R",
                            "btn-upgrade-zerg-stukov-infestedmarinerangeupgrade"),
    "SIMarinePlaguedMunitions": ("역병 탄약", "Plagued Munitions", "감염된 해병과 감염된 테란의 공격에 15초간 지속 피해를 추가합니다.",
                                "Infested Marine and Infested Terran attacks deal damage over 15 seconds.", "P",
                                "btn-ability-stukov-plaugedmunitions"),
    "StukovInfestedCivilianSpawnBroodlingOnDeath": (
        "공생충 부화", "Broodling Gestation", "감염된 거주민이 죽으면 공생충 한 기가 생성됩니다.",
        "Infested Civilians spawn a Broodling on death.", "G", "btn-upgrade-zerg-stukov-infestedspawnbroodling"),
    "IH_BuildingArmor": ("감염 건물 장갑", "Infested Building Armor", "감염 건물 방어력 +2.",
                         "Infested buildings gain +2 armor.", "A", "btn-upgrade-terran-buildingarmor"),
    "IH_BuildingLife": ("감염 건물 강화", "Fortified Infested Structures", "감염 건물 최대 생명력 +150.",
                        "Infested buildings gain +150 maximum life.", "F", "btn-building-terran-bunker"),
}


def patch_objects(data):
    tree = ET.fromstring(data)
    units = {node.get("Id"): node for node in tree.findall("ObjectUnit")}
    for oid, old, new in (("1", "Hatchery", CC), *((oid, "Drone", "SISCV") for oid in WORKERS)):
        node = units[oid]
        if (node.get("UnitType"), node.get("Player")) != (old, "1"):
            raise ValueError(f"시작 유닛 원본 불일치 {oid}")
        node.set("UnitType", new)
    resources = [(oid, int(node.get("Resources")), node.get("Position").split(",")[:2]
                  if node.get("UnitType") == "VespeneGeyser" else None)
                 for oid, node in units.items() if node.get("Resources")]
    if sorted(capacity for _, capacity, _ in resources) != [MINERAL_CAPACITY] * 7 + [GAS_CAPACITY]:
        raise ValueError("원본 채취 지점 수 불일치")
    return xml_bytes(tree), resources


def resource_script(resources):
    calls = []
    for oid, capacity, position in resources:
        field = f"IH_GasDeposit(Point({', '.join(position)}))" if position else f"UnitFromId({oid})"
        calls.append(f"    IH_Refill({field}, {capacity});")
    refill_calls = "\n".join(calls)
    return f"""const int IH_RESOURCE_REFILL = {REFILL};

unit IH_GasDeposit(point location) {{
    region site = RegionCircle(location, 0.5);
    unitfilter alive = UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32)));
    unit extractor = UnitGroupUnit(UnitGroup("Extractor", c_playerAny, site, alive, 1), 1);
    if (extractor != null && !UnitTestState(extractor, c_unitStateUnderConstruction)) {{
        return extractor;
    }}
    return UnitGroupUnit(UnitGroup("VespeneGeyser", c_playerAny, site, alive, 1), 1);
}}

void IH_Refill(unit field, int capacity) {{
    int current;
    if (field == null || !UnitIsAlive(field)) {{
        return;
    }}
    current = UnitGetPropertyInt(field, c_unitPropResources, true);
    if (current < capacity) {{
        UnitSetPropertyInt(field, c_unitPropResources, MinI(current + IH_RESOURCE_REFILL, capacity));
    }}
}}

bool IH_RefillResources(bool testConds, bool runActions) {{
    if (!runActions || gv_inCinematic || gv_gameOver) {{
        return true;
    }}
{refill_calls}
    return true;
}}

"""


def patch_script(raw, first, resources):
    script = raw.decode("utf-8-sig").replace("\r\n", "\n")
    source = first.decode("utf-8-sig").replace("\r\n", "\n")
    shared = "\n".join(function(source, decl) for decl in (
        "string IH_BuildingType(", "bool IH_Convert(", "void IH_RestoreGameplayUI(",
    ))
    script = replace_once(script, "bool gf_PlayerIsInCombat () {",
                          "const int IH_PLAYER = 1;\nint ih_menuContainer = c_invalidDialogControlId;\n\n"
                          + shared + "\n" + resource_script(resources)
                          + enemy_function().replace("\r\n", "\n") + "bool gf_PlayerIsInCombat () {")
    script = script.replace('"KerriganGhostLab"', f'"{HERO}"').replace('"Hatchery"', f'"{CC}"')
    script = replace_once(script, '    libSwaC_gf_SetHatcheryRallyPoint(UnitFromId(1), PointFromId(80));',
                          '    UnitIssueOrder(UnitFromId(1), OrderTargetingPoint(AbilityCommand("RallyCommand", 0), PointFromId(80)), c_orderQueueReplace);\n'
                          '    libSwaC_gf_SetHatcheryRallyPoint(UnitFromId(1), PointFromId(80));')
    script = replace_once(script, '    gv_kerrigan = UnitLastCreated();', '''    gv_kerrigan = UnitLastCreated();
    AchievementsDisable(1);
    TriggerAddEventUnitBehaviorChange(TriggerCreate("IH_Convert"), null, "IH_Infesting", c_unitBehaviorChangeCreate);
    TriggerAddEventTimePeriodic(TriggerCreate("IH_RefillResources"), 1.0, c_timeGame);
    TechTreeAbilityAllow(1, AbilityCommand("TrainQueen", 0), true);
    TechTreeAbilityAllow(1, AbilityCommand("IH_InfectionSpores", 0), true);
    TechTreeAbilityAllow(1, AbilityCommand("IH_InfestStructure", 0), true);
    TechTreeAbilityAllow(1, AbilityCommand("IH_SummonInfestedTerrans", 0), true);
    IH_BuffTerranEnemy(3);
    IH_BuffTerranEnemy(4);
    IH_BuffTerranEnemy(7);
''' + "\n".join(
        f'    UnitSetPropertyFixed(UnitFromId({oid}), c_unitPropLifeMax, '
        f'UnitGetPropertyFixed(UnitFromId({oid}), c_unitPropLifeMax, true) + {BUNKER_LIFE}.0);\n'
        f'    UnitSetPropertyFixed(UnitFromId({oid}), c_unitPropLifePercent, 100.0);'
        for oid in DEFENSES))
    script = replace_once(script, '    libSwaC_gf_RegisterCampaignKerrigan(UnitLastCreated());\n    gv_victoryKerrigan',
                          '    gv_victoryKerrigan')
    script = re.sub(r'(?m)^.*(?:"KerriganWalk"|CampaignAwardAchievement\().*\n', '', script)
    script = re.sub(r'(?m)^    if \([^\n]+\) \{\n    \}\n', '', script)
    script = script.replace('    gv_inCinematic = false;', '    gv_inCinematic = false;\n    IH_RestoreGameplayUI();')
    script = replace_once(script,
        '    TriggerAddEventUnitOrder(gt_CollectGasOrderIssued, null, AbilityCommand("DroneHarvest", 0));',
        '    TriggerAddEventUnitOrder(gt_CollectGasOrderIssued, null, AbilityCommand("DroneHarvest", 0));\n'
        '    TriggerAddEventUnitOrder(gt_CollectGasOrderIssued, null, AbilityCommand("SCVHarvest", 0));')
    # Hide both worker types in the original intro and victory groups.
    for group in ("auto61D0FEDB_g", "autoFF299B69_g"):
        start = re.search(rf'(?m)^    {group} = (UnitGroup\("Drone",.*\));$', script)
        scvs = start[1].replace('"Drone"', '"SISCV"')
        script = replace_once(script, start[0], f"{start[0]}\n    UnitGroupAddUnitGroup({group}, {scvs});")
    script = replace_once(script, '        TechTreeUpgradeAddLevel(auto1D4D8B7F_var, "TerranInfantryWeaponsLevel1", 1);',
                          '        IH_BuffTerranEnemy(auto1D4D8B7F_var);')
    script = replace_once(script, '    UnitGroupIssueOrder(gv_aI_FirstAttackWave, OrderTargetingUnit',
                          '''    if (UnitGroupCount(gv_aI_FirstAttackWave, c_unitCountAlive) >= 3) {
        UnitGroupAddUnitGroup(gv_aI_FirstAttackWave, UnitCreate(1, "Marine", 0, gv_pLAYER_04_DOMINION_RIGHT,
            UnitGetPosition(UnitGroupUnit(gv_aI_FirstAttackWave, 1)), 270.0));
    }
    UnitGroupIssueOrder(gv_aI_FirstAttackWave, OrderTargetingUnit''')
    # Scale each scripted wave as a whole. Put the rounded increment in its first unit type.
    matches = list(re.finditer(r'CreateUnitsAtPoint2\(libNtve_gf_DifficultyValueInt\(([\d, ]+)\), "(\w+)"', script))
    if len(matches) != 9:
        raise ValueError("후반 원본 공세 구성 불일치")
    for offset in (6, 3, 0):
        group = matches[offset:offset + 3]
        counts = [[int(x) for x in entry[1].split(",")] for entry in group]
        boosted = [n + rounded_bonus(sum(wave)) for n, wave in zip(counts[0], zip(*counts))]
        first_match = group[0]
        script = script[:first_match.start(1)] + ", ".join(map(str, boosted)) + script[first_match.end(1):]
    return script.replace("\n", "\r\n").encode()


def rounded_bonus(total):
    return (total * WAVE_PERCENT + 50) // 100


def patch_ai(data):
    script = data.decode("utf-8-sig")
    pattern = re.compile(r'AIAttackWaveAddUnits\(([2-5]), (\d+), "(\w+)"\);')
    sections = re.split(r'(?=^bool ai\w+_runFunc \()', script, flags=re.M)
    for index, section in enumerate(sections):
        totals = {}
        for match in pattern.finditer(section):
            difficulty, count, _ = match.groups()
            totals[difficulty] = totals.get(difficulty, 0) + int(count)

        def scale(match):
            difficulty, count, unit = match.groups()
            count = int(count) + rounded_bonus(totals.pop(difficulty, 0))
            return f'AIAttackWaveAddUnits({difficulty}, {count}, "{unit}");'

        sections[index] = pattern.sub(scale, section)
    return "".join(sections).encode()


def patch_catalogs(third, first, baseline, reference):
    catalogs = {}
    for name, data in third.items():
        if name.startswith(DATA_PATH) and name.endswith("data.xml"):
            catalogs[name[len(DATA_PATH):-len("data.xml")]] = ET.fromstring(data)
    for name, patches in catalog_delta(first, baseline):
        kind = name[len(DATA_PATH):-len("data.xml")]
        tree = catalogs.setdefault(kind, ET.Element("Catalog"))
        existing = catalog_index(tree)
        for node in patches:
            if node.get("id") in existing:
                raise ValueError(f"원본 카탈로그 충돌 {name} {node.get('id')}")
            tree.append(node)

    def get(kind, rid):
        return catalog_index(catalogs[kind])[rid]

    def add(kind, tag, rid, **attrs):
        return ET.SubElement(catalogs.setdefault(kind, ET.Element("Catalog")), tag, id=rid, **attrs)

    minerals = add("behavior", "CBehaviorResource", "MineralFieldMinerals")
    ET.SubElement(minerals, "Capacity", value=str(MINERAL_CAPACITY))
    ET.SubElement(minerals, "Flags", index="RemoveWhenEmpty", value="0")
    extractor_gas = add("behavior", "CBehaviorResource", "HarvestableVespeneGeyserGasZerg")
    ET.SubElement(extractor_gas, "Capacity", value=str(GAS_CAPACITY))

    coop = reference / "mods/starcoop/starcoop.sc2mod/base.sc2data/GameData"
    addon = deepcopy(ET.parse(coop / "UnitData.xml").find('./CUnit[@id="SITechLab"]'))
    addon.set("id", TECH_LAB)
    for node in list(addon):
        if node.tag == "AddedOnArray" or node.get("Link", "").endswith("TechLabMorph"):
            addon.remove(node)
    ET.SubElement(addon, "AddedOnArray", UnitLink=BARRACKS, BehaviorLink="SIBarracksTechLab")
    catalogs["unit"].append(addon)
    actor = deepcopy(ET.parse(coop / "ActorData.xml").find('./CActorUnit[@id="SIBarracksTechLab"]'))
    actor.set("id", TECH_LAB)
    actor.set("unitName", TECH_LAB)
    actor.find("HighlightTooltip").set("value", f"Unit/Name/{TECH_LAB}")
    ET.SubElement(actor, "BuildModel", value="SITechLabBuild")
    ET.SubElement(actor, "On", Terms=f"UnitConstruction.{TECH_LAB}.Start", Send=f"Create {TECH_LAB}Build")
    catalogs["actor"].append(actor)
    build_actor = add("actor", "CActorModel", TECH_LAB + "Build", parent="SITechLabBuild")
    ET.SubElement(build_actor, "Model", value="SITechLabBuild")
    addon_ability = add("abil", "CAbilBuild", ADDON, parent="SITerranAddOns")
    info = ET.SubElement(addon_ability, "InfoArray", index="Build1", Unit=TECH_LAB, Time="25")
    ET.SubElement(info, "Button", DefaultButtonFace=TECH_LAB)

    def card_button(card, face, command, row, column, **attrs):
        ET.SubElement(card, "LayoutButtons", Face=face, Type="AbilCmd", AbilCmd=command,
                      Row=str(row), Column=str(column), **attrs)

    command_center = get("unit", CC)
    ET.SubElement(command_center, "AbilArray", Link="TrainQueen")
    ET.SubElement(command_center, "AbilArray", Link="RallyHatchery")
    card_button(command_center.find("CardLayouts"), "Queen", "TrainQueen,Train1", 0, 2)
    queen = add("abil", "CAbilTrain", "TrainQueen")
    info = ET.SubElement(queen, "InfoArray", index="Train1", Time="30")
    ET.SubElement(info, "Button", DefaultButtonFace="Queen", State="Restricted", Requirements="HaveSpawningPool")

    barracks = get("unit", BARRACKS)
    ET.SubElement(barracks, "AddOnOffsetX", value="2.5")
    ET.SubElement(barracks, "AddOnOffsetY", value="-0.5")
    ET.SubElement(barracks, "AbilArray", Link=ADDON)
    card_button(barracks.find("CardLayouts"), TECH_LAB, ADDON + ",Build1", 1, 0)
    for structure, original, slot, duration in (
        (BARRACKS, "Barracks", 2, 65), (ENGINEERING, "EngineeringBay", 3, 35),
    ):
        info = ET.SubElement(get("abil", BUILD), "InfoArray", index=f"Build{slot}", Unit=structure, Time=str(duration))
        ET.SubElement(info, "Button", DefaultButtonFace=structure)
        building = get("actor", structure)
        ET.SubElement(building, "BuildModel", value=original + "Build")
        ET.SubElement(building, "PlacementModel", value=original + "Placement")
        ET.SubElement(building, "On", Terms=f"UnitConstruction.{structure}.Start", Send=f"Create {structure}Build")
        build_actor = add("actor", "CActorModel", structure + "Build", parent="TerranBuildingBuild")
        ET.SubElement(build_actor, "Model", value=original + "Build")

    worker = add("unit", "CUnit", "SISCV")
    ET.SubElement(worker, "AbilArray", Link="SIAdvancedBuild", removed="1")
    ET.SubElement(worker, "AbilArray", Link=BUILD)
    source_worker = ET.parse(coop / "UnitData.xml").find('./CUnit[@id="SISCV"]')
    for index, source_card in enumerate(source_worker.findall("CardLayouts")):
        card = ET.SubElement(worker, "CardLayouts", index=str(index))
        if index == 0:
            for button_index, button in enumerate(source_card.findall("LayoutButtons")):
                if button.get("Face") == "Halt":
                    card_button(card, "Halt", BUILD + ",Halt", 2, 4, index=str(button_index))
                elif button.get("Face") == "TerranBuildAdvanced":
                    ET.SubElement(card, "LayoutButtons", index=str(button_index), removed="1")
            continue
        if index != 1:
            continue
        commands = {"SICommandCenter": (1, "IH_BuildCommandCenter"),
                    "SIBarracks": (2, BARRACKS), "SIEngineeringBay": (3, ENGINEERING)}
        for button_index, button in enumerate(source_card.findall("LayoutButtons")):
            face = button.get("Face")
            if face in commands:
                slot, replacement = commands[face]
                card_button(card, replacement, f"{BUILD},Build{slot}", button.get("Row"),
                            button.get("Column"), index=str(button_index))
            elif face != "Cancel":
                ET.SubElement(card, "LayoutButtons", index=str(button_index), removed="1")

    for producer, research_id, upgrades in (
        (addon, LAB_RESEARCH, tuple(RESEARCH)[:3]),
        (get("unit", ENGINEERING), BAY_RESEARCH, tuple(RESEARCH)[3:]),
    ):
        ability = add("abil", "CAbilResearch", research_id)
        ET.SubElement(producer, "AbilArray", Link=research_id)
        for column, upgrade in enumerate(upgrades):
            face = "IH_Research_" + upgrade
            command = f"Research{column + 1}"
            icon = "Assets\\Textures\\" + RESEARCH[upgrade][-1] + ".dds"
            button = add("button", "CButton", face)
            ET.SubElement(button, "Icon", value=icon)
            req = "IH_Learn_" + upgrade
            count = add("requirementnode", "CRequirementCountUpgrade", req + "Count")
            ET.SubElement(count, "Count", Link=upgrade, State="QueuedOrBetter")
            negate = add("requirementnode", "CRequirementNot", req + "Not")
            ET.SubElement(negate, "OperandArray", index="0", value=req + "Count")
            ET.SubElement(add("requirement", "CRequirement", req), "NodeArray", index="Show", Link=req + "Not")
            info = ET.SubElement(ability, "InfoArray", index=command, Time="60", Upgrade=upgrade)
            for resource in ("Minerals", "Vespene"):
                ET.SubElement(info, "Resource", index=resource, value="100")
            ET.SubElement(info, "Button", DefaultButtonFace=face, Requirements=req)
            card_button(producer.find("CardLayouts"), face, f"{research_id},{command}", 0, column)

    # Extend the live cooperative range upgrade to these campaign weapon IDs.
    range_upgrade = add("upgrade", "CUpgrade", "SIMarineTrooperRange")
    for weapon, damage in RANGED_WEAPONS.items():
        ET.SubElement(range_upgrade, "EffectArray", Reference=f"Weapon,{weapon},Range", Value="1")
        record = catalog_index(catalogs["weapon"]).get(weapon)
        if record is None:
            record = add("weapon", "CWeaponLegacy", weapon)
        attack = record.find("Effect")
        if attack is None:
            attack = ET.SubElement(record, "Effect")
        hit = add("effect", "CEffectSet", "IH_Plagued_" + weapon)
        attack.set("value", hit.get("id"))
        for link in (damage, "IH_ApplyPlague"):
            ET.SubElement(hit, "EffectArray", value=link)
    apply_plague = add("effect", "CEffectApplyBehavior", "IH_ApplyPlague")
    ET.SubElement(apply_plague, "ValidatorArray", value="HavePlaguedMunitions")
    ET.SubElement(apply_plague, "Behavior", value="SIInfestedTrooperMarinePlaguedMunitions")
    for unit in RANGED_UNITS:
        ET.SubElement(range_upgrade, "AffectedUnitArray", value=unit)
    for unit in ("InfestedCivilian", "InfestedCivilianBurrowed"):
        ET.SubElement(get("unit", unit), "BehaviorArray", Link="StukovInfestedCivilianSpawnBroodlingOnDeath")
    for upgrade, fields, value in (
        ("IH_BuildingArmor", ("LifeArmor", "LifeArmorLevel"), "2"),
        ("IH_BuildingLife", ("LifeMax", "LifeStart"), "150"),
    ):
        record = add("upgrade", "CUpgrade", upgrade)
        for unit in BUILDINGS:
            ET.SubElement(record, "AffectedUnitArray", value=unit)
            for field in fields:
                ET.SubElement(record, "EffectArray", Reference=f"Unit,{unit},{field}", Value=value)
    for rid, icon in (
        (TECH_LAB, "btn-building-stukov-infestedtechlab"),
        (BARRACKS, "btn-building-terran-barracks"),
        (ENGINEERING, "btn-building-terran-engineeringbay"),
    ):
        ET.SubElement(add("button", "CButton", rid), "Icon", value="Assets\\Textures\\" + icon + ".dds")
    for kind, tree in catalogs.items():
        third[DATA_PATH + kind + "data.xml"] = xml_bytes(tree)


def patch_translations(third, first, baseline):
    ko_path = localized("kokr", "gamestrings").removeprefix(MAP)
    ko = strings(third[ko_path])
    original = strings(baseline[MAP + ko_path])
    shared = strings(first[MAP + ko_path])
    ko.update({key: value for key, value in shared.items()
               if original.get(key) != value and key.startswith(
                   ("Abil/", "Actor/", "Behavior/", "Button/", "Effect/", "Unit/", "Weapon/"))})
    for key, value in ko.items():
        ko[key] = (value.replace("사라 케리건", "불결한 존재").replace("케리건", "불결한 존재")
                   .replace("Sarah Kerrigan", "The Unclean One").replace("Kerrigan", "the Unclean One")
                   .replace("부화장", "감염된 사령부").replace("Hatchery", "Infested Command Center"))
    ko["MapInfo/Player01/Name"] = HERO_NAME
    ko["LoadingScreen/Tip"] = (
        "일벌레와 감염된 건설로봇으로 자원을 채취하십시오. 광물과 가스 매장량은 서서히 회복됩니다. /// "
        "Harvest with Drones and Infested SCVs. Mineral and gas deposits slowly replenish."
    )
    ko["Unit/Name/" + TECH_LAB] = "감염된 기술실 /// Infested Tech Lab"
    hotkeys = {}
    for face, key, name, tip in (
        (TECH_LAB, "T", ko["Unit/Name/" + TECH_LAB],
         "감염 보병의 업그레이드를 연구하는 병영 부착물입니다. /// Barracks add-on for infested infantry research."),
        (BARRACKS, "B", "감염된 병영 /// Infested Barracks",
         "감염 보병을 생산합니다. /// Trains infested infantry."),
        (ENGINEERING, "E", "감염된 공학 연구소 /// Infested Engineering Bay",
         "감염 건물의 업그레이드를 연구합니다. /// Researches upgrades for infested buildings."),
    ):
        ko["Button/Name/" + face] = name
        ko["Button/Tooltip/" + face] = tip
        hotkeys["Button/Hotkey/" + face] = key
    for rid, (name_ko, name_en, tip_ko, tip_en, key, _) in RESEARCH.items():
        face = "IH_Research_" + rid
        ko["Button/Name/" + face] = f"{name_ko} /// {name_en}"
        ko["Button/Tooltip/" + face] = f"{tip_ko} /// {tip_en}"
        ko["Upgrade/Name/" + rid] = f"{name_ko} /// {name_en}"
        hotkeys["Button/Hotkey/" + face] = key
    for lang in ("kokr", *LOCALES):
        text_path = localized(lang, "gamestrings").removeprefix(MAP)
        key_path = localized(lang, "gamehotkeys").removeprefix(MAP)
        third[text_path] = strings_bytes(ko if lang == "kokr" else
                                        {key: value.rsplit(" /// ", 1)[-1] for key, value in ko.items()})
        third[key_path] = strings_bytes(strings(first[MAP + key_path]) | hotkeys)


def main(src, out, original, base, reference):
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        files = {info.filename: archive.read(info) for info in archive.infolist()}
    metadata = strings(files["metadata.txt"])
    if (metadata.get("version"), metadata.get("campaign")) != ("0.2.4", "HotS"):
        raise ValueError("입력은 군심 0.2.4 ZIP이어야 함")
    baseline, _, _ = restore(base)
    third = {path.relative_to(original).as_posix(): path.read_bytes()
             for path in sorted(original.rglob("*")) if path.is_file()}
    third["objects"], resources = patch_objects(third["objects"])
    third["mapscript.galaxy"] = patch_script(third["mapscript.galaxy"], files[MAP + "mapscript.galaxy"], resources)
    for name in list(third):
        if re.fullmatch(r"ai[0-9a-f]{8}\.galaxy", name):
            third[name] = patch_ai(third[name])
    third["documentheader"] = replace_dependencies(third["documentheader"], (SWARM_DEP,), DEPENDENCIES)
    marker = b"    <Dependencies>\r\n"
    third["documentinfo"] = replace_once(patch_docinfo(third["documentinfo"]), marker,
                                        marker + f"        <Value>{COOP_DEP}</Value>\r\n".encode())
    for name, data in files.items():
        if name.startswith(MAP) and name.endswith(".version"):
            third.setdefault(name.removeprefix(MAP), data)
    patch_catalogs(third, files, baseline, reference)
    patch_translations(third, files, baseline)
    metadata.update(version="0.3.1", desc="실험실 쥐, 또 다른 시작, 약속 지점 /// Lab Rat, Back in the Saddle, and Rendezvous")
    files["metadata.txt"] = strings_bytes(metadata)
    with ZipFile(out, "w", ZIP_DEFLATED) as archive:
        for name, data in [*files.items(), *((MAP3 + name, data) for name, data in third.items())]:
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--original", type=Path, default=SOURCE)
    parser.add_argument("--base", type=Path, default=BASE)
    parser.add_argument("--reference", type=Path, default=REFERENCE)
    args = parser.parse_args()
    main(args.src, args.out, args.original, args.base, args.reference)
