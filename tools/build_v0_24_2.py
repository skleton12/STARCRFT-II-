#!/usr/bin/env python3
"""0.24.1 -> 0.24.2: 전투순양함 = 용병 잭슨의 복수단, 고용소 = 멩스크 아우구스트그라드의 자랑, 전투순양함 연구, 황제의 증인 무제한
(사용자 2026-12-07 "전순 업글과 전순이 왜 용병 전순이 아니지 그리고 용병 고용소에 전순 용병은 멩스크 전순인거지 그리고 황제의 증인은
무한으로 생성가능하게 해달라니까").

우주공항 연구가 있는 15개 맵(4~9·11·12·14·15·20·21·21b·22·23번):
  - 레이너 전투순양함 -> 자날 용병 전투순양함 잭슨의 복수단(DukesRevenge, 능력치 자날 그대로 — 생명력 700·장갑 3, 야마토 포·
    미사일 포·방어막). 우주공항 전투순양함 칸(StarportTrain Train4)·버튼은 플레이어 1만, 넘어오거나 생산된 전투순양함도 바꿈.
    공허의 나락 1단계(전투순양함 강습)는 원작 그대로 두고 2단계부터 바꿈 (밴시 0.23.2와 같음). 원작이 쓰는 전투순양함 수 확인도 셈.
  - 우주공항 기술실·기술 반응로 (0,3)·(0,4): 무기고에서 안 산 전투순양함 기술 — 미사일 포(HurricaneMissiles, M)·방어막
    (DefensiveMatrix, E). Research13/14, 100/100·60초 시험값, 샀으면 숨음, 전투순양함 해금 뒤에만 보임. 끝나면 원작 구매와 같은 능력
    명령(MissilePods·DukesRevengeMissilePods / DefensiveMatrix·DukesRevengeDefensiveMatrix)을 허용.
  - 용병 고용소 원작 잭슨의 복수단 칸(SummonMercenaries Train8, (2,0), 0.3.1부터 숨김) = 협동전 멩스크 아우구스트그라드의 자랑
    (BattlecruiserMengsk) 1기. 충전 1·재사용 420초·공중 투하는 원작 칸 그대로, 전투순양함 해금 뒤 고용. port_units --with-mengsk로 이식,
    사령관 성장(진급·제국 명령·레벨 잠금·사거리 오라 연구·부활)은 빼고 처음부터 3등급(0.4.68): 생명력 800+600=1400, 장갑 3+3=6,
    주는 피해 +75%(RM24_BCElite), 야마토 포·전술 차원 도약 충전 2회, 3등급 야마토(주변 대상까지). 비용·인구 400/300·6 (시험값,
    협동전 원본 400/900·10). 함선 공방업(평소·울트라 축전기·바나듐판·공학 연구소 0.8.2판)에 줄을 직접 넣음.
  - 황제의 증인 고용(Train7)은 충전·재사용 대기 없이 계속 고용 (사용자 "제한없이").
한국어 이름은 코덱스 확인(잭슨의 복수단·미사일 포·방어막 — 나무위키, 아우구스트그라드의 자랑·전술 차원 도약 — 블리자드 멩스크 소개).
Game not run.

Usage: python3 tools/build_v0_24_2.py <0.24.1 zip> <new output zip>
"""
import argparse, re, shutil, subprocess, sys, tempfile, zipfile
import xml.etree.ElementTree as E
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v035 as V35
from build_v0111 import GD, KO
from build_v062 import set_lines, LOCS
from build_v092 import first, end_insert

OLD, NEW = b'version=0.24.1', b'version=0.24.2'
MAPS = ['TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02', 'THorner03', 'THorner04',
        'TTychus03', 'TTychus02', 'THanson02', 'THanson03A', 'THanson03B', 'TTychus04', 'TTychus05']
BC = 'BattlecruiserMengsk'
DROP = ('--drop=Veterancy|ImperialMandate|Airlift|MengskVeteran|MengskLevel|ACGluescreen|Commander|Prestige|Mastery|'
        'MedivacMengsk|BlimpMengskTopbar|CheatDeath|RangeAura|BonusRange')
