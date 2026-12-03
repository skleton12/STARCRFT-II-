#!/usr/bin/env python3
"""0.20.1 -> 0.20.2: 병영 기술 반응로에 모드 연구 버튼 (사용자 2026-12-03 "기술반응로에 업그레이드 없는디").

원인: 모드 미션 연구(RM3_TechResearch: 자극제·전투 방패·충격탄·협동전 페이지 등)를 BarracksTechLab에만 붙이고
BarracksTechReactor(연구실 기술 반응로)에는 붙이지 않았다. 군수 공장·우주공항 기술 반응로는 이미 기술실과 같다.
원작 기술실 연구(BarracksTechLabResearch)는 능력 단위로 막혀 있어 반응로에서도 숨는다.
수정: RM3_TechResearch가 있는 맵마다 BarracksTechLab 첫 정의를 그대로 복사해 BarracksTechReactor로 넣는다
(같은 능력, 같은 첫 화면·협동전 페이지). 원작 반응로 카드의 리퍼 속도 버튼(배열 4번, 0행 2열)은 충격탄 칸과 겹치므로
기술실과 같은 0행 3열로 옮긴다 (배열: TechLab 부모 0 취소·1 건설 취소(TechReactor가 0번만 덮어씀), 반응로 2·3·4 = 전투 방패·자극제·리퍼 속도 — 코덱스 검토).
기술실 동시 연구 2개(0.8.10, RM9_TechLab2)도 병영·군수 공장·우주공항 기술 반응로에 준다 (gt_rm9Lab2, 2~20번 스크립트).
Game not run.

Usage: python3 tools/build_v0202.py <0.20.1 zip> <new output zip>
"""
import argparse, copy, re, sys, zipfile
import xml.etree.ElementTree as E
from pathlib import Path

OLD, NEW = b'version=0.20.1', b'version=0.20.2'
MOVE = '            <LayoutButtons index="4" Row="0" Column="3" />\n'


def patch(t):
    assert '<CUnit id="BarracksTechReactor"' not in t
    m = re.search(r'    <CUnit id="BarracksTechLab">\n.*?\n    </CUnit>\n', t, re.S)
    blk = m.group(0)
    assert blk.count('<CUnit id=') == 1 and 'RM3_TechResearch' in blk
    new = blk.replace('<CUnit id="BarracksTechLab">', '<CUnit id="BarracksTechReactor">', 1)
    new = new.replace('        <CardLayouts index="0">\n', '        <CardLayouts index="0">\n' + MOVE, 1)
    assert MOVE in new
    new = new.replace('    <CUnit id="BarracksTechReactor">\n', '    <!-- 0.20.2: same mod research as the Barracks Tech Lab -->\n    <CUnit id="BarracksTechReactor">\n', 1)
    return t[:m.end()] + new + t[m.end():]


LAB = '    UnitGroupAddUnitGroup(g, UnitGroup("StarportTechLab", 1, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32))), 0));'


def lab2(t):
    nl = '\r\n' if LAB + '\r\n' in t else '\n'
    assert t.count(LAB + nl) == 1
    add = ''.join(LAB.replace('StarportTechLab', k) + nl for k in ('BarracksTechReactor', 'FactoryTechReactor', 'StarportTechReactor'))
    return t.replace(LAB + nl, LAB + nl + add)


def build(source, output):
    if output.exists(): raise ValueError('Output must be new')
    done, scripts = [], []
    with zipfile.ZipFile(source) as prev:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt').splitlines()
        try:
            with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as out:
                for info in prev.infolist():
                    d = prev.read(info.filename)
                    n = info.filename
                    if n == 'metadata.txt': d = d.replace(OLD, NEW)
                    elif n.endswith('.SC2Map/base.sc2data/gamedata/unitdata.xml') and n.count('/') == 3 and b'RM3_TechResearch' in d:
                        d = patch(d.decode('utf-8')).encode('utf-8'); E.fromstring(d); done.append(n.split('/')[0])
                    elif n.endswith('.SC2Map/mapscript.galaxy') and n.count('/') == 1 and LAB.encode() in d:
                        d = lab2(d.decode('utf-8')).encode('utf-8'); scripts.append(n.split('/')[0])
                    out.writestr(copy.copy(info), d, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(output) as out:
                assert out.testzip() is None
            assert len(done) == 12, done
            assert len(scripts) == 13, scripts
        except BaseException:
            output.unlink(missing_ok=True); raise
    print(output, done, scripts)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path); p.add_argument('output', type=Path)
    a = p.parse_args(); build(a.source, a.output)
