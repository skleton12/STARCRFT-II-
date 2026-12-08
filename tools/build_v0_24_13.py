#!/usr/bin/env python3
"""0.24.13: 탈다림 수비대 크게, 탈다림 공격대 작게 (시험값).

사용자: "탈다림 병력 조금 늘려줘 내 동맹이 병력이 많아서 공격병력은 적어도 되는데 방어는 엄청 많아야할듯".
탈다림 맵 5개: 프로토스(탈다림) 적의 본진 수비대 상한 16/20/28/36 -> 28/36/48/60 (모선 자리 포함),
다른 종족 적은 그대로. 20초 공격대는 한 번에 2/3/4/5 -> 1/2/2/3, 동시 20/25/30/40 -> 10/12/15/20.
"""
import argparse, re, zipfile
from pathlib import Path

TAL = ['TTychus01', 'TTosh02', 'TTychus02', 'TTychus04', 'TTychus05']
OLD, NEW = b'0.24.12', b'0.24.13'
CAP_FN = '''
// 0.24.13 (user 2026-12-08): Tal'darim (Protoss) garrisons much bigger, other races keep gf_rmGuardCap (trial).
int gf_rmTalCap (int p) {
    if (PlayerRace(p) == "Prot") { return libNtve_gf_DifficultyValueInt(28, 36, 48, 60); }
    return gf_rmGuardCap();
}
'''


def sub1(s, a, b, m):
    if a in s:
        assert s.count(a) == 1, (m, a); return s.replace(a, b)
    a2, b2 = a.replace('\n', '\r\n'), b.replace('\n', '\r\n')
    assert s.count(a2) == 1, (m, a); return s.replace(a2, b2)


def patch(files):
    ch = []
    for m in TAL:
        k = f'{m}.SC2Map/mapscript.galaxy'
        s = files[k].decode('utf-8')
        anchor = 'point gf_rmGuardPt (int p, unit h) {'
        assert s.count(anchor) == 1, m
        s = s.replace(anchor, CAP_FN.lstrip('\n') + '\n' + anchor)
        s = sub1(s, 'k < gf_rmGuardCap() - gf_rmMomSlot(p); k += 1)', 'k < gf_rmTalCap(p) - gf_rmMomSlot(p); k += 1)', m)
        s = sub1(s, 'int gf_rmAtkCap () { return libNtve_gf_DifficultyValueInt(20, 25, 30, 40); }',
                 'int gf_rmAtkCap () { return libNtve_gf_DifficultyValueInt(10, 12, 15, 20); }', m)
        s = sub1(s, 'IntToFixed(libNtve_gf_DifficultyValueInt(2, 3, 4, 5)) * gf_rmWaveRamp()',
                 'IntToFixed(libNtve_gf_DifficultyValueInt(1, 2, 2, 3)) * gf_rmWaveRamp()', m)
        files[k] = s.encode('utf-8'); ch.append(k)
    return ch


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src', type=Path); ap.add_argument('dst', type=Path); a = ap.parse_args()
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
