#!/usr/bin/env python3
"""Port the 0.25.5 Haven's Fall mod layer to Shatter the Sky and build CCM 0.26.1.

Usage: python3 tools/build_v0_26_1.py <0.25.5 zip> <tvalerian02b folder> <new output zip>
"""
import argparse, copy, math, re, sys, zipfile
import xml.etree.ElementTree as E
from importlib import import_module
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v035 as V35
import build_v0514 as V514
import build_v051 as V51
from build_v041 import merge
from build_v051 import sub1, set_strings
from build_v0627 import UPT
from build_v0111 import blocks, ENV, GD, KO
from build_v0121 import inits_of

OLD, NEW = b'version=0.25.5', b'version=0.26.1'
SRC, DST = 'THanson03B.SC2Map/', 'TValerian02B.SC2Map/'
CC = (173.5, 155.5)
ALLIES = [(8, b'Prot', '정화자', 'Purifiers'), (9, b'Zerg', '원시저그', 'Primal Zerg')]
NAMES = {f'MapInfo/Player{index:02d}/Name': (ko, en)
         for index, (_, _, ko, en) in enumerate(ALLIES, 12)}
MOVE = {8: 12, 9: 13}
ENEMIES = (3, 4, 5, 6, 7, 10)
# 시험값: main mineral and gas capacity and two successive wave multipliers.
RESOURCE_TYPES = {
    'MineralField': ('RichMineralField', 1500, 6, 5),
    'VespeneGeyser': ('RichVespeneGeyser', 2500, 2, 1),
    'Refinery': ('RefineryRich', 2500, 2, 1),
}
WAVE_MULTIPLIERS = (1.5, 1.25)
PORT25 = import_module('build_v0_25_1')
RICH25 = import_module('build_v0_25_2')


def rename(t):
    return re.sub(r'\b(g[vft])_m21b_', r'\1_m26_', t)


def adapt(t):
    t = rename(t)
    t = re.sub(r'// Mission 21B = THanson03B[^\n]*\n[^\n]*\n[^\n]*',
               '// Mission 26 = TValerian02B. Allies 8/9, enemies 3-7/10. Original 8/9 moved to 12/13.\n'
               '// Trial coordinates and timings: docs/missions/26_shatter_the_sky.md.', t)
    t = sub1(t, '    return ((p>=2 && p<=4) || p==7 || p==10);', '    return ((p>=3 && p<=7) || p==10);')
    t = sub1(t, 'Point(31.5,131.5)', f'Point({CC[0]},{CC[1]})', 4)
    t = sub1(t, 'rally=Point(44.0,126.0);', 'rally=Point(166.0,151.0);')
    t = sub1(t, 'rally=Point(44.0,129.0);', 'rally=Point(169.0,151.0);')
    t = sub1(t, 'Point(43.5,127.0)', 'Point(167.5,151.0)')
    t = sub1(t, 'Point(42.5+1.0*i,127.0)', 'Point(166.5+1.0*i,151.0)')
    t = sub1(t, 'Point(41.5,128.0)', 'Point(165.5,152.0)')
    t = sub1(t, '    gf_rmEnemyFastProd(2,4);\n    gf_rmEnemyFastProd(7,7);',
             '    gf_rmEnemyFastProd(3,7);')
    t = sub1(t, '        for (p=1;p<=11;p+=1) {\n            if (p!=ally) {',
             '        for (p=1;p<=13;p+=1) {\n            if (p!=ally) {')
    t = sub1(t, 'else if (p==1 || (p>=8 && p<=9))',
             'else if (p==1 || (p>=8 && p<=9) || p==13)')
    t = sub1(t, 'UnitGroupAlliance(2,c_unitAllianceEnemy,', 'UnitGroupAlliance(3,c_unitAllianceEnemy,')
    t = sub1(t, '// Bases = the Zerg (2, 3, 5) town halls at the start.',
             '// Bases = original enemy town halls alive at the start.')
    t = sub1(t, 'unit[8] gv_m26_zBase;\nbool[8] gv_m26_zDown;',
             'unit[16] gv_m26_zBase;\nbool[16] gv_m26_zDown;')
    t = sub1(t, 'gv_m26_zBaseN<8', 'gv_m26_zBaseN<16')
    t = sub1(t, 'const fixed gv_rmZDCD = 20.0;  // 0.21.2: 20 s (user 2026-12-06)',
             'const fixed gv_rmZDCD = 30.0;  // Trial, same as TValerian01')
    t = sub1(t, '    gf_rmZergBuff(2);\n    gf_rmZergBuff(3);\n    gf_rmZergBuff(4);\n    gf_rmZergBuff(7);\n    gf_rmZergBuff(10);',
             '\n'.join(f'    gf_rmZergBuff({p});' for p in ENEMIES))
    # The donor no longer uses these locals after its support and enemy-rule revisions.
    t = sub1(t, '    unitgroup ready;\n', '')
    t = sub1(t, '    int need;\n    fixed food;\n', '    int need;\n')
    t = sub1(t, '    int b = gv_rmZergBuffPercent+libNtve_gf_DifficultyValueInt(-5,0,5,15);\n', '')
    t = sub1(t, '    point h;\n    point s;\n', '    point s;\n')
    t = sub1(t, 'bool gt_m26_Tick_Func (bool testConds,bool runActions) {\n    int gates;\n',
             'bool gt_m26_Tick_Func (bool testConds,bool runActions) {\n')
    t = sub1(t, 'bool gt_m26_Arrive_Func (bool testConds,bool runActions) {\n    actor fx;\n    actor pod;\n    int i;\n',
             'bool gt_m26_Arrive_Func (bool testConds,bool runActions) {\n')
    return t


