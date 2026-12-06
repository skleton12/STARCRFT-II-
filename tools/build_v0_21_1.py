#!/usr/bin/env python3
"""0.20.16 -> 0.21.1: 헤이븐 A — 안식처 헤이븐(THanson03A, Safe Haven) 추가 + 바이킹 용병·연구 + 프로토스 적 방어 소환
(사용자 2026-12-06 "다음미션 헤이븐", "둘다 할거긴 한데 난 A번으로 많이 하는 편", "바이킹 용병에 업그레이드 추가", "그리고 적군 지원").

원본: maps/original_wol/thanson03a (사용자 드라이브의 블리자드 캠페인 추출본). 지형·경로·장식물·지역·트리거 데이터는 원본 그대로.
공통 묶음은 발병(THanson02, 0.20.16)의 모드 층을 옮긴다 (gf_m20_* -> gf_m21_*). 마인호프 전용(감염된 정제소 간헐천,
감염 건물 저그 방어 투하, 야간 감염 생성 배수)은 뺀다.
안식처 헤이븐 맞춤:
  - 원본 플레이어: 1 레이너, 2 프로토스(적), 3 정착민(아군), 4 정화기(적), 5 정착민 건물(중립), 6 공포 함대(적), 7 자원(중립).
    8·9 비어 있음 -> 동맹 8 정화자·9 원시저그, 이름 키 Player08/09. 동맹은 레이너·정착민(3)과 동맹, 5·7 중립.
  - 7-1 프로토스 (4·7·15번과 같음): 2·4·6에 피해 % 100, 무기 업그레이드 +50%(RM_EH), 지상 공방 최소 1단계, 적 AI 한 단계 위
    (원본 AICampaignStart 앞). 이 임무 공세는 스크립트 차원 소환이라 소환 수(gf_AIP02WaveWarpIn·gf_TerrorFleetWarpIn) =
    원본 수 x1.25(올림) 뒤 AI 칸 배수(쉬움 1.25 · 보통 1.35 · 어려움 1.5 · 아주 어려움 1.8)·시간 배수(0.7 -> 1.4).
  - 적군 지원(사용자): 프로토스 적(2·4·6) 연결체·관문·인공제어소·제련소·위상 모드 차원 분광기 25칸 안에 레이너·동맹 병력이
    3기 이상이면 그 건물 둘레 4~8칸에 광전사 4/5/6/8·추적자 1/2/3/4·파수기 0/1/1/2·불멸자 0/1/1/2를 차원 소환(2.5초 뒤 등장).
    다음 소환까지 30초, 소환 병력 동시 40기 (0.20.8 저그 방어 투하와 같은 방식, 시험값).
  - 모드 시작은 인트로 뒤 원본 gt_StartGame 첫 줄.
  - 레이너 본진 사령부 (63.5,142.5): 광물 7덩이 풍부·+20%, 가스 간헐천 2곳·정제소 1개 풍부·+100% (시험값).
  - 동맹 집결지 등 기준점은 사령부 남서쪽(광물 반대편, 병영·우주공항 쪽, 시험값).
바이킹 용병(규칙 3장 "레이너의 유닛은 모두 용병", 사용자 "바이킹 용병에 업그레이드 추가") — 군수 공장이 있는 11개 맵 + 이 맵:
  - 레이너 바이킹 -> 자날 캠페인 용병 헬의 천사(HelsAngelFighter/HelsAngelAssault). 우주공항 바이킹 칸(StarportTrain Train5)·
    버튼을 플레이어 1만 바꾸고, 플레이어 1이 갖게 된 일반 바이킹(시작 3기 포함)은 2초 주기·생산 완료 처리에서 바꾼다.
    능력치·비용은 자날 용병 그대로(생명력 180, 125/100, 인구 2). 자날 무기고 업그레이드·함선 공방업은 원작 데이터가 이미 적용.
  - 우주공항 기술실·기술 반응로 (2,0)~(2,3): 히페리온 무기고에서 안 산 바이킹 기술 — 분쇄파 미사일(HALORockets, 전투기 모드 미사일
    범위 피해)·포보스급 무기 시스템(AresClassWeaponsSystemViking, 사거리 전투기 +2·돌격 +1), 모드에서 재설계한 협동전 바이킹 연구 —
    화끈한 미사일(전투기 모드 공격 주기 2 -> 1.5초)·파쇄탄(돌격 모드 피해 18 -> 24). StarportTechLabResearch Research21~24,
    100/100·60초(시험값), 한 번만. 바이킹 해금(StarportTrain 5번째 칸 또는 바이킹·헬의 천사 보유, 1초마다 확인) 뒤에만 보인다.
Game not run.

Usage: python3 tools/build_v0_21_1.py <0.20.16 zip> <thanson03a folder> <new output zip>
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
from build_v062 import set_lines, LOCS
from build_v092 import first, end_insert

OLD, NEW = b'version=0.20.16', b'version=0.21.1'
SRC, DST = 'THanson02.SC2Map/', 'THanson03A.SC2Map/'
CC = (63.5, 142.5)
OLD_CC = '73.5,91.5'
NAMES = {'MapInfo/Player08/Name': ('정화자', 'Purifiers'), 'MapInfo/Player09/Name': ('원시저그', 'Primal Zerg')}
ENEMIES = (2, 4, 6)
MIN_DEFAULT, GAS_DEFAULT = 1500, 2500
VIKING_MAPS = ['TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02', 'THorner03', 'THorner04',
               'TTychus03', 'TTychus02', 'THanson02', 'THanson03A']

# Korean names (official where found, see docs entry).
HA = ('헬의 천사', "Hel's Angels")
RIP = ('분쇄파 미사일', 'Ripwave Missiles')
PHO = ('포보스급 무기 시스템', 'Phobos-Class Weapons System')
WILD = ('화끈한 미사일', 'W.I.L.D. Missiles')
SHRED = ('파쇄탄', 'Shredder Rounds')


def adapt(block):
    t = re.sub(r'\b(g[vft])_m20_', r'\1_m21_', block)
    t = re.sub(r'// Mission 20 = THanson02.*?docs/missions/20_outbreak\.md\)\.',
               "// Mission 21 = THanson03A (Safe Haven), ported from mission 20 (0.20.16). Allies: 8 Purifiers, 9 Primal Zerg.\n"
               "// Enemies: 2 Protoss, 4 Purifier, 6 Terror Fleet. 3 = colonists (ally), 5 colonist buildings and 7 resources neutral.\n"
               "// Coordinates and timings are trial values (docs/missions/21_safe_haven.md).", t, count=1, flags=re.S)
    assert 'Mission 21 = THanson03A' in t
    t = sub1(t, '    return (p==3 || p==4 || p==6);', '    return (p==2 || p==4 || p==6);')
    t = sub1(t, f'Point({OLD_CC})', f'Point({CC[0]},{CC[1]})', 4)
    t = sub1(t, 'rally=Point(72.0,103.0);', 'rally=Point(56.0,128.0);')
    t = sub1(t, 'rally=Point(76.0,103.0);', 'rally=Point(60.0,127.0);')
    t = sub1(t, 'Point(73.5,101.0)', 'Point(57.5,131.0)')
    t = sub1(t, 'Point(72.5+1.0*i,101.0)', 'Point(56.5+1.0*i,131.0)')
    t = sub1(t, 'Point(71.5,102.0)', 'Point(55.5,132.0)')
    t = sub1(t, '    gf_rmEnemyFastProd(3,4);\n    gf_rmEnemyFastProd(6,6);\n',
             '    gf_rmEnemyFastProd(2,2);\n    gf_rmEnemyFastProd(4,4);\n    gf_rmEnemyFastProd(6,6);\n')
    t = sub1(t, 'else if (p==1 || p==5 || (p>=8 && p<=10))', 'else if (p==1 || p==3 || (p>=8 && p<=9))')
    a = t.index('void gf_m21_EnemyRules () {'); b = t.index('\n}\n', a) + 3
    t = t[:a] + ('void gf_m21_EnemyRules () {\n'
                 '    int p;\n'
                 '    // 7-1 Protoss (user 2026-10-17, as in missions 4, 7 and 15): weapon upgrades +50% (RM_EH), level-1 ground\n'
                 '    // upgrades without stacking on what the original gave; damage % stays 100 (0.6.29).\n'
                 '    for (p=2;p<=6;p+=2) {\n'
                 '        PlayerModifyPropertyInt(p,c_playerPropDamageDealtPercent,c_playerPropOperSetTo,100);\n'
                 '        gf_rmEHStart(p);\n'
                 '        PlayerModifyPropertyInt(p,c_playerPropDamageTakenPercent,c_playerPropOperSetTo,100);\n'
                 '        TechTreeUpgradeAddLevel(p,"ProtossGroundWeaponsLevel1",MaxI(0,1-TechTreeUpgradeCount(p,"ProtossGroundWeaponsLevel1",c_techCountCompleteOnly)));\n'
                 '        TechTreeUpgradeAddLevel(p,"ProtossGroundArmorsLevel1",MaxI(0,1-TechTreeUpgradeCount(p,"ProtossGroundArmorsLevel1",c_techCountCompleteOnly)));\n'
                 '        gf_rmVHProtoss(p);\n'
                 '    }\n'
                 '    gf_rmPDInit();  // 0.21.1 Protoss defence warp-in\n'
                 '}\n') + t[b:]
    for bad in ('_m20_', OLD_CC, 'THanson02', 'p==3 || p==4 || p==6'):
        assert bad not in t, bad
    return t


# 0.21.1: Protoss enemies warp in defenders at a base structure when Raynor or the allies push in (like the 0.20.8 Zerg drop).
PD = r'''
// 0.21.1 (user 2026-12-06 "적군 지원"): Protoss enemies warp in defenders at a base structure (trial values, like 0.20.8).
const fixed gv_rmPDCD = 30.0;
const int gv_rmPDCap = 40;
const int gv_rmPDMin = 3;
trigger gt_rmPD;
fixed gv_rmPDNext;
unitgroup gv_rmPDUnits;

bool gt_rmPD_Func (bool testConds, bool runActions) {
    point home = gf_rmVHTarget();
    unitgroup mains = UnitGroupEmpty();
    unitfilter alive = UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32)));
    unit best = null;
    int bestN = 0;
    int owner = 0;
    string[32] kind;
    point[32] at;
    actor[32] fx;
    int n = 0;
    int room;
    int p;
    int i;
    int t;
    int k;
    int cnt;
    int c;
    point pt;
    point go;
    unit u;
    if (!runActions || gv_gameOver) { return true; }
    if (GameGetMissionTime() < gv_rmPDNext) { return true; }
    for (p = 2; p <= 6; p += 2) {
        if (!gv_rmEHOn[p]) { continue; }
        UnitGroupAddUnitGroup(mains, UnitGroup("Nexus", p, RegionEntireMap(), alive, 0));
        UnitGroupAddUnitGroup(mains, UnitGroup("Gateway", p, RegionEntireMap(), alive, 0));
        UnitGroupAddUnitGroup(mains, UnitGroup("WarpGate", p, RegionEntireMap(), alive, 0));
        UnitGroupAddUnitGroup(mains, UnitGroup("CyberneticsCore", p, RegionEntireMap(), alive, 0));
        UnitGroupAddUnitGroup(mains, UnitGroup("Forge", p, RegionEntireMap(), alive, 0));
        UnitGroupAddUnitGroup(mains, UnitGroup("WarpPrismPhasing", p, RegionEntireMap(), alive, 0));
    }
    for (i = 1; i <= UnitGroupCount(mains, c_unitCountAll); i += 1) {
        u = UnitGroupUnit(mains, i);
        c = UnitGroupCount(gf_rmZDIntruders(UnitGetPosition(u)), c_unitCountAlive);
        if (c > bestN) { bestN = c; best = u; }
    }
    if (best == null || bestN < gv_rmPDMin) { return true; }
    owner = UnitGetOwner(best);
    room = gv_rmPDCap - UnitGroupCount(UnitGroupFilter(null, c_playerAny, gv_rmPDUnits, alive, 0), c_unitCountAlive);
    if (room <= 0) { return true; }
    gv_rmPDNext = GameGetMissionTime() + gv_rmPDCD;
    for (k = 3; k >= 0; k -= 1) {
        if (k == 0) { cnt = libNtve_gf_DifficultyValueInt(4, 5, 6, 8); }
        else if (k == 1) { cnt = libNtve_gf_DifficultyValueInt(1, 2, 3, 4); }
        else if (k == 2) { cnt = libNtve_gf_DifficultyValueInt(0, 1, 1, 2); }
        else { cnt = libNtve_gf_DifficultyValueInt(0, 1, 1, 2); }
        for (i = 0; i < cnt && n < 32 && n < room; i += 1) {
            pt = null;
            for (t = 0; t < 10; t += 1) {
                pt = PointWithOffsetPolar(UnitGetPosition(best), RandomFixed(4.0, 8.0), RandomFixed(0.0, 360.0));
                if (PointPathingPassable(pt) && (home == null || PointPathingIsConnected(pt, home))) { break; }
                pt = null;
            }
            if (pt == null) { continue; }
            if (k == 0) { kind[n] = "Zealot"; } else if (k == 1) { kind[n] = "Stalker"; } else if (k == 2) { kind[n] = "Sentry"; } else { kind[n] = "Immortal"; }
            at[n] = pt;
            fx[n] = libNtve_gf_CreateModelAtPoint("ProtossUnitBirth", pt);
            ActorSend(fx[n], "AnimPlay Warp Birth NonLooping");
            n += 1;
        }
    }
    if (n == 0) { gv_rmPDNext = GameGetMissionTime() + 3.0; return true; }
    pt = UnitGetPosition(best);
    Wait(2.5, c_timeGame);
    u = UnitGroupClosestToPoint(gf_rmZDIntruders(pt), pt);
    go = pt;
    if (u != null) { go = UnitGetPosition(u); }
    for (i = 0; i < n; i += 1) {
        if (gv_gameOver || !UnitIsAlive(best) || UnitGetOwner(best) != owner) { break; }
        UnitCreate(1, kind[i], 0, owner, at[i], 270.0);
        if (UnitLastCreated() == null) { continue; }
        AISetUnitScriptControlled(UnitLastCreated(), true);
        UnitGroupAdd(gv_rmPDUnits, UnitLastCreated());
        UnitIssueOrder(UnitLastCreated(), OrderTargetingPoint(AbilityCommand("attack", 0), go), c_orderQueueReplace);
    }
    Wait(6.0, c_timeGame);
    for (i = 0; i < n; i += 1) {
        if (fx[i] != null) { ActorSend(fx[i], "Destroy"); }
    }
    return true;
}

void gf_rmPDInit () {
    if (gt_rmPD != null) { return; }
    gv_rmPDUnits = UnitGroupEmpty();
    gt_rmPD = TriggerCreate("gt_rmPD_Func");
    TriggerAddEventTimePeriodic(gt_rmPD, 3.0, c_timeGame);
}

// 0.21.1: scripted Protoss warp-in counts get the common wave x1.25 (rounded up), then the AI-slot multiplier of the
// enemy one step up (easy 1.25, normal 1.35, hard 1.5, very hard = elite 1.8) and the mission-time ramp (0.7 -> 1.4).
int gf_rm21Q (int n) {
    int d = PlayerDifficulty(1);
    fixed m = gv_rmEliteWaveMult;
    if (n <= 0) { return 0; }
    if (d <= 1) { m = gv_rmWaveMult3; } else if (d == 2) { m = gv_rmWaveMult4; } else if (d == 3) { m = gv_rmWaveMult5; }
    return gf_rmWaveN((n*5+3)/4, m);
}

'''


def free_block(mod):
    a = mod.index('// 0.4.109: Hyperion mercenary contracts bought for free')
    b = mod.index('bool gt_Initialization_Func (bool testConds, bool runActions) {')
    t = mod[a:b]
    g0 = t.index('// 0.20.9 (user 2026-12-05): an infested refinery'); g1 = t.index('bool gt_rmRefHelp_Func')
    t = t[:g0] + t[g1:]
    assert 'gt_rmGeyser' not in t and 'gt_rmAdvCon_Func' in t and 'void gf_rmFreeMercContracts' in t
    return t


def script(raw, mod):
    a, b, c, _ = blocks(mod)
    inits = re.sub(r'\b(g[vft])_m20_', r'\1_m21_', inits_of(mod))
    assert '_m20_' not in inits and 'gf_rmLabInit();' in inits
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    # Scripted warp-in waves: scale the count inside the two warp-in functions.
    t = sub1(t, '    // Implementation\n    auto6E2B3EC3_n = lp_count;\n',
             '    // Implementation\n    auto6E2B3EC3_n = gf_rm21Q(lp_count);  // RM 0.21.1\n')
    t = sub1(t, '    // Implementation\n    if ((lp_count >= 1)) {\n        lv_unitInterval = (360.0 / IntToFixed(lp_count));',
             '    // Implementation\n    lp_count = gf_rm21Q(lp_count);  // RM 0.21.1\n    if ((lp_count >= 1)) {\n        lv_unitInterval = (360.0 / IntToFixed(lp_count));')
    # Viking kill counter also counts the mercenary Vikings.
    t = sub1(t, '(UnitGetType(libNtve_gf_KillingUnit()) == "VikingAssault") || (UnitGetType(libNtve_gf_KillingUnit()) == "VikingFighter")',
             '(UnitGetType(libNtve_gf_KillingUnit()) == "VikingAssault") || (UnitGetType(libNtve_gf_KillingUnit()) == "VikingFighter")'
             ' || (UnitGetType(libNtve_gf_KillingUnit()) == "HelsAngelAssault") || (UnitGetType(libNtve_gf_KillingUnit()) == "HelsAngelFighter")')
    inc = 'include "TriggerLibs/CampaignLib"\n'
    mark = '\n// @@RM_SPLIT@@\n'
    a, b, c = adapt(a + mark + b + mark + c + mark).split(mark)[:3]
    t = sub1(t, inc, inc + a)
    t = sub1(t, 'void InitGlobals () {', 'void gf_rmPDInit ();\n' + b + PD + 'void InitGlobals () {')
    t = sub1(t, 'bool gt_Initialization_Func (bool testConds, bool runActions) {', free_block(mod) + 'bool gt_Initialization_Func (bool testConds, bool runActions) {')
    t = sub1(t, '    libCamp_gf_LoadCampaignData(libCamp_ge_MapID_MapTHanson03A);\n',
             '    libCamp_gf_LoadCampaignData(libCamp_ge_MapID_MapTHanson03A);\n'
             '    // 0.4.109: every Hyperion mercenary contract that is not locked counts as bought, free (user 2026-10-25).\n'
             '    gf_rmFreeMercContracts();\n'
             '    TriggerExecute(TriggerCreate("gt_rmAdvCon_Func"), false, false);\n'
             '    TriggerExecute(TriggerCreate("gt_rmRefHelp_Func"), false, false);\n')
    t = sub1(t, '    libCamp_gf_PurchaseStorymodeTech();\n', '    libCamp_gf_PurchaseStorymodeTech();\n    gf_m21_Init();\n')
    t = sub1(t, '    AICampaignStart(gv_pLAYER02_PROTOSS);\n', '    // 7-1: enemy AI one step up (0.6.18), before the campaign AI starts.\n'
             + ''.join(f'    gf_rmAIUp({p});\n' for p in ENEMIES) + '    AICampaignStart(gv_pLAYER02_PROTOSS);\n')
    t = sub1(t, '    gv_gameOn = true;\n    TriggerExecute(gt_ColonistsWander, true, false);\n',
             '    gf_m21_Start();\n    gv_gameOn = true;\n    TriggerExecute(gt_ColonistsWander, true, false);\n')
    t = sub1(t, 'void InitMap () {\n', c + 'void InitMap () {\n')
    t = sub1(t, 'void InitMap () {\n    InitLibs();\n    InitGlobals();\n    InitTriggers();\n}',
             'void InitMap () {\n    InitLibs();\n'
             '    TriggerAddEventTimePeriodic(TriggerCreate("gt_rmDefBoost_Func"), 2.0, c_timeGame);  // 0.11.9\n'
             '    AchievementsDisable(1);\n    InitGlobals();\n    InitTriggers();\n'
             '    // 0.11.3: mod set-up after the original triggers are registered (a mod error cannot stop them).\n' + inits + '}')
    for bad in ('_m20_', 'THanson02', 'MapTHanson02', 'gf_rmGeyserInit'):
        assert bad not in t, bad
    return t.replace('\n', '\r\n').encode('utf-8')


def objects(data):
    root = E.fromstring(data)
    rich = gas = ref = 0
    for el in root:
        if el.tag != 'ObjectUnit': continue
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
    assert (rich, gas, ref) == (7, 2, 1), (rich, gas, ref)
    return E.tostring(root, encoding='utf-8', xml_declaration=True)


def mapinfo(d):
    shift = d.index(b'\x01\x01\x00\x00\x00', 0x90) - 0xa2
    co = 0x87 + shift
    count = int.from_bytes(d[co:co + 4], 'little')
    pos = 0xa2 + shift
    seen = []
    for _ in range(1, count):
        seen.append(d[pos]); pos = d.index(0, pos + 26) + 1
    assert seen == [1, 2, 3, 4, 5, 6, 7], seen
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


# ---------------- Viking mercenaries and research (all factory maps + this map) ----------------
NOTE = (' 히페리온 무기고에서 사지 않았을 때 미션 안에서 연구합니다.', ' Researched in the mission when not bought at the Hyperion Armory.')
MODNOTE = (' (협동전 연구를 바탕으로 한 모드 연구)', ' (Mod research based on a co-op upgrade)')
COST = '<Resource index="Minerals" value="100" /><Resource index="Vespene" value="100" />'
# (button, upgrade, research index, col, hotkey, icon, name, tooltip)
ITEMS = [
    ('RMA_Ripwave', 'HALORockets', 21, 0, 'R', 'Assets\\Textures\\btn-techupgrade-terran-ripwavemissiles.dds', RIP,
     ('전투기 모드 헬의 천사의 미사일이 대상 주위의 공중 유닛에게도 범위 피해를 줍니다.' + NOTE[0],
      "Hel's Angels in Fighter Mode deal splash damage to nearby air units." + NOTE[1])),
    ('RMA_Phobos', 'AresClassWeaponsSystemViking', 22, 1, 'P', 'Assets\\Textures\\btn-techupgrade-terran-jotunboosters.dds', PHO,
     ('헬의 천사의 사거리가 전투기 모드 2, 돌격 모드 1 늘어납니다.' + NOTE[0],
      "Hel's Angels range +2 in Fighter Mode and +1 in Assault Mode." + NOTE[1])),
    ('RMC_VikingWild', 'RMC_VikingWild', 23, 2, 'W', 'Assets\\Textures\\btn-ability-hornerhan-viking-missileupgrade.dds', WILD,
     ('전투기 모드 헬의 천사의 공격 주기가 2초에서 1.5초로 줄어듭니다.' + MODNOTE[0],
      "Hel's Angels in Fighter Mode attack every 1.5 seconds instead of 2." + MODNOTE[1])),
    ('RMC_VikingShred', 'RMC_VikingShred', 24, 3, 'S', 'Assets\\Textures\\btn-ability-hornerhan-viking-piercingattacks.dds', SHRED,
     ('돌격 모드 헬의 천사의 공격력이 18에서 24로 늘어납니다.' + MODNOTE[0],
      "Hel's Angels in Assault Mode deal 24 damage instead of 18." + MODNOTE[1])),
]
VUPG = ('<CUpgrade id="RMA_VikingUnlocked"><Race value="Terr" /><Flags index="UpgradeCheat" value="0" /></CUpgrade>'
        '<CUpgrade id="RMC_VikingWild"><Race value="Terr" /><Flags index="UpgradeCheat" value="0" /><MaxLevel value="1" />'
        '<Icon value="Assets\\Textures\\btn-ability-hornerhan-viking-missileupgrade.dds" /><Name value="Upgrade/Name/RMC_VikingWild" />'
        '<Alert value="ResearchComplete" /><AffectedUnitArray value="HelsAngelFighter" />'
        '<EffectArray Reference="Weapon,WreckingCrewFighter,Period" Value="-0.5" /></CUpgrade>'
        '<CUpgrade id="RMC_VikingShred"><Race value="Terr" /><Flags index="UpgradeCheat" value="0" /><MaxLevel value="1" />'
        '<Icon value="Assets\\Textures\\btn-ability-hornerhan-viking-piercingattacks.dds" /><Name value="Upgrade/Name/RMC_VikingShred" />'
        '<Alert value="ResearchComplete" /><AffectedUnitArray value="HelsAngelAssault" />'
        '<EffectArray Reference="Effect,WreckingCrewAssault,Amount" Value="6" /></CUpgrade>')
VSCRIPT = ('// 0.21.1: Viking research gate (Viking unlocked or a Viking / Hel\'s Angel owned), checked every second.\n'
           'trigger gt_rm21Viking;\n\n'
           'bool gf_rm21Has (string t) {\n'
           '    return UnitGroupCount(UnitGroup(t, 1, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32))), 0), c_unitCountAlive) > 0;\n}\n\n'
           'bool gt_rm21Viking_Func (bool testConds, bool runActions) {\n'
           '    if (!runActions) { return true; }\n'
           '    if (TechTreeUpgradeCount(1, "RMA_VikingUnlocked", c_techCountQueuedOrBetter) == 0 && (TechTreeAbilityIsAllowed(1, AbilityCommand("StarportTrain", 4))\n'
           '        || gf_rm21Has("VikingFighter") || gf_rm21Has("VikingAssault") || gf_rm21Has("HelsAngelFighter") || gf_rm21Has("HelsAngelAssault"))) {\n'
           '        TechTreeUpgradeAddLevel(1, "RMA_VikingUnlocked", 1);\n    }\n'
           '    return true;\n}\n\n'
           'void gf_rm21VikingInit () {\n'
           '    if (gt_rm21Viking != null) { return; }\n'
           '    // Raynor\'s Vikings are the Wings of Liberty mercenary Hel\'s Angels (rule 3), player 1 only.\n'
           '    CatalogFieldValueSet(c_gameCatalogAbil,"StarportTrain","InfoArray[Train5].Unit[0]",1,"HelsAngelFighter");\n'
           '    CatalogFieldValueSet(c_gameCatalogButton,"VikingFighter","Icon",1,"Assets\\\\Textures\\\\btn-unit-terran-vikingmercenary-fighter.dds");\n'
           '    CatalogFieldValueSet(c_gameCatalogButton,"VikingFighter","Name",1,"Button/Name/RM21_HelsAngel");\n'
           '    CatalogFieldValueSet(c_gameCatalogButton,"VikingFighter","Tooltip",1,"Button/Tooltip/RM21_HelsAngel");\n'
           '    TechTreeUnitAllow(1, "HelsAngelFighter", true);\n'
           '    TechTreeUnitAllow(1, "HelsAngelAssault", true);\n'
           '    TechTreeUpgradeAllow(1, "RMA_VikingUnlocked", true);\n'
           '    TechTreeUpgradeAllow(1, "HALORockets", true);\n'
           '    TechTreeUpgradeAllow(1, "AresClassWeaponsSystemViking", true);\n'
           '    TechTreeUpgradeAllow(1, "RMC_VikingWild", true);\n'
           '    TechTreeUpgradeAllow(1, "RMC_VikingShred", true);\n'
           + ''.join(f'    TechTreeAbilityAllow(1, AbilityCommand("StarportTechLabResearch", {n - 1}), true);\n' for n in (21, 22, 23, 24)) +
           '    gt_rm21Viking = TriggerCreate("gt_rm21Viking_Func");\n'
           '    TriggerAddEventTimePeriodic(gt_rm21Viking, 1.0, c_timeGame);\n}\n\n')
SIEGE = re.compile(r'( *)else if \(t=="SiegeTank"\) \{ libNtve_gf_ReplaceUnit\(u,"SiegeBreaker",libNtve_ge_ReplaceUnitOptions_OldUnitsRelative\); \}\n')


def viking(files):
    strs = {'Upgrade/Name/RMC_VikingWild': f'{WILD[0]} /// {WILD[1]}', 'Upgrade/Name/RMC_VikingShred': f'{SHRED[0]} /// {SHRED[1]}',
            'Button/Name/RM21_HelsAngel': f'{HA[0]} /// {HA[1]}',
            'Button/Tooltip/RM21_HelsAngel': ('바이킹 용병입니다. 전투기 모드에서는 공중 유닛을, 돌격 모드에서는 지상 유닛을 공격합니다. '
                                             '/// Mercenary Vikings. Attacks air units in Fighter Mode and ground units in Assault Mode.')}
    hk = {}
    btn = abil = req = node = card = ''
    for bid, upg, n, col, key, icon, (nk, ne), (tk, te) in ITEMS:
        btn += (f'<CButton id="{bid}"><Icon value="{icon}" /><Name value="Button/Name/{bid}" /><Tooltip value="Button/Tooltip/{bid}" />'
                f'<Hotkey value="Button/Hotkey/{bid}" /><TooltipFlags index="ShowLevel" value="0" /></CButton>')
        abil += (f'<InfoArray index="Research{n}" Time="60" Upgrade="{upg}">{COST}<Button DefaultButtonFace="{bid}" State="Available" '
                 f'Requirements="{bid}Learn" /></InfoArray>')
        card += f'<LayoutButtons Face="{bid}" Type="AbilCmd" AbilCmd="StarportTechLabResearch,Research{n}" Row="2" Column="{col}" />'
        req += f'<CRequirement id="{bid}Learn"><NodeArray index="Show" Link="{bid}Show" /><NodeArray index="Use" Link="{bid}Show" /></CRequirement>'
        node += (f'<CRequirementCountUpgrade id="{bid}Queued"><Count Link="{upg}" State="QueuedOrBetter" /></CRequirementCountUpgrade>'
                 f'<CRequirementNot id="{bid}NotQueued"><OperandArray index="0" value="{bid}Queued" /></CRequirementNot>'
                 f'<CRequirementAnd id="{bid}Show"><OperandArray value="{bid}NotQueued" /><OperandArray value="RMA_VikingGate" /></CRequirementAnd>')
        strs[f'Button/Name/{bid}'] = f'{nk} 연구 /// Research {ne}'
        strs[f'Button/Tooltip/{bid}'] = f'{tk} /// {te}'
        hk[bid] = key
    node += '<CRequirementCountUpgrade id="RMA_VikingGate"><Count Link="RMA_VikingUnlocked" State="CompleteOnly" /></CRequirementCountUpgrade>'
    changed = set()
    for m in VIKING_MAPS:
        P = lambda f: f'{m}.SC2Map/{GD}{f}'
        t = files[P('unitdata.xml')].decode('utf-8')
        for u in ('StarportTechLab', 'StarportTechReactor'):
            if not re.search(r'<CUnit id="%s"[^>]*>' % u, t):
                t = end_insert(t, f'<CUnit id="{u}"><CardLayouts index="0"></CardLayouts></CUnit>')
            b = first(t, 'CUnit', u)
            c0 = re.search(r'<CardLayouts index="0">(.*?)</CardLayouts>', b.group(0), re.S)
            assert c0 and not re.search(r'Row="2" Column="[0-3]"', c0.group(1)), (m, u)
            p = b.start() + c0.end(1); t = t[:p] + card + t[p:]
        files[P('unitdata.xml')] = t.encode('utf-8')
        t = files[P('abildata.xml')].decode('utf-8')
        if not re.search(r'<CAbilResearch id="StarportTechLabResearch"[^>]*>', t):
            t = end_insert(t, '<CAbilResearch id="StarportTechLabResearch"></CAbilResearch>')
        b = first(t, 'CAbilResearch', 'StarportTechLabResearch')
        assert all(f'index="Research{n}"' not in b.group(0) for n in (21, 22, 23, 24)), m
        p = b.end() - len('</CAbilResearch>'); files[P('abildata.xml')] = (t[:p] + abil + t[p:]).encode('utf-8')
        for f, x in (('buttondata.xml', btn), ('requirementdata.xml', req), ('requirementnodedata.xml', node), ('upgradedata.xml', VUPG)):
            t = files[P(f)].decode('utf-8'); assert 'RMA_VikingUnlocked' not in t and 'RMA_Ripwave' not in t and 'RMA_VikingGate' not in t, (m, f)
            files[P(f)] = end_insert(t, x).encode('utf-8')
        for f in ('unitdata.xml', 'abildata.xml', 'buttondata.xml', 'requirementdata.xml', 'requirementnodedata.xml', 'upgradedata.xml'):
            E.fromstring(files[P(f)]); changed.add(P(f))
        k = f'{m}.SC2Map/mapscript.galaxy'; t = files[k].decode('utf-8-sig'); nl = '\r\n' if '\r\n' in t else '\n'; t = t.replace('\r\n', '\n')
        t, n = SIEGE.subn(lambda x: x.group(0)
                          + f'{x.group(1)}else if (t=="VikingFighter") {{ libNtve_gf_ReplaceUnit(u,"HelsAngelFighter",libNtve_ge_ReplaceUnitOptions_OldUnitsRelative); }}\n'
                          + f'{x.group(1)}else if (t=="VikingAssault") {{ libNtve_gf_ReplaceUnit(u,"HelsAngelAssault",libNtve_ge_ReplaceUnitOptions_OldUnitsRelative); }}\n', t)
        assert n >= 1, (m, n)
        a = 'void InitMap () {\n'; assert t.count(a) == 1; t = t.replace(a, VSCRIPT + a)
        a = '    gf_rm14TankInit();\n'; assert t.count(a) == 1, m; t = t.replace(a, a + '    gf_rm21VikingInit();\n')
        files[k] = t.replace('\n', nl).encode('utf-8'); changed.add(k)
        k = f'{m}.SC2Map/{KO}'
        ko = set_lines(files[k], strs); V35.gate('kokr', ko); files[k] = ko; changed.add(k)
        for loc in V35.OTHER_LOCALES:
            q = f'{m}.SC2Map/{loc}.sc2data/localizeddata/gamestrings.txt'; files[q] = V35.other_locale(ko); changed.add(q)
        for loc in LOCS:
            q = f'{m}.SC2Map/{loc}.sc2data/localizeddata/gamehotkeys.txt'
            files[q] = set_lines(files[q], {f'Button/Hotkey/{b}': h for b, h in hk.items()}); changed.add(q)
    return changed


def build(source, folder, output):
    if output.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(source) as prev:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt').splitlines()
        assert not any(n.startswith(DST) for n in prev.namelist())
        files = {k: prev.read(k) for k in prev.namelist()}
        files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
        new = port(files, folder)
        files.update(new)
        changed = viking(files) | set(new) | {'metadata.txt'}
        ko = files[DST + KO]
        V35.gate('kokr', ko)
        for loc in V35.OTHER_LOCALES:
            files[f'{DST}{loc}.sc2data/localizeddata/gamestrings.txt'] = V35.other_locale(ko)
        for name in files:
            if name.startswith(DST) and name not in new: new[name] = files[name]
        for name, data in files.items():
            if name.startswith(DST) and (name.endswith('.xml') or name.endswith('/objects')): E.fromstring(data)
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
    print(output, len(new), 'THanson03A files')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path); p.add_argument('folder', type=Path); p.add_argument('output', type=Path)
    a = p.parse_args(); build(a.source, a.folder, a.output)
