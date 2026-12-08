#!/usr/bin/env python3
"""0.24.6 -> 0.24.7: 전투순양함 협동전 연구 + 우주공항 협동전 연구 페이지 (사용자 2026-12-07 "전순 ccop연구", 2026-12-08 "만들고 있어").

우주공항 연구가 있는 15개 맵. 우주공항 기술실·기술 반응로 첫 화면 15칸이 다 차서(취소 칸 포함), 4장 '협동전 연구는 2페이지' 규칙대로
협동전 연구를 하위 메뉴 '협동전 연구'(RMC3, (2,3), G, 열어 둠)로 옮긴다: 화끈한 미사일(Research23)·파쇄탄(24)·방아쇠 해제(26)·
미등록 은폐 체계(28)와 새 전투순양함 연구 둘. 밴시 협동전 연구(11·12)는 원작 버튼을 가리는 자리(index 덮어쓰기)라 첫 화면에 그대로 둔다.
새 연구 (모드에서 재설계한 미션 내 연구, 100/100·60초 시험값, 한 번만, 전투순양함 해금(RMA_BCGate) 뒤에만 보임):
  - 전술 차원 도약 (RM24_BCJump, Research15, J): 잭슨의 복수단에 협동전 멩스크 전투순양함과 같은 전술 차원 도약 능력(지도 어디로든,
    충전 2회·60초, 같은 효과 연결)을 연다 — 한과 호너 협동전 FleetwideJump처럼 연구로 얻음. 버튼 요구조건으로 연구 전에는 숨김.
  - 갑판 조준기 (RM24_BCSights, Research16, T): 멩스크 협동전 전투순양함 갑판 조준기 아이콘, 효과는 단순화 — 레이너 전투순양함
    (잭슨의 복수단·아우구스트그라드의 자랑) 무기 사거리 +1.
파쇄탄 단축키 S가 방아쇠 해제 S와 겹쳐 H로. Game not run.

Usage: python3 tools/build_v0_24_7.py <0.24.6 zip> <new output zip>
"""
import argparse, re, sys, zipfile
import xml.etree.ElementTree as E
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_v035 as V35
from build_v0111 import GD, KO
from build_v062 import set_lines, LOCS
from build_v092 import first, end_insert

OLD, NEW = b'version=0.24.6', b'version=0.24.7'
MAPS = ['TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02', 'THorner03', 'THorner04',
        'TTychus03', 'TTychus02', 'THanson02', 'THanson03A', 'THanson03B', 'TTychus04', 'TTychus05']
COST = '<Resource index="Minerals" value="100" /><Resource index="Vespene" value="100" />'
NOTE = (' (모드에서 재설계한 협동전 연구, 시험값)', ' (Mod-redesigned co-op research; trial value.)')
MOVE = [23, 24, 26, 28]           # co-op research moved into the submenu (non-indexed main-page buttons)
SUB = {23: (0, 0), 24: (0, 1), 26: (0, 2), 28: (0, 3), 15: (1, 0), 16: (1, 1)}
WEAPONS = ['DRBattlecruiserG', 'DRCannonsG', 'DRBattlecruiserA', 'DRCannonsA', 'DRBattlecruiserFakeG', 'DRBattlecruiserFakeA',
           'SwitchLaserBatteryMengsk']
SIGHTS_EFF = ''.join(f'<EffectArray Reference="Weapon,{w},Range" Value="1" /><EffectArray Reference="Weapon,{w},MinScanRange" Value="1" />'
                     for w in WEAPONS) + '<AffectedUnitArray value="DukesRevenge" /><AffectedUnitArray value="BattlecruiserMengsk" />'
ITEMS = [
    ('RM24_BCJump', 15, 'J', 'Assets\\Textures\\btn-ability-hornerhan-fleethyperjump.dds',
     ('전술 차원 도약', 'Tactical Jump'),
     ('잭슨의 복수단이 전술 차원 도약을 쓸 수 있습니다. 지도의 아무 곳으로나 순간이동합니다. 충전 2회, 재충전 60초.' + NOTE[0],
      "Jackson's Revenge can use Tactical Jump to teleport anywhere on the map. 2 charges, 60 second recharge." + NOTE[1]),
     '<AffectedUnitArray value="DukesRevenge" />'),
    ('RM24_BCSights', 16, 'T', 'Assets\\Textures\\btn-ability-mengsk-battlecruiser-decksights.dds',
     ('갑판 조준기', 'Deck Sights'),
     ('전투순양함(잭슨의 복수단·아우구스트그라드의 자랑)의 무기 사거리가 1 증가합니다.' + NOTE[0],
      "Increases the weapon range of Battlecruisers (Jackson's Revenge, Pride of Augustgrad) by 1." + NOTE[1]),
     SIGHTS_EFF),
]
JUMP_ABIL = 'RM24_BCJumpAbil'
MENU = 'RMC_StarportCoopMenu'
SCRIPT_OLD = '    TechTreeUpgradeAllow(1, "CrossSpectrumDampeners", true);\n'