def waves(t):
    def up(match):
        counts = []
        for count in match[1].split(', '):
            scaled = int(count)
            for factor in WAVE_MULTIPLIERS:
                scaled = math.ceil(scaled * factor)
            counts.append(str(scaled))
        return 'gf_rmWave4(' + ', '.join(counts) + ', "'

    t, count = re.subn(r'AIAttackWaveAddUnits4\((\d+(?:, \d+){3}), "', up, t)
    assert count == 77 and 'AIAttackWaveAddUnits4(' not in t, count
    return t


def script(raw, mod):
    mod = mod.replace('\r\n', '\n')
    a, b, c, _ = blocks(mod)
    inits = rename(inits_of(mod))
    assert 'gf_rmLabInit();' in inits and 'gf_rm24BCInit();' in inits
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    for name, slot in [('P08_MUTALISK_TOWERS', 8), ('P09_HORNER', 9)]:
        t = sub1(t, f'const int gv_pLAYER_{name} = {slot};',
                 f'const int gv_pLAYER_{name} = {MOVE[slot]};')
    t = waves(t)
    for kind in ('H', 'I'):
        begin = t.index(f'bool gt_StartUpgrades{kind}_Func (')
        end = t.index('\n}\n', begin)
        upgrades, count = re.subn(r'Wait\((\d+\.0), c_timeAI\);',
                                 lambda match: f'Wait({match[1]} * {UPT}, c_timeAI);', t[begin:end])
        assert count, kind
        t = t[:begin] + upgrades + t[end:]
    marker = '\n// @@RM_SPLIT@@\n'
    a, b, c = adapt(marker.join((a, b, c))).split(marker)
    inc = 'include "TriggerLibs/CampaignLib"\n'
    t = sub1(t, inc, inc + a)
    t = sub1(t, 'void InitGlobals () {', b + 'void InitGlobals () {')
    init = 'bool gt_Initialization_Func (bool testConds, bool runActions) {'
    t = sub1(t, init, PORT25.free_block(mod) + init)
    load = '    libCamp_gf_LoadCampaignData(libCamp_ge_MapID_MapTValerian02B);\n'
    t = sub1(t, load, load + '    gf_rmFreeMercContracts();\n'
             '    TriggerExecute(TriggerCreate("gt_rmAdvCon_Func"), false, false);\n'
             '    TriggerExecute(TriggerCreate("gt_rmRefHelp_Func"), false, false);\n')
    tech = '    libCamp_gf_PurchaseStorymodeTech();\n'
    t = sub1(t, tech, tech + '    gf_m26_Init();\n')
    ai = '    AICampaignStart(gv_pLAYER_P03_ZERG_BR);\n'
    t = sub1(t, ai, '    // One AI tier up before the original campaign AI starts.\n'
             + ''.join(f'    gf_rmAIUp({p});\n' for p in ENEMIES) + ai)
    start = '    Wait(4.0, c_timeReal);\n    TriggerExecute(gt_ObjectiveDestroyCoolantTowersCreateQ'
    t = sub1(t, start, '    gf_m26_Start();\n    gf_m26_Mercs();\n' + start)
    victory = '    gv_victoryHiddenUnitGroup = UnitGroup(null, gv_pLAYER_P01_USER, RegionEntireMap(), UnitFilter(0, 0, 0, 0), 0);\n'
    t = sub1(t, victory, victory + ''.join(
        f'    UnitGroupAddUnitGroup(gv_victoryHiddenUnitGroup, UnitGroup(null, {p}, RegionEntireMap(), UnitFilter(0, 0, 0, 0), 0));\n'
        for p, *_ in ALLIES))
    # Apply the original platform destruction to allied units on the same platform.
    area = '    autoB2BCA71E_g = UnitGroup(null, gv_pLAYER_P01_USER, lv_pickedArea, UnitFilter(0, 0, (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32))), 0);\n'
    t = sub1(t, area, area + ''.join(
        f'    UnitGroupAddUnitGroup(autoB2BCA71E_g, UnitGroup(null, {p}, lv_pickedArea, UnitFilter(0, 0, (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32))), 0));\n'
        for p, *_ in ALLIES))
    t = sub1(t, 'void InitMap () {\n', c + 'void InitMap () {\n')
    t = sub1(t, 'void InitMap () {\n    InitLibs();\n    InitGlobals();\n    InitTriggers();\n}',
             'void InitMap () {\n    InitLibs();\n'
             '    TriggerAddEventTimePeriodic(TriggerCreate("gt_rmDefBoost_Func"), 2.0, c_timeGame);\n'
             '    AchievementsDisable(1);\n    InitGlobals();\n    InitTriggers();\n' + inits + '}')
    assert '_m21b_' not in t and 'gf_m26_CallUI();' in t
    return RICH25.script(t.replace('\n', '\r\n').encode('utf-8'), mod.encode('utf-8'))


