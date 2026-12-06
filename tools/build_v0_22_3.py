#!/usr/bin/env python3
"""0.22.3: Talis stop fix + stuck watchdog, enemy waves lighter early / defense heavier,
ally auto transports (Purifier Warp Prism, Primal Overlord Transport). All values trial.

usage: build_v0_22_3.py SRC.zip OUT.zip
"""
import re, sys, zipfile

SRC, OUT = sys.argv[1], sys.argv[2]
OLD, NEW = b'version=0.22.2', b'version=0.22.3'

SUP = {  # support maps with the 1 s creeper hook (transports, stuck watchdog, guard cap)
    'TTychus01': 'm4', 'TTosh01': 'm5', 'THanson01': 'm6', 'TTosh02': 'm7', 'THorner01': 'm8',
    'THorner02': 'm9', 'THorner03': 'm11', 'THorner04': 'm12', 'TTychus03': 'm14',
    'TTychus02': 'm15', 'THanson02': 'm20', 'THanson03A': 'm21', 'THanson03B': 'm21b',
    'TTychus04': 'm22',
}
TALIS_MAPS = set(SUP) | {'TRaynor03'}

STUCK = r'''
// 0.22.3: ally stuck watchdog - an order that has not moved the unit for 8 s with no visible enemy near counts as idle (trial).
bool gf_rmStuck (unit u) {
    point p;
    fixed px;
    fixed py;
    if (UnitOrderCount(u) == 0) { UnitSetCustomValue(u, 22, 0.0); return true; }
    p = UnitGetPosition(u);
    px = UnitGetCustomValue(u, 20);
    py = UnitGetCustomValue(u, 21);
    if (AbsF(PointGetX(p) - px) > 0.5 || AbsF(PointGetY(p) - py) > 0.5 || UnitGetCustomValue(u, 22) == 0.0) {
        UnitSetCustomValue(u, 20, PointGetX(p));
        UnitSetCustomValue(u, 21, PointGetY(p));
        UnitSetCustomValue(u, 22, GameGetMissionTime());
        return false;
    }
    if (GameGetMissionTime() - UnitGetCustomValue(u, 22) < 8.0) { return false; }
    UnitSetCustomValue(u, 22, GameGetMissionTime());
    if (UnitGroupCount(UnitGroupAlliance(UnitGetOwner(u), c_unitAllianceEnemy, RegionCircle(p, 8.0), UnitFilter((1 << c_targetFilterVisible), 0, (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32))), 1), c_unitCountAlive) > 0) { return false; }
    return true;
}

'''

