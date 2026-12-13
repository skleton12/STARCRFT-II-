#!/usr/bin/env python3
"""감염된 심장 0.3.3에 방어 건물과 감염된 거주지를 추가한다."""

import argparse
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_v0160 import replace_once, strings, strings_bytes, xml_bytes
from build_v0301 import BUILD, DATA_PATH, REFERENCE
from build_v0303 import COOP_DATA

COMPOUND = "IH_CivilianStructure"
RALLY = "IH_CompoundRally"
WAVE = "IH_CompoundWave"
SPAWN = "IH_CompoundSpawn"
RESEARCH = "IH_CompoundResearch"
LIMIT = "IH_OneCompound"
HATCH = "SIMorphtoInfestedCivilian"
BUILDINGS = (
    ("IH_InfestedBunker", "SIInfestedBunker", 4, 4, 15, 1, 2, "Bunker", "U"),
    ("IH_InfestedMissileTurret", "SIMissileTurret", 5, 6, 6, 1, 3, "MissileTurret", "T"),
    (COMPOUND, "SICivilianStructure", 6, 7, 17, 1, 4, None, "V"),
)
BROOD = "StukovInfestedCivilianSpawnBroodlingOnDeath"
LANGUAGES = "kokr enus dede eses esmx frfr itit plpl ptbr ruru zhcn zhtw".split()


def permissions(mission):
    player = "IH_PLAYER" if mission == 1 else "gv_pLAYER_01_USER"
    units = [entry[0] for entry in BUILDINGS] + ["SICocoonInfestedCivilian", "SIInfestedCivilian"]
    commands = [(BUILD, entry[2] - 1) for entry in BUILDINGS]
    commands += [(RALLY, 0), (HATCH, 0), *((RESEARCH, index) for index in range(4))]
    return [
        *(f'    TechTreeUnitAllow({player}, "{unit}", true);' for unit in units),
        *(f'    TechTreeAbilityAllow({player}, AbilityCommand("{ability}", {index}), true);'
          for ability, index in commands),
    ]


