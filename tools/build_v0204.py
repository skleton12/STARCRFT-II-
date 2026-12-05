#!/usr/bin/env python3
"""0.20.3 -> 0.20.4: 정화자 대의회·데하카의 굴 2·3단계 연구 (사용자 2026-12-05 "2단계 3단계도 똑같이 캠페인 업그레이드 적용임").

0.6.60 1단계와 같은 방식(모드에서 재설계한 미션 내 연구): 레이너가 돈을 내고 연구하면 스크립트가 그 동맹에게
숨은 업그레이드를 주고, 이미 있는 유닛과 나중에 오는 유닛 모두 적용(정보 창 아이콘). 동맹이 있는 11개 맵(4~9·11·12·14·15·20번).
  - 같은 칸(0,0, Q)에서 1단계 → 2단계 → 3단계로 이어진다. 2단계는 1단계, 3단계는 2단계를 끝낸 뒤.
  - 비용 2단계 400/400·90초, 3단계 500/500·110초 (시험값, 1단계 300/300·70초).
  - 정화자 2단계(방호): 군단병 생명력 +50, 피닉스 사도 공명 글레이브(공격 속도 +45%), 선동자·동력기·정찰기 보호막 +40,
    보전기 생명력·보호막 +20, 불멸자·거신·분열기·폭풍함·우주모함 보호막 +100.
  - 정화자 3단계(화력): 무기 있는 정화자 병력·요격기 공격 속도 +25%, 모든 정화자 병력 보호막 방어력 +1.
  - 원시저그 2단계(갑피): 저글링·히드라·라바사우르스·뮤탈 생명력 +30, 바퀴 빠른 재생(초당 생명력 +2),
    원시 점화자·울트라·티라노조르 장갑 +2, 원시 숙주·땅무지 숙주 생명력 +40, 수호군주·관통촉수 생명력 +50.
  - 원시저그 3단계(광폭): 무기 있는 원시저그 병력 공격 속도 +25%, 모든 원시저그 병력 장갑 +1.
  - 잠복형(관통촉수 등)도 같은 값, 원시 숙주 식충도 3단계 대상. 피닉스 용사(영웅)는 넣지 않음.
  - 1단계 거신 열 창 사거리 +3이 동맹이 쓰지 않는 무기(ColossusPurifierThermalLances)에 붙어 있던 것을 실제 무기 ThermalLances에도 붙임.
  수치는 모두 시험값. 맵에 없는 유닛·무기를 가리키는 항목은 그 맵에서 뺀다.
Game not run. Usage: python3 tools/build_v0204.py <0.20.3 zip> <new output zip>
"""
import copy, re, sys, tempfile, zipfile
import xml.etree.ElementTree as E
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v035 as V35
from build_v062 import set_lines, KO, LOCS
from build_v092 import first, end_insert

OLD, NEW = b'version=0.20.3', b'version=0.20.4'
MAPS = ['TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02', 'THorner03', 'THorner04',
        'TTychus03', 'TTychus02', 'THanson02']
SRC = HERE.parent / 'source'
BASE = [SRC / f'{x}/base.sc2data/gamedata' for x in ('core.sc2mod', 'liberty.sc2mod', 'liberty.sc2campaign', 'libertystory.sc2campaign')]
COST = {2: ('400', '90'), 3: ('500', '110')}
ICON = {('P', 2): 'Assets\\Textures\\btn-upgrade-protoss-shieldslevel2.dds',
        ('P', 3): 'Assets\\Textures\\btn-upgrade-protoss-groundweaponslevel3.dds',
        ('Z', 2): 'Assets\\Textures\\btn-upgrade-zerg-groundcarapace-level2.dds',
        ('Z', 3): 'Assets\\Textures\\btn-upgrade-zerg-meleeattacks-level3.dds'}
P_UNITS = ['ZealotPurifier', 'AdeptFenix', 'StalkerPurifier', 'SentryFenix', 'RM21_Energizer', 'Immortal',
           'ColossusPurifier', 'Disruptor', 'Scout', 'TempestPurifier', 'Carrier', 'Interceptor', 'Observer']
