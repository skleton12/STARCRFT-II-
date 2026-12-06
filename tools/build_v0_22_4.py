#!/usr/bin/env python3
"""0.22.3 -> 0.22.4: 동맹 수송 대군주 속도·의료선 연구 (사용자 2026-12-06 "저그 수송선 느림 의료선 연구 없음").

(1) 지원 맵 14개: 원시저그 동맹 수송 대군주(OverlordTransport, 속도 0.6445)는 자날 대군주 속도 업그레이드가
    닿지 않는다. 숨은 업그레이드 RM22_OLSpeed(속도 +2.1 → 약 2.75 = 의료선, 가속 +1.6, 시험값)를 대군주 수송
    업그레이드와 같은 자리에서 동맹에게 준다.
(2) 우주공항 연구가 있는 14개 맵(바이킹 연구 맵): 우주공항 기술실·기술 반응로 (1,2)·(1,3)에 무기고에서 안 산
    의료선 기술 — 신속 투하(MedivacRapidDeployment)·고급 치료 인공지능(AdvancedHealingAI). Research29/30,
    100/100·60초 시험값, 원작 업그레이드라 샀거나 진행 중이면 숨는다. 의료선 해금(StarportTrain 0 또는 의료선
    보유, 1초마다) 뒤에만 보인다. Game not run.

Usage: python3 tools/build_v0_22_4.py <0.22.3 zip> <new output zip>
"""
import argparse, re, sys, zipfile
import xml.etree.ElementTree as E
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_v035 as V35
from build_v0111 import GD, KO
from build_v062 import set_lines, LOCS
from build_v092 import first, end_insert

OLD, NEW = b'version=0.22.3', b'version=0.22.4'
MAPS = ['TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02', 'THorner03', 'THorner04',
        'TTychus03', 'TTychus02', 'THanson02', 'THanson03A', 'THanson03B', 'TTychus04']
COST = '<Resource index="Minerals" value="100" /><Resource index="Vespene" value="100" />'
NOTE = (' (무기고에서 사지 않았을 때 미션 안에서 연구, 시험값)', ' (In-mission research when not bought at the Armory; trial value.)')
ITEMS = [
    ('RMA_MedRapid', 'MedivacRapidDeployment', 29, 2, 'D', 'Assets\\Textures\\btn-techupgrade-terran-rapiddeployment.dds',
     ('신속 투하', 'Rapid Deployment Tube'),
     ('의료선이 탑승한 유닛을 매우 빠르게 내립니다.' + NOTE[0], 'Medivacs unload units much faster.' + NOTE[1])),
    ('RMA_MedHealAI', 'AdvancedHealingAI', 30, 3, 'A', 'Assets\\Textures\\btn-ability-terran-advancedhealingai.dds',
     ('고급 치료 인공지능', 'Advanced Healing AI'),
     ('의료선이 두 유닛을 동시에 치료합니다.' + NOTE[0], 'Medivacs can heal two units at once.' + NOTE[1])),
]
UPG = ('<CUpgrade id="RMA_MedivacUnlocked"><Race value="Terr" /><Flags index="UpgradeCheat" value="0" /></CUpgrade>'
       '<CUpgrade id="RM22_OLSpeed"><Race value="Zerg" /><Flags index="UpgradeCheat" value="0" /><MaxLevel value="1" />'
       '<AffectedUnitArray value="OverlordTransport" />'
       '<EffectArray Reference="Unit,OverlordTransport,Speed" Value="2.1" />'
       '<EffectArray Reference="Unit,OverlordTransport,Acceleration" Value="1.6" /></CUpgrade>')
SCRIPT = ('// 0.22.4: Medivac research gate (Medivac unlocked or a Medivac owned), checked every second.\n'
          'trigger gt_rm22Medivac;\n\n'
          'bool gt_rm22Medivac_Func (bool testConds, bool runActions) {\n'
          '    if (!runActions) { return true; }\n'
          '    if (TechTreeUpgradeCount(1, "RMA_MedivacUnlocked", c_techCountQueuedOrBetter) == 0 && (TechTreeAbilityIsAllowed(1, AbilityCommand("StarportTrain", 0))\n'
          '        || gf_rm21Has("Medivac"))) {\n'
          '        TechTreeUpgradeAddLevel(1, "RMA_MedivacUnlocked", 1);\n    }\n'
          '    return true;\n}\n\n'
          'void gf_rm22MedivacInit () {\n'
          '    if (gt_rm22Medivac != null) { return; }\n'
          '    TechTreeUpgradeAllow(1, "RMA_MedivacUnlocked", true);\n'
          '    TechTreeUpgradeAllow(1, "MedivacRapidDeployment", true);\n'
          '    TechTreeUpgradeAllow(1, "AdvancedHealingAI", true);\n'
          + ''.join(f'    TechTreeAbilityAllow(1, AbilityCommand("StarportTechLabResearch", {n - 1}), true);\n' for n in (29, 30)) +
          '    gt_rm22Medivac = TriggerCreate("gt_rm22Medivac_Func");\n'
          '    TriggerAddEventTimePeriodic(gt_rm22Medivac, 1.0, c_timeGame);\n}\n\n')
OLGRANT = '    TechTreeUpgradeAddLevel(p,"overlordtransport",1-TechTreeUpgradeCount(p,"overlordtransport",c_techCountCompleteOnly));\n'


