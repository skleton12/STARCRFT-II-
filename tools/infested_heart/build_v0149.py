#!/usr/bin/env python3
"""실험실 쥐 튜토리얼에서 감염된 사령부를 부화장으로 인식시킨다.

사용: python3 tools/infested_heart/build_v0149.py <0.1.48 zip> <출력 zip>
"""
import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from build_v0148 import MAP

HELPERS = """bool IH_IsHatcheryType(string t) {
    return t == "Hatchery" || t == "IH_InfestedCC";
}

bool IH_IsHatcherySelected(int player) {
    return libNtve_gf_UnitTypeIsSelected("Hatchery", player)
        || libNtve_gf_UnitTypeIsSelected("IH_InfestedCC", player);
}

unitgroup IH_FilterHatcheries(int player, unitgroup units, unitfilter filter) {
    unitgroup hatcheries = UnitGroupFilter("Hatchery", player, units, filter, 0);
    UnitGroupAddUnitGroup(hatcheries, UnitGroupFilter("IH_InfestedCC", player, units, filter, 0));
    return hatcheries;
}

"""
INFO_FUNCTION = "void gf_CreateInfoText (unit lp_cHOSEN_UNIT) {"
FILTER = (
    'gv_pLAYER_01_USER, UnitGroupSelected(gv_pLAYER_01_USER), '
    'UnitFilter(0, 0, (1 << c_targetFilterMissile), '
    '(1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32)))'
)


def patch_hatchery_tutorial(script):
    replacements = (
        ('UnitGetType(EventUnit()) == "Hatchery"', "IH_IsHatcheryType(UnitGetType(EventUnit()))", 3),
        ('autoD12EAE3B_val == "Hatchery"', "IH_IsHatcheryType(autoD12EAE3B_val)", 1),
        ('libNtve_gf_UnitTypeIsSelected("Hatchery", gv_pLAYER_01_USER)',
         "IH_IsHatcherySelected(gv_pLAYER_01_USER)", 3),
        (f'UnitGroupFilter("Hatchery", {FILTER}, 0)', f"IH_FilterHatcheries({FILTER})", 2),
        ("UnitIsSelected(gv_firstHatchery, gv_pLAYER_01_USER)",
         "IH_IsHatcherySelected(gv_pLAYER_01_USER)", 1),
        (INFO_FUNCTION, HELPERS.replace("\n", "\r\n") + INFO_FUNCTION, 1),
    )
    for before, after, count in replacements:
        if script.count(before) != count:
            raise ValueError(f"Galaxy 치환 대상 {count}곳 필요: {before}")
        script = script.replace(before, after)
    return script


def main(src, out):
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        metadata = archive.read("metadata.txt")
        if b"version=0.1.48" not in metadata.splitlines():
            raise ValueError("입력 ZIP 버전은 0.1.48이어야 함")
        script_path = MAP + "mapscript.galaxy"
        script = patch_hatchery_tutorial(archive.read(script_path).decode("utf-8"))
        updates = {
            "metadata.txt": metadata.replace(b"version=0.1.48", b"version=0.1.49", 1),
            script_path: script.encode("utf-8"),
        }
        with ZipFile(out, "w", ZIP_DEFLATED) as release:
            for name in archive.namelist():
                release.writestr(name, updates[name] if name in updates else archive.read(name))
    print("0.1.49 완료")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    main(args.src, args.out)
