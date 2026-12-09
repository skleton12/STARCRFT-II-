#!/usr/bin/env python3
"""Add All In (TValerian03) to the 0.26.4 CCM ZIP."""

import argparse
import copy
import math
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import build_v0_26_1 as previous
from build_v051 import sub1
from build_v0627 import UPT
from build_v0111 import blocks, ENV, GD, KO
from build_v0121 import inits_of

ROOT = Path(__file__).resolve().parents[1]
ORIGINALS = ROOT / 'maps/original_wol'
SCRATCH = Path('/tmp/claude-0/-home-user-STARCRFT-II-/d7576364-813e-517a-b931-9cf4de12ac31/scratchpad')
DONOR = 'TValerian02B.SC2Map/'
MAP = 'TValerian03.SC2Map/'
ENEMIES = (2, 3, 4, 5)
ALLIES = [*previous.ALLIES, (10, b'Terr', '자치령', 'Dominion')]
# The five active original player records follow neutral, so new names start at 06.
NAMES = {f'MapInfo/Player{index:02d}/Name': (ko, en)
         for index, (_, _, ko, en) in enumerate(ALLIES, 6)}
COMMAND_CENTER = (113.5, 46.5)
# 시험값: Casual, Normal, Hard, Brutal.
ROSTER = (
    ('RMK_MarineMengsk', (6, 6, 8, 8)),
    ('MarauderMengsk', (2, 3, 3, 4)),
    ('RM6_Prometheus', (2, 2, 2, 2)),
    ('SiegeTankMengskSieged', (2, 2, 3, 3)),
    ('RM7_Bulwark', (2, 2, 2, 2)),
    ('VikingMengskFighter', (2, 2, 2, 2)),
    ('RavenMengsk', (1, 1, 1, 1)),
)

