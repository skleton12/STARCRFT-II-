#!/usr/bin/env python3
"""0.22.4 -> 0.23.1: 티폰 — 공허의 나락(TTychus05, Maw of the Void) 추가 (사용자 2026-12-06 "티폰 행성 까지 하자").

원본: maps/original_wol/ttychus05 (사용자 드라이브의 블리자드 캠페인 추출본). 지형·경로·장식물·지역·트리거 데이터는 원본 그대로.
공통 묶음은 초신성(TTychus04, 0.22.4)의 모드 층을 옮긴다 (gf_m22_* -> gf_m23_*).
공허의 나락 맞춤:
  - 원본 플레이어: 1 레이너, 2·3·4 탈다림 수호자(적), 5 젤나가 세계함(레이너의 적, 균열 발생기), 6 발레리안(아군, mapinfo 레코드 없음),
    7 댈람 수감자(중립). 8·9는 비어 있어 동맹 8 정화자·9 원시저그를 그대로 넣는다. mapinfo 레코드 순서상 이름 키 Player07/08.
    동맹은 레이너·발레리안과 동맹, 2·3·4·5와 적, 7 중립.
  - 7-1 프로토스: 2·3·4에 피해 % 100, RM_EH +50%, 지상 공방 최소 1단계, 적 AI 한 단계 위(원본 CampaignInitAI 앞),
    공세 원본 수 x1.25(올림, 47줄) 뒤 AI 칸·시간 배수, 프로토스 적 방어 소환.
  - 모드 시작은 2단계(착륙 지점 확보 뒤 기지) 원본 gt_StartGameStage2 첫 줄. 1단계 전투순양함은 원작 그대로.
  - 레이너 본진 사령부 (213.5,69.5): 광물 9덩이 풍부·+20%, 가스 간헐천 1곳 풍부·+100% (시험값). 연출 건너뛰기가 만드는
    일반 정제소(1500)는 풍부한 정제소(3000). 본진 광물 고갈 안내는 풍부한 광물도 센다.
  - 동맹 집결지 등 기준점은 사령부 서쪽(광물 반대편, 시험값).
Game not run.

Usage: python3 tools/build_v0_23_1.py <0.22.4 zip> <ttychus05 folder> <new output zip>
"""
import argparse, copy, math, re, sys, zipfile
import xml.etree.ElementTree as E
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v035 as V35
import build_v0514 as V514
from build_v041 import merge
from build_v051 import mapinfo as mapinfo51, sub1, set_strings
from build_v0111 import blocks, ENV, GD, KO
from build_v0121 import inits_of


OLD, NEW = b'version=0.22.4', b'version=0.23.1'
SRC, DST = 'TTychus04.SC2Map/', 'TTychus05.SC2Map/'
CC = (213.5, 69.5)
OLD_CC = '69.5,38.5'
NAMES = {'MapInfo/Player07/Name': ('정화자', 'Purifiers'), 'MapInfo/Player08/Name': ('원시저그', 'Primal Zerg')}
ENEMIES = (2, 3, 4)
MIN_DEFAULT, GAS_DEFAULT = 1500, 2500


def adapt(block):
    t = re.sub(r'\b(g[vft])_m22_', r'\1_m23_', block)
    t = sub1(t, "// Mission 22 = TTychus04 (Supernova, Tyrador VIII), ported from mission 21 (0.21.7). Allies: 8 Purifiers, 9 Primal Zerg\n"
                "// (the original player 8 death sun moved to 10). Enemies: 2-4 Tal'darim (Protoss). 5 relics, 6 resources neutral.\n"
                "// Coordinates and timings are trial values (docs/missions/22_supernova.md).",
             "// Mission 23 = TTychus05 (Maw of the Void, Typhon), ported from mission 22 (0.22.4). Allies: 8 Purifiers, 9 Primal Zerg.\n"
             "// Enemies: 2-4 Tal'darim (Protoss), 5 Xel'Naga worldship (enemy, not buffed). 6 Valerian ally, 7 Daelaam prisoners neutral.\n"
             "// Coordinates and timings are trial values (docs/missions/23_maw_of_the_void.md).")
    t = sub1(t, f'Point({OLD_CC})', f'Point({CC[0]},{CC[1]})', 4)
    t = sub1(t, 'rally=Point(76.0,45.0);', 'rally=Point(205.0,68.0);')
    t = sub1(t, 'rally=Point(79.0,46.0);', 'rally=Point(205.0,72.0);')
    t = sub1(t, 'Point(74.5,37.0)', 'Point(207.5,66.0)')
    t = sub1(t, 'Point(73.5+1.0*i,37.0)', 'Point(206.5+1.0*i,66.0)')
    t = sub1(t, 'Point(73.5,39.0)', 'Point(206.5,73.0)')
    t = sub1(t, '                if (gf_m23_IsEnemy(p)) { libNtve_gf_SetAlliance(ally,p,',
             '                if (gf_m23_IsEnemy(p) || p==5) { libNtve_gf_SetAlliance(ally,p,')
    t = sub1(t, 'else if (p==1 || (p>=8 && p<=9))', 'else if (p==1 || p==6 || (p>=8 && p<=9))')
    for bad in ('_m22_', OLD_CC, 'TTychus04', 'Mission 22'):
        assert bad not in t, bad
    return t