Z_UNITS = ['DehakaZerglingLevel2', 'DehakaRoachLevel2', 'DehakaRoachLevel3', 'DehakaHydraliskLevel2', 'DehakaRavasaur',
           'DehakaSwarmHost', 'DehakaPrimalSwarmHost', 'DehakaUltraliskLevel2', 'DehakaUltraliskLevel3',
           'DehakaMutaliskLevel2', 'DehakaGuardian', 'ImpalerDehaka', 'DehakaLocust', 'Overseer']
P_WEAP = ['RM_LegionnairePsiBlades', 'RM4_AdeptFenixWeapon', 'ParticleDisruptors', 'EnergizerWeapon', 'RM21_EnergizerWeapon',
          'PhaseDisruptors', 'ThermalLances', 'ScoutGround', 'ScoutAir', 'TempestPurifierGround', 'TempestPurifier', 'InterceptorBeam']
Z_WEAP = ['DehakaZerglingLevel2', 'DehakaRoachLevel2', 'DehakaRoachLevel2Melee', 'DehakaRoachLevel3Cone',
          'DehakaHydraliskLevel2Melee', 'DehakaHydraliskLevel2NeedleSpines', 'DehakaRavasaur', 'DehakaKaiserBladesLevel2',
          'DehakaKaiserBladesLevel3', 'DehakaUltraliskMissileLaunchers', 'DehakaMutaliskLevel2GlaiveWurm', 'DehakaAcidSpores',
          'ImpalerDehaka', 'DehakaLocustMelee', 'DehakaLocust']


def vit(u, life=0, sh=0):
    r = []
    if life: r += [('Unit', u, 'LifeMax', life), ('Unit', u, 'LifeStart', life)]
    if sh: r += [('Unit', u, 'ShieldsMax', sh), ('Unit', u, 'ShieldsStart', sh)]
    return r


