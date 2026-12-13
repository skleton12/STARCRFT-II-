#!/usr/bin/env python3
"""0.1.44 → 0.1.45. StarCoop 메뉴바 복구. 기본값은 Galaxy 방식."""

import argparse
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from build_v0144 import MAP

RESTORE_UI = "void IH_RestoreGameplayUI() {"
SHOW_UI = "    libNtve_gf_HideGameUI(true, players);\r\n"
MENU_STATE = """    if (ih_menuContainer == c_invalidDialogControlId) {
        DialogControlHookupStandard(c_triggerControlTypePanel, "UIContainer/FullscreenUpperContainer");
        ih_menuContainer = DialogControlLastCreated();
    }
    if (ih_menuContainer != c_invalidDialogControlId) {
        DialogControlSetAnimationState(ih_menuContainer, players, "MutatorSelectionState", "Inactive");
    }
""".replace("\n", "\r\n")

LAYOUT_DIR = MAP + "base.sc2data/ui/layout/"
LAYOUT_NAME = "IH_CampaignMenu.SC2Layout"
LAYOUT_INDEX = f"""<?xml version="1.0" encoding="utf-8"?>
<Desc>
    <Include path="UI/Layout/{LAYOUT_NAME}"/>
</Desc>
""".encode()
LAYOUT = b"""<?xml version="1.0" encoding="utf-8"?>
<Desc>
    <Frame type="Frame" name="GameUI/UIContainer/FullscreenUpperContainer" file="GameUI">
        <StateGroup name="MutatorSelectionState">
            <DefaultState val="Inactive"/>
        </StateGroup>
    </Frame>
</Desc>
"""


def patch_script(data):
    script = data.decode("utf-8")
    start = script.index(RESTORE_UI)
    end = script.index("\r\n}", start) + 2
    helper = script[start:end]
    if script.count(RESTORE_UI) != 1 or helper.count(SHOW_UI) != 1:
        raise ValueError("0.1.44 UI 복구 함수가 예상 구조와 다릅니다.")
    helper = helper.replace(SHOW_UI, SHOW_UI + MENU_STATE)
    return (script[:start] + "int ih_menuContainer = c_invalidDialogControlId;\r\n\r\n"
            + helper + script[end:]).encode("utf-8")


def build(source, output, variant):
    if source.resolve() == output.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같을 수 없습니다.")
    with ZipFile(source) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    metadata, count = re.subn(rb"(?m)^version=0\.1\.44(?=\r?$)", b"version=0.1.45", files["metadata.txt"])
    if count != 1:
        raise ValueError("0.1.44 ZIP이 필요합니다.")
    files["metadata.txt"] = metadata
    if variant == "layout":
        if any(name.lower().startswith(LAYOUT_DIR.lower()) for name in files):
            raise ValueError("입력 맵에 이미 UI 레이아웃이 있습니다.")
        files[LAYOUT_DIR + "DescIndex.SC2Layout"] = LAYOUT_INDEX
        files[LAYOUT_DIR + LAYOUT_NAME] = LAYOUT
    else:
        name = MAP + "mapscript.galaxy"
        files[name] = patch_script(files[name])
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--variant", choices=("galaxy", "layout"), default="galaxy")
    args = parser.parse_args()
    build(args.source, args.output, args.variant)
