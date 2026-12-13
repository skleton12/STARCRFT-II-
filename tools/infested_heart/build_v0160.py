#!/usr/bin/env python3
"""사용자 지시 2026-12-13. 감염된 심장 0.1.55에 zlab02를 추가해 0.2.1을 만든다."""

import argparse
from copy import deepcopy
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_v0121 import DATA, LOCALES, MAP, localized, restore
from build_v0123 import COOP_DEP, DEPENDENCIES, SWARM_DEP, patch_docinfo, replace_dependencies
from build_v0154 import BURROWED, HERO
from build_v0155 import SUMMON, enemy_function

MAP2 = "zlab02.SC2Map/"
SOURCE2 = Path("/tmp/ih-original-02/zlab02.SC2Map")
BASE = Path("build/infested_heart/InfestedHeart_HotS_CCM_0.1.20.zip")
DATA_PATH = DATA.removeprefix(MAP)
ZERG_SLOT = "gv_pLAYER_02_DOMINION22"
TERRAN_SLOT = "gv_pLAYER_02_DOMINION"
MAGAZINE = "RaynorLabMagazine"
HERO_MODEL = "Infestor_CollectionSkin_Primal"
DEBRIS_DAMAGE = "150"  # 시험값. 시한 구간에서 감염 포자로 잔해를 치울 수 있어야 한다.
HERO_NAME = "불결한 존재 /// The Unclean One"
WAVE_SPAWN = re.compile(
    r'(libNtve_gf_CreateUnitsAtPoint2\()(.+?), ("\w+"|libHots_gf_DifficultyValueSwarmUnitType\([^\n]+?\)), '
    r'(0|c_unitCreateIgnorePlacement), ' + ZERG_SLOT + r','
)
REMOVED_TRIGGERS = (
    "ButtonFlashCrushingGripOn", "ButtonFlashCrushingGripOff",
    "ButtonFlashKineticBlastOn", "ButtonFlashKineticBlastOff",
    "FirstKineticBlastUsed", "FirstMarauderEngaged", "FirstCrushingGripUsed",
    "UltraliskShotUsedRemoveTextTagModel", "TransmissionKineticBlastReminderQ",
    "KerriganUsesKineticBlast", "KerriganUsesCrushingGrip",
)


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"패치 기준 불일치: {old[:120]}")
    return text.replace(old, new, 1)


def replace_section(text, start, end, replacement):
    left = text.index(start)
    right = text.index(end, left + len(start))
    return text[:left] + replacement + text[right:]


def function(script, declaration):
    return re.search(rf"(?ms)^{re.escape(declaration)}[^\n;]* \{{\n.*?^}}\n", script)[0]


