#!/usr/bin/env python3
"""0.21.7 -> 0.22.1: 티라도르 1 — 초신성(TTychus04, Supernova) 추가 (사용자 2026-12-06 "티라도 미션 ㄱ").

원본: maps/original_wol/ttychus04 (사용자 드라이브의 블리자드 캠페인 추출본). 지형·경로·장식물·지역·트리거 데이터는 원본 그대로.
공통 묶음은 안식처 헤이븐(THanson03A, 0.21.7)의 모드 층을 옮긴다 (gf_m21_* -> gf_m22_*: 지원 버튼·연구 점수 지원·용사·
연구 건물·용병·고갈되지 않는 자원·기술실 2개·연구실·적 공방 3/3·적 수비대·수비대 강화·공성 전차·충격 전차·헬의 천사·
창공의 분노·황제의 증인·프로토스 적 방어 소환 등).
초신성 맞춤:
  - 원본 플레이어: 1 레이너, 2·3·4 탈다림(적), 5 유물(중립), 6 자원(중립), 8 죽음의 태양(불의 장벽).
    원본 8번을 10번으로 옮긴다 (const gv_pLAYER08_DEATHSUN, mapinfo 레코드 번호; objects에 8번 유닛 없음).
    동맹 8 정화자·9 원시저그는 mapinfo 8·9번째 레코드라 이름 키 Player08/09. 동맹은 레이너와 동맹, 5·6·10 중립.
    불의 장벽 피해는 원본 스크립트가 지역 안 모든 유닛에 주므로 동맹도 불에 탄다.
  - 7-1 프로토스 (4·7·15·21번과 같음): 2·3·4에 피해 % 100, RM_EH +50%, 지상 공방 최소 1단계, 적 AI 한 단계 위
    (1단계 원본 AICampaignStart 앞), 공세 원본 수 x1.25(올림, 38줄) 뒤 AI 칸·시간 배수, 프로토스 적 방어 소환.
  - 모드 시작은 2단계(기지) 원본 gt_StartGameStage2 첫 줄. 1단계 밴시는 원작 그대로(용병판 없음).
  - 레이너 본진 사령부 (69.5,38.5): 광물 6덩이 풍부·+20%, 가스 간헐천 2곳 풍부·+100% (시험값). 불의 장벽이 지나가면
    자원을 지우는 원본 목록(gv_resourcesGroup)에 풍부한 광물·간헐천도 넣는다.
  - 동맹 집결지 등 기준점은 사령부 동쪽(광물 반대편, 병영·우주공항 쪽, 시험값).
Game not run.

Usage: python3 tools/build_v0_22_1.py <0.21.7 zip> <ttychus04 folder> <new output zip>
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

OLD, NEW = b'version=0.21.7', b'version=0.22.1'
SRC, DST = 'THanson03A.SC2Map/', 'TTychus04.SC2Map/'
CC = (69.5, 38.5)
OLD_CC = '63.5,142.5'
NAMES = {'MapInfo/Player08/Name': ('정화자', 'Purifiers'), 'MapInfo/Player09/Name': ('원시저그', 'Primal Zerg')}
ENEMIES = (2, 3, 4)
MOVE = {8: 10}
MIN_DEFAULT, GAS_DEFAULT = 1500, 2500


def adapt(block):
    t = re.sub(r'\b(g[vft])_m21_', r'\1_m22_', block)
    t = sub1(t, "// Mission 21 = THanson03A (Safe Haven), ported from mission 20 (0.20.16). Allies: 8 Purifiers, 9 Primal Zerg.\n"
                "// Enemies: 2 Protoss, 4 Purifier, 6 Terror Fleet. 3 = colonists (ally), 5 colonist buildings and 7 resources neutral.\n"
                "// Coordinates and timings are trial values (docs/missions/21_safe_haven.md).",
             "// Mission 22 = TTychus04 (Supernova, Tyrador VIII), ported from mission 21 (0.21.7). Allies: 8 Purifiers, 9 Primal Zerg\n"
             "// (the original player 8 death sun moved to 10). Enemies: 2-4 Tal'darim (Protoss). 5 relics, 6 resources neutral.\n"
             "// Coordinates and timings are trial values (docs/missions/22_supernova.md).")
    t = sub1(t, '    return (p==2 || p==4 || p==6);', '    return (p>=2 && p<=4);')
    t = sub1(t, f'Point({OLD_CC})', f'Point({CC[0]},{CC[1]})', 4)
    t = sub1(t, 'rally=Point(56.0,128.0);', 'rally=Point(76.0,45.0);')
    t = sub1(t, 'rally=Point(60.0,127.0);', 'rally=Point(79.0,46.0);')
    t = sub1(t, 'Point(57.5,131.0)', 'Point(74.5,37.0)')
    t = sub1(t, 'Point(56.5+1.0*i,131.0)', 'Point(73.5+1.0*i,37.0)')
    t = sub1(t, 'Point(55.5,132.0)', 'Point(73.5,39.0)')
    t = sub1(t, '    gf_rmEnemyFastProd(2,2);\n    gf_rmEnemyFastProd(4,4);\n    gf_rmEnemyFastProd(6,6);\n', '    gf_rmEnemyFastProd(2,4);\n')
    t = sub1(t, 'else if (p==1 || p==3 || (p>=8 && p<=9))', 'else if (p==1 || (p>=8 && p<=9))')
    t = sub1(t, '    for (p=2;p<=6;p+=2) {\n        PlayerModifyPropertyInt(p,c_playerPropDamageDealtPercent',
             '    for (p=2;p<=4;p+=1) {\n        PlayerModifyPropertyInt(p,c_playerPropDamageDealtPercent')
    t = sub1(t, '    for (p = 2; p <= 6; p += 2) {\n        if (!gv_rmEHOn[p]) { continue; }',
             '    for (p = 2; p <= 4; p += 1) {\n        if (!gv_rmEHOn[p]) { continue; }')
    t = sub1(t, 'as in missions 4, 7 and 15)', 'as in missions 4, 7, 15 and 21)')
    # Codex: the Command Center is placed but hidden during the Banshee opener; wait until it is shown (stage 2).
    t = sub1(t, '    if (cc == null) { return false; }\n    c = UnitGetPosition(cc);',
             '    if (cc == null || UnitTestState(cc, c_unitStateHidden)) { return false; }  // 0.22.1\n    c = UnitGetPosition(cc);')
    for bad in ('_m21_', OLD_CC, 'THanson03A', 'p==2 || p==4 || p==6', 'p<=6;p+=2'):
        assert bad not in t, bad
    return t


def waves(t):
    def up(m):
        return m.group(1) + ', '.join(str(math.ceil(int(n) * 1.25)) for n in m.group(2).split(', ')) + m.group(3)
    t, n = re.subn(r'(AIAttackWaveAddUnits4\()(\d+(?:, \d+){3})(, ")', up, t)
    assert n == 38 and 'AIAttackWaveAddUnits4(' in t, n
    return t.replace('AIAttackWaveAddUnits4(', 'gf_rmWave4(')


REFINERY = '''// 0.22.1: the stage-2 cleanup builds Raynor's refineries on the (rich) base geysers; keep them rich with the reserves.
void gf_rm22Refinery (unit g, point p) {
    int amt = 0;
    if (g != null) { amt = UnitGetPropertyInt(g, c_unitPropResources, c_unitPropCurrent); }
    if (amt <= 0) { amt = 5000; }
    UnitRemove(g);
    libNtve_gf_CreateUnitsWithDefaultFacing(1, "RefineryRich", 0, gv_pLAYER01_USER, p);
    if (UnitLastCreated() != null) { UnitSetPropertyInt(UnitLastCreated(), c_unitPropResources, amt); }
}

'''


def free_block(mod):
    a = mod.index('// 0.4.109: Hyperion mercenary contracts bought for free')
    b = mod.index('bool gt_Initialization_Func (bool testConds, bool runActions) {')
    t = mod[a:b]
    assert 'gt_rmAdvCon_Func' in t and 'void gf_rmFreeMercContracts' in t and 'THanson03A' not in t
    return t


def script(raw, mod):
    mod = mod.replace('\r\n', '\n')
    a, b, c, _ = blocks(mod)
    inits = re.sub(r'\b(g[vft])_m21_', r'\1_m22_', inits_of(mod))
    assert '_m21_' not in inits and 'gf_rmLabInit();' in inits
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    t = sub1(t, 'const int gv_pLAYER08_DEATHSUN = 8;', 'const int gv_pLAYER08_DEATHSUN = 10;  // RM 0.22.1: moved from 8 (ally slot)')
    t = waves(t)
    # Rich base resources must still burn away when the wall of fire passes.
    t = sub1(t, '    auto09BD0BB1_g = UnitGroup("VespeneGeyser", 0,',
             '    // RM 0.22.1: Raynor\'s base resources are rich now.\n'
             '    UnitGroupAddUnitGroup(gv_resourcesGroup, UnitGroup("RichMineralField", 0, RegionEntireMap(), UnitFilter(0, 0, (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32))), 0));\n'
             '    UnitGroupAddUnitGroup(gv_resourcesGroup, UnitGroup("RichVespeneGeyser", 0, RegionEntireMap(), UnitFilter(0, 0, (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32))), 0));\n'
             '    auto09BD0BB1_g = UnitGroup("VespeneGeyser", 0,')
    inc = 'include "TriggerLibs/CampaignLib"\n'
    mark = '\n// @@RM_SPLIT@@\n'
    a, b, c = adapt(a + mark + b + mark + c + mark).split(mark)[:3]
    t = sub1(t, inc, inc + a)
    t = sub1(t, 'void InitGlobals () {', 'void gf_rmPDInit ();\n' + b + 'void InitGlobals () {')
    t = sub1(t, 'bool gt_Initialization_Func (bool testConds, bool runActions) {', free_block(mod) + REFINERY + 'bool gt_Initialization_Func (bool testConds, bool runActions) {')
    # Codex: the stage-2 cleanup replaces the base geysers with normal Refineries; keep them rich with their reserves.
    t = sub1(t, '    UnitRemove(gv_geyser01);\n    UnitRemove(gv_geyser02);\n'
                '    libNtve_gf_CreateUnitsWithDefaultFacing(1, "Refinery", 0, gv_pLAYER01_USER, PointFromId(1379));\n'
                '    libNtve_gf_CreateUnitsWithDefaultFacing(1, "Refinery", 0, gv_pLAYER01_USER, PointFromId(1380));\n',
             '    gf_rm22Refinery(gv_geyser01, PointFromId(1379));  // RM 0.22.1\n    gf_rm22Refinery(gv_geyser02, PointFromId(1380));\n')
    t = sub1(t, '    libCamp_gf_LoadCampaignData(libCamp_ge_MapID_MapTTychus04);\n',
             '    libCamp_gf_LoadCampaignData(libCamp_ge_MapID_MapTTychus04);\n'
             '    // 0.4.109: every Hyperion mercenary contract that is not locked counts as bought, free (user 2026-10-25).\n'
             '    gf_rmFreeMercContracts();\n'
             '    TriggerExecute(TriggerCreate("gt_rmAdvCon_Func"), false, false);\n'
             '    TriggerExecute(TriggerCreate("gt_rmRefHelp_Func"), false, false);\n')
    t = sub1(t, '    libCamp_gf_PurchaseStorymodeTech();\n', '    libCamp_gf_PurchaseStorymodeTech();\n    gf_m22_Init();\n')
    t = sub1(t, '    PlayerPauseAllCharges(gv_pLAYER01_USER, true);\n    AICampaignStart(gv_pLAYER03_PROTOSS);\n',
             '    PlayerPauseAllCharges(gv_pLAYER01_USER, true);\n    // 7-1: enemy AI one step up (0.6.18), before the campaign AI starts.\n'
             + ''.join(f'    gf_rmAIUp({p});\n' for p in ENEMIES) + '    AICampaignStart(gv_pLAYER03_PROTOSS);\n')
    t = sub1(t, '    PlayerPauseAllCooldowns(gv_pLAYER01_USER, false);\n    PlayerPauseAllCharges(gv_pLAYER01_USER, false);\n    UIAlertPoint(',
             '    gf_m22_Start();\n    PlayerPauseAllCooldowns(gv_pLAYER01_USER, false);\n    PlayerPauseAllCharges(gv_pLAYER01_USER, false);\n    UIAlertPoint(')
    # Codex: the 0.21.4/0.21.5 rich automated-refinery trigger sits before InitTriggers, outside the copied blocks.
    r0 = mod.index('// 0.21.4 (user "rich gas gives the normal amount")'); r1 = mod.index('void InitTriggers () {', r0)
    t = sub1(t, 'void InitTriggers () {\n', mod[r0:r1] + 'void InitTriggers () {\n    gf_rmRichAutoInit();\n')
    t = sub1(t, 'void InitMap () {\n', c + 'void InitMap () {\n')
    t = sub1(t, 'void InitMap () {\n    InitLibs();\n    InitGlobals();\n    InitTriggers();\n}',
             'void InitMap () {\n    InitLibs();\n'
             '    TriggerAddEventTimePeriodic(TriggerCreate("gt_rmDefBoost_Func"), 2.0, c_timeGame);  // 0.11.9\n'
             '    AchievementsDisable(1);\n    InitGlobals();\n    InitTriggers();\n'
             '    // 0.11.3: mod set-up after the original triggers are registered (a mod error cannot stop them).\n' + inits + '}')
    for bad in ('_m21_', 'THanson03A', 'gf_rm21Q(lp_count)'):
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
    assert (rich, gas) == (6, 2), (rich, gas)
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
    assert seen == [1, 2, 3, 4, 5, 6, 8], seen
    return mapinfo51(bytes(out))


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
    osrc = HERE.parent / 'maps/original_wol/thanson03a'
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
    print(output, len(new), 'TTychus04 files')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path); p.add_argument('folder', type=Path); p.add_argument('output', type=Path)
    a = p.parse_args(); build(a.source, a.folder, a.output)
