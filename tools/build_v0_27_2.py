"""0.27.2: restore and use the Primal ally's co-op burrow morphs."""
import argparse
import copy
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from build_v0_26_3 import DATA, SCRATCH, patch_function, replace_once

ROOT = Path(__file__).resolve().parents[1]
COOP = ROOT / 'source/starcoop/starcoop.sc2mod/base.sc2data/gamedata'
LOCALES = 'kokr enus dede eses esmx frfr itit plpl ptbr ruru zhcn zhtw'.split()
PLAYER_RECORD = rb'([\x01-\x0f])[\x01-\x03]\x00\x00\x00.{4}(?:Terr|Zerg|Prot|Neut)'
COMBAT = re.compile(r'Dehaka(?:Zergling|Roach|Hydralisk|Ravasaur|Ultralisk|(?:Primal)?SwarmHost)(?:Level[23])?|ImpalerDehaka')
ALLY_ORDERS = re.compile(
    r'gf_(?:m\w+_Attack|os_Attack|rmSupGuard)|'
    r'gt_(?:m\w+_Ping_Func|rm_Ally(?:Follow|Ping)_Func|rmSupAI_Func)'
)
STRINGS = {
    'Button/Name/BurrowDown': ('잠복', 'Burrow'),
    'Button/Name/BurrowUp': ('잠복 해제', 'Unburrow'),
    'Button/Tooltip/BurrowDown': (
        '땅속에 숨습니다. 적 탐지기가 잠복한 유닛을 드러낼 수 있습니다.',
        'Burrows underground. Enemy detectors can reveal burrowed units.',
    ),
    'Button/Tooltip/BurrowUp': ('지상으로 올라옵니다.', 'Returns to the surface.'),
}

ORDER_GUARD = '''
// 0.27.2: keep recovering units in the army and supply counts.
bool gf_rmBurrowResting (unit u) {
    return u != null && UnitGetOwner(u) == @PLAYER@ && UnitGetCustomValue(u, 23) > 0.0;
}
'''

SINGLE_ORDER = '''
bool gf_rmBurrowAllyOrder (unit u, order o, int queue) {
    if (gf_rmBurrowResting(u)) { return false; }
    return UnitIssueOrder(u, o, queue);
}
'''

GROUP_ORDER = '''
bool gf_rmBurrowAllyGroupOrder (unitgroup g, order o, int queue) {
    unitgroup ready = UnitGroupEmpty();
    int i;
    unit u;
    for (i = UnitGroupCount(g, c_unitCountAll); i > 0; i -= 1) {
        u = UnitGroupUnit(g, i);
        if (!gf_rmBurrowResting(u)) { UnitGroupAdd(ready, u); }
    }
    return UnitGroupIssueOrder(ready, o, queue);
}
'''

TICK = '''
// 0.27.2 시험값: 1 s checks, 35% / 90% life, radius 3, 20 s rest.
// Slot 23: 1 while burrowing, then the rest deadline, then a negative retry time.
bool gt_rmBurrow_Func (bool testConds, bool runActions) {
    unitgroup army;
    unit u;
    string kind;
    string down;
    string up;
    fixed life;
    fixed until;
    fixed now = GameGetMissionTime();
    int i;
    if (!runActions || gv_gameOver || gv_inCinematic) { return true; }
    army = UnitGroup(null, @PLAYER@, RegionEntireMap(), UnitFilter(0, 0, 0, 0), 0);
    for (i = UnitGroupCount(army, c_unitCountAll); i > 0; i -= 1) {
        u = UnitGroupUnit(army, i);
        if (!UnitIsAlive(u) || UnitTestState(u, c_unitStateInsideTransport)
            || UnitTestState(u, c_unitStateHidden) || UnitTestState(u, c_unitStateInStasis)
            || UnitTestState(u, c_unitStatePaused)) { continue; }
        kind = UnitGetType(u);
        down = "";
        up = "";
@MORPHS@
        if (down == "" && up == "") { continue; }
        life = UnitGetPropertyFixed(u, c_unitPropLifePercent, c_unitPropCurrent);
        until = UnitGetCustomValue(u, 23);
        if (up != "") {
            if (until <= 1.0) {
                until = now + 20.0;
                UnitSetCustomValue(u, 23, until);
            }
            if ((life >= 90.0 || now >= until) && !UnitOrderHasAbil(u, up)) {
                UnitIssueOrder(u, Order(AbilityCommand(up, 0)), c_orderQueueReplace);
            }
            continue;
        }
        if (UnitOrderHasAbil(u, down)) { continue; }
        if (until > 0.0) {
            // A short retry delay lets the normal army tick reissue orders.
            UnitSetCustomValue(u, 23, -(now + 5.0));
            continue;
        }
        if (now < -until || life >= 35.0 || UnitOrderCount(u) > 0) { continue; }
        if (UnitGroupCount(UnitGroupAlliance(@PLAYER@, c_unitAllianceEnemy,
            RegionCircle(UnitGetPosition(u), 3.0),
            UnitFilter(0, 0, (1 << c_targetFilterMissile),
                (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32))), 1),
            c_unitCountAlive) > 0) { continue; }
        if (UnitIssueOrder(u, Order(AbilityCommand(down, 0)), c_orderQueueReplace)) {
            UnitSetCustomValue(u, 23, 1.0);
        }
    }
    return true;
}

void gf_rmBurrowInit () {
    trigger t = TriggerCreate("gt_rmBurrow_Func");
    if (TechTreeUpgradeCount(@PLAYER@, "Burrow", c_techCountCompleteOnly) == 0) {
        TechTreeUpgradeAddLevel(@PLAYER@, "Burrow", 1);
    }
    TriggerAddEventTimePeriodic(t, 1.0, c_timeGame);
}

'''


