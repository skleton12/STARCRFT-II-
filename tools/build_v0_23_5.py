#!/usr/bin/env python3
"""0.23.4 -> 0.23.5: 밴시 연구 추가 — 초비행 회전날개·첨단 은폐장 (사용자 2026-12-07 "밴시업글도 넣어줘").

우주공항 연구가 있는 15개 맵. 0.23.2의 충격파 미사일 포대·스펙트럼 대역 흡수기(무기고 기술)에 더해, 모드에서 재설계한 협동전
연구 두 개를 우주공항 기술실·기술 반응로 첫 화면 (0,1)·(0,2)에 둔다 (Research11/12) (원작 숨은 버튼 자리 — 기술실은 카드 배열 5·6번
DurableMaterials·SeekerMissile, 기술 반응로는 3·4번 BansheeCloak·RavenEnergy를 덮어씀; 모두 이 모드에서 안 쓰이는 원작 연구).
  - 초비행 회전날개 (RM23_BanSpeed, Research11, F): 그늘날개·밤의 늑대 이동 속도 +1 (공허 대전 BansheeSpeed 값).
  - 첨단 은폐장 (RM23_BanCloak, Research12, V): 노바 협동전 비밀 밴시 연구처럼 은폐가 에너지를 쓰지 않는다 (켤 때 25는 그대로, 은폐 행동의 에너지
    소모를 0으로 — 레이너 업그레이드라 적 밴시는 그대로).
또 0.23.2의 충격파 미사일 포대·스펙트럼 대역 흡수기는 Research31/32였는데 연구 칸은 Research30까지라 버튼이 작동하지 않았다 →
Research9/10으로 옮긴다 (check_release에 검사 추가).
100/100·60초 시험값, 한 번만, 밴시 해금(RMA_BansheeUnlocked) 뒤에만 보임. 한국어 이름은 코덱스 확인(블리자드 패치 노트·나무위키).
Game not run.

Usage: python3 tools/build_v0_23_5.py <0.23.4 zip> <new output zip>
"""
import argparse, re, sys, zipfile
import xml.etree.ElementTree as E
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_v035 as V35
from build_v0111 import GD, KO
from build_v062 import set_lines, LOCS
from build_v092 import first, end_insert

OLD, NEW = b'version=0.23.4', b'version=0.23.5'
MAPS = ['TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02', 'THorner03', 'THorner04',
        'TTychus03', 'TTychus02', 'THanson02', 'THanson03A', 'THanson03B', 'TTychus04', 'TTychus05']
COST = '<Resource index="Minerals" value="100" /><Resource index="Vespene" value="100" />'
NOTE = (' (모드에서 재설계한 협동전 연구, 시험값)', ' (Mod-redesigned co-op research; trial value.)')
# (button/upgrade id, research n, (lab array index, reactor array index), col, hotkey, icon, name, tooltip, upgrade effects)
ITEMS = [
    ('RM23_BanSpeed', 11, (5, 3), 1, 'F', 'Assets\\Textures\\btn-upgrade-terran-hyperflightrotors.dds',
     ('초비행 회전날개', 'Hyperflight Rotors'),
     ('밴시(그늘날개·밤의 늑대)의 이동 속도가 1 증가합니다.' + NOTE[0], 'Increases Banshee (Dusk Wing, Night Wolf) movement speed by 1.' + NOTE[1]),
     '<EffectArray Reference="Unit,DuskWing,Speed" Value="1" /><EffectArray Reference="Unit,RM23_NightWolf,Speed" Value="1" />'
     '<AffectedUnitArray value="DuskWing" /><AffectedUnitArray value="RM23_NightWolf" />'),
    ('RM23_BanCloak', 12, (6, 4), 2, 'V', 'Assets\\Textures\\btn-ability-terran-cloak-color.dds',
     ('첨단 은폐장', 'Advanced Cloaking Field'),
     ('밴시(그늘날개·밤의 늑대)의 은폐가 더 이상 에너지를 소모하지 않습니다.' + NOTE[0], 'Banshee (Dusk Wing, Night Wolf) cloaking no longer drains energy.' + NOTE[1]),
     '<EffectArray Reference="Behavior,BansheeCloak,Modification.VitalRegenArray[Energy]" Value="1.4765" />'
     '<EffectArray Reference="Behavior,BansheeCloakCrossSpectrumDampeners,Modification.VitalRegenArray[Energy]" Value="1" />'
     '<AffectedUnitArray value="DuskWing" /><AffectedUnitArray value="RM23_NightWolf" />'),
]
SCRIPT_OLD = '    TechTreeUpgradeAllow(1, "CrossSpectrumDampeners", true);\n'
# Research slots stop at Research30 (Blizzard data never goes higher; command index is 5 bits, Codex 0.23.5).
# 0.23.2 put the Banshee research at Research31/32, so those buttons never worked: move them to 9/10.
RENUM = {31: 9, 32: 10}


