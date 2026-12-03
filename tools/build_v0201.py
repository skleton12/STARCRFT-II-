#!/usr/bin/env python3
"""0.19.6 -> 0.20.1: 20번째 원본 미션 THanson02 (Outbreak, 마인호프 — 발병) 추가 (사용자 2026-12-03 "담 미션 마인호프").

원본: maps/original_wol/thanson02 (사용자 드라이브의 블리자드 캠페인 추출본). 지형·경로·장식물·지역·트리거 데이터는 원본 그대로.
공통 묶음은 발굴 작업(TTychus02, 0.19.6)의 모드 층을 옮긴다 (gf_m15_* -> gf_m20_*).
마인호프 맞춤:
  - 원본 플레이어: 1 레이너, 2 아그리아 피난민(중립), 3·4 감염된 피난민(적 AI), 5 피난민(아군), 6 저그 감염충(적),
    8 스완(레이너 동맹, 오브젝트 없음, 스크립트로 화염차·군수 공장을 만든 뒤 넘겨줌).
    원본 8번을 10번으로 옮긴다 (const gv_pLAYER_08_SWANN, mapinfo 레코드 번호). 동맹 8 정화자·9 원시저그, 이름 키 Player08/09.
  - 7-1 저그 규칙 (5·6·14번과 같음): 3·4·6 gf_rmZergBuff, 적 AI 한 단계 위(원본 AICampaignStart 앞),
    공세 = 원본 수 x1.5(저그 물량) x1.25(올림) 뒤 AI 칸·시간 배수 (gf_AttackWaveFromDirection 안 3줄),
    밤에 감염 건물에서 나오는 감염된 테란 수도 x1.5 x1.25(올림, 7줄).
  - 모드 시작은 인트로 뒤 원본 gt_StartGame 첫 줄.
  - 레이너 본진 사령부 (73.5,91.5): 광물 7덩이 풍부·+20%, 가스 1곳·정제소 1개 풍부·+100% (시험값).
  - 동맹 집결지 등 기준점은 사령부 북쪽(광물 반대편, 병영 쪽, 시험값).
Game not run.

Usage: python3 tools/build_v0201.py <0.19.6 zip> <thanson02 folder> <new output zip>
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
from build_v0111 import blocks, FREE, ENV, GD, KO
from build_v0121 import inits_of

OLD, NEW = b'version=0.19.6', b'version=0.20.1'
SRC, DST = 'TTychus02.SC2Map/', 'THanson02.SC2Map/'
CC = (73.5, 91.5)
OLD_CC = '53.5,56.5'
NAMES = {'MapInfo/Player08/Name': ('정화자', 'Purifiers'), 'MapInfo/Player09/Name': ('원시저그', 'Primal Zerg')}
MOVE = {8: 10}
ENEMIES = (3, 4)
MIN_DEFAULT, GAS_DEFAULT = 1500, 2500


def cut(t, start, end):
    a = t.index(start); b = t.index(end, a)
    return t[:a] + t[b:]


def adapt(block):
    t = re.sub(r'\b(g[vft])_m15_', r'\1_m20_', block)
    t = sub1(t, "// Mission 15 = TTychus02 (The Dig, Xil), ported from mission 12 (0.14.3). Allies: 8 Purifiers, 9 Primal Zerg\n"
                "// (the original player 8 ancient temple moved to 10). Enemies: 2-6 Tal'darim (Protoss). 7 = abandoned base (Raynor's later).\n"
                "// Coordinates and timings are trial values (docs/missions/15_the_dig.md).",
             "// Mission 20 = THanson02 (Outbreak, Meinhoff), ported from mission 15 (0.19.6). Allies: 8 Purifiers, 9 Primal Zerg\n"
             "// (the original player 8 Swann moved to 10). Enemies: 3, 4 infested refugees, 6 infestors (Zerg). 5 = refugees (ally), 2 neutral.\n"
             "// Coordinates and timings are trial values (docs/missions/20_outbreak.md).")
    t = sub1(t, '    return (p>=2 && p<=6);', '    return (p==3 || p==4 || p==6);')
    t = sub1(t, f'Point({OLD_CC})', f'Point({CC[0]},{CC[1]})', 4)
    t = sub1(t, 'rally=Point(61.0,62.0);', 'rally=Point(72.0,103.0);')
    t = sub1(t, 'rally=Point(63.0,60.0);', 'rally=Point(76.0,103.0);')
    t = sub1(t, 'Point(61.5,59.0)', 'Point(73.5,101.0)')
    t = sub1(t, 'Point(60.5+1.0*i,59.0)', 'Point(72.5+1.0*i,101.0)')
    t = sub1(t, 'Point(59.5,60.0)', 'Point(71.5,102.0)')
    t = sub1(t, '    gf_rmEnemyFastProd(2,6);\n', '    gf_rmEnemyFastProd(3,4);\n    gf_rmEnemyFastProd(6,6);\n')
    t = sub1(t, 'else if (p==1 || p==7 || (p>=8 && p<=9))', 'else if (p==1 || p==5 || (p>=8 && p<=10))')
    a = t.index('void gf_m20_EnemyRules () {'); b = t.index('\n}\n', a) + 3
    t = t[:a] + ('void gf_m20_EnemyRules () {\n'
                 '    // 7-1 Zerg (user 2026-10-17/24): more units (attack waves x1.5 in the original wave function) and a flat stat buff.\n'
                 '    gf_rmZergBuff(3);\n    gf_rmZergBuff(4);\n    gf_rmZergBuff(6);\n}\n') + t[b:]
    for bad in ('_m15_', OLD_CC, 'TTychus02', 'p<=6);', 'ProtossGroundWeaponsLevel1",MaxI'):
        assert bad not in t, bad
    return t


def waves(t):
    # The waves are sent by one function with difficulty values from its callers: scale inside it.
    for q, kind in (('lp_qty1', 'InfestedCivilian'), ('lp_qty2', 'InfestedTerranCampaign'), ('lp_qty3', 'InfestedAbomination')):
        t = sub1(t, f'    AIAttackWaveAddUnits4({q}, {q}, {q}, {q}, "{kind}");\n',
                 f'    gf_rmWave4(gf_rm20Q({q}), gf_rm20Q({q}), gf_rm20Q({q}), gf_rm20Q({q}), "{kind}");\n')
    assert 'AIAttackWaveAddUnits4(' not in t
    return t


Q = ('// 0.20.1: 7-1 Zerg mass (x1.5) and the common wave x1.25, rounded up like the literal waves of the other maps.\n'
     'int gf_rm20Q (int n) {\n    int a = (n*3+1)/2;\n    return (a*5+3)/4;\n}\n\n')


def script(raw, mod):
    a, b, c, _ = blocks(mod)
    inits = re.sub(r'\b(g[vft])_m15_', r'\1_m20_', inits_of(mod))
    assert '_m15_' not in inits and 'gf_rmLabInit();' in inits and 'rm12Heroes' not in inits
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    t = sub1(t, 'const int gv_pLAYER_08_SWANN = 8;', 'const int gv_pLAYER_08_SWANN = 10;  // RM 0.20.1: moved from 8 (ally slot)')
    t = waves(t)
    # Night spawns from infested buildings: Infested Terran count gets the same Zerg mass (spawner count still caps it).
    t, k = re.subn(r'(    gv_infestedMarineQty = )(libNtve_gf_DifficultyValueInt\(\d+, \d+, \d+, \d+\));', r'\1gf_rm20Q(\2);', t)
    assert k == 7, k
    inc = 'include "TriggerLibs/CampaignLib"\n'
    mark = '\n// @@RM_SPLIT@@\n'
    a, b, c = adapt(a + mark + b + mark + c + mark).split(mark)[:3]
    t = sub1(t, inc, inc + a)
    t = sub1(t, 'void InitGlobals () {', b + Q + 'void InitGlobals () {')
    t = sub1(t, 'bool gt_Initialization_Func (bool testConds, bool runActions) {', FREE + 'bool gt_Initialization_Func (bool testConds, bool runActions) {')
    t = sub1(t, '    libCamp_gf_LoadCampaignData(libCamp_ge_MapID_MapTHanson02);\n',
             '    libCamp_gf_LoadCampaignData(libCamp_ge_MapID_MapTHanson02);\n'
             '    // 0.4.109: every Hyperion mercenary contract that is not locked counts as bought, free (user 2026-10-25).\n'
             '    gf_rmFreeMercContracts();\n')
    t = sub1(t, '    libCamp_gf_PurchaseStorymodeTech();\n', '    libCamp_gf_PurchaseStorymodeTech();\n    gf_m20_Init();\n')
    t = sub1(t, '    AICampaignStart(gv_pLAYER_03_INFESTED_REFUGEES);\n', '    // 7-1: enemy AI one step up (0.6.18), before the campaign AI starts.\n'
             + ''.join(f'    gf_rmAIUp({p});\n' for p in ENEMIES) + '    AICampaignStart(gv_pLAYER_03_INFESTED_REFUGEES);\n')
    t = sub1(t, '    VisExploreArea(gv_pLAYER_01_USER, RegionCircle(PointFromId(19), 16.0), true, false);\n',
             '    gf_m20_Start();\n    VisExploreArea(gv_pLAYER_01_USER, RegionCircle(PointFromId(19), 16.0), true, false);\n')
    t = sub1(t, 'void InitMap () {\n', c + 'void InitMap () {\n')
    t = sub1(t, 'void InitMap () {\n    InitLibs();\n    InitGlobals();\n    InitTriggers();\n}',
             'void InitMap () {\n    InitLibs();\n'
             '    TriggerAddEventTimePeriodic(TriggerCreate("gt_rmDefBoost_Func"), 2.0, c_timeGame);  // 0.11.9\n'
             '    AchievementsDisable(1);\n    InitGlobals();\n    InitTriggers();\n'
             '    // 0.11.3: mod set-up after the original triggers are registered (a mod error cannot stop them).\n' + inits + '}')
    for bad in ('_m15_', 'TTychus02', 'TTychus03', 'AIAttackWaveAddUnits4('):
        assert bad not in t, bad
    return t.replace('\n', '\r\n').encode('utf-8')


def objects(data):
    root = E.fromstring(data)
    rich = gas = ref = moved = 0
    for el in root:
        if el.tag != 'ObjectUnit': continue
        p = int(el.get('Player', '0'))
        if p in MOVE:
            el.set('Player', str(MOVE[p])); moved += 1
        ut = el.get('UnitType')
        x, y = (float(v) for v in el.get('Position').split(',')[:2])
        if math.hypot(x - CC[0], y - CC[1]) > 16: continue
        if ut == 'MineralField':
            el.set('UnitType', 'RichMineralField'); mult, base = (6, 5), MIN_DEFAULT; rich += 1
        elif ut == 'SpacePlatformGeyser':
            el.set('UnitType', 'RichVespeneGeyser'); mult, base = (2, 1), GAS_DEFAULT; gas += 1
        elif ut == 'Refinery':
            el.set('UnitType', 'RefineryRich'); mult, base = (2, 1), GAS_DEFAULT; ref += 1
        else: continue
        el.set('Resources', str(int(el.get('Resources') or base) * mult[0] // mult[1]))
        for r in el.findall('Resources'):
            r.set('Value', str(int(r.get('Value')) * mult[0] // mult[1]))
    assert (rich, gas, ref, moved) == (7, 1, 1, 0), (rich, gas, ref, moved)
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
    fix = dict(NAMES)
    fix['Param/Value/E92F1573'] = ('테스트', 'tewe')  # untranslated scrap string in the original
    return set_strings(out, {k: f'{ko} /// {en}' for k, (ko, en) in fix.items()})


def build(source, folder, output):
    if output.exists(): raise ValueError('Output must be new')
    orig = {str(p.relative_to(folder)).replace('\\', '/'): p.read_bytes() for p in folder.rglob('*') if p.is_file()}
    assert 't3texturemasks' in orig, len(orig)
    with zipfile.ZipFile(source) as prev:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt').splitlines()
        assert not any(n.startswith(DST) for n in prev.namelist())
        files = dict(orig)
        mod = {n[len(SRC):]: prev.read(n) for n in prev.namelist() if n.startswith(SRC)}
        osrc = HERE.parent / 'maps/original_wol/ttychus02'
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
        V35.gate('kokr', files[KO])
        for loc in V35.OTHER_LOCALES:
            files[f'{loc}.sc2data/localizeddata/gamestrings.txt'] = V35.other_locale(files[KO])
        for name, data in orig.items():
            if name.startswith('t3') or name in ('triggers', 'regions', 'paintedpathinglayer', 'documentinfo', 'minimap.tga'):
                assert files[name] == data, name
        for name, data in files.items():
            if name.endswith('.xml') or name == 'objects': E.fromstring(data)
        try:
            with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as out:
                for info in prev.infolist():
                    d = prev.read(info.filename)
                    if info.filename == 'metadata.txt': d = d.replace(OLD, NEW)
                    out.writestr(copy.copy(info), d, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
                for name in sorted(files):
                    zi = zipfile.ZipInfo(DST + name, date_time=(2026, 12, 3, 0, 0, 0))
                    zi.external_attr = 0o644 << 16; zi.compress_type = zipfile.ZIP_DEFLATED
                    out.writestr(zi, files[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(output) as out:
                assert out.testzip() is None and len(out.namelist()) == len(set(out.namelist()))
                for n in prev.namelist():
                    if n != 'metadata.txt': assert out.read(n) == prev.read(n), n
        except BaseException:
            output.unlink(missing_ok=True); raise
    print(output, len(files), 'THanson02 files')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path); p.add_argument('folder', type=Path); p.add_argument('output', type=Path)
    a = p.parse_args(); build(a.source, a.folder, a.output)