def records(data):
    return {el.get('id'): el for el in ET.fromstring(data) if el.get('id')}


def record(data, tag, key):
    pattern = rf'^[ \t]*<{tag} id="{key}"[^\n]*>.*?^[ \t]*</{tag}>'
    matches = re.findall(pattern, data, re.M | re.S)
    if len(matches) != 1:
        raise ValueError(f'Expected one {tag} record for {key}')
    return matches[0]


def find_morph(unit, abilities, target, coop):
    for link in unit.findall('AbilArray'):
        key = link.get('Link')
        for catalog in (abilities, coop):
            ability = catalog.get(key)
            if ability is None or ability.tag != 'CAbilMorph':
                continue
            info = ability.find('InfoArray')
            if info is not None and info.get('Unit') == target:
                return key
    raise ValueError(f'Missing burrow morph on {unit.get("id")}')


def audit_and_patch_catalog(files, coop):
    units = records(files['unitdata.xml'])
    abilities = records(files['abildata.xml'])
    actors = records(files['actordata.xml'])
    morphs = []
    for kind, unit in units.items():
        if not COMBAT.fullmatch(kind):
            continue
        buried = kind + 'Burrowed'
        down = find_morph(unit, abilities, buried, coop)
        up = find_morph(units[buried], abilities, kind, coop)
        for form, ability in ((kind, down), (buried, up)):
            if ability not in abilities or ability not in coop:
                raise ValueError(f'Missing co-op ability {ability}')
            if not any(button.get('AbilCmd') == ability + ',Execute'
                       for button in units[form].iter('LayoutButtons')):
                raise ValueError(f'Missing command-card entry for {form}')
        if kind != 'DehakaRoach' and not any(
            f'UnitBirth.{buried}' == event.get('Terms')
            for event in actors[kind].findall('On')
        ):
            raise ValueError(f'Missing actor for {buried}')
        morphs.append((kind, buried, down, up))
        # The script sets the recovery window. Disable the stock proximity
        # autocast that could otherwise interrupt a recovering unit.
        old = record(files['abildata.xml'], 'CAbilMorph', up)
        new, count = re.subn(r'^( +<Flags index="AutoCast" value=")1(" />)$', r'\g<1>0\2', old, flags=re.M)
        if count:
            files['abildata.xml'] = replace_once(files['abildata.xml'], old, new)
        # Morphing changes the catalog flags. Carry an existing command
        # restriction to the buried form as well.
        flags = {flag.get('index'): flag.get('value') for flag in unit.findall('FlagArray')}
        if flags.get('Uncommandable') == '1' and not any(
            flag.get('index') == 'Uncommandable' for flag in units[buried].findall('FlagArray')
        ):
            old = record(files['unitdata.xml'], 'CUnit', buried)
            new = replace_once(old, '    </CUnit>',
                               '        <FlagArray index="Uncommandable" value="1" />\n    </CUnit>')
            files['unitdata.xml'] = replace_once(files['unitdata.xml'], old, new)
    actor_data = files['actordata.xml']
    if 'DehakaRoach' in units and 'DehakaRoach' not in actors:
        # Co-op has no CActorUnit for the legacy roach. Reuse the Level 2
        # Primal roach model and bind that actor's morph events to the legacy pair.
        actor = record(actor_data, 'CActorUnit', 'DehakaRoachLevel2')
        actor = actor.replace('DehakaRoachLevel2', 'DehakaRoach')
        actor_data = replace_once(actor_data, '</Catalog>', f'{actor}\n</Catalog>')
    for kind, typo in [('ImpalerDehaka', 'ImpalerBurrowed'), ('DehakaRavasaur', 'RavasaurBurrowed')]:
        if kind not in units:
            continue
        old = record(actor_data, 'CActorUnit', kind)
        new, count = re.subn(rf'(Morph(?:To|From) ){typo}(?=[;"])',
                             rf'\g<1>{kind}Burrowed', old)
        if count != {'ImpalerDehaka': 3, 'DehakaRavasaur': 1}[kind]:
            raise ValueError(f'Unexpected burrow actor events for {kind}')
        actor_data = replace_once(actor_data, old, new)
    files['actordata.xml'] = actor_data
    for data in files.values():
        ET.fromstring(data)
    return morphs


