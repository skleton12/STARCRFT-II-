#!/usr/bin/env python3
"""0.24.3 -> 0.24.4: 아우구스트그라드의 자랑 끼임 (사용자 2026-12-07 "동남쪽 암흑기사 구할 때 낌").
협동전 BattlecruiserMengsk SeparationRadius 2.5 -> 1.25 (자날 전투순양함과 같음, 원인 후보). Game not run.
Usage: python3 tools/build_v0_24_4.py <0.24.3 zip> <new output zip>
"""
import argparse, re, zipfile
OLD, NEW = b'version=0.24.3', b'version=0.24.4'
RX = re.compile(r'(<CUnit id="BattlecruiserMengsk(?:Sieged)?"[^>]*>(?:(?!</CUnit>).)*?)<SeparationRadius value="2\.5" />', re.S)
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('dst'); a = ap.parse_args(); n = 0
    with zipfile.ZipFile(a.src) as zi, zipfile.ZipFile(a.dst, 'w', zipfile.ZIP_DEFLATED) as zo:
        for info in zi.infolist():
            data = zi.read(info)
            if info.filename == 'metadata.txt':
                assert OLD in data; data = data.replace(OLD, NEW)
            elif info.filename.endswith('gamedata/unitdata.xml') and b'"BattlecruiserMengsk"' in data:
                s, k = RX.subn(r'\1<SeparationRadius value="1.25" />', data.decode('utf-8'), count=1)
                assert k == 1, info.filename; n += 1; data = s.encode('utf-8')
            zi_info = zipfile.ZipInfo(info.filename, info.date_time)
            zi_info.external_attr = 0o644 << 16; zi_info.compress_type = zipfile.ZIP_DEFLATED
            zo.writestr(zi_info, data)
    print('maps', n); assert n == 15, n
if __name__ == '__main__':
    main()
