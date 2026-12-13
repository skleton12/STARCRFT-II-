#!/usr/bin/env python3
"""감염된 심장 0.3.1의 감염 SCV 건설·생산 경로를 0.3.2로 갱신한다."""

import argparse
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_v0160 import replace_once, xml_bytes
from build_v0301 import BARRACKS, BUILD, CC, DATA_PATH, ENGINEERING, strings, strings_bytes

SCV = "SISCV"
COCOON = "SICocoonInfestedSCV"
TRAIN = "SICommandCenterTrain"
HATCH = "SIMorphtoInfestedSCV"
RALLY = "RallyCommand"
STRUCTURES = (
    (CC, "IH_BuildCommandCenter", 0, 0, 0),
    (BARRACKS, BARRACKS, 2, 1, 0),
    (ENGINEERING, ENGINEERING, 3, 1, 1),
)


def build_structures(mission):
    return STRUCTURES if mission == 3 else STRUCTURES[:1]


def patch_worker(data, mission):
    catalog = ET.fromstring(data)
    worker = catalog.find(f'./CUnit[@id="{SCV}"]')
    if worker is not None:
        catalog.remove(worker)
    worker = ET.SubElement(catalog, "CUnit", id=SCV)
    ET.SubElement(worker, "AbilArray", Link="SIAdvancedBuild", removed="1")
    ET.SubElement(worker, "AbilArray", Link=BUILD)

    # StarCoop SISCV 배열 위치를 유지하면서 탭 입구와 명령을 직접 연결한다.
    main = ET.SubElement(worker, "CardLayouts", index="0")
    ET.SubElement(main, "LayoutButtons", index="9", Face="TerranBuild",
                  Type="Submenu", SubmenuCardId="TBl1", Row="2", Column="0")
    ET.SubElement(main, "LayoutButtons", index="10", removed="1")
    ET.SubElement(main, "LayoutButtons", index="11", Face="Halt", Type="AbilCmd",
                  AbilCmd=f"{BUILD},Halt", Row="2", Column="4")
    basic = ET.SubElement(worker, "CardLayouts", index="1", CardId="TBl1")
    slots = {index: (slot, face, row, column) for slot, (_, face, index, row, column)
             in enumerate(build_structures(mission), 1)}
    for index in range(9):
        if index == 5:
            ET.SubElement(basic, "LayoutButtons", index="5", Face="Cancel",
                          Type="CancelSubmenu", Row="2", Column="4")
        elif index in slots:
            slot, face, row, column = slots[index]
            ET.SubElement(basic, "LayoutButtons", index=str(index), Face=face,
                          Type="AbilCmd", AbilCmd=f"{BUILD},Build{slot}",
                          Row=str(row), Column=str(column))
        else:
            ET.SubElement(basic, "LayoutButtons", index=str(index), removed="1")
    return xml_bytes(catalog)


def economy_permissions(mission):
    player = "IH_PLAYER" if mission == 1 else "gv_pLAYER_01_USER"
    targets = build_structures(mission)
    units = [SCV, COCOON, *(structure for structure, *_ in targets)]
    commands = [(TRAIN, 0), (HATCH, 0), (RALLY, 0), (RALLY, 1)]
    commands.extend((BUILD, index) for index in range(len(targets)))
    if mission == 1:
        units = [COCOON]
        commands = [(HATCH, 0), (RALLY, 0), (RALLY, 1)]
    return [
        *(f'    TechTreeUnitAllow({player}, "{unit}", true);' for unit in units),
        *(f'    TechTreeAbilityAllow({player}, AbilityCommand("{ability}", {index}), true);'
          for ability, index in commands),
    ]


def patch_script(data, mission):
    if mission == 1:
        anchor = b'    TechTreeAbilityAllow(IH_PLAYER, AbilityCommand("SICommandCenterTrain", 0), true);'
    elif mission == 2:
        anchor = b'    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("RaynorC4", 0), false);'
    else:
        anchor = b'    libSwaC_gf_EnableCampaignTechUnit(true, "SporeCrawler", gv_pLAYER_01_USER);'
    newline = b"\r\n" if b"\r\n" in data else b"\n"
    return replace_once(data, anchor + newline,
                        newline.join([anchor, *(line.encode() for line in economy_permissions(mission)), b""]))


def main(src, out):
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    metadata = strings(files["metadata.txt"])
    if (metadata.get("version"), metadata.get("campaign")) != ("0.3.1", "HotS"):
        raise ValueError("입력은 군심 0.3.1 ZIP이어야 함")
    metadata["version"] = "0.3.2"
    files["metadata.txt"] = strings_bytes(metadata)
    for mission in (1, 2, 3):
        prefix = f"zlab{mission:02}.SC2Map/"
        units = prefix + DATA_PATH + "unitdata.xml"
        script = prefix + "mapscript.galaxy"
        files[units] = patch_worker(files[units], mission)
        files[script] = patch_script(files[script], mission)
    with ZipFile(out, "w", ZIP_DEFLATED) as release:
        for name, data in files.items():
            release.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    main(args.src, args.out)