DRICON = 'Assets\\Textures\\BTN-Unit-Terran-BattlecruiserLoki.dds'
BCICON = 'Assets\\Textures\\btn-unit-terran-battlecruisermengsk.dds'
COST = '<Resource index="Minerals" value="100" /><Resource index="Vespene" value="100" />'
NOTE = (' (무기고에서 사지 않았을 때 미션 안에서 연구, 시험값)', ' (In-mission research when not bought at the Armory; trial value.)')
# (button, upgrade, research n, techlab layout index or None, reactor layout index or None, col, hotkey, icon, name, tooltip, abilities)
ITEMS = [
    ('RMA_BCPods', 'HurricaneMissiles', 13, 4, None, 3, 'M', 'Assets\\Textures\\btn-techupgrade-terran-missilepods.dds',
     ('미사일 포', 'Missile Pods'),
     ('전투순양함(잭슨의 복수단)이 대상 지역의 공중 유닛에게 미사일을 퍼붓는 능력을 얻습니다.' + NOTE[0],
      'Battlecruisers (Jackson\'s Revenge) gain an ability that fires missiles at air units in the target area.' + NOTE[1]),
     ('MissilePods', 'DukesRevengeMissilePods')),
    ('RMA_BCMatrix', 'DefensiveMatrix', 14, 3, 7, 4, 'E', 'Assets\\Textures\\btn-techupgrade-terran-defensivematrix.dds',
     ('방어막', 'Defensive Matrix'),
     ('전투순양함(잭슨의 복수단)이 잠시 받는 피해를 크게 줄이는 방어막 능력을 얻습니다.' + NOTE[0],
      'Battlecruisers (Jackson\'s Revenge) gain a Defensive Matrix ability that briefly absorbs incoming damage.' + NOTE[1]),
     ('DefensiveMatrix', 'DukesRevengeDefensiveMatrix')),
]
ELITE = ('<CBehaviorBuff id="RM24_BCElite"><BehaviorFlags index="Permanent" value="1" /><MaxStackCount value="1" />'
         '<InfoIcon value="Assets\\Textures\\btn-upgrade-terran-shipweaponslevel3.dds" /><Modification>'
         '<DamageDealtFraction index="Melee" value="0.75" /><DamageDealtFraction index="Ranged" value="0.75" />'
         '<DamageDealtFraction index="Splash" value="0.75" /></Modification></CBehaviorBuff>')
HIRE_BTN = (f'<CButton id="HireDukesRevenge"><Icon value="{BCICON}" /><AlertIcon value="{BCICON}" />'
            '<Name value="Button/Name/RM24_HireBC" /><Tooltip value="Button/Tooltip/RM24_HireBC" /><Hotkey value="Button/Hotkey/RM24_HireBC" /></CButton>')
