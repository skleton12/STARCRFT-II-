#!/usr/bin/env python3
"""0.20.7 -> 0.20.8: 저그 적 본진 방어 투하 (사용자 2026-12-05 "그 사령부 쪽에 방어 지원군(적)이 필요할듯 내가 다른곳 먼저가서 동맹이 뒤지게 쌔거든",
"ㅇㅇ 저그 방어군").

9번 망자의 항구 자치령 방어 투하(0.9.8)와 같은 방식을 저그 적 본진이 있는 맵(3 제로 아워·5 레드스톤·6 대피·14 위기의 뫼비우스)에 넣는다.
7-1 저그 강화를 받는 적의 부화장·번식지·군락 25칸 안에 레이너·동맹 병력(건물·일꾼 제외)이 3기 이상이면, 침입자가 가장 많은 본진 둘레 4~8칸에
저그 낙하 주머니로 저글링 6/8/10/12·바퀴 1/2/3/4·히드라 0/1/2/3을 떨어뜨린다(3초 뒤 등장). 다음 투하까지 60초, 투하 병력 동시 30기,
스크립트 조종(공세에 안 빠짐), 가장 가까운 침입자 쪽으로 공격 이동. 지나갈 수 있고 레이너 본진과 길이 이어진 자리만. 모두 시험값.
20번 발병(THanson02)은 적이 감염된 테란이라 본진(부화장)이 없어 제외.
Game not run. Usage: python3 tools/build_v0208.py <0.20.7 zip> <new output zip>
"""
import copy, sys, zipfile