DOMINION = '''
// All In: the Dominion guards the artifact. Distances and timings are trial values.
const int gv_m27_dom = 10;
const fixed gv_m27_guardInterval = 3.0;
const fixed gv_m27_reinforceInterval = 60.0;
const fixed gv_m27_threatRadius = 14.0;
const fixed gv_m27_safeRadius = 12.0;
const fixed gv_m27_leash = 10.0;
const fixed gv_m27_ringInner = 5.0;
const fixed gv_m27_ringOuter = 9.0;
const int gv_m27_guardSlots = 22;
string[22] gv_m27_guardType;
unit[22] gv_m27_guardUnit;
point[22] gv_m27_guardPost;
int gv_m27_guardCount;
point gv_m27_baseAccess;
fixed gv_m27_nextDrop;
bool gv_m27_dropPending;

int gf_m27_ScriptCount (int n, int owner) {
    int slot = PlayerDifficulty(owner);
    fixed mult = gv_rmEliteWaveMult;
    if (slot <= 3) { mult = gv_rmWaveMult3; }
    else if (slot == 4) { mult = gv_rmWaveMult4; }
    else if (slot == 5) { mult = gv_rmWaveMult5; }
    return gf_rmWaveN(gf_rm20Q(n), mult);
}

void gf_m27_Wave4 (int a, int b, int c, int d, string kind) {
    gf_rmWave4(gf_rm20Q(a), gf_rm20Q(b), gf_rm20Q(c), gf_rm20Q(d), kind);
}

void gf_m27_HideAlly (int player) {
    unitgroup allies = UnitGroup(null,player,RegionEntireMap(),UnitFilter(0,0,0,0),0);
    int i;
    for (i=UnitGroupCount(allies,c_unitCountAlive); i>0; i-=1) {
        libNtve_gf_ShowHideUnit(UnitGroupUnit(allies,i),false);
    }
}

void gf_m27_DomAlliance () {
    int p;
    for (p=1; p<=9; p+=1) {
        if (p==1 || p>=8) {
            libNtve_gf_SetAlliance(gv_m27_dom,p,libNtve_ge_AllianceSetting_AllyWithSharedVision);
            libNtve_gf_SetAlliance(p,gv_m27_dom,libNtve_ge_AllianceSetting_AllyWithSharedVision);
            PlayerSetAlliance(gv_m27_dom,c_allianceIdControl,p,false);
            PlayerSetAlliance(p,c_allianceIdControl,gv_m27_dom,false);
            PlayerSetAlliance(gv_m27_dom,c_allianceIdSpend,p,false);
            PlayerSetAlliance(p,c_allianceIdSpend,gv_m27_dom,false);
        }
        else if (gf_m27_IsEnemy(p)) {
            libNtve_gf_SetAlliance(gv_m27_dom,p,libNtve_ge_AllianceSetting_Enemy);
            libNtve_gf_SetAlliance(p,gv_m27_dom,libNtve_ge_AllianceSetting_Enemy);
        }
    }
    PlayerSetColorIndex(gv_m27_dom,1,true); // Core palette red.
}

void gf_m27_SyncLine (string base, string variant) {
    int n;
    string id;
    string level;
    for (n=1; n<=3; n+=1) {
        level = IntToString(n);
        id = base + "Level" + level;
        if (TechTreeUpgradeCount(gv_m27_dom,id,c_techCountCompleteOnly)==0 &&
            (TechTreeUpgradeCount(1,id,c_techCountCompleteOnly)>0 ||
             TechTreeUpgradeCount(1,base+variant+"Level"+level,c_techCountCompleteOnly)>0)) {
            TechTreeUpgradeAddLevel(gv_m27_dom,id,1);
        }
    }
}

void gf_m27_CopyUpgrade (string id) {
    if (TechTreeUpgradeCount(1,id,c_techCountCompleteOnly)>0 &&
        TechTreeUpgradeCount(gv_m27_dom,id,c_techCountCompleteOnly)==0) {
        TechTreeUpgradeAddLevel(gv_m27_dom,id,1);
    }
}

void gf_m27_DomSync () {
    gf_m27_SyncLine("TerranInfantryWeapons","UltraCapacitors");
    gf_m27_SyncLine("TerranInfantryArmors","VanadiumPlating");
    gf_m27_SyncLine("TerranVehicleWeapons","UltraCapacitors");
    gf_m27_SyncLine("TerranVehicleArmors","VanadiumPlating");
    gf_m27_SyncLine("TerranShipWeapons","UltraCapacitors");
    gf_m27_SyncLine("TerranShipArmors","VanadiumPlating");
    gf_m27_CopyUpgrade("RMPL_InfW4");
    gf_m27_CopyUpgrade("RMPL_InfW5");
    gf_m27_CopyUpgrade("RMPL_InfA4");
    gf_m27_CopyUpgrade("RMPL_InfA5");
}

unitgroup gf_m27_ArtifactEnemies (point center, fixed radius) {
    return UnitGroupAlliance(gv_m27_dom,c_unitAllianceEnemy,RegionCircle(center,radius),
        UnitFilter(0,0,(1 << c_targetFilterMissile),
            (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32))),0);
}

bool gf_m27_PostOpen (point at, int slot) {
    int i;
    if (at==null || gv_m27_baseAccess==null || !PointPathingPassable(at) ||
        !PointPathingIsConnected(at,gv_m27_baseAccess)) { return false; }
    if (UnitGroupCount(UnitGroup(null,c_playerAny,RegionCircle(at,1.1),
        UnitFilter(0,0,(1 << c_targetFilterMissile),
            (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32))),0),
        c_unitCountAlive)>0) { return false; }
    for (i=0; i<gv_m27_guardCount; i+=1) {
        if (i!=slot && gv_m27_guardPost[i]!=null && DistanceBetweenPoints(at,gv_m27_guardPost[i])<1.4) {
            return false;
        }
    }
    return true;
}

point gf_m27_FindPost (point center, int slot) {
    int i;
    fixed offset = RandomFixed(0.0,360.0);
    point at = gv_m27_guardPost[slot];
    if (gf_m27_PostOpen(at,slot)) { return at; }
    for (i=0; i<96; i+=1) {
        at = PointWithOffsetPolar(center,gv_m27_ringInner+IntToFixed(i % 3)*(gv_m27_ringOuter-gv_m27_ringInner)/2.0,
                                  offset+IntToFixed(i/3)*11.25);
        if (gf_m27_PostOpen(at,slot)) { return at; }
    }
    return null;
}

void gf_m27_CreateGuard (int slot) {
    unit guard;
    point at = gv_m27_guardPost[slot];
    if (at==null) { return; }
    UnitCreate(1,gv_m27_guardType[slot],0,gv_m27_dom,at,AngleBetweenPoints(UnitGetPosition(gv_artifact),at));
    guard = UnitLastCreated();
    if (guard==null) { return; }
    gv_m27_guardUnit[slot] = guard;
    AISetUnitScriptControlled(guard,true);
}

void gf_m27_GuardType (string kind, int count) {
    int i;
    for (i=0; i<count && gv_m27_guardCount<gv_m27_guardSlots; i+=1) {
        gv_m27_guardType[gv_m27_guardCount] = kind;
        gv_m27_guardCount += 1;
    }
}

void gf_m27_DomDrop (point center) {
    actor[22] pods;
    int i;
    bool[22] dropping;
    bool launched = false;
    for (i=0; i<gv_m27_guardCount; i+=1) {
        if (UnitIsAlive(gv_m27_guardUnit[i])) { continue; }
        gv_m27_guardPost[i] = gf_m27_FindPost(center,i);
        if (gv_m27_guardPost[i]==null) { continue; }
        pods[i] = libNtve_gf_CreateModelAtPoint("DropPodFalling",gv_m27_guardPost[i]);
        dropping[i] = true;
        launched = true;
    }
    if (!launched) { return; }
    Wait(2.5,c_timeGame);
    for (i=0; i<gv_m27_guardCount; i+=1) {
        if (!dropping[i]) { continue; }
        if (pods[i]!=null) { ActorSend(pods[i],"AnimBracketStop BSD"); }
        if (!gv_gameOver && !gv_inCinematic && UnitIsAlive(gv_artifact) &&
            gf_m27_PostOpen(gv_m27_guardPost[i],i)) {
            gf_m27_CreateGuard(i);
        }
    }
}

unit gf_m27_GuardTarget (unit guard, unitgroup threats) {
    unit best = null;
    unit enemy;
    fixed distance;
    fixed nearest = 100.0;
    int i;
    int plane;
    for (i=UnitGroupCount(threats,c_unitCountAlive); i>0; i-=1) {
        enemy = UnitGroupUnit(threats,i);
        if (!libNtve_gf_UnitIsVisibleToPlayer(enemy,gv_m27_dom)) { continue; }
        plane = c_planeGround;
        if (UnitTestPlane(enemy,c_planeAir)) { plane = c_planeAir; }
        if (!UnitWeaponsPlaneTest(guard,plane)) { continue; }
        distance = DistanceBetweenPoints(UnitGetPosition(guard),UnitGetPosition(enemy));
        if (distance<nearest) {
            best = enemy;
            nearest = distance;
        }
    }
    return best;
}

bool gt_m27_DomGuard_Func (bool testConds, bool runActions) {
    point center;
    point at;
    point goal;
    unitgroup threats;
    unit guard;
    unit enemy;
    string kind;
    int i;
    if (!runActions || gv_gameOver || gv_inCinematic || !UnitIsAlive(gv_artifact)) { return true; }
    center = UnitGetPosition(gv_artifact);
    threats = gf_m27_ArtifactEnemies(center,gv_m27_threatRadius);
    gf_m27_DomSync();
    for (i=0; i<gv_m27_guardCount; i+=1) {
        guard = gv_m27_guardUnit[i];
        if (!UnitIsAlive(guard)) { continue; }
        at = UnitGetPosition(guard);
        kind = gv_m27_guardType[i];
        enemy = gf_m27_GuardTarget(guard,threats);
        if (kind=="SiegeTankMengskSieged") {
            if (enemy!=null && DistanceBetweenPoints(at,UnitGetPosition(enemy))<=13.0) {
                UnitIssueOrder(guard,OrderTargetingUnit(AbilityCommand("attack",0),enemy),c_orderQueueReplace);
            }
            continue;
        }
        goal = gv_m27_guardPost[i];
        if (DistanceBetweenPoints(at,center)>gv_m27_leash || enemy==null || kind=="RavenMengsk") {
            if (DistanceBetweenPoints(at,goal)>0.8) {
                UnitIssueOrder(guard,OrderTargetingPoint(AbilityCommand("move",0),goal),c_orderQueueReplace);
            }
            else if (UnitOrderHasAbil(guard,"attack")) {
                UnitIssueOrder(guard,Order(AbilityCommand("stop",0)),c_orderQueueReplace);
            }
            continue;
        }
        goal = UnitGetPosition(enemy);
        if (DistanceBetweenPoints(center,goal)>gv_m27_leash-1.0) {
            goal = PointWithOffsetPolar(center,gv_m27_leash-1.0,AngleBetweenPoints(center,goal));
        }
        if (kind=="VikingMengskFighter" || (PointPathingPassable(goal) && PointPathingIsConnected(at,goal))) {
            UnitIssueOrder(guard,OrderTargetingPoint(AbilityCommand("attack",0),goal),c_orderQueueReplace);
        }
    }
    if (!gv_m27_dropPending && GameGetMissionTime()>=gv_m27_nextDrop) {
        gv_m27_nextDrop = GameGetMissionTime()+gv_m27_reinforceInterval;
        if (UnitGroupCount(gf_m27_ArtifactEnemies(center,gv_m27_safeRadius),c_unitCountAlive)==0) {
            gv_m27_dropPending = true;
            gf_m27_DomDrop(center);
            gv_m27_dropPending = false;
        }
    }
    return true;
}

void gf_m27_DomStart () {
    int i;
    point center = UnitGetPosition(gv_artifact);
    point cc = UnitGetPosition(UnitFromId(1));
    point at;
    for (i=0; i<16; i+=1) {
        at = PointWithOffsetPolar(cc,4.5,IntToFixed(i)*22.5);
        if (PointPathingPassable(at)) {
            gv_m27_baseAccess = at;
            break;
        }
    }
@ROSTER@
    gf_m27_DomSync();
    for (i=0; i<gv_m27_guardCount; i+=1) {
        gv_m27_guardPost[i] = gf_m27_FindPost(center,i);
        gf_m27_CreateGuard(i);
    }
    gv_m27_nextDrop = GameGetMissionTime()+gv_m27_reinforceInterval;
    TriggerAddEventTimePeriodic(TriggerCreate("gt_m27_DomGuard_Func"),gv_m27_guardInterval,c_timeGame);
}
'''


