#!/usr/bin/env python3
"""0.18.4 -> 0.18.5 (TZeratul03): 동맹 지원 병력 살짝 늘림 (사용자 2026-11-30 "동맹병력 살짝 늘려줘").
- 묶음 6기 -> 8기: 댈람 광전사 3->4·용기병 2->3·불멸자 1, 정화자 파수병 3->4·선동자 2->3·동력기 1, 네라짐 백인대장 3->4·추적자 2->3·암흑 기사 1.
- 8기를 클릭 지점 둘레 반경 1.75 원 위 45도 간격으로 고르게 놓음(겹침 방지, 코덱스 검토).
- 동맹마다 상한 24 -> 32기(8기 묶음이 들어갈 자리가 있을 때만). 첫 사용 3분·재사용 120초 그대로. 모두 시험값.
Usage: build_v0185.py <0.18.4 zip> <out>"""
import sys, zipfile
OLD, NEW = b'version=0.18.4', b'version=0.18.5'
M = 'TZeratul03.SC2Map/'
SC = M + 'mapscript.galaxy'
LOCS = ['kokr', 'dede', 'enus', 'eses', 'esmx', 'frfr', 'itit', 'plpl', 'ptbr', 'ruru', 'zhcn', 'zhtw']
R = [('q = PointWithOffsetPolar(p, 1.0 + IntToFixed(slot / 6), IntToFixed(slot * 60 + i * 13));', 'q = PointWithOffsetPolar(p, 1.75, IntToFixed(slot * 45));', 1),
     ('const int gv_rmSupCap = 24;', 'const int gv_rmSupCap = 32;', 1),
     ('> gv_rmSupCap - 6)', '> gv_rmSupCap - 8)', 2)]
for k, (a, b, c) in enumerate([('ZealotAiur', 'Dragoon', 'ImmortalAiur'), ('ZealotPurifier', 'StalkerPurifier', 'SentryPurifier'),
                                ('ZealotShakuras', 'StalkerShakuras', 'DarkTemplarShakuras')]):
    R += [(f'gf_rmSupSpawn(a, "{a}", 3, p, 0);', f'gf_rmSupSpawn(a, "{a}", 4, p, 0);', 1),
          (f'gf_rmSupSpawn(a, "{b}", 2, p, 3);', f'gf_rmSupSpawn(a, "{b}", 3, p, 4);', 1),
          (f'gf_rmSupSpawn(a, "{c}", 1, p, 5);', f'gf_rmSupSpawn(a, "{c}", 1, p, 7);', 1)]
STR = [('광전사 3·용기병 2·불멸자 1', '광전사 4·용기병 3·불멸자 1'), ('파수병 3·선동자 2·동력기 1', '파수병 4·선동자 3·동력기 1'),
       ('백인대장 3·네라짐 추적자 2', '백인대장 4·네라짐 추적자 3'),
       ('warps in 3 Zealots, 2 Dragoons', 'warps in 4 Zealots, 3 Dragoons'), ('warps in 3 Sentinels, 2 Instigators', 'warps in 4 Sentinels, 3 Instigators'),
       ('warps in 3 Centurions, 2 Nerazim Stalkers', 'warps in 4 Centurions, 3 Nerazim Stalkers')]
def build(src, out):
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        s = z.read(SC).decode('utf-8')
        for a, b, n in R:
            assert s.count(a) == n, a
            s = s.replace(a, b)
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW), SC: s.encode('utf-8')}
        for l in LOCS:
            f = M + l + '.sc2data/localizeddata/gamestrings.txt'
            t = z.read(f).decode('utf-8'); hit = 0
            for a, b in STR:
                if a in t: t = t.replace(a, b); hit += 1
            assert hit == (6 if l == 'kokr' else 3), (l, hit)
            rep[f] = t.encode('utf-8')
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as w:
            for i in z.infolist(): w.writestr(i, rep.get(i.filename, z.read(i.filename)))
    with zipfile.ZipFile(out) as w: assert w.testzip() is None
if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
