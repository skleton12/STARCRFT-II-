#!/usr/bin/env python3
"""Build CCM 0.26.3 from 0.26.2 with direct Primal support and creeper swoop."""

import argparse
import copy
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

SCRATCH = Path('/tmp/claude-0/-home-user-STARCRFT-II-/'
               'd7576364-813e-517a-b931-9cf4de12ac31/scratchpad')
DATA = 'base.sc2data/gamedata/'
SWOOP = 'RM26_CreeperSwoop'
SWOOP_RANGE = '4'
GROUND = 'Ground,Visible;Self,Player,Ally,Neutral,Missile,Stasis,Dead,Hidden,Invulnerable'
# 시험값: support bundle additions, limited by the existing supply cap.
RAVASAURS = 2
GATED_UNITS = ((6, 'ImpalerDehaka'), (8, 'DehakaPrimalSwarmHost'))
UNITS = ('DehakaRavasaur', 'ImpalerDehaka', 'DehakaPrimalSwarmHost', 'DehakaCreeperFlying')


def replace_once(data, old, new):
    if data.count(old) != 1:
        raise ValueError(f'Expected one occurrence of {old[:140]!r}')
    return data.replace(old, new, 1)


def patch_function(script, signature, edit):
    start = script.index(signature)
    end = script.index('\n}', start) + 2
    return script[:start] + edit(script[start:end]) + script[end:]


def bonus(add, unlock):
    return '\n'.join([
        '        // 0.26.3: direct Primal reinforcements (trial).',
        *[f'        {add}(p,"DehakaRavasaur");' for _ in range(RAVASAURS)],
        *[f'        if ({unlock}({key})) {{ {add}(p,"{unit}"); }}'
          for key, unit in GATED_UNITS],
    ])


def patch_script(original, prefix):
    script = original.replace('\r\n', '\n')
    gf, gv = 'gf_' + prefix, 'gv_' + prefix
    fill = f'{gf}_SupFill(p);'
    additions = bonus(gf + '_SupAdd', gf + '_Unl')
    paid = f'    {gv}_supPaid[p]={gv}_supN[p];'
    script = patch_function(script, f'void {gf}_SupFill (int p)', lambda body:
        replace_once(body, '\n' + paid + '\n',
                     '\n' + paid + '\n    if (directCall) {\n' + additions + '\n    }\n')
        .replace('(int p)', '(int p, bool directCall)', 1))
    script = patch_function(script, f'bool {gf}_CallPay (int p)', lambda body:
        replace_once(body, fill, f'{gf}_SupFill(p,true);'))

    if prefix == 'm25':
        def patch_auto(body):
            cap = f'{gv}_supN[p]'
            old = f'    if ({cap} == 0 || {gf}_Food(p) + food > 120.0) {{ return true; }}'
            new = old + f'''
    if (p == 9) {{
{additions}
        for (; i < {cap}; i += 1) {{
            food += {gf}_UnitFood({gv}_supKind[p][i]);
            if ({gf}_Food(p) + food > 120.0) {{ {cap} = i; break; }}
        }}
    }}'''
            return replace_once(body, old, new)
        script = patch_function(script, 'bool gt_rm25Sup_Func (', patch_auto)
    script = script.replace(fill, f'{gf}_SupFill(p,false);')

    def patch_creeper(body):
        body = replace_once(body, '    unit t;\n', '    unit t;\n    point origin;\n    point target;\n')
        body = replace_once(body, '    if (!runActions)', '    if (!runActions || gv_gameOver || gv_inCinematic)')
        body = replace_once(body, '            if (UnitOrderCount(u) > 0) { continue; }',
                            f'''            if (UnitOrderHasAbil(u, "{SWOOP}")) {{ continue; }}
            origin = UnitGetPosition(u);''')
        start = body.index('            e = UnitGroupAlliance(')
        end = body.index('\n        }', start)
        lookup = body[start:body.index('\n', start)].replace('UnitGetPosition(u)', 'origin')
        return body[:start] + lookup + f'''
            t = UnitGroupClosestToPoint(e, origin);
            if (t == null) {{ continue; }}
            target = UnitGetPosition(t);
            if (DistanceBetweenPoints(origin, target) <= {SWOOP_RANGE}.0) {{
                if (UnitIssueOrder(u, OrderTargetingPoint(AbilityCommand("{SWOOP}", 0), target), c_orderQueueReplace)) {{ continue; }}
            }}
            else if (UnitOrderCount(u) > 0) {{ continue; }}
            if (!UnitIssueOrder(u, OrderTargetingUnit(AbilityCommand("attack", 0), t), c_orderQueueReplace)) {{
                // Pursue a visible target, then replace this order once in swoop range.
                UnitIssueOrder(u, OrderTargetingPoint(AbilityCommand("attack", 0), target), c_orderQueueReplace);
            }}''' + body[end:]

    script = patch_function(script, 'bool gt_rmCreeper_Func (', patch_creeper)
    return script.replace('\n', '\r\n') if '\r\n' in original else script


