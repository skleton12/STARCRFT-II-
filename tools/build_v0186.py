#!/usr/bin/env python3
"""0.18.5 -> 0.18.6 (TZeratul02·TZeratul03): 암흑 집정관 목소리 (사용자 2026-12-01 "다크아칸 목소리 안나옴").
- 협동전 제라툴 암흑 집정관(ZeratulDarkArchon)·세르다스(ZeratulHeroDarkArchon) 액터는 대사 칸이 비어 기본값 ##unitName##_What 등
  (ZeratulDarkArchon_What…)을 찾는데, 그런 소리는 어떤 데이터에도 없다(협동전 전용 소리 정의는 우리 자료에 없음).
- 두 맵은 공허 캠페인 층을 불러오므로(0.17.8) 공허 캠페인 암흑 집정관 대사(DarkArchon_What/Yes/Attack/Pissed/Ready/Help)를 두 액터에 직접 연결.
  정신 제어 시전 음성도 실제 능력(ZeratulDarkArchonMindControl)에 연결(코덱스 검토).
  세르다스 전용 대사는 자료에 없어 같은 암흑 집정관 대사를 씀.
Usage: build_v0186.py <0.18.5 zip> <out>"""
import re, sys, zipfile
OLD, NEW = b'version=0.18.5', b'version=0.18.6'
MAPS = ['TZeratul02.SC2Map/', 'TZeratul03.SC2Map/']
SND = ''.join(f'        <SoundArray index="{k}" value="DarkArchon_{k}" />\n' for k in ['What', 'Yes', 'Attack', 'Pissed', 'Ready', 'Help'])
def fix(t):
    nl = '\r\n' if '\r\n' in t else '\n'
    for aid in ['ZeratulDarkArchon', 'ZeratulHeroDarkArchon']:
        a = t.index(f'<CActorUnit id="{aid}"'); b = t.index('</CActorUnit>', a)
        blk = t[a:b]
        assert 'SoundArray index="What"' not in blk, aid
        old = '<SoundArray index="Birth" value="" />' + nl
        assert blk.count(old) == 1, aid
        blk = blk.replace(old, old + SND.replace('\n', nl))
        mc = 'AbilCmd="DarkArchonMindControl,Execute"'
        assert blk.count(mc) == 1, aid
        blk = blk.replace(mc, 'AbilCmd="ZeratulDarkArchonMindControl,Execute"')
        t = t[:a] + blk + t[b:]
    return t
def build(src, out):
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        for m in MAPS:
            f = m + 'base.sc2data/gamedata/actordata.xml'
            rep[f] = fix(z.read(f).decode('utf-8')).encode('utf-8')
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as w:
            for i in z.infolist(): w.writestr(i, rep.get(i.filename, z.read(i.filename)))
    with zipfile.ZipFile(out) as w: assert w.testzip() is None
if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