def objects(data):
    root = E.fromstring(data)
    counts = dict.fromkeys(RESOURCE_TYPES, 0)
    moved = 0
    for el in root.iter('ObjectUnit'):
        owner = int(el.get('Player', '0'))
        assert owner not in MOVE.values(), el.get('Id')
        if owner in MOVE:
            el.set('Player', str(MOVE[owner]))
            moved += 1
        kind = el.get('UnitType')
        if kind not in RESOURCE_TYPES:
            continue
        x, y = (float(value) for value in el.get('Position').split(',')[:2])
        if math.hypot(x - CC[0], y - CC[1]) > 16:
            continue
        rich, default, numerator, denominator = RESOURCE_TYPES[kind]
        el.set('UnitType', rich)
        el.set('Resources', str(int(el.get('Resources') or default) * numerator // denominator))
        for resource in el.findall('Resources'):
            resource.set('Value', str(int(resource.get('Value')) * numerator // denominator))
        counts[kind] += 1
    assert tuple(counts.values()) == (7, 1, 1) and moved == 22, (counts, moved)
    return E.tostring(root, encoding='utf-8', xml_declaration=True)


def mapinfo(d):
    shift = d.index(b'\x01\x01\x00\x00\x00', 0x90) - 0xa2
    co = 0x87 + shift
    count = int.from_bytes(d[co:co + 4], 'little')
    pos = 0xa2 + shift
    out = bytearray(d)
    seen = []
    for _ in range(1, count):
        seen.append(out[pos])
        if out[pos] in MOVE: out[pos] = MOVE[out[pos]]
        pos = d.index(0, pos + 26) + 1
    assert seen == list(range(1, 12)), seen
    saved = V51.ALLIES; V51.ALLIES = ALLIES
    try: return V51.mapinfo(bytes(out))
    finally: V51.ALLIES = saved


def strings(orig, mod, orig_src_keys):
    text = orig.decode('utf-8-sig').replace('\r\n', '\n').rstrip('\n')
    have = {l.split('=', 1)[0] for l in text.split('\n') if '=' in l}
    add = {}
    for line in mod.decode('utf-8-sig').replace('\r\n', '\n').split('\n'):
        if '=' not in line: continue
        k, v = line.split('=', 1)
        if k in have or k in orig_src_keys or k.startswith('MapInfo/') or k.startswith('Param/Value/RM12_') or k.startswith('Param/Value/RM15_'): continue
        add[k] = v
    out = (text + '\n' + '\n'.join(f'{k}={v}' for k, v in add.items()) + '\n').replace('\n', '\r\n').encode('utf-8')
    return set_strings(out, {k: f'{ko} /// {en}' for k, (ko, en) in NAMES.items()})


def port(files_prev, folder):
    orig = {str(p.relative_to(folder)).replace('\\', '/'): p.read_bytes() for p in folder.rglob('*') if p.is_file()}
    assert 't3texturemasks' in orig, len(orig)
    files = dict(orig)
    mod = {n[len(SRC):]: d for n, d in files_prev.items() if n.startswith(SRC)}
    osrc = HERE.parent / 'maps/original_wol/thanson03b'
    for rel, data in mod.items():
        low = rel.lower()
        if low.startswith('assets/'):
            files[rel] = data
        elif low.startswith(GD) and rel not in ENV:
            files[rel] = merge(data, orig[rel]) if rel in orig else data
        elif low.endswith('gamehotkeys.txt'):
            files[rel] = data
    osk = {l.split('=', 1)[0] for l in (osrc / KO).read_text(encoding='utf-8-sig').splitlines() if '=' in l}
    files[KO] = strings(orig[KO], mod[KO], osk)
    files['objects'] = objects(files['objects'])
    files['mapinfo'] = mapinfo(files['mapinfo'])
    saved = V514.NAMES
    V514.NAMES = NAMES
    try: files['documentheader'] = V514.set_header(files['documentheader'])
    finally: V514.NAMES = saved
    files['mapscript.galaxy'] = script(files['mapscript.galaxy'], mod['mapscript.galaxy'].decode('utf-8-sig'))
    for name, data in orig.items():
        if name.startswith('t3') or name in ('triggers', 'regions', 'paintedpathinglayer', 'documentinfo', 'minimap.tga'):
            assert files[name] == data, name
    return {DST + k: v for k, v in files.items()}


def build(source, folder, output):
    if output.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(source) as prev:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt').splitlines()
        assert not any(n.startswith(DST) for n in prev.namelist())
        files = {k: prev.read(k) for k in prev.namelist()}
        files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
        changed = {'metadata.txt'}
        new = port(files, folder)
        files.update(new)
        ko = files[DST + KO]
        V35.gate('kokr', ko)
        for loc in V35.OTHER_LOCALES:
            files[f'{DST}{loc}.sc2data/localizeddata/gamestrings.txt'] = V35.other_locale(ko)
            new[f'{DST}{loc}.sc2data/localizeddata/gamestrings.txt'] = files[f'{DST}{loc}.sc2data/localizeddata/gamestrings.txt']
        for name, data in new.items():
            if name.endswith('.xml') or name.endswith('/objects'): E.fromstring(data)
        out_zip = zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6)
        try:
            with out_zip as out:
                for info in prev.infolist():
                    out.writestr(copy.copy(info), files[info.filename], compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
                for name in sorted(new):
                    zi = zipfile.ZipInfo(name, date_time=(2026, 12, 9, 0, 0, 0))
                    zi.external_attr = 0o644 << 16; zi.compress_type = zipfile.ZIP_DEFLATED
                    out.writestr(zi, files[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
            with zipfile.ZipFile(output) as out:
                assert out.testzip() is None and len(out.namelist()) == len(set(out.namelist()))
                for n in prev.namelist():
                    if n not in changed: assert out.read(n) == prev.read(n), n
        except BaseException:
            output.unlink(missing_ok=True); raise
    print(output, len(new), 'TValerian02B files')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path); p.add_argument('folder', type=Path); p.add_argument('output', type=Path)
    a = p.parse_args(); build(a.source, a.folder, a.output)
