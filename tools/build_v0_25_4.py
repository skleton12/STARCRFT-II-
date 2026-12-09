#!/usr/bin/env python3
"""0.25.3 -> 0.25.4: Char (TValerian01) Dominion base built by SCVs.

User 2026-12-08: "난 건설로봇이 여러 건물 건설하는걸 생각했는데 병영 3개 군수 항공 1개 요렇게".
- When the south zerg base is cleared, 6 Dominion SCVs (player 14) arrive and each takes one job:
  command center, 3 barracks, factory, starport, then engineering bay, 2 depots, bunker, 2 turrets.
  Real TerranBuild orders (requirements off for player 14, player 14 resources topped up; the
  Dominion's money is never Raynor's). Spots are searched near planned points.
- Fallbacks: order refused or no building 30 s after the order -> a construction site is placed and
  pushed along; a site with no progress for 10 s is pushed +7% per 2 s; 150 s after start everything
  left is finished (phase 2 only), checking for real SCV construction before placing a fallback.
- Production every 20 s (army cap 60): each finished barracks needs five free slots and spawns
  3 marines, 1 marauder, and either 1 medic or 1 firebat, alternating each cycle. Factory production
  alternates siege tank / 2 hellions and starport production cycles medivac / viking / banshee. Lost buildings are
  rebuilt by SCVs when the base is quiet; SCVs are topped up to 3 when quiet. SCVs are not army.
  All trial values.
Usage: build_v0_25_4.py <0.25.3 zip> <new out zip>
"""
import copy, re, sys, zipfile
from pathlib import Path

OLD, NEW = b'version=0.25.3', b'version=0.25.4'
SCR = 'TValerian01.SC2Map/mapscript.galaxy'
LANGS = ('kokr', 'enus', 'dede', 'eses', 'esmx', 'frfr', 'itit', 'plpl', 'ptbr', 'ruru', 'zhcn', 'zhtw')
KO_BUILD = '남쪽 저그 기지를 정화했습니다. 점막이 걷히고 자치령 건설로봇이 내려와 그 자리에 기지를 짓습니다.'
EN_BUILD = 'The southern zerg base is purged. The creep recedes and Dominion SCVs arrive to build a base there.'

DECL_OLD = '''point[12] gv_rm25BAt;
unit gv_rm25Tgt;
int gv_rm25BN;
unit[12] gv_rm25B;
string[12] gv_rm25BKind;
'''
DECL_NEW = '''point[16] gv_rm25BAt;
unit gv_rm25Tgt;
int gv_rm25BN;
unit[16] gv_rm25B;
string[16] gv_rm25BKind;
// 0.25.4: SCV construction jobs (trial values).
const int gv_rm25ScvN = 6;
const int gv_rm25ScvKeep = 3;
const fixed gv_rm25AskWait = 30.0;
const fixed gv_rm25Stall = 10.0;
const fixed gv_rm25BuildCap = 150.0;
fixed[16] gv_rm25BAsk;
unit[16] gv_rm25BScv;
point[16] gv_rm25BSpot;
int[16] gv_rm25BProg;
fixed[16] gv_rm25BProgT;
bool[16] gv_rm25BFull;
bool[16] gv_rm25BReal;
bool[16] gv_rm25BGone;
fixed gv_rm25BStart;
'''