REQ = '<CRequirement id="RM24_CanHireBC"><NodeArray index="Show" Link="RMA_BCGate" /><NodeArray index="Use" Link="RMA_BCGate" /></CRequirement>'
NAME_DR, NAME_BC = ('잭슨의 복수단', "Jackson's Revenge"), ('아우구스트그라드의 자랑', 'Pride of Augustgrad')
STR = {
    'Unit/Name/DukesRevenge': '%s /// %s' % NAME_DR,
    'Button/Name/RM24_DukesRevenge': '%s /// %s' % NAME_DR,
    'Button/Tooltip/RM24_DukesRevenge': ('용병 전투순양함입니다. 공중·지상 유닛을 공격하고 야마토 포를 쏩니다. 무기고·미션 연구로 미사일 포·방어막을 얻습니다. '
                                        '/// Mercenary Battlecruiser. Attacks air and ground units and fires the Yamato Cannon. Gains Missile Pods '
                                        'and Defensive Matrix from the Armory or in-mission research.'),
    f'Unit/Name/{BC}': '%s /// %s' % NAME_BC,
    f'Button/Name/{BC}': '%s /// %s' % NAME_BC,
    f'Button/Tooltip/{BC}': '멩스크 협동전 전투순양함입니다. /// Mengsk co-op Battlecruiser.',
    'Button/Name/RM24_HireBC': '%s 고용 /// Hire %s' % NAME_BC,
    'Button/Tooltip/RM24_HireBC': ('3등급 아우구스트그라드의 자랑 1기를 고용합니다. 인구 6. 생명력 1400·장갑 6·피해 +75%. 야마토 포(충전 2회, 주변 적까지 맞힘)와 '
                                   '전술 차원 도약(충전 2회)을 씁니다. 함선 공방업이 적용됩니다.<n/><n/>멩스크 협동전 전투순양함입니다. 전투순양함을 해금하면 '
                                   '고용할 수 있습니다. (수치 시험값) /// Hires 1 rank 3 Pride of Augustgrad. 6 supply. 1400 life, 6 armor, +75% damage. '
                                   'Uses the Yamato Cannon (2 charges, also hits nearby enemies) and Tactical Jump (2 charges). Receives ship weapon and '
                                   'plating upgrades.<n/><n/>Mengsk co-op Battlecruiser. Available once Battlecruisers are unlocked. (Trial values.)'),
    'Button/Name/YamatoGunMengsk': '야마토 포 /// Yamato Cannon',
    'Button/Tooltip/YamatoGunMengsk': ('대상에게 강력한 야마토 포를 쏴 피해 300을 주고 주변 적에게도 피해를 줍니다. 충전 2회. '
                                       '/// Fires a Yamato Cannon at the target for 300 damage, also damaging nearby enemies. 2 charges.'),
    'Button/Name/BattlecruiserMengskHyperjump': '전술 차원 도약 /// Tactical Jump',
    'Button/Tooltip/BattlecruiserMengskHyperjump': '지정한 위치로 순간 이동합니다. 충전 2회. /// Teleports to the target location. 2 charges.',
    'Behavior/Name/RM24_BCElite': '3등급 아우구스트그라드의 자랑 /// Rank 3 Pride of Augustgrad',
    'Behavior/Tooltip/RM24_BCElite': '처음부터 3등급입니다. 주는 피해 +75%. 경험치 성장은 없습니다. /// Rank 3 from the start. +75% damage dealt. Does not gain experience.',
    'Weapon/Name/SwitchLaserBatteryMengsk': '레이저 포대 /// Laser Battery',
    'Button/Tooltip/RM21_HireWitness': ('황제의 증인 2기를 고용합니다. 기당 인구 2. 충전·재사용 대기 없이 계속 고용할 수 있습니다. 탐지기입니다. 선전 모드로 바꾸면 '
                                        '움직일 수 없지만 시야와 탐지 범위가 넓어지고 주변 15 안 아군의 이동·공격 속도가 20% 빨라집니다. 함선 장갑 업그레이드가 '
                                        '적용됩니다.<n/><n/>멩스크 협동전 비행선입니다. /// Hires 2 Imperial Witnesses. 2 supply each. No charges or cooldown: '
                                        'hire as many as you like. Detector. In Propaganda Mode it cannot move, but gains sight and detection range and gives '
                                        'allies within 15 range +20% movement and attack speed. Receives ship plating upgrades.<n/><n/>Mengsk co-op airship.'),
}
HOT = {'RMA_BCPods': 'M', 'RMA_BCMatrix': 'E', 'RM24_HireBC': 'G', 'YamatoGunMengsk': 'Y', 'BattlecruiserMengskHyperjump': 'J'}
DMG = ['ATSLaserBatteryMengskU', 'ATALaserBatteryMengskU']


def sub1(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:120])
    return s.replace(a, b)


def drop_buttons(s, pat):
    s = re.sub(r'\s*<LayoutButtons Face="[^"]*(?:%s)[^"]*"[^>]*/>' % pat, '', s)
    return re.sub(r'\s*<LayoutButtons>\s*<Face value="[^"]*(?:%s)[^"]*"\s*/?>.*?</LayoutButtons>' % pat, '', s, flags=re.S)


