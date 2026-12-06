#!/usr/bin/env python3
"""0.21.5 -> 0.21.6: 고용소 창공의 분노·황제의 증인 (사용자 2026-12-06 "창공의 분노가 있는데", "황제의 증인 용병고용소에서
소환 가능하게해줘 제한없이").

고용소가 있는 13개 맵(4~9·11·12·14·15·20번·헤이븐 A·B):
- 헬의 천사 칸(SummonMercenaries Train6, 0.3.1부터 숨김) = 협동전 멩스크 창공의 분노(VikingMengskFighter/Assault) 2기.
  바이킹 해금(RMA_VikingUnlocked) 뒤에 보이고 고용 가능(1초 확인). 원작 칸의 셋째 헬의 천사는 지움.
- 어스름 날개 칸(Train7, 숨김) = 협동전 멩스크 황제의 증인(RavenMengsk, 선전 모드 RavenMengskSieged) 2기, 조건 없음.
- 원작 버튼(HireHelsAngels·HireDuskWing)을 다시 정의(0.6.5 규칙). 충전·대기·공중 투하는 원작 칸 그대로.
- tools/port_units.py --with-mengsk로 이식. 사령관 성장(진급·제국 명령·레벨 잠금·윗줄 회복)은 빼고 처음부터 3등급(0.4.68):
  창공의 분노 생명력 270+210=480, 장갑 0+3=3, 주는 피해 +75%(숨은 영구 버프 RM21_SkyElite), 2등급 거대 무기 항상,
  3등급 '새로운 시각'(모드 바꾼 뒤 5초 피해 +50%)·전투기 회피(주문 외 50%) 항상. 협동전 '죽음 회피'는 사령관 사망 방지
  체계가 필요해 뺐다. 황제의 증인은 협동전에 진급이 없어 그대로(탐지·선전 모드 오라). 부활 장치(PreventDestroy) 끔.
- 비용·인구: 창공의 분노 = 자날 바이킹 150/75·2, 황제의 증인 = 협동전 100/100·2 (시험값, 협동전 원본 150/375·4).
  고용 가격 = 칸 비용 + 유닛 비용 x 2.
- 함선 공방업 1~3단계(평소판·울트라 축전기판·바나듐판)에 두 유닛 줄을 직접 넣음(0.20.10 규칙).
Game not run. Usage: python3 tools/build_v0_21_6.py <0.21.5 zip> <new output zip>
"""
import copy, re, subprocess, sys, tempfile, zipfile
import xml.etree.ElementTree as E
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v035 as V35
from build_v062 import set_lines, KO, LOCS
from build_v092 import first, end_insert

OLD, NEW = b'version=0.21.5', b'version=0.21.6'
MAPS = ['TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02', 'THorner03', 'THorner04',
        'TTychus03', 'TTychus02', 'THanson02', 'THanson03A', 'THanson03B']
VIK = ['VikingMengskFighter', 'VikingMengskAssault']
RAV = ['RavenMengsk', 'RavenMengskSieged']
DROP = ('--drop=Veterancy|ImperialMandate|Airlift|MengskVeteran|MengskLevel|ACGluescreen|Commander|Prestige|Mastery|'
        'MedivacMengsk|BlimpMengskTopbar|CheatDeath')
ELITE = ('<CBehaviorBuff id="RM21_SkyElite"><BehaviorFlags index="Permanent" value="1" /><MaxStackCount value="1" />'
         '<InfoIcon value="Assets\\Textures\\btn-upgrade-terran-shipweaponslevel3.dds" /><Modification>'
         '<DamageDealtFraction index="Melee" value="0.75" /><DamageDealtFraction index="Ranged" value="0.75" />'
         '<DamageDealtFraction index="Splash" value="0.75" /></Modification></CBehaviorBuff>')
BUTTONS = ('<CButton id="HireHelsAngels"><Icon value="Assets\\Textures\\btn-unit-terran-vikingmengskfighter.dds" />'
           '<AlertIcon value="Assets\\Textures\\btn-unit-terran-vikingmengskfighter.dds" />'
           '<Name value="Button/Name/RM21_HireSky" /><Tooltip value="Button/Tooltip/RM21_HireSky" /></CButton>'
           '<CButton id="HireDuskWing"><Icon value="Assets\\Textures\\btn-unit-terran-blimpmengsk.dds" />'
           '<AlertIcon value="Assets\\Textures\\btn-unit-terran-blimpmengsk.dds" />'
           '<Name value="Button/Name/RM21_HireWitness" /><Tooltip value="Button/Tooltip/RM21_HireWitness" /></CButton>')