JOBS = '''void gf_rm25Job (string k, point at) {
    if (gv_rm25BN >= 16) { return; }
    gv_rm25B[gv_rm25BN] = null;
    gv_rm25BKind[gv_rm25BN] = k;
    gv_rm25BAt[gv_rm25BN] = at;
    gv_rm25BAsk[gv_rm25BN] = 0.0;
    gv_rm25BScv[gv_rm25BN] = null;
    gv_rm25BProg[gv_rm25BN] = -1;
    gv_rm25BFull[gv_rm25BN] = false;
    gv_rm25BReal[gv_rm25BN] = false;
    gv_rm25BGone[gv_rm25BN] = false;
    gv_rm25BSpot[gv_rm25BN] = at;
    gv_rm25BN += 1;
}

int gf_rm25BuildCmd (string k) {
    // Liberty TerranBuild slots (BuildN = command N - 1).
    if (k == "CommandCenter") { return 0; }
    if (k == "SupplyDepot") { return 1; }
    if (k == "Barracks") { return 3; }
    if (k == "EngineeringBay") { return 4; }
    if (k == "MissileTurret") { return 5; }
    if (k == "Bunker") { return 6; }
    if (k == "Factory") { return 10; }
    if (k == "Starport") { return 11; }
    return -1;
}

unitgroup gf_rm25Scvs () {
    return UnitGroup("SCV", gv_rm25Dom, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32))), 0);
}

bool gf_rm25Busy (unit s) {
    int i;
    for (i = 0; i < gv_rm25BN; i += 1) {
        if (gv_rm25BScv[i] != s || gv_rm25BAsk[i] <= 0.0) { continue; }
        if (gv_rm25B[i] == null) { return true; }
        // codex: only a real build keeps its SCV, and only while it is still working on it.
        if (gv_rm25BReal[i] && UnitIsAlive(gv_rm25B[i]) && UnitTestState(gv_rm25B[i], c_unitStateUnderConstruction) && UnitOrderCount(s) > 0) { return true; }
    }
    return false;
}

unit gf_rm25Idle () {
    unitgroup g = gf_rm25Scvs();
    unit s;
    int i;
    for (i = 1; i <= UnitGroupCount(g, c_unitCountAll); i += 1) {
        s = UnitGroupUnit(g, i);
        if (UnitIsAlive(s) && !gf_rm25Busy(s)) { return s; }
    }
    return null;
}

void gf_rm25Track (int i, unit u) {
    gv_rm25B[i] = u;
    gv_rm25BProg[i] = -1;
    gv_rm25BProgT[i] = GameGetMissionTime();
    gv_rm25BFull[i] = false;
}

void gf_rm25Fake (int i) {
    // Fallback: a construction site without an SCV, pushed along by the tick.
    unit u;
    unit s = gv_rm25BScv[i];
    point p = UnitTypePlacementFromPoint(gv_rm25BKind[i], gv_rm25Dom, gv_rm25BAt[i], 6.0);
    if (p == null) { p = gv_rm25BAt[i]; }
    // codex: cancel the SCV's old build order so it cannot start an untracked duplicate.
    if (s != null && UnitIsAlive(s)) { UnitIssueOrder(s, Order(AbilityCommand("stop", 0)), c_orderQueueReplace); }
    gv_rm25BScv[i] = null;
    gv_rm25BSpot[i] = p;
    UnitCreate(1, gv_rm25BKind[i], c_unitCreateConstruct | c_unitCreateIgnorePlacement, gv_rm25Dom, p, 270.0);
    u = UnitLastCreated();
    if (u != null && UnitGetType(u) != gv_rm25BKind[i]) { u = null; }
    if (gv_rm25BAsk[i] <= 0.0) { gv_rm25BAsk[i] = GameGetMissionTime(); }
    gf_rm25Track(i, u);
    gv_rm25BReal[i] = false;
}

unit gf_rm25Found (int i) {
    // The building the job's SCV started at its spot (not one already tracked by another job).
    // codex: closest untracked one within 1.5 of the reserved spot (spots are kept apart in gf_rm25Assign).
    unitgroup g = UnitGroup(gv_rm25BKind[i], gv_rm25Dom, RegionCircle(gv_rm25BSpot[i], 1.5), UnitFilter((1 << c_targetFilterStructure), 0, 0, (1 << (c_targetFilterDead - 32))), 0);
    unit u;
    unit best = null;
    int j;
    int k;
    bool taken;
    for (j = 1; j <= UnitGroupCount(g, c_unitCountAll); j += 1) {
        u = UnitGroupUnit(g, j);
        taken = false;
        for (k = 0; k < gv_rm25BN; k += 1) {
            if (gv_rm25B[k] == u) { taken = true; }
        }
        if (taken) { continue; }
        if (best == null || DistanceBetweenPoints(UnitGetPosition(u), gv_rm25BSpot[i]) < DistanceBetweenPoints(UnitGetPosition(best), gv_rm25BSpot[i])) { best = u; }
    }
    return best;
}

void gf_rm25Assign (int i) {
    unit s = gf_rm25Idle();
    point p;
    int j;
    int c = gf_rm25BuildCmd(gv_rm25BKind[i]);
    if (s == null || c < 0) { return; }
    p = UnitTypePlacementFromPoint(gv_rm25BKind[i], gv_rm25Dom, gv_rm25BAt[i], 6.0);
    if (p == null) { p = gv_rm25BAt[i]; }
    // codex: do not pick a spot another pending job already reserved; try again next tick.
    for (j = 0; j < gv_rm25BN; j += 1) {
        if (j != i && gv_rm25B[j] == null && gv_rm25BAsk[j] > 0.0 && DistanceBetweenPoints(gv_rm25BSpot[j], p) < 4.0) { return; }
    }
    gv_rm25BScv[i] = s;
    gv_rm25BSpot[i] = p;
    gv_rm25BAsk[i] = GameGetMissionTime();
    if (!UnitIssueOrder(s, OrderTargetingPoint(AbilityCommand("TerranBuild", c), p), c_orderQueueReplace)) { gf_rm25Fake(i); }
    else { gv_rm25BReal[i] = true; }
}

void gf_rm25Finish (int i) {
    unit u = gv_rm25B[i];
    point at;
    if (u == null) { return; }
    at = UnitGetPosition(u);
    UnitRemove(u);
    UnitCreate(1, gv_rm25BKind[i], c_unitCreateIgnorePlacement, gv_rm25Dom, at, 270.0);
    u = UnitLastCreated();
    if (u != null && UnitGetType(u) != gv_rm25BKind[i]) { u = null; }
    gf_rm25Track(i, u);
}

'''

