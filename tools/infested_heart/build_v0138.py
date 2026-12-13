#!/usr/bin/env python3
"""0.1.37 → 0.1.38 (사용자 보고 2026-12-13): 영웅 영어 이름이 이상함("언클린 원"이어야), 그림이 하트로 나와 공업·방업이 안 보임.

- 영어 이름 The Defiled One → The Unclean One (한국어 '불결한 존재' 유지).
- 영웅 액터에 감염충 아이콘·와이어프레임·갑피 아이콘을 넣는다 (없어서 기본 아이콘이 나옴).
- 저그 지상 갑피 업그레이드 1~3단계가 영웅에게도 적용되고 아이콘이 바뀌게 한다 (원작 감염충과 같은 +1/단계).
사용: python3 tools/infested_heart/build_v0138.py <0.1.37 zip> <출력 zip>
"""
import sys
from zipfile import ZIP_DEFLATED, ZipFile

MAP = "zlab01.SC2Map/"
GD = MAP + "base.sc2data/gamedata/"
ACTOR_OLD = '        <PortraitModel value="InfestorPortrait" />\n'
ACTOR_NEW = ACTOR_OLD + """        <UnitIcon value="Assets\\Textures\\btn-unit-zerg-infestor.dds"/>
        <HeroIcon value="Assets\\Textures\\btn-unit-zerg-infestor.dds"/>
        <Wireframe><Image value="Assets\\Textures\\Wireframe-Zerg-Infestor.dds"/></Wireframe>
        <GroupIcon><Image value="Assets\\Textures\\Wireframe-Zerg-Infestor.dds"/></GroupIcon>
        <LifeArmorIcon value="Assets\\Textures\\btn-upgrade-zerg-groundcarapace-level0.dds"/>
"""


def upgrades():
    out = ""
    for lv in (1, 2, 3):
        icon = f"Assets\\Textures\\btn-upgrade-zerg-groundcarapace-level{lv}.dds"
        out += f"""    <CUpgrade id="ZergGroundArmorsLevel{lv}">
        <EffectArray Reference="Unit,IH_DefiledOne,LifeArmor" Value="1"/>
        <EffectArray Reference="Unit,IH_DefiledOne,LifeArmorLevel" Value="1"/>
        <EffectArray Operation="Set" Reference="Actor,IH_DefiledOne,LifeArmorIcon" Value="{icon}"/>
        <AffectedUnitArray value="IH_DefiledOne"/>
    </CUpgrade>
"""
    return out


def main(src, out):
    with ZipFile(src) as z:
        files = {n: z.read(n) for n in z.namelist()}
    t = files["metadata.txt"].decode()
    assert "version=0.1.37" in t
    files["metadata.txt"] = t.replace("version=0.1.37", "version=0.1.38").encode()
    a = files[GD + "actordata.xml"].decode("utf-8")
    i = a.index('<CActorUnit id="IH_DefiledOne"')
    j = a.index("</CActorUnit>", i)
    seg = a[i:j]
    assert seg.count(ACTOR_OLD) == 1
    files[GD + "actordata.xml"] = (a[:i] + seg.replace(ACTOR_OLD, ACTOR_NEW) + a[j:]).encode("utf-8")
    path = GD + "upgradedata.xml"
    cur = files[path].decode("utf-8") if path in files else '<?xml version="1.0" encoding="utf-8"?>\n<Catalog>\n</Catalog>\n'
    k = cur.rindex("</Catalog>")
    files[path] = (cur[:k] + upgrades() + cur[k:]).encode("utf-8")
    for n in list(files):
        if n.endswith("localizeddata/gamestrings.txt"):
            g = files[n].decode("utf-8-sig")
            assert "The Defiled One" in g, n
            files[n] = g.replace("The Defiled One", "The Unclean One").encode("utf-8-sig")
    with ZipFile(out, "w", ZIP_DEFLATED) as o:
        for n, d in files.items():
            o.writestr(n, d)
    print("0.1.38 완료")


if __name__ == "__main__":
    main(*sys.argv[1:3])
