#!/usr/bin/env python3
"""감염된 심장 0.3.6의 감염 건물 참조를 StarCoop 유닛으로 전환한다."""

import argparse
from copy import deepcopy
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_v0160 import catalog_index, replace_once, strings, strings_bytes, xml_bytes
from build_v0301 import ADDON, BARRACKS, BAY_RESEARCH, CC, DATA_PATH, ENGINEERING, LAB_RESEARCH, RANGED_WEAPONS, RESEARCH, TECH_LAB
from build_v0304 import COMPOUND, LANGUAGES


UNITS = {
    CC: "SICommandCenter",
    BARRACKS: "SIBarracks",
    ENGINEERING: "SIEngineeringBay",
    TECH_LAB: "SIBarracksTechLab",
    "IH_InfestedBunker": "SIInfestedBunker",
    "IH_InfestedMissileTurret": "SIMissileTurret",
    COMPOUND: "SICivilianStructure",
    "IH_InfestedFactory": "SIFactory",
    "IH_InfestedStarport": "SIStarport",
    "IH_InfestedArmory": "SIArmory",
    "IH_InfestedSupply": "SISupplyDepot",
}
RESULTS = dict(zip(
    ("CommandCenter", "Barracks", "Factory", "Starport", "Bunker", "SupplyDepot",
     "EngineeringBay", "Armory", "MissileTurret"),
    (UNITS[rid] for rid in (CC, BARRACKS, "IH_InfestedFactory", "IH_InfestedStarport",
                           "IH_InfestedBunker", "IH_InfestedSupply", ENGINEERING,
                           "IH_InfestedArmory", "IH_InfestedMissileTurret")),
))
RECORD_IDS = {
    **UNITS,
    **{old + "Build": new + "Build" for old, new in UNITS.items()},
    "IH_InfestedBarracksTrain": "IH_BarracksTrain",
    "IH_InfestedFactoryTrain": "IH_FactoryTrain",
}
PORTRAIT = "InfestorPortrait"
PORTRAIT_ACTOR = "IH_DefiledOnePortrait"
COOP_DATA = "mods/starcoop/starcoop.sc2mod/base.sc2data/GameData"
FLIGHT = re.compile(r"LiftOff|Land|TechLabMorph", re.I)
LOCK = re.compile(r"^(?:Level|.*(?:StukovLevel|Prestige|Mastery))", re.I)
TEXT_MEMBERS = {"mapscript.galaxy", "objects", "triggers", "regions", "customai"}


def replace_ids(data, ids):
    pattern = rb"(?<!\w)(?:" + b"|".join(key.encode() for key in ids) + rb")(?!\w)"
    return re.sub(pattern, lambda match: ids[match[0].decode()].encode(), data)


def text_member(name):
    return name.rsplit("/", 1)[-1] in TEXT_MEMBERS or name.endswith((".xml", ".txt", ".galaxy", ".sc2layout"))


def catalogs_for(files, prefix):
    return {name[len(prefix + DATA_PATH):-len("data.xml")]: ET.fromstring(data)
            for name, data in files.items()
            if name.startswith(prefix + DATA_PATH) and name.endswith("data.xml")}


def add_early_research(catalogs, template):
    for kind, source in template.items():
        target = catalogs.setdefault(kind, ET.Element("Catalog"))
        records = catalog_index(target)
        for node in source:
            rid = node.get("id", "")
            if rid == TECH_LAB or rid == TECH_LAB + "Build" or rid in {
                ADDON, LAB_RESEARCH, BAY_RESEARCH, "SIMarineTrooperRange",
                "IH_BuildingArmor", "IH_BuildingLife", "IH_ApplyPlague",
            } or rid.startswith(("IH_Research_", "IH_Learn_", "IH_Plagued_")):
                if rid not in records:
                    target.append(deepcopy(node))
    units = catalog_index(catalogs["unit"])
    source_units = catalog_index(template["unit"])
    for rid, ability in ((BARRACKS, ADDON), (ENGINEERING, BAY_RESEARCH)):
        unit = units[rid]
        donor = source_units[rid]
        for field in ("AddOnOffsetX", "AddOnOffsetY") if rid == BARRACKS else ():
            unit.append(deepcopy(donor.find(field)))
        unit.append(deepcopy(donor.find(f'AbilArray[@Link="{ability}"]')))
        for button in donor.findall("CardLayouts/LayoutButtons"):
            if button.get("AbilCmd", "").startswith(ability + ","):
                unit.find("CardLayouts").append(deepcopy(button))
    source_weapons = catalog_index(template["weapon"])
    weapons = catalog_index(catalogs["weapon"])
    for rid in RANGED_WEAPONS:
        if rid not in weapons:
            catalogs["weapon"].append(deepcopy(source_weapons[rid]))
        else:
            effect = weapons[rid].find("Effect")
            effect.set("value", source_weapons[rid].find("Effect").get("value"))


def inherited_arrays(unit_id, coop):
    source = coop[unit_id]
    if unit_id != UNITS[TECH_LAB]:
        return {path: source.findall(path) for path in (
            "AbilArray", "BehaviorArray", "CardLayouts/LayoutButtons")}
    base = coop["SITechLab"]
    abilities = base.findall("AbilArray")
    for node in source.findall("AbilArray"):
        if node.get("index") is None:
            abilities.append(node)
        else:
            abilities[int(node.get("index"))] = node
    return {
        "AbilArray": abilities,
        "BehaviorArray": base.findall("BehaviorArray"),
        "CardLayouts/LayoutButtons": (base.findall("CardLayouts/LayoutButtons")
                                      + source.findall("CardLayouts/LayoutButtons")),
    }


