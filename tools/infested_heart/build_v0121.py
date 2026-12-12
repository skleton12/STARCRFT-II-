#!/usr/bin/env python3
"""2026-12-12 요청. 0.1.20에서 원본 실험실 쥐를 복원한 뒤 감염 시스템을 다시 구성한다."""

import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
MAP = "zlab01.SC2Map/"
DATA = MAP + "base.sc2data/gamedata/"
BASE_HASH = "0d2d5c26ec06caa01725da02cbb735144526478f17df646ad1ef68c133dec085"
RESTORE_HASH = "7e70b6cfd0280ac77b041935127a331234375e05ed59c743ce425844e91a635b"
OLD_TIME = (2026, 12, 11)
ORIGINAL_TIME = (2026, 12, 10, 18, 23)
OUTPUT_NAME = "InfestedHeart_HotS_CCM.zip"
LOCALES = "enus dede eses esmx frfr itit plpl ptbr ruru zhcn zhtw".split()

# 영웅, 포자, 감염 수치 시험값. 군심 진균 번식은 반경 2, 4초간 기본 피해 30.
HERO_LIFE = 300
HERO_ARMOR = 2
HERO_ENERGY = 300
HERO_LIFE_REGEN = 1.0
HERO_ENERGY_REGEN = 1.5
SPORE_RADIUS = 2
SPORE_DAMAGE_PERIOD = 0.25
SPORE_DAMAGE = 1.875
SPORE_ARMORED_BONUS = 0.625
SPORE_DAMAGE_DURATION = 4
SPORE_MARK_DURATION = 6
INFEST_DURATION = 20
INFEST_RANGE = 8
SCV_TRAIN_TIME = 17

# 생산 시설과 방어/보급 시설. 정제소의 간헐천 교체는 별도 엔진 경로가 필요하다.
BUILDINGS = {
    "CommandCenter": "SICommandCenter",
    "Barracks": "SIBarracks",
    "Factory": "SIFactory",
    "Starport": "SIStarport",
    "Bunker": "SIInfestedBunker",
    "SupplyDepot": "SISupplyDepot",
    "EngineeringBay": "SIEngineeringBay",
    "Armory": "SIArmory",
    "MissileTurret": "SIMissileTurret",
}
# 공개 StarCoop 카탈로그의 카드 0 인덱스. 잠금·마스터 힘 안내만 제거한다.
LOCKED_BUTTONS = {
    "SICommandCenter": (1, 12, 15),
    "SIBarracks": (9,),
    "SIFactory": (10, 11),
    "SIStarport": (12, 13, 14),
    "SIInfestedBunker": (8,),
    "SIEngineeringBay": (12, 14),
}
STRINGS = {
    "Unit/Name/IH_DefiledOne": ("불결한 존재", "The Defiled One"),
    "Button/Name/IH_InfectionSpores": ("감염 포자", "Infection Spores"),
    "Button/Tooltip/IH_InfectionSpores": (
        "적 유닛을 속박하고 피해를 줍니다. 포자가 남아 있는 동안 죽으면 종족에 따라 감염 유닛 또는 공생충이 생깁니다.",
        "Roots and damages enemy units. Units that die while marked spawn an infested unit or broodling based on their race.",
    ),
    "Behavior/Name/IH_InfectionSporesMark": ("감염 포자", "Infection Spores"),
    "Behavior/Tooltip/IH_InfectionSporesMark": ("죽으면 감염 유닛 또는 공생충이 생깁니다.", "Spawns an infested unit or broodling on death."),
    "Button/Name/IH_InfestStructure": ("건물 감염", "Infest Structure"),
    "Button/Tooltip/IH_InfestStructure": (
        f"테란 건물을 {INFEST_DURATION}초 동안 감염시킨 뒤 같은 자리에 감염 건물로 바꿉니다.",
        f"Infests a Terran structure for {INFEST_DURATION} seconds, then converts it in place.",
    ),
    "Behavior/Name/IH_Infesting": ("감염 진행 중", "Infestation in Progress"),
    "Behavior/Tooltip/IH_Infesting": ("감염이 끝나면 건물이 전환됩니다.", "The structure converts when infestation finishes."),
    "IH/Objective": ("감염된 건설로봇 생산", "Train an Infested SCV"),
    "IH/ObjectiveDetails": (
        "불결한 존재로 테란 사령부를 감염시키고 감염된 사령부에서 감염된 건설로봇을 생산하십시오.",
        "Infest a Terran Command Center with the Defiled One and train an Infested SCV from it.",
    ),
    "Unit/Name/SICommandCenter": ("감염된 사령부", "Infested Command Center"),
    "Unit/Name/SISCV": ("감염된 건설로봇", "Infested SCV"),
    "Unit/Name/SICocoonInfestedSCV": ("감염된 건설로봇 고치", "Infested SCV Cocoon"),
    "Button/Name/SISCV": ("감염된 건설로봇 생산", "Train Infested SCV"),
    "Button/Tooltip/SISCV": ("자원을 채취하고 건물을 건설합니다.", "Gathers resources and constructs structures."),
    "Unit/Name/SIBarracks": ("감염된 병영", "Infested Barracks"),
    "Unit/Name/SIFactory": ("감염된 군수공장", "Infested Factory"),
    "Unit/Name/SIStarport": ("감염된 우주공항", "Infested Starport"),
    "Unit/Name/SIInfestedBunker": ("감염된 벙커", "Infested Bunker"),
    "Unit/Name/SISupplyDepot": ("감염된 보급고", "Infested Supply Depot"),
    "Unit/Name/SIEngineeringBay": ("감염된 공학 연구소", "Infested Engineering Bay"),
    "Unit/Name/SIArmory": ("감염된 무기고", "Infested Armory"),
    "Unit/Name/SIMissileTurret": ("감염된 미사일 포탑", "Infested Missile Turret"),
    "Unit/Name/SIInfestedMarine": ("감염된 해병", "Infested Marine"),
    "Unit/Name/InfestorTerran": ("감염된 테란", "Infested Terran"),
    "Unit/Name/Broodling": ("공생충", "Broodling"),
}
HOTKEYS = b"Button/Hotkey/IH_InfectionSpores=F\r\nButton/Hotkey/IH_InfestStructure=I\r\n"


