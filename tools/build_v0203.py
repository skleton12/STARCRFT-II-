#!/usr/bin/env python3
"""0.20.2 -> 0.20.3: 레이너의 화염차 = 용병 '황야의 사냥꾼' (사용자 2026-12-05 "화염차가 용병이 아니여").

3장 규칙(레이너 유닛은 모두 용병)과 2026-10-17 사용자 확정 이름(화염차 용병 = 황야의 사냥꾼 MercHellion).
군단의 심장 캠페인 데이터의 MercHellion(용병 화염차 모델 HellionMercenary)을 tools/port_units.py로 옮긴다.
군수 공장이 있는 11개 맵(4~9·11·12·14·15·20번).
  - 군수 공장 화염차 칸(FactoryTrain Train6)을 플레이어 1만 MercHellion으로, 버튼 이름·설명·아이콘도 (gf_rmFactory).
  - 플레이어 1이 갖게 된 일반 화염차(마인호프 스완 화염차 등)는 2초 주기·생산 완료 처리에서 MercHellion으로 바꾼다.
  - 원작 화염차를 가리키는 모든 업그레이드 항목(차량 공방업·울트라 축전기·바나듐판·지옥불 점화기 등)을
    MercHellion 무기·효과·유닛·액터에 같은 값으로 붙인다(0.15.3 충격 전차와 같은 방식).
  - SCV 기본 건설 칸 겹침 (사용자 "방어건물 많아져서 건물 슬롯 덮어 씌워짐 보급 벙커가 사라짐"): 보급 벙커가 원작
    군락 정신 모방기·사이오닉 방해기와 같은 (2,3)이었다 (0.9.7부터 연구실 고르지 않은 쪽도 지을 수 있어 겹침).
    보급 벙커 (2,3) → (0,3), 사이오닉 방해기(병합 배열 14번) (2,3) → (1,4). 보급 벙커가 있는 13개 맵(3~9·11·12·14·15·20번).
  - 능력치는 군심 용병 그대로(생명력 150, 피해 12 +경장갑 13, 광물 100, 인구 2). 군심 전용 패시브 버튼(요구조건 없음)은 뺀다.
Game not run. Usage: python3 tools/build_v0203.py <0.20.2 zip> <new output zip>
"""
import copy, re, subprocess, sys, tempfile, zipfile
import xml.etree.ElementTree as E
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v035 as V35
from build_v062 import set_lines, KO
from build_v092 import first, end_insert

OLD, NEW = b'version=0.20.2', b'version=0.20.3'
MAPS = ['TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02', 'THorner03', 'THorner04',
        'TTychus03', 'TTychus02', 'THanson02']
SEEDS = ['MercHellion']
SRC = HERE.parent / 'source'
BASE_UP = [SRC / 'liberty.sc2mod/base.sc2data/gamedata/upgradedata.xml',
           SRC / 'liberty.sc2campaign/base.sc2data/gamedata/upgradedata.xml',
           SRC / 'libertystory.sc2campaign/base.sc2data/gamedata/upgradedata.xml']
REF = [('Weapon,InfernalFlameThrower,', 'Weapon,MercHellionInfernalFlameThrower,'),
       ('Effect,InfernalFlameThrowerE,', 'Effect,MercHellionInfernalFlameThrowerE,'),
       ('Effect,InfernalFlameThrower,', 'Effect,MercHellionInfernalFlameThrower,'),
       ('Unit,Hellion,', 'Unit,MercHellion,'),
       ('Actor,Hellion,', 'Actor,MercHellion,')]
