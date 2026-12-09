#!/usr/bin/env python3
"""Build CCM 0.26.4 with campaign variants in enemy Zerg defenses."""

import argparse
import copy
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from build_v0_26_3 import DATA, SCRATCH, replace_once
from build_v035 import OTHER_LOCALES
from build_v062 import set_lines

HERE = Path(__file__).resolve().parent
SWARM_DATA = HERE.parent / 'source/swarm.sc2campaign' / DATA
MAPS = (
    'TRaynor03', 'TTychus01', 'TTosh01', 'THanson01', 'TTychus03',
    'THanson02', 'THanson03B', 'TValerian01', 'TValerian02B',
)
# 시험값: replace 1 in 4 eligible defenders on average.
VARIANT_CHANCE = 25
VILE_TARGET_FILTER = "Ground,Visible;Missile,Stasis,Dead,Hidden,Invulnerable"
VILE_TARGET_VALIDATOR = "RM26_VileRoachMissileTarget"
VARIANTS = {'Zergling': 'HotSSwarmling', 'Roach': 'RoachVile', 'Hydralisk': 'HunterKiller'}

# HunterKiller and its actors already ship in Liberty Campaign. The other
# two units are from Swarm Campaign. Unit names follow Blizzard's Korean
# articles 9848978, 20721907 and 19905105, respectively.
STRINGS = {
    'Unit/Name/HotSSwarmling': '군단충 /// Swarmling',
    'Unit/Name/RoachVile': '고름 바퀴 /// Vile Roach',
    'Unit/Name/HunterKiller': '추적 도살자 /// Hunter Killer',
    'Weapon/Name/HotSSwarmlingClaws': '발톱 /// Claws',
    'Weapon/Name/RoachVileAcidSaliva': '힘을 빼앗는 타액 /// Debilitating Bile',
    'Weapon/Name/RoachVileMelee': '힘을 빼앗는 타액 /// Debilitating Bile',
    'Behavior/Name/RM26_DebilitatingBile': '힘을 빼앗는 타액 /// Debilitating Bile',
    'Behavior/Tooltip/RM26_DebilitatingBile': (
        '공격 및 이동 속도가 감소합니다. /// Attack and movement speeds are reduced.'
    ),
}
RECORDS = {
    'unitdata.xml': 'HotSSwarmling RoachVile RoachVileAcidSalivaWeapon',
    'weapondata.xml': 'HotSSwarmlingClaws RoachVileMelee RoachVileAcidSaliva',
    'effectdata.xml': (
        'HotSSwarmlingClaws HotSSwarmlingClawsDamage RoachVileAcidSalivaLM '
        'RoachVileAcidSalivaSet RoachVileAcidSalivaU RoachVileMeleeSet RoachVileUMelee '
        'VileAcidSlowAB VileAcidSlowABNormal VileAcidSlowABHeroic '
        'VileAcidSlowABStructrue VileAcidSlowIterateTransport'
    ),
    'validatordata.xml': (
        'IsRoachVileStructureTarget IsPerditionTurret IsSentryGun IsSpineCrawler '
        'IsSpineCrawlerRooted IsSpineCrawlerUprooted IsSporeCrawler IsSporeCrawlerRooted '
        'IsSporeCrawlerUprooted'
    ),
    'behaviordata.xml': 'VileAcidSlowFlatAmount VileAcidSlowFlatAmountHeroic VileAcidSlowFlatAmountStructure',
    'modeldata.xml': (
        'HotSSwarmling HotSSwarmlingDeath HotSSwarmlingUpgradeDeath SwarmlingPortrait '
        'RoachVile RoachVileAcidSalivaWeapon RoachVileAttackImpact RoachVileDeath '
        'RoachVileDeathAcid RoachVileDeathFire RoachVileMissileImpact RoachVilePortrait VileRoachDebuff'
    ),
    'moverdata.xml': 'RoachVileAcidSalivaWeapon',
    'sounddata.xml': (
        'RoachVile_AttackImpactMelee RoachVile_AttackImpactRanged RoachVile_AttackLaunchMelee '
        'RoachVile_AttackLaunchRanged RoachVile_Explode'
    ),
    'actordata.xml': (
        'HotSSwarmling HotSSwarmlingAttack HotSSwarmlingAttackStart HotSSwarmling_Death '
        'RoachVile RoachVileAttack RoachVileAttackMissile RoachVileAttackStart RoachVileMeleeAttack '
        'RoachVile_Death VileRoachDebuff VileRoachDebuffHeroic VileRoachDebuffStructure '
        'RoachAttackDeathForce RoachAttackExplosionDeathForce RoachMeleeAttackForce02 '
        'RoachMeleeAttackForce03 RoachMeleeAttackLeftBladeForce RoachMeleeAttackRightBladeForce'
    ),
}
DEFENSE_DROP = 'else { kind[n] = "Ultralisk"; }'
GUARD_PICK = '            kind = gf_rmGuardKind(p, gv_rmGuardMade[p]);'
ZD_TRIGGER = 'bool gt_rmZD_Func (bool testConds, bool runActions) {'


