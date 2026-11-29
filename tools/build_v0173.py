#!/usr/bin/env python3
"""0.17.2 -> 0.17.3 (TZeratul02): 수정탑 없이 동력 + 버려진 건물 신호기 해금 (사용자 2026-11-29
"수정탑 없이 동력 가능하니 넘기던가 단 그 수정탑 동력 필요한 멀찍이 있는 건물들은 신호기 근처에 유닛이 가면 풀리는걸로 해").
- 플레이어 1의 완성된 건물마다 원작 수정탑 동력원 행동(PowerSource, 반경 7.5)을 붙인다 -> 협동전 제라툴처럼 건물이 서로 동력을 준다. 수정탑은 보급용으로 남는다.
- 원작 목표 '버려진 건물에 동력 공급' 9개(UnitFromId 25·17·10·162·11·199·43·563·179) 옆에 신호기(Beacon_ProtossSmall). 플레이어 1 유닛(건물 제외)이 신호기 4칸 안에 오면
  그 자리에 플레이어 1 보이지 않는 수정탑(InvisiblePylon)을 만들고, 다음 틱부터 원작 동력 트리거를 조건 없이 실행해 원작과 같이 넘겨받는다. 넘겨받으면(그 뒤로는 건물 자체 동력원) 보이지 않는 수정탑을 지우고 자막.
- 이미 플레이어 1 건물 동력 범위 안의 버려진 건물(시작 연결체 옆 등)은 신호기 없이 바로 넘겨받는다(코덱스 지적: 아무 수정탑 완성에 넘어가던 것).
- 플레이어 1 건물 배치에 동력 필요 없음(PowerUserQueue·Small·BaseDefenseSmall PlacementMinPowerLevel 0, 플레이어 1만). 원작 트리거가 꺼지면(수정탑으로 직접 풀어도) 신호기를 지운다.
Usage: build_v0173.py <0.17.2 zip> <out>"""
import copy, sys, zipfile
from pathlib import Path
OLD, NEW = b'version=0.17.2', b'version=0.17.3'
G = 'TZeratul02.SC2Map/'
IDS = [(25, 'gt_Gateway'), (17, 'gt_Forge'), (10, 'gt_CyberneticsCore'), (162, 'gt_TwilightCouncil'), (11, 'gt_PhotonCannon01Base'),
       (199, 'gt_PhotonCannon02Base'), (43, 'gt_TemplarArchivesPowered'), (563, 'gt_RoboticsFacilityPowered'), (179, 'gt_DarkShrinePowered')]
CASES = "\n".join(f"    if (i == {k}) {{ return {t}; }}" for k, (_, t) in enumerate(IDS, 1))
UIDS = "\n".join(f"    if (i == {k}) {{ return UnitFromId({u}); }}" for k, (u, _) in enumerate(IDS, 1))
SCRIPT = f'''
// Abandoned buildings: beacon -> unit nearby -> invisible pylon -> original power trigger (user 2026-11-29).
unit[10] gv_rm17Beacon;
unit[10] gv_rm17Pylon;
trigger gf_rm17PwTrig (int i) {{
{CASES}
    return null;
}}
unit gf_rm17PwUnit (int i) {{
{UIDS}
    return null;
}}
bool gt_rm17Power_Func (bool testConds, bool runActions) {{
    int i;
    unit b;
    unitgroup g;
    if (!runActions) {{ return true; }}
    g = UnitGroup(null, 1, RegionEntireMap(), UnitFilter((1 << c_targetFilterStructure), 0, 0, (1 << (c_targetFilterUnderConstruction - 32)) | (1 << (c_targetFilterDead - 32))), 0);
    for (i = UnitGroupCount(g, c_unitCountAll); i > 0; i -= 1) {{
        if (!UnitHasBehavior2(UnitGroupUnit(g, i), "PowerSource")) {{ UnitBehaviorAdd(UnitGroupUnit(g, i), "PowerSource", UnitGroupUnit(g, i), 1); }}
    }}
    for (i = 1; i <= 9; i += 1) {{
        b = gf_rm17PwUnit(i);
        if (gv_rm17Pylon[i] != null && (b == null || !UnitIsAlive(b) || UnitGetOwner(b) == 1)) {{
            if (b != null && UnitIsAlive(b)) {{ UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaSubtitle, StringExternal("Param/Value/RM17_Powered")); }}
            UnitRemove(gv_rm17Pylon[i]); gv_rm17Pylon[i] = null;
        }}
        if (!TriggerIsEnabled(gf_rm17PwTrig(i)) || b == null || !UnitIsAlive(b) || UnitGetOwner(b) == 1) {{
            if (gv_rm17Beacon[i] != null) {{ UnitRemove(gv_rm17Beacon[i]); gv_rm17Beacon[i] = null; }}
            continue;
        }}
        if (gv_rm17Pylon[i] != null || PowerLevel(1, UnitGetPosition(b), "PowerSource") > 0) {{
            TriggerExecute(gf_rm17PwTrig(i), false, false);
            continue;
        }}
        if (gv_rm17Beacon[i] == null) {{
            UnitCreate(1, "Beacon_ProtossSmall", c_unitCreateIgnorePlacement, 0, PointWithOffset(UnitGetPosition(b), 0.0, -3.0), 270.0);
            gv_rm17Beacon[i] = UnitLastCreated();
        }}
        if (gv_rm17Beacon[i] != null && UnitGroupCount(UnitGroup(null, 1, RegionCircle(UnitGetPosition(gv_rm17Beacon[i]), 4.0), UnitFilter(0, 0, (1 << c_targetFilterStructure) | (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32))), 1), c_unitCountAlive) > 0) {{
            UnitCreate(1, "InvisiblePylon", c_unitCreateIgnorePlacement, 1, UnitGetPosition(b), 270.0);
            gv_rm17Pylon[i] = UnitLastCreated();
        }}
    }}
    return true;
}}

void InitTriggers () {{'''
PLACE = ''.join(f'    CatalogFieldValueSet(c_gameCatalogBehavior, "{b}", "PlacementMinPowerLevel", 1, "0");\n' for b in ('PowerUserQueue', 'PowerUserQueueSmall', 'PowerUserBaseDefenseSmall'))
REPL = {
 'mapscript.galaxy': [('\nvoid InitTriggers () {', SCRIPT),
                      ('    gf_rmLegUI();\n}', '    gf_rmLegUI();\n' + PLACE + '    TriggerAddEventTimePeriodic(TriggerCreate("gt_rm17Power_Func"), 1.0, c_timeGame);\n}')],
}
STR = '\nParam/Value/RM17_Powered=버려진 건물에 동력이 들어왔습니다. /// The abandoned structure is powered.'


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW)}
        for f, pairs in REPL.items():
            t = z.read(G + f).decode('utf-8-sig')
            for a, b in pairs:
                if '\r\n' in t: a, b = a.replace('\n', '\r\n'), b.replace('\n', '\r\n')
                assert t.count(a) == 1, (f, a[:60]); t = t.replace(a, b)
            rep[G + f] = t.encode('utf-8')
        for i in z.infolist():
            n = i.filename
            if n.startswith(G) and n.endswith('.sc2data/localizeddata/gamestrings.txt'):
                t = z.read(n).decode('utf-8-sig').rstrip('\n')
                s = STR if n.startswith(G + 'kokr') else '\nParam/Value/RM17_Powered=The abandoned structure is powered.'
                rep[n] = (t + s + '\n').encode('utf-8')
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist(): w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out)


if __name__ == '__main__': build(*sys.argv[1:])