FX = {
    ('P', 2): vit('ZealotPurifier', 50) + [('Weapon', 'RM4_AdeptFenixWeapon', 'RateMultiplier', 0.45)]
              + vit('StalkerPurifier', sh=40) + vit('RM21_Energizer', sh=40) + vit('Scout', sh=40) + vit('SentryFenix', 20, 20)
              + sum((vit(u, sh=100) for u in ('Immortal', 'ColossusPurifier', 'Disruptor', 'TempestPurifier', 'Carrier')), []),
    ('P', 3): [('Weapon', w, 'RateMultiplier', 0.25) for w in P_WEAP] + [('Unit', u, 'ShieldArmor', 1) for u in P_UNITS],
    ('Z', 2): sum((vit(u, 30) for u in ('DehakaZerglingLevel2', 'DehakaHydraliskLevel2', 'DehakaRavasaur', 'DehakaMutaliskLevel2')), [])
              + [('Unit', 'DehakaRoachLevel2', 'LifeRegenRate', 2)]
              + [('Unit', u, 'LifeArmor', 2) for u in ('DehakaRoachLevel3', 'DehakaUltraliskLevel2', 'DehakaUltraliskLevel3')]
              + vit('DehakaSwarmHost', 40) + vit('DehakaPrimalSwarmHost', 40) + vit('DehakaGuardian', 50) + vit('ImpalerDehaka', 50),
    ('Z', 3): [('Weapon', w, 'RateMultiplier', 0.25) for w in Z_WEAP] + [('Unit', u, 'LifeArmor', 1) for u in Z_UNITS],
}
NAME = {'P': ('정화자 강화', 'Purifier Enhancements'), 'Z': ('원시저그 변이', 'Primal Mutations')}
UP = {'P': 'RM7_Purifier', 'Z': 'RM7_Primal'}
ABIL = {'P': 'RM7_ConclaveResearch', 'Z': 'RM7_DenResearch'}
BLDG = {'P': 'RM7_Conclave', 'Z': 'RM7_DehakaDen'}
TIP = {
    ('P', 2): ('정화자 동맹 병력의 방호가 강해집니다: 군단병 생명력 +50, 피닉스 사도 공명 글레이브(공격 속도 +45%), 선동자·동력기·정찰기 보호막 +40, 보전기 생명력·보호막 +20, 불멸자·거신·분열기·폭풍함·우주모함 보호막 +100. 1단계를 끝내야 연구할 수 있습니다. 이미 있는 병력과 앞으로 오는 병력 모두 적용됩니다.',
               'Purifier allies gain protection: Legionnaire +50 life, Phoenix Adept Resonating Glaives (+45% attack speed), Instigator/Energizer/Scout +40 shields, Guardian +20 life and shields, Immortal/Colossus/Disruptor/Tempest/Carrier +100 shields. Requires Tier 1. Applies to current and future units.'),
    ('P', 3): ('정화자 동맹 병력의 화력이 강해집니다: 무기가 있는 정화자 병력과 요격기의 공격 속도 +25%, 모든 정화자 병력 보호막 방어력 +1. 2단계를 끝내야 연구할 수 있습니다. 이미 있는 병력과 앞으로 오는 병력 모두 적용됩니다.',
               'Purifier allies gain firepower: +25% attack speed for armed Purifier units and Interceptors, +1 shield armor for all Purifier units. Requires Tier 2. Applies to current and future units.'),
    ('Z', 2): ('원시저그 동맹 병력의 갑피가 진화합니다: 저글링·히드라·라바사우르스·뮤탈리스크 생명력 +30, 바퀴 빠른 재생(초당 생명력 +2), 원시 점화자·울트라리스크·티라노조르 장갑 +2, 원시 숙주·땅무지 숙주 생명력 +40, 수호군주·관통촉수 생명력 +50. 1단계를 끝내야 연구할 수 있습니다. 이미 있는 병력과 앞으로 오는 병력 모두 적용됩니다.',
               'Primal Zerg allies evolve tougher hides: Zergling/Hydralisk/Ravasaur/Mutalisk +30 life, Roach Rapid Regeneration (+2 life per second), Igniter/Ultralisk/Tyrannozor +2 armor, Swarm Host/Creeper Host +40 life, Guardian/Impaler +50 life. Requires Tier 1. Applies to current and future units.'),
    ('Z', 3): ('원시저그 동맹 병력이 광폭해집니다: 무기가 있는 원시저그 병력의 공격 속도 +25%, 모든 원시저그 병력 장갑 +1. 2단계를 끝내야 연구할 수 있습니다. 이미 있는 병력과 앞으로 오는 병력 모두 적용됩니다.',
               'Primal Zerg allies go into a frenzy: +25% attack speed for armed Primal Zerg units, +1 armor for all Primal Zerg units. Requires Tier 2. Applies to current and future units.'),
}
TICK_ANCHOR = '    if (gv_rm7DoneZ) {\n'
DECL_ANCHOR = 'bool gv_rm7DoneZ;\n'


def ids_of(gd):
    have = {'Unit': set(), 'Weapon': set()}
    for d in BASE + [gd]:
        for fn, k in (('unitdata.xml', 'Unit'), ('weapondata.xml', 'Weapon')):
            p = d / fn
            if p.exists(): have[k] |= set(re.findall(r'<C\w+ id="([^"]+)"', p.read_text('utf-8')))
    return have