def unitfix(t):
    b = first(t, 'CUnit', BC); s = b.group(0)
    s = re.sub(r'\s*<EffectArray index="Create" value="MengskVeteranTrigger" ?/>', '', s)
    s = re.sub(r'\s*<BehaviorArray Link="[^"]*(?:Veterancy|BonusRange)[^"]*" ?/>', '', s)
    s = drop_buttons(s, 'Veterancy|ImperialMandate|RangeAura')
    # rank 3: only the two-charge Yamato / Tactical Jump
    for a in ('BattlecruiserMengskYamato', 'BattlecruiserMengskHyperjump'):
        s = sub1(s, f'<AbilArray Link="{a}" />', '')
        s, n = re.subn(r'\s*<LayoutButtons Face="[^"]*" Type="AbilCmd" AbilCmd="%s,Execute"[^>]*/>' % a, '', s); assert n == 1, a
    s = re.sub(r'\s*<ReviveInfoBase>.*?</ReviveInfoBase>', '', s, flags=re.S)
    s = sub1(s, '<FlagArray index="PreventDestroy" value="1" />', '<FlagArray index="PreventDestroy" value="0" />')
    for tag, v in (('LifeStart', '1400'), ('LifeMax', '1400'), ('LifeArmor', '6'), ('Food', '-6')):
        s, n = re.subn(rf'<{tag} value="[^"]*" />', f'<{tag} value="{v}" />', s, count=1); assert n == 1, tag
    s = sub1(s, '<CostResource index="Vespene" value="900" />', '<CostResource index="Vespene" value="300" />')
    s = s.replace('</CUnit>', '<BehaviorArray Link="RM24_BCElite" /><RankDisplay value="Never" /></CUnit>')
    assert not re.search(r'Veteran|MengskLevel|Mandate|RangeAura|BonusRange|Revive', s), re.findall(r'\w*(?:Veteran|MengskLevel|Mandate|RangeAura|BonusRange|Revive)\w*', s)
    return t[:b.start()] + s + t[b.end():]


def abilfix(t):
    for a in ('BattlecruiserMengskYamatoTwoCharges', 'BattlecruiserMengskHyperjumpTwoCharges'):
        b = first(t, 'CAbilEffectTarget', a)
        s = sub1(b.group(0), ' Requirements="HaveMengskVeterancyBattlecruiserMengskGELevel2"', '')
        t = t[:b.start()] + s + t[b.end():]
    b = first(t, 'CAbilTrain', 'SummonMercenaries'); s = b.group(0)
    s = sub1(s, '<InfoArray index="Train7">\n            <Button State="Available" Requirements="" />',
             '<InfoArray index="Train7">\n            <Button State="Available" Requirements="" />\n'
             '            <Charge><CountMax value="0" /><CountStart value="0" /><CountUse value="0" /><Link value="" /></Charge>\n'
             '            <Cooldown><Link value="" /><TimeStart value="0" /><TimeUse value="0" /></Cooldown>')
    s = sub1(s, '<InfoArray index="Train8">\n            <Button State="Suppressed" />\n        </InfoArray>',
             '<InfoArray index="Train8">\n            <Button State="Restricted" Requirements="RM24_CanHireBC" />\n'
             f'            <Unit index="0" value="{BC}" />\n        </InfoArray>')
    t = t[:b.start()] + s + t[b.end():]
    b = first(t, 'CAbilResearch', 'StarportTechLabResearch')
    assert all(f'index="Research{n}"' not in b.group(0) for _, _, n, *_ in ITEMS)
    add = ''.join(f'<InfoArray index="Research{n}" Time="60" Upgrade="{upg}">{COST}<Button DefaultButtonFace="{bid}" State="Available" '
                  f'Requirements="{bid}Learn" /></InfoArray>' for bid, upg, n, *_ in ITEMS)
    p = b.end() - len('</CAbilResearch>')
    return t[:p] + add + t[p:]