def rename(script):
    return re.sub(r'\b(g[vft])_m26_', r'\1_m27_', script)


def adapt_mod(script):
    script = rename(script)
    edits = (
        ('// Mission 26 = TValerian02B. Allies 8/9, enemies 3-7/10. Original 8/9 moved to 12/13.',
         '// All In: Raynor 1, Zerg 2-5, allied Purifiers 8, Primal Zerg 9 and Dominion 10.'),
        ('docs/missions/26_shatter_the_sky.md', 'docs/missions/27_all_in.md'),
        ('return ((p>=3 && p<=7) || p==10);', 'return (p>=2 && p<=5);'),
        ('Point(173.5,155.5)', 'Point(113.5,46.5)'),
        ('Point(166.0,151.0)', 'Point(107.0,51.0)'),
        ('Point(169.0,151.0)', 'Point(110.0,54.0)'),
        ('Point(167.5,151.0)', 'Point(108.5,53.5)'),
        ('Point(166.5+1.0*i,151.0)', 'Point(107.5+1.0*i,53.5)'),
        ('Point(165.5,152.0)', 'Point(108.5,54.5)'),
        ('    gf_rmEnemyFastProd(3,7);\n    gf_rmEnemyFastProd(10,10);', '    gf_rmEnemyFastProd(2,5);'),
        ('for (p=1;p<=13;p+=1)', 'for (p=1;p<=10;p+=1)'),
        ('else if (p==1 || (p>=8 && p<=9) || p==13)', 'else if (p==1 || (p>=8 && p<=10))'),
        ('UnitGroupAlliance(3,c_unitAllianceEnemy,', 'UnitGroupAlliance(2,c_unitAllianceEnemy,'),
        ('return CeilingI(IntToFixed(n)*mult*gf_rmWaveRamp());',
         'return MinI(150,CeilingI(IntToFixed(n)*mult*gf_rmWaveRamp()));'),
        ('\n'.join(f'    gf_rmZergBuff({p});' for p in (3, 4, 5, 6, 7, 10)),
         '\n'.join(f'    gf_rmZergBuff({p});' for p in ENEMIES)),
    )
    for old, new in edits:
        script = sub1(script, old, new, 4 if old == 'Point(173.5,155.5)' else 1)
    return script