def jump_abil(t):
    """Copy the Mengsk jump ability with its own charge link and a research requirement."""
    b = first(t, 'CAbilEffectTarget', 'BattlecruiserMengskHyperjumpTwoCharges').group(0)
    x = b.replace('id="BattlecruiserMengskHyperjumpTwoCharges"', f'id="{JUMP_ABIL}"', 1)
    x = x.replace('<AbilSetId value="FleetwideJump" />', '')
    assert x.count('"Abil/HyperjumpNoVision"') == 2
    x = x.replace('"Abil/HyperjumpNoVision"', f'"Abil/{JUMP_ABIL}"')
    old = '<CmdButtonArray index="Execute" DefaultButtonFace="BattlecruiserMengskHyperjump">'
    assert x.count(old) == 1
    return x.replace(old, '<CmdButtonArray index="Execute" DefaultButtonFace="BattlecruiserMengskHyperjump" Requirements="RM24_BCJumpHave">')


def patch(files):
    strs, hk = {}, {'RMC_VikingShred': 'H', MENU: 'G'}
    btn = abil = req = node = upg = ''
    for bid, n, key, icon, (nk, ne), (tk, te), eff in ITEMS:
        btn += (f'<CButton id="{bid}"><Icon value="{icon}" /><Name value="Button/Name/{bid}" /><Tooltip value="Button/Tooltip/{bid}" />'
                f'<Hotkey value="Button/Hotkey/{bid}" /><TooltipFlags index="ShowLevel" value="0" /></CButton>')
        abil += (f'<InfoArray index="Research{n}" Time="60" Upgrade="{bid}">{COST}<Button DefaultButtonFace="{bid}" State="Available" '
                 f'Requirements="{bid}Learn" /></InfoArray>')
        req += f'<CRequirement id="{bid}Learn"><NodeArray index="Show" Link="{bid}Show" /><NodeArray index="Use" Link="{bid}Show" /></CRequirement>'
        node += (f'<CRequirementCountUpgrade id="{bid}Queued"><Count Link="{bid}" State="QueuedOrBetter" /></CRequirementCountUpgrade>'
                 f'<CRequirementNot id="{bid}NotQueued"><OperandArray index="0" value="{bid}Queued" /></CRequirementNot>'
                 f'<CRequirementAnd id="{bid}Show"><OperandArray value="{bid}NotQueued" /><OperandArray value="RMA_BCGate" /></CRequirementAnd>')
        upg += (f'<CUpgrade id="{bid}"><Icon value="{icon}" /><Name value="Upgrade/Name/{bid}" /><Race value="Terr" />'
                f'<Alert value="ResearchComplete" /><MaxLevel value="1" /><Flags index="UpgradeCheat" value="0" />'
                f'<EditorCategories value="Race:Terran,UpgradeType:Talents" />{eff}</CUpgrade>')
        strs[f'Button/Name/{bid}'] = f'{nk} 연구 /// Research {ne}'
        strs[f'Button/Tooltip/{bid}'] = f'{tk} /// {te}'
        strs[f'Upgrade/Name/{bid}'] = f'{nk} /// {ne}'
        hk[bid] = key
    req += '<CRequirement id="RM24_BCJumpHave"><NodeArray index="Show" Link="RM24_BCJumpDone" /><NodeArray index="Use" Link="RM24_BCJumpDone" /></CRequirement>'
    node += '<CRequirementCountUpgrade id="RM24_BCJumpDone"><Count Link="RM24_BCJump" State="CompleteOnly" /></CRequirementCountUpgrade>'
    btn += (f'<CButton id="{MENU}"><Icon value="Assets\\Textures\\btn-upgrade-terran-shipweaponslevel3.dds" /><Name value="Button/Name/{MENU}" />'
            f'<Tooltip value="Button/Tooltip/{MENU}" /><Hotkey value="Button/Hotkey/{MENU}" /></CButton>')
    strs[f'Button/Name/{MENU}'] = '협동전 연구 /// Co-op Research'
    strs[f'Button/Tooltip/{MENU}'] = ('우주공항 협동전 연구(바이킹·아스테리아 망령·전투순양함)를 엽니다. /// '
                                      'Opens Starport co-op research (Viking, Asteria Wraith, Battlecruiser).')
    changed = set()
    for m in MAPS:
        P = lambda f: f'{m}.SC2Map/{GD}{f}'
        t = files[P('unitdata.xml')].decode('utf-8')
        assert not re.search(r'<CUnit id="DukesRevenge"', t), m
        for u in ('StarportTechLab', 'StarportTechReactor'):
            b = first(t, 'CUnit', u)
            x = b.group(0)
            c0 = re.search(r'<CardLayouts index="0">(.*?)</CardLayouts>', x, re.S)
            body = c0.group(1)
            for n in MOVE:
                body = re.sub(r'\s*<LayoutButtons Face="[^"]*" Type="AbilCmd" AbilCmd="StarportTechLabResearch,Research%d" Row="\d" Column="\d" />' % n,
                              '', body)
            assert 'Research23"' not in body and 'Research24"' not in body and 'Research26"' not in body and 'Research28"' not in body, (m, u)
            assert 'Row="2" Column="3"' not in body, (m, u)
            body += (f'<LayoutButtons Face="{MENU}" Type="Submenu" SubmenuCardId="RMC3" Row="2" Column="3">'
                     f'<SubmenuIsSticky value="1" /></LayoutButtons>')
            faces = {23: 'RMC_VikingWild', 24: 'RMC_VikingShred', 26: 'ResearchHHWraithFury', 28: 'ResearchHHWraithPermaCloak',
                     15: 'RM24_BCJump', 16: 'RM24_BCSights'}
            sub = ''.join(f'<LayoutButtons Face="{faces[n]}" Type="AbilCmd" AbilCmd="StarportTechLabResearch,Research{n}" Row="{r}" Column="{c}" />'
                          for n, (r, c) in SUB.items() if n >= 15 or f'Research{n}"' in c0.group(1))
            sub = f'<CardLayouts CardId="RMC3">{sub}<LayoutButtons Face="Cancel" Type="CancelSubmenu" Row="2" Column="4" /></CardLayouts>'
            assert 'CardId="RMC3"' not in x
            x = x[:c0.start(1)] + body + '</CardLayouts>' + sub + x[c0.end():]
            t = t[:b.start()] + x + t[b.end():]
        t = end_insert(t, f'<CUnit id="DukesRevenge"><AbilArray Link="{JUMP_ABIL}" /><CardLayouts index="0">'
                          f'<LayoutButtons Face="BattlecruiserMengskHyperjump" Type="AbilCmd" AbilCmd="{JUMP_ABIL},Execute" Row="2" Column="3" />'
                          f'</CardLayouts></CUnit>')
        files[P('unitdata.xml')] = t.encode('utf-8')
        t = files[P('abildata.xml')].decode('utf-8')
        b = first(t, 'CAbilResearch', 'StarportTechLabResearch')
        assert all(f'index="Research{n}"' not in b.group(0) for _, n, *_ in ITEMS), m
        p = b.end() - len('</CAbilResearch>'); t = t[:p] + abil + t[p:]
        assert f'id="{JUMP_ABIL}"' not in t
        files[P('abildata.xml')] = end_insert(t, jump_abil(t)).encode('utf-8')
        t = files[P('actordata.xml')].decode('utf-8')
        assert not re.search(r'<CActor\w* id="DukesRevenge"', t), m
        files[P('actordata.xml')] = end_insert(t, (
            '<CActorUnit id="DukesRevenge">'
            '<On Terms="Behavior.HyperjumpMengskTeleportOut.On" Send="SetOpacity" />'
            '<On Terms="Behavior.HyperjumpMengskTeleportIn.Off" Send="SetOpacity 1.000000" />'
            '</CActorUnit>')).encode('utf-8')
        for f, x in {'buttondata.xml': btn, 'requirementdata.xml': req, 'requirementnodedata.xml': node, 'upgradedata.xml': upg}.items():
            t = files[P(f)].decode('utf-8')
            assert not re.search(r'<C\w+ id="(RM24_BC(Jump|Sights)|RMC_StarportCoopMenu)', t), (m, f)
            assert f != 'requirementnodedata.xml' or 'id="RMA_BCGate"' in t, m
            files[P(f)] = end_insert(t, x).encode('utf-8')
        for f in ('unitdata.xml', 'abildata.xml', 'actordata.xml', 'buttondata.xml', 'requirementdata.xml', 'requirementnodedata.xml',
                  'upgradedata.xml'):
            E.fromstring(files[P(f)]); changed.add(P(f))
        k = f'{m}.SC2Map/mapscript.galaxy'; t = files[k].decode('utf-8-sig'); nl = '\r\n' if '\r\n' in t else '\n'; t = t.replace('\r\n', '\n')
        assert t.count(SCRIPT_OLD) == 1, m
        t = t.replace(SCRIPT_OLD, SCRIPT_OLD + ''.join(
            f'    TechTreeUpgradeAllow(1, "{bid}", true);\n    TechTreeAbilityAllow(1, AbilityCommand("StarportTechLabResearch", {n - 1}), true);\n'
            for bid, n, *_ in ITEMS) + f'    TechTreeAbilityAllow(1, AbilityCommand("{JUMP_ABIL}", 0), true);\n')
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