TRANS = r'''
// 0.22.3 (user 2026-12-06): ally transports - load ground units whose target is not reachable on foot and drop them near it (trial).
unit[16] gv_rmTrU;
int[16] gv_rmTrS;
point[16] gv_rmTrD;
fixed[16] gv_rmTrT;
fixed[16] gv_rmTrNext;
fixed[16] gv_rmTrR;
trigger gt_rmTr;

point gf_rmTrDrop (point x, point from) {
    point d;
    int r;
    int a;
    if (PointPathingPassable(x) && !PointPathingIsConnected(from, x)) { return x; }
    if (PointPathingPassable(x)) { return null; }
    for (r = 2; r <= 8; r += 2) {
        for (a = 0; a < 8; a += 1) {
            d = PointWithOffsetPolar(x, IntToFixed(r), IntToFixed(a * 45));
            if (PointPathingPassable(d)) {
                if (PointPathingIsConnected(from, d)) { return null; }
                return d;
            }
        }
    }
    return null;
}

point gf_rmTrNear (point x) {
    point d;
    int r;
    int a;
    if (PointPathingPassable(x)) { return x; }
    for (r = 2; r <= 10; r += 2) {
        for (a = 0; a < 8; a += 1) {
            d = PointWithOffsetPolar(x, IntToFixed(r), IntToFixed(a * 45));
            if (PointPathingPassable(d)) { return d; }
        }
    }
    return null;
}

bool gt_rmTr_Func (bool testConds, bool runActions) {
    int p;
    int i;
    int n;
    unit tr;
    unit u;
    unitgroup g;
    unitgroup cg;
    order o;
    point x;
    point d;
    string ab;
    if (!runActions) { return true; }
    for (p = 8; p <= 9; p += 1) {
        if (p == 8) { ab = "WarpPrismTransport"; g = UnitGroup("WarpPrism", p, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32))), 1); }
        else { ab = "OverlordTransport"; g = UnitGroup("OverlordTransport", p, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32))), 1); }
        tr = UnitGroupUnit(g, 1);
        if (tr != gv_rmTrU[p]) { gv_rmTrU[p] = tr; gv_rmTrS[p] = 0; }
        if (tr == null) { continue; }
        cg = UnitCargoGroup(tr);
        n = UnitGroupCount(cg, c_unitCountAlive);
        if (gv_rmTrS[p] == 1) {
            if ((n >= 1 && UnitOrderCount(tr) == 0) || GameGetMissionTime() - gv_rmTrT[p] > 12.0) {
                if (n >= 1) {
                    UnitIssueOrder(tr, OrderTargetingPoint(AbilityCommand(ab, 2), gv_rmTrD[p]), c_orderQueueReplace);
                    gv_rmTrS[p] = 2;
                    gv_rmTrT[p] = GameGetMissionTime();
                }
                else { gv_rmTrS[p] = 0; gv_rmTrNext[p] = GameGetMissionTime() + 20.0; UnitIssueOrder(tr, Order(AbilityCommand("stop", 0)), c_orderQueueReplace); }
            }
            continue;
        }
        if (gv_rmTrS[p] == 2) {
            if (n == 0 || GameGetMissionTime() - gv_rmTrT[p] > 20.0) { gv_rmTrS[p] = 0; }
            continue;
        }
        if (n > 0) {
            // Leftover cargo (failed unload): keep trying the spot, after 40 s drop at the nearest passable ground below.
            if (gv_rmTrR[p] == 0.0) { gv_rmTrR[p] = GameGetMissionTime(); }
            if (gv_rmTrD[p] == null || !PointPathingPassable(gv_rmTrD[p]) || GameGetMissionTime() - gv_rmTrR[p] > 40.0) {
                gv_rmTrD[p] = gf_rmTrNear(UnitGetPosition(tr));
            }
            if (gv_rmTrD[p] != null && UnitOrderCount(tr) == 0) { UnitIssueOrder(tr, OrderTargetingPoint(AbilityCommand(ab, 2), gv_rmTrD[p]), c_orderQueueReplace); }
            continue;
        }
        gv_rmTrR[p] = 0.0;
        if (GameGetMissionTime() < gv_rmTrNext[p]) { continue; }
        g = gf_PFX_Army(p);
        d = null;
        i = UnitGroupCount(g, c_unitCountAll);
        for ( ; i > 0 && d == null; i -= 1) {
            u = UnitGroupUnit(g, i);
            if (!UnitFilterMatch(u, p, UnitFilter((1 << c_targetFilterGround), 0, (1 << c_targetFilterAir), 0))) { continue; }
            if (UnitOrderCount(u) == 0) { continue; }
            o = UnitOrder(u, 0);
            if (OrderGetTargetType(o) == c_orderTargetPoint) { x = OrderGetTargetPoint(o); }
            else if (OrderGetTargetType(o) == c_orderTargetUnit && OrderGetTargetUnit(o) != null) { x = UnitGetPosition(OrderGetTargetUnit(o)); }
            else { continue; }
            if (DistanceBetweenPoints(UnitGetPosition(u), x) < 6.0) { continue; }
            d = gf_rmTrDrop(x, UnitGetPosition(u));
            if (d != null) { x = UnitGetPosition(u); }
        }
        if (d != null) {
            // Load up to 4 cut-off units standing near the first one found.
            n = 0;
            i = UnitGroupCount(g, c_unitCountAll);
            for ( ; i > 0 && n < 4; i -= 1) {
                u = UnitGroupUnit(g, i);
                if (!UnitFilterMatch(u, p, UnitFilter((1 << c_targetFilterGround), 0, (1 << c_targetFilterAir), 0))) { continue; }
                if (DistanceBetweenPoints(UnitGetPosition(u), x) > 10.0) { continue; }
                if (PointPathingIsConnected(UnitGetPosition(u), d)) { continue; }
                UnitIssueOrder(tr, OrderTargetingUnit(AbilityCommand(ab, 0), u), c_orderQueueAddToEnd);
                n += 1;
            }
            if (n > 0) {
                gv_rmTrD[p] = d;
                gv_rmTrNext[p] = 0.0;
                gv_rmTrS[p] = 1;
                gv_rmTrT[p] = GameGetMissionTime();
            }
            continue;
        }
        if (UnitOrderCount(tr) == 0 && UnitGroupCount(g, c_unitCountAlive) > 0) {
            x = UnitGroupCenterOfGroup(g);
            if (DistanceBetweenPoints(UnitGetPosition(tr), x) > 8.0) {
                UnitIssueOrder(tr, OrderTargetingPoint(AbilityCommand("move", 0), x), c_orderQueueReplace);
            }
        }
    }
    return true;
}

'''

