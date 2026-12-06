#!/usr/bin/env python3
"""0.21.2 -> 0.21.3: 헤이븐의 몰락(THanson03B) 초반 울트라 급습 수정 (사용자 2026-12-06 "왜 초반부터 울트라가 내 기지에 급습하지?").

원인: 0.21.2가 저그 방어 투하 앵커에 감염된 거주지(InfestableHut·InfestableBiodome)·바이로페이지를 넣었다. 레이너 본진 바로 옆
거주 건물(66,140)이 처음부터 감염되는데, 시작 해병·화염방사병(43,137)과 23칸 거리라 25칸 침입 조건에 걸려 시작하자마자
울트라가 섞인 투하가 와서 레이너 기지로 공격 이동했다 (원작 첫 울트라 공세는 약 9분 40초).
수정: 거주지·바이로페이지 앵커를 빼고, 레이너 본진(gf_rmVHTarget)에서 40칸 안 앵커는 쓰지 않는다 (시험값).

또 (사용자 "방어는 방어만 해야지"): 적 방어 투하·소환(저그 투하 ZD — TRaynor03·TTosh01·THanson01·TTychus03·THanson02·
THanson03B·THanson03A, 프로토스 소환 PD — THanson03A, 자치령 투하 — THorner02)이 침입자 쪽으로 공격 이동하던 것을
자기 기지(앵커) 자리로 공격 이동하게 바꾸고, 자기 착지 지점(통행 가능·레이너 본진과 연결)을 유닛 사용자 값 13·14에 적어 둔다. 3초마다 착지 지점에서 14칸
(시험값 gv_rmLeashR)보다 멀어진 투하 병력은 그 자리로 이동 명령(쫓아가지 않고 돌아옴).
Game not run.

Usage: python3 tools/build_v0_21_3.py <0.21.2 zip> <new output zip>
"""
import argparse, copy, sys, zipfile
from pathlib import Path

OLD, NEW = b'version=0.21.2', b'version=0.21.3'
K = 'THanson03B.SC2Map/mapscript.galaxy'
LEASH_MAPS = ['TRaynor03', 'TTosh01', 'THanson01', 'TTychus03', 'THanson02', 'THanson03B', 'THanson03A', 'THorner02']
HELPER = '''// 0.21.3 (user "defence must only defend"): enemy defence drops stay at their base anchor (custom values 13/14).
const fixed gv_rmLeashR = 14.0;
void gf_rmLeash (unitgroup g) {
    unit u;
    int i;
    point a;
    for (i = 1; i <= UnitGroupCount(g, c_unitCountAll); i += 1) {
        u = UnitGroupUnit(g, i);
        if (u == null || !UnitIsAlive(u)) { continue; }
        a = Point(UnitGetCustomValue(u, 13), UnitGetCustomValue(u, 14));
        if (DistanceBetweenPoints(UnitGetPosition(u), a) <= gv_rmLeashR) { continue; }
        UnitIssueOrder(u, OrderTargetingPoint(AbilityCommand("move", 0), a), c_orderQueueReplace);
    }
}

'''


def rep(t, a, b, n=1):
    assert t.count(a) == n, (a, t.count(a))
    return t.replace(a, b)


