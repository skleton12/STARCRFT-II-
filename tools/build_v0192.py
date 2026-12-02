#!/usr/bin/env python3
"""0.19.1 -> 0.19.2: 암흑 속에서(TZeratul04) 프로토스 동맹 자동 소환 (사용자 2026-12-02
"그 내가 소환하는게 아니라 동맹이 알아서 일부 병력을 소환하는거였는데").

0.19.1은 플레이어가 동맹 수정탑을 선택해 버튼 판으로 1기씩 골라 소환했다. 이제 댈람(13)·정화자(14)·탈다림(15)이
자기 수정탑에서 스스로 소환한다: 임무 60초부터, 동맹마다 한 번에 최대 15기(그 진영 유닛을 차례로 돌아가며),
무료, 다 부르면 재사용 대기 120초, 인구 200까지. 인구가 차서 하나도 못 부르면 10초 뒤 다시 본다 (모두 시험값).
연출 중·게임 끝에는 부르지 않는다.
수정탑 자리 (사용자 "앞 좌 우 인데 왜 이상하게 되있지"): 기록 보관소 중심에서 8칸, 왼쪽(서) 57,61·오른쪽(동) 73,61·앞(남, 화면 아래) 65,53,
배치 탐색 없이 그 자리에 바로 세운다(0.19.1은 주변 유닛 때문에 배치 탐색이 수정탑을 엉뚱한 곳으로 옮길 수 있었다). 수정탑 선택 버튼 판·선택 이벤트는 지운다. 테란·원시저그 클릭 지원(11·12)은 그대로.
Game not run.

Usage: python3 tools/build_v0192.py <0.19.1 zip> <new output zip>
"""
import copy, sys, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v035 as V35
from build_v051 import set_strings

OLD, NEW = b'version=0.19.1', b'version=0.19.2'
M = 'TZeratul04.SC2Map/'
KO = M + 'kokr.sc2data/localizeddata/gamestrings.txt'

NEW_PYLON = r'''// ---- faction pylons (13 Daelaam, 14 Purifiers, 15 Tal'darim) ----
// 0.19.2 (user 2026-12-02): the allies summon on their own from their pylons (trial values).
const fixed gv_rm19First = 60.0;
const fixed gv_rm19Retry = 10.0;
int[4] gv_rm19Next;

int gf_rm19Food (string kind) {
    fixed f = StringToFixed(CatalogFieldValueGet(c_gameCatalogUnit, kind, "Food", 0));
    if (f < 0.0) { f = -f; }
    return CeilingI(f);
}

void gf_rm19Add (int k, string kind, string face) {
    gv_rm19N[k] += 1;
    gv_rm19Kind[k][gv_rm19N[k]] = kind;
}

// one wave: up to 15 units of the faction, cycling through its list, within the 200 supply cap
int gf_rm19Auto (int k) {
    int a = 12 + k;
    int made = 0;
    int tries = 0;
    int used;
    string kind;
    unitgroup g;
    if (gv_rm19Pylon[k] == null || !UnitIsAlive(gv_rm19Pylon[k]) || gv_rm19N[k] == 0) { return 0; }
    used = PlayerGetPropertyInt(a, c_playerPropSuppliesUsed);
    while (made < gv_rm19Wave && tries < gv_rm19N[k]) {
        gv_rm19Next[k] = gv_rm19Next[k] % gv_rm19N[k] + 1;
        kind = gv_rm19Kind[k][gv_rm19Next[k]];
        if (used + gf_rm19Food(kind) > gv_rm19FoodCap) { tries += 1; continue; }
        gv_rm19Slot += 1;
        g = UnitCreate(1, kind, 0, a, PointWithOffsetPolar(UnitGetPosition(gv_rm19Pylon[k]), 3.0 + IntToFixed(made / 8), IntToFixed(gv_rm19Slot * 47)), 270.0);
        if (UnitGroupCount(g, c_unitCountAll) == 0) { tries += 1; continue; }
        tries = 0;
        made += 1;
        used += gf_rm19Food(kind);
    }
    return made;
}

bool gt_rmSupBtn_Func (bool testConds, bool runActions) {
    int k;
    int c;
    if (!runActions) { return true; }
    c = EventDialogControl();
    for (k = 1; k <= 2; k += 1) { if (c == gv_rmSupBtn[k]) { gf_rmSupAim(k); return true; } }
    return true;
}

'''