BUILD = '''void gf_rm25BuildStart () {
    int i;
    point p;
    gf_rm25ClearCreep();
    gv_rm25BN = 0;
    gv_rm25BStart = GameGetMissionTime();
    gv_rm25NextMake = GameGetMissionTime() + 10.0;
    // 0.25.4: the Dominion's own SCVs build the base (requirements off for this AI ally only).
    TechTreeRequirementsEnable(gv_rm25Dom, false);
    TechTreeAbilityAllow(gv_rm25Dom, AbilityCommand("TerranBuild", 0), true);
    TechTreeAbilityAllow(gv_rm25Dom, AbilityCommand("TerranBuild", 1), true);
    TechTreeAbilityAllow(gv_rm25Dom, AbilityCommand("TerranBuild", 3), true);
    TechTreeAbilityAllow(gv_rm25Dom, AbilityCommand("TerranBuild", 4), true);
    TechTreeAbilityAllow(gv_rm25Dom, AbilityCommand("TerranBuild", 5), true);
    TechTreeAbilityAllow(gv_rm25Dom, AbilityCommand("TerranBuild", 6), true);
    TechTreeAbilityAllow(gv_rm25Dom, AbilityCommand("TerranBuild", 10), true);
    TechTreeAbilityAllow(gv_rm25Dom, AbilityCommand("TerranBuild", 11), true);
    for (i = 0; i < gv_rm25ScvN; i += 1) {
        p = UnitTypePlacementFromPoint("SCV", gv_rm25Dom, gv_rm25SW, 8.0);
        if (p != null) { UnitCreate(1, "SCV", 0, gv_rm25Dom, p, 270.0); }
    }
    // Index 0 command center, 1-3 barracks, 4 factory, 5 starport (production reads these).
    gf_rm25Job("CommandCenter", Point(25.5, 25.5));
    gf_rm25Job("Barracks", Point(25.5, 36.5));
    gf_rm25Job("Barracks", Point(31.5, 41.5));
    gf_rm25Job("Barracks", Point(18.5, 40.5));
    gf_rm25Job("Factory", Point(42.5, 21.5));
    gf_rm25Job("Starport", Point(42.5, 30.5));
    gf_rm25Job("EngineeringBay", Point(54.5, 24.5));
    gf_rm25Job("SupplyDepot", Point(19.0, 18.0));
    gf_rm25Job("SupplyDepot", Point(34.0, 35.0));
    gf_rm25Job("Bunker", Point(21.5, 45.5));
    gf_rm25Job("MissileTurret", Point(45.0, 15.0));
    gf_rm25Job("MissileTurret", Point(14.0, 33.0));
}

void gf_rm25BuildTick (bool quiet) {
    int i;
    int c;
    unit u;
    point p;
    fixed now = GameGetMissionTime();
    bool all = true;
    bool force = (gv_rm25Phase == 2 && now >= gv_rm25BStart + gv_rm25BuildCap);
    PlayerModifyPropertyInt(gv_rm25Dom, c_playerPropMinerals, c_playerPropOperSetTo, 5000);
    PlayerModifyPropertyInt(gv_rm25Dom, c_playerPropVespene, c_playerPropOperSetTo, 5000);
    if (gv_rm25Phase == 3 && quiet && UnitGroupCount(gf_rm25Scvs(), c_unitCountAlive) < gv_rm25ScvKeep) {
        u = gv_rm25B[0];
        if (u != null && UnitIsAlive(u)) { p = UnitTypePlacementFromPoint("SCV", gv_rm25Dom, UnitGetPosition(u), 6.0); }
        else { p = UnitTypePlacementFromPoint("SCV", gv_rm25Dom, gv_rm25SW, 8.0); }
        if (p != null) { UnitCreate(1, "SCV", 0, gv_rm25Dom, p, 270.0); }
    }
    for (i = 0; i < gv_rm25BN; i += 1) {
        if (gv_rm25BGone[i]) {
            if (gv_rm25Phase != 3) { continue; }
            gv_rm25BGone[i] = false;
            gv_rm25B[i] = null;
            gv_rm25BAsk[i] = 0.0;
        }
        u = gv_rm25B[i];
        if (force) {
            // codex: the deadline is a hard bound — every unfinished job is finished now.
            if (u == null || !UnitIsAlive(u)) {
                gv_rm25B[i] = null;
                u = gf_rm25Found(i);
                if (u != null) {
                    gf_rm25Track(i, u);
                    gv_rm25BReal[i] = true;
                }
                else {
                    gf_rm25Fake(i);
                    u = gv_rm25B[i];
                }
                if (u == null) { gv_rm25BGone[i] = true; continue; }
            }
            if (UnitTestState(u, c_unitStateUnderConstruction)) { gf_rm25Finish(i); u = gv_rm25B[i]; }
            if (u == null || !UnitIsAlive(u)) { gv_rm25BGone[i] = true; continue; }
        }
        if (u != null && !UnitIsAlive(u)) {
            u = null;
            gv_rm25B[i] = null;
            gv_rm25BAsk[i] = 0.0;  // lost: an SCV rebuilds it
        }
        if (u == null) {
            all = false;
            if (gv_rm25BAsk[i] > 0.0) {
                u = gf_rm25Found(i);
                if (u != null) { gf_rm25Track(i, u); gv_rm25BReal[i] = true; }
                else if (now - gv_rm25BAsk[i] >= gv_rm25AskWait || gv_rm25BScv[i] == null || !UnitIsAlive(gv_rm25BScv[i])) { gf_rm25Fake(i); }
            }
            else if (gv_rm25Phase == 2 || quiet) { gf_rm25Assign(i); }
            continue;
        }
        if (!UnitTestState(u, c_unitStateUnderConstruction)) {
            if (gv_rm25BKind[i] == "Bunker" && !gv_rm25BFull[i]) {
                gv_rm25BFull[i] = true;
                UnitCargoCreate(u, "Marine", 4);
            }
            continue;
        }
        all = false;
        c = FloorI(UnitGetProgressComplete(u, 1));
        if (c > gv_rm25BProg[i]) {
            gv_rm25BProg[i] = c;
            gv_rm25BProgT[i] = now;
            continue;
        }
        if (c >= 95) {
            gf_rm25Finish(i);
            continue;
        }
        if (now - gv_rm25BProgT[i] >= gv_rm25Stall) {
            // Nobody is building it (SCV lost or fallback site): push it along.
            UnitSetProgressComplete(u, 1, MinI(c + 7, 99));
            gv_rm25BProg[i] = FloorI(UnitGetProgressComplete(u, 1));
        }
    }
    if (all && gv_rm25Phase == 2) {
        gv_rm25Phase = 3;
        gf_rm25ClearCreep();
        gf_rm25Msg("rm25/DomUp");
    }
}

bool gf_rm25Ready (int i) {
    unit b = gv_rm25B[i];
    return (b != null && UnitIsAlive(b) && !UnitTestState(b, c_unitStateUnderConstruction));
}

int gf_rm25Spawn (int i, string k, int n) {
    point at = UnitTypePlacementFromPoint(k, gv_rm25Dom, UnitGetPosition(gv_rm25B[i]), 8.0);
    if (at == null) { return 0; }
    UnitCreate(n, k, 0, gv_rm25Dom, at, 270.0);
    return n;
}

void gf_rm25Make () {
    // 0.25.4: every finished production building makes units (trial values, cap 60).
    int i;
    int have;
    if (GameGetMissionTime() < gv_rm25NextMake) { return; }
    gv_rm25NextMake = GameGetMissionTime() + 20.0;
    have = UnitGroupCount(gf_rm25Army(), c_unitCountAlive);
    for (i = 1; i <= 3; i += 1) {
        if (!gf_rm25Ready(i) || have + 5 > gv_rm25Cap) { continue; }
        have += gf_rm25Spawn(i, "Marine", 3);
        have += gf_rm25Spawn(i, "Marauder", 1);
        if (ModI(gv_rm25MakeN + i, 2) == 0) { have += gf_rm25Spawn(i, "Medic", 1); }
        else { have += gf_rm25Spawn(i, "Firebat", 1); }
    }
    if (gf_rm25Ready(4) && have + 2 <= gv_rm25Cap) {
        if (ModI(gv_rm25MakeN, 2) == 0) { have += gf_rm25Spawn(4, "SiegeTank", 1); }
        else { have += gf_rm25Spawn(4, "Hellion", 2); }
    }
    if (gf_rm25Ready(5) && have + 1 <= gv_rm25Cap) {
        if (ModI(gv_rm25MakeN, 3) == 0) { have += gf_rm25Spawn(5, "Medivac", 1); }
        else if (ModI(gv_rm25MakeN, 3) == 1) { have += gf_rm25Spawn(5, "VikingFighter", 1); }
        else { have += gf_rm25Spawn(5, "Banshee", 1); }
    }
    gv_rm25MakeN += 1;
}

'''