DEFMUL = '''// 0.22.3 (user 2026-12-06): enemy defense drops / warp-ins x1.5 (trial).
int gf_rmDefMul (int c) { return (c * 3 + 1) / 2; }

'''

TALIS_LM_UNUSED = '''    <CEffectLaunchMissile id="RM22_TalisLM">
        <ImpactEffect value="FenixTalisAdeptDamage"/>
        <AmmoUnit value="FenixTalisAdeptWeapon"/>
        <Movers Link="FenixTalisAdeptWeapon"/>
    </CEffectLaunchMissile>
'''
PRISM_MODEL = '''    <CModel id="RM22_WarpPrismPurifier" parent="WarpPrismBase" Race="Protoss">
        <Model value="Assets\\Units\\Protoss\\WarpPrism_Purifier_Collection\\WarpPrism_Purifier_Collection.m3"/>
    </CModel>
'''
PRISM_ACTOR = '''    <CActorUnit id="WarpPrism">
        <On Terms="Behavior.RM3_AllySkin.On" Send="ModelSwap RM22_WarpPrismPurifier"/>
    </CActorUnit>
'''


def sub1(s, a, b, cnt=1):
    n = s.count(a)
    assert n == cnt, (a[:80], n)
    return s.replace(a, b)


def append_xml(s, rec, close):
    i = s.rfind(close)
    assert i > 0
    return s[:i] + rec + s[i:]


def func_body(s, header):
    i = s.find(header)
    assert i >= 0, header
    j = s.find('\n}\n', i)
    return i, j


