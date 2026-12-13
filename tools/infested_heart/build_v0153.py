#!/usr/bin/env python3
"""0.1.52 감염 SCV의 건설 명령을 스투코프식 기본 건설 카드로 옮긴다."""

import argparse
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from build_v0148 import once
from build_v0150 import DATA, LOCALES, MAP, localized, set_strings

# StarCoop SISCV: TerranBuild → TBl1, 사령부 (0, 0), 돌아가기 (2, 4).
# 산란못은 0.1.52의 (1, 2) 슬롯을 사용한다.
POOL = '<LayoutButtons Face="SpawningPool" Type="AbilCmd" AbilCmd="ZergBuild,Build4" Row="1" Column="2"/>'
STRINGS = {
    "Objective/Name/ZLab01Objective01": (
        "건설 메뉴에서 감염된 사령부를 건설하십시오",
        "Open Basic Structures and build an Infested Command Center",
    ),
    "IH/ObjectiveDetails": (
        "감염된 건설로봇을 선택하고 건설 → 감염된 사령부를 선택하십시오. 완공 후 그곳에서 감염된 건설로봇을 생산하십시오.",
        "Select the Infested SCV, then choose Basic Structures and Infested Command Center. Once it is built, train an Infested SCV there.",
    ),
    "Param/Value/5D30EC5F": (
        "건설 → 감염된 사령부를 선택해 이곳에 배치",
        "Choose Basic Structures, then Infested Command Center, and place it here",
    ),
    "Param/Value/FD5AC7C2": (
        "기본 건설 메뉴에서 산란못을 선택해 이곳에 배치",
        "Choose Spawning Pool from the basic build menu and place it here",
    ),
}


def patch_tutorial(script):
    event = ('    TriggerAddEventButtonPressed(gt_SpawningPoolBasicMutationClicked, '
             'gv_pLAYER_01_USER, "ZergBuild");')
    return once(script, event, event + "\r\n" + event.replace('"ZergBuild"', '"TerranBuild"'))


def patch_units(data):
    tutorial = re.search(r'    <CUnit id="IH_TutorialSCV">.*?</CUnit>', data, re.S)[0]
    command_center = ('<LayoutButtons Face="IH_BuildCommandCenter" Type="AbilCmd" '
                      'AbilCmd="IH_BuildCommandCenter,Build1" Row="2" Column="0" />')
    submenu = ('<LayoutButtons Face="TerranBuild" Type="Submenu" SubmenuCardId="TBl1" '
               'Row="2" Column="0"/>')
    updated = once(tutorial, command_center, submenu)
    updated = once(updated, f"            {POOL}\n        </CardLayouts>", f"""        </CardLayouts>
        <CardLayouts CardId="TBl1">
            {command_center.replace('Row="2"', 'Row="0"')}
            {POOL}
            <LayoutButtons Face="Cancel" Type="CancelSubmenu" Row="2" Column="4"/>
        </CardLayouts>""")
    data = once(data, tutorial, updated)

    # 생산된 SISCV의 기본 카드와 원래 건물 목록은 StarCoop에서 상속한다.
    # TBl1의 원본 버튼 0~8 다음에 산란못을 추가한다.
    return once(data, f"""        <CardLayouts index="0">
            {POOL}
        </CardLayouts>""", f"""        <CardLayouts index="1" CardId="TBl1">
            {POOL.replace('<LayoutButtons ', '<LayoutButtons index="9" ')}
        </CardLayouts>""")


def main(src, out):
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    if b"version=0.1.52" not in files["metadata.txt"].splitlines():
        raise ValueError("입력 ZIP 버전은 0.1.52이어야 함")
    files["metadata.txt"] = files["metadata.txt"].replace(b"version=0.1.52", b"version=0.1.53", 1)
    units = DATA + "unitdata.xml"
    files[units] = patch_units(files[units].decode()).encode()
    script = MAP + "mapscript.galaxy"
    files[script] = patch_tutorial(files[script].decode()).encode()
    for lang in ("kokr", *LOCALES):
        path = localized(lang, "gamestrings")
        files[path] = set_strings(files[path], {
            key: f"{ko} /// {en}" if lang == "kokr" else en for key, (ko, en) in STRINGS.items()
        })
    with ZipFile(out, "w", ZIP_DEFLATED) as release:
        for name, data in files.items():
            release.writestr(name, data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    main(args.src, args.out)
