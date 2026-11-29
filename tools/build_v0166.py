#!/usr/bin/env python3
"""0.16.5 -> 0.16.6 (TZeratul01): 그림자 베기 동작·칼날 이펙트·피해 정리 (사용자 2026-11-29 "그림자베기 뭔가 이상함" → 동작 어색·칼날 이펙트 이상·피해 이상).
- 능력이 탐색 효과를 바로 부르던 것을 협동전 원본(ZeratulShadowCleaveSet)처럼 효과 묶음 RM16_CleaveSet(TargetLocationType=Point)을 거쳐 부른다
  -> 탐색 중심·칼날 이펙트 위치가 원본과 같은 '시전 지점' 기준이 된다. Effect 배열 index 0 명시.
- 피해 효과의 ResponseFlags Acquire 제거(원본에 없음).
- 칼날 이펙트를 제라툴 위치·방향에 붙임(캠페인 점멸과 같은 At Source + Host _Selectable + SOpAttachOriginStationary SOpForwardZeratul, 코덱스 제안).
- 시전 동작: 점멸용 'Spell Attack,03'(앞으로 찌르는 동작) 대신 제라툴 기본 공격 휘두르기 'Attack'.
Usage: build_v0166.py <0.16.5 zip> <out>"""
import copy, sys, zipfile
from pathlib import Path
OLD, NEW = b'version=0.16.5', b'version=0.16.6'
G = 'TZeratul01.SC2Map/base.sc2data/gamedata/'
REPL = {
 'abildata.xml': [('<Effect value="RM16_CleaveSearch" />', '<Effect index="0" value="RM16_CleaveSet" />')],
 'effectdata.xml': [
  ('<Amount value="100" />\n        <ResponseFlags index="Acquire" value="1" />\n', '<Amount value="100" />\n'),
  ('    <CEffectEnumArea id="RM16_CleaveSearch">',
   '    <CEffectSet id="RM16_CleaveSet">\n        <EditorCategories value="Race:Protoss" />\n        <EffectArray value="RM16_CleaveSearch" />\n'
   '        <TargetLocationType value="Point" />\n    </CEffectSet>\n    <CEffectEnumArea id="RM16_CleaveSearch">')],
 'actordata.xml': [('<On Terms="Abil.RM16_ShadowCleave.SourceCastStart" Send="AnimPlay Spell Attack,03 NonLooping" />',
                    '<On Terms="Abil.RM16_ShadowCleave.SourceCastStart" Send="AnimPlay Spell Attack NonLooping" />'),
                   ('        <On Terms="Effect.RM16_CleaveSearch.Start" Send="Create" />\n        <HostForProps Subject="_Selectable" />\n',
                    '        <On Terms="Effect.RM16_CleaveSearch.Start; At Source" Send="Create" />\n        <HostForProps Subject="_Selectable" />\n'
                    '        <Host Subject="_Selectable" />\n        <HostSiteOps Ops="SOpAttachOriginStationary SOpForwardZeratul" />\n')],
}


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        for f, pairs in REPL.items():
            t = z.read(G + f).decode('utf-8')
            for a, b in pairs:
                assert t.count(a) == 1, (f, a[:60]); t = t.replace(a, b)
            rep[G + f] = t.encode('utf-8')
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist(): w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out)


if __name__ == '__main__': build(*sys.argv[1:])