def leash(t, m):
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    assert 'gf_rmLeash' not in t
    if m == 'THorner02':
        t = rep(t, 'bool gt_m9_DomDrop_Func (bool testConds, bool runActions) {', HELPER + 'bool gt_m9_DomDrop_Func (bool testConds, bool runActions) {')
        t = rep(t, '    if (!runActions || gv_gameOver || !gv_m9_started) { return true; }\n    if (GameGetMissionTime() < gv_m9_domNext)',
                '    if (!runActions || gv_gameOver || !gv_m9_started) { return true; }\n    gf_rmLeash(gv_m9_domUnits);\n    if (GameGetMissionTime() < gv_m9_domNext)')
        t = rep(t, '    go = null;\n    if (u != null) { go = UnitGetPosition(u); }\n', '    go = c;  // 0.21.3: guard the fortress, never chase\n')
        t = rep(t, '        UnitGroupAdd(gv_m9_domUnits, UnitLastCreated());\n',
                '        UnitGroupAdd(gv_m9_domUnits, UnitLastCreated());\n        UnitSetCustomValue(UnitLastCreated(), 13, PointGetX(at[i]));\n        UnitSetCustomValue(UnitLastCreated(), 14, PointGetY(at[i]));\n')
    else:
        t = rep(t, 'bool gt_rmZD_Func (bool testConds, bool runActions) {', HELPER + 'bool gt_rmZD_Func (bool testConds, bool runActions) {')
        groups = [('ZD', 'gv_rmZDUnits')] + ([('PD', 'gv_rmPDUnits')] if m == 'THanson03A' else [])
        for tag, g in groups:
            t = rep(t, '    if (!runActions || gv_gameOver) { return true; }\n    if (GameGetMissionTime() < gv_rm%sNext)' % tag,
                    '    if (!runActions || gv_gameOver) { return true; }\n    gf_rmLeash(%s);\n    if (GameGetMissionTime() < gv_rm%sNext)' % (g, tag))
            t = rep(t, '        UnitGroupAdd(%s, UnitLastCreated());\n' % g,
                    '        UnitGroupAdd(%s, UnitLastCreated());\n        UnitSetCustomValue(UnitLastCreated(), 13, PointGetX(at[i]));\n        UnitSetCustomValue(UnitLastCreated(), 14, PointGetY(at[i]));\n' % g)
        t = rep(t, '    go = pt;\n    if (u != null) { go = UnitGetPosition(u); }\n', '    go = pt;  // 0.21.3: guard the base anchor, never chase\n', len(groups))
    return t.replace('\n', nl)


def fix(t):
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    for line in ('        UnitGroupAddUnitGroup(mains, UnitGroup("InfestableHut", p, RegionEntireMap(), alive, 0));  // infested colonies (owner 3/7)\n',
                 '        UnitGroupAddUnitGroup(mains, UnitGroup("InfestableBiodome", p, RegionEntireMap(), alive, 0));\n',
                 '        UnitGroupAddUnitGroup(mains, UnitGroup("Virophage", p, RegionEntireMap(), alive, 0));\n'):
        assert t.count(line) == 1, line
        t = t.replace(line, '')
    s = ('    for (i = 1; i <= UnitGroupCount(mains, c_unitCountAll); i += 1) {\n'
         '        u = UnitGroupUnit(mains, i);\n'
         '        c = UnitGroupCount(gf_rmZDIntruders(UnitGetPosition(u)), c_unitCountAlive);\n')
    assert t.count(s) == 1
    t = t.replace(s, ('    for (i = 1; i <= UnitGroupCount(mains, c_unitCountAll); i += 1) {\n'
                      '        u = UnitGroupUnit(mains, i);\n'
                      '        // 0.21.3: no defence drop from anchors next to Raynor\'s base (starting army must not trigger it).\n'
                      '        if (home != null && DistanceBetweenPoints(UnitGetPosition(u), home) < 40.0) { continue; }\n'
                      '        c = UnitGroupCount(gf_rmZDIntruders(UnitGetPosition(u)), c_unitCountAlive);\n'))
    assert 'Infestable' not in t[t.index('bool gt_rmZD_Func'):t.index('void gf_rmZDInit')]
    return t.replace('\n', nl)


def build(source, output):
    if output.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(source) as prev:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt').splitlines()
        files = {k: prev.read(k) for k in prev.namelist()}
        files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
        files[K] = fix(files[K].decode('utf-8')).encode('utf-8')
        for m in LEASH_MAPS:
            k = m + '.SC2Map/mapscript.galaxy'
            files[k] = leash(files[k].decode('utf-8'), m).encode('utf-8')
        try:
            with zipfile.ZipFile(output, 'x') as out:
                for info in prev.infolist():
                    out.writestr(copy.copy(info), files[info.filename], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(output) as out:
                assert out.testzip() is None
                for n in prev.namelist():
                    if n not in ('metadata.txt', K) and not any(n == m + '.SC2Map/mapscript.galaxy' for m in LEASH_MAPS): assert out.read(n) == prev.read(n), n
        except BaseException:
            output.unlink(missing_ok=True); raise
    print(output)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path); p.add_argument('output', type=Path)
    a = p.parse_args(); build(a.source, a.output)
