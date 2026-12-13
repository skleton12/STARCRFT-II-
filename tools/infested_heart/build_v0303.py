#!/usr/bin/env python3
"""감염된 심장 0.3.2의 감염 건물 발판을 0.3.3으로 갱신한다."""

import argparse
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_v0160 import strings, strings_bytes, xml_bytes
from build_v0301 import BUILDINGS, DATA_PATH, REFERENCE, TECH_LAB

FOOTPRINT_FIELDS = ("Footprint", "PlacementFootprint")
COOP_FOOTPRINTS = {
    "Footprint2x2": "Footprint2x2CreepNormal",
    "Footprint2x2Contour": "Footprint2x2CreepNormalContour",
    "Footprint3x3": "Footprint3x3CreepNormal",
    "Footprint3x3Contour": "Footprint3x3CreepNormalContour",
    "Footprint5x5Contour": "Footprint5x5NormalCreepContour",
    "Footprint5x5DropOff": "Footprint5x5DropOffCreepNormal",
}
COOP_DATA = Path("mods/starcoop/starcoop.sc2mod/base.sc2data/GameData")


def patch_footprints(files, prefix, coop):
    unit_path = prefix + DATA_PATH + "unitdata.xml"
    footprint_path = prefix + DATA_PATH + "footprintdata.xml"
    units = ET.fromstring(files[unit_path])
    footprints = ET.fromstring(files.get(footprint_path, b"<Catalog/>"))
    clones = {}
    # The tech lab uses a separate add-on placement ability and compound footprint.
    for unit in units.findall("CUnit"):
        if unit.get("id") not in BUILDINGS or unit.get("id") == TECH_LAB:
            continue
        for field in FOOTPRINT_FIELDS:
            link = unit.find(field)
            source = COOP_FOOTPRINTS[link.attrib["value"]]
            clone_id = "IH_" + source
            if clone_id not in clones:
                original = coop.find(f'./CFootprint[@id="{source}"]')
                if original is None or footprints.find(f'./*[@id="{clone_id}"]') is not None:
                    raise ValueError(f"감염 발판 원본 누락 또는 중복 {source}")
                clone = deepcopy(original)
                clone.set("id", clone_id)
                clones[clone_id] = clone
                footprints.append(clone)
            link.set("value", clone_id)
    files[unit_path] = xml_bytes(units)
    files[footprint_path] = xml_bytes(footprints)


def main(src, out, reference):
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    metadata = strings(files["metadata.txt"])
    if (metadata.get("version"), metadata.get("campaign")) != ("0.3.2", "HotS"):
        raise ValueError("입력은 군심 0.3.2 ZIP이어야 함")
    metadata["version"] = "0.3.3"
    files["metadata.txt"] = strings_bytes(metadata)
    coop = ET.parse(reference / COOP_DATA / "FootprintData.xml")
    for mission in (1, 2, 3):
        patch_footprints(files, f"zlab{mission:02}.SC2Map/", coop)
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
