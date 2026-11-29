#!/usr/bin/env python3
"""0.17.7 -> 0.17.8 (TZeratul02 시험): 공허의 유산 층 의존성 추가 (사용자 2026-11-29 "대사랑 그런거 적용시켜").
Wings of Mengsk 방식(docs/research/wom_dependencies.md): 자날 3층 뒤에 Void (Mod)·Void (Campaign)·Void Story (Campaign)을 붙인다.
공허 캠페인에 정의된 소리(백인대장·선동자·집행자 대사 등)·데이터를 이 맵에서 쓸 수 있게 하는 시험. 다른 맵은 그대로.
documentheader(게임이 읽는 이진 목록: 개수 uint32 + 널 끝 문자열)와 documentinfo(XML) 둘 다 고친다.
Usage: build_v0178.py <0.17.7 zip> <out>"""
import copy, struct, sys, zipfile
from pathlib import Path
OLD, NEW = b'version=0.17.7', b'version=0.17.8'
G = 'TZeratul02.SC2Map/'
LAST = 'bnet:Liberty Story (Campaign)/0.0/999,file:Campaigns/LibertyStory.SC2Campaign'
ADD = ['bnet:Void (Mod)/0.0/999,file:Mods/Void.SC2Mod',
       'bnet:Void (Campaign)/0.0/999,file:Campaigns/Void.SC2Campaign',
       'bnet:Void Story (Campaign)/0.0/999,file:Campaigns/VoidStory.SC2Campaign']


def header(d):
    i = d.index(b'bnet:'); n = struct.unpack('<I', d[i - 4:i])[0]; assert n == 3
    end = d.index((LAST + '\x00').encode()) + len(LAST) + 1
    return d[:i - 4] + struct.pack('<I', n + len(ADD)) + d[i:end] + b''.join(a.encode() + b'\x00' for a in ADD) + d[end:]


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        rep[G + 'documentheader'] = header(z.read(G + 'documentheader'))
        t = z.read(G + 'documentinfo').decode('utf-8-sig'); a = '<Value>' + LAST + '</Value>'
        assert t.count(a) == 1
        t = t.replace(a, a + ''.join('\n        <Value>' + x + '</Value>' for x in ADD))
        rep[G + 'documentinfo'] = t.encode('utf-8')
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist(): w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out)


if __name__ == '__main__': build(*sys.argv[1:])