def patch_script(data, map_name):
    script = data.decode('utf-8')
    newline = '\r\n' if '\r\n' in script else '\n'
    roll = f'''// 0.26.4: enemy guard and defense-drop strains only (시험값).
const int gv_rmDefVariantChance = {VARIANT_CHANCE};

string gf_rmDefVariant (string kind) {{
    if (kind != "Zergling" && kind != "Roach" && kind != "Hydralisk") {{ return kind; }}
    if (RandomInt(1, 100) > gv_rmDefVariantChance) {{ return kind; }}
'''
    for base in ('Zergling', 'Roach'):
        roll += f'    if (kind == "{base}") {{ return "{VARIANTS[base]}"; }}\n'
    roll += f'    return "{VARIANTS["Hydralisk"]}";\n}}\n\n'
    guard = 'string gf_rmGuardKind (int p, int n) {'
    script = replace_once(script, guard, roll.replace('\n', newline) + guard)
    script = replace_once(script, GUARD_PICK, GUARD_PICK + newline +
                          '            if (PlayerRace(p) == "Zerg") { kind = gf_rmDefVariant(kind); }')

    if map_name == 'TTychus01':
        if ZD_TRIGGER in script:
            raise ValueError(f'Unexpected defense drops in {map_name}')
    else:
        if not re.search(r'gf_rmZDInit\s*\(\);', script):
            raise ValueError(f'Missing defense-drop initialization in {map_name}')
        start = script.index(ZD_TRIGGER)
        end = script.index(newline + '}', start)
        drop = replace_once(script[start:end], DEFENSE_DROP, DEFENSE_DROP + newline +
                            '            kind[n] = gf_rmDefVariant(kind[n]);')
        script = script[:start] + drop + script[end:]
    return script.encode('utf-8')


def port_records(archive, work):
    # Run the normal dependency and reverse-actor discovery against Swarm
    # sources only. Retain its staged combat records, excluding player-only
    # morphs, tech and optional mutations from the defensive roster.
    prefix = 'TRaynor03.SC2Map/'
    for name in archive.namelist():
        if name.startswith(prefix) and (name == prefix + 'mapscript.galaxy'
                or name == prefix + 'objects' or name.endswith('/kokr.sc2data/localizeddata/gamestrings.txt')
                or name.startswith(prefix + DATA) and not name.endswith('/')):
            archive.extract(name, work)
    staged = work / prefix
    run_port = (
        'import port_units as p; '
        'p.COPY_LAYERS = [layer for layer in p.COPY_LAYERS if layer[0].startswith("swarm.")]; '
        'p.main()'
    )
    subprocess.run(
        [sys.executable, '-c', run_port, str(staged), '--liberty-base', '--skip-existing',
         '--drop=MorphZergling|BurrowHotSSwarmling|HotSBurrowVile|ZerglingRespawnDeath|^RoachShield$',
         'HotSSwarmling', 'RoachVile', 'RoachVileAcidSalivaWeapon'],
        cwd=HERE, check=True,
    )
    ported = {}
    for file, ids in RECORDS.items():
        root = ET.parse(staged / DATA / file).getroot()
        by_id = {entry.get('id'): entry for entry in root}
        ported[file] = [by_id[entry_id] for entry_id in ids.split()]
        for entry in ported[file]:
            trim_entry(file, entry)
    validator = ET.Element('CValidatorUnitFilters', id=VILE_TARGET_VALIDATOR)
    ET.SubElement(validator, 'Filters', value=VILE_TARGET_FILTER)
    ported['validatordata.xml'].append(validator)
    return ported


