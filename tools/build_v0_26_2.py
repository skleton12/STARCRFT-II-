#!/usr/bin/env python3
"""Add TValerian02A (Belly of the Beast) to a 0.26.1 CCM ZIP.

Usage: python3 tools/build_v0_26_2.py <0.26.1 zip> <tvalerian02a folder> <new output zip>
"""
import argparse
import copy
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import build_v0101 as catalog
import build_v035 as locales

HERE = Path(__file__).resolve().parent
MAP = 'TValerian02A.SC2Map'
DONOR = 'TValerian02B.SC2Map/'
DATA = 'base.sc2data/gamedata'
KOREAN = 'kokr.sc2data/localizeddata'
SWAPS = {'Marine': 'RMK_MarineMengsk', 'Firebat': 'RM6_Prometheus', 'Medic': 'MercMedic'}
UPGRADE = re.compile(r'Terran(?:Infantry|Vehicle|Ship)(?:Weapons|Armors)'
                     r'(?:UltraCapacitors|VanadiumPlating)?(?:Level[123])?$')
ACTORS = (
    'RMK_MagrailMunitionInvisibleMissile', 'RMK_MagrailMunition', 'RMK_MagrailMunitionBeam',
    'RMK_MarineMengskAttackSpeedBoostStart', 'RMK_MarineMengskAttackSpeedBoostEnd',
    'RMK_MarineMengskAttackSpeedBoostSound', 'RMK_MarineMengskDeath', 'RM6_PromAttack', 'RM6_PromFlames',
    'RM6_PromStimFX', 'RM6_MultiImpact',
)


def patch_objects(path):
    counts = Counter()

    def swap(match):
        tag = match[0]
        if 'Player="4"' not in tag and 'Player="1"' not in tag:
            return tag
        old = re.search(r'UnitType="([^"]+)"', tag)[1]
        if old not in SWAPS:
            return tag
        counts[old] += 1
        return tag.replace(f'UnitType="{old}"', f'UnitType="{SWAPS[old]}"')

    result = re.sub(r'<ObjectUnit\b[^>]*>', swap, path.read_text('utf-8-sig'))
    if counts != {'Marine': 10, 'Firebat': 2, 'Medic': 2}:
        raise ValueError(f'Unexpected rescue roster: {counts}')
    path.write_text(result, encoding='utf-8')


def patch_script(path, upgrades):
    raw = path.read_bytes().decode('utf-8-sig')
    newline = '\r\n' if '\r\n' in raw else '\n'
    script = raw.replace('\r\n', '\n')

    def replace(old, new, count=1):
        nonlocal script
        if script.count(old) != count:
            raise ValueError(f'Unexpected occurrences of {old}')
        script = script.replace(old, new)

    for old, new in SWAPS.items():
        replace(f'== "{old}"', f'== "{new}"', 5 if old == 'Firebat' else 7)
        replace(f'AddUnitTypeToUnitHelpPanel("{old}"', f'AddUnitTypeToUnitHelpPanel("{new}"')
    replace('void InitMap () {\n    InitLibs();',
            'void InitMap () {\n    AchievementsDisable(1);\n    InitLibs();')
    allow = [f'    TechTreeUnitAllow(gv_p1_USER, "{link}", true);' for link in SWAPS.values()]
    allow.extend(f'    TechTreeAbilityAllow(gv_p1_USER, AbilityCommand("{link}", 0), true);'
                 for link in ("MercMedicHeal", "RMK_MagrailMunitionsMarineMengsk",
                              "RMK_MarineMengskAttackSpeedBoost", "RM6_PromJump", "RM6_PromStim"))
    anchor = '    libCamp_gf_SetTechRestrictionsCallback(TriggerGetCurrent());\n'
    replace(anchor, anchor + '\n'.join(allow) + '\n')
    tech = ['    // The hero mission has no research buildings. Keep the existing upgrade links.',
            '    TechTreeUpgradeAddLevel(gv_p1_USER, "RMK_MarineMengskCombatShield", 1);']
    tech.extend(f'    TechTreeUpgradeAllow(gv_p1_USER, "{link}", true);' for link in upgrades)
    anchor = '    libCamp_gf_PurchaseStorymodeTech();\n'
    replace(anchor, anchor + '\n'.join(tech) + '\n')
    path.write_bytes(script.replace('\n', newline).encode('utf-8'))


