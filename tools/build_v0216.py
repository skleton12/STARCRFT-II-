#!/usr/bin/env python3
"""0.20.15 -> 0.20.16: 협동전 연구·연구실 연구 하위 메뉴를 연구 뒤에도 열어 둠 (사용자 2026-12-06 "업그레이드 선택하면 1페이지로 넘어가는거", "다른 모드도 어떻게 적용되있는지 봐봐").

참고 모드 Legacy of Purifier(Purifier.SC2Mod UnitData)는 하위 메뉴 버튼(Type=Submenu)에 SubmenuIsSticky=1을 붙여
명령을 내린 뒤에도 그 카드를 열어 둔다 (파일은 가져오지 않고 방식만 참고). 모든 맵 unitdata.xml의 모드 하위 메뉴 버튼
(RMC1 협동전 연구·RMC2 군수 공장 협동전·RML1 연구실 연구)에 같은 필드를 자식 요소로 붙인다 (블리자드 협동전 데하카 학습 메뉴와 같은 표기, 코덱스 검토). Game not run.
Usage: python3 tools/build_v0216.py <0.20.15 zip> <new output zip>
"""
import re, sys, zipfile

OLD, NEW = b'version=0.20.15', b'version=0.20.16'
PAT = re.compile(rb'<LayoutButtons\b(?=[^>]*Type="Submenu")(?=[^>]*SubmenuCardId="RM[A-Z0-9_]+")(?![^>]*SubmenuIsSticky)([^>]*?)\s*/>')


def build(src, out):
    maps = btn = 0
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zo:
        for info in zi.infolist():
            d = zi.read(info); f = info.filename
            if f.lower().endswith('metadata.txt'):
                assert OLD in d; d = d.replace(OLD, NEW)
            elif f.endswith('gamedata/unitdata.xml'):
                d, k = PAT.subn(lambda m: b'<LayoutButtons' + m.group(1) + b'><SubmenuIsSticky value="1"/></LayoutButtons>', d)
                if k:
                    maps += 1; btn += k
            zo.writestr(info, d)
    assert maps >= 10, maps
    print('maps', maps, 'buttons', btn)


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
