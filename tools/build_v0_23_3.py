#!/usr/bin/env python3
"""0.23.2 -> 0.23.3: 밴시 정정 (사용자 2026-12-06 "용병고용소는 멩스크유닛만임 우리가뽑는 벤시가 용병벤시여야하고").

우주공항 연구가 있는 15개 맵:
  - 우주공항 밴시 = 자날 용병 밴시 그늘날개(DuskWing)의 원래 외형·능력치(생명력 175·장갑 0). 0.23.2의 WoM 모델·아이콘·
    생명력 350/장갑 2 덮어쓰기를 지우고, 우주공항 버튼은 그늘날개 이름·원작 용병 밴시 아이콘으로.
  - 용병 고용소 새 칸 Train9 (2,1): 밤의 늑대(RM23_NightWolf, Wings of Mengsk Night Wolf 모델 — 3장 용병 모델 규칙, 협동전
    멩스크에 밴시 없음) 2기. 그늘날개 데이터를 복사한 모드 유닛, 처음부터 정예 생명력 350·장갑 2(WoM 값, 시험값).
    충전 2·재사용 420초·공중 투하(원작 그늘날개 칸과 같음), 고용 가격 = 유닛 175/100 × 2. 밴시 해금 뒤에만 고용.
    무기(DuskWingBanshee)를 그늘날개와 같이 써서 함선 무기·울트라 축전기가 닿고, 함선 장갑·바나듐판·재생성 생체강철·
    세포 반응로 줄을 같은 값으로 붙임.
  - 밴시 연구(충격파 미사일 포대·스펙트럼 대역 흡수기) 설명을 '밴시(그늘날개·밤의 늑대)'로.
Game not run.

Usage: python3 tools/build_v0_23_3.py <0.23.2 zip> <new output zip>
"""
import argparse, re, sys, zipfile
import xml.etree.ElementTree as E
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_v035 as V35
from build_v0111 import GD, KO
from build_v062 import set_lines, LOCS
from build_v092 import first, end_insert

HERE = Path(__file__).resolve().parent
LIB = HERE.parent / 'source/liberty.sc2campaign/base.sc2data/gamedata'
OLD, NEW = b'version=0.23.2', b'version=0.23.3'
MAPS = ['TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02', 'THorner03', 'THorner04',
        'TTychus03', 'TTychus02', 'THanson02', 'THanson03A', 'THanson03B', 'TTychus04', 'TTychus05']
NWICON = 'Assets\\Textures\\btn-unit-terran-banshee-mengsk.dds'
DWICON = 'Assets\\Textures\\BTN-Unit-Terran-BansheeMercenary.dds'
NW = 'RM23_NightWolf'

OLD_DATA = {
    'modeldata.xml': '<CModel id="DuskWing"><Model value="Assets\\Units\\Terran\\NightWolf\\Banshee_Mengsk_RoyalGuard.m3" /></CModel>',
    'actordata.xml': f'<CActorUnit id="DuskWingBanshee"><UnitIcon value="{NWICON}" /><HeroIcon value="{NWICON}" /></CActorUnit>',
    'unitdata.xml': '<CUnit id="DuskWing"><LifeStart value="350" /><LifeMax value="350" /><LifeArmor value="2" /></CUnit>',
}


def lib_record(fname, tag, rid):
    t = (LIB / fname).read_text('utf-8')
    m = re.search(r'<%s id="%s"[^>]*>.*?</%s>' % (tag, rid, tag), t, re.S)
    assert m, rid
    return m.group(0)


def nw_unit():
    s = lib_record('unitdata.xml', 'CUnit', 'DuskWing')
    s = s.replace('<CUnit id="DuskWing">', f'<CUnit id="{NW}">', 1)
    for tag, v in (('LifeStart', '350'), ('LifeMax', '350')):
        s, n = re.subn(rf'<{tag} value="[^"]*"/>', f'<{tag} value="{v}"/>', s, count=1); assert n == 1
    assert '<LifeArmor value' not in s
    s = s.replace('<LifeMax value="350"/>', '<LifeMax value="350"/><LifeArmor value="2"/>')
    s = re.sub(r'\s*<SelectAlias value="Banshee"/>', '', s)
    return s


