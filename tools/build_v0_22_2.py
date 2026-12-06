#!/usr/bin/env python3
"""0.22.1 -> 0.22.2: 고용소 창공의 분노·황제의 증인 아이콘 (사용자 2026-12-06 "아이콘 이상함").

0.21.6이 고용 버튼(HireHelsAngels·HireDuskWing) 아이콘을 추측 경로 btn-unit-terran-vikingmengsk.dds /
btn-unit-terran-ravenmengsk.dds로 적었는데 협동전 멩스크 데이터에 없는 파일이다. 협동전 원본이 쓰는
btn-unit-terran-vikingmengskfighter.dds / btn-unit-terran-blimpmengsk.dds로 바꾼다. 고용소 맵 14개. Game not run.

Usage: python3 tools/build_v0_22_2.py <0.22.1 zip> <new output zip>
"""
import argparse, zipfile

OLD, NEW = b'version=0.22.1', b'version=0.22.2'
FIX = [(b'btn-unit-terran-vikingmengsk.dds', b'btn-unit-terran-vikingmengskfighter.dds'),
       (b'btn-unit-terran-ravenmengsk.dds', b'btn-unit-terran-blimpmengsk.dds')]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('dst'); a = ap.parse_args()
    n = 0
    with zipfile.ZipFile(a.src) as zi, zipfile.ZipFile(a.dst, 'w', zipfile.ZIP_DEFLATED) as zo:
        for info in zi.infolist():
            data = zi.read(info)
            if info.filename == 'metadata.txt':
                assert OLD in data; data = data.replace(OLD, NEW)
            elif info.filename.endswith('buttondata.xml'):
                for o, r in FIX:
                    n += data.count(o); data = data.replace(o, r)
            zi_info = zipfile.ZipInfo(info.filename, info.date_time)
            zi_info.external_attr = 0o644 << 16; zi_info.compress_type = zipfile.ZIP_DEFLATED
            zo.writestr(zi_info, data)
    print('replaced', n)
    assert n == 56, n


if __name__ == '__main__':
    main()