def patch_map(files, prefix, mission, coop):
    catalogs = {}
    for kind in ("Abil", "Unit", "Actor", "Button", "Behavior", "Effect",
                 "Upgrade", "Requirement", "RequirementNode"):
        path = prefix + DATA_PATH + kind.lower() + "data.xml"
        catalogs[kind] = ET.fromstring(files.get(path, b"<Catalog/>"))

    def get(kind, rid):
        return catalogs[kind].find(f'*[@id="{rid}"]')

    def add(kind, tag, rid, **attrs):
        return ET.SubElement(catalogs[kind], tag, id=rid, **attrs)

    def clone(kind, rid, new_id):
        node = deepcopy(coop[kind].find(f'*[@id="{rid}"]'))
        node.set("id", new_id)
        catalogs[kind].append(node)
        return node

    compound = clone("Unit", "SICivilianStructure", COMPOUND)
    for node in list(compound):
        if node.tag in {"AbilArray", "BehaviorArray", "CardLayouts"}:
            compound.remove(node)
    for field, value in (("Footprint", "IH_Footprint3x3CreepNormalContour"),
                         ("PlacementFootprint", "IH_Footprint3x3CreepNormal")):
        compound.find(field).set("value", value)
    for link in ("BuildInProgress", "que5", RALLY, RESEARCH):
        ET.SubElement(compound, "AbilArray", Link=link)
    for link in (WAVE, "OnCreep", "ChronoBoostTarget"):
        ET.SubElement(compound, "BehaviorArray", Link=link)
    card = ET.SubElement(compound, "CardLayouts")
    ET.SubElement(card, "LayoutButtons", Face="CancelBuilding", Type="AbilCmd",
                  AbilCmd="BuildInProgress,Cancel", Row="2", Column="4")
    ET.SubElement(card, "LayoutButtons", Face="Cancel", Type="AbilCmd",
                  AbilCmd="que5,CancelLast", Row="2", Column="4")
    ET.SubElement(card, "LayoutButtons", Face=RALLY, Type="AbilCmd",
                  AbilCmd=RALLY + ",Execute", Row="1", Column="4")

    actor = clone("Actor", "SICivilianStructure", COMPOUND)
    actor.set("unitName", COMPOUND)
    actor.set("parent", "TerranBuilding")
    for node in actor.findall("On"):
        actor.remove(node)
    for node in actor.findall("DeathCustoms"):
        actor.remove(node)

    def construction(actor, target, model):
        for tag, value in (("BuildModel", model + "Build"),
                           ("PlacementModel", model + "Placement")):
            node = actor.find(tag)
            if node is None:
                node = ET.SubElement(actor, tag)
            node.set("value", value)
        ET.SubElement(actor, "On", Terms=f"UnitConstruction.{target}.Start",
                      Send=f"Create {target}Build")
        build_actor = add("Actor", "CActorModel", target + "Build", parent="TerranBuildingBuild")
        ET.SubElement(build_actor, "Model", value=model + "Build")

    construction(actor, COMPOUND, "Armory")
    actor.find("PlacementModel").set("value", "InfestedColonist_Structure_Stukov_Coop_Placement")

    req = add("Requirement", "CRequirement", LIMIT)
    ET.SubElement(req, "NodeArray", index="Use", Link=LIMIT + "Check")
    compare = add("RequirementNode", "CRequirementLT", LIMIT + "Check")
    ET.SubElement(compare, "OperandArray", index="0", value=LIMIT + "Count")
    ET.SubElement(compare, "OperandArray", index="1", value="1")
    count = add("RequirementNode", "CRequirementCountUnit", LIMIT + "Count")
    ET.SubElement(count, "Count", Link=COMPOUND, State="InProgressOrBetter")

    original_build = coop["Abil"].find('CAbilBuild[@id="SIAdvancedBuild"]')
    build = get("Abil", BUILD)
    for target, source, slot, index, original_slot, row, column, model, _ in BUILDINGS:
        original = original_build.find(f'InfoArray[@index="Build{original_slot}"][@Unit="{source}"]')
        info = ET.SubElement(build, "InfoArray", index=f"Build{slot}", Unit=target, Time=original.attrib["Time"])
        button = ET.SubElement(info, "Button", DefaultButtonFace=target)
        if target == COMPOUND:
            button.set("Requirements", LIMIT)
        cost = coop["Unit"].find(f'CUnit[@id="{source}"]/CostResource[@index="Minerals"]')
        get("Unit", target).find('CostResource[@index="Minerals"]').set("value", cost.attrib["value"])
        icon = clone("Button", source, target)
        icon.find("AlertIcon").set("value", icon.find("Icon").attrib["value"])
        if model:
            construction(get("Actor", target), target, model)
        for worker in ("SISCV", "IH_TutorialSCV") if get("Unit", "IH_TutorialSCV") is not None else ("SISCV",):
            tab = get("Unit", worker).find('CardLayouts[@CardId="TBl1"]')
            layout = tab.find(f'LayoutButtons[@index="{index}"]')
            if layout is None:
                layout = ET.SubElement(tab, "LayoutButtons")
            else:
                layout.attrib.clear()
                layout.set("index", str(index))
            layout.attrib.update(Face=target, Type="AbilCmd", AbilCmd=f"{BUILD},Build{slot}",
                                 Row=str(row), Column=str(column))

    rally = clone("Abil", "SIStukovPlaceHordeRally", RALLY)
    rally.find("Effect").set("value", RALLY + "Point")
    rally.find("CmdButtonArray").set("DefaultButtonFace", RALLY)
    clone("Button", "SIStukovPlaceHordeRally", RALLY)
    point = add("Effect", "CEffectCreatePersistent", RALLY + "Point")
    ET.SubElement(point, "WhichLocation", Value="TargetPoint")

    # Rebuilt compounds have a 60-second period. The original hatch handles the
    # 30-second autocast, free morph, and 90-second timed life.
    wave = clone("Behavior", "SICivilianStructureSpawnCivilian", WAVE)
    ET.SubElement(wave, "Period", value="60")
    ET.SubElement(wave, "PeriodicEffect", value=WAVE)
    persistent = clone("Effect", "SIBarracksTrainInfestedSpawnSet", WAVE)
    persistent.find("PeriodicEffectArray").set("value", SPAWN)
    clone("Effect", "SIBarracksTrainInfestedCivilianSpawnCU", SPAWN)
    # Signal the march one simulation tick after the civilian appears, so
    # the hatch can finish issuing its own orders first.
    civilian = add("Unit", "CUnit", "SIInfestedCivilian")
    ET.SubElement(civilian, "BehaviorArray", Link="IH_CompoundCivilianBirth")
    birth = add("Behavior", "CBehaviorBuff", "IH_CompoundCivilianBirth")
    ET.SubElement(birth, "InfoFlags", index="Hidden", value="1")
    ET.SubElement(birth, "Duration", value="0.0625")
    ET.SubElement(birth, "FinalEffect", value="IH_CompoundCivilianReady")
    add("Effect", "CEffectSet", "IH_CompoundCivilianReady")

    patch_research(coop, add, clone, card)
    for kind, catalog in catalogs.items():
        files[prefix + DATA_PATH + kind.lower() + "data.xml"] = xml_bytes(catalog)
    patch_locales(files, prefix)
    script_path = prefix + "mapscript.galaxy"
    script = files[script_path]
    block = (Path(__file__).with_name("compound.galaxy").read_text().rstrip() + "\n\n").replace("\n", "\r\n")
    script = replace_once(script, b"void InitMap () {\r\n", block.encode() + b"void InitMap () {\r\n")
    script = replace_once(script, b"    InitTriggers();\r\n", b"    InitTriggers();\r\n    IH_InitCompound();\r\n")
    player = "IH_PLAYER" if mission == 1 else "gv_pLAYER_01_USER"
    anchor = f'    TechTreeUnitAllow({player}, "SICocoonInfestedSCV", true);\r\n'
    script = replace_once(script, anchor.encode(), (anchor + "\r\n".join(permissions(mission)) + "\r\n").encode())
    files[script_path] = script