def patch(files):
    strs, hk = {}, {}
    btn = abil = req = node = upg = ''
    cards = {'StarportTechLab': '', 'StarportTechReactor': ''}
    for bid, n, (il, ir), col, key, icon, (nk, ne), (tk, te), eff in ITEMS:
        btn += (f'<CButton id="{bid}"><Icon value="{icon}" /><Name value="Button/Name/{bid}" /><Tooltip value="Button/Tooltip/{bid}" />'
                f'<Hotkey value="Button/Hotkey/{bid}" /><TooltipFlags index="ShowLevel" value="0" /></CButton>')
        abil += (f'<InfoArray index="Research{n}" Time="60" Upgrade="{bid}">{COST}<Button DefaultButtonFace="{bid}" State="Available" '
                 f'Requirements="{bid}Learn" /></InfoArray>')
        for u, i in (('StarportTechLab', il), ('StarportTechReactor', ir)):
            cards[u] += (f'<LayoutButtons index="{i}" Face="{bid}" Type="AbilCmd" AbilCmd="StarportTechLabResearch,Research{n}" '
                         f'Row="0" Column="{col}" />')
        req += f'<CRequirement id="{bid}Learn"><NodeArray index="Show" Link="{bid}Show" /><NodeArray index="Use" Link="{bid}Show" /></CRequirement>'
        node += (f'<CRequirementCountUpgrade id="{bid}Queued"><Count Link="{bid}" State="QueuedOrBetter" /></CRequirementCountUpgrade>'
                 f'<CRequirementNot id="{bid}NotQueued"><OperandArray index="0" value="{bid}Queued" /></CRequirementNot>'
                 f'<CRequirementAnd id="{bid}Show"><OperandArray value="{bid}NotQueued" /><OperandArray value="RMA_BansheeGate" /></CRequirementAnd>')
        upg += (f'<CUpgrade id="{bid}"><Icon value="{icon}" /><Name value="Upgrade/Name/{bid}" /><Race value="Terr" />'
                f'<Alert value="ResearchComplete" /><MaxLevel value="1" /><Flags index="UpgradeCheat" value="0" />'
                f'<EditorCategories value="Race:Terran,UpgradeType:Talents" />{eff}</CUpgrade>')
        strs[f'Button/Name/{bid}'] = f'{nk} 연구 /// Research {ne}'
        strs[f'Button/Tooltip/{bid}'] = f'{tk} /// {te}'
        strs[f'Upgrade/Name/{bid}'] = f'{nk} /// {ne}'
        hk[bid] = key
    changed = set()
    for m in MAPS:
        P = lambda f: f'{m}.SC2Map/{GD}{f}'
        t = files[P('unitdata.xml')].decode('utf-8')
        for u, x in cards.items():
            b = first(t, 'CUnit', u)
            c0 = re.search(r'<CardLayouts index="0">(.*?)</CardLayouts>', b.group(0), re.S)
            assert c0 and 'Row="0" Column="1"' not in c0.group(1) and 'Row="0" Column="2"' not in c0.group(1), (m, u)
            p = b.start() + c0.end(1); t = t[:p] + x + t[p:]
        for o, r in RENUM.items():
            assert t.count(f'StarportTechLabResearch,Research{o}"') == 2 and f'StarportTechLabResearch,Research{r}"' not in t, (m, o)
            t = t.replace(f'StarportTechLabResearch,Research{o}"', f'StarportTechLabResearch,Research{r}"')
        files[P('unitdata.xml')] = t.encode('utf-8')
        t = files[P('abildata.xml')].decode('utf-8')
        b = first(t, 'CAbilResearch', 'StarportTechLabResearch')
        x = b.group(0)
        for o, r in RENUM.items():
            assert x.count(f'index="Research{o}"') == 1 and f'index="Research{r}"' not in x, (m, o)
            x = x.replace(f'index="Research{o}"', f'index="Research{r}"')
        t = t[:b.start()] + x + t[b.end():]
        b = first(t, 'CAbilResearch', 'StarportTechLabResearch')
        assert all(f'index="Research{n}"' not in b.group(0) for _, n, *_ in ITEMS), m
        p = b.end() - len('</CAbilResearch>'); files[P('abildata.xml')] = (t[:p] + abil + t[p:]).encode('utf-8')
        for f, x in {'buttondata.xml': btn, 'requirementdata.xml': req, 'requirementnodedata.xml': node, 'upgradedata.xml': upg}.items():
            t = files[P(f)].decode('utf-8')
            assert not re.search(r'<C\w+ id="RM23_Ban(Speed|Cloak)', t), (m, f)
            assert f != 'requirementnodedata.xml' or 'id="RMA_BansheeGate"' in t, m
            files[P(f)] = end_insert(t, x).encode('utf-8')
        for f in ('unitdata.xml', 'abildata.xml', 'buttondata.xml', 'requirementdata.xml', 'requirementnodedata.xml', 'upgradedata.xml'):
            E.fromstring(files[P(f)]); changed.add(P(f))
        k = f'{m}.SC2Map/mapscript.galaxy'; t = files[k].decode('utf-8-sig'); nl = '\r\n' if '\r\n' in t else '\n'; t = t.replace('\r\n', '\n')
        assert t.count(SCRIPT_OLD) == 1, m
        for o, r in RENUM.items():
            a = f'AbilityCommand("StarportTechLabResearch", {o - 1})'; assert t.count(a) == 1, (m, o)
            t = t.replace(a, f'AbilityCommand("StarportTechLabResearch", {r - 1})')
        t = t.replace(SCRIPT_OLD, SCRIPT_OLD + ''.join(
            f'    TechTreeUpgradeAllow(1, "{bid}", true);\n    TechTreeAbilityAllow(1, AbilityCommand("StarportTechLabResearch", {n - 1}), true);\n'
            for bid, n, *_ in ITEMS))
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
    ap = argparse.ArgumentParser(); ap.add_argument('src', type=Path); ap.add_argument('dst', type=Path)
    a = ap.parse_args()
    if a.dst.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(a.src) as zi:
        files = {i.filename: zi.read(i) for i in zi.infolist()}; order = [i.filename for i in zi.infolist()]; dates = {i.filename: i.date_time for i in zi.infolist()}
    assert OLD in files['metadata.txt']; files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
    changed = patch(files)
    with zipfile.ZipFile(a.dst, 'x', zipfile.ZIP_DEFLATED) as zo:
        for name in order:
            z = zipfile.ZipInfo(name, dates[name]); z.external_attr = 0o644 << 16; z.compress_type = zipfile.ZIP_DEFLATED
            zo.writestr(z, files[name])
    print(a.dst, len(changed), 'changed')


if __name__ == '__main__':
    main()