def nw_actor():
    s = lib_record('actordata.xml', 'CActorUnit', 'DuskWingBanshee')
    s = s.replace('<CActorUnit id="DuskWingBanshee" parent="GenericUnitStandard" unitName="DuskWing">',
                  f'<CActorUnit id="{NW}" parent="GenericUnitStandard" unitName="{NW}"><Model value="{NW}"/>', 1)
    assert s.count(DWICON) == 2
    return s.replace(DWICON, NWICON)


def upg_add():
    out = {}
    for n in (1, 2, 3):
        ica = f'Assets\\Textures\\btn-upgrade-terran-shipplatinglevel{n}.dds'
        a = (f'<EffectArray Reference="Unit,{NW},LifeArmorLevel" Value="1" /><EffectArray Reference="Unit,{NW},LifeArmor" Value="1" />'
             f'<EffectArray Operation="Set" Reference="Actor,{NW},LifeArmorIcon" Value="{ica}" />')
        vp = ''.join(f'<EffectArray Operation="Multiply" Reference="Unit,{NW},{f}" Value="1.05" />' for f in ('LifeMax', 'LifeStart'))
        out[f'TerranShipArmorsLevel{n}'] = a
        out[f'TerranShipArmorsVanadiumPlatingLevel{n}'] = a + vp
        out[f'RM8_VP_Ship{n}'] = vp  # Codex 0.23.3: Engineering Bay Vanadium (0.8.2) per-level bonus
    out['RegenerativeBioSteel'] = (f'<EffectArray Operation="Set" Reference="Unit,{NW},LifeRegenDelay" Value="3.000000" />'
                                   f'<EffectArray Operation="Set" Reference="Unit,{NW},LifeRegenRate" Value="0.601500" />')
    out['CellularReactors'] = (f'<EffectArray Reference="Unit,{NW},EnergyStart" Value="100" /><EffectArray Reference="Unit,{NW},EnergyMax" Value="100" />'
                               f'<AffectedUnitArray value="{NW}" />')
    return out


def upgrades(t):
    add = ''
    for uid, xml in upg_add().items():
        m = list(re.finditer(r'<CUpgrade id="%s"[^>]*>.*?</CUpgrade>' % uid, t, re.S))
        if m:
            assert NW not in m[0].group(0)
            p = m[0].end() - len('</CUpgrade>'); t = t[:p] + xml + t[p:]
        else:
            assert not uid.startswith('RM8_'), uid
            add += f'<CUpgrade id="{uid}">{xml}</CUpgrade>'
    return end_insert(t, add) if add else t


TRAIN9 = (f'<InfoArray index="Train9" Effect="MercAirDrop"><Charge><CountMax value="2" /><CountStart value="2" /><CountUse value="1" />'
          f'<Link value="{NW}" /><Location value="Global" /></Charge><Cooldown><Link value="{NW}" /><Location value="Global" />'
          f'<TimeStart value="420" /><TimeUse value="420" /></Cooldown>'
          f'<Button DefaultButtonFace="RM23_HireNightWolf" State="Restricted" Requirements="RM23_CanHireNW" />'
          f'<Unit value="{NW}" /><Unit value="{NW}" /></InfoArray>')
BUTTON = (f'<CButton id="RM23_HireNightWolf"><Icon value="{NWICON}" /><AlertIcon value="{NWICON}" /><Name value="Button/Name/RM23_HireNightWolf" />'
          f'<Tooltip value="Button/Tooltip/RM23_HireNightWolf" /><Hotkey value="Button/Hotkey/RM23_HireNightWolf" /></CButton>')