def xml_for(gd):
    have = ids_of(gd)
    up = btn = abil = card = req = node = ''
    strs, dropped = {}, []
    for r in 'PZ':
        base = UP[r]
        for t in (2, 3):
            uid, fx, ic = f'{base}T{t}', f'{base}T{t}Fx', ICON[(r, t)]
            c, tm = COST[t]
            ea, aff = '', []
            rows = []
            for kind, i, field, v in FX[(r, t)]:
                rows.append((kind, i, field, v))
                for sfx in ('Burrowed', 'Phasing', 'FightMorph', 'Flying'):  # Codex: burrowed/phased/morphing forms are separate units
                    if kind == 'Unit' and i + sfx in have['Unit']: rows.append((kind, i + sfx, field, v))
            for kind, i, field, v in rows:
                if i not in have[kind]: dropped.append(i); continue
                ea += f'<EffectArray Reference="{kind},{i},{field}" Value="{v:g}" />'
                if kind == 'Unit' and i not in aff: aff.append(i)
            up += (f'<CUpgrade id="{uid}"><Race value="Terr" /><Alert value="ResearchComplete" /><MaxLevel value="1" /><Icon value="{ic}" />'
                   f'<Flags index="UpgradeCheat" value="0" /></CUpgrade>'
                   f'<CUpgrade id="{fx}"><Race value="{"Prot" if r == "P" else "Zerg"}" /><MaxLevel value="1" /><Icon value="{ic}" />'
                   f'<Flags index="UpgradeCheat" value="0" />' + ''.join(f'<AffectedUnitArray value="{a}" />' for a in aff) + ea + '</CUpgrade>')
            btn += f'<CButton id="{uid}"><Icon value="{ic}" /><Name value="Button/Name/{uid}" /><Tooltip value="Button/Tooltip/{uid}" /></CButton>'
            abil += (f'<InfoArray index="Research{t}" Time="{tm}" Upgrade="{uid}"><Resource index="Minerals" value="{c}" />'
                     f'<Resource index="Vespene" value="{c}" /><Button DefaultButtonFace="{uid}" State="Available" Requirements="{uid}Learn" /></InfoArray>')
            card += f'<LayoutButtons Face="{uid}" Type="AbilCmd" AbilCmd="{ABIL[r]},Research{t}" Row="0" Column="0" />'
            prev = f'{base}T{t - 1}'
            req += f'<CRequirement id="{uid}Learn"><NodeArray index="Show" Link="{uid}Ready" /><NodeArray index="Use" Link="{uid}Ready" /></CRequirement>'
            node += (f'<CRequirementCountUpgrade id="{prev}DoneN"><Count Link="{prev}" State="CompleteOnly" /></CRequirementCountUpgrade>'
                     f'<CRequirementCountUpgrade id="{uid}Queued"><Count Link="{uid}" State="QueuedOrBetter" /></CRequirementCountUpgrade>'
                     f'<CRequirementNot id="{uid}NotQueued"><OperandArray index="0" value="{uid}Queued" /></CRequirementNot>'
                     f'<CRequirementAnd id="{uid}Ready"><OperandArray value="{prev}DoneN" /><OperandArray value="{uid}NotQueued" /></CRequirementAnd>')
            n = NAME[r]
            strs[f'Upgrade/Name/{uid}'] = strs[f'Upgrade/Name/{fx}'] = f'{n[0]} {t}단계 /// {n[1]} Tier {t}'
            strs[f'Button/Name/{uid}'] = f'{n[0]} {t}단계 연구 /// Research {n[1]} Tier {t}'
            strs[f'Button/Tooltip/{uid}'] = f'{TIP[(r, t)][0]} /// {TIP[(r, t)][1]}'
    return up, btn, abil, card, req, node, strs, sorted(set(dropped))


T1_COLOSSUS = ('<EffectArray Reference="Weapon,ThermalLances,Range" Value="3" />'
               '<EffectArray Reference="Weapon,ThermalLances,MinScanRange" Value="3" />')


def put_in(t, tag, i, add, before):
    b = first(t, tag, i); s = b.group(0)
    k = s.index(before)
    return t[:b.start()] + s[:k] + add + s[k:] + t[b.end():]