def patch_script(m, s):
    log = []
    # Early waves lighter: ramp start 0.7 -> 0.5 (24-min value stays).
    if 'const fixed gv_rmRampStart = 0.7;' in s:
        s = sub1(s, 'const fixed gv_rmRampStart = 0.7;', 'const fixed gv_rmRampStart = 0.5;')
        log.append('ramp')
    if 'int gf_rmGuardCap () {' in s:
        s = sub1(s, 'return libNtve_gf_DifficultyValueInt(6, 8, 12, 16);', 'return libNtve_gf_DifficultyValueInt(10, 12, 18, 24);')
        log.append('guard')
    need_mul = False
    if 'bool gt_rmZD_Func' in s:
        i, j = func_body(s, 'bool gt_rmZD_Func')
        body = s[i:j]
        body2 = re.sub(r'cnt = (libNtve_gf_DifficultyValueInt\([^)]*\));', r'cnt = gf_rmDefMul(\1);', body)
        assert body2.count('gf_rmDefMul(') == 4, (m, 'ZD', body2.count('gf_rmDefMul('))
        s = s[:i] + body2 + s[j:]
        s = sub1(s, 'const int gv_rmZDCap = 45;', 'const int gv_rmZDCap = 60;')
        need_mul = True; log.append('ZD')
    if 'bool gt_rmPD_Func' in s:
        i, j = func_body(s, 'bool gt_rmPD_Func')
        body = s[i:j]
        body2 = re.sub(r'cnt = (libNtve_gf_DifficultyValueInt\([^)]*\));', r'cnt = gf_rmDefMul(\1);', body)
        assert body2.count('gf_rmDefMul(') == 4, (m, 'PD', body2.count('gf_rmDefMul('))
        s = s[:i] + body2 + s[j:]
        s = sub1(s, 'const int gv_rmPDCap = 40;', 'const int gv_rmPDCap = 60;')
        need_mul = True; log.append('PD')
    if m == 'THorner02':
        a = s.find('        if (k == 0) { cnt = libNtve_gf_DifficultyValueInt(4, 6, 8, 10); }')
        assert a > 0
        b = s.find('\n        for (i = 0;', a)
        blk = re.sub(r'cnt = (libNtve_gf_DifficultyValueInt\([^)]*\));', r'cnt = gf_rmDefMul(\1);', s[a:b])
        assert blk.count('gf_rmDefMul(') == 3
        s = s[:a] + blk + s[b:]
        s = sub1(s, 'const int gv_m9_domCap = 30;', 'const int gv_m9_domCap = 45;')
        need_mul = True; log.append('DOM')
    if need_mul:
        if 'int gf_rmGuardCap () {' in s:
            s = sub1(s, 'int gf_rmGuardCap () {', DEFMUL + 'int gf_rmGuardCap () {')
        else:
            k = s.find('const int gv_rmZDCap') if 'const int gv_rmZDCap' in s else s.find('const int gv_rmPDCap')
            s = s[:k] + DEFMUL + s[k:]
    if m in SUP:
        pfx = 'gf_' + SUP[m]
        # Stuck watchdog in the ally attack function only.
        hdr = 'void %s_Attack (int p) {' % pfx
        i, j = func_body(s, hdr)
        body = s[i:j]
        n = body.count('UnitOrderCount(u)==0')
        assert n >= 2, (m, n)
        s = s[:i] + body.replace('UnitOrderCount(u)==0', 'gf_rmStuck(u)') + s[j:]
        s = sub1(s, hdr, STUCK.lstrip('\n') + hdr)
        # Transports are not army.
        ia = 'bool %s_IsArmyType (unit u) {' % pfx
        i, j = func_body(s, ia)
        body = s[i:j]
        body = sub1(body, '    t=UnitGetType(u);\n', '    t=UnitGetType(u);\n    if (t=="WarpPrism" || t=="WarpPrismPhasing" || t=="OverlordTransport") { return false; }\n')
        s = s[:i] + body + s[j:]
        # Free transport per support call while none is alive.
        obs = 'if (UnitGroupCount(UnitGroup("Observer",p,RegionEntireMap(),UnitFilter(0,0,0,(1 << (c_targetFilterDead - 32))),0),c_unitCountAlive)==0) { %s_SupAdd(p,"Observer"); }' % pfx
        k = s.find(obs)
        assert k > 0 and s.count(obs) == 1
        e = k + len(obs)
        s = s[:e] + ('\n        // 0.22.3: one free Purifier Warp Prism (transport) while none is alive.\n'
                     '        if (UnitGroupCount(UnitGroup("WarpPrism",p,RegionEntireMap(),UnitFilter(0,0,0,(1 << (c_targetFilterDead - 32))),0),c_unitCountAlive)+UnitGroupCount(UnitGroup("WarpPrismPhasing",p,RegionEntireMap(),UnitFilter(0,0,0,(1 << (c_targetFilterDead - 32))),0),c_unitCountAlive)==0) { %s_SupAdd(p,"WarpPrism"); }' % pfx) + s[e:]
        pm = '    gv_%s_supPaid[p]=gv_%s_supN[p];\n' % (SUP[m], SUP[m])
        r = s.find(pm, e)
        assert r > 0 and r - e < 8000, m
        r += len(pm)
        s = s[:r] + ('    // 0.22.3: one free Overlord Transport while none is alive (after the paid mark: not billed).\n'
                     '    TechTreeUpgradeAddLevel(p,"overlordtransport",1-TechTreeUpgradeCount(p,"overlordtransport",c_techCountCompleteOnly));\n'
                     '    if (UnitGroupCount(UnitGroup("OverlordTransport",p,RegionEntireMap(),UnitFilter(0,0,0,(1 << (c_targetFilterDead - 32))),0),c_unitCountAlive)==0) { %s_SupAdd(p,"OverlordTransport"); }\n' % pfx) + s[r:]
        # Transport trigger, created with the creeper hook.
        ck = 'if (gt_rmCreeper == null) { gt_rmCreeper = TriggerCreate("gt_rmCreeper_Func"); TriggerAddEventTimePeriodic(gt_rmCreeper, 1.0, c_timeGame); }'
        s = sub1(s, ck, ck + '\n    if (gt_rmTr == null) { gt_rmTr = TriggerCreate("gt_rmTr_Func"); TriggerAddEventTimePeriodic(gt_rmTr, 1.0, c_timeGame); }')
        fn = 'void gf_rm14TankInit () {'
        s = sub1(s, fn, TRANS.replace('gf_PFX_Army', pfx + '_Army').lstrip('\n') + fn)
        log.append('sup')
    return s, log