NAME = ('황야의 사냥꾼', 'Outback Hunter')
WEAPON = ('지옥 화염방사기', 'Infernal Flamethrower')
STR = {
    'Unit/Name/MercHellion': f'{NAME[0]} /// {NAME[1]}',
    'Button/Name/MercHellion': f'{NAME[0]} /// {NAME[1]}',
    'Button/Tooltip/MercHellion': '용병 화염차입니다. 경장갑 유닛에게 강한 화염 공격을 합니다. /// Mercenary Hellion. Its flames are strong against light units.',
    'Button/Name/RM20_OutbackHunter': f'{NAME[0]} /// {NAME[1]}',
    'Button/Tooltip/RM20_OutbackHunter': '용병 화염차입니다. 일반 화염차보다 생명력(150)과 화력이 높고, 경장갑 유닛에게 강한 화염 공격을 합니다. /// Mercenary Hellion. More life (150) and firepower than a normal Hellion; its flames are strong against light units.',
    'Weapon/Name/MercHellionInfernalFlameThrower': f'{WEAPON[0]} /// {WEAPON[1]}',
}
FACT_ANCHOR = '    TechTreeUnitAllow(1,"SiegeBreaker",TechTreeAbilityIsAllowed(1,AbilityCommand("FactoryTrain",1)));\n'
FACT_ADD = ('    // 0.20.3: Hellion -> Outback Hunter (MercHellion), player 1 only.\n'
            '    CatalogFieldValueSet(c_gameCatalogAbil,"FactoryTrain","InfoArray[Train6].Unit[0]",1,"MercHellion");\n'
            '    CatalogFieldValueSet(c_gameCatalogButton,"Hellion","Icon",1,"Assets\\\\Textures\\\\btn-unit-terran-outbackhunter.dds");\n'
            '    CatalogFieldValueSet(c_gameCatalogButton,"Hellion","Name",1,"Button/Name/RM20_OutbackHunter");\n'
            '    CatalogFieldValueSet(c_gameCatalogButton,"Hellion","Tooltip",1,"Button/Tooltip/RM20_OutbackHunter");\n'
            '    TechTreeUnitAllow(1,"MercHellion",true);  // the button is gated by the FactoryTrain command (Codex)\n')
SCV_MAPS = MAPS + ['TRaynor03']
SCV_OLD = '<LayoutButtons Face="RM3_BuildSupplyBunker" Type="AbilCmd" AbilCmd="TerranBuild,Build17" Row="2" Column="3" />'
SCV_NEW = ('<LayoutButtons Face="RM3_BuildSupplyBunker" Type="AbilCmd" AbilCmd="TerranBuild,Build17" Row="0" Column="3" />'
           '<LayoutButtons index="14" Row="1" Column="4" />')
SWAP = re.compile(r'^([ \t]*)else if \(t=="SiegeTank"\) \{', re.M)


def mapped(ref):
    for old, new in REF:
        if ref.startswith(old):
            return new + ref[len(old):]
    return None


def base_upgrades():
    """EffectArray per upgrade through the layers; a later layer's index="n" replaces element n (Codex: Twin-Linked
    Flamethrowers is 0.3 in Liberty, overridden to 0.5 by Liberty Story)."""
    arr, aff = {}, set()
    for p in BASE_UP:
        for el in E.parse(p).getroot():
            if el.tag != 'CUpgrade' or not el.get('id'): continue
            lst = arr.setdefault(el.get('id'), [])
            for ea in el.findall('EffectArray'):
                d = {k: v for k, v in ea.attrib.items() if k != 'index'}
                i = ea.get('index')
                if i is not None and i.isdigit() and int(i) < len(lst): lst[int(i)] = {**lst[int(i)], **d}
                else: lst.append(d)
            if any(a.get('value') == 'Hellion' for a in el.findall('AffectedUnitArray')): aff.add(el.get('id'))
    out = {k: [d for d in v if mapped(d.get('Reference', ''))] for k, v in arr.items()}
    return {k: v for k, v in out.items() if v}, aff


def scvfix(t):
    assert t.count(SCV_OLD) == 1
    return t.replace(SCV_OLD, SCV_NEW)


