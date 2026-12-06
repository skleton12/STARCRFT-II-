#!/usr/bin/env python3
"""0.21.1 -> 0.21.2: 헤이븐 B — 헤이븐의 몰락(THanson03B, Haven's Fall) 추가 + 안식처 헤이븐 적군 지원 30 -> 20초
(사용자 2026-12-06 "그거 미리 만들고 있어 아 근데 적군 지원 20초로 해줘 30은 좀 길어보여서", 헤이븐 B는 사용자가 플레이하지 않으므로
Claude·코덱스가 검수).

1) THanson03A 프로토스 적 방어 소환(gf_rmPD) 다음 소환까지 30 -> 20초 (시험값).
2) THanson03B: 원본 maps/original_wol/thanson03b (사용자 드라이브의 블리자드 캠페인 추출본). 지형·경로·장식물·지역·트리거 데이터는 원본 그대로.
   공통 묶음은 0.21.1의 발병(THanson02) 모드 층(바이킹 용병 헬의 천사·바이킹 연구 포함)을 옮긴다 (gf_m20_* -> gf_m21b_*).
   마인호프 전용(감염된 정제소 간헐천, 야간 감염 배수)은 뺀다.
  - 원본 플레이어: 1 레이너, 2 동쪽 저그, 3 바이로페이지(저그), 4 북쪽 저그, 5·6 헤이븐 거주민(중립), 7 감염된 저그, 8 남쪽 저그.
    원본 8번을 10번으로 옮긴다 (const gv_p08_ZERG_SOUTH, objects 75개, mapinfo 레코드 번호). 동맹 8 정화자·9 원시저그,
    mapinfo 9·10번째 레코드라 이름 키 Player09/10. 동맹은 레이너와 동맹, 거주민(5·6)과는 중립.
  - 7-1 저그 (5·6·14·20번과 같음): 2·3·4·7·10 gf_rmZergBuff, 적 AI 한 단계 위(원본 AICampaignStart 앞),
    공세 원본 수 x1.5(저그 물량) x1.25(올림) 뒤 AI 칸·시간 배수 (숫자 29줄).
  - 적군 지원: 저그 방어 투하(0.20.8/0.20.10)를 부화장·번식지·군락과 감염된 건물에, 다음 투하까지 20초(안식처 헤이븐과 같게, 시험값).
  - 모드 시작은 인트로 뒤 원본 gt_StartGame 첫 줄.
  - 레이너 본진 사령부 (31.5,131.5): 광물 9덩이 풍부·+20%, 가스 간헐천 2곳·정제소 1개 풍부·+100% (시험값).
  - 동맹 집결지 등 기준점은 사령부 동쪽(광물 반대편, 병영·우주공항 쪽, 시험값).
  - 바이킹 처치 수 목표(원본, 돌격 모드 바이킹으로 건물 처치)는 헬의 천사 돌격 모드도 센다.
Game not run.

Usage: python3 tools/build_v0_21_2.py <0.21.1 zip> <thanson03b folder> <new output zip>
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
import build_v0_21_1 as A

OLD, NEW = b'version=0.21.1', b'version=0.21.2'
SRC, DST = 'THanson02.SC2Map/', 'THanson03B.SC2Map/'
CC = (31.5, 131.5)
OLD_CC = '73.5,91.5'
NAMES = {'MapInfo/Player09/Name': ('정화자', 'Purifiers'), 'MapInfo/Player10/Name': ('원시저그', 'Primal Zerg')}
MOVE = {8: 10}
ENEMIES = (2, 3, 4, 7, 10)
MIN_DEFAULT, GAS_DEFAULT = 1500, 2500


def adapt(block):
    t = re.sub(r'\b(g[vft])_m20_', r'\1_m21b_', block)
    t = re.sub(r'// Mission 20 = THanson02.*?docs/missions/20_outbreak\.md\)\.',
               "// Mission 21B = THanson03B (Haven's Fall), ported from mission 20 (0.21.1). Allies: 8 Purifiers, 9 Primal Zerg\n"
               "// (the original player 8 Zerg south moved to 10). Enemies: 2, 3, 4, 7, 10 (Zerg). 5, 6 = colonists (neutral).\n"
               "// Coordinates and timings are trial values (docs/missions/21b_havens_fall.md).", t, count=1, flags=re.S)
    assert "Mission 21B = THanson03B" in t
    t = sub1(t, '    return (p==3 || p==4 || p==6);', '    return ((p>=2 && p<=4) || p==7 || p==10);')
    t = sub1(t, f'Point({OLD_CC})', f'Point({CC[0]},{CC[1]})', 4)
    t = sub1(t, 'rally=Point(72.0,103.0);', 'rally=Point(44.0,126.0);')
    t = sub1(t, 'rally=Point(76.0,103.0);', 'rally=Point(44.0,129.0);')
    t = sub1(t, 'Point(73.5,101.0)', 'Point(43.5,127.0)')
    t = sub1(t, 'Point(72.5+1.0*i,101.0)', 'Point(42.5+1.0*i,127.0)')
    t = sub1(t, 'Point(71.5,102.0)', 'Point(41.5,128.0)')
    t = sub1(t, '    gf_rmEnemyFastProd(3,4);\n    gf_rmEnemyFastProd(6,6);\n',
             '    gf_rmEnemyFastProd(2,4);\n    gf_rmEnemyFastProd(7,7);\n    gf_rmEnemyFastProd(10,10);\n')
    t = sub1(t, 'else if (p==1 || p==5 || (p>=8 && p<=10))', 'else if (p==1 || (p>=8 && p<=9))')
    # Enemy support: Zerg defence drop also at hatcheries, 20 s between drops (user 2026-12-06).
    t = sub1(t, 'const fixed gv_rmZDCD = 30.0;', 'const fixed gv_rmZDCD = 20.0;  // 0.21.2: 20 s (user 2026-12-06)')
    t = sub1(t, '        UnitGroupAddUnitGroup(mains, UnitGroup("InfestedCC", p, RegionEntireMap(), alive, 0));\n',
             '        UnitGroupAddUnitGroup(mains, UnitGroup("Hatchery", p, RegionEntireMap(), alive, 0));  // 0.21.2\n'
             '        UnitGroupAddUnitGroup(mains, UnitGroup("Lair", p, RegionEntireMap(), alive, 0));\n'
             '        UnitGroupAddUnitGroup(mains, UnitGroup("Hive", p, RegionEntireMap(), alive, 0));\n'
             '        UnitGroupAddUnitGroup(mains, UnitGroup("InfestableHut", p, RegionEntireMap(), alive, 0));  // infested colonies (owner 3/7)\n'
             '        UnitGroupAddUnitGroup(mains, UnitGroup("InfestableBiodome", p, RegionEntireMap(), alive, 0));\n'
             '        UnitGroupAddUnitGroup(mains, UnitGroup("Virophage", p, RegionEntireMap(), alive, 0));\n'
             '        UnitGroupAddUnitGroup(mains, UnitGroup("InfestedCC", p, RegionEntireMap(), alive, 0));\n')
    # Zerg base reinforcements (0.5.19 pattern) also for players 7 and 10 (codex review).
    s = '    gv_m21b_zBaseN=0;\n    for (p=2;p<=6;p+=1) {\n        if (!gf_m21b_IsEnemy(p)) { continue; }\n'
    t = sub1(t, s, s.replace('p<=6', 'p<=10'))
    # Players 3 and 7 keep hidden hives (codex review): hidden halls never send or anchor support.
    t = sub1(t, '        g=UnitGroup(null,p,RegionEntireMap(),UnitFilter((1 << c_targetFilterStructure),0,0,(1 << (c_targetFilterDead - 32))),0);\n',
             '        g=UnitGroup(null,p,RegionEntireMap(),UnitFilter((1 << c_targetFilterStructure),0,0,(1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32))),0);\n')
    t = sub1(t, '    unitfilter alive = UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32)));\n    unit best = null;\n',
             '    unitfilter alive = UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32)));\n    unit best = null;\n')
    a = t.index('void gf_m21b_EnemyRules () {'); b = t.index('\n}\n', a) + 3
    t = t[:a] + ('void gf_m21b_EnemyRules () {\n'
                 '    // 7-1 Zerg (user 2026-10-17/24): more units (literal attack waves x1.5) and the Zerg rules (defence drop included).\n'
                 + ''.join(f'    gf_rmZergBuff({p});\n' for p in ENEMIES) + '}\n') + t[b:]
    for bad in ('_m20_', OLD_CC, 'THanson02', 'p==3 || p==4 || p==6', 'gf_rmZergBuff(6);'):
        assert bad not in t, bad
    return t


def waves(t):
    def up(m):
        return m.group(1) + ', '.join(str(math.ceil(math.ceil(int(n) * 1.5) * 1.25)) for n in m.group(2).split(', ')) + m.group(3)
    t, n = re.subn(r'(AIAttackWaveAddUnits4\()(\d+(?:, \d+){3})(, ")', up, t)
    assert n == 29, n
    return t.replace('AIAttackWaveAddUnits4(', 'gf_rmWave4(')


def script(raw, mod):
    a, b, c, _ = blocks(mod)
    inits = re.sub(r'\b(g[vft])_m20_', r'\1_m21b_', inits_of(mod))
    assert '_m20_' not in inits and 'gf_rmLabInit();' in inits
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    t = sub1(t, 'const int gv_p08_ZERG_SOUTH = 8;', 'const int gv_p08_ZERG_SOUTH = 10;  // RM 0.21.2: moved from 8 (ally slot)')
    t = waves(t)
    t = sub1(t, '        if (!((UnitGetType(libNtve_gf_KillingUnit()) == "VikingAssault"))) {',
             '        if (!((UnitGetType(libNtve_gf_KillingUnit()) == "VikingAssault") || (UnitGetType(libNtve_gf_KillingUnit()) == "HelsAngelAssault"))) {')
    inc = 'include "TriggerLibs/CampaignLib"\n'
    mark = '\n// @@RM_SPLIT@@\n'
    a, b, c = adapt(a + mark + b + mark + c + mark).split(mark)[:3]
    t = sub1(t, inc, inc + a)
    t = sub1(t, 'void InitGlobals () {', b + 'void InitGlobals () {')
    t = sub1(t, 'bool gt_Initialization_Func (bool testConds, bool runActions) {', A.free_block(mod) + 'bool gt_Initialization_Func (bool testConds, bool runActions) {')
    t = sub1(t, '    libCamp_gf_LoadCampaignData(libCamp_ge_MapID_MapTHanson03B);\n',
             '    libCamp_gf_LoadCampaignData(libCamp_ge_MapID_MapTHanson03B);\n'
             '    // 0.4.109: every Hyperion mercenary contract that is not locked counts as bought, free (user 2026-10-25).\n'
             '    gf_rmFreeMercContracts();\n'
             '    TriggerExecute(TriggerCreate("gt_rmAdvCon_Func"), false, false);\n'
             '    TriggerExecute(TriggerCreate("gt_rmRefHelp_Func"), false, false);\n')
    t = sub1(t, '    libCamp_gf_PurchaseStorymodeTech();\n', '    libCamp_gf_PurchaseStorymodeTech();\n    gf_m21b_Init();\n')
    t = sub1(t, '    AICampaignStart(gv_p02_ZERG_EAST);\n', '    // 7-1: enemy AI one step up (0.6.18), before the campaign AI starts.\n'
             + ''.join(f'    gf_rmAIUp({p});\n' for p in ENEMIES) + '    AICampaignStart(gv_p02_ZERG_EAST);\n')
    s = '    UIAlertPoint("Trigger", gv_p01_USER, StringExternal("Param/Value/C5C06D21"), null, PointFromId(292));\n'
    t = sub1(t, s, '    gf_m21b_Start();\n' + s)
    t = sub1(t, 'void InitMap () {\n', c + 'void InitMap () {\n')
    t = sub1(t, 'void InitMap () {\n    InitLibs();\n    InitGlobals();\n    InitTriggers();\n}',
             'void InitMap () {\n    InitLibs();\n'
             '    TriggerAddEventTimePeriodic(TriggerCreate("gt_rmDefBoost_Func"), 2.0, c_timeGame);  // 0.11.9\n'
             '    AchievementsDisable(1);\n    InitGlobals();\n    InitTriggers();\n'
             '    // 0.11.3: mod set-up after the original triggers are registered (a mod error cannot stop them).\n' + inits + '}')
    for bad in ('_m20_', 'MapTHanson02', 'Mission 20 =', 'gf_rmGeyserInit', 'AIAttackWaveAddUnits4(', 'gv_infestedMarineQty'):
        assert bad not in t, bad
    assert 'gf_rm21VikingInit();' in t and 'gt_rmZD_Func' in t
    return t.replace('\n', '\r\n').encode('utf-8')


def objects(data):
    root = E.fromstring(data)
    rich = gas = ref = moved = 0
    for el in root:
        if el.tag != 'ObjectUnit': continue
        p = int(el.get('Player', '0'))
        assert p not in (9, 10), el.get('Id')
        if p in MOVE:
            el.set('Player', str(MOVE[p])); moved += 1
        ut = el.get('UnitType')
        x, y = (float(v) for v in el.get('Position').split(',')[:2])
        if math.hypot(x - CC[0], y - CC[1]) > 16: continue
        if ut == 'MineralField':
            el.set('UnitType', 'RichMineralField'); mult, base = (6, 5), MIN_DEFAULT; rich += 1
        elif ut == 'VespeneGeyser':
            el.set('UnitType', 'RichVespeneGeyser'); mult, base = (2, 1), GAS_DEFAULT; gas += 1
        elif ut == 'Refinery':
            el.set('UnitType', 'RefineryRich'); mult, base = (2, 1), GAS_DEFAULT; ref += 1
        else: continue
        el.set('Resources', str(int(el.get('Resources') or base) * mult[0] // mult[1]))
        for r in el.findall('Resources'):
            r.set('Value', str(int(r.get('Value')) * mult[0] // mult[1]))
    assert (rich, gas, ref, moved) == (9, 2, 1, 75), (rich, gas, ref, moved)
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
    assert seen == [1, 2, 3, 4, 5, 6, 7, 8], seen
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
    osrc = HERE.parent / 'maps/original_wol/thanson02'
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


def haven_a(files):
    k = 'THanson03A.SC2Map/mapscript.galaxy'
    t = files[k].decode('utf-8')
    s = 'const fixed gv_rmPDCD = 30.0;'
    assert t.count(s) == 1
    files[k] = t.replace(s, 'const fixed gv_rmPDCD = 20.0;  // 0.21.2: 20 s (user 2026-12-06)').encode('utf-8')
    return {k}


def build(source, folder, output):
    if output.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(source) as prev:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt').splitlines()
        assert not any(n.startswith(DST) for n in prev.namelist())
        files = {k: prev.read(k) for k in prev.namelist()}
        files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
        changed = haven_a(files) | {'metadata.txt'}
        new = port(files, folder)
        files.update(new)
        ko = files[DST + KO]
        V35.gate('kokr', ko)
        for loc in V35.OTHER_LOCALES:
            files[f'{DST}{loc}.sc2data/localizeddata/gamestrings.txt'] = V35.other_locale(ko)
            new[f'{DST}{loc}.sc2data/localizeddata/gamestrings.txt'] = files[f'{DST}{loc}.sc2data/localizeddata/gamestrings.txt']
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
                    if n not in changed: assert out.read(n) == prev.read(n), n
        except BaseException:
            output.unlink(missing_ok=True); raise
    print(output, len(new), 'THanson03B files')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path); p.add_argument('folder', type=Path); p.add_argument('output', type=Path)
    a = p.parse_args(); build(a.source, a.folder, a.output)