def patch_script(raw, lab_rat):
    script = raw.decode("utf-8-sig").replace("\r\n", "\n")
    lab_rat = lab_rat.decode("utf-8-sig").replace("\r\n", "\n")
    script = replace_once(script, '1, "KerriganGhostLab", 0,', f'1, "{HERO}", 0,')
    script = script.replace('"KerriganGhostLab", "Ref_Hardpoint"', f'"{HERO_MODEL}", "Ref_Hardpoint"')
    script = replace_once(script, 'OrderTargetingPoint(AbilityCommand("attack", 0), PointFromId(1198))',
                          'OrderTargetingPoint(AbilityCommand("move", 0), PointFromId(1198))')

    # 첫 불곰의 사망과 원래 문 개방은 그대로 사용한다.
    script = replace_section(script, "    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand(\"MindBolt\", 0), true);\n"
                             '    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("move", 0), false);',
                             '    libNtve_gf_PlayAnimationOnDoodadsInRegion(RegionFromId(8),',
                             '''    libNtve_gf_MakeUnitUncommandable(gv_kerrigan, false);
    UnitSetState(lv_mister_Marauder, c_unitStateStunned, false);
    CameraLockInput(gv_pLAYER_01_USER, false);
    UIAlertPoint("Trigger", gv_pLAYER_01_USER, StringExternal("IH/M02/CombatTip"), null, UnitGetPosition(lv_mister_Marauder));
''')
    script = replace_once(script, '''    libNtve_gf_PlayAnimationOnDoodadsInRegion(RegionFromId(8), "UmojanLabBackgroundCatwalk", c_animNameDefault, "Stand Work", c_animFlagNonLooping, c_animTimeDefault);
    TriggerQueueExit();''', '''    libNtve_gf_PlayAnimationOnDoodadsInRegion(RegionFromId(8), "UmojanLabBackgroundCatwalk", c_animNameDefault, "Stand Work", c_animFlagNonLooping, c_animTimeDefault);''')

    script = replace_section(script,
                             '    UnitIssueOrder(gv_kerrigan, OrderTargetingPoint(AbilityCommand("move", 0), PointFromId(1778))',
                             '    libNtve_gf_MakeUnitUncommandable(gv_kerrigan, false);', "")
    # 다리의 피격 제한을 원래 해제 함수로 즉시 풀고 전투를 진행한다.
    script = replace_section(script, '    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("PsionicLift", 0), true);\n'
                             '    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("MindBolt", 0), false);',
                             '    return true;',
                             '''    libNtve_gf_MakeUnitUncommandable(gv_kerrigan, false);
    CameraLockInput(gv_pLAYER_01_USER, false);
    TriggerExecute(gt_MakeBridgeBattleForcesTakeDamage, false, true);
''')
    script = replace_section(script,
                             '    UnitIssueOrder(gv_kerrigan, OrderTargetingPoint(AbilityCommand("move", 0), PointFromId(763))',
                             '    libNtve_gf_MakeUnitUncommandable(gv_kerrigan, false);', "")
    script = replace_section(script, "    if ((gv_kineticBlastUses >= gv_crushingGripUses)) {",
                             '    TextExpressionSetToken("Param/Expression/F40CB0C7"', "")
    for trigger in REMOVED_TRIGGERS:
        name = f"gt_{trigger}"
        for declaration in (f"bool {name}_Func ", f"void {name}_Init "):
            script = script.replace(function(script, declaration), "")
        script = re.sub(rf"(?m)^.*\b{name}(?:_Init)?\b.*\n", "", script)

    script = script.replace(
        '    UnitAbilityReset(gv_kerrigan, AbilityCommand("MindBolt", 0), c_spendLocationAll);',
        f'    UnitAbilityReset(gv_kerrigan, AbilityCommand("{SUMMON}", 0), c_spendLocationAll);',
    )
    for name in ("gf_ChangeButtonTooltip", "gf_RestoreButtonTooltip"):
        script = script.replace(function(script, f"void {name} "), "")
        script = re.sub(rf"(?m)^.*\b{name}\b.*\n", "", script)
    difficulty = function(script, "bool gt_Init06Difficulties_Func ")
    patched = replace_section(difficulty, "        autoA3EFDB9D_g = gv_enemyPlayers;",
                              "    gv_s2_Lockdown_Time[1]", f'''        TechTreeUpgradeAddLevel({TERRAN_SLOT}, "TerranInfantryWeaponsLevel1", 1);
        TechTreeUpgradeAddLevel({TERRAN_SLOT}, "TerranShipWeaponsLevel1", 1);
        TechTreeUpgradeAddLevel({TERRAN_SLOT}, "TerranVehicleWeaponsLevel1", 1);
        TechTreeUpgradeAddLevel({TERRAN_SLOT}, "JackhammerConcussionGrenades", 1);
        libNtve_gf_SetUpgradeLevelForPlayer({TERRAN_SLOT}, "ArchangelHard", 1);
    }}
    IH_BuffTerranEnemy({TERRAN_SLOT});

''')
    patched = patched.replace("    playergroup autoA3EFDB9D_g;\n", "").replace("    int autoA3EFDB9D_var;\n", "")
    script = replace_once(script, difficulty, patched)
    # 이 버전의 원래 업적과 사용 기술 통계를 표시하지 않는다.
    script = re.sub(r'(?m)^    +(?:libSwaC_gf_CampaignAwardAchievement|VictoryPanelAddAchievement)\(.*\n', "", script)
    script = re.sub(r'(?m)^    if \([^\n]+\) \{\n    \}\n', "", script)
    script = re.sub(r'(?m)^.*(?:OriginalTooltip|flashButton(?:KineticBlast|CrushingGrip)|'
                    r'gv_(?:kineticBlastUses|crushingGripUses)|gv_s1_UseCrushingGripHere(?:PingActor|Tag)|'
                    r'AddMissionTipUserData\("(?:Kerrigan|Hero Abilities|Kinetic Blast|Crushing Grip)"\)|"MindBolt"|"PsionicLift").*\n', "", script)

    # 원본의 각 생성/웨이브 묶음과 지점을 보존하고 전체 생성 수에 50%를 누적 적용한다.
    script, count = WAVE_SPAWN.subn(r'\1IH_ZergWaveCount(\2), \3, \4, ' + ZERG_SLOT + ',', script)
    if not count:
        raise ValueError("야생 저그 공세 생성 위치 없음")
    shared = "\n".join(function(lab_rat, decl) for decl in (
        "string IH_BuildingType(", "bool IH_Convert(", "void IH_RestoreGameplayUI(",
    ))
    init = '''const int IH_PLAYER = 1;
int ih_menuContainer = c_invalidDialogControlId;
int IH_zergWaveRemainder;

int IH_ZergWaveCount(int original) {
    int combined = original + IH_zergWaveRemainder;
    IH_zergWaveRemainder = combined % 2;
    return original + combined / 2;
}

'''
    module = init + enemy_function().replace("\r\n", "\n") + shared + "\n"
    script = replace_once(script, "bool gt_Init02Players_Func ", module + "bool gt_Init02Players_Func ")
    script = replace_once(script, "    gv_kerrigan = UnitFromId(8);", '''    AchievementsDisable(gv_pLAYER_01_USER);
    TriggerAddEventUnitBehaviorChange(TriggerCreate("IH_Convert"), null, "IH_Infesting", c_unitBehaviorChangeCreate);
    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("IH_InfectionSpores", 0), true);
    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("IH_InfestStructure", 0), true);
    TechTreeAbilityAllow(gv_pLAYER_01_USER, AbilityCommand("IH_SummonInfestedTerrans", 0), true);
    gv_kerrigan = UnitFromId(8);''')
    script = re.sub(r'(?m)^( +)(gv_inCinematic = false;)$', r'\1\2\n\1IH_RestoreGameplayUI();', script)
    if any(word in script for word in ("KerriganGhostLab", '"MindBolt"', '"PsionicLift"')):
        raise ValueError("캐리건 전용 유닛 또는 기술 참조가 남음")
    return script.replace("\n", "\r\n").encode()


