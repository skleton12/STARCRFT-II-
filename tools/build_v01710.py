#!/usr/bin/env python3
"""0.17.9 -> 0.17.10 (TZeratul02): 젤나가·협동전 제라툴 유닛 무기 이름·공방업, 보호막 충전소 건물 자동 충전 (사용자 2026-11-29
"젤나가 저거 유닛들 무기 언노운으로 나오고 업그레이드 적용이 않됌", "보호막 재생기 왜 건물 재생 않해줌").
- 무기 이름: 협동전 제라툴 무기(ZeratulDarkTemplarWarpBlades 등)의 Weapon/Name 문자열이 맵에 없어 '알 수 없음'으로 보였다 -> 12개 언어에 추가.
- 공방업: 협동전 제라툴 유닛은 사령관 전용 ZeratulWeapons/Armors/Shields 업그레이드만 받는다(맵에 없음). 그 업그레이드의 줄 중
  이 맵에 정의된 협동전 무기·효과·유닛을 가리키고 기본 프로토스 업그레이드에 아직 없는 줄만 골라, 원작 프로토스 공방업 1~3단계
  (ProtossGroundWeapons / ProtossGroundArmors·ProtossAirArmors(공중 유닛) / ProtossShields LevelN)에 같은 값으로 붙인다.
- 보호막 충전소: 공허 층 ShieldBatteryRechargeChanneled 자동 시전이 UnitOrAttackingStructure 검증기로 공격형 건물 말고는 건너뛰었다
  -> 맵에서 그 검증기를 뺀다(모든 아군 건물 보호막도 자동 충전).
- 보호막 충전소 이한리 외형 (사용자 "보호막 재생기 이한리 스킨 적용 않됨"): 플레이어 1 ShieldBattery도 RM17_Skin + ModelSwap ShieldBattery_Ihanrii
  (경로 직접 적음, 다른 이한리 건물과 같은 규칙 — 게임에서 빨간 오류 구면 알려 달라).
Usage: build_v01710.py <0.17.9 zip> <out>"""
import re, sys, zipfile
from pathlib import Path
R = Path(__file__).resolve().parent.parent
OLD, NEW = b'version=0.17.9', b'version=0.17.10'
G = 'TZeratul02.SC2Map/'
ZUP = R / 'source/starcoop/commanders/zeratul.sc2mod/base.sc2data/gamedata/upgradedata.xml'
AIR = {'ZeratulObserver', 'ZeratulObserverSiegeMode', 'ZeratulWarpPrism', 'ZeratulWarpPrismPhasing', 'ZeratulSummonVoidRay'}
ICON = {'gw': 'btn-upgrade-protoss-groundweaponslevel{n}.dds', 'ga': 'btn-upgrade-protoss-groundarmorlevel{n}.dds',
        'aa': 'btn-upgrade-protoss-airarmorlevel{n}.dds', 'sh': 'btn-upgrade-protoss-shieldslevel{n}.dds'}
TARGET = {'gw': 'ProtossGroundWeaponsLevel{n}', 'ga': 'ProtossGroundArmorsLevel{n}', 'aa': 'ProtossAirArmorsLevel{n}', 'sh': 'ProtossShieldsLevel{n}'}
# 무기 이름 (한국어는 원작 프로토스 무기 이름을 따름 — 협동전 제라툴 공식 번역 미확인)
NAMES = {
 'ZeratulDarkTemplarWarpBlades': ('차원 칼날', 'Warp Blades'),
 'ZeratulDisruptionBeam': ('분열 광선', 'Disruption Beam'),
 'ZeratulParticleDisruptors': ('입자 분열기', 'Particle Disruptors'),
 'ZeratulPhaseDisruptors': ('위상 분열기', 'Phase Disruptors'),
 'ZeratulPhaseDisruptorsAir': ('위상 분열기', 'Phase Disruptors'),
 'ZeratulPhaseDisruptorsLookAt': ('위상 분열기', 'Phase Disruptors'),
 'PhaseDisruptorsLookAt': ('위상 분열기', 'Phase Disruptors'),
 'ZeratulStalkerGhostChargedBeam': ('충전 광선', 'Charged Beam'),
 'DarkArchonWeapon': ('사이오닉 충격', 'Psionic Shockwave'),
}
LOCS = ['dede', 'enus', 'eses', 'esmx', 'frfr', 'itit', 'plpl', 'ptbr', 'ruru', 'zhcn', 'zhtw']
ABIL = '''    <CAbilEffectTarget id="ShieldBatteryRechargeChanneled">
        <AutoCastValidatorArray index="1" removed="1" />
    </CAbilEffectTarget>
'''


def defined_ids(z):
    s = set()
    for n in z.namelist():
        if n.startswith(G + 'base.sc2data/gamedata/') and n.endswith('.xml'):
            s |= set(re.findall(r'<C\w+\b[^>]*\bid="([^"]+)"', z.read(n).decode('utf-8-sig')))
    return s


