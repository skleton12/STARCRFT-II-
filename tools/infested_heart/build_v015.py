#!/usr/bin/env python3
"""감염된 심장 0.1.5 — 기술실은 기술실 모습, 효과만 기술 반응로.

사용자 지시 (2026-12-13): "기술실인데 효과는 기술반응로"
  0.1.4는 자날 기술 반응로(BarracksTechReactor)를 이름만 '기술실'로 붙여 겉모습·아이콘이 기술 반응로였다.
  이 맵에서만 BarracksTechReactor의 액터를 기술실 모델(TechLab·TechLabBuild·TechLabPlacement·TechLabDeath)과
  기술실 아이콘으로 덮는다. 유닛 데이터(두 개씩 동시 생산, 비용·시간)는 그대로.

사용: python3 tools/infested_heart/build_v015.py <0.1.4 zip> <출력 zip>
"""
import os, re, shutil, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_v011 as v011

OLD, NEW = '0.1.4', '0.1.5'
MAP = v011.MAP
ICON = 'Assets\\Textures\\btn-building-terran-techlab.dds'

ACTORS = f'''    <CActorUnit id="BarracksTechReactor">
        <Model value="TechLab"/>
        <BuildModel value="TechLab"/>
        <PlacementModel value="TechLabPlacement"/>
        <DeathArray index="Normal" ModelLink="TechLabDeath" SoundLink="TechLab_Explode"/>
        <UnitIcon value="{ICON}"/>
        <HeroIcon value="{ICON}"/>
    </CActorUnit>
    <CActorModel id="BarracksTechReactorBuild">
        <Model value="TechLabBuild"/>
    </CActorModel>
'''


def once(text, old, new):
    assert text.count(old) == 1, (old[:80], text.count(old))
    return text.replace(old, new)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out = sys.argv[1], sys.argv[2]
    stage = tempfile.mkdtemp()
    with zipfile.ZipFile(src) as z:
        z.extractall(stage)
    meta = os.path.join(stage, 'metadata.txt')
    m = once(open(meta, encoding='utf-8').read(), f'version={OLD}\n', f'version={NEW}\n')
    with open(meta, 'w', encoding='utf-8', newline='\n') as f:
        f.write(m)
    gd = os.path.join(stage, MAP, 'base.sc2data', 'gamedata')
    v011.add_catalog(os.path.join(gd, 'actordata.xml'), ACTORS)
    p = os.path.join(gd, 'buttondata.xml')
    t = open(p, encoding='utf-8').read()
    b = re.search(r'<CButton id="IH_TechLab">.*?</CButton>', t, re.S).group(0)
    b2 = b.replace('btn-building-terran-techreactor.dds', 'btn-building-terran-techlab.dds')
    assert b2.count('techlab.dds') == 2
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t.replace(b, b2))
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(meta, 'metadata.txt')
        for base, _, files in os.walk(os.path.join(stage, MAP)):
            for fn in sorted(files):
                q = os.path.join(base, fn)
                z.write(q, os.path.relpath(q, stage))
    shutil.rmtree(stage)
    print(out)


if __name__ == '__main__':
    main()
