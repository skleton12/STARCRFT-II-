#!/usr/bin/env python3
"""0.23.1 -> 0.23.2: 레이너 밴시 = 용병 밴시(WoM 나이트 울프 외형)·밴시 연구 (사용자 2026-12-06 "밴시 업그레이드랑 벤시 용병도
확인해야됨 벤시 용병은 멩스크 모드 참고해서 가져올것").

우주공항 연구가 있는 15개 맵(바이킹 연구 맵 14 + 공허의 나락):
  - 레이너 밴시 -> 자날 용병 밴시 DuskWing(무료 은폐, 자날 무기고 밴시·함선 업그레이드가 원래 닿음). 외형은 Wings of Mengsk
    (WoM-1.3_Armory, WoMRoyalGuards.SC2Mod)의 'Night Wolf' 모델(Banshee_Mengsk_RoyalGuard.m3)과 모드 전용 텍스처만 빌린다
    (3장 용병 모델 규칙: 협동전 멩스크에 밴시가 없음). 이름 나이트 울프(WoM 이름, 공식 번역 없음). 처음부터 정예(0.4.68):
    생명력 350·장갑 2 (WoM 값, 시험값). 우주공항 밴시 칸(StarportTrain Train2)·버튼은 플레이어 1만, 넘어오거나 생산된 밴시도 바꿈.
  - 우주공항 기술실·기술 반응로: 무기고에서 안 산 밴시 기술 — 충격파 미사일 포대(ClusterWarheads, (0,0) 원작 의료선 에너지 연구 자리,
    카드 배열 덮어씀 — 기술실 2번·기술 반응로 1번)·스펙트럼 대역 흡수기(CrossSpectrumDampeners, (1,4)). Research31/32, 100/100·60초 시험값, 원작
    업그레이드라 샀거나 진행 중이면 숨음. 밴시 해금(StarportTrain 1 또는 밴시·나이트 울프 보유, 1초마다) 뒤에만 보임.
Game not run.

Usage: python3 tools/build_v0_23_2.py <0.23.1 zip> <WoM-1.3_Armory.zip> <new output zip>
"""
import argparse, re, sys, zipfile
import xml.etree.ElementTree as E
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_v035 as V35
from build_v0111 import GD, KO
from build_v062 import set_lines, LOCS
from build_v092 import first, end_insert

OLD, NEW = b'version=0.23.1', b'version=0.23.2'
MAPS = ['TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02', 'THorner03', 'THorner04',
        'TTychus03', 'TTychus02', 'THanson02', 'THanson03A', 'THanson03B', 'TTychus04', 'TTychus05']
WOM = 'WoM-1.3_Armory/帝国之翼军械库版v1.5/WoMRoyalGuards.SC2Mod/Assets/'
# WoM path -> published path (case as the model references it)
ASSETS = {'Units/Terran/NightWolf/Banshee_Mengsk_RoyalGuard.m3': 'Assets/Units/Terran/NightWolf/Banshee_Mengsk_RoyalGuard.m3',
          'Textures/Banshee_Mengsk_ds_Diff.dds': 'Assets/Textures/Banshee_Mengsk_ds_Diff.dds',
          'Textures/banshee_Mengsk_ds_emis.dds': 'Assets/Textures/Banshee_Mengsk_ds_Emis.dds',
          'Textures/banshee_Mengsk_ds_spec.dds': 'Assets/Textures/Banshee_Mengsk_ds_Spec.dds',
          'Textures/btn-unit-terran-banshee-mengsk.dds': 'Assets/Textures/btn-unit-terran-banshee-mengsk.dds'}