def waves(t):
    def up(m):
        return m.group(1) + ', '.join(str(math.ceil(int(n) * 1.25)) for n in m.group(2).split(', ')) + m.group(3)
    t, n = re.subn(r'(AIAttackWaveAddUnits4\()(\d+(?:, \d+){3})(, ")', up, t)
    assert n == 47 and 'AIAttackWaveAddUnits4(' not in re.sub(r'AIAttackWaveAddUnits4\(\d', '', t).replace('void AIAttackWaveAddUnits4', ''), n
    return t.replace('AIAttackWaveAddUnits4(', 'gf_rmWave4(')


HELP = '''// 0.23.1: the base minerals are rich now; count them too for the "base minerals running out" hint.
int gf_rm23Rich (region r) {
    unitgroup g = UnitGroup("RichMineralField", c_playerAny, r, UnitFilter(0, 0, (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32))), 0);
    int i = 1;
    int s = 0;
    for (; i <= UnitGroupCount(g, c_unitCountAll); i += 1) { s += libNtve_gf_UnitGetPropertyResources(UnitGroupUnit(g, i), c_unitPropCurrent); }
    return s;
}

'''


def free_block(mod):
    a = mod.index('// 0.4.109: Hyperion mercenary contracts bought for free')
    b = mod.index('bool gt_Initialization_Func (bool testConds, bool runActions) {')
    t = mod[a:b]
    r = t.index('// 0.22.1: the stage-2 cleanup builds'); t = t[:r]  # TTychus04-only refinery helper
    assert 'gt_rmAdvCon_Func' in t and 'void gf_rmFreeMercContracts' in t and 'TTychus04' not in t and 'gf_rm22Refinery' not in t
    return t


def script(raw, mod):
    mod = mod.replace('\r\n', '\n')
    a, b, c, _ = blocks(mod)
    inits = re.sub(r'\b(g[vft])_m22_', r'\1_m23_', inits_of(mod))
    assert '_m22_' not in inits and 'gf_rmLabInit();' in inits and 'gf_rm22MedivacInit();' in inits
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    t = waves(t)
    inc = 'include "TriggerLibs/CampaignLib"\n'
    mark = '\n// @@RM_SPLIT@@\n'
    a, b, c = adapt(a + mark + b + mark + c + mark).split(mark)[:3]
    t = sub1(t, inc, inc + a)
    t = sub1(t, 'void InitGlobals () {', 'void gf_rmPDInit ();\n' + b + 'void InitGlobals () {')
    t = sub1(t, 'bool gt_Initialization_Func (bool testConds, bool runActions) {', free_block(mod) + HELP + 'bool gt_Initialization_Func (bool testConds, bool runActions) {')
    # Cinematic skip builds the base refinery on the (now rich) geyser 84: keep it rich, double reserve.
    t = sub1(t, '        libNtve_gf_CreateUnitsWithDefaultFacing(1, "Refinery", 0, gv_pLAYER_01_USER, lv_vespeneGeyserPoint);\n    }\n'
                '    UnitSetPropertyFixed(UnitLastCreated(), c_unitPropResources, 1500.0);\n',
             '        libNtve_gf_CreateUnitsWithDefaultFacing(1, "RefineryRich", 0, gv_pLAYER_01_USER, lv_vespeneGeyserPoint);  // RM 0.23.1\n    }\n'
                '    UnitSetPropertyFixed(UnitLastCreated(), c_unitPropResources, 3000.0);\n')
    t = sub1(t, '        lv_rESOURCES += libNtve_gf_UnitGetPropertyResources(autoBC161B9B_var, c_unitPropCurrent);\n    }\n',
             '        lv_rESOURCES += libNtve_gf_UnitGetPropertyResources(autoBC161B9B_var, c_unitPropCurrent);\n    }\n'
             '    lv_rESOURCES += gf_rm23Rich(RegionFromId(3));  // RM 0.23.1\n')
    t = sub1(t, '    libCamp_gf_LoadCampaignData(libCamp_ge_MapID_MapTTychus05);\n',
             '    libCamp_gf_LoadCampaignData(libCamp_ge_MapID_MapTTychus05);\n'
             '    // 0.4.109: every Hyperion mercenary contract that is not locked counts as bought, free (user 2026-10-25).\n'
             '    gf_rmFreeMercContracts();\n'
             '    TriggerExecute(TriggerCreate("gt_rmAdvCon_Func"), false, false);\n'
             '    TriggerExecute(TriggerCreate("gt_rmRefHelp_Func"), false, false);\n')
    t = sub1(t, '    libCamp_gf_PurchaseStorymodeTech();\n', '    libCamp_gf_PurchaseStorymodeTech();\n    gf_m23_Init();\n')
    t = sub1(t, '    CampaignInitAI();\n    AIAttackWaveSetTargetPlayer(gv_pLAYER_02_ScriptedTOSS,',
             '    // 7-1: enemy AI one step up (0.6.18), before the campaign AI starts.\n'
             + ''.join(f'    gf_rmAIUp({p});\n' for p in ENEMIES) + '    CampaignInitAI();\n    AIAttackWaveSetTargetPlayer(gv_pLAYER_02_ScriptedTOSS,')
    t = sub1(t, '    PlayerPauseAllCooldowns(gv_pLAYER_01_USER, false);\n    PlayerPauseAllCharges(gv_pLAYER_01_USER, false);\n    TriggerExecute(gt_StartWarpPrizmDrops',
             '    gf_m23_Start();\n    PlayerPauseAllCooldowns(gv_pLAYER_01_USER, false);\n    PlayerPauseAllCharges(gv_pLAYER_01_USER, false);\n    TriggerExecute(gt_StartWarpPrizmDrops')
    r0 = mod.index('// 0.21.4 (user "rich gas gives the normal amount")'); r1 = mod.index('void InitTriggers () {', r0)
    t = sub1(t, 'void InitTriggers () {\n', mod[r0:r1] + 'void InitTriggers () {\n    gf_rmRichAutoInit();\n')
    t = sub1(t, 'void InitMap () {\n', c + 'void InitMap () {\n')
    t = sub1(t, 'void InitMap () {\n    InitLibs();\n    InitGlobals();\n    InitTriggers();\n}',
             'void InitMap () {\n    InitLibs();\n'
             '    TriggerAddEventTimePeriodic(TriggerCreate("gt_rmDefBoost_Func"), 2.0, c_timeGame);  // 0.11.9\n'
             '    AchievementsDisable(1);\n    InitGlobals();\n    InitTriggers();\n'
             '    // 0.11.3: mod set-up after the original triggers are registered (a mod error cannot stop them).\n' + inits + '}')
    for bad in ('_m22_', 'TTychus04', 'gf_m23_Start();\n    PlayerPauseAllCooldowns(gv_pLAYER_01_USER, true)'):
        assert bad not in t, bad
    return t.replace('\n', '\r\n').encode('utf-8')


