#!/usr/bin/env python3
"""0.20.14 -> 0.20.15: 황야의 사냥꾼(·방벽 중대) 차량 공방업 단계 표시 — 울트라 축전기/바나듐판 쪽 (사용자 2026-12-06 "화염차 1업글 표시가 않됨 적용은 되는데 표기가 않됨").

0.20.10은 일반 차량 공방업만 고쳤다. 히페리온 연구실에서 울트라 축전기/바나듐 장갑을 고르면 차량 공방업이
...UltraCapacitorsLevelN / ...VanadiumPlatingLevelN으로 바뀌는데, 맵이 그 default 부모(TerranVehicleWeaponsUltraCapacitors·
TerranVehicleArmorsVanadiumPlating)를 다시 정의해 황야의 사냥꾼·방벽 중대 줄을 넣어 두어 단계 표시가 안 붙었다.
그 두 default 레코드를 지우고 같은 줄을 1·2·3단계 레코드에 직접 넣는다 (11개 공장 맵). Game not run.
Usage: python3 tools/build_v0215.py <0.20.14 zip> <new output zip>
"""
import re, sys, zipfile

OLD, NEW = b'version=0.20.14', b'version=0.20.15'
PAIRS = {'TerranVehicleWeaponsUltraCapacitors': 'TerranVehicleWeaponsUltraCapacitorsLevel',
         'TerranVehicleArmorsVanadiumPlating': 'TerranVehicleArmorsVanadiumPlatingLevel'}


def fix(t):
    eol = '\r\n' if '\r\n' in t else '\n'
    for dflt, lv in PAIRS.items():
        m = list(re.finditer(r'[ \t]*<CUpgrade default="1" id="%s">(.*?)</CUpgrade>[ \t]*\r?\n' % dflt, t, re.S))
        assert len(m) == 1, dflt
        body = m[0].group(1)
        lines = re.findall(r'<EffectArray\b[^>]*/>', body)
        assert lines and 'AffectedUnitArray' not in re.sub(r'<AffectedUnitArray[^>]*/>', '', body).replace('<EffectArray', '')
        aff = re.findall(r'<AffectedUnitArray[^>]*/>', body)
        t = t[:m[0].start()] + t[m[0].end():]
        add = ''.join('        ' + x + eol for x in lines + aff)
        for n in (1, 2, 3):
            r = list(re.finditer(r'<CUpgrade id="%s%d">(.*?)</CUpgrade>' % (lv, n), t, re.S))
            assert len(r) == 1, (lv, n)
            e = r[0].end() - len('</CUpgrade>')
            pre = t[:e]
            if not pre.endswith(eol):
                pre += eol
            t = pre + add + '    ' + t[e:]
    return t


def build(src, out):
    n = 0
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zo:
        for info in zi.infolist():
            d = zi.read(info); f = info.filename
            if f.lower().endswith('metadata.txt'):
                assert OLD in d; d = d.replace(OLD, NEW)
            elif f.endswith('gamedata/upgradedata.xml') and b'<CUpgrade default="1" id="TerranVehicleWeaponsUltraCapacitors"' in d:
                d = fix(d.decode('utf-8')).encode('utf-8'); n += 1
            zo.writestr(info, d)
    assert n == 11, n
    print('maps', n)


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