def patch_script(original, player, morphs, map_name):
    script = original.replace('\r\n', '\n')
    if re.search(r'Unit(?:Get|Set)CustomValue\([^,]+,\s*23\b', script):
        raise ValueError(f'{map_name} already uses custom value 23')

    if map_name == 'TRaynor03':
        # This one army selector enumerates types instead of counting supply.
        def include_buried(body):
            for kind, buried, _, _ in morphs:
                marker = f't=="{kind}"'
                if marker in body:
                    body = replace_once(body, marker, f'{marker} || t=="{buried}"')
            return body

        script = patch_function(script, 'unitgroup gf_m3_Army (', include_buried)

    def guard_orders(match):
        name = match[1]
        if name == 'gf_rmStuck':
            marker = '    if (UnitOrderCount(u) == 0)'
            return replace_once(match[0], marker, '    if (gf_rmBurrowResting(u)) { return false; }\n' + marker)
        if name == 'gt_rmTr_Func':
            # Check both the scout for stranded units and the final load targets.
            pattern = r'^([ ]+)(if \(!UnitFilterMatch\(u, p, UnitFilter\(\(1 << c_targetFilterGround)'
            new, count = re.subn(pattern, r'\1if (gf_rmBurrowResting(u)) { continue; }\n\1\2',
                                  match[0], flags=re.M)
            if count != 2:
                raise ValueError(f'{map_name}: unexpected transport selection')
            return new
        if ALLY_ORDERS.fullmatch(name):
            return (match[0].replace('UnitIssueOrder(', 'gf_rmBurrowAllyOrder(')
                    .replace('UnitGroupIssueOrder(', 'gf_rmBurrowAllyGroupOrder('))
        return match[0]

    script = re.sub(r'^\w+ (\w+) \([^\n]*\) \{\n.*?^\}', guard_orders, script, flags=re.M | re.S)
    helpers = ORDER_GUARD
    if 'gf_rmBurrowAllyOrder(' in script:
        helpers += SINGLE_ORDER
    if 'gf_rmBurrowAllyGroupOrder(' in script:
        helpers += GROUP_ORDER
    marker = 'void InitLibs () {'
    script = replace_once(script, marker, helpers.replace('@PLAYER@', str(player)) + '\n' + marker)
    marker = 'void InitMap () {'
    cases = []
    for kind, buried, down, up in morphs:
        cases.append(f'        if (kind == "{kind}") {{ down = "{down}"; }}')
        cases.append(f'        if (kind == "{buried}") {{ up = "{up}"; }}')
    cases = [cases[0], *(line.replace('        if', '        else if', 1) for line in cases[1:])]
    tick = TICK.replace('@MORPHS@', '\n'.join(cases)).replace('@PLAYER@', str(player))
    script = replace_once(script, marker, tick + marker)
    script = replace_once(script, '    InitTriggers();', '    InitTriggers();\n    gf_rmBurrowInit();')
    return script.replace('\n', '\r\n') if '\r\n' in original else script


def localize(original, strings):
    newline = '\r\n' if '\r\n' in original else '\n'
    lines = original.splitlines(keepends=True)
    for key, value in strings.items():
        matching = [i for i, line in enumerate(lines) if line.lstrip('\ufeff').startswith(key + '=')]
        if len(matching) > 1:
            raise ValueError(f'Duplicate string key {key}')
        if matching:
            continue  # Preserve existing mission-local translations.
        if lines and not lines[-1].endswith(('\n', '\r')):
            lines[-1] += newline
        lines.append(f'{key}={value}{newline}')
    return ''.join(lines)


