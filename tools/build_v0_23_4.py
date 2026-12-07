#!/usr/bin/env python3
"""0.23.3 -> 0.23.4: 초반 적 공세 물량 낮춤 (사용자 2026-12-07 "적 처들어오는 물량이 왜자꾸 초반에 많은거야",
"안그래도 화염파있는 미션인데").

공세 시간 배수(gf_rmWaveRamp)를 모드가 시작된 때부터 센다(gv_rmRampT0 = gf_mXX_Start 시각 — 초신성·공허의 나락·
발할라·코랄·발굴 작업처럼 1단계 뒤에 모드가 시작되는 임무는 1단계 시간이 빠짐). 처음 5분은 0.3으로 고정, 그 뒤
24분까지 1.4로 올라감 (이전: 미션 시간 0분 0.5 -> 24분 1.4). 적 본진 수비대(180초)·아주 어려움 생산기지(300초,
후반 증가)도 같은 기준 시각부터. 모두 시험값. Game not run.

Usage: python3 tools/build_v0_23_4.py <0.23.3 zip> <new output zip>
"""
import argparse, re, zipfile

OLD, NEW = b'version=0.23.3', b'version=0.23.4'
FN = re.compile(r'fixed gf_rmWaveRamp \(\) \{(\r?\n)    fixed m = GameGetMissionTime\(\) / 60\.0;\r?\n'
                r'    if \(m > gv_rmRampMinutes\) \{ m = gv_rmRampMinutes; \}\r?\n'
                r'    return gv_rmRampStart \+ \(gv_rmRampEnd - gv_rmRampStart\) \* m / gv_rmRampMinutes;\r?\n\}')


def new_fn(nl):
    return nl.join([
        'const fixed gv_rmRampHold = 5.0;',
        'fixed gf_rmWaveRamp () {',
        '    fixed m = (GameGetMissionTime() - gv_rmRampT0) / 60.0;',
        '    if (m <= gv_rmRampHold) { return gv_rmRampStart; }',
        '    if (m > gv_rmRampMinutes) { m = gv_rmRampMinutes; }',
        '    return gv_rmRampStart + (gv_rmRampEnd - gv_rmRampStart) * (m - gv_rmRampHold) / (gv_rmRampMinutes - gv_rmRampHold);',
        '}'])


def nl_of(s):
    return '\r\n' if '\r\n' in s else '\n'


def patch(s, name):
    if 'gv_rmRampStart = 0.5;' not in s:
        return s, False
    s = s.replace('gv_rmRampStart = 0.5;', 'gv_rmRampStart = 0.3;')
    m = FN.search(s); assert m, name
    s = s[:m.start()] + new_fn(m.group(1)) + s[m.end():]
    s = s.replace('GameGetMissionTime() < 180.0) { return true; }', '(GameGetMissionTime() - gv_rmRampT0) < 180.0) { return true; }')
    s = s.replace('while (GameGetMissionTime() < gv_rmVHBaseFirst)', 'while ((GameGetMissionTime() - gv_rmRampT0) < gv_rmVHBaseFirst)')
    a = s.find('while ((GameGetMissionTime() - gv_rmRampT0) < gv_rmVHBaseFirst)')
    if a >= 0:
        b = s.find('m = GameGetMissionTime() / 60.0;', a); assert 0 < b - a < 300, name
        s = s[:b] + 'm = (GameGetMissionTime() - gv_rmRampT0) / 60.0;' + s[b + len('m = GameGetMissionTime() / 60.0;'):]
    st = re.search(r'^void (gf_m\w+_Start) \(\) \{(\r?\n)', s, re.M)
    if st:
        s = s[:st.end()] + '    if (gv_rmRampT0 == 0.0) { gv_rmRampT0 = GameGetMissionTime(); }' + st.group(2) + s[st.end():]
    first = min(i for i in (s.find('gv_rmRampT0'),) if i >= 0)
    ls = s.rfind('\n', 0, first) + 1
    head = s[:ls]; ls2 = max(head.rfind('\nvoid '), head.rfind('\nfixed gf_rmWaveRamp'), head.rfind('\nconst fixed gv_rmRampHold'))
    ins = ls2 + 1 if ls2 >= 0 else ls
    s = s[:ins] + 'fixed gv_rmRampT0 = 0.0;' + nl_of(s) + s[ins:]
    print(name, 'start' if st else 'no-start')
    return s, True


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('dst'); a = ap.parse_args()
    n = 0
    with zipfile.ZipFile(a.src) as zi, zipfile.ZipFile(a.dst, 'w', zipfile.ZIP_DEFLATED) as zo:
        for info in zi.infolist():
            data = zi.read(info)
            if info.filename == 'metadata.txt':
                assert OLD in data; data = data.replace(OLD, NEW)
            elif info.filename.endswith('mapscript.galaxy'):
                bom = data.startswith(b'\xef\xbb\xbf')
                s, ok = patch(data.decode('utf-8-sig'), info.filename.split('/')[0])
                if ok:
                    n += 1; data = (b'\xef\xbb\xbf' if bom else b'') + s.encode('utf-8')
            zi_info = zipfile.ZipInfo(info.filename, info.date_time)
            zi_info.external_attr = 0o644 << 16; zi_info.compress_type = zipfile.ZIP_DEFLATED
            zo.writestr(zi_info, data)
    print('maps', n); assert n == 20, n


if __name__ == '__main__':
    main()
