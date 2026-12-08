#!/usr/bin/env python3
"""0.24.12: 고용소 황제의 증인 1기·생산 시간 40초, 탈다림 수비대 15초·탈다림 공격대 20초 (시험값).

사용자: "15초로 줄이고 방어로만 탈다림 병력 생산 공격병력도 따로 20초마다".
탈다림 맵 5개(TTychus01·TTosh02·TTychus02·TTychus04·TTychus05): 적 본진 수비대 보충 30 -> 15초.
수비대와 따로 20초마다 탈다림 공격대(수비대와 같은 탈다림 유닛 차례) 2/3/4/5 x 공세 시간 배수를
본진 앞에서 만들어 레이너 본진으로 공격 이동, 플레이어마다 동시 20/25/30/40기, 모드 시작 2분부터.

사용자: "황재의 증인 1기만 나오게 해주고 바로 나오게 하지말고 생성시간 있게 해줘".
고용소 맵 15개: SummonMercenaries Train7(0.21.6 황제의 증인, 0.24.2 무제한)에서 두 번째 RavenMengsk를
지우고 InfoArray에 Time="40"을 넣어 고용소 생산 대기열에서 40초 동안 만들어지게 한다.
충전·재사용 대기 없음(무제한)은 그대로. 고용 툴팁 갱신.
"""
import argparse, re, tempfile, zipfile
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))

MAPS = ['TTychus01', 'TTosh01', 'THanson01', 'TTosh02', 'THorner01', 'THorner02', 'THorner03', 'THorner04',
        'TTychus03', 'TTychus02', 'THanson02', 'THanson03A', 'THanson03B', 'TTychus04', 'TTychus05']
OLD, NEW = b'0.24.11', b'0.24.12'
TIME = 40
TIP = ('Button/Tooltip/RM21_HireWitness=황제의 증인 1기를 고용합니다. 고용소에서 %d초 동안 만들어집니다. 인구 2. '
       '충전·재사용 대기 없이 계속 고용할 수 있습니다. 탐지기입니다. 선전 모드로 바꾸면 움직일 수 없지만 시야와 탐지 범위가 '
       '넓어지고 주변 15 안 아군의 이동·공격 속도가 20%% 빨라집니다. 함선 장갑 업그레이드가 적용됩니다.<n/><n/>멩스크 협동전 비행선입니다. '
       '/// Hires 1 Imperial Witness, built at the Mercenary Compound in %d seconds. 2 supply. No charges or cooldown: hire as many as you like. '
       'Detector. In Propaganda Mode it cannot move, but gains sight and detection range and gives allies within 15 range '
       '+20%% movement and attack speed. Receives ship plating upgrades.<n/><n/>Mengsk co-op airship.') % (TIME, TIME)
LOCS = ['enus', 'dede', 'eses', 'esmx', 'frfr', 'itit', 'plpl', 'ptbr', 'ruru', 'zhcn', 'zhtw']


def patch(files):
    ch = []
    for m in MAPS:
        k = f'{m}.SC2Map/base.sc2data/gamedata/abildata.xml'
        t = files[k].decode('utf-8')
        blk = re.search(r'<CAbilTrain id="SummonMercenaries">.*?</CAbilTrain>', t, re.S)
        b = blk.group(0)
        ia = re.search(r'<InfoArray index="Train7">(.*?)</InfoArray>', b, re.S)
        assert ia and 'RavenMengsk' in ia.group(1), m
        inner = re.sub(r'\s*<Unit index="1" value="RavenMengsk" />', '\n            <Unit index="1" removed="1" />', ia.group(1))
        assert inner.count('RavenMengsk') == 1 and 'removed' in inner, m
        b2 = b.replace(ia.group(0), f'<InfoArray index="Train7" Time="{TIME}" Effect="">{inner}</InfoArray>')
        files[k] = t.replace(b, b2).encode('utf-8'); ch.append(k)
        ko = f'{m}.SC2Map/kokr.sc2data/localizeddata/gamestrings.txt'
        s = files[ko].decode('utf-8-sig')
        s2, n = re.subn(r'^Button/Tooltip/RM21_HireWitness=[^\r\n]*', lambda _: TIP, s, flags=re.M)
        assert n == 1, m
        files[ko] = ('﻿' + s2 if files[ko].startswith(b'\xef\xbb\xbf') else s2).encode('utf-8'); ch.append(ko)
        en = TIP.split(' /// ', 1)[1]
        for L in LOCS:
            lk = f'{m}.SC2Map/{L}.sc2data/localizeddata/gamestrings.txt'
            if lk not in files: continue
            raw = files[lk]; bom = raw.startswith(b'\xef\xbb\xbf'); s = raw.decode('utf-8-sig')
            s2, n = re.subn(r'^Button/Tooltip/RM21_HireWitness=[^\r\n]*', lambda _: 'Button/Tooltip/RM21_HireWitness=' + en, s, flags=re.M)
            assert n == 1, (m, L)
            files[lk] = (('﻿' if bom else '') + s2).encode('utf-8'); ch.append(lk)
    return ch

