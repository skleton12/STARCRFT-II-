#!/usr/bin/env python3
"""0.20.5 -> 0.20.6: 화염차(황야의 사냥꾼) 연구 (사용자 2026-12-05 "화연차 업글도 적용된거지").

군수 공장 기술실·기술 반응로 (군수 공장이 있는 11개 맵), 0.14.2 공성 전차와 같은 방식(첫 정의 안에 합침):
  - 이중 연결 화염방사기 (TwinLinkedFlameThrowers, 자날 무기고: 화염 범위가 넓어짐) (0,0) W
  - 테르밋 필라멘트 (HellionCampaignInfernalPreIgniter, 자날 무기고: 경장갑 추가 피해 +10, 파란 불꽃) (0,1) F
    원작 업그레이드 그대로라 히페리온에서 샀으면 버튼이 숨고, 황야의 사냥꾼(MercHellion)에 0.20.3의 거울 줄로 적용된다.
    (0,0)·(0,1)은 원작 숨긴 버튼(고성능 포신·공성 모드) 자리 — 카드 배열 2·3번을 덮어써서 그 버튼을 대신한다.
  FactoryTechLabResearch Research17·18, 100/100·60초(시험값), 한 번만. 화염차 해금(FactoryTrain 6번째 칸 또는 화염차·황야의 사냥꾼 보유,
  1초마다 확인) 뒤에만 보인다(표시 업그레이드 RMA_HellionUnlocked). 한국어 이름: 나무위키 무기고 업그레이드(코덱스 확인). Game not run.

Usage: python3 tools/build_v0206.py <0.20.5 zip> <new output zip>
"""
import argparse, copy, re, sys, zipfile
import xml.etree.ElementTree as E
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v035 as V35
from build_v062 import set_lines, KO, GD, LOCS
from build_v092 import first, end_insert

OLD, NEW = b'version=0.20.5', b'version=0.20.6'
MAPS = ['TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02', 'THorner03', 'THorner04',
        'TTychus03', 'TTychus02', 'THanson02']
NOTE = (' 히페리온 무기고에서 사지 않았을 때 미션 안에서 연구합니다.', ' Researched in the mission when not bought at the Hyperion Armory.')
COST = '<Resource index="Minerals" value="100" /><Resource index="Vespene" value="100" />'
# (button, upgrade, research index, card, row, col, hotkey, icon, name, tooltip)
ITEMS = [
    ('RMA_TwinLinked', 'TwinLinkedFlameThrowers', 17, '0', 0, 0, 'W', 'Assets\\Textures\\btn-upgrade-terran-twin-linkedflamethrower.dds',
     ('이중 연결 화염방사기', 'Twin-Linked Flamethrower'), ('화염차·황야의 사냥꾼의 화염 범위가 넓어집니다.' + NOTE[0],
                                                        'Hellions and Outback Hunters get a wider flame area.' + NOTE[1])),
    ('RMA_Thermite', 'HellionCampaignInfernalPreIgniter', 18, '0', 0, 1, 'F', 'Assets\\Textures\\btn-techupgrade-terran-infernalpreigniter.dds',
     ('테르밋 필라멘트', 'Thermite Filaments'), ('화염차·황야의 사냥꾼이 경장갑 대상에게 피해를 10 더 줍니다.' + NOTE[0],
                                               'Hellions and Outback Hunters deal +10 damage to Light targets.' + NOTE[1])),
]
UPG = '<CUpgrade id="RMA_HellionUnlocked"><Race value="Terr" /><Flags index="UpgradeCheat" value="0" /></CUpgrade>'
SCRIPT = ('// 0.20.6: hellion research gate (Hellion unlocked or owned), checked every second.\n'
          'trigger gt_rm20Hellion;\n\n'
          'bool gt_rm20Hellion_Func (bool testConds, bool runActions) {\n'
          '    if (!runActions) { return true; }\n'
          '    if (TechTreeUpgradeCount(1, "RMA_HellionUnlocked", c_techCountQueuedOrBetter) == 0 && (TechTreeAbilityIsAllowed(1, AbilityCommand("FactoryTrain", 5))\n'
          '        || UnitGroupCount(UnitGroup("Hellion", 1, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32))), 0), c_unitCountAlive) > 0\n'
          '        || UnitGroupCount(UnitGroup("MercHellion", 1, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32))), 0), c_unitCountAlive) > 0)) {\n'
          '        TechTreeUpgradeAddLevel(1, "RMA_HellionUnlocked", 1);\n    }\n'
          '    return true;\n}\n\n'
          'void gf_rm20HellionInit () {\n'
          '    if (gt_rm20Hellion != null) { return; }\n'
          '    TechTreeUpgradeAllow(1, "RMA_HellionUnlocked", true);\n'
          '    TechTreeUpgradeAllow(1, "TwinLinkedFlameThrowers", true);\n'
          '    TechTreeUpgradeAllow(1, "HellionCampaignInfernalPreIgniter", true);\n'
          '    TechTreeAbilityAllow(1, AbilityCommand("FactoryTechLabResearch", 16), true);\n'
          '    TechTreeAbilityAllow(1, AbilityCommand("FactoryTechLabResearch", 17), true);\n'
          '    gt_rm20Hellion = TriggerCreate("gt_rm20Hellion_Func");\n'
          '    TriggerAddEventTimePeriodic(gt_rm20Hellion, 1.0, c_timeGame);\n}\n\n')

