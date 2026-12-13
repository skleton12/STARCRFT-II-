#!/usr/bin/env python3
"""감염된 심장 0.3.5의 건설 비용과 명령 카드를 0.3.6으로 갱신한다."""

import argparse
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_v0160 import replace_once, strings, strings_bytes, xml_bytes
from build_v0301 import ADDON, BARRACKS, BUILD, CC, DATA_PATH, ENGINEERING, TECH_LAB
from build_v0304 import COMPOUND, LANGUAGES, LIMIT

# 순서는 기존 Build1~6 명령 번호를 유지한다. 시간은 카탈로그의 게임 초.
# 유닛, 버튼, 광물, 가스, 시간, 원본 건설 모델, 행, 열, 키
STRUCTURES = (
    (CC, BUILD, 400, 0, 100, "CommandCenter", 0, 0, "Q"),
    (BARRACKS, BARRACKS, 150, 0, 46, "Barracks", 0, 1, "W"),
    (ENGINEERING, ENGINEERING, 125, 0, 25, "EngineeringBay", 0, 2, "E"),
    ("IH_InfestedBunker", "IH_InfestedBunker", 100, 0, 29, "Bunker", 1, 0, "A"),
    ("IH_InfestedMissileTurret", "IH_InfestedMissileTurret", 100, 0, 18, "MissileTurret", 1, 1, "S"),
    (COMPOUND, COMPOUND, 200, 0, 60, "Armory", 1, 2, "D"),
    ("IH_InfestedFactory", "IH_InfestedFactory", 150, 100, 43, "Factory", 0, 0, "Q"),
    ("IH_InfestedStarport", "IH_InfestedStarport", 150, 100, 36, "Starport", 0, 1, "W"),
    ("IH_InfestedArmory", "IH_InfestedArmory", 150, 50, 46, "Armory", 0, 2, "E"),
    ("IH_InfestedSupply", "IH_InfestedSupply", 100, 0, 21, "SupplyDepot", 1, 0, "A"),
)
TABS = (("TBl1", "TerranBuild"), ("TBl2", "TerranBuildAdvanced"))
TAB_KEYS = {"TerranBuild": "B", "TerranBuildAdvanced": "V", "Cancel": "Escape"}
START_MINERALS = 450
ADDON_TIME = 18


def build_permissions(mission):
    player = "IH_PLAYER" if mission == 1 else "gv_pLAYER_01_USER"
    for index, (target, *_rest) in enumerate(STRUCTURES):
        yield f'    TechTreeUnitAllow({player}, "{target}", true);'
        yield f'    TechTreeAbilityAllow({player}, AbilityCommand("{BUILD}", {index}), true);'


def patch_script(data, mission):
    script = data.decode("utf-8")
    permissions = list(build_permissions(mission))
    anchor = permissions[1] + "\r\n"
    extra = [line for line in permissions if line + "\r\n" not in script]
    script = replace_once(script, anchor, anchor + "".join(line + "\r\n" for line in extra))
    if mission == 1:
        script = replace_once(script, "c_playerPropMinerals, c_playerPropOperSetTo, 300);",
                              f"c_playerPropMinerals, c_playerPropOperSetTo, {START_MINERALS});")
    return script.encode("utf-8")


def tab_buttons(tab_index):
    first, last = ((1, 6), (7, 10))[tab_index]
    for slot in range(first, last + 1):
        _, face, _, _, _, _, row, column, _ = STRUCTURES[slot - 1]
        yield dict(Face=face, Type="AbilCmd", AbilCmd=f"{BUILD},Build{slot}",
                   Row=str(row), Column=str(column))
    yield dict(Face="Cancel", Type="CancelSubmenu", Row="2", Column="4")


def patch_worker(worker):
    layered = worker.get("id") == "SISCV"
    main = worker.find("CardLayouts")
    for index, (card_id, face) in enumerate(TABS):
        tab = worker.find(f'CardLayouts[@CardId="{card_id}"]')
        if tab is None:
            tab = ET.SubElement(worker, "CardLayouts", CardId=card_id)
        if layered:
            tab.set("index", str(index + 1))
        tab[:] = []
        buttons = list(tab_buttons(index))
        for offset, attributes in enumerate(buttons):
            if layered:
                attributes["index"] = str(offset)
            ET.SubElement(tab, "LayoutButtons", attributes)
        if layered and index == 0:
            # Mask the two remaining inherited StarCoop basic entries.
            for offset in range(len(buttons), 9):
                ET.SubElement(tab, "LayoutButtons", index=str(offset), removed="1")
        if index == 1:
            if layered:
                entry = main.find('LayoutButtons[@index="10"]')
                entry.attrib.clear()
                entry.set("index", "10")
            else:
                entry = ET.SubElement(main, "LayoutButtons")
            entry.attrib.update(Face=face, Type="Submenu", SubmenuCardId=card_id, Row="2", Column="1")
    seen = False
    for link in worker.findall(f'AbilArray[@Link="{BUILD}"]'):
        if seen:
            worker.remove(link)
        seen = True