def used_refs():
    u = set()
    for f in R.glob('source/*/base.sc2data/gamedata/upgradedata.xml'):
        for m in re.finditer(r'<CUpgrade [^>]*id="Protoss\w+"[^>]*>(.*?)</CUpgrade>', f.read_text('utf-8'), re.S):
            u |= {','.join(r.split(',')[:2]) for r in re.findall(r'Reference="([^"]+)"', m.group(1))}
    return u


def upgrade_xml(defined):
    zt = ZUP.read_text('utf-8'); used = used_refs()
    lines = {k: [] for k in TARGET}
    for up, kind in (('ZeratulWeapons', 'gw'), ('ZeratulArmors', 'ga'), ('ZeratulShields', 'sh')):
        body = re.search(r'<CUpgrade default="1" id="%s">(.*?)</CUpgrade>' % up, zt, re.S).group(1)
        for line in re.findall(r'<EffectArray [^>]*/>', body):
            ref = re.search(r'Reference="([^"]+)"', line).group(1).split(',')
            if ref[1] not in defined or ','.join(ref[:2]) in used: continue
            k = 'aa' if kind == 'ga' and ref[1] in AIR else kind
            lines[k].append(line)
    out = []
    for k, ls in lines.items():
        assert ls, k
        for n in (1, 2, 3):
            ic = 'Assets\\Textures\\' + ICON[k].format(n=n)
            out.append('    <CUpgrade id="%s">\n' % TARGET[k].format(n=n) +
                       ''.join('        %s\n' % l.replace('##icon##', ic) for l in ls) + '    </CUpgrade>\n')
    return ''.join(out), {k: len(v) for k, v in lines.items()}


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        uxml, counts = upgrade_xml(defined_ids(z)); print('upgrade lines', counts)
        f = G + 'base.sc2data/gamedata/upgradedata.xml'; t = z.read(f).decode('utf-8-sig')
        for k in TARGET.values():
            for n in (1, 2, 3): assert 'id="%s"' % k.format(n=n) not in t
        assert t.count('</Catalog>') == 1; rep[f] = t.replace('</Catalog>', uxml + '</Catalog>').encode('utf-8')
        f = G + 'base.sc2data/gamedata/abildata.xml'; t = z.read(f).decode('utf-8-sig')
        assert 'id="ShieldBatteryRechargeChanneled"' not in t and t.count('</Catalog>') == 1
        rep[f] = t.replace('</Catalog>', ABIL + '</Catalog>').encode('utf-8')
        for loc in ['kokr'] + LOCS:
            f = G + loc + '.sc2data/localizeddata/gamestrings.txt'; t = z.read(f).decode('utf-8-sig')
            keys = {l.split('=', 1)[0] for l in t.splitlines() if '=' in l}
            add = ''.join('Weapon/Name/%s=%s\n' % (w, '%s /// %s' % kv if loc == 'kokr' else kv[1])
                          for w, kv in NAMES.items() if 'Weapon/Name/' + w not in keys)
            nl = '\r\n' if '\r\n' in t else '\n'
            if t and not t.endswith(('\n',)): t += nl
            rep[f] = (t + add.replace('\n', nl)).encode('utf-8')
        f = G + 'base.sc2data/gamedata/actordata.xml'; t = z.read(f).decode('utf-8-sig')
        assert 'id="ShieldBattery"' not in t and t.count('</Catalog>') == 1
        rep[f] = t.replace('</Catalog>', '''    <CActorUnit id="ShieldBattery">
        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap ShieldBattery_Ihanrii" />
    </CActorUnit>
</Catalog>''').encode('utf-8')
        f = G + 'base.sc2data/gamedata/modeldata.xml'; t = z.read(f).decode('utf-8-sig')
        assert 'id="ShieldBattery_Ihanrii"' not in t and t.count('</Catalog>') == 1
        rep[f] = t.replace('</Catalog>', '''    <CModel id="ShieldBattery_Ihanrii" parent="ShieldBatteryBase">
        <Model value="Assets\\Buildings\\Protoss\\ShieldBattery_Ihanrii\\ShieldBattery_Ihanrii.m3" />
    </CModel>
</Catalog>''').encode('utf-8')
        f = G + 'mapscript.galaxy'; t = z.read(f).decode('utf-8-sig'); a = '|| ty == "Pylon")'
        assert t.count(a) == 1; rep[f] = t.replace(a, '|| ty == "Pylon" || ty == "ShieldBattery")').encode('utf-8')
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as o:
            for i in z.infolist():
                o.writestr(i, rep.get(i.filename, z.read(i.filename)))
    with zipfile.ZipFile(out) as o: assert o.testzip() is None
    print('ok', out)


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
