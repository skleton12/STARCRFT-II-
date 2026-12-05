#!/usr/bin/env python3
"""0.20.4 -> 0.20.5: 풍부한 정제소 캠페인 가스 업그레이드·황야의 사냥꾼 화염 연출
(사용자 2026-12-05 "업그레이드 일부 적용이 않되는디 가스쪽", "화염차 화염 이펙트 않나옴").

(1) 풍부한 정제소(RefineryRich): 자날 스토리 데이터는 일반 정제소(Refinery)에만 캠페인 연결을 붙였다 —
    자동 정제소 변신(RefineryToAutomatedRefinery + RefineryMorph), 화재 진압 시스템, 미세 여과 패시브 표시.
    모드가 레이너 본진 정제소를 모두 풍부한 정제소로 바꿔서 이 셋이 빠져 있었다. 맵 unitdata에 RefineryRich 레코드를 더해 같은 연결을 준다.
    풍부한 정제소에서 변신할 때도 자동 정제소 외형으로 바뀌게 액터 연결(MorphFrom RefineryRich)을 더한다 (코덱스 검토).
    자동 정제소가 된 정제소도 고갈되지 않는 자원(가스 재생) 대상에 넣고, 바닥나서 자동 채취가 꺼졌으면 가스가 다시 차면 켠다,
    자동 정제소 자원 상한 32000 → 50000(재생 상한과 같게) (코덱스 검토).
    참고: 자동 정제소는 원작대로 2.1초마다 가스 4(미세 여과 5)를 스스로 캐며, 풍부한 가스라고 두 배가 되지는 않는다.
(2) 황야의 사냥꾼(MercHellion) 화염 광선이 안 보임: 이식 때 공격 액터에 발사 지점이 두 줄(HotS AMFilterWeapon + 협동전 AMFilterWeapon01) 들어가
    뒤의 협동전판이 이겼다. HotS 원본처럼 AMFilterWeapon 한 줄만 남기고, 기본 광선 액터에 모델(MercHellionAttackBeam)을 직접 적고,
    빈 ImpactMap 중복을 지운다 (원인 후보, 코덱스 정적 비교 — 게임 확인 필요).
(3) 정화자 대의회 시간 가속(RM9_Chrono): 50% → 100% 빠르게 (TimeScale 1.5 → 2.0, 사용자 2026-12-05 "시간 가속도 50%에서 100%로 변경"),
    12개 언어 툴팁도. 지속 20초·재사용 10초 그대로. 제라툴 맵 연결체 시간 가속(자날 원작 TimeWarp)은 그대로.
Game not run. Usage: python3 tools/build_v0205.py <0.20.4 zip> <new output zip>
"""
import copy, re, sys, zipfile

OLD, NEW = b'version=0.20.4', b'version=0.20.5'
GAS_MAPS = ['TRaynor02', 'TRaynor03', 'TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02', 'THorner03',
            'THorner04', 'TTychus03', 'TTychus02', 'THanson02']
HELLION_MAPS = ['TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02', 'THorner03', 'THorner04',
                'TTychus03', 'TTychus02', 'THanson02']
RICH = '''    <CUnit id="RefineryRich">
        <AbilArray Link="RefineryToAutomatedRefinery" />
        <BehaviorArray Link="RefineryMorph" />
        <BehaviorArray Link="FireSuppressionSystem" />
        <CardLayouts index="0">
            <LayoutButtons Face="MicroFiltering" Type="Passive" AbilCmd="255" Requirements="HaveMicroFiltering" Row="1" Column="0" />
        </CardLayouts>
    </CUnit>
'''
RICH_ACT = '''    <CActorUnit id="AutomatedRefinery">
        <On Terms="AbilMorph.*.Finish; MorphFrom RefineryRich" Send="Create" />
    </CActorUnit>
    <CActorUnit id="RefineryRich">
        <On Terms="AbilMorph.*.Finish; MorphFrom RefineryRich" Send="Destroy" />
    </CActorUnit>
'''
AUTO_CAP = '''    <CBehaviorResource id="AutomaticHarvestableVespene">
        <Capacity value="50000" />
    </CBehaviorResource>
'''
SET_LINE = '    UnitSetPropertyInt(u, c_unitPropResources, cur);'
REBUFF = ('    // 0.20.5: an automated refinery that ran dry lost its auto-harvest buff; give it back once gas is restored.\n'
          '    if (UnitGetType(u) == "AutomatedRefinery" && UnitBehaviorCount(u, "AutoHarvestVespene") == 0) '
          '{ UnitBehaviorAdd(u, "AutoHarvestVespene", u, 1); }')
ETER_OLD = '    UnitGroupAddUnitGroup(fields, UnitGroup("RefineryRich", 1, null, UnitFilter(0, 0, 0, 0), 0));\n'
ETER_NEW = ETER_OLD + '    UnitGroupAddUnitGroup(fields, UnitGroup("AutomatedRefinery", 1, null, UnitFilter(0, 0, 0, 0), 0)); // 0.20.5\n'


def gas_unit(t):
    assert 'id="RefineryRich"' not in t
    i = t.rindex('</Catalog>')
    eol = '\r\n' if '\r\n' in t else '\n'
    return t[:i] + RICH.replace('\n', eol) + t[i:]


def gas_actor(t):
    assert '<CActorUnit id="AutomatedRefinery"' not in t and '<CActorUnit id="RefineryRich"' not in t
    i = t.rindex('</Catalog>')
    eol = '\r\n' if '\r\n' in t else '\n'
    return t[:i] + RICH_ACT.replace('\n', eol) + t[i:]


