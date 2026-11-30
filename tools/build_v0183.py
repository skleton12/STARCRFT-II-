#!/usr/bin/env python3
"""0.18.2 -> 0.18.3 (TZeratul03): 동맹 병력이 제라툴에게 붙지 않게 (사용자 2026-11-30 "동맹들 제라툴에게 자꾸 붙지 않게 해줘").
- 지금까지 동맹(7 댈람·8 정화자·9 네라짐) 지휘가 제라툴 15칸 안 적을 먼저 치고, 할 일이 없으면 제라툴 6칸 밖 유닛을 제라툴 쪽으로 불러들였다.
- 이제 제라툴 위치는 쓰지 않는다: 동맹마다 (1) 자기 병력 중심 12칸 안 적 -> (2) 제라툴 연결체 18칸 안 적 -> (3) 8기 이상이면 가장 가까운 적 건물
  -> (4) 아니면 자기 병력 중심에서 가장 가까운 제라툴 연결체 앞 7칸(연결체가 없으면 제자리)으로, 명령이 없고 10칸 밖인 유닛만 한 번 모인다.
  (2)는 위협받는 연결체 중 그 병력에서 가장 가까운 곳 (코덱스 검토). 반경 시험값.
Usage: build_v0183.py <0.18.2 zip> <out>"""
import sys, zipfile
OLD, NEW = b'version=0.18.2', b'version=0.18.3'
F = 'TZeratul03.SC2Map/mapscript.galaxy'
R = [
('''    point c;
    unit s;
    string[4] line;''', '''    point c;
    unit s;
    unit tt;
    string[4] line;'''),
('''    home = Point(57.5, 36.5);
    if (gv_zeratul != null && UnitIsAlive(gv_zeratul)) { home = UnitGetPosition(gv_zeratul); }
    t = null;
    if (gv_zeratul != null && UnitIsAlive(gv_zeratul)) { t = gf_rmSupClosest(UnitGetPosition(gv_zeratul), 15.0, false); }
    if (t == null) {
        halls = UnitGroup("Nexus", 1, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32))), 0);
        for (i = UnitGroupCount(halls, c_unitCountAll); i > 0 && t == null; i -= 1) { t = gf_rmSupClosest(UnitGetPosition(UnitGroupUnit(halls, i)), 18.0, false); }
    }''', '''    // 0.18.3: Zeratul's position is not used (allies kept clinging to him)
    halls = UnitGroup("Nexus", 1, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32))), 0);'''),
('''        c = UnitGroupCenterOfGroup(army);
        if (t != null) {
            UnitGroupIssueOrder(army, OrderTargetingPoint(AbilityCommand("attack", 0), UnitGetPosition(t)), c_orderQueueReplace);
        }''', '''        c = UnitGroupCenterOfGroup(army);
        tt = gf_rmSupClosest(c, 12.0, false);
        if (tt == null) {
            // threat near Zeratul's nexuses: the threatened nexus closest to this army (Codex)
            home = null;
            for (i = UnitGroupCount(halls, c_unitCountAll); i > 0; i -= 1) {
                t = gf_rmSupClosest(UnitGetPosition(UnitGroupUnit(halls, i)), 18.0, false);
                if (t != null && (home == null || DistanceBetweenPoints(c, UnitGetPosition(UnitGroupUnit(halls, i))) < DistanceBetweenPoints(c, home))) { home = UnitGetPosition(UnitGroupUnit(halls, i)); tt = t; }
            }
        }
        if (tt != null) {
            UnitGroupIssueOrder(army, OrderTargetingPoint(AbilityCommand("attack", 0), UnitGetPosition(tt)), c_orderQueueReplace);
        }'''),
('''                // gather per unit: only stragglers farther than 6 from Zeratul get an attack-move back (no stop orders, Codex)
                for (n = UnitGroupCount(army, c_unitCountAll); n > 0; n -= 1) {
                    if (DistanceBetweenPoints(UnitGetPosition(UnitGroupUnit(army, n)), home) > 6.0) {''', '''                // 0.18.3: gather 7 in front of the nexus nearest to this army (not Zeratul, no nexus -> stay put);
                // only idle stragglers farther than 10 get one order, so nobody is re-ordered every 3 s (Codex)
                home = null;
                for (i = UnitGroupCount(halls, c_unitCountAll); i > 0; i -= 1) {
                    if (home == null || DistanceBetweenPoints(c, UnitGetPosition(UnitGroupUnit(halls, i))) < DistanceBetweenPoints(c, home)) { home = UnitGetPosition(UnitGroupUnit(halls, i)); }
                }
                if (home != null) {
                    // 7 in front of the nexus toward the army (army on top of it -> south); not passable -> the nexus itself (Codex)
                    if (DistanceBetweenPoints(c, home) > 1.0) { c = PointWithOffsetPolar(home, 7.0, AngleBetweenPoints(home, c)); }
                    else { c = PointWithOffsetPolar(home, 7.0, 270.0); }
                    if (PointPathingPassable(c)) { home = c; }
                }
                for (n = UnitGroupCount(army, c_unitCountAll); n > 0 && home != null; n -= 1) {
                    if (UnitOrderCount(UnitGroupUnit(army, n)) == 0 && DistanceBetweenPoints(UnitGetPosition(UnitGroupUnit(army, n)), home) > 10.0) {'''),
]
def build(src, out):
    with zipfile.ZipFile(src) as z:
        assert OLD in z.read('metadata.txt').splitlines()
        t = z.read(F).decode('utf-8')
        for a, b in R:
            if '\r\n' in t: a, b = a.replace('\n', '\r\n'), b.replace('\n', '\r\n')
            assert t.count(a) == 1, a[:60]
            t = t.replace(a, b)
        rep = {'metadata.txt': z.read('metadata.txt').replace(OLD, NEW), F: t.encode('utf-8')}
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as o:
            for i in z.infolist():
                o.writestr(i, rep.get(i.filename, z.read(i.filename)))
    with zipfile.ZipFile(out) as o: assert o.testzip() is None
if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