def scale_waves(script):
    # The fourth count and the unit type can be expressions containing commas.
    # Keep those expressions intact and scale all four counts in the wrapper.
    script, count = re.subn(r'\bAIAttackWaveAddUnits4\(', 'gf_m27_Wave4(', script)
    assert count >= 60, count
    script = sub1(script, 'auto02214A1F_ae = lp_number;',
                  'auto02214A1F_ae = lp_number;\n'
                  '    if (lp_unitType != "Leviathan") { auto02214A1F_ae = gf_m27_ScriptCount(lp_number,gv_nextWavePlayer); }')
    script = sub1(script, 'libNtve_gf_UnitCreateFacingPoint(lp_qty, lp_type,',
                  'libNtve_gf_UnitCreateFacingPoint(gf_m27_ScriptCount(lp_qty,gv_pLAYER_ZERG_MAIN), lp_type,')
    start = script.index('bool gt_SpawnDropPod_Func (')
    end = script.index('\n}\n', start)
    drop, count = re.subn(
        r'UnitCreateFacingPoint\((libNtve_gf_DifficultyValueInt\([^)]*\)),',
        r'UnitCreateFacingPoint(gf_m27_ScriptCount(\1,gv_pLAYER_ZERG_SPECIAL),',
        script[start:end])
    assert count == 2, count
    return script[:start] + drop + script[end:]