zin = zipfile.ZipFile(SRC)
zout = zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED)
seen = {}
for zi in zin.infolist():
    data = zin.read(zi.filename)
    fn = zi.filename
    if fn.endswith('metadata.txt') and OLD in data:
        data = data.replace(OLD, NEW)
        seen['meta'] = 1
    mm = re.search(r'([A-Za-z0-9]+)\.SC2Map/(.*)$', fn)
    if mm:
        m, rest = mm.group(1), mm.group(2)
        if rest == 'mapscript.galaxy':
            s, log = patch_script(m, data.decode('utf-8').replace('\r\n', '\n'))
            data = s.encode('utf-8')
            if log: seen[m] = log
        elif rest == 'base.sc2data/gamedata/effectdata.xml' and m in TALIS_MAPS:
            s = data.decode('utf-8')
            if 'id="FenixTalisAdeptLM"' in s:
                i = s.find('id="FenixTalisAdeptLM"')
                j = s.find('</CEffectLaunchMissile>', i)
                blk = s[i:j]
                lines = [l for l in blk.split('\n') if 'LaunchEffect value="FenixTalisSpawnShadeSet"' not in l]
                assert len(lines) == len(blk.split('\n')) - 1, m
                s = s[:i] + '\n'.join(lines) + s[j:]
                data = s.encode('utf-8')
                seen.setdefault('talis', []).append(m)
        elif rest == 'base.sc2data/gamedata/modeldata.xml' and m in SUP:
            s = append_xml(data.decode('utf-8'), PRISM_MODEL, '</Catalog>')
            data = s.encode('utf-8'); seen.setdefault('model', []).append(m)
        elif rest == 'base.sc2data/gamedata/actordata.xml' and m in SUP:
            s = data.decode('utf-8')
            assert '<CActorUnit id="WarpPrism">' not in s, m
            s = append_xml(s, PRISM_ACTOR, '</Catalog>')
            data = s.encode('utf-8'); seen.setdefault('actor', []).append(m)
    ni = zipfile.ZipInfo(fn, zi.date_time)
    ni.external_attr = 0o644 << 16
    ni.compress_type = zipfile.ZIP_DEFLATED
    zout.writestr(ni, data)
zout.close()
for k, v in seen.items():
    print(k, v)
assert 'meta' in seen
assert len(seen.get('talis', [])) == len(TALIS_MAPS), seen.get('talis')
assert len(seen.get('model', [])) == len(SUP) and len(seen.get('actor', [])) == len(SUP)
assert sum(1 for k, v in seen.items() if isinstance(v, list) and 'sup' in v) == len(SUP)
print('ok')