def patch_research(coop, add, clone, card):
    original = coop["Abil"].find('CAbilResearch[@id="SIInfestedCivilianStructureResearch"]')
    ability = add("Abil", "CAbilResearch", RESEARCH)
    for index, source_slot in enumerate((1, 2, 3, 10), 1):
        info = deepcopy(original.find(f'InfoArray[@index="Research{source_slot}"]'))
        info.set("index", f"Research{index}")
        source_upgrade = info.attrib["Upgrade"]
        upgrade = f"IH_CompoundTier{index}" if index < 4 else BROOD
        info.set("Upgrade", upgrade)
        button = info.find("Button")
        face = f"IH_CompoundTier{index}" if index < 4 else "IH_CompoundBroodling"
        clone("Button", button.attrib["DefaultButtonFace"], face)
        button.attrib.clear()
        requirement = face + "Researchable"
        button.attrib.update(DefaultButtonFace=face, Requirements=requirement)
        ability.append(info)
        ET.SubElement(card, "LayoutButtons", Face=face, Type="AbilCmd",
                      AbilCmd=f"{RESEARCH},Research{index}", Row="0", Column=str(index - 1))
        req = add("Requirement", "CRequirement", requirement)
        ET.SubElement(req, "NodeArray", index="Show", Link=face + "NotQueued")
        negation = add("RequirementNode", "CRequirementNot", face + "NotQueued")
        ET.SubElement(negation, "OperandArray", index="0", value=face + "Queued")
        count = add("RequirementNode", "CRequirementCountUpgrade", face + "Queued")
        ET.SubElement(count, "Count", Link=upgrade, State="QueuedOrBetter")
        if 1 < index < 4:
            previous = f"IH_CompoundTier{index - 1}Complete"
            ET.SubElement(req, "NodeArray", index="Use", Link=previous)
            count = add("RequirementNode", "CRequirementCountUpgrade", previous)
            ET.SubElement(count, "Count", Link=f"IH_CompoundTier{index - 1}", State="CompleteOnly")
        if index == 4:
            continue
        record = clone("Upgrade", source_upgrade, upgrade)
        for node in list(record):
            reference = node.get("Reference", "")
            if node.tag == "AffectedUnitArray":
                record.remove(node)
            elif node.tag == "EffectArray":
                if reference.startswith("Unit,SICivilianStructure,"):
                    node.set("Reference", reference.replace("SICivilianStructure", COMPOUND))
                elif reference.startswith("Effect,SIBarracksTrainInfestedCivilianSpawnCU,"):
                    node.set("Reference", f"Effect,{SPAWN},SpawnCount")
                elif not reference.startswith(f"Abil,{HATCH},"):
                    record.remove(node)
        ET.SubElement(record, "AffectedUnitArray", value=COMPOUND)


