#!/usr/bin/env python3
"""0.24.4 -> 0.24.5: 연구실 4단계·3단계 연구 다시 넣기 (사용자 2026-12-07 "연구넣어 … 에초에 그 연구는 집어 넣어야함").
밤까마귀·과학선·약탈자·헤라클레스는 0.21.7처럼 단계에 닿으면 해금, 그와 별개로 그 단계에 닿으면 연구 4개가 열린다:
보병 공방업 4·5단계(RML_P41), 무법자 장비(RML_P42), 열화탄(RML_Z31), 나노탄환(RML_Z32) — 유령 사관학교·무기고·공학 연구소
연구실 메뉴, 0.12.5·0.12.6 효과·비용 그대로. Game not run.
Usage: python3 tools/build_v0_24_5.py <0.24.4 zip> <new output zip>
"""
import argparse, zipfile
OLD, NEW = b'version=0.24.4', b'version=0.24.5'
R = 'libCamp_ge_StoryResearchID_Research'
DIS = ''.join('    TechTreeAbilityAllow(1, AbilityCommand("RML_Research", %d), false);\n' % k for k in (4, 5, 9, 10))
FN = f'''void gf_rm245One (string can, string upg, string eff) {{
    if (TechTreeUpgradeCount(1, can, c_techCountCompleteOnly) == 0) {{ TechTreeUpgradeAddLevel(1, can, 1); }}
    if (TechTreeUpgradeCount(1, upg, c_techCountCompleteOnly) > 0) {{ gf_rmZ3Set(eff); }}
}}

void gf_rm245Tick () {{
    // 0.24.5 (user 2026-12-07): tier reached -> the four mod researches open again (units stay unlocked as 0.21.7).
    if (gf_rmZ3Reached({R}P41Raven, {R}P42ScienceVessel)) {{
        gf_rm245One("RML_CanP41", "RML_P41", "RMPL_Inf45");
        gf_rm245One("RML_CanP42", "RML_P42", "RMPL_Gear");
    }}
    if (gf_rmZ3Reached({R}Z31Predator, {R}Z32Hercules)) {{
        gf_rm245One("RML_CanZ31", "RML_Z31", "RMZL_Shred");
        gf_rm245One("RML_CanZ32", "RML_Z32", "RMZL_Nano");
    }}
    gf_rmGearTick();
}}

'''
def script(raw):
    nl = '\r\n' if '\r\n' in raw else '\n'; t = raw.replace('\r\n', '\n')
    assert t.count(DIS) == 1
    t = t.replace(DIS, '    gf_rmZ3Init();\n')
    a = 'bool gt_rmLab_Func (bool testConds, bool runActions) {\n    if (!runActions) { return true; }\n    gf_rmZ3Tick();\n'
    assert t.count(a) == 1 and t.count('void gf_rmZ3Init () {') == 1
    t = t.replace(a, a + '    gf_rm245Tick();\n')
    i = t.index('bool gt_rmLab_Func (bool testConds, bool runActions) {')
    j = t.index('void gf_rmZ3Init () {'); assert j < i
    t = t[:i] + FN + t[i:]
    return t.replace('\n', nl)
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('dst'); a = ap.parse_args(); n = 0
    with zipfile.ZipFile(a.src) as zi, zipfile.ZipFile(a.dst, 'w', zipfile.ZIP_DEFLATED) as zo:
        for info in zi.infolist():
            data = zi.read(info)
            if info.filename == 'metadata.txt':
                assert OLD in data; data = data.replace(OLD, NEW)
            elif info.filename.endswith('mapscript.galaxy') and DIS.encode() in data.replace(b'\r\n', b'\n'):
                bom = data.startswith(b'\xef\xbb\xbf')
                data = (b'\xef\xbb\xbf' if bom else b'') + script(data.decode('utf-8-sig')).encode('utf-8'); n += 1
            zi_info = zipfile.ZipInfo(info.filename, info.date_time)
            zi_info.external_attr = 0o644 << 16; zi_info.compress_type = zipfile.ZIP_DEFLATED
            zo.writestr(zi_info, data)
    print('maps', n); assert n >= 14, n
if __name__ == '__main__':
    main()