def objects(data):
    root = E.fromstring(data)
    rich = gas = 0
    for el in root:
        if el.tag != 'ObjectUnit': continue
        ut = el.get('UnitType')
        x, y = (float(v) for v in el.get('Position').split(',')[:2])
        if math.hypot(x - CC[0], y - CC[1]) > 16: continue
        if ut == 'MineralField':
            el.set('UnitType', 'RichMineralField'); mult, base = (6, 5), MIN_DEFAULT; rich += 1
        elif ut == 'VespeneGeyser':
            el.set('UnitType', 'RichVespeneGeyser'); mult, base = (2, 1), GAS_DEFAULT; gas += 1
        else: continue
        el.set('Resources', str(int(el.get('Resources') or base) * mult[0] // mult[1]))
        for r in el.findall('Resources'):
            r.set('Value', str(int(r.get('Value')) * mult[0] // mult[1]))
    assert (rich, gas) == (9, 1), (rich, gas)
    return E.tostring(root, encoding='utf-8', xml_declaration=True)


def mapinfo(d):
    shift = d.index(b'\x01\x01\x00\x00\x00', 0x90) - 0xa2
    co = 0x87 + shift
    count = int.from_bytes(d[co:co + 4], 'little')
    pos = 0xa2 + shift
    seen = []
    for _ in range(1, count):
        seen.append(d[pos]); pos = d.index(0, pos + 26) + 1
    assert seen == [1, 2, 3, 4, 5, 7], seen
    return mapinfo51(d)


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
    osrc = HERE.parent / 'maps/original_wol/ttychus04'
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
        new = port(files, folder)
        files.update(new)
        ko = files[DST + KO]
        V35.gate('kokr', ko)
        for loc in V35.OTHER_LOCALES:
            k = f'{DST}{loc}.sc2data/localizeddata/gamestrings.txt'
            files[k] = new[k] = V35.other_locale(ko)
        for name, data in new.items():
            if name.endswith('.xml') or name.endswith('/objects'): E.fromstring(data)
        try:
            with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as out:
                for info in prev.infolist():
                    out.writestr(copy.copy(info), files[info.filename], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
                for name in sorted(new):
                    zi = zipfile.ZipInfo(name, date_time=(2026, 12, 6, 0, 0, 0))
                    zi.external_attr = 0o644 << 16; zi.compress_type = zipfile.ZIP_DEFLATED
                    out.writestr(zi, files[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(output) as out:
                assert out.testzip() is None and len(out.namelist()) == len(set(out.namelist()))
                for n in prev.namelist():
                    if n != 'metadata.txt': assert out.read(n) == prev.read(n), n
        except BaseException:
            output.unlink(missing_ok=True); raise
    print(output, len(new), 'TTychus05 files')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path); p.add_argument('folder', type=Path); p.add_argument('output', type=Path)
    a = p.parse_args(); build(a.source, a.folder, a.output)