def replace_once(data, old, new):
    count = data.count(old)
    assert count == 1, (old, count)
    return data.replace(old, new, 1)


def localized(locale, name):
    return f"{MAP}{locale}.sc2data/localizeddata/{name}.txt"


def catalog_entries():
    return {
        "unit": f"""
<CUnit id="IH_DefiledOne">
    <Name value="Unit/Name/IH_DefiledOne"/>
    <Race value="Zerg"/>
    <Attributes index="Biological" value="1"/>
    <Attributes index="Armored" value="1"/>
    <Attributes index="Psionic" value="1"/>
    <Attributes index="Heroic" value="1"/>
    <FlagArray index="UseLineOfSight" value="1"/>
    <PlaneArray index="Ground" value="1"/>
    <Collide index="Ground" value="1"/>
    <Collide index="Structure" value="1"/>
    <Collide index="ForceField" value="1"/>
    <Collide index="Small" value="1"/>
    <Radius value="0.625"/>
    <SeparationRadius value="0.625"/>
    <Sight value="10"/>
    <Speed value="2.5"/>
    <Acceleration value="1000"/>
    <TurningRate value="999.8437"/>
    <LifeStart value="{HERO_LIFE}"/>
    <LifeMax value="{HERO_LIFE}"/>
    <LifeArmor value="{HERO_ARMOR}"/>
    <LifeRegenRate value="{HERO_LIFE_REGEN}"/>
    <EnergyStart value="{HERO_ENERGY}"/>
    <EnergyMax value="{HERO_ENERGY}"/>
    <EnergyRegenRate value="{HERO_ENERGY_REGEN}"/>
    <AbilArray Link="move"/>
    <AbilArray Link="stop"/>
    <AbilArray Link="IH_InfectionSpores"/>
    <AbilArray Link="IH_InfestStructure"/>
    <CardLayouts>
        <LayoutButtons Face="Move" Type="AbilCmd" AbilCmd="move,Move" Row="0" Column="0"/>
        <LayoutButtons Face="Stop" Type="AbilCmd" AbilCmd="stop,Stop" Row="0" Column="1"/>
        <LayoutButtons Face="MoveHoldPosition" Type="AbilCmd" AbilCmd="move,HoldPos" Row="0" Column="2"/>
        <LayoutButtons Face="MovePatrol" Type="AbilCmd" AbilCmd="move,Patrol" Row="0" Column="3"/>
        <LayoutButtons Face="IH_InfectionSpores" Type="AbilCmd" AbilCmd="IH_InfectionSpores,Execute" Row="2" Column="0"/>
        <LayoutButtons Face="IH_InfestStructure" Type="AbilCmd" AbilCmd="IH_InfestStructure,Execute" Row="2" Column="1"/>
    </CardLayouts>
</CUnit>
""" + locked_button_patches(),
        "actor": """
<CActorUnit id="IH_DefiledOne" parent="GenericUnitBase" unitName="IH_DefiledOne">
    <Model value="Infestor_CollectionSkin_Primal"/>
    <PortraitModel value="InfestorPortrait"/>
    <DeathArray index="Normal" ModelLink="Infestor_CollectionSkin_Primal_Death" SoundLink=""/>
    <On Terms="Abil.IH_InfectionSpores.SourceCastStart" Send="$Spell,A"/>
    <On Terms="Abil.IH_InfestStructure.SourceCastStart" Send="$Spell,A"/>
</CActorUnit>
<CActorModel id="IH_InfestationVisual" parent="ModelAddition">
    <Model value="ContaminateModel"/>
    <HostSiteOps Ops="SOpAttachCenterSoft"/>
    <AutoScaleFactor value="0.5"/>
    <On Terms="Behavior.IH_Infesting.On" Send="Create"/>
    <On Terms="Behavior.IH_Infesting.Off" Send="AnimBracketStop BSD"/>
    <On Terms="ActorOrphan" Send="Destroy"/>
</CActorModel>
""",
        "abil": f"""
<CAbilEffectTarget id="IH_InfectionSpores">
    <Effect index="0" value="IH_SporeSearch"/>
    <CursorEffect value="IH_SporeSearch"/>
    <Range value="9"/>
    <Cost><Vital index="Energy" value="75"/></Cost>
    <CmdButtonArray index="Execute" DefaultButtonFace="IH_InfectionSpores"/>
</CAbilEffectTarget>
<CAbilEffectTarget id="IH_InfestStructure">
    <Effect index="0" value="IH_ApplyInfestation"/>
    <Range value="{INFEST_RANGE}"/>
    <TargetFilters value="Ground,Structure,Visible;Self,Player,Ally,Missile,Destructible,Stasis,UnderConstruction,Dead,Hidden,Invulnerable"/>
    <Flags index="RequireTargetVision" value="1"/>
    <CmdButtonArray index="Execute" DefaultButtonFace="IH_InfestStructure"/>
</CAbilEffectTarget>
<CAbilTrain id="IH_TrainSCV">
    <InfoArray index="Train1" Time="{SCV_TRAIN_TIME}">
        <Button DefaultButtonFace="SISCV"/>
        <Unit value="SISCV"/>
        <Flags index="InheritRally" value="1"/>
    </InfoArray>
</CAbilTrain>
""",
        "effect": f"""
<CEffectEnumArea id="IH_SporeSearch">
    <ImpactLocation Value="TargetPoint"/>
    <SearchFilters value="-;Player,Ally,Neutral,Structure,Missile,Stasis,Dead,Hidden,Invulnerable"/>
    <AreaArray Radius="{SPORE_RADIUS}" Effect="IH_SporeHit"/>
</CEffectEnumArea>
<CEffectSet id="IH_SporeHit">
    <EffectArray value="IH_ApplySporeMark"/>
    <EffectArray value="IH_ApplySporeDamage"/>
</CEffectSet>
<CEffectApplyBehavior id="IH_ApplySporeMark"><Behavior value="IH_InfectionSporesMark"/></CEffectApplyBehavior>
<CEffectApplyBehavior id="IH_ApplySporeDamage"><Behavior value="IH_SporeDamageOverTime"/></CEffectApplyBehavior>
<CEffectDamage id="IH_SporeDamage">
    <Amount value="{SPORE_DAMAGE}"/>
    <AttributeBonus index="Armored" value="{SPORE_ARMORED_BONUS}"/>
    <ImpactLocation Value="TargetUnit"/>
    <Flags index="Notification" value="1"/>
</CEffectDamage>
<CEffectApplyBehavior id="IH_ApplyInfestation">
    <ValidatorArray value="IH_Infestable"/>
    <ValidatorArray value="IH_NotInfesting"/>
    <Behavior value="IH_Infesting"/>
</CEffectApplyBehavior>
<CEffectModifyUnit id="IH_InfestationComplete"/>
<CEffectCreatePersistent id="IH_SporeDeathSignal">
    <WhichLocation Value="SourceUnit"/>
</CEffectCreatePersistent>
""",
        "behavior": rf"""
<CBehaviorBuff id="IH_InfectionSporesMark">
    <Alignment value="Negative"/>
    <Duration value="{SPORE_MARK_DURATION}"/>
    <Modification><DeathResponse Chance="1" Effect="IH_SporeDeathSignal"/></Modification>
    <MaxStackCount value="1"/>
    <InfoIcon value="Assets\Textures\btn-ability-zerg-fungalgrowth.dds"/>
</CBehaviorBuff>
<CBehaviorBuff id="IH_SporeDamageOverTime">
    <InfoFlags index="Hidden" value="1"/>
    <Duration value="{SPORE_DAMAGE_DURATION}"/>
    <Period value="{SPORE_DAMAGE_PERIOD}"/>
    <PeriodicEffect value="IH_SporeDamage"/>
    <MaxStackCount value="1"/>
    <Modification><ModifyFlags index="SuppressMoving" value="1"/></Modification>
</CBehaviorBuff>
<CBehaviorBuff id="IH_Infesting">
    <Alignment value="Negative"/>
    <Duration value="{INFEST_DURATION}"/>
    <MaxStackCount value="1"/>
    <ExpireEffect value="IH_InfestationComplete"/>
    <InfoIcon value="Assets\Textures\btn-ability-zerg-corruption.dds"/>
    <Modification><ModifyFlags index="DisableAbils" value="1"/></Modification>
</CBehaviorBuff>
""",
        "button": r"""
<CButton id="IH_InfectionSpores"><Icon value="Assets\Textures\btn-ability-zerg-fungalgrowth.dds"/></CButton>
<CButton id="IH_InfestStructure"><Icon value="Assets\Textures\btn-ability-zerg-corruption.dds"/></CButton>
""",
        "validator": validator_entries(),
    }


