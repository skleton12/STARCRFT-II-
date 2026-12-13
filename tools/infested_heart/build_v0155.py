#!/usr/bin/env python3
"""감염된 심장 0.1.54 ZIP에서 실험실 쥐 완료판 0.1.55를 만든다."""

import argparse
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile

from build_v0148 import once
from build_v0150 import DATA, LOCALES, MAP, append_records, localized, set_strings
from build_v0154 import BURROWED, HERO

ENEMY_BUFF_PERCENT = (0, 5, 15, 35)
ENEMY_SLOTS = ("gv_pLAYER_02_DOMINION", "gv_pLAYER_02_DOMINION3")
ENEMY_MIN_UPGRADES = ("TerranInfantryWeaponsLevel1", "TerranInfantryArmorsLevel1")

SUMMON = "IH_SummonInfestedTerrans"
VOLLEY = SUMMON + "Volley"
SUMMON_ENERGY = 75  # 시험값
SUMMON_COOLDOWN = 20  # 게임 시간, 시험값
EGG_OFFSETS = ("-0.75,-0.75,0", "-0.75,0.75,0", "0.75,-0.75,0", "0.75,0.75,0")
SUMMON_ICON = r"Assets\Textures\btn-unit-zerg-infestedmarine.dds"
HOTKEY = "T"
STRINGS = {
    f"Button/Name/{SUMMON}": ("감염된 테란 소환", "Summon Infested Terrans"),
    f"Button/Tooltip/{SUMMON}": (
        f"대상 지점 주변에 알을 던져 감염된 테란 4기를 소환합니다. 에너지 {SUMMON_ENERGY}, 재사용 대기시간 {SUMMON_COOLDOWN}초 (시험값).",
        f"Throws eggs around the target point to summon 4 Infested Terrans. {SUMMON_ENERGY} energy, {SUMMON_COOLDOWN} second cooldown (trial values).",
    ),
}

# 실험실 쥐 맵 카탈로그 전용. 일반 감염 지상 유닛 이동 속도 2.25는 시험값.
UNIT_STATS = {
    "InfestorTerran": {"Speed": "2.25"},
    "InfestedCivilian": {"Speed": "2.25"},
    "InfestedTerranCampaign": {"LifeStart": "45", "LifeMax": "45", "Speed": "3.15"},
    "InfestedTerranCampaignBurrowed": {"LifeStart": "45", "LifeMax": "45"},
}


def enemy_function():
    checks = [
        f'''    if (TechTreeUpgradeCount(player, "{upgrade}", c_techCountCompleteOnly) < 1) {{
        TechTreeUpgradeAddLevel(player, "{upgrade}", 1);
    }}'''
        for upgrade in ENEMY_MIN_UPGRADES
    ]
    values = ", ".join(map(str, ENEMY_BUFF_PERCENT))
    return "\r\n".join((
        "void IH_BuffTerranEnemy(int player) {",
        f"    int bonus = libNtve_gf_DifficultyValueInt({values});",
        "    PlayerModifyPropertyInt(player, c_playerPropDamageDealtPercent, c_playerPropOperSetTo, 100 + bonus);",
        "    PlayerModifyPropertyInt(player, c_playerPropDamageTakenPercent, c_playerPropOperSetTo, 10000 / (100 + bonus));",
        *(check.replace("\n", "\r\n") for check in checks),
        "}", "", "",
    ))


def patch_script(script):
    script = once(script, "void IH_Start() {", enemy_function() + "void IH_Start() {")
    achievements = "    AchievementsDisable(IH_PLAYER);\r\n"
    if achievements not in script:
        script = once(script, "    IH_started = true;\r\n", "    IH_started = true;\r\n" + achievements)
    return once(script, achievements, achievements + "".join(
        f"    IH_BuffTerranEnemy({player});\r\n" for player in ENEMY_SLOTS
    ) + f'    TechTreeAbilityAllow(IH_PLAYER, AbilityCommand("{SUMMON}", 0), true);\r\n')


def patch_record(data, rid, update):
    matches = list(re.finditer(rf'(?ms)^    <(\w+) id="{rid}">.*?</\1>', data))
    if len(matches) != 1:
        raise ValueError(f"카탈로그 레코드 수 불일치: {rid}")
    record = matches[0][0]
    return once(data, record, update(record))


