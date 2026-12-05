#!/usr/bin/env python3
"""0.20.11 -> 0.20.12: 적 저그 방어 투하 30초마다·울트라리스크 추가 (사용자 2026-12-05 "30초로하고 울트라도 추가해 … 중장갑이나 병력 많아도 될듯").

0.20.8/0.20.10 저그 방어 투하(TRaynor03·TTosh01·THanson01·TTychus03·THanson02):
- 다음 투하까지 60 -> 30초 (시험값).
- 묶음에 울트라리스크(자날 Ultralisk) 1/1/2/2 추가 (쉬움/보통/어려움/아주 어려움, 시험값). 저글링·바퀴·히드라 수는 그대로.
- 울트라리스크부터 채움(상한 근처에서 저글링이 빠지게, 코덱스 지적).
- 투하 병력 동시 상한 30 -> 45, 한 번에 떨어지는 칸 24 -> 32 (시험값).
- 사령부 반응로 연구(연구실 프로토스 2단계 고르지 않은 쪽, RML_Research Research4)를 공학 연구소 연구실 메뉴에서 빼고 사령부 명령 카드 (0,1)로 옮김
  (사용자 "건설로봇 업그레이드는 사령부에서 가능하게 해줘", 12개 맵). 비용·조건·효과는 0.9.7 그대로.
Game not run. Usage: python3 tools/build_v0212.py <0.20.11 zip> <new output zip>
"""
import sys, zipfile

OLD, NEW = b'version=0.20.11', b'version=0.20.12'
MAPS = ('TRaynor03', 'TTosh01', 'THanson01', 'TTychus03', 'THanson02')
REPL = [
    ('const fixed gv_rmZDCD = 60.0;', 'const fixed gv_rmZDCD = 30.0;'),
    ('const int gv_rmZDCap = 30;', 'const int gv_rmZDCap = 45;'),
    ('    string[24] kind;\n    point[24] at;\n    actor[24] fx;', '    string[32] kind;\n    point[32] at;\n    actor[32] fx;'),
    ('    for (k = 0; k < 3; k += 1) {\n        if (k == 0) { cnt = libNtve_gf_DifficultyValueInt(6, 8, 10, 12); }',
     '    for (k = 3; k >= 0; k -= 1) {\n        if (k == 0) { cnt = libNtve_gf_DifficultyValueInt(6, 8, 10, 12); }'),
    ('        else { cnt = libNtve_gf_DifficultyValueInt(0, 1, 2, 3); }\n        for (i = 0; i < cnt && n < 24 && n < room; i += 1) {',
     '        else if (k == 2) { cnt = libNtve_gf_DifficultyValueInt(0, 1, 2, 3); }\n        else { cnt = libNtve_gf_DifficultyValueInt(1, 1, 2, 2); }\n        for (i = 0; i < cnt && n < 32 && n < room; i += 1) {'),
    ('if (k == 0) { kind[n] = "Zergling"; } else if (k == 1) { kind[n] = "Roach"; } else { kind[n] = "Hydralisk"; }',
     'if (k == 0) { kind[n] = "Zergling"; } else if (k == 1) { kind[n] = "Roach"; } else if (k == 2) { kind[n] = "Hydralisk"; } else { kind[n] = "Ultralisk"; }'),
]


def fix(t):
    eol = '\r\n' if '\r\n' in t else '\n'
    for a, b in REPL:
        a2, b2 = a.replace('\n', eol), b.replace('\n', eol)
        assert t.count(a2) == 1, a[:50]
        t = t.replace(a2, b2)
    return t


CC = ('<CUnit id="CommandCenter">\n        <AbilArray Link="RML_Research" />\n        <CardLayouts index="0">\n'
      '            <LayoutButtons Face="RML_P32" Type="AbilCmd" AbilCmd="RML_Research,Research4" Row="0" Column="1" />\n'
      '        </CardLayouts>\n    </CUnit>\n')
P32 = '<LayoutButtons Face="RML_P32" Type="AbilCmd" AbilCmd="RML_Research,Research4" Row="0" Column="1" />'


def fix_unit(t):
    eol = '\r\n' if '\r\n' in t else '\n'
    assert t.count(P32) == 1 and '<CUnit id="CommandCenter"' not in t
    i = t.index(P32); a = t.rindex(eol, 0, i); b = t.index(eol, i)
    t = t[:a] + t[b:]
    j = t.rindex('</Catalog>')
    return t[:j] + '    ' + CC.replace('\n', eol) + t[j:]


def build(src, out):
    done = set(); cc = set()
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zo:
        for info in zi.infolist():
            d = zi.read(info)
            if info.filename.lower().endswith('metadata.txt'):
                assert OLD in d; d = d.replace(OLD, NEW)
            elif info.filename.endswith('mapscript.galaxy'):
                m = info.filename.split('/')[-2].replace('.SC2Map', '')
                if m in MAPS:
                    d = fix(d.decode('utf-8')).encode('utf-8'); done.add(m)
            elif info.filename.endswith('base.sc2data/gamedata/unitdata.xml') and P32.encode() in d:
                d = fix_unit(d.decode('utf-8')).encode('utf-8'); cc.add(info.filename.split('/')[-4])
            zo.writestr(info, d)
    assert len(cc) == 12, cc
    assert done == set(MAPS), done
    print('ok', sorted(done))


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
