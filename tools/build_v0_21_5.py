#!/usr/bin/env python3
"""0.21.4 -> 0.21.5: 풍부한 가스 자리 자동 정제소가 진짜 8 (사용자 2026-12-06 "자동정제소 똑같은데 뭐함").

0.21.4는 원작 자동 채취(2.1초마다 4, 글자 "+4")는 그대로 두고 스크립트가 따로 몰래 4를 더 줬다 — 화면에는 늘 +4만
보여 똑같아 보였다. 이제 풍부한 가스 자리(맵 시작·1초마다 기억)의 레이너 자동 정제소는 원작 자동 채취 행동을 떼고
모드 행동 RM21_AutoRich(2.1초마다 8, 글자 "+8") / RM21_AutoRichMF(미세 여과 10, "+10")를 단다. 원작 행동과 같은
설정(건설 중 꺼짐·채취 조건 꺼짐·바닥나면 제거)이고, 정제소 일하는 동작도 같은 이벤트로 연결한다. 스크립트 몰래 지급은
지웠다. 고갈되지 않는 자원이 바닥난 자동 정제소에 원작 행동을 다시 붙이던 줄은 모드 행동이 없을 때만 붙인다.
테란 맵 15개. 시험값. Game not run.

Usage: python3 tools/build_v0_21_5.py <0.21.4 zip> <new output zip>
"""
import argparse, copy, re, zipfile
from pathlib import Path

OLD, NEW = b'version=0.21.4', b'version=0.21.5'
TERRAN = ['TRaynor02', 'TRaynor03', 'TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02',
          'THorner03', 'THorner04', 'TTychus03', 'TTychus02', 'THanson02', 'THanson03A', 'THanson03B']
GD = '.SC2Map/base.sc2data/gamedata/'

EFFECTS = ''.join('    <CEffectModifyUnit id="%s">\n        <Resources value="-%d"/>\n'
                  '        <ResourcesHarvestedFraction value="1"/>\n    </CEffectModifyUnit>\n' % (e, n)
                  for e, n in (('RM21_AutoRich', 8), ('RM21_AutoRichMF', 10)))
BEHAVIORS = ''.join('    <CBehaviorBuff id="%s">\n        <Period value="2.1"/>\n        <PeriodicEffect value="%s"/>\n'
                    '        <RemoveValidatorArray value="AutoHarvesterFinish"/>\n        <InfoFlags index="Hidden" value="1"/>\n'
                    '        <BuffFlags index="DisableWhileUnderConstruction" value="1"/>\n'
                    '        <DisableValidatorArray value="AutoHarvesterHarvest"/>\n    </CBehaviorBuff>\n' % (b, b)
                    for b in ('RM21_AutoRich', 'RM21_AutoRichMF'))
KICKERS = ''.join('''    <CActorText id="RM21_Kicker%d">
        <Host Subject="_Unit"/>
        <FixedSize value="28"/>
        <HeightOffset value="3.500000"/>
        <AlignV value="Bottom"/>
        <Text value="Button/Tooltip/RM21_Kicker%d"/>
        <On Terms="ActorCreation" Send="TimerSet 0.100000 StartMover"/>
        <On Terms="ActorCreation" Send="TimerSet 2.000000 Die"/>
        <On Terms="ActorCreation" Send="SetOpacity 0.000000 2.000000"/>
        <On Terms="TimerExpired; TimerName StartMover" Send="Create AutomatedRefineryTextMover"/>
        <On Terms="TimerExpired; TimerName Die" Send="Destroy"/>
    </CActorText>
''' % (n, n) for n in (8, 10))


def actor_events():
    out = []
    for e, n in (('RM21_AutoRich', 8), ('RM21_AutoRichMF', 10)):
        out += ['<On Terms="Effect.%s.Start" Send="TimerKill Stopped" />' % e,
                '<On Terms="Effect.%s.Start" Send="TimerSet 5.000000 Stopped" />' % e,
                '<On Terms="Effect.%s.Start; IsStatus Mining 0" Send="AnimPlay Work Stand,Work" />' % e,
                '<On Terms="Effect.%s.Start; IsStatus Mining 0" Send="AnimGroupRemove B" />' % e,
                '<On Terms="Effect.%s.Start; IsStatus Mining 0" Send="AnimGroupApply A" />' % e,
                '<On Terms="Effect.%s.Start; IsStatus Mining 0" Send="StatusSet Mining 1" />' % e,
                '<On Terms="Behavior.%s.On" Send="SetTintColor 255,255,255" />' % e,
                '<On Terms="Behavior.%s.Off" Send="SetTintColor 255,170,170" />' % e,
                '<On Terms="Effect.%s.Start" Send="Create RM21_Kicker%d" />' % (e, n)]
    return out


