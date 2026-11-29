#!/usr/bin/env python3
"""0.17.1 -> 0.17.2 (TZeratul02): 탐사정 협동전 제라툴 외형 (사용자 2026-11-29 "프로브랑 파일런 같은 일부것들은 안변했는뎅").
- 플레이어 1 탐사정에 RM17_Skin 표식 + 액터 ModelSwap Probe_Zeratul_COOP (협동전 제라툴 모델, COOP="Zeratul" 자동 경로).
- 수정탑·제련소·황혼 의회·기사단 기록보관소·우주관문·함대 신호소는 협동전 제라툴(수정탑을 안 씀)·공허 네라짐 외형 데이터가 없어 그대로.
Usage: build_v0172.py <0.17.1 zip> <out>"""
import copy, sys, zipfile
from pathlib import Path
OLD, NEW = b'version=0.17.1', b'version=0.17.2'
G = 'TZeratul02.SC2Map/'
REPL = {
 'base.sc2data/gamedata/modeldata.xml': [('</Catalog>', '    <CModel id="Probe_Zeratul_COOP" parent="Unit_COOP" COOP="Zeratul" Race="Protoss" />\n</Catalog>')],
 'base.sc2data/gamedata/actordata.xml': [('</Catalog>', '    <CActorUnit id="Probe">\n        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap Probe_Zeratul_COOP" />\n    </CActorUnit>\n</Catalog>')],
 'mapscript.galaxy': [('ty == "Assimilator" || ty == "VoidRay"', 'ty == "Assimilator" || ty == "VoidRay" || ty == "Probe"')],
}


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        for f, pairs in REPL.items():
            t = z.read(G + f).decode('utf-8-sig')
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