ICON = 'Assets\\Textures\\btn-unit-terran-banshee-mengsk.dds'
NW = ('나이트 울프', 'Night Wolf')
COST = '<Resource index="Minerals" value="100" /><Resource index="Vespene" value="100" />'
NOTE = (' (무기고에서 사지 않았을 때 미션 안에서 연구, 시험값)', ' (In-mission research when not bought at the Armory; trial value.)')
# (button, upgrade, research, layout attrs, hotkey, icon, name, tooltip)
ITEMS = [
    ('RMA_BanShock', 'ClusterWarheads', 31, ('@IDX@', 0, 0), 'B', 'Assets\\Textures\\btn-techupgrade-terran-clusterwarheads.dds',
     ('충격파 미사일 포대', 'Shockwave Missile Battery'),
     ('나이트 울프의 공격이 대상 주위의 지상 유닛에게도 범위 피해를 줍니다.' + NOTE[0], 'Night Wolf attacks deal splash damage to nearby ground units.' + NOTE[1])),
    ('RMA_BanCross', 'CrossSpectrumDampeners', 32, ('', 1, 4), 'X', 'Assets\\Textures\\btn-techupgrade-terran-crossspectrumdampeners.dds',
     ('스펙트럼 대역 흡수기', 'Cross-Spectrum Dampeners'),
     ('나이트 울프의 은폐 에너지 소모가 줄어듭니다.' + NOTE[0], 'Night Wolf cloaking drains less energy.' + NOTE[1])),
]
DATA = {
    'modeldata.xml': '<CModel id="DuskWing"><Model value="Assets\\Units\\Terran\\NightWolf\\Banshee_Mengsk_RoyalGuard.m3" /></CModel>',
    'actordata.xml': f'<CActorUnit id="DuskWingBanshee"><UnitIcon value="{ICON}" /><HeroIcon value="{ICON}" /></CActorUnit>',
    'unitdata.xml': '<CUnit id="DuskWing"><LifeStart value="350" /><LifeMax value="350" /><LifeArmor value="2" /></CUnit>',
    'upgradedata.xml': '<CUpgrade id="RMA_BansheeUnlocked"><Race value="Terr" /><Flags index="UpgradeCheat" value="0" /></CUpgrade>',
}
SCRIPT = ('// 0.23.2: Raynor\'s Banshees are the mercenary Night Wolf (DuskWing data, Wings of Mengsk model); research gate every second.\n'
          'trigger gt_rm23Banshee;\n\n'
          'bool gt_rm23Banshee_Func (bool testConds, bool runActions) {\n'
          '    if (!runActions) { return true; }\n'
          '    if (TechTreeUpgradeCount(1, "RMA_BansheeUnlocked", c_techCountQueuedOrBetter) == 0 && (TechTreeAbilityIsAllowed(1, AbilityCommand("StarportTrain", 1))\n'
          '        || gf_rm21Has("Banshee") || gf_rm21Has("DuskWing"))) {\n'
          '        TechTreeUpgradeAddLevel(1, "RMA_BansheeUnlocked", 1);\n    }\n'
          '    return true;\n}\n\n'
          'void gf_rm23BansheeInit () {\n'
          '    if (gt_rm23Banshee != null) { return; }\n'
          '    CatalogFieldValueSet(c_gameCatalogAbil,"StarportTrain","InfoArray[Train2].Unit[0]",1,"DuskWing");\n'
          f'    CatalogFieldValueSet(c_gameCatalogButton,"Banshee","Icon",1,"{ICON.replace(chr(92), chr(92) * 2)}");\n'
          '    CatalogFieldValueSet(c_gameCatalogButton,"Banshee","Name",1,"Button/Name/RM23_NightWolf");\n'
          '    CatalogFieldValueSet(c_gameCatalogButton,"Banshee","Tooltip",1,"Button/Tooltip/RM23_NightWolf");\n'
          '    TechTreeUnitAllow(1, "DuskWing", true);\n'
          '    TechTreeUpgradeAllow(1, "RMA_BansheeUnlocked", true);\n'
          '    TechTreeUpgradeAllow(1, "ClusterWarheads", true);\n'
          '    TechTreeUpgradeAllow(1, "CrossSpectrumDampeners", true);\n'
          + ''.join(f'    TechTreeAbilityAllow(1, AbilityCommand("StarportTechLabResearch", {n - 1}), true);\n' for n in (31, 32)) +
          '    gt_rm23Banshee = TriggerCreate("gt_rm23Banshee_Func");\n'
          '    TriggerAddEventTimePeriodic(gt_rm23Banshee, 1.0, c_timeGame);\n}\n\n')