NEW_FUNC = '''bool gt_rmRichAuto_Func (bool testConds, bool runActions) {
    // 0.21.5: rich-spot automated refineries swap the stock auto-harvest (4) for RM21_AutoRich (8, micro filtering 10).
    unitgroup g;
    unit u;
    int i;
    int j;
    bool rich;
    string want;
    string other;
    if (!runActions) { return true; }
    gf_rmRichRemember("RichVespeneGeyser");
    gf_rmRichRemember("RefineryRich");
    want = "RM21_AutoRich";
    other = "RM21_AutoRichMF";
    if (TechTreeUpgradeCount(1, "MicroFiltering", c_techCountCompleteOnly) > 0) { want = "RM21_AutoRichMF"; other = "RM21_AutoRich"; }
    g = UnitGroup("AutomatedRefinery", 1, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterUnderConstruction - 32))), 0);
    for (i = 1; i <= UnitGroupCount(g, c_unitCountAll); i += 1) {
        u = UnitGroupUnit(g, i);
        rich = false;
        for (j = 0; j < gv_rmRichSpots; j += 1) {
            if (DistanceBetweenPoints(gv_rmRichSpot[j], UnitGetPosition(u)) < 1.0) { rich = true; break; }
        }
        if (!rich) { continue; }
        if (UnitGetPropertyInt(u, c_unitPropResources, c_unitPropCurrent) <= 0) { continue; }
        if (UnitBehaviorCount(u, "AutoHarvestVespene") > 0) { UnitBehaviorRemove(u, "AutoHarvestVespene", 99); }
        if (UnitBehaviorCount(u, other) > 0) { UnitBehaviorRemove(u, other, 99); }
        if (UnitBehaviorCount(u, want) == 0) { UnitBehaviorAdd(u, want, u, 1); }
    }
    return true;
}
'''


def script(t):
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    a = t.index('bool gt_rmRichAuto_Func (bool testConds, bool runActions) {\n')
    b = t.index('void gf_rmRichAutoInit () {', a)
    t = t[:a] + NEW_FUNC + t[b:]
    t = t.replace('TriggerAddEventTimePeriodic(gt_rmRichAuto, 2.1, c_timeGame);', 'TriggerAddEventTimePeriodic(gt_rmRichAuto, 1.0, c_timeGame);')
    s = 'if (UnitGetType(u) == "AutomatedRefinery" && UnitBehaviorCount(u, "AutoHarvestVespene") == 0) {'
    if s in t:
        assert t.count(s) == 1
        t = t.replace(s, 'if (UnitGetType(u) == "AutomatedRefinery" && UnitBehaviorCount(u, "AutoHarvestVespene") == 0'
                         ' && UnitBehaviorCount(u, "RM21_AutoRich") == 0 && UnitBehaviorCount(u, "RM21_AutoRichMF") == 0) {')
    assert 'PlayerModifyPropertyInt(1, c_playerPropVespene, c_playerPropOperAdd, d)' not in t
    return t.replace('\n', nl)


def append(t, block):
    assert 'RM21_AutoRich' not in t and 'RM21_Kicker' not in t
    i = t.rindex('</Catalog>')
    return t[:i] + block + t[i:]


def actors(t):
    assert 'RM21_AutoRich' not in t and 'RM21_Kicker' not in t
    s = '<CActorUnit id="AutomatedRefinery">'
    assert t.count(s) == 1
    i = t.index(s) + len(s)
    nl = '\r\n' if '\r\n' in t else '\n'
    ev = ''.join(nl + '        ' + e for e in actor_events())
    t = t[:i] + ev + t[i:]
    j = t.rindex('</Catalog>')
    return t[:j] + KICKERS + t[j:]


def build(source, output):
    if output.exists(): raise ValueError('Output must be new')
    changed = {'metadata.txt'}
    with zipfile.ZipFile(source) as prev:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt').splitlines()
        files = {k: prev.read(k) for k in prev.namelist()}
        files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
        for m in TERRAN:
            def ed(k, f):
                files[k] = f(files[k].decode('utf-8')).encode('utf-8'); changed.add(k)
            ed(m + '.SC2Map/mapscript.galaxy', script)
            ed(m + GD + 'effectdata.xml', lambda t: append(t, EFFECTS))
            ed(m + GD + 'behaviordata.xml', lambda t: append(t, BEHAVIORS))
            ed(m + GD + 'actordata.xml', actors)
            locs = [k for k in files if k.startswith(m + '.SC2Map/') and k.lower().endswith('localizeddata/gamestrings.txt')]
            assert len(locs) == 12, (m, len(locs))
            for k in locs:
                t = files[k].decode('utf-8-sig')
                assert 'RM21_Kicker' not in t
                nl = '\r\n' if '\r\n' in t else '\n'
                t = t.rstrip('\r\n') + nl + 'Button/Tooltip/RM21_Kicker8=+8' + nl + 'Button/Tooltip/RM21_Kicker10=+10' + nl
                files[k] = (b'\xef\xbb\xbf' if files[k].startswith(b'\xef\xbb\xbf') else b'') + t.encode('utf-8')
                changed.add(k)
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