def patch_stats(record, stats):
    for field, value in stats.items():
        record, count = re.subn(rf'<{field} value="[^"]*"\s*/>', f'<{field} value="{value}"/>', record)
        if count != 1:
            raise ValueError(f"카탈로그 필드 수 불일치: {field}")
    return record


def summon_card(record):
    record = once(record, '        <CardLayouts>', f'        <AbilArray Link="{SUMMON}"/>\n        <CardLayouts>')
    return once(record, '        </CardLayouts>',
                f'            <LayoutButtons Face="{SUMMON}" Type="AbilCmd" '
                f'AbilCmd="{SUMMON},Execute" Row="2" Column="2"/>\n        </CardLayouts>')


def main(src, out):
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    if b"version=0.1.54" not in files["metadata.txt"].splitlines():
        raise ValueError("입력 ZIP 버전은 0.1.54이어야 함")
    files["metadata.txt"] = files["metadata.txt"].replace(b"version=0.1.54", b"version=0.1.55", 1)
    script = MAP + "mapscript.galaxy"
    files[script] = patch_script(files[script].decode()).encode()

    units = DATA + "unitdata.xml"
    data = files[units].decode()
    for form in (HERO, BURROWED):
        data = patch_record(data, form, summon_card)
    for unit, stats in UNIT_STATS.items():
        if unit != "InfestorTerran":
            data = patch_record(data, unit, lambda record: patch_stats(record, stats))
    files[units] = append_records(data.encode(), f'''
    <CUnit id="InfestorTerran">
        <Speed value="{UNIT_STATS['InfestorTerran']['Speed']}"/>
    </CUnit>''')

    weapon = DATA + "weapondata.xml"
    files[weapon] = patch_record(files[weapon].decode(), "InfestedTerranCampaign", lambda record: once(
        patch_stats(record, {"Range": "5", "Period": "0.61"}), '</CWeaponLegacy>',
        '    <Effect value="InfestedTerranCampaign"/>\n    </CWeaponLegacy>',
    )).encode()
    effects = DATA + "effectdata.xml"
    data = files[effects].decode()
    data = once(data, '<Kind value="Ranged"/>\n        <Amount value="5"/>',
                '<Kind value="Ranged"/>\n        <Amount value="6"/>')
    offsets = "\n".join(f'        <PeriodicOffsetArray value="{offset}"/>' for offset in EGG_OFFSETS)
    # 원본의 알 생성 → 투사체 → 착탄 → 부화(InfestorTerran) 연결과 액터를 그대로 사용한다.
    files[effects] = append_records(data.encode(), f'''
    <CEffectCreatePersistent id="{VOLLEY}">
        <WhichLocation Value="TargetPoint"/>
        <PeriodCount value="{len(EGG_OFFSETS)}"/>
        <PeriodicPeriodArray value="0"/>
        <PeriodicEffectArray value="InfestedTerransCreateEgg"/>
{offsets}
    </CEffectCreatePersistent>''')
    files[DATA + "abildata.xml"] = append_records(files[DATA + "abildata.xml"], f'''
    <CAbilEffectTarget id="{SUMMON}">
        <Range value="9"/>
        <CmdButtonArray index="Execute" DefaultButtonFace="{SUMMON}"/>
        <Cost>
            <Vital index="Energy" value="{SUMMON_ENERGY}"/>
            <Cooldown Link="Abil/{SUMMON}" Location="Unit" TimeUse="{SUMMON_COOLDOWN}"/>
        </Cost>
        <Effect index="0" value="{VOLLEY}"/>
        <ProducedUnitArray value="InfestorTerran"/>
    </CAbilEffectTarget>''')
    files[DATA + "buttondata.xml"] = append_records(files[DATA + "buttondata.xml"], f'''
    <CButton id="{SUMMON}">
        <Icon value="{SUMMON_ICON}"/>
        <AlertIcon value="{SUMMON_ICON}"/>
    </CButton>''')
    for lang in ("kokr", *LOCALES):
        strings = localized(lang, "gamestrings")
        files[strings] = set_strings(files[strings], {
            key: f"{ko} /// {en}" if lang == "kokr" else en for key, (ko, en) in STRINGS.items()
        })
        hotkeys = localized(lang, "gamehotkeys")
        files[hotkeys] = set_strings(files[hotkeys], {f"Button/Hotkey/{SUMMON}": HOTKEY})
    with ZipFile(out, "w", ZIP_DEFLATED) as release:
        for name, data in files.items():
            release.writestr(name, data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    main(args.src, args.out)
