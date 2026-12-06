#!/usr/bin/env python3
"""0.21.3 -> 0.21.4: 풍부한 가스가 실제로 두 배 (사용자 2026-12-06 "기본으로 나와", "심지어 초록색 정제소", "바꿔줘").

자날 데이터: 풍부한 간헐천(RawRichVespeneGeyserGas)은 6이지만, 그 위에 지은 풍부한 정제소의 채취 행동
(HarvestableRichVespeneGeyserGas / ...Protoss)은 일반과 같은 4라서 게임에서 SCV가 4만 가져왔다.
- 레이너 풍부한 정제소가 있는 테란 미션 맵 15개: 맵 behaviordata에 HarvestableRichVespeneGeyserGas HarvestAmount 8
  (일반 4의 두 배, 공허 대전 풍부한 가스와 같은 값, 시험값). 미세 여과 +1은 그대로 얹힘(9).
- 제라툴 2~4번(풍부한 융화소): HarvestableRichVespeneGeyserGasProtoss 첫 정의에 HarvestAmount 8.
- 자동 정제소는 풍부·일반 구분이 없어 2.1초마다 4(미세 여과 5)였다. 테란 맵 15개 스크립트가 풍부한 간헐천·풍부한
  정제소 자리를 기억해 두고, 그 자리의 레이너 자동 정제소는 2.1초마다 같은 양을 한 번 더(= 8, 미세 여과 10) 준다.
  매장량에서 같이 빠진다. 기본 자동 채취가 꺼져 있으면(사령부 없음) 주지 않는다. 적 자동 정제소는 없음.
  자동 채취와 따로 도는 2.1초 주기라 틱마다 정확히 맞물리지는 않는다(평균 두 배).
Game not run.

Usage: python3 tools/build_v0_21_4.py <0.21.3 zip> <new output zip>
"""
import argparse, copy, zipfile
from pathlib import Path

OLD, NEW = b'version=0.21.3', b'version=0.21.4'
TERRAN = ['TRaynor02', 'TRaynor03', 'TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02',
          'THorner03', 'THorner04', 'TTychus03', 'TTychus02', 'THanson02', 'THanson03A', 'THanson03B']
PROTOSS = ['TZeratul02', 'TZeratul03', 'TZeratul04']
AMOUNT = 8  # trial value

TERRAN_XML = ('    <CBehaviorResource id="HarvestableRichVespeneGeyserGas">\n'
              '        <HarvestAmount value="%d"/>\n'
              '    </CBehaviorResource>\n' % AMOUNT)