def port_catalog(source, target):
    roots = ','.join((*SWAPS.values(), *ACTORS))
    closure = subprocess.run(
        [sys.executable, str(HERE / 'catalog_closure.py'), str(source), roots,
         ','.join(map(str, catalog.BASE)), 'rm', 'reverse=MercMedic',
         'skip=^RMP_|^RMC_Stabilizer|^RM3_Stim|^RM4_MercStimpack$|^SuperStimpackMarine$|^RM6_MultiHitWP$'],
        check=True, capture_output=True, text=True,
    )
    items = defaultdict(set)
    ids = set()
    for line in closure.stdout.splitlines():
        link, files = line.split(' ', 1)
        ids.add(link)
        for filename in files.split(','):
            items[filename].add(link)
    if not set(SWAPS.values()) <= items['unitdata.xml'] or not set(ACTORS) <= items['actordata.xml']:
        raise ValueError('Donor is missing required mercenary records')
    catalog.add_records(target, source, {name: sorted(links) for name, links in items.items()})

    # The closure's record scan can miss a mover following a self-closing record.
    mover = ET.parse(source / 'moverdata.xml').find("./CMoverMissile[@id='WarHoundWeapon']")
    if mover is None:
        raise ValueError('Donor is missing the Magrail missile mover')
    mover_path = target / 'moverdata.xml'
    movers = ET.parse(mover_path).getroot() if mover_path.exists() else ET.Element('Catalog')
    if movers.find("./CMoverMissile[@id='WarHoundWeapon']") is None:
        movers.append(mover)
        ET.indent(movers, space='    ')
        ET.ElementTree(movers).write(mover_path, encoding='utf-8', xml_declaration=True)

    unit = target / 'unitdata.xml'
    data = unit.read_text('utf-8')
    data = re.sub(r'^[ \t]*<LayoutButtons [^\n]*(?:Requirements="RMP_|Requirements="RM3_Stim)[^\n]*\n', '', data, flags=re.M)
    data = re.sub(r'^[ \t]*<AbilArray Link="(?:RM4_MercStimpack|SuperStimpackMarine)" />\n', '', data, flags=re.M)
    unit.write_text(data, encoding='utf-8')

    fixups = {
        'abildata.xml': (' Requirements="RM3_Stim3Use"', ''),
        'effectdata.xml': ('        <EffectArray value="RMC_StabilizerGuardAB" />\n', ''),
        'actordata.xml': ('        <On Terms="Effect.RM6_MultiHitWP.Start; At Target" Send="Create" />\n', ''),
    }
    for name, (old, new) in fixups.items():
        path = target / name
        path.write_text(path.read_text('utf-8').replace(old, new), encoding='utf-8')

    # Keep the donor's effects for catalog records present in this mission.
    # Vehicle and ship upgrades use the existing campaign catalog links.
    donor_upgrades = ET.parse(source / 'upgradedata.xml').getroot()
    available = {(kind, link) for kind, filename in (
        ('Unit', 'unitdata.xml'), ('Weapon', 'weapondata.xml'),
        ('Effect', 'effectdata.xml'), ('Actor', 'actordata.xml'),
    ) for link in items[filename]}
    path = target / 'upgradedata.xml'
    text = path.read_text('utf-8')
    additions = []
    upgrades = set()
    for upgrade in donor_upgrades:
        link = upgrade.get('id', '')
        if not UPGRADE.fullmatch(link):
            continue
        if re.search(r'Level[123]$', link):
            upgrades.add(link)
        effects = [e for e in upgrade.findall('EffectArray')
                   if tuple(e.get('Reference', '').split(',')[:2]) in available]
        if effects:
            record = ET.Element('CUpgrade', id=link)
            record.extend(effects)
            ET.indent(record, space='    ', level=1)
            additions.append('    ' + ET.tostring(record, encoding='unicode') + '\n')
    path.write_text(text.replace('</Catalog>', ''.join(additions) + '</Catalog>'), encoding='utf-8')
    return ids, sorted(upgrades)