def actorfix(t):
    # check_release: WoL has no BattlecruiserLookAt parent / Battlecruiser_Land actor -> drop (cosmetic look-at, landing dust).
    t = re.sub(r'\s*<CActorLookAt id="BattlecruiserLookAt0\d" parent="BattlecruiserLookAt">.*?</CActorLookAt>', '', t, flags=re.S)
    t = re.sub(r'\s*<On Terms="ActorCreation" Send="Create BattlecruiserLookAt0\d" ?/>', '', t)
    t = re.sub(r'\s*<On Terms="UnitHeightUpdate\.\*\.Land" Send="Create Battlecruiser_Land" ?/>', '', t)
    assert 'BattlecruiserLookAt0' not in t and 'Battlecruiser_Land' not in t
    return t


def effectfix(t):
    b = first(t, 'CEffectSwitch', 'BattlecruiserMengskYamatoLevelSwitch')
    s = re.sub(r'\s*<CaseArray Validator="CasterLevelGTE\d"[^>]*/>', '', b.group(0))
    s, n = re.subn(r'<CaseDefault value="[^"]*" ?/>', '<CaseDefault value="BattlecruiserMengskYamatoMultipleSet" />', s); assert n == 1
    assert 'CasterLevel' not in s
    return t[:b.start()] + s + t[b.end():]


def cards(t):
    for u, k in (('StarportTechLab', 3), ('StarportTechReactor', 4)):
        b = first(t, 'CUnit', u)
        c0 = re.search(r'<CardLayouts index="0">(.*?)</CardLayouts>', b.group(0), re.S)
        assert c0, u
        x = ''
        for bid, upg, n, il, ir, col, *_ in ITEMS:
            i = il if u == 'StarportTechLab' else ir
            assert f'Row="0" Column="{col}"' not in c0.group(1), (u, col)
            x += (f'<LayoutButtons {"" if i is None else f"index={chr(34)}{i}{chr(34)} "}Face="{bid}" Type="AbilCmd" '
                  f'AbilCmd="StarportTechLabResearch,Research{n}" Row="0" Column="{col}" />')
            assert i is None or f'index="{i}"' not in c0.group(1), (u, i)
        if u == 'StarportTechLab':  # the hidden original Wraith cloak (array 7) also sits at (0,4)
            assert 'index="7"' not in c0.group(1); x += '<LayoutButtons index="7" removed="1" />'
        p = b.start() + c0.end(1); t = t[:p] + x + t[p:]
    return t


def reqs():
    req = REQ; node = '<CRequirementCountUpgrade id="RMA_BCGate"><Count Link="RMA_BCUnlocked" State="CompleteOnly" /></CRequirementCountUpgrade>'
    for bid, upg, *_ in ITEMS:
        req += f'<CRequirement id="{bid}Learn"><NodeArray index="Show" Link="{bid}Show" /><NodeArray index="Use" Link="{bid}Show" /></CRequirement>'
        node += (f'<CRequirementCountUpgrade id="{bid}Queued"><Count Link="{upg}" State="QueuedOrBetter" /></CRequirementCountUpgrade>'
                 f'<CRequirementNot id="{bid}NotQueued"><OperandArray index="0" value="{bid}Queued" /></CRequirementNot>'
                 f'<CRequirementAnd id="{bid}Show"><OperandArray value="{bid}NotQueued" /><OperandArray value="RMA_BCGate" /></CRequirementAnd>')
    return req, node


def buttons():
    x = HIRE_BTN
    for bid, upg, n, il, ir, col, key, icon, *_ in ITEMS:
        x += (f'<CButton id="{bid}"><Icon value="{icon}" /><Name value="Button/Name/{bid}" /><Tooltip value="Button/Tooltip/{bid}" />'
              f'<Hotkey value="Button/Hotkey/{bid}" /><TooltipFlags index="ShowLevel" value="0" /></CButton>')
    return x