def script(t):
    assert t.count(DECL_ANCHOR) == 1 and t.count(TICK_ANCHOR) == 1 and 'RM7_PurifierT2' not in t
    t = t.replace(DECL_ANCHOR, DECL_ANCHOR + 'bool[4] gv_rm7DoneP2;\nbool[4] gv_rm7DoneZ2;\n')
    add = ''
    for r, p, var in (('Purifier', 8, 'gv_rm7DoneP2'), ('Primal', 9, 'gv_rm7DoneZ2')):
        for k in (2, 3):
            add += (f'    // 0.20.4: tier {k}\n'
                    f'    if (!{var}[{k}] && TechTreeUpgradeCount(1, "RM7_{r}T{k}", c_techCountCompleteOnly) > 0) {{\n'
                    f'        {var}[{k}] = true;\n        gf_rm7Grant({p}, "RM7_{r}T{k}Fx");\n    }}\n')
    return t.replace(TICK_ANCHOR, add + TICK_ANCHOR)


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z, tempfile.TemporaryDirectory() as tmp:
        assert OLD in z.read('metadata.txt').splitlines()
        root = Path(tmp); rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        for M in MAPS:
            for nm in z.namelist():
                if nm.startswith(M + '.SC2Map/'): z.extract(nm, root)
            m = root / f'{M}.SC2Map'; gd = m / 'base.sc2data/gamedata'
            before = {str(p.relative_to(root)).replace('\\', '/'): p.read_bytes() for p in m.rglob('*') if p.is_file()}
            up, btn, abil, card, req, node, strs, dropped = xml_for(gd)
            print(M, 'skipped (not in map):', ' '.join(dropped) or '-')
            f = gd / 'upgradedata.xml'; s = end_insert(f.read_text('utf-8'), up)
            # Codex: tier 1's +3 range was on ColossusPurifierThermalLances, which ally 8 never enables; the ally uses ThermalLances
            if 'Reference="Weapon,ThermalLances,Range"' not in first(s, 'CUpgrade', 'RM7_PurifierT1Fx').group(0):
                s = put_in(s, 'CUpgrade', 'RM7_PurifierT1Fx', T1_COLOSSUS, '</CUpgrade>')
            f.write_text(s, 'utf-8')
            f = gd / 'buttondata.xml'; f.write_text(end_insert(f.read_text('utf-8'), btn), 'utf-8')
            f = gd / 'requirementdata.xml'; f.write_text(end_insert(f.read_text('utf-8'), req), 'utf-8')
            f = gd / 'requirementnodedata.xml'; f.write_text(end_insert(f.read_text('utf-8'), node), 'utf-8')
            f = gd / 'abildata.xml'; s = f.read_text('utf-8')
            for r in 'PZ':
                part = re.findall(r'<InfoArray index="Research[23]".*?</InfoArray>', abil)
                mine = ''.join(x for x in part if f'Upgrade="{UP[r]}T' in x)
                s = put_in(s, 'CAbilResearch', ABIL[r], mine, '</CAbilResearch>')
            f.write_text(s, 'utf-8')
            f = gd / 'unitdata.xml'; s = f.read_text('utf-8')
            for r in 'PZ':
                mine = ''.join(x for x in re.findall(r'<LayoutButtons [^>]*/>', card) if f'{ABIL[r]},' in x)
                s = put_in(s, 'CUnit', BLDG[r], mine, '</CardLayouts>')
            f.write_text(s, 'utf-8')
            sp = m / 'mapscript.galaxy'; raw = sp.read_bytes().decode('utf-8-sig'); crlf = '\r\n' in raw
            s = script(raw.replace('\r\n', '\n')); sp.write_bytes((s.replace('\n', '\r\n') if crlf else s).encode('utf-8'))
            ko = m / KO; kb = set_lines(ko.read_bytes(), strs); V35.gate('kokr', kb); ko.write_bytes(kb)
            for loc in V35.OTHER_LOCALES:
                (m / f'{loc}.sc2data/localizeddata/gamestrings.txt').write_bytes(V35.other_locale(kb))
            hk = {f'Button/Hotkey/{UP[r]}T{t}': 'Q' for r in 'PZ' for t in (2, 3)}
            for loc in LOCS:
                q = m / f'{loc}.sc2data/localizeddata/gamehotkeys.txt'
                q.write_bytes(set_lines(q.read_bytes(), hk))
            for x in gd.glob('*.xml'): E.parse(x)
            for p in m.rglob('*'):
                if not p.is_file(): continue
                k = str(p.relative_to(root)).replace('\\', '/')
                if before.get(k) != p.read_bytes(): rep[k] = p.read_bytes()
        new = sorted(k for k in rep if k not in z.namelist())
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist(): w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
                for k in new:
                    zi = zipfile.ZipInfo(k, (2026, 12, 5, 0, 0, 0)); zi.external_attr = 0o644 << 16
                    w.writestr(zi, rep[k], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out, len(rep), 'changed,', len(new), 'new')


if __name__ == '__main__': build(*sys.argv[1:])