def patch_script(raw, mod):
    mod = mod.decode('utf-8-sig').replace('\r\n', '\n')
    includes, common, tail, _ = blocks(mod)
    common = adapt_mod(common)
    roster = '\n'.join(
        f'    gf_m27_GuardType("{kind}",libNtve_gf_DifficultyValueInt({",".join(map(str, counts))}));'
        for kind, counts in ROSTER)
    common += DOMINION.replace('@ROSTER@', roster)
    script = scale_waves(raw.decode('utf-8-sig').replace('\r\n', '\n'))
    for difficulty in ('Advanced', 'Expert'):
        start = script.index(f'bool gt_ZergUpgrades{difficulty}_Func (')
        end = script.index('\n}\n', start)
        body, count = re.subn(r'gf_WaitMinutes\((\d+\.0), c_timeAI\);',
                             rf'gf_WaitMinutes(\1 * {UPT}, c_timeAI);', script[start:end])
        assert count, difficulty
        script = script[:start] + body + script[end:]
    script = sub1(script, '        TechTreeUpgradeAddLevel(autoF78CF180_var, lp_upgrade, 1);',
                  '        if (TechTreeUpgradeCount(autoF78CF180_var,lp_upgrade,c_techCountCompleteOnly)==0) {\n'
                  '            TechTreeUpgradeAddLevel(autoF78CF180_var,lp_upgrade,1);\n'
                  '        }')
    inc = 'include "TriggerLibs/CampaignLib"\n'
    script = sub1(script, inc, inc + rename(includes))
    init_globals = 'void InitGlobals () {'
    script = sub1(script, init_globals, common + init_globals)
    init = 'bool gt_Initialization_Func (bool testConds, bool runActions) {'
    script = sub1(script, init, rename(previous.PORT25.free_block(mod)) + init)
    load = '    libCamp_gf_LoadCampaignData(libCamp_ge_MapID_MapTValerian03);\n'
    script = sub1(script, load, load + '    gf_rmFreeMercContracts();\n'
                  '    TriggerExecute(TriggerCreate("gt_rmAdvCon_Func"), false, false);\n'
                  '    TriggerExecute(TriggerCreate("gt_rmRefHelp_Func"), false, false);\n')
    tech = '    libCamp_gf_PurchaseStorymodeTech();\n'
    script = sub1(script, tech, tech + '    gf_m27_Init();\n    gf_m27_DomAlliance();\n')
    ai = '    AICampaignStart(gv_pLAYER_ZERG_MAIN);\n'
    script = sub1(script, ai, ''.join(f'    gf_rmAIUp({p});\n' for p in ENEMIES) + ai)
    start = '    TriggerExecute(gt_KerriganPing, true, false);\n'
    script = sub1(script, start, '    gf_m27_Start();\n    gf_m27_Reapers();\n    gf_m27_DomStart();\n' + start)
    victory = '    gv_inCinematic = true;\n    CinematicFade(false, 1.0, c_fadeStyleNormal, ColorWithAlpha(0.00, 0.00, 0.00, 0.00), 0.0, false);\n'
    hide = ''.join(f'    gf_m27_HideAlly({slot});\n' for slot, *_ in ALLIES)
    script = sub1(script, victory, victory + hide)
    init_map = 'void InitMap () {\n    InitLibs();\n    InitGlobals();\n    InitTriggers();\n}'
    script = sub1(script, init_map, rename(tail) + 'void InitMap () {\n    InitLibs();\n'
                  '    TriggerAddEventTimePeriodic(TriggerCreate("gt_rmDefBoost_Func"), 2.0, c_timeGame);\n'
                  '    AchievementsDisable(1);\n    InitGlobals();\n    InitTriggers();\n'
                  + rename(inits_of(mod)) + '}')
    assert '_m26_' not in script and 'gf_rmDefVariant(kind)' in script and 'RM26_CreeperSwoop' in script
    return previous.RICH25.script(script.replace('\n', '\r\n').encode(), mod.encode())