OLD, NEW = b'version=0.20.7', b'version=0.20.8'
MAPS = {'TRaynor03': (10, 11), 'TTosh01': (8, 9), 'THanson01': (8, 9), 'TTychus03': (8, 9)}
CODE = r'''// 0.20.8 (user 2026-12-05): Zerg enemies drop defenders at a main base when Raynor or the allies push in (trial values, like 0.9.8).
const fixed gv_rmZDCD = 60.0;
const int gv_rmZDCap = 30;
const int gv_rmZDMin = 3;
const int gv_rmZDA1 = @A1@;
const int gv_rmZDA2 = @A2@;
trigger gt_rmZD;
fixed gv_rmZDNext;
unitgroup gv_rmZDUnits;

unitgroup gf_rmZDIntruders (point c) {
    unitgroup g = UnitGroupEmpty();
    unitfilter f = UnitFilter(0, 0, (1 << c_targetFilterStructure) | (1 << c_targetFilterMissile) | (1 << c_targetFilterWorker), (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32)));
    UnitGroupAddUnitGroup(g, UnitGroup(null, 1, RegionCircle(c, 25.0), f, 0));
    UnitGroupAddUnitGroup(g, UnitGroup(null, gv_rmZDA1, RegionCircle(c, 25.0), f, 0));
    UnitGroupAddUnitGroup(g, UnitGroup(null, gv_rmZDA2, RegionCircle(c, 25.0), f, 0));
    return g;
}

bool gt_rmZD_Func (bool testConds, bool runActions) {
    point home = gf_rmVHTarget();
    unitgroup mains = UnitGroupEmpty();
    unitfilter alive = UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32)));
    unit best = null;
    int bestN = 0;
    int owner = 0;
    string[24] kind;
    point[24] at;
    actor[24] fx;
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
    if (GameGetMissionTime() < gv_rmZDNext) { return true; }
    for (p = 2; p <= 15; p += 1) {
        if (!gv_rmEHOn[p]) { continue; }
        UnitGroupAddUnitGroup(mains, UnitGroup("Hatchery", p, RegionEntireMap(), alive, 0));
        UnitGroupAddUnitGroup(mains, UnitGroup("Lair", p, RegionEntireMap(), alive, 0));
        UnitGroupAddUnitGroup(mains, UnitGroup("Hive", p, RegionEntireMap(), alive, 0));
    }
    for (i = 1; i <= UnitGroupCount(mains, c_unitCountAll); i += 1) {
        u = UnitGroupUnit(mains, i);
        c = UnitGroupCount(gf_rmZDIntruders(UnitGetPosition(u)), c_unitCountAlive);
        if (c > bestN) { bestN = c; best = u; }
    }
    if (best == null || bestN < gv_rmZDMin) { return true; }
    owner = UnitGetOwner(best);
    room = gv_rmZDCap - UnitGroupCount(UnitGroupFilter(null, c_playerAny, gv_rmZDUnits, alive, 0), c_unitCountAlive);
    if (room <= 0) { return true; }
    gv_rmZDNext = GameGetMissionTime() + gv_rmZDCD;
    for (k = 0; k < 3; k += 1) {
        if (k == 0) { cnt = libNtve_gf_DifficultyValueInt(6, 8, 10, 12); }
        else if (k == 1) { cnt = libNtve_gf_DifficultyValueInt(1, 2, 3, 4); }
        else { cnt = libNtve_gf_DifficultyValueInt(0, 1, 2, 3); }
        for (i = 0; i < cnt && n < 24 && n < room; i += 1) {
            pt = null;
            for (t = 0; t < 10; t += 1) {
                pt = PointWithOffsetPolar(UnitGetPosition(best), RandomFixed(4.0, 8.0), RandomFixed(0.0, 360.0));
                if (PointPathingPassable(pt) && (home == null || PointPathingIsConnected(pt, home))) { break; }
                pt = null;
            }
            if (pt == null) { continue; }
            if (k == 0) { kind[n] = "Zergling"; } else if (k == 1) { kind[n] = "Roach"; } else { kind[n] = "Hydralisk"; }
            at[n] = pt;
            fx[n] = libNtve_gf_CreateModelAtPoint("ZergDropPod", pt);
            ActorSend(fx[n], "AnimPlay Drop Birth NonLooping");
            n += 1;
        }
    }
    if (n == 0) { gv_rmZDNext = GameGetMissionTime() + 3.0; return true; }
    pt = UnitGetPosition(best);
    Wait(3.0, c_timeGame);
    u = UnitGroupClosestToPoint(gf_rmZDIntruders(pt), pt);
    go = pt;
    if (u != null) { go = UnitGetPosition(u); }
    for (i = 0; i < n; i += 1) {
        if (gv_gameOver || !UnitIsAlive(best) || UnitGetOwner(best) != owner) { break; }
        UnitCreate(1, kind[i], 0, owner, at[i], 270.0);
        if (UnitLastCreated() == null) { continue; }
        AISetUnitScriptControlled(UnitLastCreated(), true);
        UnitGroupAdd(gv_rmZDUnits, UnitLastCreated());
        UnitIssueOrder(UnitLastCreated(), OrderTargetingPoint(AbilityCommand("attack", 0), go), c_orderQueueReplace);
    }
    Wait(8.0, c_timeGame);
    for (i = 0; i < n; i += 1) {
        if (fx[i] != null) { ActorSend(fx[i], "Destroy"); }
    }
    return true;
}

void gf_rmZDInit () {
    if (gt_rmZD != null) { return; }
    gv_rmZDUnits = UnitGroupEmpty();
    gt_rmZD = TriggerCreate("gt_rmZD_Func");
    TriggerAddEventTimePeriodic(gt_rmZD, 3.0, c_timeGame);
}

'''
KEY = 'void gf_rmZergBuff (int p) {'
TAIL = '    gf_rmVHZerg(p);\n}'


def fix(t, a):
    assert 'gt_rmZD' not in t and t.count(KEY) == 1
    eol = '\r\n' if '\r\n' in t else '\n'
    i = t.index(KEY)
    t = t[:i] + CODE.replace('@A1@', str(a[0])).replace('@A2@', str(a[1])).replace('\n', eol) + t[i:]
    i = t.index(KEY); tl = TAIL.replace('\n', eol); j = t.index(tl, i); assert j - i < 600
    j += len('    gf_rmVHZerg(p);')
    return t[:j] + eol + '    gf_rmZDInit(); // 0.20.8' + t[j:]


def build(src, out):
    rep = {}
    with zipfile.ZipFile(src) as z:
        for n in z.namelist():
            if n.endswith('metadata.txt'):
                b = z.read(n); assert OLD in b; rep[n] = b.replace(OLD, NEW)
        for m, a in MAPS.items():
            g = f'{m}.SC2Map/mapscript.galaxy'
            rep[g] = fix(z.read(g).decode('utf-8'), a).encode('utf-8')
        with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
            for i in z.infolist():
                w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(out) as w: assert w.testzip() is None
    print('ok', out, len(rep))


if __name__ == '__main__': build(*sys.argv[1:])
