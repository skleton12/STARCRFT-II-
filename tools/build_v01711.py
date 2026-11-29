#!/usr/bin/env python3
"""0.17.10 -> 0.17.11 (TZeratul02): 코덱스 검토 반영 (사용자 2026-11-29 "마음컷 코덱스써").
- 시간 가속: 0.17.8에서 붙인 Void.SC2Mod가 TimeWarp를 에너지 0·재사용 5초·TimeWarpCP로, 연결체 EnergyMax를 0으로 바꿔 둔다
  -> 맵에서 자날 원작 값으로 복원(연결체 에너지 최대 100·재생 0.5625, TimeWarp 에너지 25·재사용 없음·효과 ChronoBoost·대상 필터·끊기지 않음).
  공허판 버프(TimeWarpProduction 무기한·1.225배)·ChronoBoost의 IsNotChronoBoosted 검증기·연결체 생성 때 자동 시전(NexusCreateSet/BirthSet)도
  자날 원작(20초·1.5배·만료 알림)으로 되돌림 (코덱스 2차 검토).
- 0.17.10 공방업 줄: 맵에 없는 Unit/Actor(ZeratulCyberneticsCore·RoboticsBay·DarkShrine 등)를 가리키는 줄을 (카탈로그 종류, ID)로 다시 걸러 지우고,
  남은 ##airicon## 토큰을 실제 공중 장갑 아이콘 경로로 바꾼다.
- 시간 가속 버튼이 안 보인 진짜 원인 (사용자 "시간 가속은 여전히 없음"): 자날 캠페인 라이브러리 libCamp_gf_TS_ApplyCampaignTechLimitsProtoss가
  제라툴 미션(TZeratul01~04)에서 TechTreeAbilityAllow(1, TimeWarp, false)로 막는다 -> 1초 주기 처리(gt_rm17Tick)에서 다시 허용.
- 재생: 연결체 범위가 겹치면 같은 광물이 한 틱에 여러 번 찼다 -> 틱마다 한 번만. 자원 행동 Capacity(광물 450~1800, 융화소 2500/32000)를
  이 맵에서 광물 10000·가스 50000으로 올림('정해진 양까지만 참' 원인 후보 — 게임 확인 필요).
- 암흑 집정관 무기 이름 '사이오닉 충격' -> 기존 영웅 무기와 같은 '사이오닉 충격파'.
Usage: build_v01711.py <0.17.10 zip> <out>"""
import re, sys, zipfile
from pathlib import Path
OLD, NEW = b'version=0.17.10', b'version=0.17.11'
G = 'TZeratul02.SC2Map/'
GD = G + 'base.sc2data/gamedata/'
KIND = {'Unit': 'CUnit', 'Actor': 'CActor', 'Weapon': 'CWeapon', 'Effect': 'CEffect'}
MINB = ['MineralFieldMinerals', 'MineralFieldMinerals450', 'MineralFieldMinerals750', 'MineralFieldMineralsOpaque',
        'MineralFieldMineralsOpaque900', 'HighYieldMineralFieldMinerals', 'HighYieldMineralFieldMinerals750']