def upgrades(t):
    add = '<CUpgrade id="RMA_BCUnlocked"><Race value="Terr" /><Flags index="UpgradeCheat" value="0" /></CUpgrade>'
    for n in (1, 2, 3):
        icw = f'Assets\\Textures\\btn-upgrade-terran-shipweaponslevel{n}.dds'
        ica = f'Assets\\Textures\\btn-upgrade-terran-shipplatinglevel{n}.dds'
        w = (f'<EffectArray Reference="Weapon,SwitchLaserBatteryMengsk,Level" Value="1" />'
             f'<EffectArray Operation="Set" Reference="Weapon,SwitchLaserBatteryMengsk,Icon" Value="{icw}" />')
        w += ''.join(f'<EffectArray Reference="Effect,{x},Amount" Value="1" />' for x in DMG)
        a = (f'<EffectArray Reference="Unit,{BC},LifeArmorLevel" Value="1" /><EffectArray Reference="Unit,{BC},LifeArmor" Value="1" />'
             f'<EffectArray Operation="Set" Reference="Actor,{BC},LifeArmorIcon" Value="{ica}" />')
        uc = '<EffectArray Reference="Weapon,SwitchLaserBatteryMengsk,RateMultiplier" Value="0.05" />'
        vp = ''.join(f'<EffectArray Operation="Multiply" Reference="Unit,{BC},{f}" Value="1.05" />' for f in ('LifeMax', 'LifeStart'))
        for uid, xml in ((f'TerranShipWeaponsLevel{n}', w), (f'TerranShipWeaponsUltraCapacitorsLevel{n}', w + uc),
                         (f'TerranShipArmorsLevel{n}', a), (f'TerranShipArmorsVanadiumPlatingLevel{n}', a + vp),
                         (f'RM8_UC_Ship{n}', uc), (f'RM8_VP_Ship{n}', vp)):
            m = list(re.finditer(r'<CUpgrade id="%s"[^>]*>.*?</CUpgrade>' % uid, t, re.S))
            if m:
                assert BC not in m[0].group(0), uid
                p = m[0].end() - len('</CUpgrade>'); t = t[:p] + xml + t[p:]
            else:
                assert not uid.startswith('RM8_'), uid
                add += f'<CUpgrade id="{uid}">{xml}</CUpgrade>'
    return end_insert(t, add)