def unitfix(t):
    b = first(t, 'CUnit', 'MercHellion'); s = b.group(0)
    s, n = re.subn(r'\s*<LayoutButtons Face="InfernalPreIgniter"[^>]*/>', '', s)
    assert n == 1 and '<LifeMax value="150" />' in s
    return t[:b.start()] + s + t[b.end():]


def ufind(t, uid):
    m = list(re.finditer(rf'<CUpgrade(?=[^>]*\bid="{re.escape(uid)}")[^>]*>.*?</CUpgrade>', t, re.S))
    assert len(m) == 1, (uid, len(m))
    return m[0]


def dedupe(t):
    """port_units joined the Swarm and co-op layers of the same records, so array lines appear twice
    (Codex: the flame Set ran its persistent effect twice). Drop exact duplicate lines inside every MercHellion* record."""
    def fix(m):
        seen, out = set(), []
        for line in m.group(0).split('\n'):
            k = line.strip()
            if k.startswith('<') and not k.startswith('</') and k.endswith('/>') and k in seen: continue
            seen.add(k); out.append(line)
        return '\n'.join(out)
    return re.sub(r'<(C\w+) id="MercHellion\w*"[^>]*>.*?</\1>', fix, t, flags=re.S)


def actorfix(t):
    b = first(t, 'CActorUnit', 'MercHellion'); s = b.group(0)
    s, n1 = re.subn(r'\s*<On Terms="UnitHeightUpdate\.\*\.Land" Send="Create Hellion_Land" />', '', s)
    s, n2 = re.subn(r'\s*<On Terms="Behavior\.MercGroundDropRaynor\.Create" Send="Create MercHellionDropModelRaynor" />', '', s)
    assert n1 == 1 and n2 == 1
    t = t[:b.start()] + s + t[b.end():]
    # normal attack: drop the unconditional create (the Swarm layer added a validated one), WoL validator for the blue flame
    b = first(t, 'CActorAction', 'MercHellionAttack'); s = b.group(0)
    s, n = re.subn(r'\s*<On Terms="Effect\.MercHellionInfernalFlameThrowerCP\.Start; At Caster" Send="Create" />', '', s)
    assert n == 1
    t = t[:b.start()] + s + t[b.end():]
    t = re.sub(r'(<(CActor\w+) id="MercHellion\w*"[^>]*>.*?</\2>)', lambda m: m.group(1).replace('HasHighCapacityBarrels', 'HasHellionInfernalPreIgniter'), t, flags=re.S)
    b = first(t, 'CActorModel', 'MercHellionDropModelRaynor')
    t = t[:b.start()] + t[b.end():]
    assert 'MercHellionDropModelRaynor' not in t and 'Hellion_Land' not in t
    return t


def upgrades(t, base, aff):
    have = {m.group(1) for m in re.finditer(r'<CUpgrade\b[^>]*\bid="([^"]+)"', t)}
    ids = set(base) | set(aff)
    for m in re.finditer(r'<CUpgrade\b[^>]*\bid="([^"]+)"[^>]*>(.*?)</CUpgrade>', t, re.S):
        if any(mapped(r) for r in re.findall(r'Reference="([^"]+)"', m.group(2))) or 'AffectedUnitArray value="Hellion"' in m.group(2):
            ids.add(m.group(1))
    add_new, n = '', 0
    for uid in sorted(ids):
        entries = list(base.get(uid, []))
        body = ufind(t, uid).group(0) if uid in have else ''
        entries += [dict(re.findall(r'(\w+)="([^"]*)"', x)) for x in re.findall(r'<EffectArray ([^>]*?)/?>', body)]
        xml, seen = '', set()
        for ea in entries:
            nr = mapped(ea.get('Reference', ''))
            if not nr: continue
            key = (nr, ea.get('Operation', ''), ea.get('Value', ''))
            if key in seen or f'Reference="{nr}"' in body: continue
            seen.add(key)
            op = f' Operation="{ea["Operation"]}"' if ea.get('Operation') else ''
            xml += f'<EffectArray{op} Reference="{nr}" Value="{ea.get("Value", "")}" />'
        if (uid in aff or 'AffectedUnitArray value="Hellion"' in body) and 'AffectedUnitArray value="MercHellion"' not in body:
            xml += '<AffectedUnitArray value="MercHellion" />'
        if not xml: continue
        n += 1
        if uid in have:
            b = ufind(t, uid); p = b.end() - len('</CUpgrade>')
            t = t[:p] + xml + t[p:]
        else:
            add_new += f'<CUpgrade id="{uid}">{xml}</CUpgrade>'
    if add_new: t = end_insert(t, add_new)
    assert n > 5, n
    return t