OLD_LOOP = '''    for (k = 1; k <= 3; k += 1) {
        if (gv_rm19Left[k] <= 0 && GameGetMissionTime() >= gv_rm19Ready[k]) { gv_rm19Left[k] = gv_rm19Wave; }
        gf_rm19Label(k);
'''
NEW_LOOP = '''    for (k = 1; k <= 3; k += 1) {
        if (!gv_inCinematic && !gv_gameOver && GameGetMissionTime() >= gv_rm19Ready[k]) {
            n = gf_rm19Auto(k);
            if (n > 0) {
                gv_rm19Ready[k] = GameGetMissionTime() + gv_rm19Cooldown;
                UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaSubtitle, TextReplaceWord(StringExternal("rm19/Auto" + IntToString(k)), StringToText("%s"), IntToText(n), c_stringReplaceAll, c_stringCase));
            }
            else { gv_rm19Ready[k] = GameGetMissionTime() + gv_rm19Retry; }
        }
'''
OLD_DLG = '''        DialogCreate(740, 100, c_anchorTop, 0, 104, false);
        gv_rm19Dlg[k] = DialogLastCreated();
        DialogControlCreate(gv_rm19Dlg[k], c_triggerControlTypeLabel);
        gv_rm19Lbl[k] = DialogControlLastCreated();
        DialogControlSetSize(gv_rm19Lbl[k], PlayerGroupAll(), 700, 26);
        DialogControlSetPosition(gv_rm19Lbl[k], PlayerGroupAll(), c_anchorTopLeft, 16, 6);
        DialogSetVisible(gv_rm19Dlg[k], PlayerGroupAll(), false);
        gv_rm19Left[k] = gv_rm19Wave;
'''
NEW_DLG = '''        gv_rm19Ready[k] = gv_rm19First;
'''
# exact, symmetric spots 8 from the Archive centre (left west, right east, front south toward the camera);
# placed without the placement search so a unit standing there cannot push the pylon somewhere else.
OLD_POS = '''        if (k == 1) { p = Point(58.0, 61.0); }
        else if (k == 2) { p = Point(72.0, 61.0); }
        else { p = Point(65.0, 54.0); }
'''
NEW_POS = '''        if (k == 1) { p = Point(57.0, 61.0); }
        else if (k == 2) { p = Point(73.0, 61.0); }
        else { p = Point(65.0, 53.0); }
'''
OLD_CREATE = '''        g = UnitCreate(1, "Pylon", 0, 12 + k, p, 270.0);
        if (UnitGroupCount(g, c_unitCountAll) == 0) { g = UnitCreate(1, "Pylon", c_unitCreateIgnorePlacement, 12 + k, p, 270.0); }
'''
NEW_CREATE = '''        g = UnitCreate(1, "Pylon", c_unitCreateIgnorePlacement, 12 + k, p, 270.0);
'''
OLD_SEL = '''    t = TriggerCreate("gt_rm19Select_Func");
    TriggerAddEventUnitSelected(t, null, 1, true);
    TriggerAddEventUnitSelected(t, null, 1, false);
'''
STRINGS = {
    'rm19/Auto1': ('댈람이 수정탑에서 병력 %s기를 소환했습니다.', 'The Daelaam warped in %s units at their Pylon.'),
    'rm19/Auto2': ('정화자가 수정탑에서 병력 %s기를 소환했습니다.', 'The Purifiers warped in %s units at their Pylon.'),
    'rm19/Auto3': ('탈다림이 수정탑에서 병력 %s기를 소환했습니다.', "The Tal'darim warped in %s units at their Pylon."),
    'rm19/Hint': ('기록 보관소 옆 댈람·정화자·탈다림 수정탑에서 동맹이 스스로 병력을 소환합니다.',
                  "The Daelaam, Purifiers and Tal'darim summon forces on their own at their Pylons beside the Archive."),
}


def sub1(t, a, b):
    assert t.count(a) == 1, (a[:70], t.count(a)); return t.replace(a, b)


def script(raw):
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    a = t.index("// ---- faction pylons"); b = t.index('bool gt_rmSupTimer_Func', a)
    t = t[:a] + NEW_PYLON + t[b:]
    t = sub1(t, '''bool gt_rmSupTimer_Func (bool testConds, bool runActions) {
    int k;
    fixed left;''', '''bool gt_rmSupTimer_Func (bool testConds, bool runActions) {
    int k;
    int n;
    fixed left;''')
    t = sub1(t, OLD_LOOP, NEW_LOOP)
    t = sub1(t, OLD_DLG, NEW_DLG)
    t = sub1(t, OLD_SEL, '')
    t = sub1(t, OLD_POS, NEW_POS)
    t = sub1(t, OLD_CREATE, NEW_CREATE)
    for gone in ('gf_rm19Label', 'gf_rm19Summon', 'gt_rm19Select_Func', 'gf_rm19Refresh', 'gv_rm19Dlg[k]'):
        assert gone not in t, gone
    return t.replace('\n', '\r\n').encode('utf-8')


def build(src, out):
    out = Path(out); assert not out.exists()
    with zipfile.ZipFile(src) as z:
        assert z.testzip() is None and OLD in z.read('metadata.txt').splitlines()
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW),
               M + 'mapscript.galaxy': script(z.read(M + 'mapscript.galaxy'))}
        ko = set_strings(z.read(KO), {k: f'{a} /// {b}' for k, (a, b) in STRINGS.items()})
        V35.gate('kokr', ko)
        rep[KO] = ko
        for loc in V35.OTHER_LOCALES:
            rep[f'{M}{loc}.sc2data/localizeddata/gamestrings.txt'] = V35.other_locale(ko)
        try:
            with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as w:
                for i in z.infolist():
                    w.writestr(copy.copy(i), rep.get(i.filename, z.read(i.filename)), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(out) as w: assert w.testzip() is None
        except BaseException:
            out.unlink(missing_ok=True); raise
    print(out)


if __name__ == '__main__':
    build(*sys.argv[1:])