def locked_button_patches():
    patches = []
    for unit, indexes in LOCKED_BUTTONS.items():
        buttons = "".join(f'<LayoutButtons index="{i}" removed="1"/>' for i in indexes)
        ability = ""
        if unit == "SICommandCenter":
            ability = ('<AbilArray index="6" Link="que5CancelToSelection"/>'
                       '<AbilArray Link="IH_TrainSCV"/>')
            buttons = '<LayoutButtons index="0" AbilCmd="IH_TrainSCV,Train1"/>' + buttons
        patches.append(f'<CUnit id="{unit}">{ability}<CardLayouts index="0">{buttons}</CardLayouts></CUnit>')
    return "\n".join(patches)


def validator_entries():
    definitions = [
        '<CValidatorUnitCompareBehaviorCount id="IH_NotInfesting"><Compare value="EQ"/>'
        '<Value value="0"/><Behavior value="IH_Infesting"/></CValidatorUnitCompareBehaviorCount>'
    ]
    options = []
    for unit in BUILDINGS:
        validator = f"IH_Is{unit}"
        definitions.append(f'<CValidatorUnitType id="{validator}"><Value value="{unit}"/></CValidatorUnitType>')
        options.append(f'<CombineArray value="{validator}"/>')
    definitions.append('<CValidatorCombine id="IH_Infestable"><Type value="Or"/>'
                       + "".join(options) + '</CValidatorCombine>')
    return "\n".join(definitions)