def patch(files):
    strs, hk = {}, {}
    btn = abil = req = node = card = ''
    for bid, upg, n, col, key, icon, (nk, ne), (tk, te) in ITEMS:
        btn += (f'<CButton id="{bid}"><Icon value="{icon}" /><Name value="Button/Name/{bid}" /><Tooltip value="Button/Tooltip/{bid}" />'
                f'<Hotkey value="Button/Hotkey/{bid}" /><TooltipFlags index="ShowLevel" value="0" /></CButton>')
        abil += (f'<InfoArray index="Research{n}" Time="60" Upgrade="{upg}">{COST}<Button DefaultButtonFace="{bid}" State="Available" '
                 f'Requirements="{bid}Learn" /></InfoArray>')
        card += f'<LayoutButtons Face="{bid}" Type="AbilCmd" AbilCmd="StarportTechLabResearch,Research{n}" Row="1" Column="{col}" />'
        req += f'<CRequirement id="{bid}Learn"><NodeArray index="Show" Link="{bid}Show" /><NodeArray index="Use" Link="{bid}Show" /></CRequirement>'
        node += (f'<CRequirementCountUpgrade id="{bid}Queued"><Count Link="{upg}" State="QueuedOrBetter" /></CRequirementCountUpgrade>'
                 f'<CRequirementNot id="{bid}NotQueued"><OperandArray index="0" value="{bid}Queued" /></CRequirementNot>'
                 f'<CRequirementAnd id="{bid}Show"><OperandArray value="{bid}NotQueued" /><OperandArray value="RMA_MedivacGate" /></CRequirementAnd>')
        strs[f'Button/Name/{bid}'] = f'{nk} 연구 /// Research {ne}'
        strs[f'Button/Tooltip/{bid}'] = f'{tk} /// {te}'
        hk[bid] = key
    node += '<CRequirementCountUpgrade id="RMA_MedivacGate"><Count Link="RMA_MedivacUnlocked" State="CompleteOnly" /></CRequirementCountUpgrade>'
    changed = set()
    for m in MAPS:
        P = lambda f: f'{m}.SC2Map/{GD}{f}'
        t = files[P('unitdata.xml')].decode('utf-8')
        for u in ('StarportTechLab', 'StarportTechReactor'):
            b = first(t, 'CUnit', u)
            c0 = re.search(r'<CardLayouts index="0">(.*?)</CardLayouts>', b.group(0), re.S)
            assert c0 and not re.search(r'Row="1" Column="[23]"', c0.group(1)), (m, u)
            p = b.start() + c0.end(1); t = t[:p] + card + t[p:]
        files[P('unitdata.xml')] = t.encode('utf-8')
        t = files[P('abildata.xml')].decode('utf-8')
        b = first(t, 'CAbilResearch', 'StarportTechLabResearch')
        assert all(f'index="Research{n}"' not in b.group(0) for n in (29, 30)), m
        p = b.end() - len('</CAbilResearch>'); files[P('abildata.xml')] = (t[:p] + abil + t[p:]).encode('utf-8')
        for f, x in (('buttondata.xml', btn), ('requirementdata.xml', req), ('requirementnodedata.xml', node), ('upgradedata.xml', UPG)):
            t = files[P(f)].decode('utf-8'); assert 'RMA_MedivacUnlocked' not in t and 'RMA_MedRapid' not in t and 'RM22_OLSpeed' not in t, (m, f)
            files[P(f)] = end_insert(t, x).encode('utf-8')
        for f in ('unitdata.xml', 'abildata.xml', 'buttondata.xml', 'requirementdata.xml', 'requirementnodedata.xml', 'upgradedata.xml'):
            E.fromstring(files[P(f)]); changed.add(P(f))
        k = f'{m}.SC2Map/mapscript.galaxy'; t = files[k].decode('utf-8-sig'); nl = '\r\n' if '\r\n' in t else '\n'; t = t.replace('\r\n', '\n')
        assert t.count(OLGRANT) == 1, m
        t = t.replace(OLGRANT, OLGRANT + OLGRANT.replace('"overlordtransport"', '"RM22_OLSpeed"'))
        a = 'void InitMap () {\n'; assert t.count(a) == 1; t = t.replace(a, SCRIPT + a)
        a = '    gf_rm21VikingInit();\n'; assert t.count(a) == 1, m; t = t.replace(a, a + '    gf_rm22MedivacInit();\n')
        assert t.index('bool gf_rm21Has') < t.index('trigger gt_rm22Medivac'), m
        files[k] = t.replace('\n', nl).encode('utf-8'); changed.add(k)
        k = f'{m}.SC2Map/{KO}'
        ko = set_lines(files[k], strs); V35.gate('kokr', ko); files[k] = ko; changed.add(k)
        for loc in V35.OTHER_LOCALES:
            q = f'{m}.SC2Map/{loc}.sc2data/localizeddata/gamestrings.txt'; files[q] = V35.other_locale(ko); changed.add(q)
        for loc in LOCS:
            q = f'{m}.SC2Map/{loc}.sc2data/localizeddata/gamehotkeys.txt'
            files[q] = set_lines(files[q], {f'Button/Hotkey/{b}': h for b, h in hk.items()}); changed.add(q)
    return changed


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src', type=Path); ap.add_argument('dst', type=Path); a = ap.parse_args()
    if a.dst.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(a.src) as zi:
        files = {i.filename: zi.read(i) for i in zi.infolist()}; infos = zi.infolist()
    assert OLD in files['metadata.txt']; files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
    changed = patch(files)
    with zipfile.ZipFile(a.dst, 'x', zipfile.ZIP_DEFLATED) as zo:
        for info in infos:
            z = zipfile.ZipInfo(info.filename, info.date_time); z.external_attr = 0o644 << 16; z.compress_type = zipfile.ZIP_DEFLATED
            zo.writestr(z, files[info.filename])
    print(a.dst, len(changed), 'changed')


if __name__ == '__main__':
    main()