def patch_objects(raw):
    root = ET.fromstring(raw)
    counts = dict.fromkeys(previous.RESOURCE_TYPES, 0)
    for unit in root.iter('ObjectUnit'):
        assert int(unit.get('Player', '0')) not in (8, 9, 10), unit.attrib
        kind = unit.get('UnitType')
        if kind not in previous.RESOURCE_TYPES:
            continue
        x, y = map(float, unit.get('Position').split(',')[:2])
        if math.dist((x, y), COMMAND_CENTER) > 16:
            continue
        rich, default, numerator, denominator = previous.RESOURCE_TYPES[kind]
        unit.set('UnitType', rich)
        unit.set('Resources', str(int(unit.get('Resources', default)) * numerator // denominator))
        for resource in unit.findall('Resources'):
            resource.set('Value', str(int(resource.get('Value')) * numerator // denominator))
        counts[kind] += 1
    assert counts == {'MineralField': 16, 'VespeneGeyser': 0, 'Refinery': 3}, counts
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


def patch_mapinfo(raw):
    shift = raw.index(b'\x01\x01\x00\x00\x00', 0x90)-0xa2
    count_at = 0x87+shift
    count = int.from_bytes(raw[count_at:count_at+4], 'little')
    assert count == 6
    pos = 0xa2+shift
    for player in range(1, count):
        assert raw[pos] == player, (player, raw[pos])
        pos = raw.index(0, pos+26)+1
    # These records have no start location or decal, and use AI controller type 2.
    records = b''.join(bytes([slot, 2]) + b'\0'*3 + b'\xff'*4 + race + b'\0'*14
                       for slot, race, _, _ in ALLIES)
    return (raw[:count_at] + (count+len(ALLIES)).to_bytes(4, 'little')
            + raw[count_at+4:pos] + records + raw[pos:])


def port(source):
    folder = ORIGINALS / 'tvalerian03'
    original = {path.relative_to(folder).as_posix(): path.read_bytes()
                for path in folder.rglob('*') if path.is_file()}
    donor = {name[len(DONOR):]: source.read(name) for name in source.namelist()
             if name.startswith(DONOR)}
    files = dict(original)
    # As in 0.26.1, the full donor mod catalogs and assets keep the transitive
    # closure intact, including actor events that point back to the hire units.
    for name, data in donor.items():
        if name.lower().startswith('assets/') or name.lower().endswith('gamehotkeys.txt'):
            files[name] = data
        elif name.startswith(GD) and name not in ENV:
            files[name] = previous.merge(data, original[name]) if name in original else data
    units = ET.fromstring(files[GD + 'unitdata.xml'])
    missing = {kind for kind, _ in ROSTER} - {unit.get('id') for unit in units}
    assert not missing, missing
    original_keys = {line.split('=', 1)[0]
                     for line in (ORIGINALS / 'tvalerian02b' / KO).read_text('utf-8-sig').splitlines()
                     if '=' in line}
    strings = previous.strings(original[KO], donor[KO], original_keys)
    files[KO] = previous.set_strings(strings, {key: f'{ko} /// {en}' for key, (ko, en) in NAMES.items()})
    previous.V35.gate('kokr', files[KO])
    for locale in previous.V35.OTHER_LOCALES:
        files[f'{locale}.sc2data/localizeddata/gamestrings.txt'] = previous.V35.other_locale(files[KO])
    files['mapinfo'] = patch_mapinfo(original['mapinfo'])
    saved = previous.V514.NAMES
    previous.V514.NAMES = NAMES
    try:
        files['documentheader'] = previous.V514.set_header(original['documentheader'])
    finally:
        previous.V514.NAMES = saved
    files['objects'] = patch_objects(original['objects'])
    files['mapscript.galaxy'] = patch_script(original['mapscript.galaxy'], donor['mapscript.galaxy'])
    for name, data in files.items():
        if name.endswith('.xml') or name == 'objects':
            ET.fromstring(data)
    return files


def build(source, output):
    with zipfile.ZipFile(source) as old:
        metadata = old.read('metadata.txt')
        if b'version=0.26.4' not in metadata.splitlines() or any(n.startswith(MAP) for n in old.namelist()):
            raise ValueError('Expected a 0.26.4 input ZIP without TValerian03')
        files = port(old)
        with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as new:
            try:
                for info in old.infolist():
                    data = old.read(info)
                    if info.filename == 'metadata.txt':
                        data = data.replace(b'version=0.26.4', b'version=0.27.1', 1)
                    new.writestr(copy.copy(info), data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
                for name, data in sorted(files.items()):
                    info = zipfile.ZipInfo(MAP + name, date_time=(2026, 12, 9, 0, 0, 0))
                    info.external_attr = 0o644 << 16
                    new.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
                new.close()
                with zipfile.ZipFile(output) as result:
                    assert result.testzip() is None and len(result.namelist()) == len(set(result.namelist()))
            except BaseException:
                new.close()
                output.unlink(missing_ok=True)
                raise
    print(f'{output} ({len(files)} All In files)')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, nargs='?', default=SCRATCH / 'v0264.zip')
    parser.add_argument('output', type=Path, nargs='?', default=SCRATCH / 'v0271.zip')
    args = parser.parse_args()
    build(args.source, args.output)
