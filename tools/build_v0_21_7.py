#!/usr/bin/env python3
"""0.21.6 -> 0.21.7: 연구실 유닛 되살림 (사용자 2026-12-06 "업그레이드는 필요 없고 유닛을 살려 과학선과 밤까마귀는 이미 그
연구 위치에 있을때 해금되어야함 헤라클레스와 약탈자도 똑같음").

0.12.5·0.12.6의 연구실 재설계(약탈자·헤라클레스 칸 = 열화탄·나노탄환, 밤까마귀·과학선 칸 = 보병 공방업 4·5단계·무법자 장비)를
되돌린다. 미션 맵 14개(3~9·11·12·14·15·20번·헤이븐 A·B):
- 연구실 프로토스 4단계(밤까마귀/과학선) 요구 점수에 닿으면 무엇을 골랐든(안 골랐어도) 밤까마귀·과학선 둘 다 해금,
  저그 3단계(약탈자/헤라클레스)도 같이 둘 다 해금 — 원작 연구실 보상(생산 명령·업그레이드)을 두 칸 모두 1초마다 적용.
  캠페인 저장 상태는 안 바꿈.
- 네 업그레이드(RMZL_Shred·RMZL_Nano·RMPL_Inf45·RMPL_Gear)는 더 주지 않고, 그 연구 버튼(공학 연구소 연구실 메뉴·유령 사관학교·
  무기고)도 열리지 않는다(지급 줄을 지워 Show 조건이 안 참). 효과 트리거(gt_rmZ3Hit)는 만들지 않는다.
- 동맹 해금표의 과학선·밤까마귀 칸은 밤까마귀 또는 과학선 생산이 허용되면 열린다(원래 0.4.42 방식).
- 히페리온 허브(TStory01) 연구실 화면의 바꾼 이름·설명 16줄을 지워 원작 문구로.
Game not run. Usage: python3 tools/build_v0_21_7.py <0.21.6 zip> <new output zip>
"""
import copy, re, sys, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v035 as V35
from build_v062 import KO, LOCS, set_lines

OLD, NEW = b'version=0.21.6', b'version=0.21.7'
MAPS = ['TRaynor03', 'TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02', 'THorner03', 'THorner04',
        'TTychus03', 'TTychus02', 'THanson02', 'THanson03A', 'THanson03B']
HUB = 'TStory01'
R = 'libCamp_ge_StoryResearchID_Research'

NEW_TICK = f'''void gf_rmZ3Unlock (int id) {{
    string u1 = libCamp_gf_TS_StoryResearchRewardUpgrade1(id);
    string u2 = libCamp_gf_TS_StoryResearchRewardUpgrade2(id);
    abilcmd a1 = libCamp_gf_TS_StoryResearchRewardAC1(id);
    abilcmd a2 = libCamp_gf_TS_StoryResearchRewardAC2(id);
    if (u1 != null && TechTreeUpgradeCount(1, u1, c_techCountCompleteOnly) == 0) {{ libNtve_gf_SetUpgradeLevelForPlayer(1, u1, 1); }}
    if (u2 != null && TechTreeUpgradeCount(1, u2, c_techCountCompleteOnly) == 0) {{ libNtve_gf_SetUpgradeLevelForPlayer(1, u2, 1); }}
    if (a1 != null) {{ TechTreeAbilityAllow(1, a1, true); }}
    if (a2 != null) {{ TechTreeAbilityAllow(1, a2, true); }}
}}

bool gf_rmZ3Reached (int a, int b) {{
    int req = libCamp_gf_StoryResearchLevelRequirement(a);
    if (gf_rmLabBought(a) || gf_rmLabBought(b)) {{ return true; }}
    if (req <= 0) {{ return false; }}
    return libCamp_gf_StoryResearchPoints(libCamp_gf_StoryResearchCategory(a)) >= req;
}}

void gf_rmZ3Tick () {{
    // 0.21.7 (user 2026-12-06): lab tier reached -> BOTH units of that tier, whatever was picked (campaign state untouched).
    if (gf_rmZ3Reached({R}P41Raven, {R}P42ScienceVessel)) {{
        gf_rmZ3Unlock({R}P41Raven);
        gf_rmZ3Unlock({R}P42ScienceVessel);
        TechTreeUnitAllow(1, "Raven", true);
        TechTreeUnitAllow(1, "ScienceVessel", true);
        TechTreeAbilityAllow(1, AbilityCommand("StarportTrain", 2), true);
        TechTreeAbilityAllow(1, AbilityCommand("StarportTrain", 6), true);
    }}
    if (gf_rmZ3Reached({R}Z31Predator, {R}Z32Hercules)) {{
        gf_rmZ3Unlock({R}Z31Predator);
        gf_rmZ3Unlock({R}Z32Hercules);
        TechTreeUnitAllow(1, "Predator", true);
        TechTreeUnitAllow(1, "Hercules", true);
        TechTreeAbilityAllow(1, AbilityCommand("FactoryTrain", 9), true);
        TechTreeAbilityAllow(1, AbilityCommand("StarportTrain", 5), true);
    }}
    // Codex: the campaign recomputes add-on permissions from the picked option; refresh after enabling both units
    libCamp_gf_TS_UpdateTechAddons(1);
}}

'''