def overlay_unit(unit, source):
    # Explicit indexes mask the inherited commands, including the level and mastery buttons.
    # Leave the flight entries at their StarCoop indexes.
    for tag, destination, original in (
        ("AbilArray", unit, source["AbilArray"]),
        ("BehaviorArray", unit, source["BehaviorArray"]),
        ("LayoutButtons", unit.find("CardLayouts"), source["CardLayouts/LayoutButtons"]),
    ):
        if destination is None:
            continue
        replacements = destination.findall(tag)
        for node in replacements:
            destination.remove(node)
        slots = iter(index for index, node in enumerate(original)
                     if not FLIGHT.search(node.get("AbilCmd", node.get("Link", ""))))
        fallback = len(original)
        for node in replacements:
            index = next(slots, None)
            if index is None:
                index = fallback
                fallback += 1
            node.set("index", str(index))
            destination.append(node)
        for index in slots:
            ET.SubElement(destination, tag, index=str(index), removed="1")
    if (card := unit.find("CardLayouts")) is not None:
        card.set("index", "0")


def patch_map(files, prefix, mission, template, coop):
    catalogs = catalogs_for(files, prefix)
    originals = {kind: xml_bytes(root) for kind, root in catalogs.items()}
    if mission < 3:
        add_early_research(catalogs, template)
    units = catalog_index(catalogs["unit"])
    actors = catalog_index(catalogs["actor"])
    for old, new in UNITS.items():
        unit = units[old]
        overlay_unit(unit, inherited_arrays(new, coop))
        aliases = coop[new].findall("TechAliasArray")
        for node in unit.findall("TechAliasArray"):
            match = next((i for i, alias in enumerate(aliases) if alias.get("value") == node.get("value")), None)
            if match is None:
                match = len(aliases)
                aliases.append(node)
            node.set("index", str(match))
        # Keep StarCoop's actor parent, including the movable building events.
        actors[old].attrib.pop("parent", None)
    portrait = actors["IH_DefiledOne"]
    portrait.find("PortraitModel").set("value", PORTRAIT)
    ET.SubElement(portrait, "PortraitActor", value=PORTRAIT_ACTOR)
    portrait_actor = ET.SubElement(catalogs["actor"], "CActorPortrait", id=PORTRAIT_ACTOR)
    ET.SubElement(portrait_actor, "Model", value=PORTRAIT)

    for kind, root in catalogs.items():
        payload = xml_bytes(root)
        if payload != originals.get(kind):
            files[prefix + DATA_PATH + kind + "data.xml"] = payload
    for locale in LANGUAGES:
        locale_path = f"{locale}.sc2data/localizeddata/"
        for name in ("gamestrings.txt", "gamehotkeys.txt"):
            path = prefix + locale_path + name
            entries = strings(files[path])
            if mission < 3:
                donor = strings(files["zlab03.SC2Map/" + locale_path + name])
                entries.update({k: v for k, v in donor.items()
                                if k.rsplit("/", 1)[-1] == TECH_LAB or "/IH_Research_" in k})
            files[path] = strings_bytes(entries)

    script_path = prefix + "mapscript.galaxy"
    player = "IH_PLAYER" if mission == 1 else "gv_pLAYER_01_USER"
    anchor = f'    TechTreeUnitAllow({player}, "{CC}", true);\r\n'
    permissions = [
        f'    TechTreeUnitAllow({player}, "{TECH_LAB}", true);',
        *(f'    TechTreeAbilityAllow({player}, AbilityCommand("{ability}", {index}), true);'
          for ability, count in ((ADDON, 1), (LAB_RESEARCH, 3), (BAY_RESEARCH, 2))
          for index in range(count)),
        *(f'    TechTreeUpgradeAllow({player}, "{upgrade}", true);' for upgrade in RESEARCH),
    ]
    script = files[script_path].decode("utf-8")
    files[script_path] = replace_once(
        script, anchor, anchor + "".join(line + "\r\n" for line in permissions if line + "\r\n" not in script)
    ).encode("utf-8")

    for name, data in files.items():
        if name.startswith(prefix) and text_member(name):
            files[name] = replace_ids(data, RECORD_IDS)


def main(src, out, reference):
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    metadata = strings(files["metadata.txt"])
    if (metadata.get("version"), metadata.get("campaign")) != ("0.3.6", "HotS"):
        raise ValueError("입력은 군심 0.3.6 ZIP이어야 함")
    coop = catalog_index(ET.parse(reference / COOP_DATA / "UnitData.xml").getroot())
    template = catalogs_for(files, "zlab03.SC2Map/")
    for mission in (1, 2, 3):
        patch_map(files, f"zlab{mission:02}.SC2Map/", mission, template, coop)
    metadata["version"] = "0.3.7"
    files["metadata.txt"] = strings_bytes(metadata)
    with ZipFile(out, "w", ZIP_DEFLATED) as release:
        for name, data in files.items():
            release.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--reference", required=True, type=Path)
    args = parser.parse_args()
    main(args.src, args.out, args.reference)
