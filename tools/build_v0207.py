#!/usr/bin/env python3
"""0.20.6 -> 0.20.7: 황야의 사냥꾼(MercHellion) 화염 광선이 여전히 투명 (사용자 2026-12-05 "화염차 아직도 불꽃이 투명으로나와", "용병이다").

0.20.5의 발사 지점 정리로도 안 보였다. 이식한 MercHellion 전용 공격 액터 대신, 자날에서 실제로 보이는 원작 화염차 공격 액터
(HellionAttack·HellionUpgradedAttack·HellionAttackBase·HellionAttackBeam·HellionAttackBeamImpactSite·피격 연출)가
MercHellion 효과(MercHellionInfernalFlameThrowerCP/E/피해)에도 반응하게 맵에서 줄을 더한다. 테르밋 필라멘트면 파란 불꽃,
이중 연결이면 넓은 불꽃(자날 캠페인 원본 이벤트)도 같이 따라온다. 광선이 두 번 그려지지 않게 MercHellionAttack·MercHellionUpgradedAttack의
Create 줄은 지우고, 이동할 때 광선을 끄는 타이머가 원작 광선도 끄게 한다. 피해·업그레이드 수치는 그대로. 원인 미확정 — 게임 확인 필요.
함께: 코랄의 후예 전투 방패(RMK_MarineMengskCombatShield)를 처음부터 주는 줄(0.12.14)이 14·15·20번(TTychus03·TTychus02·THanson02)
맵을 만들 때 빠졌다 (사용자 "코랄의 후예 컴뱃 쉴드 업글 되있게 해줘", "업글 않되있다") → 무료 용병 계약 처리에 같은 줄을 넣는다.
Game not run. Usage: python3 tools/build_v0207.py <0.20.6 zip> <new output zip>
"""
import copy, re, sys, zipfile

OLD, NEW = b'version=0.20.6', b'version=0.20.7'
MAPS = ['TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02', 'THorner03', 'THorner04',
        'TTychus03', 'TTychus02', 'THanson02']
ADD = '''    <CActorAction id="HellionAttack">
        <On Terms="Effect.MercHellionInfernalFlameThrowerCP.Start; At Caster; !ValidatePlayer HasHellionInfernalPreIgniter" Send="Create" />
    </CActorAction>
    <CActorAction id="HellionUpgradedAttack">
        <On Terms="Effect.MercHellionInfernalFlameThrowerCP.Start; At Caster; ValidatePlayer HasHellionInfernalPreIgniter" Send="Create" />
    </CActorAction>
    <CActorAction id="HellionAttackBase">
        <On Terms="Effect.MercHellionInfernalFlameThrower.Start; At Caster; FromEffectTreeDescendant" Send="ActionDamage" />
    </CActorAction>
    <CActorBeamSimple id="HellionAttackBeam">
        <On Terms="Effect.MercHellionInfernalFlameThrowerE.Start; EffectExecuteIndex 24" Send="RefSet ::HostImpact HellionAttackBeamImpactSite" />
    </CActorBeamSimple>
    <CActorSite id="HellionAttackBeamImpactSite">
        <On Terms="Effect.MercHellionInfernalFlameThrowerE.Start; EffectExecuteIndex 24; At Caster" Send="Create" />
    </CActorSite>
    <CActorModel id="HellionAttackDamageReaction">
        <On Terms="Effect.MercHellionInfernalFlameThrower.Start; At Target; !ValidatePlayer HasHellionInfernalPreIgniter; ValidateUnitType NotStructureTarget" Send="Create" />
    </CActorModel>
    <CActorModel id="HellionUpgradedAttackDamageReaction">
        <On Terms="Effect.MercHellionInfernalFlameThrower.Start; At Target; ValidatePlayer HasHellionInfernalPreIgniter; ValidateUnitType NotStructureTarget" Send="Create" />
    </CActorModel>
'''
CUTS = ['        <On Terms="Effect.MercHellionInfernalFlameThrowerCP.Start; At Caster; !ValidatePlayer HasHellionInfernalPreIgniter" Send="Create" />',
        '        <On Terms="Effect.MercHellionInfernalFlameThrowerCP.Start; At Caster; ValidatePlayer HasHellionInfernalPreIgniter" Send="Create" />']
KILL = '        <On Terms="TimerExpired; TimerName KillBeam" Target="MercHellionAttackBeam" Send="Destroy" />'
KILL2 = '        <On Terms="TimerExpired; TimerName KillBeam" Target="HellionAttackBeam" Send="Destroy" />'


def fix(t):
    for ident in ('HellionAttack', 'HellionUpgradedAttack', 'HellionAttackBase', 'HellionAttackBeam', 'HellionAttackBeamImpactSite',
                  'HellionAttackDamageReaction', 'HellionUpgradedAttackDamageReaction'):
        assert f'id="{ident}"' not in t, ident
    for c in CUTS:
        m = list(re.finditer(re.escape(c) + r'\r?\n', t)); assert len(m) == 1, c
        t = t[:m[0].start()] + t[m[0].end():]
    m = list(re.finditer(re.escape(KILL) + r'(\r?\n)', t)); assert len(m) == 1
    t = t[:m[0].end()] + KILL2 + m[0].group(1) + t[m[0].end():]
    i = t.rindex('</Catalog>'); eol = '\r\n' if '\r\n' in t else '\n'
    return t[:i] + ADD.replace('\n', eol) + t[i:]


SHIELD_MAPS = ['TTychus03', 'TTychus02', 'THanson02']
SH_KEY = '    int i=libCamp_gv_TSC_MERC_FIRST;'
SH_LINE = ('    // 0.20.7: Sons of Korhal Combat Shield comes already researched (missed when this map was built).',
           '    if (TechTreeUpgradeCount(1,"RMK_MarineMengskCombatShield",c_techCountCompleteOnly)==0) '
           '{ TechTreeUpgradeAddLevel(1,"RMK_MarineMengskCombatShield",1); }')


def shield(t):
    assert 'RMK_MarineMengskCombatShield' not in t
    m = list(re.finditer(re.escape(SH_KEY) + r'(\r?\n)    int m;\r?\n', t)); assert len(m) == 1
    e = m[0].group(1)
    return t[:m[0].end()] + e.join(SH_LINE) + e + t[m[0].end():]


def build(src, out):
    rep = {}
    with zipfile.ZipFile(src) as z:
        for n in z.namelist():
            if n.endswith('metadata.txt'):
                b = z.read(n); assert OLD in b; rep[n] = b.replace(OLD, NEW)
        for m in MAPS:
            a = f'{m}.SC2Map/base.sc2data/gamedata/actordata.xml'
            rep[a] = fix(z.read(a).decode('utf-8')).encode('utf-8')
        for m in SHIELD_MAPS:
            g = f'{m}.SC2Map/mapscript.galaxy'
            rep[g] = shield(z.read(g).decode('utf-8')).encode('utf-8')
        with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
            for i in z.infolist():
                w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(out) as w: assert w.testzip() is None
    print('ok', out, len(rep))


if __name__ == '__main__': build(*sys.argv[1:])