def port_locales(source, target, ids):
    strings = catalog.strip_lines((source / KOREAN / 'gamestrings.txt').read_text('utf-8-sig'), ids)
    for key in ('Unit/Name/MercMedic', 'Button/Name/MercMedic'):
        strings[key] = '용병 의무관 /// Mercenary Medic'
    korean = target / KOREAN / 'gamestrings.txt'
    catalog.add_lines(korean, strings)
    result, _ = locales.fix_kokr(korean.read_bytes(), {}, locales.english_sources())
    locales.gate('kokr', result)
    korean.write_bytes(result)
    hotkeys = catalog.strip_lines((source / KOREAN / 'gamehotkeys.txt').read_text('utf-8-sig'), ids)
    for locale in locales.OTHER_LOCALES:
        path = target / f'{locale}.sc2data/localizeddata/gamestrings.txt'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(locales.other_locale(result))
    for locale in ('kokr', *locales.OTHER_LOCALES):
        catalog.add_lines(target / f'{locale}.sc2data/localizeddata/gamehotkeys.txt', hotkeys)


def port(prev, source, target):
    members = [name for name in prev.namelist() if name.startswith(DONOR) and not name.endswith('/')]
    for name in members:
        relative = name.removeprefix(DONOR)
        if relative.startswith(DATA + '/') or relative.startswith(KOREAN + '/'):
            path = source / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(prev.read(name))

    ids, upgrades = port_catalog(source / DATA, target / DATA)
    patch_objects(target / 'objects')
    patch_script(target / 'mapscript.galaxy', upgrades)
    port_locales(source, target, ids)

    # Local asset references plus embedded texture dependencies of the two custom models.
    referenced = set()
    for xml in (target / DATA).glob('*.xml'):
        for path in re.findall(r'"(Assets\\[^"]+)"', xml.read_text('utf-8-sig'), re.I):
            referenced.add(path.replace('\\', '/').lower())
    for name in members:
        relative = name.removeprefix(DONOR)
        if not relative.lower().startswith('assets/'):
            continue
        if relative.lower() in referenced or Path(relative).name.startswith(('Warwolf_', 'Incinerator_', 'IncineratorA_')):
            path = target / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(prev.read(name))


def build(source, original, output):
    if output.exists():
        raise FileExistsError(output)
    with zipfile.ZipFile(source) as prev, tempfile.TemporaryDirectory() as scratch:
        metadata = prev.read('metadata.txt')
        if b'version=0.26.1' not in metadata.splitlines() or any(
            name.startswith(MAP + '/') for name in prev.namelist()
        ):
            raise ValueError('Expected a 0.26.1 ZIP without TValerian02A')
        target = Path(scratch) / MAP
        shutil.copytree(original, target)
        port(prev, Path(scratch) / 'donor', target)
        for path in target.rglob('*.xml'):
            ET.parse(path)
        ET.parse(target / 'objects')
        with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as result:
            try:
                for info in prev.infolist():
                    data = metadata.replace(b'version=0.26.1', b'version=0.26.2') if info.filename == 'metadata.txt' else prev.read(info)
                    result.writestr(copy.copy(info), data)
                for path in sorted(target.rglob('*')):
                    if path.is_file():
                        result.write(path, path.relative_to(scratch).as_posix())
            except BaseException:
                result.close()
                output.unlink()
                raise
    print(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('original', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    build(args.source, args.original, args.output)