REQ = '<CRequirement id="RM23_CanHireNW"><NodeArray index="Show" Link="RMA_BansheeGate" /><NodeArray index="Use" Link="RMA_BansheeGate" /></CRequirement>'
CARD = '<LayoutButtons Face="RM23_HireNightWolf" Type="AbilCmd" AbilCmd="SummonMercenaries,Train9" Row="2" Column="1" />'
# Codex 0.23.3: WoM BansheeMengsk model record (attach keys for the shared Dusk Wing missile pattern, scale/radius).
MODEL = (f'<CModel id="{NW}" parent="Unit"><Model value="Assets\\Units\\Terran\\NightWolf\\Banshee_Mengsk_RoyalGuard.m3" />'
         '<AttachProps Id="Ref_Hit 01"><Keys index="Weapon" value="0" /></AttachProps><AttachProps Id="Ref_Hit 04"><Keys index="Weapon" value="1" /></AttachProps>'
         '<Occlusion value="Show" /><Radius value="0.850000" /><ScaleMax value="0.900000,0.900000,0.900000" /><ScaleMin value="0.900000,0.900000,0.900000" />'
         '<SelectionOffset value="0.000000,0.000000,-0.500000" /><SelectionRadius value="0.937500" /><ShadowRadius value="0.937500" />'
         '<Tipability value="0.650000" /><UnitGlossaryCamera value="Star2CameraLow07" /></CModel>')

STRS = {
    'Unit/Name/DuskWing': '그늘날개 /// Dusk Wing',
    'Button/Name/RM23_DuskWing': '그늘날개 /// Dusk Wing',
    'Button/Tooltip/RM23_DuskWing': '용병 밴시입니다. 처음부터 은폐할 수 있고 지상 유닛을 공격합니다. /// Mercenary Banshee. Can cloak from the start and attacks ground units.',
    f'Unit/Name/{NW}': '밤의 늑대 /// Night Wolf',
    'Button/Name/RM23_HireNightWolf': '밤의 늑대 /// Night Wolf',
    'Button/Tooltip/RM23_HireNightWolf': ('멩스크 정예 밴시 2기를 고용합니다. 처음부터 은폐할 수 있고 지상 유닛을 공격합니다. 생명력 350·장갑 2 (시험값). '
                                          '밴시 해금 뒤 고용할 수 있습니다. /// Hire 2 Mengsk elite Banshees. Can cloak from the start and attack ground units. '
                                          '350 life, 2 armor (trial values). Available once Banshees are unlocked.'),
}

ICON_OLD = '    CatalogFieldValueSet(c_gameCatalogButton,"Banshee","Icon",1,"Assets\\\\Textures\\\\btn-unit-terran-banshee-mengsk.dds");\n'
ICON_NEW = '    CatalogFieldValueSet(c_gameCatalogButton,"Banshee","Icon",1,"Assets\\\\Textures\\\\BTN-Unit-Terran-BansheeMercenary.dds");\n'
GATE = '        TechTreeUpgradeAddLevel(1, "RMA_BansheeUnlocked", 1);\n    }\n    return true;\n}\n'
GATE_NEW = ('        TechTreeUpgradeAddLevel(1, "RMA_BansheeUnlocked", 1);\n    }\n'
            '    // 0.23.3: Night Wolf (merc compound Train9) once Banshees are unlocked.\n'
            '    if (TechTreeUpgradeCount(1, "RMA_BansheeUnlocked", c_techCountCompleteOnly) > 0) { TechTreeAbilityAllow(1, AbilityCommand("SummonMercenaries", 8), true); }\n'
            '    return true;\n}\n')


def sub1(s, a, b):
    assert s.count(a) == 1, a[:120]
    return s.replace(a, b)


