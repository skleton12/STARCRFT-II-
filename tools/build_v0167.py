#!/usr/bin/env python3
"""0.16.6 -> 0.16.7 (TZeratul01): 선동자 점멸 연출 (사용자 2026-11-29 "선동자 점멸 좀 이상한데").
- 선동자 다중 점멸 효과(VoidStalkerBlinkMultiple)는 공허 캠페인 연출 액터에만 연결돼 있는데 이식 때 빠져,
  점멸할 때 사라지는/나타나는 연출과 소리가 없었다 -> 공허 원본 BlinkMultipleOriginModel/StopModel 액터·모델
  (정화자 점멸 Stalker_Purifier_BlinkOut/In) + 도착 소리(RM16_BlinkMultiSound = 원작 Stalker_Blink) 추가.
- 대사: 액터 SoundArray·CSound는 공허 원본과 같다 (데이터는 정상). 소리 파일이 자날 의존성에서 안 읽히는 것으로 추정 — 미수정.
Usage: build_v0167.py <0.16.6 zip> <out>"""
import copy, sys, zipfile
from pathlib import Path
OLD, NEW = b'version=0.16.6', b'version=0.16.7'
G = 'TZeratul01.SC2Map/base.sc2data/gamedata/'
D = '        <DeathArray index="Normal" ModelLink="StalkerPurifierDeath" SoundLink="" />\n'
ACT = '''    <CActorModel id="BlinkMultipleOriginModel" parent="ModelAnimationStyleOneShot">
        <InheritType value="OneShot" />
        <Inherits index="BaseModelScale" value="1" />
        <Inherits index="Scale" value="1" />
        <On Terms="Effect.VoidStalkerBlinkMultiple.Start; At Source" Send="Create" />
        <Host Subject="_Selectable" />
        <HostSiteOps Ops="SOpAttachOriginStationary" />
    </CActorModel>
    <CActorModel id="BlinkMultipleStopModel" parent="ModelAnimationStyleOneShot">
        <InheritType value="OneShot" />
        <Inherits index="BaseModelScale" value="1" />
        <Inherits index="Scale" value="1" />
        <On Terms="Effect.VoidStalkerBlinkMultiple.Stop; At Source" Send="Create" />
        <Host Subject="_Selectable" />
        <HostSiteOps Ops="SOpAttachOrigin" />
    </CActorModel>
    <CActorSound id="RM16_BlinkMultiSound" parent="SoundOneShot">
        <Sound value="Stalker_Blink" />
        <On Terms="Effect.VoidStalkerBlinkMultiple.Stop; At Source" Send="Create" />
        <Host Subject="_Selectable" />
        <HostSiteOps Ops="SOpAttachOrigin" />
    </CActorSound>
</Catalog>'''
MOD = '''    <CModel id="BlinkMultipleOriginModel" parent="OneShotSpellFX">
        <Model value="Assets\\Effects\\Protoss\\Stalker_Purifier_BlinkOut\\Stalker_Purifier_BlinkOut.m3" />
        <ScaleMax value="0.690000,0.690000,0.690000" />
        <ScaleMin value="0.690000,0.690000,0.690000" />
        <EditorCategories value="Race:Protoss" />
        <SelectionRadius value="0.833200" />
        <ShadowRadius value="0.833200" />
    </CModel>
    <CModel id="BlinkMultipleStopModel" parent="OneShotSpellFX">
        <Model value="Assets\\Effects\\Protoss\\Stalker_Purifier_BlinkIn\\Stalker_Purifier_BlinkIn.m3" />
        <EditorCategories value="Race:Protoss" />
    </CModel>
</Catalog>'''
REPL = {
 'actordata.xml': [('</Catalog>', ACT)],
 'modeldata.xml': [('</Catalog>', MOD)],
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