def script(t, m):
    nl = '\r\n' if '\r\n' in t else '\n'; t = t.replace('\r\n', '\n')
    inc = 'include "TriggerLibs/CampaignLib"\n'; assert t.count(inc) == 1
    t = t.replace(inc, inc + 'bool gv_rm24BCOK = %s;  // 0.24.2\n' % ('false' if m == 'TTychus05' else 'true'))
    if m == 'TTychus05':
        a = '    if (gv_m23_started) { return; }\n    gv_m23_started=true;\n'; assert t.count(a) == 1
        j = t.index(a) + len(a)
        t = t[:j] + '    gv_rm24BCOK = true;  // 0.24.2: stage 2 on, Battlecruisers become Jackson\'s Revenge\n' + t[j:]
        old = ('if (!((UnitGroupCount(UnitGroup("Battlecruiser", gv_pLAYER_01_USER, null, UnitFilter(0, 0, 0, (1 << (c_targetFilterHidden - 32))), 0), '
               'c_unitCountAlive) == 0))) {')
        t = sub1(t, old, old.replace('c_unitCountAlive) == 0)))', 'c_unitCountAlive) + UnitGroupCount(UnitGroup("DukesRevenge", gv_pLAYER_01_USER, null, '
                                                                     'UnitFilter(0, 0, 0, (1 << (c_targetFilterHidden - 32))), 0), c_unitCountAlive) == 0)))'))
    line = r'( *)else if \(t=="Banshee" && gv_rm23BanOK\) \{ libNtve_gf_ReplaceUnit\(u,"DuskWing",libNtve_ge_ReplaceUnitOptions_OldUnitsRelative\); \}\n'
    t, n = re.subn(line, lambda x: x.group(0) + f'{x.group(1)}else if (t=="Battlecruiser" && gv_rm24BCOK) {{ libNtve_gf_ReplaceUnit(u,"DukesRevenge",libNtve_ge_ReplaceUnitOptions_OldUnitsRelative); }}\n', t)
    assert n >= 1, (m, n)
    t = t.replace('libCamp_gf_AddUnitTypeToUnitHelpPanel("Battlecruiser",', 'libCamp_gf_AddUnitTypeToUnitHelpPanel("DukesRevenge",')
    allow = ''
    for bid, upg, rn, *_rest in ITEMS:
        abils = _rest[-1]
        allow += (f'    if (TechTreeUpgradeCount(1, "{upg}", c_techCountCompleteOnly) > 0) {{\n'
                  + ''.join(f'        TechTreeAbilityAllow(1, AbilityCommand("{a}", 0), true);\n' for a in abils) + '    }\n')
    SCRIPT = ('// 0.24.2: Raynor\'s Battlecruisers are the mercenary Jackson\'s Revenge; Pride of Augustgrad at the merc compound (Train8);\n'
              '// Battlecruiser research gate and ability unlocks every second.\n'
              'trigger gt_rm24BC;\n\n'
              'bool gt_rm24BC_Func (bool testConds, bool runActions) {\n'
              '    if (!runActions) { return true; }\n'
              '    if (TechTreeUpgradeCount(1, "RMA_BCUnlocked", c_techCountQueuedOrBetter) == 0 && (TechTreeAbilityIsAllowed(1, AbilityCommand("StarportTrain", 3))\n'
              '        || gf_rm21Has("Battlecruiser") || gf_rm21Has("DukesRevenge"))) {\n'
              '        TechTreeUpgradeAddLevel(1, "RMA_BCUnlocked", 1);\n    }\n'
              '    if (TechTreeUpgradeCount(1, "RMA_BCUnlocked", c_techCountCompleteOnly) > 0) { TechTreeAbilityAllow(1, AbilityCommand("SummonMercenaries", 7), true); }\n'
              + allow +
              '    return true;\n}\n\n'
              'void gf_rm24BCInit () {\n'
              '    if (gt_rm24BC != null) { return; }\n'
              '    CatalogFieldValueSet(c_gameCatalogAbil,"StarportTrain","InfoArray[Train4].Unit[0]",1,"DukesRevenge");\n'
              f'    CatalogFieldValueSet(c_gameCatalogButton,"Battlecruiser","Icon",1,"{DRICON.replace(chr(92), chr(92) * 2)}");\n'
              '    CatalogFieldValueSet(c_gameCatalogButton,"Battlecruiser","Name",1,"Button/Name/RM24_DukesRevenge");\n'
              '    CatalogFieldValueSet(c_gameCatalogButton,"Battlecruiser","Tooltip",1,"Button/Tooltip/RM24_DukesRevenge");\n'
              '    TechTreeUnitAllow(1, "DukesRevenge", true);\n'
              f'    TechTreeUnitAllow(1, "{BC}", true);\n'
              '    TechTreeUpgradeAllow(1, "RMA_BCUnlocked", true);\n'
              + ''.join(f'    TechTreeUpgradeAllow(1, "{upg}", true);\n    TechTreeAbilityAllow(1, AbilityCommand("StarportTechLabResearch", {rn - 1}), true);\n'
                        for bid, upg, rn, *_ in ITEMS) +
              '    gt_rm24BC = TriggerCreate("gt_rm24BC_Func");\n'
              '    TriggerAddEventTimePeriodic(gt_rm24BC, 1.0, c_timeGame);\n}\n\n')
    a = 'void InitMap () {\n'; assert t.count(a) == 1; t = t.replace(a, SCRIPT + a)
    a = '    gf_rm23BansheeInit();\n'; assert t.count(a) == 1, m; t = t.replace(a, a + '    gf_rm24BCInit();\n')
    return t.replace('\n', nl)