def restore(source):
    assert sha256(source.read_bytes()).hexdigest() == BASE_HASH, "0.1.20 입력 ZIP 해시 불일치"
    delta_bytes = (HERE / "zlab01_restore.json").read_bytes()
    assert sha256(delta_bytes).hexdigest() == RESTORE_HASH, "원본 복원 자료 불일치"
    delta = json.loads(delta_bytes)
    preserved = {}
    with ZipFile(source) as old:
        assert old.testzip() is None
        result = {}
        for name, record in delta.items():
            data = old.read(name)
            restored = bytearray()
            cursor = 0
            for start, end, encoded in record["patches"]:
                assert cursor <= start <= end <= len(data), name
                restored.extend(data[cursor:start])
                restored.extend(base64.b64decode(encoded, validate=True))
                cursor = end
            restored.extend(data[cursor:])
            assert sha256(restored).hexdigest() == record["sha256"], name
            result[name] = bytes(restored)
        for member in old.infolist():
            if member.is_dir():
                continue
            name = member.filename
            if member.date_time[:5] == ORIGINAL_TIME:
                assert name not in result, name
                preserved[name] = old.read(name)
            else:
                assert member.date_time[:3] == OLD_TIME, name
        result.update(preserved)
        metadata = old.read("metadata.txt")
    return result, preserved, metadata