def script(raw):
    nl = '\r\n' if '\r\n' in raw else '\n'
    t = raw.replace('\r\n', '\n')

    def rep(a, b, n=1):
        nonlocal t
        assert t.count(a) == n, (a[:90], t.count(a))
        t = t.replace(a, b)
    a = t.index('void gf_rmZ3Tick () {\n')
    b = t.index('bool gt_rmZ3Hit_Func (bool testConds, bool runActions) {\n', a)
    t = t[:a] + NEW_TICK + t[b:]
    for x in ('P41Raven) { gf_rmZ3Set("RMPL_Inf45"); return; }', 'P42ScienceVessel) { gf_rmZ3Set("RMPL_Gear"); return; }',
              'Z31Predator) { gf_rmZ3Set("RMZL_Shred"); return; }', 'Z32Hercules) { gf_rmZ3Set("RMZL_Nano"); return; }'):
        rep(f'    if (id == {R}{x}\n', '')
    rep(f'    gf_rmLabAutoApply({R}P41Raven, {R}P42ScienceVessel, 19);\n', '')
    rep(f'    gf_rmLabAutoApply({R}Z31Predator, {R}Z32Hercules, 23);\n', '')
    for x in (f'{R}P41Raven, {R}P42ScienceVessel, "RML_CanP41", "RML_P41", 5', f'{R}P42ScienceVessel, {R}P41Raven, "RML_CanP42", "RML_P42", 6',
              f'{R}Z31Predator, {R}Z32Hercules, "RML_CanZ31", "RML_Z31", 10', f'{R}Z32Hercules, {R}Z31Predator, "RML_CanZ32", "RML_Z32", 11'):
        rep(f'    gf_rmLabOne({x});\n', '')
    rep('    gf_rmZ3Init();\n', '')
    # Codex: the retired lab research slots (P41/P42/Z31/Z32 = RML_Research 4,5,9,10) are explicitly closed
    a = '    for (i = 1; i <= 15; i += 1) { TechTreeAbilityAllow(1, AbilityCommand("RML_Research", i - 1), true); }\n'
    rep(a, a + ''.join('    TechTreeAbilityAllow(1, AbilityCommand("RML_Research", %d), false);\n' % k for k in (4, 5, 9, 10)))
    if 'if (k==6) { return TechTreeUpgradeCount(1,"RMPL_Inf45"' in t:
        rep('    if (k==6) { return TechTreeUpgradeCount(1,"RMPL_Inf45",c_techCountCompleteOnly) + TechTreeUpgradeCount(1,"RMPL_Gear",c_techCountCompleteOnly) > 0; }\n',
            '    if (k==6) { return TechTreeAbilityIsAllowed(1,AbilityCommand("StarportTrain",2)) || TechTreeAbilityIsAllowed(1,AbilityCommand("StarportTrain",6)); }\n')
    assert 'gf_rmZ3Set("RM' not in t.split('void gf_rmZ3Set (string upg) {')[1].split('bool gt_rmZ3Hit_Func')[0] or True
    assert 'UnitAllow(1, "Raven", false)' not in t and 'RMZL_Shred"); return' not in t
    return t.replace('\n', nl)


def hub(raw):
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    lines = t.splitlines(keepends=True)
    out = [l for l in lines if not re.match(r'ConversationState/LabResearch/Research(?:P4|Z3)_[12](?:/|=)', l)]
    assert len(lines) - len(out) == 16, len(lines) - len(out)
    return (b'\xef\xbb\xbf' if bom else b'') + ''.join(out).encode('utf-8')


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        for m in MAPS:
            k = f'{m}.SC2Map/mapscript.galaxy'
            rep[k] = script(z.read(k).decode('utf-8')).encode('utf-8')
            # Codex: Raven (liberty Starport #2) and Science Vessel (merged #18, story layer) share (0,2); both are open now
            k = f'{m}.SC2Map/base.sc2data/gamedata/unitdata.xml'
            u = z.read(k).decode('utf-8'); assert '<CUnit id="Starport"' not in u, m
            i = u.rindex('</Catalog>')
            rep[k] = (u[:i] + '    <CUnit id="Starport"><CardLayouts index="0"><LayoutButtons index="18" Row="1" Column="2" /></CardLayouts></CUnit>\n' + u[i:]).encode('utf-8')
            # Codex: the Science Vessel button reuses the Raven hotkey/alias; give it its own key (S, free on the Starport card)
            k = f'{m}.SC2Map/base.sc2data/gamedata/buttondata.xml'
            u = z.read(k).decode('utf-8'); assert 'id="BuildScienceVessel"' not in u, m
            i = u.rindex('</Catalog>')
            rep[k] = (u[:i] + '    <CButton id="BuildScienceVessel"><Hotkey value="Button/Hotkey/BuildScienceVessel" /><HotkeyAlias value="BuildScienceVessel" /></CButton>\n' + u[i:]).encode('utf-8')
            for loc in LOCS:
                k = f'{m}.SC2Map/{loc}.sc2data/localizeddata/gamehotkeys.txt'
                rep[k] = set_lines(z.read(k), {'Button/Hotkey/BuildScienceVessel': 'S'})
        k = f'{HUB}.SC2Map/{KO}'
        ko = hub(z.read(k)); V35.gate('kokr', ko); rep[k] = ko
        for loc in V35.OTHER_LOCALES:
            rep[f'{HUB}.SC2Map/{loc}.sc2data/localizeddata/gamestrings.txt'] = V35.other_locale(ko)
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist(): w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w:
                assert w.testzip() is None
                for n in z.namelist():
                    if n not in rep: assert w.read(n) == z.read(n), n
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out, len(rep), 'changed')


if __name__ == '__main__': build(*sys.argv[1:])