def patch(files):
    changed = set(); nocomp = []
    for m in MAPS:
        P = lambda f: f'{m}.SC2Map/{GD}{f}'
        for f, x in OLD_DATA.items():
            t = files[P(f)].decode('utf-8'); t = sub1(t, x, '')
            if f == 'unitdata.xml':
                assert f'<CUnit id="{NW}"' not in t
                t = end_insert(t, nw_unit())
                b = re.search(r'<CUnit id="MercCompound"[^>]*>.*?</CUnit>', t, re.S)
                c0 = re.search(r'<CardLayouts index="0">(.*?)</CardLayouts>', b.group(0), re.S) if b else None
                if c0:
                    assert 'Row="2" Column="1"' not in c0.group(1), m
                    p = b.start() + c0.end(1); t = t[:p] + CARD + t[p:]
                else:
                    t = end_insert(t, f'<CUnit id="MercCompound"><CardLayouts index="0">{CARD}</CardLayouts></CUnit>'); nocomp.append(m)
            elif f == 'actordata.xml':
                t = end_insert(t, nw_actor())
            elif f == 'modeldata.xml':
                t = end_insert(t, MODEL)
            files[P(f)] = t.encode('utf-8'); changed.add(P(f))
        t = files[P('abildata.xml')].decode('utf-8')
        b = first(t, 'CAbilTrain', 'SummonMercenaries')
        assert 'index="Train9"' not in b.group(0), m
        p = b.end() - len('</CAbilTrain>'); files[P('abildata.xml')] = (t[:p] + TRAIN9 + t[p:]).encode('utf-8'); changed.add(P('abildata.xml'))
        for f, x in (('buttondata.xml', BUTTON), ('requirementdata.xml', REQ)):
            t = files[P(f)].decode('utf-8'); assert 'RM23_HireNightWolf' not in t and 'RM23_CanHireNW' not in t
            files[P(f)] = end_insert(t, x).encode('utf-8'); changed.add(P(f))
        files[P('upgradedata.xml')] = upgrades(files[P('upgradedata.xml')].decode('utf-8')).encode('utf-8'); changed.add(P('upgradedata.xml'))
        for f in ('unitdata.xml', 'actordata.xml', 'modeldata.xml', 'abildata.xml', 'buttondata.xml', 'requirementdata.xml', 'upgradedata.xml'):
            E.fromstring(files[P(f)])
        k = f'{m}.SC2Map/mapscript.galaxy'; t = files[k].decode('utf-8-sig'); nl = '\r\n' if '\r\n' in t else '\n'; t = t.replace('\r\n', '\n')
        t = sub1(t, ICON_OLD, ICON_NEW)
        t = sub1(t, '"Button/Name/RM23_NightWolf"', '"Button/Name/RM23_DuskWing"')
        t = sub1(t, '"Button/Tooltip/RM23_NightWolf"', '"Button/Tooltip/RM23_DuskWing"')
        t = sub1(t, '    TechTreeUnitAllow(1, "DuskWing", true);\n', f'    TechTreeUnitAllow(1, "DuskWing", true);\n    TechTreeUnitAllow(1, "{NW}", true);\n')
        t = sub1(t, GATE, GATE_NEW)
        files[k] = t.replace('\n', nl).encode('utf-8'); changed.add(k)
        k = f'{m}.SC2Map/{KO}'
        bom = files[k].startswith(b'\xef\xbb\xbf'); ko = files[k].decode('utf-8-sig')
        ko = re.sub(r'(?m)^Button/(Name|Tooltip)/RM23_NightWolf=.*\n?', '', ko)
        def fix(line):
            return line.replace('나이트 울프의', '밴시(그늘날개·밤의 늑대)의').replace('Night Wolf attacks', 'Banshee attacks').replace('Night Wolf cloaking', 'Banshee cloaking')
        ko = '\n'.join(fix(l) if l.startswith(('Button/Tooltip/RMA_BanShock=', 'Button/Tooltip/RMA_BanCross=')) else l for l in ko.split('\n'))
        ko = set_lines((b'\xef\xbb\xbf' if bom else b'') + ko.encode('utf-8'), STRS); V35.gate('kokr', ko); files[k] = ko; changed.add(k)
        assert '나이트 울프' not in ko.decode('utf-8-sig') and 'Night Wolf attacks' not in ko.decode('utf-8-sig'), m
        for loc in V35.OTHER_LOCALES:
            q = f'{m}.SC2Map/{loc}.sc2data/localizeddata/gamestrings.txt'; files[q] = V35.other_locale(ko); changed.add(q)
        for loc in LOCS:
            q = f'{m}.SC2Map/{loc}.sc2data/localizeddata/gamehotkeys.txt'
            files[q] = set_lines(files[q], {'Button/Hotkey/RM23_HireNightWolf': 'N'}); changed.add(q)
    print('no MercCompound card override:', nocomp)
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
