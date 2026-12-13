#!/usr/bin/env python3
"""Patch both Infested Heart 0.2.3 maps with independent marine life and Spore Bolt splash."""

import argparse
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

from build_v0160 import DATA_PATH, LOCALES, MAP, MAP2, catalog_index, localized
from build_v0160 import strings, strings_bytes, xml_bytes
from build_v0202 import BOLT, MARK, SPORE_BOLT_SPAWN_CHANCE
from build_v0203 import DURATION, TEXT as OLD_TEXT, TIMED_LIFE

DAMAGE = "40"  # Trial values.
UPGRADE = "4"
INNER_RADIUS = "0.5"
OUTER_RADIUS = "1.5"
OUTER_FRACTION = "0.5"
TARGET_FILTERS = "Enemy,Visible;Player,Ally,Neutral,Missile,Stasis,Dead,Hidden,Invulnerable"
IMPACT_MODEL = BOLT + "Blast"
IMPACT_SOURCE_MODEL = "RavagerCorrosiveBileImpact"
IMPACT_SCALE = "0.65,0.65,0.65"
IMPACT_PATH = r"Assets\Effects\Zerg\Ravager_Artillery_Missile_Impact\Ravager_Artillery_Missile_Impact.m3"
TEMP = BOLT + "MarkForCleanup"
TEXT = {
    **OLD_TEXT,
    "Unit/Name/InfestedTerranCampaign": ("감염된 해병", "Infested Marine"),
    f"Weapon/Tip/{BOLT}": (
        "지상·공중 적에게 피해 40을 줍니다. 대상 중심 반경 0.5 안의 적은 100%, "
        "그 밖의 반경 1.5까지는 50%의 피해를 받습니다.",
        "Deals 40 damage to an enemy ground or air target. Enemies within 0.5 of the target "
        "take 100% damage, and enemies farther out up to 1.5 take 50%.",
    ),
    f"Button/Tooltip/{BOLT}": (
        "지상·공중 적을 공격하거나 지정한 지점으로 공격 이동합니다. 포자 탄의 직접 및 범위 피해로 "
        "처치한 적은 감염 포자와 같은 규칙으로 감염됩니다.",
        "Attack an enemy ground or air unit or attack-move to a point. Enemies killed by "
        "direct or splash damage can spawn units under the same rules as Infection Spores.",
    ),
}

# Apply the shared death mark before area damage. Tag only marks created by this
# impact so cleanup leaves pre-existing Infection Spores marks on survivors.
EFFECTS = f"""
<CEffectSet id="{BOLT}Impact">
    <ValidatorArray value="{BOLT}Target"/>
    <EffectArray value="{BOLT}MarkArea"/>
    <EffectArray value="{BOLT}Damage"/>
    <EffectArray value="{BOLT}ClearArea"/>
</CEffectSet>
<CEffectEnumArea id="{BOLT}MarkArea">
    <ImpactLocation Value="TargetPoint"/>
    <SearchFilters value="{TARGET_FILTERS}"/>
    <SearchFlags index="OffsetAreaByAngle" value="0"/>
    <AreaArray Radius="{OUTER_RADIUS}" Effect="{BOLT}TryMark"/>
</CEffectEnumArea>
<CEffectSet id="{BOLT}TryMark">
    <Chance value="{SPORE_BOLT_SPAWN_CHANCE:g}"/>
    <ValidatorArray value="{BOLT}Infectable"/>
    <ValidatorArray value="{BOLT}Unmarked"/>
    <EffectArray value="{BOLT}TagMark"/>
    <EffectArray value="IH_ApplySporeMark"/>
</CEffectSet>
<CEffectApplyBehavior id="{BOLT}TagMark">
    <Behavior value="{TEMP}"/>
</CEffectApplyBehavior>
<CEffectDamage id="{BOLT}Damage" parent="DU_WEAP_MISSILE">
    <Amount value="{DAMAGE}"/>
    <SearchFilters value="{TARGET_FILTERS}"/>
    <AreaArray Radius="{INNER_RADIUS}" Fraction="1"/>
    <AreaArray Radius="{OUTER_RADIUS}" Fraction="{OUTER_FRACTION}"/>
    <ExcludeArray Value="Target"/>
    <SearchFlags index="SameCliff" value="0"/>
    <SearchFlags index="OffsetByUnitRadius" value="0"/>
    <SearchFlags index="OffsetAreaByAngle" value="0"/>
</CEffectDamage>
<CEffectEnumArea id="{BOLT}ClearArea">
    <ImpactLocation Value="TargetPoint"/>
    <SearchFilters value="{TARGET_FILTERS}"/>
    <SearchFlags index="OffsetAreaByAngle" value="0"/>
    <AreaArray Radius="{OUTER_RADIUS}" Effect="{BOLT}ClearMark"/>
</CEffectEnumArea>
<CEffectSet id="{BOLT}ClearMark">
    <ValidatorArray value="{BOLT}HasCleanupTag"/>
    <EffectArray value="{BOLT}RemoveMark"/>
    <EffectArray value="{BOLT}RemoveTag"/>
</CEffectSet>
<CEffectRemoveBehavior id="{BOLT}RemoveMark">
    <ValidatorArray index="0" value="NotDead"/>
    <BehaviorLink value="{MARK}"/>
    <Count value="1"/>
</CEffectRemoveBehavior>
<CEffectRemoveBehavior id="{BOLT}RemoveTag">
    <ValidatorArray index="0" value="NotDead"/>
    <BehaviorLink value="{TEMP}"/>
    <Count value="1"/>
</CEffectRemoveBehavior>
"""

