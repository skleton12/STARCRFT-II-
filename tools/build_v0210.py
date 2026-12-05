#!/usr/bin/env python3
"""0.20.9 -> 0.20.10: 황야의 사냥꾼 차량 공방업 단계 표시·발병 저그 방어 투하
(사용자 2026-12-05 "화염차 업글 했을때 1로 표기가 않됨", "저그 방어군 어디감 적이 너무 약해서 방어 병력 떨구게 하라니까").

(1) 군수 공장이 있는 11개 맵: 0.20.3이 MercHellion 차량 공방업 줄을 맵의 `TerranVehicleWeapons`·`TerranVehicleArmors`(자날의 default 부모)
    다시 정의에 넣었는데, 맵 레코드에 default 표시가 없어 1~3단계 자식이 그 줄을 물려받지 못한 것으로 본다(무기 단계 숫자 안 오름).
    그 두 레코드(황야의 사냥꾼 줄만 있음)를 지우고 같은 줄을 1·2·3단계 업그레이드(TerranVehicleWeapons/ArmorsLevel1~3)에 직접 넣는다
    — 충격 전차(0.15.3)와 같은 방식. 단계마다 피해 +1·경장갑 +1·무기 단계 +1 / 장갑 +1·장갑 단계 +1.
(2) 20번 발병(THanson02): 0.20.8 저그 본진 방어 투하를 감염된 건물에도. 7-1 저그 강화를 받는 적(3·4·6)의 감염된 사령부·병영·군수 공장·
    우주공항·공학 연구소·무기고·용병 거처·보급고·벙커 25칸 안에 레이너·동맹 병력(건물·일꾼 제외) 3기 이상이면 그 건물 둘레 4~8칸에 저그 낙하 주머니로
    저글링 6/8/10/12·바퀴 1/2/3/4·히드라 0/1/2/3 (0.20.8과 같은 값·규칙, 60초·동시 30기, 시험값).
Game not run. Usage: python3 tools/build_v0210.py <0.20.9 zip> <new output zip>
"""
import copy, re, sys, zipfile
sys.path.insert(0, 'tools')
import build_v0208 as zd

OLD, NEW = b'version=0.20.9', b'version=0.20.10'
HELLION_MAPS = ['TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02', 'THorner03', 'THorner04',
                'TTychus03', 'TTychus02', 'THanson02']


def move_parent(t, base):
    m = list(re.finditer(r'<CUpgrade id="%s">(.*?)</CUpgrade>' % base, t, re.S)); assert len(m) == 1, base
    body = m[0].group(1)
    lines = re.findall(r'<EffectArray [^>]*/>|<AffectedUnitArray [^>]*/>', body)
    assert lines and all('MercHellion' in x for x in lines), (base, lines)
    assert re.sub(r'<EffectArray [^>]*/>|<AffectedUnitArray [^>]*/>|\s', '', body) == '', body
    t = t[:m[0].start()] + t[m[0].end():]
    add = ''.join(lines)
    for lv in (1, 2, 3):
        k = '<CUpgrade id="%sLevel%d">' % (base, lv); assert t.count(k) == 1, k
        i = t.index(k); j = t.index('</CUpgrade>', i)
        assert 'Weapon,MercHellionInfernalFlameThrower,Level' not in t[i:j] and 'Unit,MercHellion,LifeArmorLevel' not in t[i:j]
        t = t[:j] + add + t[j:]
    return t


def hellion(t):
    return move_parent(move_parent(t, 'TerranVehicleWeapons'), 'TerranVehicleArmors')


ZCODE = zd.CODE.replace('// 0.20.8 (user 2026-12-05): Zerg enemies drop defenders at a main base',
                        '// 0.20.10 (user 2026-12-05): infested enemies drop Zerg defenders at an infested building')
OLD_MAINS = '''        UnitGroupAddUnitGroup(mains, UnitGroup("Hatchery", p, RegionEntireMap(), alive, 0));
        UnitGroupAddUnitGroup(mains, UnitGroup("Lair", p, RegionEntireMap(), alive, 0));
        UnitGroupAddUnitGroup(mains, UnitGroup("Hive", p, RegionEntireMap(), alive, 0));
'''
NEW_MAINS = ''.join('        UnitGroupAddUnitGroup(mains, UnitGroup("%s", p, RegionEntireMap(), alive, 0));\n' % k for k in
                    ('InfestedCC', 'InfestedBarracks', 'InfestedFactory', 'InfestedStarport', 'InfestedEngBay', 'InfestedArmory', 'InfestedMercHaven', 'InfestedSupply', 'InfestedBunker'))
assert ZCODE.count(OLD_MAINS) == 1
ZCODE = ZCODE.replace(OLD_MAINS, NEW_MAINS)


def outbreak(t):
    zd.CODE = ZCODE
    return zd.fix(t, (8, 9)).replace('gf_rmZDInit(); // 0.20.8', 'gf_rmZDInit(); // 0.20.10')


def build(src, out):
    rep = {}
    with zipfile.ZipFile(src) as z:
        for n in z.namelist():
            if n.endswith('metadata.txt'):
                b = z.read(n); assert OLD in b; rep[n] = b.replace(OLD, NEW)
        for m in HELLION_MAPS:
            u = f'{m}.SC2Map/base.sc2data/gamedata/upgradedata.xml'
            rep[u] = hellion(z.read(u).decode('utf-8')).encode('utf-8')
        g = 'THanson02.SC2Map/mapscript.galaxy'
        rep[g] = outbreak(z.read(g).decode('utf-8')).encode('utf-8')
        with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
            for i in z.infolist():
                w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(out) as w: assert w.testzip() is None
    print('ok', out, len(rep))


if __name__ == '__main__': build(*sys.argv[1:])