GASB = ['HarvestableVespeneGeyserGasProtoss', 'HarvestableRichVespeneGeyserGasProtoss']
NEXUS = '''    <CUnit id="Nexus">
        <EnergyMax value="100" />
        <EnergyRegenRate value="0.5625" />
    </CUnit>
'''
TIMEWARP = '''    <CAbilEffectTarget id="TimeWarp">
        <Cost index="0">
            <Vital index="Energy" value="25" />
            <Cooldown TimeUse="0" />
        </Cost>
        <TargetFilters index="0" value="Structure;Ally,Neutral,Enemy,Missile,Stasis,Dead,Hidden,Invulnerable" />
        <UninterruptibleArray index="Approach" value="1" />
        <UninterruptibleArray index="Prep" value="1" />
        <UninterruptibleArray index="Cast" value="1" />
        <UninterruptibleArray index="Channel" value="1" />
        <UninterruptibleArray index="Finish" value="1" />
        <Effect index="0" value="ChronoBoost" />
        <AINotifyEffect value="ChronoBoost" />
    </CAbilEffectTarget>
'''
CHRONO_BUFF = '''    <CBehaviorBuff id="TimeWarpProduction">
        <Duration value="20" />
        <ExpireEffect value="ChronoBoostAlert" />
        <Modification TimeScale="1.5" AttackSpeedMultiplier="1">
            <VitalRegenArray index="Energy" value="-0.1992" />
        </Modification>
    </CBehaviorBuff>
'''
CHRONO_FX = '''    <CEffectApplyBehavior id="ChronoBoost">
        <ValidatorArray index="2" removed="1" />
    </CEffectApplyBehavior>
    <CEffectSet id="NexusCreateSet">
        <EffectArray index="0" removed="1" />
    </CEffectSet>
    <CEffectSet id="NexusBirthSet">
        <EffectArray index="0" removed="1" />
    </CEffectSet>
'''
OLD_LOOP = '''    halls = UnitGroup("Nexus", 1, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterUnderConstruction - 32)) | (1 << (c_targetFilterDead - 32))), 0);
'''
NEW_LOOP = OLD_LOOP + '''    gv_rm17RegenDone = UnitGroupEmpty();
'''
OLD_G = '''        g = UnitGroup(null, c_playerAny, RegionCircle(UnitGetPosition(UnitGroupUnit(halls, i)), 12.0), UnitFilter(0, 0, 0, 0), 0);'''
NEW_G = '''        g = UnitGroup(null, c_playerAny, RegionCircle(UnitGetPosition(UnitGroupUnit(halls, i)), 12.0), UnitFilter(0, 0, 0, (1 << (c_targetFilterUnderConstruction - 32)) | (1 << (c_targetFilterDead - 32))), 0);'''
OLD_T = '''            else if (StringFind(UnitGetType(u), "Mineral", c_stringNoCase) == c_stringNotFound) { continue; }'''
NEW_T = '''            else if (StringFind(UnitGetType(u), "MineralField", c_stringNoCase) == c_stringNotFound) { continue; }'''
OLD_U = '''            u = UnitGroupUnit(g, j);
            top = 10000; step = 2;'''
NEW_U = '''            u = UnitGroupUnit(g, j);
            if (UnitGroupHasUnit(gv_rm17RegenDone, u)) { continue; }
            top = 10000; step = 2;'''
OLD_DONEMARK = '''            if (!UnitHasBehavior2(u, "RM17_EternalShow")) { UnitBehaviorAdd(u, "RM17_EternalShow", u, 1); }
            cur = UnitGetPropertyInt(u, c_unitPropResources, c_unitPropCurrent);'''
NEW_DONEMARK = '''            if (!UnitHasBehavior2(u, "RM17_EternalShow")) { UnitBehaviorAdd(u, "RM17_EternalShow", u, 1); }
            UnitGroupAdd(gv_rm17RegenDone, u);
            cur = UnitGetPropertyInt(u, c_unitPropResources, c_unitPropCurrent);'''
DECL = '// 0.17.6: Inexhaustible Resources level 1'
LOCS = ['dede', 'enus', 'eses', 'esmx', 'frfr', 'itit', 'plpl', 'ptbr', 'ruru', 'zhcn', 'zhtw']


