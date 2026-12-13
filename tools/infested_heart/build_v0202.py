#!/usr/bin/env python3
"""Patch both Infested Heart 0.2.1 maps with the Unclean One's Spore Bolt."""

import argparse
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_v0160 import (
    BURROWED, DATA_PATH, HERO, LOCALES, MAP, MAP2, catalog_index,
    localized, strings, strings_bytes, xml_bytes,
)

ENERGY_REGEN = "1.5"  # Trial value, per game second.
SPORE_BOLT_SPAWN_CHANCE = 1.0  # Trial value. Use 0.5 for 50%.
BOLT = "IH_SporeBolt"
MARK = "IH_InfectionSporesMark"
WEAPON_ICON = r"Assets\Textures\btn-upgrade-zerg-missileattacks-level0.dds"
ATTACK_ICON = r"Assets\Textures\btn-command-attack.dds"
MISSILE = "AcidSalivaWeapon"
MISSILE_ACTOR = "RoachAttackMissile"
LAUNCH_MODEL = "AcidSpinesAttackLaunch"
IMPACT_MODEL = "RoachMissileImpact"
TEXT = {
    f"Weapon/Name/{BOLT}": ("포자 탄", "Spore Bolt"),
    f"Weapon/Tip/{BOLT}": (
        "지상 대상에게 포자 탄을 발사합니다. 생체 유닛에 추가 피해를 줍니다.",
        "Fires a spore bolt at ground targets. Deals bonus damage to biological units.",
    ),
    f"Button/Name/{BOLT}": ("공격", "Attack"),
    f"Button/Tooltip/{BOLT}": (
        "지상 대상을 포자 탄으로 공격하거나 지정한 지점으로 공격 이동합니다. "
        "포자 탄으로 처치한 적은 감염 포자와 같은 규칙으로 감염됩니다.",
        "Attack a ground target with Spore Bolt or attack-move to a point. "
        "Enemies killed by Spore Bolt can spawn units under the same rules as Infection Spores.",
    ),
}

EFFECTS = f"""
<CEffectLaunchMissile id="{BOLT}Launch">
    <AmmoUnit value="{MISSILE}"/>
    <ImpactEffect value="{BOLT}Impact"/>
    <ValidatorArray index="0" value="{BOLT}GroundTarget"/>
</CEffectLaunchMissile>
<CEffectSwitch id="{BOLT}Impact">
    <CaseArray Validator="{BOLT}HasMark" Effect="{BOLT}Damage"/>
    <CaseDefault value="{BOLT}TemporaryMarkHit"/>
</CEffectSwitch>
<CEffectSet id="{BOLT}TemporaryMarkHit">
    <EffectArray value="{BOLT}TryMark"/>
    <EffectArray value="{BOLT}Damage"/>
    <EffectArray value="{BOLT}ClearMark"/>
</CEffectSet>
<CEffectSet id="{BOLT}TryMark">
    <Chance value="{SPORE_BOLT_SPAWN_CHANCE:g}"/>
    <ValidatorArray value="{BOLT}Infectable"/>
    <EffectArray value="IH_ApplySporeMark"/>
</CEffectSet>
<CEffectDamage id="{BOLT}Damage" parent="DU_WEAP_MISSILE">
    <Amount value="12"/>
    <AttributeBonus index="Biological" value="6"/>
</CEffectDamage>
<CEffectRemoveBehavior id="{BOLT}ClearMark">
    <ValidatorArray index="0" value="NotDead"/>
    <BehaviorLink value="{MARK}"/>
    <Count value="1"/>
</CEffectRemoveBehavior>
"""