def patch_locales(files, prefix):
    rows = {
        f"Unit/Name/{COMPOUND}": ("감염된 거주지", "Infested Colonist Compound"),
        COMPOUND: ("감염된 거주지 건설", "Build Infested Colonist Compound",
                   "60초마다 감염된 거주민 고치를 생성합니다.", "Spawns Infested Civilian cocoons every 60 seconds.", "V"),
        "IH_InfestedBunker": ("감염된 벙커 건설", "Build Infested Bunker",
                             "감염된 보병이 주둔할 수 있는 방어 건물입니다.", "Defensive structure that can shelter infested infantry.", "U"),
        "IH_InfestedMissileTurret": ("감염된 미사일 포탑 건설", "Build Infested Missile Turret",
                                    "적 공중 유닛을 공격하는 방어 건물입니다.", "Defensive structure that attacks enemy air units.", "T"),
        RALLY: ("사이오닉 방출기 배치", "Deploy Psi Emitter",
                "거주지에서 나온 감염된 거주민을 지정 지점으로 공격 이동시킵니다.", "Orders the compound's Infested Civilians to attack-move to the target point.", "Y"),
        "IH_CompoundBroodling": ("공생충 부화", "Broodling Gestation",
                               "감염된 거주민이 죽으면 공생충이 생성됩니다.", "Infested Civilians spawn a Broodling on death.", "G"),
    }
    for level, size in enumerate((16, 32, 64), 1):
        rows[f"IH_CompoundTier{level}"] = (
            f"감염 진화 {level}단계", f"Infestation Evolution Level {level}",
            f"무리당 감염된 거주민이 {size}기로 늘어나고 거주지 최대 생명력이 500 증가합니다.",
            f"Increases each wave to {size} Infested Civilians and the compound's maximum life by 500.", str(level),
        )
    for locale in LANGUAGES:
        base = prefix + f"{locale}.sc2data/localizeddata/"
        labels = {}
        hotkeys = {}
        for rid, row in rows.items():
            def translated(ko, en):
                return f"{ko} /// {en}" if locale == "kokr" else en
            if len(row) == 2:
                labels[rid] = translated(*row)
            else:
                labels[f"Button/Name/{rid}"] = translated(*row[:2])
                labels[f"Button/Tooltip/{rid}"] = translated(*row[2:4])
                hotkeys[f"Button/Hotkey/{rid}"] = row[4]
        for name, updates in (("gamestrings", labels), ("gamehotkeys", hotkeys)):
            path = base + name + ".txt"
            entries = strings(files[path])
            entries.update(updates)
            files[path] = strings_bytes(entries)


def main(src, out, reference):
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    metadata = strings(files["metadata.txt"])
    if (metadata.get("version"), metadata.get("campaign")) != ("0.3.3", "HotS"):
        raise ValueError("입력은 군심 0.3.3 ZIP이어야 함")
    metadata["version"] = "0.3.4"
    files["metadata.txt"] = strings_bytes(metadata)
    coop = {kind: ET.parse(reference / COOP_DATA / f"{kind}Data.xml")
            for kind in ("Abil", "Actor", "Behavior", "Button", "Effect", "Unit", "Upgrade")}
    for mission in (1, 2, 3):
        patch_map(files, f"zlab{mission:02}.SC2Map/", mission, coop)
    with ZipFile(out, "w", ZIP_DEFLATED) as release:
        for name, data in files.items():
            release.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--reference", type=Path, default=REFERENCE)
    args = parser.parse_args()
    main(args.src, args.out, args.reference)