def rep(t, a, b, n=1):
    assert t.count(a) == n, (a[:80], t.count(a))
    return t.replace(a, b)


def script(raw):
    t = raw.decode('utf-8')
    nl = '\r\n' if 'void gf_rm25BuildStart () {\r\n' in t else '\n'
    L = lambda s: s.replace('\n', nl)
    assert 'gf_rm25Job' not in t
    t = rep(t, L(DECL_OLD), L(DECL_NEW))
    t = rep(t, L('const int gv_rm25Cap = 40;\n'), L('const int gv_rm25Cap = 60;\n'))
    # SCVs are builders, not army.
    F0 = 'UnitFilter(0, 0, (1 << c_targetFilterStructure) | (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32))), 0)'
    F1 = F0.replace('(1 << c_targetFilterMissile)', '(1 << c_targetFilterMissile) | (1 << c_targetFilterWorker)')
    t = rep(t, 'UnitGroup(null, gv_rm25Dom, RegionEntireMap(), ' + F0, 'UnitGroup(null, gv_rm25Dom, RegionEntireMap(), ' + F1)
    t = rep(t, 'UnitGroup(null, gv_rm25Dom, RegionCircle(gv_rm25Gather, 12.0), ' + F0, 'UnitGroup(null, gv_rm25Dom, RegionCircle(gv_rm25Gather, 12.0), ' + F1)
    # Replace the old site helper with the job helpers.
    a = t.index('void gf_rm25Site (string k, point at) {')
    b = t.index('void gf_rm25ClearCreep () {')
    t = t[:a] + L(JOBS) + t[b:]
    # Replace build start .. make with the SCV version.
    a = t.index('void gf_rm25BuildStart () {')
    b = t.index('bool gt_rm25Dom_Func (bool testConds, bool runActions) {')
    t = t[:a] + L(BUILD) + t[b:]
    t = rep(t, L('''    if (gv_rm25Phase >= 2) { gf_rm25BuildTick(); }
    if (gv_rm25Phase == 3) {
        gf_rm25Make();
        if (UnitGroupCount(gf_rm25Foes(gv_rm25SW, 22.0), c_unitCountAlive) == 0) { gf_rm25Rebuild(); }
    }
'''), L('''    if (gv_rm25Phase >= 2) {
        gf_rm25BuildTick(UnitGroupCount(gf_rm25Foes(gv_rm25SW, 22.0), c_unitCountAlive) == 0);
        gf_rm25Make();
    }
'''))
    assert 'gf_rm25Site' not in t and 'gf_rm25Rebuild' not in t
    return t.encode('utf-8')


