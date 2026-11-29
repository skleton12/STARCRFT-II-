#!/usr/bin/env python3
"""0.17.3 -> 0.17.4 (TZeratul02): 제련소·황혼 의회·기사단 기록보관소·우주관문·함대 신호소·수정탑 = 이한리 스킨 (사용자 2026-11-29
"황혼 의회랑 연구하는거랑 이거 건물 안봐꼈는데 없는거임 없으면 그냥 네라짐 건물로 대체해" -> 협동전 제라툴·네라짐 외형이 데이터에 없어 선택 "이한리 스킨").
- 플레이어 1 소유만 RM17_Skin 표식 + 액터 ModelSwap <건물>_Ihanrii (자날 전쟁 상자 6시즌 모델, 경로를 맵에 직접 적음).
Usage: build_v0174.py <0.17.3 zip> <out>"""
import copy, sys, zipfile
from pathlib import Path
OLD, NEW = b'version=0.17.3', b'version=0.17.4'
G = 'TZeratul02.SC2Map/'
REPL = {
 'base.sc2data/gamedata/modeldata.xml': [('</Catalog>', '    <CModel id="Forge_Ihanrii" parent="ForgeBase">\n        <Model value="Assets\\Buildings\\Protoss\\Forge_Ihanrii\\Forge_Ihanrii.m3" />\n    </CModel>\n    <CModel id="TwilightCouncil_Ihanrii" parent="TwilightCouncilBase">\n        <Model value="Assets\\Buildings\\Protoss\\TwilightCouncil_Ihanrii\\TwilightCouncil_Ihanrii.m3" />\n    </CModel>\n    <CModel id="TemplarArchive_Ihanrii" parent="TemplarArchiveBase">\n        <Model value="Assets\\Buildings\\Protoss\\TemplarArchive_Ihanrii\\TemplarArchive_Ihanrii.m3" />\n    </CModel>\n    <CModel id="Stargate_Ihanrii" parent="StargateBase">\n        <Model value="Assets\\Buildings\\Protoss\\Stargate_Ihanrii\\Stargate_Ihanrii.m3" />\n    </CModel>\n    <CModel id="FleetBeacon_Ihanrii" parent="FleetBeaconBase">\n        <Model value="Assets\\Buildings\\Protoss\\FleetBeacon_Ihanrii\\FleetBeacon_Ihanrii.m3" />\n    </CModel>\n    <CModel id="Pylon_Ihanrii" parent="PylonBase">\n        <Model value="Assets\\Buildings\\Protoss\\Pylon_Ihanrii\\Pylon_Ihanrii.m3" />\n    </CModel>\n</Catalog>')],
 'base.sc2data/gamedata/actordata.xml': [('</Catalog>', '    <CActorUnit id="Forge">\n        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap Forge_Ihanrii" />\n    </CActorUnit>\n    <CActorUnit id="TwilightCouncil">\n        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap TwilightCouncil_Ihanrii" />\n    </CActorUnit>\n    <CActorUnit id="TemplarArchive">\n        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap TemplarArchive_Ihanrii" />\n    </CActorUnit>\n    <CActorUnit id="Stargate">\n        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap Stargate_Ihanrii" />\n    </CActorUnit>\n    <CActorUnit id="FleetBeacon">\n        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap FleetBeacon_Ihanrii" />\n    </CActorUnit>\n    <CActorUnit id="Pylon">\n        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap Pylon_Ihanrii" />\n    </CActorUnit>\n</Catalog>')],
 'mapscript.galaxy': [('|| ty == "Probe")', '|| ty == "Probe" || ty == \"Forge\" || ty == \"TwilightCouncil\" || ty == \"TemplarArchive\" || ty == \"Stargate\" || ty == \"FleetBeacon\" || ty == \"Pylon\")')],
}


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        for f, pairs in REPL.items():
            t = z.read(G + f).decode('utf-8-sig')
            for a, b in pairs:
                if '\r\n' in t: a, b = a.replace('\n', '\r\n'), b.replace('\n', '\r\n')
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