REQ = '<CRequirement id="RM21_CanHireSky"><NodeArray index="Show" Link="RMA_VikingGate" /><NodeArray index="Use" Link="RMA_VikingGate" /></CRequirement>'
NAME_S, NAME_W = ('창공의 분노', 'Sky Fury'), ('황제의 증인', 'Imperial Witness')
STR = {
    'Unit/Name/VikingMengskFighter': '%s /// %s' % NAME_S,
    'Unit/Name/RavenMengsk': '%s /// %s' % NAME_W,
    'Button/Name/VikingMengskFighter': '%s /// %s' % NAME_S,
    'Button/Name/RavenMengsk': '%s /// %s' % NAME_W,
    'Button/Tooltip/VikingMengskFighter': '멩스크 협동전 용병 바이킹입니다. /// Mengsk co-op mercenary Viking.',
    'Button/Tooltip/RavenMengsk': '멩스크 협동전 탐지 비행선입니다. /// Mengsk co-op detector airship.',
    'Button/Name/RM21_HireSky': '%s 고용 /// Hire %s' % NAME_S,
    'Button/Tooltip/RM21_HireSky': ('3등급 창공의 분노 2기를 고용합니다. 기당 인구 2. 생명력 480·장갑 3·피해 +75%, 거대 유닛 추가 피해 무기, '
                                    '모드를 바꾸면 5초 동안 피해 +50%, 전투기 모드에서 주문이 아닌 공격 50% 회피. 함선 공방업이 적용됩니다.'
                                    '<n/><n/>멩스크 협동전 바이킹입니다. 바이킹을 해금하면 고용할 수 있습니다. '
                                    '/// Hires 2 rank 3 Sky Fury. 2 supply each. 480 life, 3 armor, +75% damage, bonus damage vs Massive, '
                                    '+50% damage for 5 seconds after switching modes, 50% chance to dodge non-spell attacks in Fighter Mode. '
                                    'Receives ship weapon and plating upgrades.<n/><n/>Mengsk co-op Viking. Available once Vikings are unlocked.'),
    'Button/Name/RM21_HireWitness': '%s 고용 /// Hire %s' % NAME_W,
    'Button/Tooltip/RM21_HireWitness': ('황제의 증인 2기를 고용합니다. 기당 인구 2. 탐지기입니다. 선전 모드로 바꾸면 움직일 수 없지만 시야와 탐지 범위가 넓어지고 '
                                        '주변 15 안 아군의 이동·공격 속도가 20% 빨라집니다. 함선 장갑 업그레이드가 적용됩니다.<n/><n/>멩스크 협동전 비행선입니다. '
                                        '/// Hires 2 Imperial Witnesses. 2 supply each. Detector. In Propaganda Mode it cannot move, but gains sight and detection range '
                                        'and gives allies within 15 range +20% movement and attack speed. Receives ship plating upgrades.<n/><n/>Mengsk co-op airship.'),
    'Button/Name/AssaultModeMengsk': '돌격 모드 /// Assault Mode',
    'Button/Tooltip/AssaultModeMengsk': '지상으로 내려와 지상 유닛을 공격합니다. /// Lands to attack ground units.',
    'Button/Name/FighterModeMengsk': '전투기 모드 /// Fighter Mode',
    'Button/Tooltip/FighterModeMengsk': '이륙해 공중 유닛을 공격합니다. /// Takes off to attack air units.',
    'Button/Name/VikingMengskAttackDamage': '새로운 시각 /// Fresh Perspective',
    'Button/Tooltip/VikingMengskAttackDamage': '모드를 바꾸면 5초 동안 주는 피해 +50%. 15초마다 한 번. /// After switching modes, deals +50% damage for 5 seconds. Once every 15 seconds.',
    'Button/Name/VikingMengskDodge': '회피 기동 /// Evasive Maneuvers',
    'Button/Tooltip/VikingMengskDodge': '전투기 모드에서 주문이 아닌 공격을 50% 확률로 피합니다. /// In Fighter Mode, 50% chance to avoid non-spell attacks.',
    'Button/Name/MorphtoRavenMengskSieged': '선전 모드 /// Propaganda Mode',
    'Button/Tooltip/MorphtoRavenMengskSieged': '움직일 수 없게 되는 대신 시야·탐지 범위가 넓어지고 주변 아군 이동·공격 속도 +20%. /// Becomes immobile; gains sight and detection range and gives nearby allies +20% movement and attack speed.',
    'Button/Name/MorphtoRavenMengsk': '이동 모드 /// Mobile Mode',
    'Button/Tooltip/MorphtoRavenMengsk': '다시 움직일 수 있게 됩니다. /// Becomes mobile again.',
    'Button/Name/PropagandaBlastMengsk': '선전 /// Propaganda',
    'Button/Tooltip/PropagandaBlastMengsk': '주변 15 안 아군의 이동·공격 속도 +20%. /// Allies within 15 range gain +20% movement and attack speed.',
    'Behavior/Name/PropagandaBlastMengsk': '선전 /// Propaganda',
    'Behavior/Tooltip/PropagandaBlastMengsk': '이동·공격 속도 +20%. /// +20% movement and attack speed.',
    'Behavior/Name/VikingMengskGroundAttackDamage': '새로운 시각 /// Fresh Perspective',
    'Behavior/Tooltip/VikingMengskGroundAttackDamage': '주는 피해 +50%. /// +50% damage dealt.',
    'Behavior/Name/VikingMengskAirAttackDamage': '새로운 시각 /// Fresh Perspective',
    'Behavior/Tooltip/VikingMengskAirAttackDamage': '주는 피해 +50%. /// +50% damage dealt.',
    'Behavior/Name/RM21_SkyElite': '3등급 창공의 분노 /// Rank 3 Sky Fury',
    'Behavior/Tooltip/RM21_SkyElite': '처음부터 3등급입니다. 주는 피해 +75%. 경험치 성장은 없습니다. /// Rank 3 from the start. +75% damage dealt. Does not gain experience.',
    'Weapon/Name/VikingMengskAir': '란저 어뢰 /// Lanzer Torpedoes',
    'Weapon/Name/VikingMengskAirMassive': '란저 어뢰 /// Lanzer Torpedoes',
    'Weapon/Name/VikingMengskGround': '쌍발 개틀링 포 /// Twin Gatling Cannons',
    'Weapon/Name/VikingMengskGroundMassive': '쌍발 개틀링 포 /// Twin Gatling Cannons',
}
HOT = {'AssaultModeMengsk': 'D', 'FighterModeMengsk': 'F', 'MorphtoRavenMengskSieged': 'E', 'MorphtoRavenMengsk': 'D'}
WEAP = ['VikingMengskAir', 'VikingMengskAirMassive', 'VikingMengskGround', 'VikingMengskGroundMassive']
DMG = ['LanzerTorpedoesMengskDamage', 'VikingMengskAirMassiveDamage', 'TwinGatlingCannonsMengsk', 'VikingMengskGroundMassiveDamage']