def trim_entry(file, entry):
    entry_id = entry.get('id')
    if file == 'unitdata.xml' and entry_id in VARIANTS.values():
        for node in list(entry):
            if (node.tag in {'Subtitle', 'ShieldArmorName', 'BehaviorArray'}
                    or node.tag == 'AbilArray' and node.get('Link') not in {'stop', 'attack', 'move', 'que1'}):
                entry.remove(node)
        for card in entry.findall('CardLayouts'):
            for button in list(card):
                if button.get('AbilCmd', '').split(',')[0] not in {'stop', 'attack', 'move'}:
                    card.remove(button)
    if file == 'unitdata.xml' and entry_id == 'RoachVileAcidSalivaWeapon':
        ET.SubElement(entry, 'Mover', value=entry_id)
    if entry_id == 'RoachVileAcidSalivaLM':
        entry.find('ValidatorArray').set('value', VILE_TARGET_VALIDATOR)
    if entry_id in ('HotSSwarmlingClaws', 'RoachVileAcidSalivaSet', 'RoachVileMeleeSet'):
        for node in entry.findall('EffectArray'):
            if node.get('value') in {'BileDuctsApplyBehavior', 'ZerglingFrenzy', 'ZerglingSunder'}:
                entry.remove(node)
        if file == 'weapondata.xml':
            ET.SubElement(entry, 'Effect', value=entry_id)
    if file == 'actordata.xml':
        for event in entry.findall('On'):
            terms = event.get('Terms', '')
            if any(token in terms for token in ('Burrowed', 'AbilMorph', 'BurrowSurge', 'UnitHeightUpdate')):
                entry.remove(event)
        if entry_id in ('HotSSwarmling', 'RoachVile', 'RoachVileAttackMissile'):
            ET.SubElement(entry, 'Model', value=entry.get('unitName'))
    if file == 'behaviordata.xml':
        ET.SubElement(entry, 'Name', value='Behavior/Name/RM26_DebilitatingBile')
        ET.SubElement(entry, 'Tooltip', value='Behavior/Tooltip/RM26_DebilitatingBile')


def upgrade_rows():
    # Keep the original HoTS per-level damage, armor and display fields.
    names = set(VARIANTS.values()) | {'HunterKillerBurrowed'}
    effects = {
        'HotSSwarmlingClaws', 'HotSSwarmlingClawsDamage', 'RoachVileMelee', 'RoachVileUMelee',
        'RoachVileAcidSaliva', 'RoachVileAcidSalivaU', 'HunterKillerMelee', 'HunterKillerU',
    }
    for upgrade in ET.parse(SWARM_DATA / 'upgradedata.xml').getroot():
        if not re.fullmatch(r'Zerg(?:MeleeWeapons|MissileWeapons|GroundArmors)Level[123]', upgrade.get('id', '')):
            continue
        rows = [node for node in upgrade if
                node.tag == 'AffectedUnitArray' and node.get('value') in names
                or node.tag == 'EffectArray' and node.get('Reference', '').split(',')[1] in names | effects]
        yield upgrade.get('id'), rows
    for family, ids, bonus in (
        ('Melee', ['HotSSwarmlingClawsDamage'], '0.5'),
        ('Missile', ['RoachVileUMelee', 'RoachVileAcidSalivaU', 'HunterKillerMelee', 'HunterKillerU'], '1'),
    ):
        yield 'RM_EH_Zerg' + family + 'Weapons', [
            ET.Element('EffectArray', Reference=f'Effect,{entry},Amount', Value=bonus) for entry in ids
        ]


def serialize_rows(rows, indentation, newline):
    blocks = []
    for node in rows:
        node = copy.deepcopy(node)
        node.tail = None
        ET.indent(node, space='    ')
        blocks.append(newline.join(indentation + line for line in
                                   ET.tostring(node, encoding='unicode').splitlines()) + newline)
    return ''.join(blocks)


