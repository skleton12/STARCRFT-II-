#!/usr/bin/env python3
"""불결한 존재에 감염충 잠복을 추가하고 산란못 건설 안내를 일벌레로 복원한다."""

import argparse
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile

from build_v0148 import once
from build_v0150 import DATA, LOCALES, MAP, append_records, localized, set_strings
from build_v0153 import POOL

HERO = "IH_DefiledOne"
BURROWED = HERO + "Burrowed"
STRINGS = {
    "Param/Value/FD5AC7C2": (
        "일벌레의 기본 변이 메뉴에서 산란못을 선택해 이곳에 배치",
        "Select Spawning Pool from the Drone's basic mutation menu and place it here",
    ),
}


def patch_tutorial(script):
    workers = ('(libNtve_gf_UnitTypeIsSelected("Drone", gv_pLAYER_01_USER) || '
               'libNtve_gf_UnitTypeIsSelected("IH_TutorialSCV", gv_pLAYER_01_USER) || '
               'libNtve_gf_UnitTypeIsSelected("SISCV", gv_pLAYER_01_USER))')
    if script.count(workers) != 4:
        raise ValueError("산란못 튜토리얼 일꾼 선택 분기 수 불일치")
    return once(script.replace(workers, 'libNtve_gf_UnitTypeIsSelected("Drone", gv_pLAYER_01_USER)'),
                '    TriggerAddEventButtonPressed(gt_SpawningPoolBasicMutationClicked, '
                'gv_pLAYER_01_USER, "TerranBuild");\r\n', '')


def patch_units(data):
    hero = re.search(r'    <CUnit id="IH_DefiledOne">.*?</CUnit>', data, re.S)[0]
    forms = []
    for submerged in (False, True):
        form = hero
        if submerged:
            form = once(form, f'id="{HERO}"', f'id="{BURROWED}"')
            form = once(form, '        <Speed value="2.5" />',
                        '        <Mover value="Burrowed"/>\n'
                        '        <Speed value="2"/>\n'
                        '        <FlagArray index="Cloaked" value="1"/>\n'
                        '        <FlagArray index="Buried" value="1"/>\n'
                        '        <SeparationRadius value="0"/>')
            form = once(form, '        <SeparationRadius value="0.625" />\n', '')
            form = re.sub(r'        <Collide [^\n]+\n', '', form)
            form = once(form, '        <Radius value="0.625" />',
                        '        <Collide index="RoachBurrow" value="1"/>\n'
                        '        <Radius value="0.625" />')
        direction = "Up" if submerged else "Down"
        ability = HERO + "Burrow" + direction
        form = once(form, '        <CardLayouts>', f'        <AbilArray Link="{ability}"/>\n        <CardLayouts>')
        form = once(form, '        </CardLayouts>',
                    f'            <LayoutButtons Face="Burrow{direction}" Type="AbilCmd" '
                    f'AbilCmd="{ability},Execute" Row="2" Column="4"/>\n        </CardLayouts>')
        forms.append(form)
    data = once(data, hero, "\n".join(forms))
    data = once(data, f"            {POOL}\n", "")
    worker = '        <AbilArray Link="ZergBuild"/>'
    data = once(data, f"""    <CUnit id="SISCV">
{worker}
        <CardLayouts index="1" CardId="TBl1">
            {POOL.replace('<LayoutButtons ', '<LayoutButtons index="9" ')}
        </CardLayouts>
    </CUnit>
""", "")
    return once(data, worker + "\n", "")


def burrow_abilities():
    # 군심 감염충처럼 연구 없이 잠복한다. Actor/Stats/Collide 시점은 원본을 따른다.
    return f"""
    <CAbilMorph id="{HERO}BurrowDown">
        <AbilSetId value="BrwD"/>
        <ActorKey value="BurrowDown"/>
        <CmdButtonArray index="Execute" DefaultButtonFace="BurrowDown">
            <Flags index="ToSelection" value="1"/>
        </CmdButtonArray>
        <CmdButtonArray index="Cancel" DefaultButtonFace="Cancel"/>
        <Flags index="Interruptible" value="1"/>
        <Flags index="IgnoreFacing" value="1"/>
        <Flags index="IgnorePlacement" value="1"/>
        <Flags index="IgnoreUnitCost" value="1"/>
        <InfoArray Unit="{BURROWED}" RandomDelayMax="0.3703">
            <SectionArray index="Actor"><DurationArray index="Duration" value="0.5"/></SectionArray>
            <SectionArray index="Collide"><DurationArray index="Delay" value="0.5"/></SectionArray>
            <SectionArray index="Stats"><DurationArray index="Delay" value="0.5"/></SectionArray>
        </InfoArray>
    </CAbilMorph>
    <CAbilMorph id="{HERO}BurrowUp">
        <AbilSetId value="BrwU"/>
        <ActorKey value="BurrowUp"/>
        <CmdButtonArray index="Execute" DefaultButtonFace="BurrowUp">
            <Flags index="ToSelection" value="1"/>
        </CmdButtonArray>
        <Flags index="IgnoreFacing" value="1"/>
        <Flags index="IgnoreUnitCost" value="1"/>
        <Flags index="SuppressMovement" value="1"/>
        <InfoArray Unit="{HERO}" RandomDelayMax="0.5">
            <SectionArray index="Actor"><DurationArray index="Duration" value="0.5"/></SectionArray>
            <SectionArray index="Stats"><DurationArray index="Duration" value="0.5"/></SectionArray>
        </InfoArray>
    </CAbilMorph>
"""


def main(src, out):
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    if b"version=0.1.53" not in files["metadata.txt"].splitlines():
        raise ValueError("입력 ZIP 버전은 0.1.53이어야 함")
    files["metadata.txt"] = files["metadata.txt"].replace(b"version=0.1.53", b"version=0.1.54", 1)
    units = DATA + "unitdata.xml"
    files[units] = patch_units(files[units].decode()).encode()
    abils = DATA + "abildata.xml"
    files[abils] = append_records(files[abils], burrow_abilities())
    actors = DATA + "actordata.xml"
    # 원본 감염충처럼 두 형태에 액터 하나를 쓰므로 아이콘과 방업 아이콘도 공유한다.
    files[actors] = once(files[actors].decode(), f'unitName="{HERO}">', f'''unitName="{HERO}">
        <On Terms="UnitBirth.{BURROWED}" Send="Create"/>
        <On Terms="UnitBirth.{BURROWED}" Send="AnimGroupApply Burrow Burrow Unburrow ClosingFull,Instant"/>
        <On Terms="AbilMorph.*.Start; AbilKey BurrowDown" Send="Create BurrowDownMedium"/>
        <On Terms="AbilMorph.*.Cancel; MorphFrom {HERO}; MorphTo {BURROWED}" Send="AnimClear Burrow"/>
        <On Terms="AbilMorph.*.Finish; MorphTo {HERO}; MorphFrom {BURROWED}" Send="AnimBracketStop Burrow"/>
        <Macros value="ZergBurrowMobileAnimMacro"/>
        <Macros value="ZergMediumBurrowEffects"/>''').encode()
    upgrades = DATA + "upgradedata.xml"
    files[upgrades] = re.sub(
        rf'(?m)^        <EffectArray Reference="Unit,{HERO},LifeArmor(?:Level)?" Value="1"/>$'
        rf'|^        <AffectedUnitArray value="{HERO}"/>$',
        lambda match: match[0] + "\n" + match[0].replace(HERO, BURROWED),
        files[upgrades].decode(),
    ).encode()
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
