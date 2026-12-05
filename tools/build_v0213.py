#!/usr/bin/env python3
"""0.20.12 -> 0.20.13: 히페리온 무기고 '고급 건설'(AdvancedConstruction) 구매가 미션에서 확실히 켜지게 (사용자 2026-12-05 "이거 무기고 업글되있는데 건설 않되는것 같음 파악").

고급 건설 = SCV 여러 기가 짓는 중인 건물 하나를 같이 지음(최대 10, 다른 SCV로 짓는 중 건물 오른쪽 클릭).
데이터(업그레이드·BuildInProgress)는 맵이 바꾸지 않아 원작 그대로. 캠페인 구매가 미션 플레이어에게 업그레이드로
들어오는지 확인할 수 없어, SCV 기지가 있는 14개 미션 맵 스크립트가 1초마다 구매 상태(libCamp StoryTechSCVAdvancedConstruction = 구매됨)를
보고 업그레이드가 없으면 한 번 준다(이미 있으면 아무것도 안 함). 허브(TStory01)는 제외.
Game not run. Usage: python3 tools/build_v0213.py <0.20.12 zip> <new output zip>
"""
import sys, zipfile

OLD, NEW = b'version=0.20.12', b'version=0.20.13'
FUNC = ('bool gt_rmAdvCon_Func (bool testConds, bool runActions) {\n'
        '    while (true) {\n'
        '        if (libCamp_gf_StoryTechStateCheck(libCamp_ge_StoryTech_StoryTechSCVAdvancedConstruction, libCamp_ge_StoryTechStates_TechPurchased) '
        '&& TechTreeUpgradeCount(1, "AdvancedConstruction", c_techCountQueuedOrBetter) == 0) {\n'
        '            TechTreeUpgradeAddLevel(1, "AdvancedConstruction", 1);\n'
        '        }\n'
        '        Wait(1.0, c_timeGame);\n'
        '    }\n'
        '    return true;\n'
        '}\n\n')
DEF = 'void gf_rmFreeMercContracts () {'
CALL = 'gf_rmFreeMercContracts();'


def fix(t):
    eol = '\r\n' if '\r\n' in t else '\n'
    assert t.count(DEF) == 1 and 'gt_rmAdvCon_Func' not in t
    t = t.replace(DEF, FUNC.replace('\n', eol) + DEF)
    i = t.index(CALL); s = t.rindex(eol, 0, i) + len(eol); ind = t[s:i]
    j = i + len(CALL)
    return t[:j] + eol + ind + 'TriggerExecute(TriggerCreate("gt_rmAdvCon_Func"), false, false);' + t[j:]


def build(src, out):
    n = 0
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zo:
        for info in zi.infolist():
            d = zi.read(info); f = info.filename
            if f.lower().endswith('metadata.txt'):
                assert OLD in d; d = d.replace(OLD, NEW)
            elif f.endswith('mapscript.galaxy') and 'TStory01' not in f and CALL.encode() in d:
                d = fix(d.decode('utf-8')).encode('utf-8'); n += 1
            zo.writestr(info, d)
    assert n == 14, n
    print('maps', n)


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