def sub1(s, a, b):
    assert s.count(a) == 1, a[:100]
    return s.replace(a, b)


def drop_buttons(s, pat):
    s = re.sub(r'\s*<LayoutButtons Face="[^"]*(?:%s)[^"]*"[^>]*/>' % pat, '', s)
    return re.sub(r'\s*<LayoutButtons>\s*<Face value="[^"]*(?:%s)[^"]*"\s*/?>.*?</LayoutButtons>' % pat, '', s, flags=re.S)


def unitfix(t):
    for uid in VIK + RAV:
        b = first(t, 'CUnit', uid); s = b.group(0)
        s = re.sub(r'\s*<EffectArray index="Create" value="MengskVeteranTrigger" ?/>', '', s)
        s = re.sub(r'\s*<BehaviorArray Link="[^"]*Veterancy[^"]*" ?/>', '', s)
        s = re.sub(r'\s*<TacticalAIThink value="[^"]*" ?/>', '', s)
        s = drop_buttons(s, 'Veterancy|Locked|ImperialMandate|CheatDeath|VikingMengskSpeed|BlimpMengskTopbar')
        s = re.sub(r' Requirements="HaveMengskVeterancyVikingMengsk[^"]*"', '', s)
        s = re.sub(r'\s*<Requirements value="HaveMengskVeterancyVikingMengsk[^"]*"\s*/>', '', s)
        s = sub1(s, '<FlagArray index="PreventDestroy" value="1" />', '<FlagArray index="PreventDestroy" value="0" />')
        if uid in VIK:
            for tag, v in (('LifeStart', '480'), ('LifeMax', '480'), ('Food', '-2')):
                s, n = re.subn(rf'<{tag} value="[^"]*" />', f'<{tag} value="{v}" />', s, count=1); assert n == 1, (uid, tag)
            s = sub1(s, '<CostResource index="Vespene" value="375" />', '<CostResource index="Vespene" value="75" />')
            assert '<LifeArmor value' not in s
            s = s.replace('<LifeMax value="480" />', '<LifeMax value="480" /><LifeArmor value="3" />')
            s = s.replace('</CUnit>', '<BehaviorArray Link="RM21_SkyElite" /><RankDisplay value="Never" /></CUnit>')
        else:
            s = re.sub(r'<RankDisplay value="[^"]*" ?/>', '<RankDisplay value="Never" />', s)
        assert not re.search(r'Veteran|MengskLevel|Mandate|CheatDeath|Topbar|Locked', s), (uid, re.findall(r'\w*(?:Veteran|MengskLevel|Mandate|CheatDeath|Topbar|Locked)\w*', s))
        t = t[:b.start()] + s + t[b.end():]
    return t