def primal_player(archive, folder, korean):
    if folder == 'TTosh03A.SC2Map/':
        if 'Param/Value/RM10_Sup9=' not in korean:
            raise ValueError('Missing player 9 outpost support')
        return 9
    indices = re.findall(r'^MapInfo/Player(\d+)/Name=원시저그 ///', korean, re.M)
    if not indices:
        return None
    slots = [match[0] for match in re.findall(PLAYER_RECORD, archive.read(folder + 'mapinfo'), re.S)]
    wanted = {'TRaynor03.SC2Map/': 11, 'TZeratul04.SC2Map/': 12}.get(folder, 9)
    if wanted not in [slots[int(index) - 1] for index in indices if 0 < int(index) <= len(slots)]:
        raise ValueError(f'{folder}: unexpected Primal ally slot')
    return wanted


def changes(archive):
    metadata = archive.read('metadata.txt')
    if b'version=0.27.1' not in metadata.splitlines():
        raise ValueError('Expected 0.27.1')
    yield 'metadata.txt', replace_once(metadata, b'version=0.27.1', b'version=0.27.2')
    coop = records((COOP / 'abildata.xml').read_bytes())
    for name in archive.namelist():
        if not name.endswith('.SC2Map/mapscript.galaxy'):
            continue
        folder = name.removesuffix('mapscript.galaxy')
        local = '.sc2data/localizeddata/gamestrings.txt'
        korean = archive.read(folder + 'kokr' + local).decode('utf-8')
        player = primal_player(archive, folder, korean)
        if player is None:
            continue
        files = {file: archive.read(folder + DATA + file).decode('utf-8')
                 for file in ('unitdata.xml', 'abildata.xml', 'actordata.xml')}
        before = files.copy()
        morphs = audit_and_patch_catalog(files, coop)
        if not morphs:
            continue
        print(f'{folder[:-8]} player {player}: {", ".join(pair[0] for pair in morphs)}')
        script = archive.read(name).decode('utf-8')
        yield name, patch_script(script, player, morphs, folder.removesuffix('.SC2Map/')).encode('utf-8')
        for file, data in files.items():
            if data != before[file]:
                yield folder + DATA + file, data.encode('utf-8')
        names = dict(STRINGS)
        korean_strings = dict(line.split('=', 1) for line in korean.splitlines() if '=' in line)
        for kind, buried, _, _ in morphs:
            buried_key = f'Unit/Name/{buried}'
            name_key = f'Unit/Name/{kind}'
            if buried_key not in korean_strings and name_key in korean_strings:
                ko, en = korean_strings[name_key].split(' /// ', 1)
                names[buried_key] = (ko, en)
        hotkeys = {'Button/Hotkey/BurrowDown': 'R', 'Button/Hotkey/BurrowUp': 'R'}
        if any(kind == 'DehakaSwarmHost' for kind, *_ in morphs):
            hotkeys.update({'Button/Hotkey/SwarmHostBurrowDown': 'R',
                            'Button/Hotkey/SwarmHostBurrowUp': 'R'})
        for locale in LOCALES:
            path = folder + locale + local
            original = archive.read(path).decode('utf-8')
            strings = {key: f'{ko} /// {en}' if locale == 'kokr' else en
                       for key, (ko, en) in names.items()}
            data = localize(original, strings)
            if data != original:
                yield path, data.encode('utf-8')
            hotkey_path = path.replace('gamestrings.txt', 'gamehotkeys.txt')
            original = archive.read(hotkey_path).decode('utf-8')
            data = localize(original, hotkeys)
            if data != original:
                yield hotkey_path, data.encode('utf-8')


def build(source, output):
    with zipfile.ZipFile(source) as archive:
        modified = dict(changes(archive))
        with zipfile.ZipFile(output, 'x') as result:
            try:
                result.comment = archive.comment
                for info in archive.infolist():
                    data = modified.get(info.filename)
                    result.writestr(copy.copy(info), archive.read(info) if data is None else data)
            except BaseException:
                result.close()
                output.unlink()
                raise
    print(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, nargs='?', default=SCRATCH / 'v0271.zip')
    parser.add_argument('output', type=Path, nargs='?', default=SCRATCH / 'v0272.zip')
    args = parser.parse_args()
    build(args.source, args.output)
