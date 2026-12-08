#!/usr/bin/env python3
"""0.24.9 -> 0.24.10: Purifier Conclave Time Acceleration (RM9_Chrono) 100% -> 200% faster.

User 2026-12-08: "연구속도 부스트 했는데 좀 느림 200%로 바꾸자". TimeScale 2 -> 3 (structure works 3x speed,
i.e. +200%), tooltips 100% -> 200% in all 12 locales. Duration 30 s / cooldown 10 s unchanged. Trial value.
"""
import argparse, re, zipfile
from pathlib import Path
import xml.etree.ElementTree as E

OLD, NEW = b'version=0.24.9', b'version=0.24.10'


def beh(t):
    i = t.index('<CBehaviorBuff id="RM9_Chrono">'); j = t.index('</CBehaviorBuff>', i)
    blk = t[i:j]; old = '<Modification TimeScale="2" />'; assert blk.count(old) == 1
    return t[:i] + blk.replace(old, '<Modification TimeScale="3" />') + t[j:]


def strs(t):
    out, n = [], 0
    for ln in t.split('\n'):
        if ln.startswith(('Button/Tooltip/RM9_Chrono=', 'Behavior/Tooltip/RM9_Chrono=')):
            new = ln.replace('100%', '200%'); n += new != ln; ln = new
        out.append(ln)
    assert n == 2, n
    return '\n'.join(out)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src', type=Path); ap.add_argument('dst', type=Path)
    a = ap.parse_args()
    if a.dst.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(a.src) as zi:
        files = {i.filename: zi.read(i) for i in zi.infolist()}; order = [i.filename for i in zi.infolist()]; dates = {i.filename: i.date_time for i in zi.infolist()}
    assert OLD in files['metadata.txt']; files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
    maps = sorted({n.split('/')[0] for n in files if n.endswith('gamedata/behaviordata.xml')
                   and b'<CBehaviorBuff id="RM9_Chrono">' in files[n]})
    assert len(maps) == 15, maps
    for m in maps:
        b = f'{m}/base.sc2data/gamedata/behaviordata.xml'
        files[b] = beh(files[b].decode('utf-8')).encode('utf-8'); E.fromstring(files[b])
        for n in [n for n in files if n.startswith(m + '/') and n.endswith('localizeddata/gamestrings.txt')]:
            files[n] = strs(files[n].decode('utf-8-sig')).encode('utf-8-sig' if files[n].startswith(b'\xef\xbb\xbf') else 'utf-8')
    with zipfile.ZipFile(a.dst, 'x', zipfile.ZIP_DEFLATED) as zo:
        for name in order:
            z = zipfile.ZipInfo(name, dates[name]); z.external_attr = 0o644 << 16; z.compress_type = zipfile.ZIP_DEFLATED
            zo.writestr(z, files[name])
    print(a.dst, maps)


if __name__ == '__main__':
    main()
