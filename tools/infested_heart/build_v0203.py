#!/usr/bin/env python3
"""Add air targeting and spore-spawned marine timed life to Infested Heart 0.2.2."""

import argparse
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

from build_v0160 import DATA_PATH, LOCALES, MAP, MAP2, catalog_index, localized
from build_v0160 import strings, strings_bytes, xml_bytes
from build_v0202 import BOLT, TEXT as OLD_TEXT

TARGET_FILTERS = "Visible;Missile,Stasis,Dead,Hidden,Invulnerable"
IMPACT_ATTACH = "AMFilterTarget AMRandomUniform"
TIMED_LIFE = "IH_SporeMarineTimedLife"
DURATION = "90"  # Trial value in game seconds.
SPAWN_SUFFIXES = ("Marine", "Terran", "Protoss", "Zerg")
TEXT = {
    **OLD_TEXT,
    f"Weapon/Tip/{BOLT}": (
        "지상·공중 대상에게 포자 탄을 발사합니다. 생체 유닛에 추가 피해를 줍니다.",
        "Fires a spore bolt at ground and air targets. Deals bonus damage to biological units.",
    ),
    f"Button/Tooltip/{BOLT}": (
        "지상·공중 대상을 포자 탄으로 공격하거나 지정한 지점으로 공격 이동합니다. "
        "포자 탄으로 처치한 적은 감염 포자와 같은 규칙으로 감염됩니다.",
        "Attack a ground or air target with Spore Bolt or attack-move to a point. "
        "Enemies killed by Spore Bolt can spawn units under the same rules as Infection Spores.",
    ),
}


def patch_map(files, prefix):
    catalogs = {kind: ET.fromstring(files[f"{prefix}{DATA_PATH}{kind}data.xml"])
                for kind in ("weapon", "validator", "effect", "actor", "behavior")}
    records = {kind: catalog_index(tree) for kind, tree in catalogs.items()}
    records["weapon"][BOLT].find("TargetFilters").set("value", TARGET_FILTERS)
    validator = records["validator"][BOLT + "GroundTarget"]
    validator.set("id", BOLT + "Target")
    validator.find("Filters").set("value", TARGET_FILTERS)

    effects = records["effect"]
    launch = effects[BOLT + "Launch"]
    launch.find("ValidatorArray").set("value", BOLT + "Target")
    ET.SubElement(launch, "ImpactLocation", Value="TargetUnit")
    # Use the target actor's attachment points, including on flying units.
    action = records["actor"][BOLT + "Attack"]
    ET.SubElement(action, "ImpactAttachQuery", Methods=IMPACT_ATTACH)

    for suffix in SPAWN_SUFFIXES:
        spawn = effects["IH_SporeSpawn" + suffix]
        spawn.remove(spawn.find("Origin"))
        # Use the victim's map point and normal ground placement, allowing the
        # search to cross cliff levels when the point itself is unpathable.
        ET.SubElement(spawn, "WhichLocation", Effect="IH_ApplySporeMark", Value="TargetPoint")
        ET.SubElement(spawn, "CreateFlags", index="Placement", value="1")
        ET.SubElement(spawn, "CreateFlags", index="PlacementIgnoreCliffTest", value="1")

    # SpawnEffect applies this only to the newly created marine. Train abilities
    # continue using the same unit catalog entry without a timed-life behavior.
    effects["IH_SporeSpawnMarineLife"].find("Behavior").set("value", TIMED_LIFE)
    life = ET.SubElement(catalogs["behavior"], "CBehaviorBuff", id=TIMED_LIFE,
                         parent="InfestedTerranTimedLife")
    ET.SubElement(life, "Duration", value=DURATION)
    ET.SubElement(life, "DurationRandomMax", value="0")

    for kind, tree in catalogs.items():
        files[f"{prefix}{DATA_PATH}{kind}data.xml"] = xml_bytes(tree)
    for lang in ("kokr", *LOCALES):
        path = prefix + localized(lang, "gamestrings").removeprefix(MAP)
        entries = strings(files[path])
        entries.update({key: f"{ko} /// {en}" if lang == "kokr" else en
                        for key, (ko, en) in TEXT.items()})
        files[path] = strings_bytes(entries)


def main(src, out):
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        entries = {entry.filename: entry for entry in archive.infolist()}
        files = {name: archive.read(entry) for name, entry in entries.items()}
    metadata = strings(files["metadata.txt"])
    if (metadata.get("version"), metadata.get("campaign")) != ("0.2.2", "HotS"):
        raise ValueError("입력은 군심 0.2.2 ZIP이어야 함")
    for prefix in (MAP, MAP2):
        patch_map(files, prefix)
    metadata["version"] = "0.2.3"
    files["metadata.txt"] = strings_bytes(metadata)
    with ZipFile(out, "w", ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(entries[name], data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    main(args.src, args.out)
