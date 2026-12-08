#!/usr/bin/env python3
"""0.25.2 -> 0.25.3: Char (TValerian01) Dominion ally base flow.

User 2026-12-08: "남쪽 기지 정리되면 점막 사그러지게 하고 그곳에 동맹 자치령 기지 건설하게 해줘
그리고 저그 공격하게 만드삼 병력 뽑고".
- The south(-west) zerg base (player 6) counts as cleared no matter who destroys it (Raynor, allies or
  the Dominion) and even while the Dominion is still gathering or has no army yet.
- On clearing, leftover creep tumors of enemy players within 34 of the base are killed and the creep is
  removed permanently (CreepModify), then the Dominion base goes up as before. Creep is cleared again
  when the base completes.
- Dominion production every 30 -> 20 s; raids on the nearest zerg structure start at 12 units (was 20)
  and pull back below 5 (was 8); raids only once the base is complete. All trial values.
Usage: build_v0_25_3.py <0.25.2 zip> <new out zip>
"""
import copy, sys, zipfile
from pathlib import Path

OLD, NEW = b'version=0.25.2', b'version=0.25.3'
SCR = 'TValerian01.SC2Map/mapscript.galaxy'
LANGS = ('kokr', 'enus', 'dede', 'eses', 'esmx', 'frfr', 'itit', 'plpl', 'ptbr', 'ruru', 'zhcn', 'zhtw')
KO_BUILD = '남쪽 저그 기지를 정화했습니다. 점막이 걷히고 자치령이 그 자리에 기지를 세웁니다.'
EN_BUILD = 'The southern zerg base is purged. The creep recedes and the Dominion is building a base there.'

CLEAR = '''void gf_rm25ClearCreep () {
    // 0.25.3: kill leftover creep tumors near the purged base and clear its creep (trial radius 34).
    unitgroup g;
    unit u;
    int p;
    int i;
    string t;
    for (p = 2; p <= 15; p += 1) {
        if (!gf_m25_IsEnemy(p)) { continue; }
        g = UnitGroup(null, p, RegionCircle(gv_rm25SW, 34.0), UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32))), 0);
        for (i = UnitGroupCount(g, c_unitCountAll); i > 0; i -= 1) {
            u = UnitGroupUnit(g, i);
            t = UnitGetType(u);
            if (t == "CreepTumor" || t == "CreepTumorBurrowed" || t == "CreepTumorQueen") { UnitKill(u); }
        }
    }
    CreepModify(gv_rm25SW, 34.0, false, true);  // permanent removal also clears the map's permanent creep
}

int gf_rm25SWAny () {
    // 0.25.3 (codex): clear check also counts hidden/invulnerable south-base structures.
    unitgroup g = UnitGroup(null, 6, RegionCircle(gv_rm25SW, 30.0), UnitFilter((1 << c_targetFilterStructure), 0, 0, (1 << (c_targetFilterDead - 32))), 0);
    int n = 0;
    int i;
    string t;
    for (i = 1; i <= UnitGroupCount(g, c_unitCountAll); i += 1) {
        t = UnitGetType(UnitGroupUnit(g, i));
        if (t != "CreepTumor" && t != "CreepTumorBurrowed" && t != "CreepTumorQueen" && t != "Food1000") { n += 1; }
    }
    return n;
}

'''

EARLY = '''    // 0.25.3: the south base counts as cleared whoever destroys it, even before the Dominion gathers.
    if (gv_rm25Phase <= 1 && gf_rm25SWAny() == 0) {
        gv_rm25Phase = 2;
        gf_rm25BuildStart();
        gf_rm25Msg("rm25/DomBuild");
        gf_rm25Order(gf_rm25Army(), gv_rm25Front, true);
        return true;
    }
'''


def rep(t, a, b, n=1):
    assert t.count(a) == n, (a, t.count(a))
    return t.replace(a, b)