def append_catalog(data, entries):
    text = data.decode('utf-8')
    existing = {(node.tag, node.get('id')) for node in ET.fromstring(text)}
    for entry in entries:
        if entry.get('id') in {'HotSSwarmling', 'RoachVile'} and (entry.tag, entry.get('id')) in existing:
            raise ValueError(f'Variant ID already exists: {entry.tag} {entry.get("id")}')
    entries = [entry for entry in entries if (entry.tag, entry.get('id')) not in existing]
    if not entries:
        return data
    newline = '\r\n' if '\r\n' in text else '\n'
    result = replace_once(text, '</Catalog>', serialize_rows(entries, '    ', newline) + '</Catalog>')
    ET.fromstring(result)
    return result.encode('utf-8')


def patch_upgrades(data):
    text = data.decode('utf-8')
    newline = '\r\n' if '\r\n' in text else '\n'
    new_upgrades = []
    for name, rows in upgrade_rows():
        pattern = re.compile(r'(?m)^    <CUpgrade id="' + name + r'"(?:\s[^>]*?)?(?:/>|>.*?^    </CUpgrade>)', re.S)
        match = pattern.search(text)
        if match:
            upgrade = ET.fromstring(match[0])
            if upgrade.get('id') != name:
                raise ValueError(name)
            existing = {node.get('Reference') or node.get('value') for node in upgrade}
            rows = [node for node in rows if (node.get('Reference') or node.get('value')) not in existing]
            if match[0].endswith('/>'):
                patched = match[0][:-2].rstrip() + '>' + newline
            else:
                patched = match[0].removesuffix('    </CUpgrade>')
            patched += serialize_rows(rows, '        ', newline) + '    </CUpgrade>'
            text = text[:match.start()] + patched + text[match.end():]
        else:
            if name.startswith('RM_EH_'):
                raise ValueError(f'Missing enemy upgrade {name}')
            upgrade = ET.Element('CUpgrade', id=name)
            upgrade.extend(rows)
            new_upgrades.append(upgrade)
    return append_catalog(text.encode('utf-8'), new_upgrades)


def changes(archive, work):
    metadata = archive.read('metadata.txt')
    if b'version=0.26.3' not in metadata.splitlines():
        raise ValueError('Expected 0.26.3')
    yield 'metadata.txt', replace_once(metadata, b'version=0.26.3', b'version=0.26.4')
    records = port_records(archive, work)
    for name in MAPS:
        folder = f'{name}.SC2Map/'
        script = folder + 'mapscript.galaxy'
        yield script, patch_script(archive.read(script), name)
        for file, entries in records.items():
            path = folder + DATA + file
            original = archive.read(path) if path in archive.namelist() else b'<?xml version="1.0" encoding="utf-8"?>\n<Catalog>\n</Catalog>\n'
            yield path, append_catalog(original, entries)
        upgrade = folder + DATA + 'upgradedata.xml'
        yield upgrade, patch_upgrades(archive.read(upgrade))
        for locale in ('kokr', *OTHER_LOCALES):
            path = folder + f'{locale}.sc2data/localizeddata/gamestrings.txt'
            strings = STRINGS if locale == 'kokr' else {key: value.split(' /// ')[1] for key, value in STRINGS.items()}
            yield path, set_lines(archive.read(path), strings)


def build(source, output):
    if output.exists():
        raise FileExistsError(output)
    with zipfile.ZipFile(source) as archive, tempfile.TemporaryDirectory() as work:
        modified = dict(changes(archive, Path(work)))
        with zipfile.ZipFile(output, 'x', zipfile.ZIP_DEFLATED) as result:
            try:
                result.comment = archive.comment
                for info in archive.infolist():
                    data = modified.pop(info.filename, None)
                    result.writestr(copy.copy(info), archive.read(info) if data is None else data)
                for name, data in sorted(modified.items()):
                    result.writestr(name, data)
            except BaseException:
                result.close()
                output.unlink()
                raise
    print(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, nargs='?', default=SCRATCH / 'v0263.zip')
    parser.add_argument('output', type=Path, nargs='?', default=SCRATCH / 'v0264.zip')
    args = parser.parse_args()
    build(args.source, args.output)