def rep1(t, a, b, what):
    if '\r\n' in t: a, b = a.replace('\n', '\r\n'), b.replace('\n', '\r\n')
    assert t.count(a) == 1, (what, t.count(a)); return t.replace(a, b)


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        rd = lambda f: z.read(f).decode('utf-8-sig')
        defined = set()
        for n in z.namelist():
            if n.startswith(GD) and n.endswith('.xml'):
                defined |= {(m.group(1), m.group(2)) for m in re.finditer(r'<(C[A-Za-z]+)\b[^>]*\bid="([^"]+)"', rd(n))}
        # 공방업 줄 정리 (0.17.10이 붙인 12개 업그레이드 블록 안만)
        f = GD + 'upgradedata.xml'; t = rd(f); removed = 0
        def fix_block(m):
            nonlocal removed
            lines = []
            for l in m.group(0).split('\n'):
                r = re.search(r'Reference="(\w+),([^,"]+)', l)
                if r and r.group(1) in KIND and r.group(2).startswith('Zeratul'):
                    if not any(k.startswith(KIND[r.group(1)]) and i == r.group(2) for k, i in defined if i == r.group(2)):
                        removed += 1; continue
                lines.append(l)
            s = '\n'.join(lines)
            n = re.search(r'Level(\d)"', s).group(1)
            return s.replace('##airicon##', 'Assets\\Textures\\btn-upgrade-protoss-airarmorlevel%s.dds' % n)
        t2 = re.sub(r'    <CUpgrade id="Protoss(?:GroundWeapons|GroundArmors|AirArmors|Shields)Level\d">.*?</CUpgrade>', fix_block, t, flags=re.S)
        assert '##airicon##' not in t2 and '##icon##' not in t2, 'token left'
        print('removed undefined upgrade lines', removed); assert removed > 0
        rep[f] = t2.encode('utf-8')
        f = GD + 'unitdata.xml'; t = rd(f); assert 'id="Nexus"' not in t
        rep[f] = rep1(t, '</Catalog>', NEXUS + '</Catalog>', 'nexus').encode('utf-8')
        f = GD + 'abildata.xml'; t = rd(f); assert 'id="TimeWarp"' not in t
        rep[f] = rep1(t, '</Catalog>', TIMEWARP + '</Catalog>', 'tw').encode('utf-8')
        f = GD + 'behaviordata.xml'; t = rd(f)
        for b in MINB + GASB: assert 'id="%s"' % b not in t, b
        cap = ''.join('    <CBehaviorResource id="%s">\n        <Capacity value="%d" />\n    </CBehaviorResource>\n'
                      % (b, 10000 if b in MINB else 50000) for b in MINB + GASB)
        assert 'id="TimeWarpProduction"' not in t
        rep[f] = rep1(t, '</Catalog>', cap + CHRONO_BUFF + '</Catalog>', 'cap').encode('utf-8')
        f = GD + 'effectdata.xml'; t = rd(f)
        for i in ('ChronoBoost', 'NexusCreateSet', 'NexusBirthSet'): assert 'id="%s"' % i not in t, i
        rep[f] = rep1(t, '</Catalog>', CHRONO_FX + '</Catalog>', 'fx').encode('utf-8')
        f = G + 'mapscript.galaxy'; t = rd(f)
        t = rep1(t, DECL, 'unitgroup gv_rm17RegenDone;\n' + DECL, 'decl')
        t = rep1(t, '    TechTreeUnitAllow(1, "ZealotShakuras", TechTreeUnitIsAllowed(1, "Zealot"));\n',
                 '    TechTreeAbilityAllow(1, AbilityCommand("TimeWarp", 0), true);\n    TechTreeUnitAllow(1, "ZealotShakuras", TechTreeUnitIsAllowed(1, "Zealot"));\n', 'tw allow')
        t = rep1(t, OLD_G, NEW_G, 'g'); t = rep1(t, OLD_T, NEW_T, 't')
        t = rep1(t, OLD_LOOP, NEW_LOOP, 'loop'); t = rep1(t, OLD_U, NEW_U, 'u'); t = rep1(t, OLD_DONEMARK, NEW_DONEMARK, 'mark')
        rep[f] = t.encode('utf-8')
        for loc in ['kokr'] + LOCS:
            f = G + loc + '.sc2data/localizeddata/gamestrings.txt'; t = rd(f)
            if loc == 'kokr':
                t = rep1(t, 'Weapon/Name/DarkArchonWeapon=사이오닉 충격 /// Psionic Shockwave', 'Weapon/Name/DarkArchonWeapon=사이오닉 충격파 /// Psionic Shockwave', 'ko')
            rep[f] = t.encode('utf-8')
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as o:
            for i in z.infolist():
                o.writestr(i, rep.get(i.filename, z.read(i.filename)))
    with zipfile.ZipFile(out) as o: assert o.testzip() is None
    print('ok', out)


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
