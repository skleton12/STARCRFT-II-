#!/usr/bin/env python3
"""0.20.10 -> 0.20.11: 동맹 지원 버튼 재사용 대기 +5초, 시간 가속 지속 +10초 (사용자 2026-12-05 "동맹 많아질수도 시간 5초 증가", "시간 가속 시간 … 10초 정도 늘려줄래").

(1) 동맹 지원 클릭 버튼 재사용 대기 120 -> 125초 (시험값): 3~9·11·12·14·15·20번 [정화자 지원]·[원시저그 지원],
    TZeratul03 [댈람·정화자·네라짐 지원], TZeratul04 [테란·원시저그 지원]. 첫 사용 시각·TZeratul04 프로토스 자동 소환(gv_rm19Cooldown)·
    TZeratul02 군단 소환은 그대로. 12개 언어 툴팁 숫자도 바꿈.
(2) 정화자 대의회 시간 가속(RM9_Chrono) 지속 20 -> 30초 (시험값, 11개 맵), 재사용 10초·100% 빠르게 그대로. 툴팁 숫자도 바꿈.
Game not run. Usage: python3 tools/build_v0211.py <0.20.10 zip> <new output zip>
"""
import re, sys, zipfile

OLD, NEW = b'version=0.20.10', b'version=0.20.11'
SUP_KEYS = ('rm5/AdjSup=', 'rm3c/AdjSup=', 'Button/Tooltip/RM3C_AllySupport=', 'Button/Tooltip/RM3C_PrimalSupport=',
            'Button/Tooltip/RM18_Sup1=', 'Button/Tooltip/RM18_Sup2=', 'Button/Tooltip/RM18_Sup3=',
            'Button/Tooltip/RM19_Sup1=', 'Button/Tooltip/RM19_Sup2=')
SUP_RE = re.compile(r'(?<!\d)120(?=초|-second| second| s\b)')
CHR_RE = re.compile(r'(?<!\d)20(?=초 동안| seconds)')
stats = {}


def script(name, t):
    n = 0
    for pat, rep in ((r'callAt\[p\]=GameGetMissionTime\(\)\+120\.0;', None), (r'_CdSet\(p,120\.0\);', None),
                     (r'const fixed gv_rmSupCooldown = 120\.0;', None)):
        t, k = re.subn(pat, lambda m: m.group(0).replace('120.0', '125.0'), t)
        n += k
    stats[name + ':script'] = n
    return t


def strings(name, t):
    out = []
    for line in t.split('\n'):
        if line.startswith(SUP_KEYS):
            new = SUP_RE.sub('125', line)
            assert new != line, (name, line[:80])
            stats[name + ':sup'] = stats.get(name + ':sup', 0) + 1
            line = new
        elif line.startswith('Button/Tooltip/RM9_Chrono='):
            new = CHR_RE.sub('30', line)
            assert new != line, (name, line[:80])
            stats[name + ':chr'] = stats.get(name + ':chr', 0) + 1
            line = new
        out.append(line)
    return '\n'.join(out)


def build(src, out):
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zo:
        for info in zi.infolist():
            d = zi.read(info)
            low = info.filename.lower()
            if low.endswith('metadata.txt'):
                assert OLD in d; d = d.replace(OLD, NEW)
            elif low.endswith('mapscript.galaxy'):
                d = script(info.filename.split('/')[-2], d.decode('utf-8')).encode('utf-8')
            elif low.endswith('localizeddata/gamestrings.txt'):
                d = strings(info.filename, d.decode('utf-8')).encode('utf-8')
            elif low.endswith('gamedata/behaviordata.xml') and b'<CBehaviorBuff id="RM9_Chrono">' in d:
                t = d.decode('utf-8')
                i = t.index('<CBehaviorBuff id="RM9_Chrono">'); j = t.index('</CBehaviorBuff>', i)
                blk = t[i:j]; assert blk.count('<Duration value="20" />') == 1
                t = t[:i] + blk.replace('<Duration value="20" />', '<Duration value="30" />') + t[j:]
                stats[info.filename + ':dur'] = 1
                d = t.encode('utf-8')
            zo.writestr(info, d)
    for k, v in sorted(stats.items()):
        print(k, v)


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