def effectfix(t):
    for sw, mass in (('VikingMengskWeaponAirSwitch', 'VikingMengskWeaponAirMassive'), ('VikingMengskWeaponGroundSwitch', 'VikingMengskWeaponGroundMassive')):
        b = first(t, 'CEffectSwitch', sw)
        s = re.sub(r'\s*<CaseArray Validator="CasterLevelGTE2"[^>]*/>', '', b.group(0))
        s = re.sub(r'<CaseDefault value="[^"]*" ?/>', f'<CaseDefault value="{mass}" />', s)
        assert 'CasterLevel' not in s and mass in s
        t = t[:b.start()] + s + t[b.end():]
    for ab in ('VikingMengskAirAttackDamage', 'VikingMengskGroundAttackDamage'):
        b = first(t, 'CEffectApplyBehavior', ab)
        s = b.group(0)
        assert s.count('<ValidatorArray index="0" value="CasterLevelGTE3" />') == 1
        s = s.replace('<ValidatorArray index="0" value="CasterLevelGTE3" />', '<ValidatorArray index="0" value="NoVikingMengskAttackDamageCooldown" />')
        s = s.replace('<ValidatorArray value="NoVikingMengskAttackDamageCooldown" />', '', 1) if s.count('NoVikingMengskAttackDamageCooldown') == 2 else s
        assert s.count('NoVikingMengskAttackDamageCooldown') == 1 and 'CasterLevel' not in s
        t = t[:b.start()] + s + t[b.end():]
    # Codex: undefined validator (also dangling in the co-op source) -> drop.
    t = t.replace('<ValidatorArray value="VikingMengskAttackDamageCooldownSetTargetFilters" />', '')
    return t


def actorfix(t):
    # check_release: Heart of the Swarm landing dust actors are not in WoL data.
    for a in ('Viking_Land', 'VikingFighter_Land'):
        t = re.sub(r'\s*<On Terms="UnitHeightUpdate\.\*\.Land" Send="Create %s" ?/>' % a, '', t)
    # Witness: propaganda sound/hologram were gated on the stripped top-bar upgrade.
    t = t.replace('; ValidateUnit BlimpMengskTopBarRegen"', '"')
    t = re.sub(r'\s*<On Terms="Upgrade\.BlimpMengskTopbarRegen\.Add;[^"]*"[^>]*/>', '', t)
    assert 'Viking_Land' not in t and 'VikingFighter_Land' not in t and 'BlimpMengskTopbarRegen' not in t
    return t


def buttonfix(t):
    t = t.replace('<TooltipAppender Validator="HaveMasteryMengskRoyalGuardCost" Text="Button/Tooltip/MasteryMengskRoyalGuardCostAppend" />', '')
    b = first(t, 'CButton', 'VikingMengskDodge')
    s = re.sub(r'\s*<HotkeyAlias value="VikingMengskCheatDeath" ?/>', '', b.group(0))
    t = t[:b.start()] + s + t[b.end():]
    assert 'MengskRoyalGuardCost' not in t
    return end_insert(t, BUTTONS)


