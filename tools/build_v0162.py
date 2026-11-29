#!/usr/bin/env python3
"""0.16.1 -> 0.16.2 (TZeratul01): 선동자(StalkerPurifier) 재구축(자가 수복) 패시브 — 피해 없이 5초 뒤 초당 생명력 5
(칼달리스 0.13.1과 같음, 시험값); 땅무지 숙주 땅무지 소환(DehakaSpawnCreeperTargeted) 재사용 대기 30 -> 10초 (사용자 2026-11-28).
Usage: build_v0162.py <0.16.1 zip> <out>"""
import copy, sys, zipfile
from pathlib import Path
OLD, NEW = b'version=0.16.1', b'version=0.16.2'
M = 'TZeratul01.SC2Map/'
G = M + 'base.sc2data/gamedata/'
LOC = ['kokr', 'enus', 'dede', 'eses', 'esmx', 'frfr', 'itit', 'plpl', 'ptbr', 'ruru', 'zhcn', 'zhtw']
NAME = '재구축 /// Reconstruction'
TIP = ('피해를 받지 않고 5초가 지나면 초당 생명력을 5씩 회복합니다. /// '
       'After 5 seconds without taking damage, regenerates 5 life per second.')


def one(t, a, b):
    assert t.count(a) == 1, a
    return t.replace(a, b)


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        u = z.read(G + 'unitdata.xml').decode('utf-8')
        i = u.index('<CUnit id="StalkerPurifier"'); j = u.index('</CUnit>', i)
        blk = u[i:j]; assert 'LifeRegen' not in blk and 'RM16_InstigatorRegen' not in blk
        blk = one(blk, '<Description value="Button/Tooltip/StalkerPurifier" />',
                  '<Description value="Button/Tooltip/StalkerPurifier" />\n        <LifeRegenRate value="5" />\n        <LifeRegenDelay value="5" />')
        blk = one(blk, '<LayoutButtons index="6" Face="StalkerBlinkMultiple" AbilCmd="BlinkMultiple,Execute" />',
                  '<LayoutButtons index="6" Face="StalkerBlinkMultiple" AbilCmd="BlinkMultiple,Execute" />\n'
                  '            <LayoutButtons Face="RM16_InstigatorRegen" Type="Passive" Row="2" Column="2" />')
        rep[G + 'unitdata.xml'] = (u[:i] + blk + u[j:]).encode('utf-8')
        a = z.read(G + 'abildata.xml').decode('utf-8')
        i = a.index('<CAbilEffectTarget id="DehakaSpawnCreeperTargeted">'); j = a.index('</CAbilEffectTarget>', i)
        assert a.count('id="DehakaSpawnCreeperTargeted"') == 1
        rep[G + 'abildata.xml'] = (a[:i] + one(a[i:j], '<Cooldown TimeUse="30" />', '<Cooldown TimeUse="10" />') + a[j:]).encode('utf-8')
        bt = z.read(G + 'buttondata.xml').decode('utf-8'); assert 'RM16_InstigatorRegen' not in bt
        k = bt.index('</Catalog>')
        rep[G + 'buttondata.xml'] = (bt[:k] + '    <CButton id="RM16_InstigatorRegen">\n'
            '        <Icon value="Assets\\Textures\\BTN-Ability-Protoss-Reconstruction.dds" />\n'
            '        <Name value="Button/Name/RM16_InstigatorRegen" />\n        <Tooltip value="Button/Tooltip/RM16_InstigatorRegen" />\n'
            '    </CButton>\n' + bt[k:]).encode('utf-8')
        for loc in LOC:
            p = M + f'{loc}.sc2data/localizeddata/'
            def en(s): return s if loc == 'kokr' else s.split(' /// ', 1)[1]
            s = z.read(p + 'gamestrings.txt').decode('utf-8').rstrip('\n')
            s += f'\nButton/Name/RM16_InstigatorRegen={en(NAME)}\nButton/Tooltip/RM16_InstigatorRegen={en(TIP)}\n'
            rep[p + 'gamestrings.txt'] = s.encode('utf-8')
            h = z.read(p + 'gamehotkeys.txt').decode('utf-8').rstrip('\n')
            rep[p + 'gamehotkeys.txt'] = (h + '\nButton/Hotkey/RM16_InstigatorRegen=R\n').encode('utf-8')
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist(): w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out)


if __name__ == '__main__': build(*sys.argv[1:])
