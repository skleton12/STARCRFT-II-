#!/usr/bin/env python3
"""0.16.2 -> 0.16.3 (TZeratul01): 깊은 땅굴 오류 구·땅무지 숙주 단축키 (사용자 2026-11-29 "터널팔때 오류구", "땅무지 숙주 키설정 어디감").
(1) 깊은 땅굴이 만드는 착지 표식 유닛 DehakaPlacement의 액터(협동전 DehakaDeepTunnelPlacement, 모델 Invisible)가 빠져 있었다 -> 추가.
(2) 깊은 땅굴 재사용 대기 60 -> 10초 (사용자 "땅굴 10초로", 시험값).
(3) 맵에 옮긴 땅무지 숙주 버튼(땅무지 소환·잠복·잠복 해제)에 단축키가 없었다 -> C·R·R (군심 땅무지 숙주와 같은 자리).
Usage: build_v0163.py <0.16.2 zip> <out>"""
import copy, sys, zipfile
from pathlib import Path
OLD, NEW = b'version=0.16.2', b'version=0.16.3'
M = 'TZeratul01.SC2Map/'
G = M + 'base.sc2data/gamedata/'
LOC = ['kokr', 'enus', 'dede', 'eses', 'esmx', 'frfr', 'itit', 'plpl', 'ptbr', 'ruru', 'zhcn', 'zhtw']
ACTOR = ('    <CActorUnit id="DehakaDeepTunnelPlacement" parent="GenericUnitMinimal" unitName="DehakaPlacement">\n'
         '        <Model value="Invisible" />\n        <UnitFlags index="ShowBlobShadow" value="0" />\n    </CActorUnit>\n')
HOT = {'DehakaSpawnLocustsBomb': 'C', 'SwarmHostBurrowDown': 'R', 'SwarmHostBurrowUp': 'R'}


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        a = z.read(G + 'actordata.xml').decode('utf-8')
        assert 'unitName="DehakaPlacement"' not in a and 'id="DehakaDeepTunnelPlacement"' not in a
        k = a.rindex('</Catalog>'); rep[G + 'actordata.xml'] = (a[:k] + ACTOR + a[k:]).encode('utf-8')
        ab = z.read(G + 'abildata.xml').decode('utf-8'); assert ab.count('id="DehakaDeepTunnel"') == 1
        i = ab.index('<CAbilEffectTarget id="DehakaDeepTunnel">'); j = ab.index('</CAbilEffectTarget>', i)
        seg = ab[i:j]; assert seg.count('<Cooldown TimeUse="60" />') == 1
        rep[G + 'abildata.xml'] = (ab[:i] + seg.replace('<Cooldown TimeUse="60" />', '<Cooldown TimeUse="10" />') + ab[j:]).encode('utf-8')
        for loc in LOC:
            p = M + f'{loc}.sc2data/localizeddata/gamehotkeys.txt'
            h = z.read(p).decode('utf-8')
            for b in HOT: assert f'Button/Hotkey/{b}=' not in h
            rep[p] = (h.rstrip('\n') + '\n' + ''.join(f'Button/Hotkey/{b}={v}\n' for b, v in HOT.items())).encode('utf-8')
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist(): w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out)


if __name__ == '__main__': build(*sys.argv[1:])