REPL = re.compile(r'( *)else if \(t=="VikingAssault"\) \{ libNtve_gf_ReplaceUnit\(u,"HelsAngelAssault",libNtve_ge_ReplaceUnitOptions_OldUnitsRelative\); \}\n')
TYPE = re.compile(r'\(UnitGetType\(([^()]*(?:\([^()]*\))?)\) == "Banshee"\)')


def patch(files, wom):
    strs = {'Unit/Name/DuskWing': f'{NW[0]} /// {NW[1]}', 'Button/Name/RM23_NightWolf': f'{NW[0]} /// {NW[1]}',
            'Button/Tooltip/RM23_NightWolf': ('밴시 용병입니다. 처음부터 은폐할 수 있고 지상 유닛을 공격합니다. /// '
                                              'Mercenary Banshee. Can cloak from the start and attacks ground units.')}
    hk = {}
    btn = abil = req = node = card = ''
    for bid, upg, n, lay, key, icon, (nk, ne), (tk, te) in ITEMS:
        btn += (f'<CButton id="{bid}"><Icon value="{icon}" /><Name value="Button/Name/{bid}" /><Tooltip value="Button/Tooltip/{bid}" />'
                f'<Hotkey value="Button/Hotkey/{bid}" /><TooltipFlags index="ShowLevel" value="0" /></CButton>')
        abil += (f'<InfoArray index="Research{n}" Time="60" Upgrade="{upg}">{COST}<Button DefaultButtonFace="{bid}" State="Available" '
                 f'Requirements="{bid}Learn" /></InfoArray>')
        card += f'<LayoutButtons {lay[0]}Face="{bid}" Type="AbilCmd" AbilCmd="StarportTechLabResearch,Research{n}" Row="{lay[1]}" Column="{lay[2]}" />'
        req += f'<CRequirement id="{bid}Learn"><NodeArray index="Show" Link="{bid}Show" /><NodeArray index="Use" Link="{bid}Show" /></CRequirement>'
        node += (f'<CRequirementCountUpgrade id="{bid}Queued"><Count Link="{upg}" State="QueuedOrBetter" /></CRequirementCountUpgrade>'
                 f'<CRequirementNot id="{bid}NotQueued"><OperandArray index="0" value="{bid}Queued" /></CRequirementNot>'
                 f'<CRequirementAnd id="{bid}Show"><OperandArray value="{bid}NotQueued" /><OperandArray value="RMA_BansheeGate" /></CRequirementAnd>')
        strs[f'Button/Name/{bid}'] = f'{nk} 연구 /// Research {ne}'
        strs[f'Button/Tooltip/{bid}'] = f'{tk} /// {te}'
        hk[bid] = key
    node += '<CRequirementCountUpgrade id="RMA_BansheeGate"><Count Link="RMA_BansheeUnlocked" State="CompleteOnly" /></CRequirementCountUpgrade>'
    assets = {pub: wom.read(WOM + src) for src, pub in ASSETS.items()}
    changed = set()
    for m in MAPS:
        P = lambda f: f'{m}.SC2Map/{GD}{f}'
        for pub, data in assets.items():
            k = f'{m}.SC2Map/{pub}'; assert k not in files, k; files[k] = data; changed.add(k)
        t = files[P('unitdata.xml')].decode('utf-8')
        assert not re.search(r'<CUnit id="DuskWing"', t), m
        for u in ('StarportTechLab', 'StarportTechReactor'):
            b = first(t, 'CUnit', u)
            c0 = re.search(r'<CardLayouts index="0">(.*?)</CardLayouts>', b.group(0), re.S)
            assert c0 and 'Row="1" Column="4"' not in c0.group(1) and 'index="2"' not in c0.group(1), (m, u)
            # Codex 0.23.2: the original Medivac energy button (0,0) is array index 2 on both add-ons (check_release card merge).
            p = b.start() + c0.end(1); t = t[:p] + card.replace('@IDX@', 'index="2" ') + t[p:]
        files[P('unitdata.xml')] = t.encode('utf-8')
        t = files[P('abildata.xml')].decode('utf-8')
        b = first(t, 'CAbilResearch', 'StarportTechLabResearch')
        assert all(f'index="Research{n}"' not in b.group(0) for n in (31, 32)), m
        p = b.end() - len('</CAbilResearch>'); files[P('abildata.xml')] = (t[:p] + abil + t[p:]).encode('utf-8')
        add = dict(DATA)
        add['buttondata.xml'] = btn; add['requirementdata.xml'] = req; add['requirementnodedata.xml'] = node
        for f, x in add.items():
            if f == 'unitdata.xml':
                t = files[P(f)].decode('utf-8')
            else:
                t = files[P(f)].decode('utf-8')
                assert not re.search(r'<C\w+ id="(DuskWing|DuskWingBanshee|RMA_BansheeUnlocked|RMA_BanShock|RMA_BanCross)"', t), (m, f)
            files[P(f)] = end_insert(t, x).encode('utf-8')
        for f in set(add) | {'abildata.xml'}:
            E.fromstring(files[P(f)]); changed.add(P(f))
        k = f'{m}.SC2Map/mapscript.galaxy'; t = files[k].decode('utf-8-sig'); nl = '\r\n' if '\r\n' in t else '\n'; t = t.replace('\r\n', '\n')
        # Codex 0.23.2: Supernova's stage-1 Banshees must stay Banshees (the stage-1 defeat check counts them); convert from stage 2.
        inc = 'include "TriggerLibs/CampaignLib"\n'; assert t.count(inc) == 1
        t = t.replace(inc, inc + 'bool gv_rm23BanOK = %s;  // 0.23.2\n' % ('false' if m == 'TTychus04' else 'true'))
        if m == 'TTychus04':
            a = 'void gf_m22_Start () {\n    if (gv_m22_started) { return; }\n'; assert t.count(a) == 1
            t = t.replace(a, a + '    gv_rm23BanOK = true;  // 0.23.2\n')
        t, n = REPL.subn(lambda x: x.group(0) + f'{x.group(1)}else if (t=="Banshee" && gv_rm23BanOK) {{ libNtve_gf_ReplaceUnit(u,"DuskWing",libNtve_ge_ReplaceUnitOptions_OldUnitsRelative); }}\n', t)
        assert n >= 1, (m, n)
        t, n2 = TYPE.subn(lambda x: f'(UnitGetType({x.group(1)}) == "Banshee" || UnitGetType({x.group(1)}) == "DuskWing")', t)
        a = 'void InitMap () {\n'; assert t.count(a) == 1; t = t.replace(a, SCRIPT + a)
        a = '    gf_rm22MedivacInit();\n'; assert t.count(a) == 1, m; t = t.replace(a, a + '    gf_rm23BansheeInit();\n')
        print(m, 'replace', n, 'type checks', n2)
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
    ap = argparse.ArgumentParser(); ap.add_argument('src', type=Path); ap.add_argument('wom', type=Path); ap.add_argument('dst', type=Path)
    a = ap.parse_args()
    if a.dst.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(a.src) as zi:
        files = {i.filename: zi.read(i) for i in zi.infolist()}; order = [i.filename for i in zi.infolist()]; dates = {i.filename: i.date_time for i in zi.infolist()}
    assert OLD in files['metadata.txt']; files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
    with zipfile.ZipFile(a.wom) as w:
        changed = patch(files, w)
    with zipfile.ZipFile(a.dst, 'x', zipfile.ZIP_DEFLATED) as zo:
        for name in order + sorted(set(files) - set(order)):
            z = zipfile.ZipInfo(name, dates.get(name, (2026, 12, 6, 0, 0, 0))); z.external_attr = 0o644 << 16; z.compress_type = zipfile.ZIP_DEFLATED
            zo.writestr(z, files[name])
    print(a.dst, len(changed), 'changed')


if __name__ == '__main__':
    main()