def script(t):
    assert t.count(FACT_ANCHOR) == 1 and 'MercHellion' not in t
    t = t.replace(FACT_ANCHOR, FACT_ANCHOR + FACT_ADD)
    t, n = SWAP.subn(lambda m: f'{m.group(1)}else if (t=="Hellion") {{ libNtve_gf_ReplaceUnit(u,"MercHellion",libNtve_ge_ReplaceUnitOptions_OldUnitsRelative); }}\n'
                               f'{m.group(1)}else if (t=="SiegeTank") {{', t)
    assert n in (1, 2), n  # 4·5번은 생산 완료 처리만 있음
    return t


def build(src, out):
    out = Path(out); assert not out.exists()
    base, aff = base_upgrades()
    with zipfile.ZipFile(src) as z, tempfile.TemporaryDirectory() as tmp:
        assert OLD in z.read('metadata.txt').splitlines()
        root = Path(tmp); rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        before = {}
        for M in SCV_MAPS:
            for nm in z.namelist():
                if nm.startswith(M + '.SC2Map/'): z.extract(nm, root)
            m = root / f'{M}.SC2Map'; gd = m / 'base.sc2data/gamedata'
            before.update({str(p.relative_to(root)).replace('\\', '/'): p.read_bytes() for p in m.rglob('*') if p.is_file()})
            u = gd / 'unitdata.xml'; u.write_text(scvfix(u.read_text('utf-8')), 'utf-8')
            if M not in MAPS:
                for f in gd.glob('*.xml'): E.parse(f)
                k = str(u.relative_to(root)).replace('\\', '/'); rep[k] = u.read_bytes()
                continue
            subprocess.run([sys.executable, str(HERE / 'port_units.py'), str(m), '--liberty-base', '--skip-existing', *SEEDS],
                           check=True, stdout=subprocess.DEVNULL)
            (m / 'ported_shared_refs.txt').unlink(missing_ok=True)
            u.write_text(unitfix(u.read_text('utf-8')), 'utf-8')
            for f in gd.glob('*.xml'): f.write_text(dedupe(f.read_text('utf-8')), 'utf-8')
            a = gd / 'actordata.xml'; a.write_text(actorfix(a.read_text('utf-8')), 'utf-8')
            up = gd / 'upgradedata.xml'; up.write_text(upgrades(up.read_text('utf-8'), base, aff), 'utf-8')
            sp = m / 'mapscript.galaxy'; raw = sp.read_bytes().decode('utf-8-sig')
            crlf = '\r\n' in raw
            s = script(raw.replace('\r\n', '\n'))
            sp.write_bytes((s.replace('\n', '\r\n') if crlf else s).encode('utf-8'))
            ko = m / KO; kb = set_lines(ko.read_bytes(), STR); V35.gate('kokr', kb); ko.write_bytes(kb)
            for loc in V35.OTHER_LOCALES:
                (m / f'{loc}.sc2data/localizeddata/gamestrings.txt').write_bytes(V35.other_locale(kb))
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
                    zi = zipfile.ZipInfo(k, (2026, 12, 5, 0, 0, 0)); zi.external_attr = 0o644 << 16
                    w.writestr(zi, rep[k], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out, len(rep), 'changed,', len(new), 'new')


if __name__ == '__main__': build(*sys.argv[1:])