def script(raw):
    t = raw.decode('utf-8')
    nl = '\r\n' if 'void gf_rm25BuildStart () {\r\n' in t else '\n'
    L = lambda s: s.replace('\n', nl)
    assert 'gf_rm25ClearCreep' not in t
    t = rep(t, L('void gf_rm25BuildStart () {\n    gv_rm25BN = 0;\n'),
            L(CLEAR + 'void gf_rm25BuildStart () {\n    gf_rm25ClearCreep();\n    gv_rm25BN = 0;\n'))
    t = rep(t, L('        gv_rm25Phase = 3;\n'), L('        gv_rm25Phase = 3;\n        gf_rm25ClearCreep();\n'))
    t = rep(t, L('    army = gf_rm25Army();\n    n = UnitGroupCount(army, c_unitCountAlive);\n    if (n == 0) { return true; }\n'),
            L(EARLY + '    army = gf_rm25Army();\n    n = UnitGroupCount(army, c_unitCountAlive);\n    if (n == 0) { return true; }\n'))
    t = rep(t, 'gv_rm25NextMake = GameGetMissionTime() + 30.0;', 'gv_rm25NextMake = GameGetMissionTime() + 20.0;')
    t = rep(t, 'if (gv_rm25Raid && n < 8) {', 'if (gv_rm25Raid && n < 5) {')
    t = rep(t, 'if (!gv_rm25Raid && n >= 20) { gv_rm25Raid = true; }', 'if (!gv_rm25Raid && n >= 12 && gv_rm25Phase == 3) { gv_rm25Raid = true; }')
    # Codex: the phase-1 path must not start construction on its own (it ignores hidden/invulnerable
    # structures); the early gf_rm25SWAny check is the only clear trigger. Hold near the base instead.
    t = rep(t, L('''        s = gf_rm25SWLeft();
        if (UnitGroupCount(s, c_unitCountAlive) == 0) {
            gv_rm25Phase = 2;
            gf_rm25BuildStart();
            gf_rm25Msg("rm25/DomBuild");
            gf_rm25Order(army, gv_rm25Front, true);
            return true;
        }
'''), L('''        s = gf_rm25SWLeft();
        if (UnitGroupCount(s, c_unitCountAlive) == 0) {
            gf_rm25Order(army, gv_rm25SW, false);
            return true;
        }
'''))
    # Codex: end a raid as soon as the army drops below 5, even during base defense.
    t = rep(t, L('    e = gf_rm25Foes(gv_rm25SW, 22.0);\n'),
            L('    if (gv_rm25Raid && n < 5) { gv_rm25Raid = false; }\n    e = gf_rm25Foes(gv_rm25SW, 22.0);\n'))
    return t.encode('utf-8')


def strings(raw, lang):
    t = raw.decode('utf-8-sig')
    pre = raw.startswith(b'\xef\xbb\xbf')
    lines = t.split('\n')
    hit = 0
    for i, s in enumerate(lines):
        if s.startswith('rm25/DomBuild='):
            end = '\r' if s.endswith('\r') else ''
            v = (KO_BUILD + ' /// ' + EN_BUILD) if lang == 'kokr' else EN_BUILD
            lines[i] = 'rm25/DomBuild=' + v + end
            hit += 1
    assert hit == 1, lang
    out = '\n'.join(lines).encode('utf-8')
    return (b'\xef\xbb\xbf' + out) if pre else out


def build(src, out):
    if out.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(src) as prev:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt')
        files = {k: prev.read(k) for k in prev.namelist()}
        files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
        files[SCR] = script(files[SCR])
        changed = {'metadata.txt', SCR}
        for lg in LANGS:
            k = f'TValerian01.SC2Map/{lg}.sc2data/localizeddata/gamestrings.txt'
            files[k] = strings(files[k], lg); changed.add(k)
        with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for info in prev.infolist(): z.writestr(copy.copy(info), files[info.filename])
        with zipfile.ZipFile(out) as z:
            assert z.testzip() is None and z.namelist() == prev.namelist()
            for k in prev.namelist():
                if k not in changed: assert z.read(k) == prev.read(k), k
    print(out)


if __name__ == '__main__':
    build(Path(sys.argv[1]), Path(sys.argv[2]))