def patch_map(files, prefix):
    catalogs = {}

    def catalog(kind):
        if kind not in catalogs:
            path = f"{prefix}{DATA_PATH}{kind}data.xml"
            catalogs[kind] = ET.fromstring(files.get(path, b"<Catalog/>"))
        return catalogs[kind]

    units = catalog_index(catalog("unit"))
    hero = units[HERO]
    for unit in (hero, units[BURROWED]):
        unit.find("EnergyRegenRate").set("value", ENERGY_REGEN)
    ET.SubElement(hero, "AbilArray", Link="attack")
    ET.SubElement(hero, "WeaponArray", Link=BOLT)
    ET.SubElement(hero.find("CardLayouts"), "LayoutButtons", Face=BOLT, Type="AbilCmd",
                  AbilCmd="attack,Execute", Row="0", Column="4")

    effects = catalog("effect")
    spore_filters = catalog_index(effects)["IH_SporeSearch"].find("SearchFilters").get("value")
    # An existing mark takes the damage-only branch. A temporary mark is applied
    # before damage and cleared in the same effect set if the target survives.
    effects.extend(ET.fromstring(f"<Catalog>{EFFECTS}</Catalog>"))
    ground_filters = "Ground,Visible;Missile,Stasis,Dead,Hidden,Invulnerable"
    catalog("validator").extend(ET.fromstring(f"""
        <Catalog>
            <CValidatorUnitCompareBehaviorCount id="{BOLT}HasMark">
                <Compare value="GT"/>
                <Value value="0"/>
                <Behavior value="{MARK}"/>
            </CValidatorUnitCompareBehaviorCount>
            <CValidatorUnitFilters id="{BOLT}GroundTarget">
                <Filters value="{ground_filters}"/>
            </CValidatorUnitFilters>
            <CValidatorUnitFilters id="{BOLT}Infectable">
                <Filters value="{spore_filters}"/>
            </CValidatorUnitFilters>
        </Catalog>
    """))
    catalog("weapon").append(ET.fromstring(f"""
        <CWeaponLegacy id="{BOLT}">
            <Icon value="{WEAPON_ICON}"/>
            <DisplayEffect value="{BOLT}Damage"/>
            <TargetFilters value="{ground_filters}"/>
            <Range value="6"/>
            <Period value="1.5"/>
            <Effect value="{BOLT}Launch"/>
        </CWeaponLegacy>
    """))
    button = ET.SubElement(catalog("button"), "CButton", id=BOLT)
    ET.SubElement(button, "Icon", value=ATTACK_ICON)

    actors = catalog("actor")
    actors.append(ET.fromstring(f"""
        <CActorAction id="{BOLT}Attack" parent="GenericAttack"
                      effectLaunch="{BOLT}Launch" effectImpact="{BOLT}Impact">
            <Missile value="{MISSILE_ACTOR}"/>
            <LaunchAssets Model="{LAUNCH_MODEL}" Sound="Roach_AttackLaunchRanged"/>
            <LaunchAttachQuery Methods="Head"/>
            <ImpactMap index="None" Model="{IMPACT_MODEL}" Sound="Roach_AttackImpactRanged"/>
        </CActorAction>
    """))
    actor = catalog_index(actors)[HERO]
    ET.SubElement(actor, "On", Terms=f"WeaponStart.{BOLT}.AttackStart", Send="AnimBracketStart Attack Attack")
    ET.SubElement(actor, "On", Terms=f"WeaponStop.{BOLT}.AttackStop", Send="AnimBracketStop Attack")

    upgrades = catalog("upgrade")
    upgrade_index = catalog_index(upgrades)
    for level in (1, 2, 3):
        rid = f"ZergMissileWeaponsLevel{level}"
        upgrade = upgrade_index.get(rid)
        if upgrade is None:
            upgrade = ET.SubElement(upgrades, "CUpgrade", id=rid)
        ET.SubElement(upgrade, "EffectArray", Reference=f"Effect,{BOLT}Damage,Amount", Value="1")
        ET.SubElement(upgrade, "EffectArray", Reference=f"Weapon,{BOLT},Level", Value="1")
        ET.SubElement(upgrade, "AffectedUnitArray", value=HERO)

    for kind, tree in catalogs.items():
        files[f"{prefix}{DATA_PATH}{kind}data.xml"] = xml_bytes(tree)
    for lang in ("kokr", *LOCALES):
        path = prefix + localized(lang, "gamestrings").removeprefix(MAP)
        entries = strings(files[path])
        entries.update({key: f"{ko} /// {en}" if lang == "kokr" else en
                        for key, (ko, en) in TEXT.items()})
        files[path] = strings_bytes(entries)
        path = prefix + localized(lang, "gamehotkeys").removeprefix(MAP)
        entries = strings(files[path])
        entries[f"Button/Hotkey/{BOLT}"] = "A"
        files[path] = strings_bytes(entries)


def main(src, out):
    if not 0 <= SPORE_BOLT_SPAWN_CHANCE <= 1:
        raise ValueError("감염 생성 확률은 0~1이어야 함")
    if src.resolve() == out.resolve():
        raise ValueError("입력과 출력 ZIP 경로가 같음")
    with ZipFile(src) as archive:
        entries = {entry.filename: entry for entry in archive.infolist()}
        files = {name: archive.read(entry) for name, entry in entries.items()}
    metadata = strings(files["metadata.txt"])
    if (metadata.get("version"), metadata.get("campaign")) != ("0.2.1", "HotS"):
        raise ValueError("입력은 군심 0.2.1 ZIP이어야 함")
    for prefix in (MAP, MAP2):
        patch_map(files, prefix)
    metadata["version"] = "0.2.2"
    files["metadata.txt"] = strings_bytes(metadata)
    with ZipFile(out, "w", ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(entries.get(name) or ZipInfo(name), data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    main(args.src, args.out)