def build(src, out):
    if out.exists(): raise ValueError('Output must be new')
    strs, hk = {}, {}
    btn = abil = req = node = ''
    cards = {'0': '', 'RMC2': ''}
    for bid, upg, n, card, r, c, key, icon, (nk, ne), (tk, te) in ITEMS:
        btn += (f'<CButton id="{bid}"><Icon value="{icon}" /><Name value="Button/Name/{bid}" /><Tooltip value="Button/Tooltip/{bid}" />'
                f'<Hotkey value="Button/Hotkey/{bid}" /><TooltipFlags index="ShowLevel" value="0" /></CButton>')
        abil += (f'<InfoArray index="Research{n}" Time="60" Upgrade="{upg}">{COST}<Button DefaultButtonFace="{bid}" State="Available" '
                 f'Requirements="{bid}Learn" /></InfoArray>')
        # 원작 카드 배열 2번(고성능 포신 (0,0))·3번(공성 모드 (0,1)) 칸을 덮어써서 원작 숨긴 버튼을 대신한다 (TechLab/TechReactor 부모 0·1 + 원작 2·3).
        cards[card] += (f'<LayoutButtons index="{2 if c == 0 else 3}" Face="{bid}" Type="AbilCmd" AbilCmd="FactoryTechLabResearch,Research{n}" '
                        f'Row="{r}" Column="{c}" />')
        req += f'<CRequirement id="{bid}Learn"><NodeArray index="Show" Link="{bid}Show" /><NodeArray index="Use" Link="{bid}Show" /></CRequirement>'
        node += (f'<CRequirementCountUpgrade id="{bid}Queued"><Count Link="{upg}" State="QueuedOrBetter" /></CRequirementCountUpgrade>'
                 f'<CRequirementNot id="{bid}NotQueued"><OperandArray index="0" value="{bid}Queued" /></CRequirementNot>'
                 f'<CRequirementAnd id="{bid}Show"><OperandArray value="{bid}NotQueued" /><OperandArray value="RMA_HellionGate" /></CRequirementAnd>')
        strs[f'Button/Name/{bid}'] = f'{nk} 연구 /// Research {ne}'
        strs[f'Button/Tooltip/{bid}'] = f'{tk} /// {te}'
        hk[bid] = key
    node += '<CRequirementCountUpgrade id="RMA_HellionGate"><Count Link="RMA_HellionUnlocked" State="CompleteOnly" /></CRequirementCountUpgrade>'
    with zipfile.ZipFile(src) as prev:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt').splitlines()
        files = {k: prev.read(k) for k in prev.namelist()}
        files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
        changed = {'metadata.txt'}
        for m in MAPS:
            P = lambda f: f'{m}.SC2Map/{GD}{f}'
            t = files[P('unitdata.xml')].decode('utf-8')
            for u in ('FactoryTechLab', 'FactoryTechReactor'):
                b = first(t, 'CUnit', u)
                c0 = re.search(r'<CardLayouts index="0">(.*?)</CardLayouts>', b.group(0), re.S)
                assert 'Row="0" Column="0"' not in c0.group(1) and 'Row="0" Column="1"' not in c0.group(1), (m, u)
                p = b.start() + c0.end(1); t = t[:p] + cards['0'] + t[p:]
            files[P('unitdata.xml')] = t.encode('utf-8')
            t = files[P('abildata.xml')].decode('utf-8')
            b = first(t, 'CAbilResearch', 'FactoryTechLabResearch')
            assert all(f'index="Research{n}"' not in b.group(0) for n in (17, 18)), m
            p = b.end() - len('</CAbilResearch>'); files[P('abildata.xml')] = (t[:p] + abil + t[p:]).encode('utf-8')
            for f, x in (('buttondata.xml', btn), ('requirementdata.xml', req), ('requirementnodedata.xml', node), ('upgradedata.xml', UPG)):
                t = files[P(f)].decode('utf-8'); assert 'RMA_HellionUnlocked' not in t and 'RMA_TwinLinked' not in t and 'RMA_HellionGate' not in t, (m, f)
                files[P(f)] = end_insert(t, x).encode('utf-8')
            for f in ('unitdata.xml', 'abildata.xml', 'buttondata.xml', 'requirementdata.xml', 'requirementnodedata.xml', 'upgradedata.xml'):
                E.fromstring(files[P(f)]); changed.add(P(f))
            k = f'{m}.SC2Map/mapscript.galaxy'; t = files[k].decode('utf-8-sig'); nl = '\r\n' if '\r\n' in t else '\n'; t = t.replace('\r\n', '\n')
            a = 'void InitMap () {\n'; assert t.count(a) == 1; t = t.replace(a, SCRIPT + a)
            a = '    gf_rm14TankInit();\n'; assert t.count(a) == 1, m; t = t.replace(a, a + '    gf_rm20HellionInit();\n')
            files[k] = t.replace('\n', nl).encode('utf-8'); changed.add(k)
            k = f'{m}.SC2Map/{KO}'
            ko = set_lines(files[k], strs); V35.gate('kokr', ko); files[k] = ko; changed.add(k)
            for loc in V35.OTHER_LOCALES:
                q = f'{m}.SC2Map/{loc}.sc2data/localizeddata/gamestrings.txt'; files[q] = V35.other_locale(ko); changed.add(q)
            for loc in LOCS:
                q = f'{m}.SC2Map/{loc}.sc2data/localizeddata/gamehotkeys.txt'
                files[q] = set_lines(files[q], {f'Button/Hotkey/{b}': h for b, h in hk.items()}); changed.add(q)
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
                for info in prev.infolist():
                    z.writestr(copy.copy(info), files[info.filename], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as z:
                assert z.testzip() is None and z.namelist() == prev.namelist()
                for k in prev.namelist():
                    if k not in changed: assert z.read(k) == prev.read(k), k
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out)


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('src', type=Path); a.add_argument('out', type=Path)
    x = a.parse_args(); build(x.src, x.out)