LIFE = f"""
<CBehaviorBuff id="{TIMED_LIFE}">
    <InfoFlags index="Hidden" value="1"/>
    <Duration value="{DURATION}"/>
    <DurationRandomMax value="0"/>
    <MaxStackCount value="1"/>
    <DisplayDuration index="Self" value="1"/>
    <DisplayDuration index="Ally" value="1"/>
    <ExpireEffect value="TimedLifeFate"/>
    <Modification>
        <StateFlags index="Summoned" value="1"/>
    </Modification>
    <TimeScaleSource Value="Global"/>
</CBehaviorBuff>
"""

BOLT_VALIDATORS = f"""
<CValidatorUnitCompareBehaviorCount id="{BOLT}Unmarked">
    <Compare value="EQ"/>
    <Value value="0"/>
    <Behavior value="{MARK}"/>
</CValidatorUnitCompareBehaviorCount>
<CValidatorUnitCompareBehaviorCount id="{BOLT}HasCleanupTag">
    <Compare value="GT"/>
    <Value value="0"/>
    <Behavior value="{TEMP}"/>
</CValidatorUnitCompareBehaviorCount>
"""


def patch_map(files, prefix):
    catalogs = {kind: ET.fromstring(files[f"{prefix}{DATA_PATH}{kind}data.xml"])
                for kind in ("weapon", "validator", "effect", "actor", "behavior", "upgrade", "model")}
    records = {kind: catalog_index(tree) for kind, tree in catalogs.items()}

    effects = catalogs["effect"]
    for suffix in ("Impact", "TemporaryMarkHit", "TryMark", "Damage", "ClearMark"):
        effects.remove(records["effect"][BOLT + suffix])
    effects.extend(ET.fromstring(f"<Catalog>{EFFECTS}</Catalog>"))
    # In a SpawnEffect the newly created unit is the target.
    apply_life = records["effect"]["IH_SporeSpawnMarineLife"]
    ET.SubElement(apply_life, "WhichUnit", Value="Target")

    behaviors = catalogs["behavior"]
    behaviors.remove(records["behavior"][TIMED_LIFE])
    behaviors.append(ET.fromstring(LIFE))
    cleanup = ET.SubElement(behaviors, "CBehaviorBuff", id=TEMP)
    ET.SubElement(cleanup, "InfoFlags", index="Hidden", value="1")
    ET.SubElement(cleanup, "MaxStackCount", value="1")
    ET.SubElement(cleanup, "Duration", value="0.0625")

    validators = catalogs["validator"]
    validators.remove(records["validator"][BOLT + "HasMark"])
    validators.extend(ET.fromstring(f"<Catalog>{BOLT_VALIDATORS}</Catalog>"))
    records["validator"][BOLT + "Target"].find("Filters").set("value", TARGET_FILTERS)
    records["weapon"][BOLT].find("TargetFilters").set("value", TARGET_FILTERS)
    records["actor"][BOLT + "Attack"].find("ImpactMap").set("Model", IMPACT_MODEL)
    blast = ET.SubElement(catalogs["model"], "CModel", id=IMPACT_MODEL, parent=IMPACT_SOURCE_MODEL)
    ET.SubElement(blast, "ScaleMin", value=IMPACT_SCALE)
    ET.SubElement(blast, "ScaleMax", value=IMPACT_SCALE)
    for level in (1, 2, 3):
        upgrade = records["upgrade"][f"ZergMissileWeaponsLevel{level}"]
        upgrade.find(f'EffectArray[@Reference="Effect,{BOLT}Damage,Amount"]').set("Value", UPGRADE)

    for kind, tree in catalogs.items():
        files[f"{prefix}{DATA_PATH}{kind}data.xml"] = xml_bytes(tree)
    for lang in ("kokr", *LOCALES):
        path = prefix + localized(lang, "gamestrings").removeprefix(MAP)
        entries = strings(files[path])
        entries.update({key: f"{ko} /// {en}" if lang == "kokr" else en
                        for key, (ko, en) in TEXT.items()})
        files[path] = strings_bytes(entries)


def main(src, out):
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        entries = {entry.filename: entry for entry in archive.infolist()}
        files = {name: archive.read(entry) for name, entry in entries.items()}
    metadata = strings(files["metadata.txt"])
    if (metadata.get("version"), metadata.get("campaign")) != ("0.2.3", "HotS"):
        raise ValueError("입력은 군심 0.2.3 ZIP이어야 함")
    for prefix in (MAP, MAP2):
        patch_map(files, prefix)
    metadata["version"] = "0.2.4"
    files["metadata.txt"] = strings_bytes(metadata)
    with ZipFile(out, "w", ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(entries[name], data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    main(args.src, args.out)