def gas_beh(t):
    assert 'id="AutomaticHarvestableVespene"' not in t
    i = t.rindex('</Catalog>')
    eol = '\r\n' if '\r\n' in t else '\n'
    return t[:i] + AUTO_CAP.replace('\n', eol) + t[i:]


def gas_script(t):
    if 'UnitGroup("RefineryRich", 1, null' not in t:
        return t  # 2번은 고갈되지 않는 자원이 없다
    assert t.count(SET_LINE) == 1
    i = t.index(SET_LINE) + len(SET_LINE)
    eol = '\r\n' if t[i:i + 2] == '\r\n' else '\n'
    t = t[:i] + eol + REBUFF.replace('\n', eol) + t[i:]
    line = ETER_OLD.rstrip('\n')
    assert t.count(line) == 1
    i = t.index(line) + len(line)
    eol = '\r\n' if t[i:i + 2] == '\r\n' else '\n'
    return t[:i] + eol + ETER_NEW[len(ETER_OLD):].rstrip('\n') + t[i:]


def hellion_actor(t):
    return HELLION_FIX(t)


def cut_line(blk, line):
    m = list(re.finditer(re.escape(line) + r'\r?\n', blk)); assert len(m) == 1, line
    return blk[:m[0].start()] + blk[m[0].end():]


def HELLION_FIX(t):
    """HotS 원본(swarm.sc2campaign)처럼 발사 지점 한 줄(AMFilterWeapon). 이식 때 협동전판 AMFilterWeapon01이 뒤에 붙어 이겼다
    (코덱스: 모델 무기 지점 번호가 다를 때 화염 광선이 안 보이는 원인 후보). 광선 모델도 직접 적고, 빈 ImpactMap 중복을 지운다."""
    i = t.index('<CActorAction id="MercHellionAttackBase"'); j = t.index('</CActorAction>', i)
    blk = t[i:j]; assert 'Methods="AMFilterWeapon" />' in blk
    t = t[:i] + cut_line(blk, '        <LaunchAttachQuery Methods="AMFilterWeapon01" />') + t[j:]
    i = t.index('<CActorAction id="MercHellionAttack" '); j = t.index('</CActorAction>', i)
    t = t[:i] + cut_line(t[i:j], '        <ImpactMap index="None" Model="" Sound="Hellion_AttackImpact" />') + t[j:]
    k = '<CActorBeamSimple id="MercHellionAttackBeam" parent="GenericAttackBeam">'
    assert t.count(k) == 1
    i = t.index(k) + len(k); eol = '\r\n' if t[i:i + 2] == '\r\n' else '\n'
    t = t[:i] + eol + '        <Model value="MercHellionAttackBeam" />' + t[i:]
    return t


def chrono_beh(t):
    i = t.index('<CBehaviorBuff id="RM9_Chrono">'); j = t.index('</CBehaviorBuff>', i)
    blk = t[i:j]; old = '<Modification TimeScale="1.5" />'; assert blk.count(old) == 1
    return t[:i] + blk.replace(old, '<Modification TimeScale="2" />') + t[j:]


def chrono_str(t):
    out, n = [], 0
    for ln in t.split('\n'):
        if ln.startswith(('Button/Tooltip/RM9_Chrono=', 'Behavior/Tooltip/RM9_Chrono=')):
            new = ln.replace('50%', '100%'); n += new != ln; ln = new
        out.append(ln)
    assert n == 2, n
    return '\n'.join(out)


def build(src, out):
    rep = {}
    with zipfile.ZipFile(src) as z:
        names = set(z.namelist())
        meta = [n for n in names if n.endswith('metadata.txt')]
        for n in meta:
            b = z.read(n); assert OLD in b; rep[n] = b.replace(OLD, NEW)
        for m in GAS_MAPS:
            u = f'{m}.SC2Map/base.sc2data/gamedata/unitdata.xml'
            s = f'{m}.SC2Map/mapscript.galaxy'
            rep[u] = gas_unit(z.read(u).decode('utf-8')).encode('utf-8')
            ac = f'{m}.SC2Map/base.sc2data/gamedata/actordata.xml'
            rep[ac] = gas_actor(z.read(ac).decode('utf-8')).encode('utf-8')
            old = z.read(s).decode('utf-8')
            rep[s] = gas_script(old).encode('utf-8')
            if 'UnitGroup("RefineryRich", 1, null' in old:  # 고갈되지 않는 자원이 있는 맵: 자동 정제소 상한 32000 -> 재생 상한 50000
                b = f'{m}.SC2Map/base.sc2data/gamedata/behaviordata.xml'
                rep[b] = gas_beh(z.read(b).decode('utf-8')).encode('utf-8')
        for m in HELLION_MAPS:
            a = f'{m}.SC2Map/base.sc2data/gamedata/actordata.xml'
            rep[a] = hellion_actor(rep.get(a, z.read(a)).decode('utf-8')).encode('utf-8')
        for m in HELLION_MAPS:
            b = f'{m}.SC2Map/base.sc2data/gamedata/behaviordata.xml'
            rep[b] = chrono_beh(rep.get(b, z.read(b)).decode('utf-8')).encode('utf-8')
            for n in names:
                if n.startswith(f'{m}.SC2Map/') and n.endswith('localizeddata/gamestrings.txt'):
                    rep[n] = chrono_str(z.read(n).decode('utf-8')).encode('utf-8')
        with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
            for i in z.infolist():
                w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(out) as w: assert w.testzip() is None
    print('ok', out, len(rep))


if __name__ == '__main__': build(*sys.argv[1:])