def catalog_records(text):
    return {el.get('id'): el for el in ET.fromstring(text) if el.get('id')}


def patch_catalog(files):
    units = catalog_records(files['unitdata.xml'])
    actors = catalog_records(files['actordata.xml'])
    for unit in UNITS:
        if units[unit].tag != 'CUnit' or actors[unit].get('unitName') != unit:
            raise ValueError(f'Missing unit data or unit actor for {unit}')
    for actor in ('DehakaRavasaurAttack', 'ImpalerDehakaAttack',
                  'DehakaCreeperEggAAttack', 'DehakaCreeperEggBAttack'):
        if actors[actor].tag != 'CActorAction':
            raise ValueError(f'Missing attack actor {actor}')

    # A DehakaCreeperFlying swoops and detonates. The similar stock morph ability
    # belongs to DehakaLocustFlying and would change this unit into the wrong type.
    files['abildata.xml'] = replace_once(files['abildata.xml'], '</Catalog>', f'''
    <CAbilEffectTarget id="{SWOOP}">
        <Alignment value="Negative" />
        <Effect index="0" value="{SWOOP}FindTarget" />
        <Flags index="IgnoreFacing" value="1" />
        <Range value="{SWOOP_RANGE}" />
        <TargetFilters value="{GROUND}" />
        <CmdButtonArray index="Execute" DefaultButtonFace="DehakaLocustSwoop" />
        <Cost><Cooldown TimeUse="1" /></Cost>
    </CAbilEffectTarget>
</Catalog>''')
    files['effectdata.xml'] = replace_once(files['effectdata.xml'], '</Catalog>', f'''
    <CEffectEnumArea id="{SWOOP}FindTarget">
        <ImpactLocation Value="TargetPoint" />
        <SearchFilters value="{GROUND}" />
        <AreaArray MaxCount="1" Radius="0.25" Effect="DehakaCreeperFlyingSwoopLM" />
        <TargetSorts><SortArray value="TSDistance" /></TargetSorts>
    </CEffectEnumArea>
</Catalog>''')
    # The stock explosion points at a parallel damage entry that the ally upgrades never change.
    files['effectdata.xml'] = replace_once(files['effectdata.xml'],
        'Effect="CreeperExplodeSearchDamage"', 'Effect="DehakaCreeperExplodeSearchDamage"')
    files['unitdata.xml'] = replace_once(files['unitdata.xml'],
        '        <WeaponArray Link="DehakaCreeperSwoop" />',
        f'        <AbilArray Link="{SWOOP}" />\n        <WeaponArray Link="DehakaCreeperSwoop" />')
    marker = 'Terms="WeaponStart.DehakaCreeperSwoop.AttackStart" Send="StatusSet DeathSuicide 1"'
    files['actordata.xml'] = replace_once(files['actordata.xml'], marker,
        'Terms="Effect.DehakaCreeperFlyingSwoopLM.Start; At Caster" Send="StatusSet DeathSuicide 1"')
    for data in files.values():
        ET.fromstring(data)
    return files


def changes(prev):
    metadata = prev.read('metadata.txt')
    if b'version=0.26.2' not in metadata.splitlines():
        raise ValueError('Expected 0.26.2')
    yield 'metadata.txt', replace_once(metadata, b'version=0.26.2', b'version=0.26.3')
    for name in prev.namelist():
        if not name.endswith('.SC2Map/mapscript.galaxy'):
            continue
        script = prev.read(name).decode('utf-8')
        support = re.search(r'^bool gf_(m\w+)_CallPay \(int p\)', script, re.M)
        if not support:
            continue
        folder = name.removesuffix('mapscript.galaxy')
        catalog = {file: prev.read(folder + DATA + file).decode('utf-8')
                   for file in ('unitdata.xml', 'abildata.xml', 'effectdata.xml', 'actordata.xml')}
        if folder == 'TRaynor03.SC2Map/' and not set(UNITS) <= catalog_records(catalog['unitdata.xml']).keys():
            continue
        if 'gt_rmCreeper_Func' not in script or ('"RM5_PrimalSupport"' not in script and support[1] != 'm25'):
            raise ValueError(f'Unexpected support script in {folder}')
        yield name, patch_script(script, support[1]).encode('utf-8')
        for file, data in patch_catalog(catalog).items():
            yield folder + DATA + file, data.encode('utf-8')


def build(source, output):
    if output.exists():
        raise FileExistsError(output)
    with zipfile.ZipFile(source) as prev:
        modified = dict(changes(prev))
        with zipfile.ZipFile(output, 'x') as result:
            try:
                result.comment = prev.comment
                for info in prev.infolist():
                    data = modified.get(info.filename)
                    result.writestr(copy.copy(info), prev.read(info) if data is None else data)
            except BaseException:
                result.close()
                output.unlink()
                raise
    print(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, nargs='?', default=SCRATCH / 'v0262.zip')
    parser.add_argument('output', type=Path, nargs='?', default=SCRATCH / 'v0263.zip')
    args = parser.parse_args()
    build(args.source, args.output)
