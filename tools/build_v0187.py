#!/usr/bin/env python3
"""0.18.6 -> 0.18.7 (TZeratul02·TZeratul03): 고위 기사 자리 = 공허의 유산 암흑 집정관 + 혼돈의 폭풍 (사용자 2026-12-01
"암흑집정관으로 바꿔줘 그대신 그 암흑 집정관에게 마엘스트롬능력을 부여해주고" → 선택 "공허의 유산 암흑 집정관으로").
- 플레이어 1 관문·차원 관문 고위 기사 칸(Train4), 넘겨받는 고위 기사 교체(03 주기 처리·02 구출 연출), 도움말, 원작 트리거의 유닛 수·통신 대상을
  협동전 ZeratulDarkArchon → 공허 캠페인 DarkArchon(정신 제어·혼란, 공허 대사; 맵은 공허 층 의존성)으로. 세르다스 군단(영웅)은 그대로.
- 공허 암흑 집정관에 맵의 협동전 혼돈의 폭풍(ZeratulDarkArchonMaelstrom, 에너지 50·재사용 15초·자동 시전)을 능력·버튼(2,2)으로 덧붙임
  (맵 CUnit DarkArchon 덮어쓰기 — 이 두 맵에선 적이 암흑 집정관을 쓰지 않음).
- 혼돈의 폭풍 설명은 실제 효과(생체 제한 없음)에 맞춰 '적 유닛'으로 고침 (코덱스 검토).
- 생산 버튼 이름은 맵 문자열 Unit/Name/RM18_DarkArchon '암흑 집정관'.
Usage: build_v0187.py <0.18.6 zip> <out>"""
import sys, zipfile
OLD, NEW = b'version=0.18.6', b'version=0.18.7'
MAPS = ['TZeratul02.SC2Map/', 'TZeratul03.SC2Map/']
LOCS = ['kokr', 'dede', 'enus', 'eses', 'esmx', 'frfr', 'itit', 'plpl', 'ptbr', 'ruru', 'zhcn', 'zhtw']
UNIT = '''    <CUnit id="DarkArchon">
        <Race value="Prot" />
        <AbilArray Link="ZeratulDarkArchonMaelstrom" />
        <CardLayouts index="0">
            <LayoutButtons Face="ZeratulDarkArchonMaelstrom" Type="AbilCmd" AbilCmd="ZeratulDarkArchonMaelstrom,Execute" Row="2" Column="2" />
        </CardLayouts>
    </CUnit>
'''
def app(t, x):
    if '\r\n' in t: x = x.replace('\n', '\r\n')
    i = t.rindex('</Catalog>'); return t[:i] + x + t[i:]
def build(src, out):
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        for m in MAPS:
            f = m + 'mapscript.galaxy'; s = z.read(f).decode('utf-8')
            a = '"Unit/Name/ZeratulDarkArchon"'; assert s.count(a) == 1, m
            s = s.replace(a, '"Unit/Name/RM18_DarkArchon"')
            n = s.count('"ZeratulDarkArchon"'); assert n >= 4, (m, n)
            s = s.replace('"ZeratulDarkArchon"', '"DarkArchon"')
            rep[f] = s.encode('utf-8')
            f = m + 'base.sc2data/gamedata/unitdata.xml'; t = z.read(f).decode('utf-8')
            assert '<CUnit id="DarkArchon"' not in t, m
            rep[f] = app(t, UNIT).encode('utf-8')
            for l in LOCS:
                f = m + l + '.sc2data/localizeddata/gamestrings.txt'; t = z.read(f).decode('utf-8')
                nl = '\r\n' if '\r\n' in t else '\n'
                v = '암흑 집정관 /// Dark Archon' if l == 'kokr' else 'Dark Archon'
                for a, b in [('대상 지역의 생체 유닛을 잠시 기절시킵니다.', '대상 지역의 적 유닛을 잠시 기절시킵니다.'), ('Briefly stuns biological units in the area.', 'Briefly stuns enemy units in the area.')]:
                    if a in t: t = t.replace(a, b)
                assert 'Briefly stuns enemy units in the area.' in t, (m, l)
                if not t.endswith(nl): t += nl
                rep[f] = (t + 'Unit/Name/RM18_DarkArchon=' + v + nl).encode('utf-8')
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as w:
            for i in z.infolist(): w.writestr(i, rep.get(i.filename, z.read(i.filename)))
    with zipfile.ZipFile(out) as w: assert w.testzip() is None
if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