def soundfix(t):
    # check_release: parent UmojanLabTestTubeDeath is HotS-only; it inherits from Death.
    return t.replace('<CSound id="TerranMengsk_UnitDeath_Ronks" parent="UmojanLabTestTubeDeath">', '<CSound id="TerranMengsk_UnitDeath_Ronks" parent="Death">')


def behaviorfix(t):
    b = first(t, 'CBehaviorBuff', 'VikingMengskFighterDodge')
    s = sub1(b.group(0), '<DisableValidatorArray value="CasterLevelGTE4" />', '')
    t = t[:b.start()] + s + t[b.end():]
    assert 'RM21_SkyElite' not in t
    return end_insert(t, ELITE)


def abilfix(t):
    b = first(t, 'CAbilTrain', 'SummonMercenaries'); s = b.group(0)
    s = sub1(s, '<InfoArray index="Train6">\n            <Button State="Suppressed" />\n        </InfoArray>',
             '<InfoArray index="Train6">\n            <Button State="Restricted" Requirements="RM21_CanHireSky" />\n'
             '            <Unit index="0" value="VikingMengskFighter" />\n            <Unit index="1" value="VikingMengskFighter" />\n'
             '            <Unit index="2" removed="1" />\n        </InfoArray>')
    s = sub1(s, '<InfoArray index="Train7">\n            <Button State="Suppressed" />\n        </InfoArray>',
             '<InfoArray index="Train7">\n            <Button State="Available" Requirements="" />\n'
             '            <Unit index="0" value="RavenMengsk" />\n            <Unit index="1" value="RavenMengsk" />\n        </InfoArray>')
    return t[:b.start()] + s + t[b.end():]


def upgrades(t):
    add = ''
    for n in (1, 2, 3):
        icw = f'Assets\\Textures\\btn-upgrade-terran-shipweaponslevel{n}.dds'
        ica = f'Assets\\Textures\\btn-upgrade-terran-shipplatinglevel{n}.dds'
        w = ''.join(f'<EffectArray Reference="Weapon,{x},Level" Value="1" /><EffectArray Operation="Set" Reference="Weapon,{x},Icon" Value="{icw}" />' for x in WEAP)
        w += ''.join(f'<EffectArray Reference="Effect,{x},Amount" Value="1" />' for x in DMG)
        a = ''.join(f'<EffectArray Reference="Unit,{x},LifeArmorLevel" Value="1" /><EffectArray Reference="Unit,{x},LifeArmor" Value="1" />' for x in VIK + RAV)
        a += ''.join(f'<EffectArray Operation="Set" Reference="Actor,{x},LifeArmorIcon" Value="{ica}" />' for x in ('VikingMengskFighter', 'VikingMengskAssault', 'RavenMengsk'))
        uc = ''.join(f'<EffectArray Reference="Weapon,{x},RateMultiplier" Value="0.05" />' for x in WEAP)
        vp = ''.join(f'<EffectArray Operation="Multiply" Reference="Unit,{x},{f}" Value="1.05" />' for x in VIK + RAV for f in ('LifeMax', 'LifeStart'))
        for uid, xml in ((f'TerranShipWeaponsLevel{n}', w), (f'TerranShipWeaponsUltraCapacitorsLevel{n}', w + uc),
                         (f'TerranShipArmorsLevel{n}', a), (f'TerranShipArmorsVanadiumPlatingLevel{n}', a + vp)):
            m = list(re.finditer(r'<CUpgrade id="%s"[^>]*>.*?</CUpgrade>' % uid, t, re.S))
            if m:
                assert 'VikingMengsk' not in m[0].group(0)
                p = m[0].end() - len('</CUpgrade>')
                t = t[:p] + xml + t[p:]
            else:
                add += f'<CUpgrade id="{uid}">{xml}</CUpgrade>'
    return end_insert(t, add) if add else t


