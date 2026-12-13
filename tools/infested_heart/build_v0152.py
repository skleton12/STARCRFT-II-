#!/usr/bin/env python3
"""0.1.51의 사령부 건설 외형, SCV 부화 비용과 산란못 건설을 수정한다."""

import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from build_v0148 import once
from build_v0150 import DATA, MAP, append_records

HATCH_ABILITY = "SIMorphtoInfestedSCV"
POOL_COMMAND = 'AbilityCommand("ZergBuild", 3)'


def patch_tutorial(script):
    condition = ('    if (!runActions || gv_firstHatchery != null || structure == null\r\n'
                 '        || UnitGetOwner(structure) != gv_pLAYER_01_USER || UnitGetType(structure) != "IH_InfestedCC") {\r\n'
                 '        return true;\r\n'
                 '    }\r\n'
                 '    IH_FirstHatcheryReady(structure);')
    updated = condition.replace("gv_firstHatchery != null || ", "").replace(
        "    IH_FirstHatcheryReady(structure);",
        '    UnitBehaviorAdd(structure, "InfestedVisual", structure, 1);\r\n'
        '    if (gv_firstHatchery == null) {\r\n'
        '        IH_FirstHatcheryReady(structure);\r\n'
        '    }')
    script = once(script, condition, updated)
    script = once(script, '    TriggerEnable(gt_HatcheryMutationCompleted, false);\r\n', '')
    script = once(script, '    UnitBehaviorAdd(hatchery, "InfestedVisual", hatchery, 1);\r\n', '')
    restriction = '    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("ZergBuild", 0), false);'
    script = once(script, restriction, restriction + '\r\n'
                  f'    TechTreeAbilityAllow(gv_pLAYER_01_USER, {POOL_COMMAND}, false);')
    # Preserve Drone selection support for larvae-produced workers.
    start = script.index("bool gt_SpawningPoolTeachtoMutate_Func")
    end = script.index("bool gt_SpawningPoolMutationStarted_Func", start)
    selection = 'libNtve_gf_UnitTypeIsSelected("Drone", gv_pLAYER_01_USER)'
    tutorial = script[start:end].replace(
        selection, f'({selection} || libNtve_gf_UnitTypeIsSelected("IH_TutorialSCV", gv_pLAYER_01_USER)'
        ' || libNtve_gf_UnitTypeIsSelected("SISCV", gv_pLAYER_01_USER))')
    return script[:start] + tutorial + script[end:]


def main(src, out):
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    if b"version=0.1.51" not in files["metadata.txt"].splitlines():
        raise ValueError("입력 ZIP 버전은 0.1.51이어야 함")
    files["metadata.txt"] = files["metadata.txt"].replace(b"version=0.1.51", b"version=0.1.52", 1)

    script = MAP + "mapscript.galaxy"
    files[script] = patch_tutorial(files[script].decode()).encode()

    actors = DATA + "actordata.xml"
    files[actors] = once(
        files[actors].decode(), '        <PlacementModel value="CommandCenterPlacement"/>',
        '        <BuildModel value="CommandCenterBuild"/>\n'
        '        <PlacementModel value="CommandCenterPlacement"/>\n'
        '        <PlacementSound value="Terran_BuildingPlacement"/>\n'
        '        <DeathArray index="UnderConstruction" ModelLink="TerranLargeBuildingDeath" SoundLink="CommandCenter_Explode"/>\n'
        '        <On Terms="UnitConstruction.IH_InfestedCC.Start" Send="Create BuildingTerrainFlatten"/>\n'
        '        <On Terms="UnitConstruction.IH_InfestedCC.Cancel" Target="_BuildingTerrainFlatten" Send="Destroy"/>\n'
        '        <On Terms="UnitConstruction.IH_InfestedCC.Finish" Target="_BuildingTerrainFlatten" Send="Destroy"/>'
    ).encode()

    units = DATA + "unitdata.xml"
    data = once(files[units].decode(), '    <CUnit id="IH_InfestedCC">',
                '    <CUnit id="IH_InfestedCC">\n        <TechAliasArray value="Alias_Hatchery"/>')
    button = '<LayoutButtons Face="SpawningPool" Type="AbilCmd" AbilCmd="ZergBuild,Build4" Row="1" Column="2"/>'
    start = data.index('    <CUnit id="IH_TutorialSCV">')
    worker = data[start:].replace('        </CardLayouts>', f'            {button}\n        </CardLayouts>', 1)
    worker = once(worker, '        <AbilArray Link="IH_BuildCommandCenter" />',
                  '        <AbilArray Link="IH_BuildCommandCenter" />\n        <AbilArray Link="ZergBuild"/>')
    files[units] = append_records((data[:start] + worker).encode(), f"""
    <CUnit id="SISCV">
        <AbilArray Link="ZergBuild"/>
        <CardLayouts index="0">
            {button}
        </CardLayouts>
    </CUnit>
""")
    # The training ability already charges the cocoon's 50 mineral unit cost.
    # Clear the hatch command's explicit charge and disable its unit-cost fallback.
    abils = DATA + "abildata.xml"
    files[abils] = append_records(files[abils], f"""
    <CAbilTrain id="{HATCH_ABILITY}">
        <Flags index="IgnoreUnitCost" value="1"/>
        <InfoArray index="Train1">
            <Resource index="Minerals" value="0"/>
        </InfoArray>
    </CAbilTrain>
""")
    with ZipFile(out, "w", ZIP_DEFLATED) as release:
        for name, data in files.items():
            release.writestr(name, data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    main(args.src, args.out)