TAL = ['TTychus01', 'TTosh02', 'TTychus02', 'TTychus04', 'TTychus05']
ATK = """
// 0.24.12 (user 2026-12-08): Tal'darim attack squads every 20 s, separate from the garrison (trial).
unitgroup[16] gv_rmAtk;
int[16] gv_rmAtkMade;
int gf_rmAtkCap () { return libNtve_gf_DifficultyValueInt(20, 25, 30, 40); }

bool gt_rmAtkTop_Func (bool testConds, bool runActions) {
    int p;
    int k;
    int n;
    int used = 0;
    unit h;
    unit u;
    point pt;
    point at;
    point home;
    string kind;
    if (!runActions || (GameGetMissionTime() - gv_rmRampT0) < 120.0) { return true; }
    home = gf_rmVHTarget();
    if (home == null) { return true; }
    for (p = 2; p <= 15; p += 1) {
        if (gv_rmAtk[p] != null) {
            for (k = UnitGroupCount(gv_rmAtk[p], c_unitCountAll); k > 0; k -= 1) {
                u = UnitGroupUnit(gv_rmAtk[p], k);
                if (UnitIsAlive(u) && UnitOrderCount(u) == 0) { UnitIssueOrder(u, OrderTargetingPoint(AbilityCommand("attack", 0), home), c_orderQueueReplace); }
            }
        }
        if (!gv_rmEHOn[p] || PlayerRace(p) != "Prot" || used >= gv_rmGuardMaxPlayers) { continue; }
        h = gf_rmVHHall(p);
        if (h == null) { continue; }
        used += 1;
        if (gv_rmAtk[p] == null) { gv_rmAtk[p] = UnitGroupEmpty(); }
        pt = gf_rmGuardPt(p, h);
        n = FixedToInt(Ceiling(IntToFixed(libNtve_gf_DifficultyValueInt(2, 3, 4, 5)) * gf_rmWaveRamp()));
        for (k = 0; k < n && UnitGroupCount(gv_rmAtk[p], c_unitCountAlive) < gf_rmAtkCap(); k += 1) {
            kind = gf_rmGuardKind(p, gv_rmAtkMade[p]);
            gv_rmAtkMade[p] += 1;
            at = UnitTypePlacementFromPoint(kind, p, pt, 8.0);
            if (at == null || !PointPathingPassable(at) || !PointPathingIsConnected(at, home)) { continue; }
            UnitCreate(1, kind, 0, p, at, 270.0);
            u = UnitLastCreated();
            if (u == null) { continue; }
            AISetUnitScriptControlled(u, true);
            UnitGroupAdd(gv_rmAtk[p], u);
            UnitIssueOrder(u, OrderTargetingPoint(AbilityCommand("attack", 0), home), c_orderQueueReplace);
        }
    }
    return true;
}
"""


def patch_tal(files):
    ch = []
    for m in TAL:
        k = f'{m}.SC2Map/mapscript.galaxy'
        s = files[k].decode('utf-8')
        old = 'TriggerAddEventTimePeriodic(TriggerCreate("gt_rmGuardTop_Func"), 30.0, c_timeGame);'
        assert s.count(old) == 1, m
        s = s.replace(old, old.replace('30.0', '15.0') + '\n    TriggerAddEventTimePeriodic(TriggerCreate("gt_rmAtkTop_Func"), 20.0, c_timeGame);')
        anchor = 'void gf_rmGuardStart () {'
        i = s.index(anchor, s.index('bool gt_rmGuardAct_Func'))
        s = s[:i] + ATK.lstrip('\n') + '\n' + s[i:]
        files[k] = s.encode('utf-8'); ch.append(k)
    return ch


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src', type=Path); ap.add_argument('dst', type=Path); a = ap.parse_args()
    if a.dst.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(a.src) as zi:
        files = {i.filename: zi.read(i) for i in zi.infolist()}; order = [i.filename for i in zi.infolist()]; dates = {i.filename: i.date_time for i in zi.infolist()}
    assert OLD in files['metadata.txt']; files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
    changed = patch(files) + patch_tal(files)
    with zipfile.ZipFile(a.dst, 'x', zipfile.ZIP_DEFLATED) as zo:
        for name in order:
            z = zipfile.ZipInfo(name, dates[name]); z.external_attr = 0o644 << 16; z.compress_type = zipfile.ZIP_DEFLATED
            zo.writestr(z, files[name])
    print(a.dst, len(changed), 'changed')


if __name__ == '__main__':
    main()