SCRIPT = '''// 0.21.4 (user "rich gas gives the normal amount"): automated refineries standing on a rich geyser give the
// automatic harvest a second time (4 -> 8, micro filtering 5 -> 10). Rich spots are remembered from rich geysers and
// rich refineries of any owner (trial value).
trigger gt_rmRichAuto;
point[24] gv_rmRichSpot;
int gv_rmRichSpots;
void gf_rmRichRemember (string type) {
    unitgroup g = UnitGroup(type, c_playerAny, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32))), 0);
    int i;
    int j;
    bool known;
    point p;
    for (i = 1; i <= UnitGroupCount(g, c_unitCountAll); i += 1) {
        p = UnitGetPosition(UnitGroupUnit(g, i));
        known = false;
        for (j = 0; j < gv_rmRichSpots; j += 1) {
            if (DistanceBetweenPoints(gv_rmRichSpot[j], p) < 1.0) { known = true; break; }
        }
        if (!known && gv_rmRichSpots < 24) { gv_rmRichSpot[gv_rmRichSpots] = p; gv_rmRichSpots += 1; }
    }
}
bool gt_rmRichAuto_Func (bool testConds, bool runActions) {
    unitgroup g;
    unit u;
    int i;
    int j;
    int r;
    int d;
    bool rich;
    if (!runActions) { return true; }
    gf_rmRichRemember("RichVespeneGeyser");
    gf_rmRichRemember("RefineryRich");
    g = UnitGroup("AutomatedRefinery", 1, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterUnderConstruction - 32))), 0);
    for (i = 1; i <= UnitGroupCount(g, c_unitCountAll); i += 1) {
        u = UnitGroupUnit(g, i);
        if (UnitBehaviorCount(u, "AutoHarvestVespene") == 0 || !UnitBehaviorEnabled(u, "AutoHarvestVespene")) { continue; }
        rich = false;
        for (j = 0; j < gv_rmRichSpots; j += 1) {
            if (DistanceBetweenPoints(gv_rmRichSpot[j], UnitGetPosition(u)) < 1.0) { rich = true; break; }
        }
        if (!rich) { continue; }
        d = 4;
        if (TechTreeUpgradeCount(1, "MicroFiltering", c_techCountCompleteOnly) > 0) { d = 5; }
        r = UnitGetPropertyInt(u, c_unitPropResources, c_unitPropCurrent);
        if (r < d) { d = r; }
        if (d <= 0) { continue; }
        UnitSetPropertyInt(u, c_unitPropResources, r - d);
        PlayerModifyPropertyInt(1, c_playerPropVespene, c_playerPropOperAdd, d);
    }
    return true;
}
void gf_rmRichAutoInit () {
    if (gt_rmRichAuto != null) { return; }
    gf_rmRichRemember("RichVespeneGeyser");  // placed rich spots before anything can morph (Codex review)
    gf_rmRichRemember("RefineryRich");
    gt_rmRichAuto = TriggerCreate("gt_rmRichAuto_Func");
    TriggerAddEventTimePeriodic(gt_rmRichAuto, 2.1, c_timeGame);
}

'''


def script(t):
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    assert 'gf_rmRichAutoInit' not in t
    h = 'void InitTriggers () {\n'
    assert t.count(h) == 1
    t = t.replace(h, SCRIPT + h + '    gf_rmRichAutoInit();\n')
    return t.replace('\n', nl)


def terran_xml(t):
    assert 'HarvestableRichVespeneGeyserGas"' not in t
    i = t.rindex('</Catalog>')
    return t[:i] + TERRAN_XML + t[i:]


def protoss_xml(t):
    s = '<CBehaviorResource id="HarvestableRichVespeneGeyserGasProtoss">'
    assert t.count(s) == 1
    i = t.index(s) + len(s)
    nl = '\r\n' if '\r\n' in t else '\n'
    assert 'HarvestAmount' not in t[i:t.index('</CBehaviorResource>', i)]
    return t[:i] + nl + '        <HarvestAmount value="%d" />' % AMOUNT + t[i:]


def build(source, output):
    if output.exists(): raise ValueError('Output must be new')
    changed = {'metadata.txt'}
    with zipfile.ZipFile(source) as prev:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt').splitlines()
        files = {k: prev.read(k) for k in prev.namelist()}
        files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
        for m in TERRAN:
            k = m + '.SC2Map/mapscript.galaxy'
            files[k] = script(files[k].decode('utf-8')).encode('utf-8'); changed.add(k)
            k = m + '.SC2Map/base.sc2data/gamedata/behaviordata.xml'
            files[k] = terran_xml(files[k].decode('utf-8')).encode('utf-8'); changed.add(k)
        for m in PROTOSS:
            k = m + '.SC2Map/base.sc2data/gamedata/behaviordata.xml'
            files[k] = protoss_xml(files[k].decode('utf-8')).encode('utf-8'); changed.add(k)
        try:
            with zipfile.ZipFile(output, 'x') as out:
                for info in prev.infolist():
                    out.writestr(copy.copy(info), files[info.filename], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(output) as out:
                assert out.testzip() is None
                for n in prev.namelist():
                    if n not in changed: assert out.read(n) == prev.read(n), n
        except BaseException:
            output.unlink(missing_ok=True); raise
    print(output)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path); p.add_argument('output', type=Path)
    a = p.parse_args(); build(a.source, a.output)