def patch(files, tmp):
    changed = set()
    req, node = reqs()
    strs = dict(STR)
    for bid, upg, n, il, ir, col, key, icon, (nk, ne), (tk, te), _ in ITEMS:
        strs[f'Button/Name/{bid}'] = f'{nk} 연구 /// Research {ne}'
        strs[f'Button/Tooltip/{bid}'] = f'{tk} /// {te}'
    for m in MAPS:
        root = tmp / m; mp = root / f'{m}.SC2Map'
        pre = f'{m}.SC2Map/'
        for k, v in files.items():
            if k.startswith(pre):
                p = root / k; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(v)
        gd = mp / GD
        assert f'<CUnit id="{BC}"' not in (gd / 'unitdata.xml').read_text('utf-8'), m
        before = {str(p.relative_to(root)).replace('\\', '/'): p.read_bytes() for p in mp.rglob('*') if p.is_file()}
        subprocess.run([sys.executable, str(HERE / 'port_units.py'), str(mp), '--liberty-base', '--skip-existing', '--with-mengsk', DROP, BC],
                       check=True, stdout=subprocess.DEVNULL)
        (mp / 'ported_shared_refs.txt').unlink(missing_ok=True)

        def ed(name, f):
            p = gd / name; p.write_text(f(p.read_text('utf-8')), 'utf-8')
        ed('unitdata.xml', lambda t: cards(unitfix(t)))
        ed('abildata.xml', abilfix)
        ed('effectdata.xml', effectfix)
        ed('actordata.xml', actorfix)
        ed('behaviordata.xml', lambda t: end_insert(t, ELITE))
        ed('buttondata.xml', lambda t: (assert_no(t, 'id="HireDukesRevenge"'), end_insert(t, buttons()))[1])
        ed('requirementdata.xml', lambda t: end_insert(t, req))
        ed('requirementnodedata.xml', lambda t: end_insert(t, node))
        ed('upgradedata.xml', upgrades)
        sp = mp / 'mapscript.galaxy'; sp.write_bytes(script(sp.read_bytes().decode('utf-8-sig'), m).encode('utf-8'))
        ko = mp / KO; kb = set_lines(ko.read_bytes(), strs); V35.gate('kokr', kb); ko.write_bytes(kb)
        for loc in V35.OTHER_LOCALES:
            (mp / f'{loc}.sc2data/localizeddata/gamestrings.txt').write_bytes(V35.other_locale(kb))
        for loc in LOCS:
            q = mp / f'{loc}.sc2data/localizeddata/gamehotkeys.txt'
            q.write_bytes(set_lines(q.read_bytes(), {f'Button/Hotkey/{k}': v for k, v in HOT.items()}))
        for f in gd.glob('*.xml'): E.parse(f)
        for p in mp.rglob('*'):
            if not p.is_file(): continue
            k = str(p.relative_to(root)).replace('\\', '/')
            if before.get(k) != p.read_bytes():
                files[k] = p.read_bytes(); changed.add(k)
        print(m, 'ok')
    return changed


def assert_no(t, x):
    assert x not in t, x
    return t


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src', type=Path); ap.add_argument('dst', type=Path); a = ap.parse_args()
    if a.dst.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(a.src) as zi:
        files = {i.filename: zi.read(i) for i in zi.infolist()}; order = [i.filename for i in zi.infolist()]; dates = {i.filename: i.date_time for i in zi.infolist()}
    assert OLD in files['metadata.txt']; files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
    with tempfile.TemporaryDirectory() as tmp:
        changed = patch(files, Path(tmp))
    with zipfile.ZipFile(a.dst, 'x', zipfile.ZIP_DEFLATED) as zo:
        for name in order + sorted(set(files) - set(order)):
            z = zipfile.ZipInfo(name, dates.get(name, (2026, 12, 7, 0, 0, 0))); z.external_attr = 0o644 << 16; z.compress_type = zipfile.ZIP_DEFLATED
            zo.writestr(z, files[name])
    print(a.dst, len(changed), 'changed')


if __name__ == '__main__':
    main()
