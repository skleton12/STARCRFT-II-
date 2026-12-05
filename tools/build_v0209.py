#!/usr/bin/env python3
"""0.20.8 -> 0.20.9: 감염된 정제소가 부서져도 가스 간헐천이 남게 (사용자 2026-12-05 "그 감염된 정제소 파괴되면 가스까지 파괴되는거 없엘수 있니?").

20번 발병(THanson02): 원작 감염된 정제소 2곳(Id 449 (122.5,29.5)·450 (118.5,157.5), 3번 감염된 피난민)은 간헐천 없이 맵에 놓인 건물이라
부서지면 가스도 같이 사라졌다. 감염된 정제소가 죽으면 그 자리에 중립 가스 간헐천(VespeneGeyser)을 만든다.
매장량은 정제소에 남아 있던 양, 그 값을 못 읽거나 0이면 2250(원작 일반 간헐천 기본, 시험값). 일반 간헐천이라 SCV로 정제소를 지어 캘 수 있다.
Game not run. Usage: python3 tools/build_v0209.py <0.20.8 zip> <new output zip>
"""
import copy, sys, zipfile

OLD, NEW = b'version=0.20.8', b'version=0.20.9'
MAP = 'THanson02'
CODE = r'''// 0.20.9 (user 2026-12-05): an infested refinery leaves its vespene geyser behind when destroyed.
trigger gt_rmGeyser;

bool gt_rmGeyser_Func (bool testConds, bool runActions) {
    unit u = EventUnit();
    point p;
    int amt;
    if (u == null || UnitGetType(u) != "InfestedRefinery") { return true; }
    if (!runActions) { return true; }
    p = UnitGetPosition(u);
    amt = UnitGetPropertyInt(u, c_unitPropResources, c_unitPropCurrent);
    if (amt <= 0) { amt = 2250; }
    UnitCreate(1, "VespeneGeyser", c_unitCreateIgnorePlacement, 0, p, 270.0);
    if (UnitLastCreated() != null) { UnitSetPropertyInt(UnitLastCreated(), c_unitPropResources, amt); }
    return true;
}

void gf_rmGeyserInit () {
    if (gt_rmGeyser != null) { return; }
    gt_rmGeyser = TriggerCreate("gt_rmGeyser_Func");
    TriggerAddEventUnitDied(gt_rmGeyser, null);
}

'''
KEY = 'void gf_rmFreeMercContracts () {'
CALL = '    gf_rmFreeMercContracts();'


def fix(t):
    assert 'gt_rmGeyser' not in t and t.count(KEY) == 1 and t.count(CALL) == 1
    eol = '\r\n' if '\r\n' in t else '\n'
    i = t.index(KEY)
    t = t[:i] + CODE.replace('\n', eol) + t[i:]
    i = t.index(CALL) + len(CALL)
    return t[:i] + eol + '    gf_rmGeyserInit(); // 0.20.9' + t[i:]


def build(src, out):
    rep = {}
    with zipfile.ZipFile(src) as z:
        for n in z.namelist():
            if n.endswith('metadata.txt'):
                b = z.read(n); assert OLD in b; rep[n] = b.replace(OLD, NEW)
        g = f'{MAP}.SC2Map/mapscript.galaxy'
        rep[g] = fix(z.read(g).decode('utf-8')).encode('utf-8')
        with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
            for i in z.infolist():
                w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(out) as w: assert w.testzip() is None
    print('ok', out, len(rep))


if __name__ == '__main__': build(*sys.argv[1:])