SCRIPT_RE = 'bool gt_rm21Viking_Func (bool testConds, bool runActions) {\n    if (!runActions) { return true; }\n'
SCRIPT_ADD = ('    // 0.21.6: Sky Fury (Hel\'s Angels hire slot) once Vikings are unlocked; Imperial Witness (Dusk Wing slot) always.\n'
              '    TechTreeAbilityAllow(1, AbilityCommand("SummonMercenaries", 6), true);\n'
              '    if (TechTreeUpgradeCount(1, "RMA_VikingUnlocked", c_techCountQueuedOrBetter) > 0) { TechTreeAbilityAllow(1, AbilityCommand("SummonMercenaries", 5), true); }\n')
INIT_RE = 'void gf_rm21VikingInit () {\n    if (gt_rm21Viking != null) { return; }\n'
INIT_ADD = ''.join(f'    TechTreeUnitAllow(1, "{u}", true);\n' for u in VIK + RAV)


def script(raw):
    nl = '\r\n' if '\r\n' in raw else '\n'
    t = raw.replace('\r\n', '\n')
    assert 'SummonMercenaries", 5' not in t and 'SummonMercenaries",5' not in t and 'SummonMercenaries",6' not in t
    t = sub1(t, SCRIPT_RE, SCRIPT_RE + SCRIPT_ADD)
    t = sub1(t, INIT_RE, INIT_RE + INIT_ADD)
    return t.replace('\n', nl)


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z, tempfile.TemporaryDirectory() as tmp:
        assert OLD in z.read('metadata.txt').splitlines()
        root = Path(tmp); rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        before = {}
        for M in MAPS:
            for n in z.namelist():
                if n.startswith(M + '.SC2Map/'): z.extract(n, root)
            m = root / f'{M}.SC2Map'; gd = m / 'base.sc2data/gamedata'
            before.update({str(p.relative_to(root)).replace('\\', '/'): p.read_bytes() for p in m.rglob('*') if p.is_file()})
            bt = (gd / 'buttondata.xml').read_text('utf-8')
            assert 'id="HireHelsAngels"' not in bt and 'id="HireDuskWing"' not in bt and 'VikingMengsk' not in (gd / 'unitdata.xml').read_text('utf-8'), M
            subprocess.run([sys.executable, str(HERE / 'port_units.py'), str(m), '--liberty-base', '--skip-existing', '--with-mengsk', DROP, *VIK, *RAV],
                           check=True, stdout=subprocess.DEVNULL)
            (m / 'ported_shared_refs.txt').unlink(missing_ok=True)
            def ed(name, f):
                p = gd / name; p.write_text(f(p.read_text('utf-8')), 'utf-8')
            ed('unitdata.xml', unitfix)
            ed('effectdata.xml', effectfix)
            ed('behaviordata.xml', behaviorfix)
            ed('abildata.xml', abilfix)
            ed('buttondata.xml', buttonfix)
            ed('actordata.xml', actorfix)
            ed('sounddata.xml', soundfix)
            ed('requirementdata.xml', lambda t: end_insert(t, REQ))
            ed('upgradedata.xml', upgrades)
            sp = m / 'mapscript.galaxy'; sp.write_bytes(script(sp.read_bytes().decode('utf-8')).encode('utf-8'))
            ko = m / KO; kb = set_lines(ko.read_bytes(), STR); V35.gate('kokr', kb); ko.write_bytes(kb)
            for loc in V35.OTHER_LOCALES:
                (m / f'{loc}.sc2data/localizeddata/gamestrings.txt').write_bytes(V35.other_locale(kb))
            for loc in LOCS:
                q = m / f'{loc}.sc2data/localizeddata/gamehotkeys.txt'
                q.write_bytes(set_lines(q.read_bytes(), {f'Button/Hotkey/{k}': v for k, v in HOT.items()}))
            for f in gd.glob('*.xml'): E.parse(f)
            for p in m.rglob('*'):
                if not p.is_file(): continue
                k = str(p.relative_to(root)).replace('\\', '/')
                if before.get(k) != p.read_bytes(): rep[k] = p.read_bytes()
        new = sorted(k for k in rep if k not in z.namelist())
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist(): w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
                for k in new:
                    zi = zipfile.ZipInfo(k, (2026, 12, 6, 0, 0, 0)); zi.external_attr = 0o644 << 16
                    w.writestr(zi, rep[k], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out, len(rep), 'changed,', len(new), 'new')


if __name__ == '__main__': build(*sys.argv[1:])
