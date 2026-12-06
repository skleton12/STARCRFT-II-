#!/usr/bin/env python3
"""0.20.13 -> 0.20.14: 고급 건설로 정제소도 여럿이 짓게 (사용자 2026-12-06 "정제소만 않됀다").

짓는 중인 정제소를 SCV로 오른쪽 클릭하면 엔진이 '같이 짓기' 대신 '가스 채취' 명령을 줘서(정제소만 그럼)
고급 건설이 정제소에 안 먹었다. 히페리온 고급 건설(AdvancedConstruction)이 있을 때 14개 미션 맵 스크립트가
0.5초마다 레이너의 짓는 중 정제소(일반·풍부)를 보고, 짓는 SCV가 일하는 동안(진행이 오를 때) 그 정제소를
목표로 채취 명령을 받은 다른 SCV(3.5칸 안, 최대 9기)마다 원작 고급 건설과 같은 +60% 속도를 더한다.
99%까지만 올리고 마지막은 원래 건설이 끝낸다. Game not run.
Usage: python3 tools/build_v0214.py <0.20.13 zip> <new output zip>
"""
import sys, zipfile

OLD, NEW = b'version=0.20.13', b'version=0.20.14'
FUNC = '''bool gt_rmRefHelp_Func (bool testConds, bool runActions) {
    unitgroup g;
    unitgroup s;
    unit u;
    unit w;
    order o;
    int i;
    int j;
    int n;
    fixed cur;
    fixed last;
    fixed tgt;
    while (true) {
        Wait(0.5, c_timeGame);
        if (TechTreeUpgradeCount(1, "AdvancedConstruction", c_techCountCompleteOnly) == 0) { continue; }
        g = UnitGroup(null, 1, RegionEntireMap(), UnitFilter((1 << c_targetFilterStructure), 0, 0, 0), 0);
        i = 1;
        while (i <= UnitGroupCount(g, c_unitCountAll)) {
            u = UnitGroupUnit(g, i);
            i += 1;
            if (UnitGetType(u) != "Refinery" && UnitGetType(u) != "RefineryRich") { continue; }
            if (!UnitTestState(u, c_unitStateUnderConstruction)) { continue; }
            cur = UnitGetProgressComplete(u, 1);
            last = UnitGetCustomValue(u, 11);
            tgt = UnitGetCustomValue(u, 12);
            if (last <= 0.0 || cur < last) { last = cur; tgt = 0.0; }
            n = 0;
            s = UnitGroup("SCV", 1, RegionCircle(UnitGetPosition(u), 3.5), UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32))), 0);
            j = 1;
            while (j <= UnitGroupCount(s, c_unitCountAll) && n < 9) {
                w = UnitGroupUnit(s, j);
                j += 1;
                if (UnitOrderCount(w) == 0) { continue; }
                o = UnitOrder(w, 0);
                if (OrderGetTargetUnit(o) != u) { continue; }
                if (AbilityCommandGetAbility(OrderGetAbilityCommand(o)) != "SCVHarvest") { continue; }
                n += 1;
            }
            if (cur > last && n > 0) {
                tgt = tgt + (cur - last) * 0.6 * IntToFixed(n);
                j = FloorI(cur + tgt);
                if (j > 99) { j = 99; }
                if (IntToFixed(j) > cur) {
                    UnitSetProgressComplete(u, 1, j);
                    last = UnitGetProgressComplete(u, 1);
                    tgt = tgt - (last - cur);
                    if (tgt < 0.0) { tgt = 0.0; }
                    cur = last;
                }
            }
            UnitSetCustomValue(u, 11, cur);
            UnitSetCustomValue(u, 12, tgt);
        }
    }
    return true;
}

'''
DEF = 'bool gt_rmAdvCon_Func (bool testConds, bool runActions) {'
CALL = 'TriggerExecute(TriggerCreate("gt_rmAdvCon_Func"), false, false);'


def fix(t):
    eol = '\r\n' if '\r\n' in t else '\n'
    assert t.count(DEF) == 1 and t.count(CALL) == 1 and 'gt_rmRefHelp_Func' not in t
    t = t.replace(DEF, FUNC.replace('\n', eol) + DEF)
    i = t.index(CALL); s = t.rindex(eol, 0, i) + len(eol); ind = t[s:i]
    j = i + len(CALL)
    return t[:j] + eol + ind + 'TriggerExecute(TriggerCreate("gt_rmRefHelp_Func"), false, false);' + t[j:]


def build(src, out):
    n = 0
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zo:
        for info in zi.infolist():
            d = zi.read(info); f = info.filename
            if f.lower().endswith('metadata.txt'):
                assert OLD in d; d = d.replace(OLD, NEW)
            elif f.endswith('mapscript.galaxy') and DEF.encode() in d:
                d = fix(d.decode('utf-8')).encode('utf-8'); n += 1
            zo.writestr(info, d)
    assert n == 14, n
    print('maps', n)


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