def patch_objects(data):
    tree = ET.fromstring(data)
    hero = tree.find('./ObjectUnit[@Id="8"]')
    if hero.get("UnitType") != "KerriganGhostLab" or hero.get("Player") != "1":
        raise ValueError("원본 영웅 오브젝트 불일치")
    hero.set("UnitType", HERO)
    zerg = tree.findall('./ObjectUnit[@Player="4"]')
    candidates = [unit for unit in zerg if unit.get("UnitType") != "Ultralisk"]
    next_id = max(int(obj.get("Id", "0")) for obj in tree) + 1
    for index, unit in enumerate(candidates[::2][:len(zerg) // 2]):
        clone = deepcopy(unit)
        clone.set("Id", str(next_id + index))
        x, y, z = unit.get("Position").split(",")
        clone.set("Position", f"{float(x) + 0.85:.4f},{float(y) + 0.85:.4f},{z}")
        tree.insert(list(tree).index(unit) + 1, clone)
    return xml_bytes(tree)


def xml_bytes(tree):
    return ET.tostring(tree, encoding="utf-8", xml_declaration=True)


def catalog_index(tree):
    return {node.get("id"): node for node in tree if node.get("id")}


def catalog_delta(first, baseline):
    for name, data in first.items():
        if not name.startswith(DATA) or not name.endswith("data.xml"):
            continue
        old = catalog_index(ET.fromstring(baseline.get(name, b"<Catalog/>")))
        patches = [node for rid, node in catalog_index(ET.fromstring(data)).items()
                   if rid not in old or ET.tostring(node) != ET.tostring(old[rid])]
        # 실험실 쥐 전용 원본 유닛/대사 수정은 가져오지 않는다.
        patches = [node for node in patches if node.get("id") not in old
                   or name.endswith(("upgradedata.xml", "abildata.xml"))]
        if patches:
            yield name.removeprefix(MAP), patches


def patch_catalogs(second, first, baseline):
    for name, patches in catalog_delta(first, baseline):
        tree = ET.fromstring(second.get(name, b"<Catalog/>"))
        existing = catalog_index(tree)
        for node in patches:
            rid = node.get("id")
            if rid in existing:
                raise ValueError(f"두 카탈로그의 레코드 충돌: {name} {rid}")
            if rid in (HERO, BURROWED):
                node = deepcopy(node)
                ET.SubElement(node, "AbilArray", Link=MAGAZINE)
            tree.append(node)
        second[name] = xml_bytes(tree)

    effects = ET.fromstring(second[DATA_PATH + "effectdata.xml"])
    impact = catalog_index(effects)["IH_SporeInitialSet"]
    ET.SubElement(impact, "EffectArray", value="IH_M02_SporeDebrisSearch")
    search = ET.SubElement(effects, "CEffectEnumArea", id="IH_M02_SporeDebrisSearch")
    ET.SubElement(search, "ImpactLocation", Value="TargetPoint")
    ET.SubElement(search, "SearchFilters", value="Ground;Dead,Hidden,Invulnerable")
    ET.SubElement(search, "AreaArray", Radius="2", Effect="IH_M02_SporeDebrisDamage")
    damage = ET.SubElement(effects, "CEffectDamage", id="IH_M02_SporeDebrisDamage")
    ET.SubElement(damage, "ValidatorArray", value="IH_M02_IsDebris")
    ET.SubElement(damage, "Amount", value=DEBRIS_DAMAGE)
    second[DATA_PATH + "effectdata.xml"] = xml_bytes(effects)

    validators = ET.fromstring(second[DATA_PATH + "validatordata.xml"])
    debris = ET.SubElement(validators, "CValidatorUnitType", id="IH_M02_IsDebris")
    ET.SubElement(debris, "Value", value="UmojanLabDebris")
    second[DATA_PATH + "validatordata.xml"] = xml_bytes(validators)


def strings(data):
    return dict(line.split("=", 1) for line in data.decode("utf-8-sig").splitlines() if "=" in line)


def strings_bytes(entries):
    return ("\r\n".join(f"{key}={value}" for key, value in entries.items()) + "\r\n").encode()


def patch_locales(second, first, baseline):
    suffix = localized("kokr", "gamestrings").removeprefix(MAP)
    original = strings(second[suffix])
    shared = strings(first[MAP + suffix])
    old = strings(baseline[MAP + suffix])
    original.update({key: value for key, value in shared.items()
                     if old.get(key) != value and key.startswith(
                         ("Abil/", "Actor/", "Behavior/", "Button/", "Effect/", "Unit/", "Weapon/"))})
    original.update({
        "LoadingScreen/Tip": "영웅 선택 키로 불결한 존재를 선택하고 감염 포자를 사용하십시오. /// Select the Unclean One with the hero selection key and use Infection Spores.",
        "LoadingScreen/TipRestart": "감염 포자로 적 무리를 약화시키고, 감염된 테란을 소환해 엄호하십시오. /// Weaken enemy groups with Infection Spores and summon Infested Terrans for support.",
        "MapInfo/Player01/Name": HERO_NAME,
        "IH/M02/CombatTip": "감염 포자와 감염된 테란 소환으로 불곰을 처치하십시오. /// Defeat the Marauder with Infection Spores and Summon Infested Terrans.",
        "Param/Value/FD34C93B": "감염 포자로 잔해 파괴 /// Destroy the debris with Infection Spores",
        "Param/Value/965E43E5": "<s val=\"SwarmReticleTerranEnemy\">울트라리스크 처치</s> /// <s val=\"SwarmReticleTerranEnemy\">Defeat the Ultralisk</s>",
    })
    for key in ("11D0F01C", "317A2619", "3C0DAC4E", "41BC3765", "66D7C0AE", "7D05F033", "9814D978"):
        original.pop("Param/Value/" + key, None)
    for key, value in original.items():
        original[key] = (value.replace("사라 케리건", "불결한 존재").replace("케리건", "불결한 존재")
                         .replace("Sarah Kerrigan", "The Unclean One").replace("Kerrigan", "the Unclean One")
                         .replace("restore her life", "restore its life"))
    for lang in ("kokr", *LOCALES):
        name = localized(lang, "gamestrings")
        second[name.removeprefix(MAP)] = strings_bytes({
            key: value if lang == "kokr" else value.rsplit(" /// ", 1)[-1]
            for key, value in original.items()
        })
        hotkeys = localized(lang, "gamehotkeys")
        second[hotkeys.removeprefix(MAP)] = first[hotkeys]


def main(src, out, original, base):
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        info = {entry.filename: entry for entry in archive.infolist()}
        files = {name: archive.read(name) for name in info}
    metadata = strings(files["metadata.txt"])
    if metadata.get("version") != "0.1.55" or metadata.get("campaign") != "HotS":
        raise ValueError("입력은 군심 0.1.55 ZIP이어야 함")
    baseline, _, _ = restore(base)
    second = {path.relative_to(original).as_posix(): path.read_bytes()
              for path in sorted(original.rglob("*")) if path.is_file()}
    second["mapscript.galaxy"] = patch_script(second["mapscript.galaxy"], files[MAP + "mapscript.galaxy"])
    second["objects"] = patch_objects(second["objects"])
    second["documentheader"] = replace_dependencies(second["documentheader"], (SWARM_DEP,), DEPENDENCIES)
    marker = b"    <Dependencies>\r\n"
    doc = patch_docinfo(second["documentinfo"])
    second["documentinfo"] = replace_once(doc, marker, marker + f"        <Value>{COOP_DEP}</Value>\r\n".encode())
    for name, data in files.items():
        if name.startswith(MAP) and name.endswith(".version"):
            second.setdefault(name.removeprefix(MAP), data)
    patch_catalogs(second, files, baseline)
    patch_locales(second, files, baseline)
    metadata.update(version="0.2.1", desc="실험실 쥐와 또 다른 시작 /// Lab Rat and Back in the Saddle")
    files["metadata.txt"] = strings_bytes(metadata)
    with ZipFile(out, "w", ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(info[name], data)
        for name, data in second.items():
            archive.writestr(ZipInfo(MAP2 + name), data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--original", type=Path, default=SOURCE2)
    parser.add_argument("--base", type=Path, default=BASE)
    args = parser.parse_args()
    main(args.src, args.out, args.original, args.base)