def patch(original, metadata):
    result = original.copy()
    metadata = replace_once(metadata, b"version=0.1.20", b"version=0.1.21")
    result["metadata.txt"] = metadata

    for kind, xml in catalog_entries().items():
        path = DATA + kind + "data.xml"
        ending = b"</Catalog>"
        base = result.get(path, b'<?xml version="1.0" encoding="utf-8"?>\r\n<Catalog>\r\n</Catalog>\r\n')
        result[path] = replace_once(base, ending, xml.strip().replace("\n", "\r\n").encode() + b"\r\n" + ending)

    doc = MAP + "documentinfo"
    result[doc] = replace_once(result[doc], b"    <Dependencies>\r\n",
                               b"    <Dependencies>\r\n        <Value>file:Mods/StarCoop/StarCoop.SC2Mod</Value>\r\n")
    script = (HERE / "mission.galaxy").read_text(encoding="utf-8")
    cases = "\n    ".join(f'if (original == "{src}") {{ return "{dst}"; }}' for src, dst in BUILDINGS.items())
    script = replace_once(script, "// @BUILDING_TYPES@", cases)
    path = MAP + "mapscript.galaxy"
    # 원본 선언/액션은 그대로 두고 원본 도입 경로 공통 함수만 연결한다.
    anchor = b"bool gt_Initialization_Func (bool testConds, bool runActions) {"
    result[path] = replace_once(result[path], anchor, script.replace("\n", "\r\n").encode() + b"\r\n" + anchor)
    anchor = b"    libSwaC_gf_EnableDisableNeedOverlordInfo(false);"
    intro = b"bool gt_IntroSequence_Func (bool testConds, bool runActions) {"
    before, after = result[path].split(intro)
    fence = b"void gt_IntroSequence_Init"
    routine, remainder = after.split(fence)
    routine = replace_once(routine, anchor, b"    IH_Start();\r\n" + anchor)
    result[path] = before + intro + routine + fence + remainder

    ko_path = localized("kokr", "gamestrings")
    text = result[ko_path].decode("utf-8-sig")
    entries = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
    assert not entries.keys() & STRINGS.keys()
    entries.update({key: f"{ko} /// {en}" for key, (ko, en) in STRINGS.items()})
    result[ko_path] = ("\r\n".join(f"{k}={v}" for k, v in entries.items()) + "\r\n").encode("utf-8-sig")
    for locale in LOCALES:
        original_english = {k: v.rsplit(" /// ", 1)[-1] for k, v in entries.items()}
        result[localized(locale, "gamestrings")] = (
            "\r\n".join(f"{k}={v}" for k, v in original_english.items()) + "\r\n").encode("utf-8-sig")
    for locale in ("kokr", *LOCALES):
        result[localized(locale, "gamehotkeys")] = HOTKEYS
    return result


def build(source, output):
    original, preserved, metadata = restore(source)
    result = patch(original, metadata)
    assert all(result[name] == data for name, data in preserved.items()), "원본 보존 대상 변경"
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(result.items()):
            entry = ZipInfo(name, (2026, 12, 12, 0, 0, 0))
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(output) as archive:
        assert archive.testzip() is None
        assert {name: archive.read(name) for name in archive.namelist()} == result
    return len(preserved)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    count = build(args.source, args.output)
    print(f"{args.output} 생성. 원본 보존 파일 {count}개 바이트 일치.")


if __name__ == "__main__":
    main()
