#!/usr/bin/env python3
"""0.24.2 -> 0.24.3: 적 본진 수비대 강화 (사용자 2026-12-07 "적 방어병력이 적음 방어 병력").

0.12.14 적 본진 수비대(7-1 적, 본진 있는 최대 3명): 상한 10/12/18/24 -> 16/20/28/36, 보충 시작 모드 시작 3분 -> 2분,
보충 간격 60 -> 30초. 모두 시험값. Game not run.

Usage: python3 tools/build_v0_24_3.py <0.24.2 zip> <new output zip>
"""
import argparse, zipfile

OLD, NEW = b'version=0.24.2', b'version=0.24.3'
REPS = [
    ('return libNtve_gf_DifficultyValueInt(10, 12, 18, 24);', 'return libNtve_gf_DifficultyValueInt(16, 20, 28, 36);'),
    ('gv_rmRampT0) < 180.0) { return true; }\n    for (p = 2; p <= 15; p += 1) {\n        if (!gv_rmEHOn[p] || used >= gv_rmGuardMaxPlayers)',
     'gv_rmRampT0) < 120.0) { return true; }\n    for (p = 2; p <= 15; p += 1) {\n        if (!gv_rmEHOn[p] || used >= gv_rmGuardMaxPlayers)'),
    ('TriggerAddEventTimePeriodic(TriggerCreate("gt_rmGuardTop_Func"), 60.0, c_timeGame);',
     'TriggerAddEventTimePeriodic(TriggerCreate("gt_rmGuardTop_Func"), 30.0, c_timeGame);'),
]


def patch(s, name):
    if REPS[0][0] not in s:
        return s, False
    crlf = '\r\n' in s
    if crlf:
        s = s.replace('\r\n', '\n')
    for a, b in REPS:
        assert s.count(a) == 1, (name, a[:40])
        s = s.replace(a, b)
    s = s.replace('keeps a home guard (script controlled', 'keeps a home guard (0.24.3: cap 16/20/28/36, from 2 min every 30 s; script controlled')
    if crlf:
        s = s.replace('\n', '\r\n')
    return s, True


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('dst'); a = ap.parse_args()
    n = 0
    with zipfile.ZipFile(a.src) as zi, zipfile.ZipFile(a.dst, 'w', zipfile.ZIP_DEFLATED) as zo:
        for info in zi.infolist():
            data = zi.read(info)
            if info.filename == 'metadata.txt':
                assert OLD in data; data = data.replace(OLD, NEW)
            elif info.filename.endswith('mapscript.galaxy'):
                bom = data.startswith(b'\xef\xbb\xbf')
                s, ok = patch(data.decode('utf-8-sig'), info.filename.split('/')[0])
                if ok:
                    n += 1; data = (b'\xef\xbb\xbf' if bom else b'') + s.encode('utf-8')
            zi_info = zipfile.ZipInfo(info.filename, info.date_time)
            zi_info.external_attr = 0o644 << 16; zi_info.compress_type = zipfile.ZIP_DEFLATED
            zo.writestr(zi_info, data)
    print('maps', n); assert n == 16, n


if __name__ == '__main__':
    main()