def patch_map(files, prefix, mission):
    catalogs = {
        kind: ET.fromstring(files[prefix + DATA_PATH + kind + "data.xml"])
        for kind in ("abil", "actor", "button", "unit")
    }

    def get(kind, rid):
        return catalogs[kind].find(f'*[@id="{rid}"]')

    ability = get("abil", BUILD)
    for entry in ability.findall("InfoArray"):
        ability.remove(entry)
    for slot, (target, face, minerals, gas, duration, model, *_layout) in enumerate(STRUCTURES, 1):
        unit = get("unit", target)
        for node in unit.findall("CostResource"):
            unit.remove(node)
        for resource, value in (("Minerals", minerals), ("Vespene", gas)):
            ET.SubElement(unit, "CostResource", index=resource, value=str(value))
        entry = ET.SubElement(ability, "InfoArray", index=f"Build{slot}", Unit=target, Time=str(duration))
        button = ET.SubElement(entry, "Button", DefaultButtonFace=face)
        if target == COMPOUND:
            button.set("Requirements", LIMIT)
        if get("button", face) is None:
            button = ET.SubElement(catalogs["button"], "CButton", id=face)
            icon = model.lower()
            ET.SubElement(button, "Icon", value=f"Assets\\Textures\\btn-building-terran-{icon}.dds")
        actor = get("actor", target)
        if actor.find("BuildModel") is None:
            ET.SubElement(actor, "BuildModel", value=model + "Build")
            ET.SubElement(actor, "PlacementModel", value=model + "Placement")
            ET.SubElement(actor, "On", Terms=f"UnitConstruction.{target}.Start", Send=f"Create {target}Build")
            build_actor = ET.SubElement(catalogs["actor"], "CActorModel",
                                        id=target + "Build", parent="TerranBuildingBuild")
            ET.SubElement(build_actor, "Model", value=model + "Build")

    addon = get("abil", ADDON)
    if addon is not None:
        addon.find(f'InfoArray[@Unit="{TECH_LAB}"]').set("Time", str(ADDON_TIME))
    for worker_id in ("SISCV", "IH_TutorialSCV"):
        patch_worker(get("unit", worker_id))
    for kind, catalog in catalogs.items():
        files[prefix + DATA_PATH + kind + "data.xml"] = xml_bytes(catalog)
    patch_locales(files, prefix)
    path = prefix + "mapscript.galaxy"
    files[path] = patch_script(files[path], mission)


def patch_locales(files, prefix):
    for locale in LANGUAGES:
        base = prefix + f"{locale}.sc2data/localizeddata/"
        labels = strings(files[base + "gamestrings.txt"])
        hotkeys = strings(files[base + "gamehotkeys.txt"])
        for target, face, *_spec, key in STRUCTURES:
            name = labels[f"Unit/Name/{target}"]
            label = f"Build {name}"
            if locale == "kokr":
                korean, english = name.split(" /// ")
                label = f"{korean} 건설 /// Build {english}"
            labels.setdefault(f"Button/Name/{face}", label)
            labels.setdefault(f"Button/Tooltip/{face}", label)
            hotkeys[f"Button/Hotkey/{face}"] = key
        hotkeys.update({f"Button/Hotkey/{face}": key for face, key in TAB_KEYS.items()})
        files[base + "gamestrings.txt"] = strings_bytes(labels)
        files[base + "gamehotkeys.txt"] = strings_bytes(hotkeys)


def main(src, out):
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    metadata = strings(files["metadata.txt"])
    if (metadata.get("version"), metadata.get("campaign")) != ("0.3.5", "HotS"):
        raise ValueError("입력은 군심 0.3.5 ZIP이어야 함")
    metadata["version"] = "0.3.6"
    files["metadata.txt"] = strings_bytes(metadata)
    for mission in (1, 2, 3):
        patch_map(files, f"zlab{mission:02}.SC2Map/", mission)
    with ZipFile(out, "w", ZIP_DEFLATED) as release:
        for name, data in files.items():
            release.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    main(args.src, args.out)