def strings(raw, lang):
    t = raw.decode('utf-8-sig')
    pre = raw.startswith(b'\xef\xbb\xbf')
    lines = t.split('\n')
    hit = 0
    for i, s in enumerate(lines):
        if s.startswith('rm25/DomBuild='):
            end = '\r' if s.endswith('\r') else ''
            v = (KO_BUILD + ' /// ' + EN_BUILD) if lang == 'kokr' else EN_BUILD
            lines[i] = 'rm25/DomBuild=' + v + end
            hit += 1
    assert hit == 1, lang
    out = '\n'.join(lines).encode('utf-8')
    return (b'\xef\xbb\xbf' + out) if pre else out


def build(src, out):
    if out.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(src) as prev:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt')
        files = {k: prev.read(k) for k in prev.namelist()}
        files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
        files[SCR] = script(files[SCR])
        changed = {'metadata.txt', SCR}
        for lg in LANGS:
            k = f'TValerian01.SC2Map/{lg}.sc2data/localizeddata/gamestrings.txt'
            files[k] = strings(files[k], lg); changed.add(k)
        with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for info in prev.infolist(): z.writestr(copy.copy(info), files[info.filename])
        with zipfile.ZipFile(out) as z:
            assert z.testzip() is None and z.namelist() == prev.namelist()
            for k in prev.namelist():
                if k not in changed: assert z.read(k) == prev.read(k), k
    print(out)


if __name__ == '__main__':
    build(Path(sys.argv[1]), Path(sys.argv[2]))
