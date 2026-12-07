#!/usr/bin/env python3
"""0.23.5 -> 0.24.1: 뉴 폴섬 '유령의 기회'(TTosh03B, 노바 편) 추가 (사용자 2026-11-25 "둘다 만드는데", 0.10.3 "데하카는 노바미션",
2026-12-07 "유령의 기회는 이미 만들어 놨어야 정상아님" — 0.10.x에서 미뤄 두고 빠뜨린 것).

원본: maps/original_wol/ttosh03b (사용자 드라이브의 블리자드 캠페인 추출본). 지형·오브젝트 배치·트리거 그대로.
원작: 1 레이너 특공대(노바 + 해병·의무관 분대, 기지 없음), 2 토시 패거리(적), 3 지원 수송선(내리면 1번 것), 4 노바(연출),
5 표본, 6 도난당한 자치령 기술, 7 장벽. 동맹 플레이어는 넣지 않는다 (탈옥과 같은 영웅 미션, NO_ALLY_MAPS).
- 데하카(협동전, 0.10.1~0.10.2에서 탈옥 맵에 이식해 둔 데이터)를 플레이어 1 영웅으로 게임 시작(연출 뒤) 노바 옆에 만든다.
  부활 없음. 도약(Q)·위협의 포효(W)·불타는 숨결(E)·깊은 땅굴(D). 데이터·문자열·단축키는 탈옥(TTosh03A) 맵의 현재 판.
- 레이너 병력은 용병 (3장): 시작 해병 14 -> 전쟁광(WarPig), 의무관 4 -> 용병 의무관(MercMedic, 카스타나 맵 데이터),
  지원 수송선 사신 -> 죽음의 우두머리(MercReaper, 레드스톤 맵 데이터), 공성 전차 -> 공성 파괴단(SiegeBreaker).
  원작 스크립트의 사신 수·처치 확인은 죽음의 우두머리로.
- 업적 끔. 다른 11개 언어는 kokr 영어 부분. 7-1 적 강화는 탈옥처럼 아직 없음 (사용자 결정 대기).
Game not run.

Usage: python3 tools/build_v0_24_1.py <0.23.5 zip> <ttosh03b folder> <new output zip>
"""
import argparse, copy, re, shutil, subprocess, sys, tempfile, zipfile
import xml.etree.ElementTree as E
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v035 as V35
import build_v0101 as B

OLD, NEW = b'version=0.23.5', b'version=0.24.1'
M = 'TTosh03B.SC2Map'
PORTS = [  # (source map, roots, extra closure options)
    ('TTosh03A.SC2Map', 'DehakaCoop', ['reverse=Dehaka|Mammoth', 'rm', 'skip=^RM10_Sup']),
    ('THorner05S.SC2Map', 'MercMedic', []),
    ('TTosh01.SC2Map', 'MercReaper,Reaper_Land', ['allow=^Reaper_Land$']),
]
STR = {'Param/Value/RM24_Hero': '데하카가 합류했습니다. /// Dehaka has joined you.'}
COOP = B.S / 'starcoop/starcoop.sc2mod/base.sc2data/gamedata'

SCRIPT = '''// 0.24.1 (user 2026-11-25 / 2026-12-07): Ghost of a Chance - Dehaka joins Nova as a player hero, no revive.
// Each platform keeps only Nova; Dehaka is spared from the clean-ups and follows Nova (codex review).
unit gv_rm24Dehaka;

void gf_rm24Follow () {
    point c = UnitGetPosition(gv_nova);
    point p;
    if (gv_rm24Dehaka == null || !UnitIsAlive(gv_rm24Dehaka)) { return; }
    p = UnitTypePlacementFromPoint("DehakaCoop", 1, Point(PointGetX(c) - 2.5, PointGetY(c) - 2.0), 6.0);
    if (p == null || !PointPathingPassable(p) || !PointPathingIsConnected(p, c)) { p = c; }
    UnitIssueOrder(gv_rm24Dehaka, Order(AbilityCommand("stop", 0)), c_orderQueueReplace);
    UnitSetPosition(gv_rm24Dehaka, p, false);
    libNtve_gf_ShowHideUnit(gv_rm24Dehaka, true);
}

void gf_rm24Hero () {
    point c = UnitGetPosition(gv_nova);
    point p = UnitTypePlacementFromPoint("DehakaCoop", 1, Point(PointGetX(c) - 2.5, PointGetY(c) - 2.0), 6.0);
    if (p == null || !PointPathingPassable(p) || !PointPathingIsConnected(p, c)) { p = c; }
    UnitCreate(1, "DehakaCoop", c_unitCreateIgnorePlacement, 1, p, 270.0);
    if (UnitLastCreated() == null) { UnitCreate(1, "DehakaCoop", c_unitCreateIgnorePlacement, 1, c, 270.0); }
    gv_rm24Dehaka = UnitLastCreated();
    UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaSubtitle, StringExternal("Param/Value/RM24_Hero"));
}

'''


def closure(gd, src, roots, opts):
    out = subprocess.run([sys.executable, str(HERE / 'catalog_closure.py'), str(src / 'base.sc2data/gamedata'), roots,
                          ','.join(map(str, B.BASE))] + opts, check=True, capture_output=True, text=True).stdout
    items, ids = {}, set()
    for line in out.splitlines():
        i, files = line.split(' ', 1); ids.add(i)
        for fn in files.split(','): items.setdefault(fn, []).append(i)
    print(roots, 'records', B.add_records(gd, src / 'base.sc2data/gamedata', items))
    return ids


def exclusivity(gd):
    have = set()
    for f in [gd / 'soundexclusivitydata.xml'] + [d / 'soundexclusivitydata.xml' for d in B.BASE]:
        if f.exists(): have |= set(re.findall(r'\bid="([^"]+)"', f.read_text('utf-8', 'replace')))
    sd = gd / 'sounddata.xml'
    used = set(re.findall(r'<Exclusivity value="([^"]+)"', sd.read_text('utf-8'))) if sd.exists() else set()
    need = sorted(used - have)
    if need: B.add_records(gd, COOP, {'soundexclusivitydata.xml': need})
    print('exclusivity', need)


def fixups(gd):
    # MercMedic comes from Castanar: drop the mod research passives / stabilizer guard it points at (not in this map).
    u = gd / 'unitdata.xml'; t = u.read_text('utf-8')
    t2 = re.sub(r'\s*<LayoutButtons Face="RMP_[^"]*"[^>]*/>', '', t); assert t2 != t; u.write_text(t2, 'utf-8')
    e = gd / 'effectdata.xml'; t = e.read_text('utf-8')
    t2 = t.replace('\n        <EffectArray value="RMC_StabilizerGuardAB" />', ''); assert t2 != t; e.write_text(t2, 'utf-8')


def objects(m):
    p = m / 'objects'; t = p.read_text('utf-8')
    n = {'Marine': 0, 'Medic': 0}
    def rep(mm):
        el = mm.group(0)
        if 'Player="1"' not in el: return el
        ut = re.search(r'UnitType="(Marine|Medic)"', el)
        if not ut: return el
        n[ut.group(1)] += 1
        return el.replace(ut.group(0), 'UnitType="%s"' % ('WarPig' if ut.group(1) == 'Marine' else 'MercMedic'))
    t = re.sub(r'<ObjectUnit [^>]*>', rep, t)
    assert n == {'Marine': 14, 'Medic': 4}, n
    p.write_text(t, 'utf-8')


def script(t):
    def rep(a, b, n=1):
        nonlocal t
        assert t.count(a) == n, (a[:80], t.count(a)); t = t.replace(a, b)
    rep('UnitCargoCreate(UnitLastCreated(), "Reaper", 4);', 'UnitCargoCreate(UnitLastCreated(), "MercReaper", 4);', 2)
    rep('UnitCargoCreate(UnitLastCreated(), "SiegeTank", 1);', 'UnitCargoCreate(UnitLastCreated(), "SiegeBreaker", 1);', 2)
    rep('UnitCargoCreate(UnitLastCreated(), "Reaper", 6);', 'UnitCargoCreate(UnitLastCreated(), "MercReaper", 6);')
    rep('TechTreeUnitCount(gv_pLAYER01_USER, "Reaper", c_techCountCompleteOnly)', 'TechTreeUnitCount(gv_pLAYER01_USER, "MercReaper", c_techCountCompleteOnly)', 2)
    rep('(UnitGetType(libNtve_gf_KillingUnit()) == "Reaper")', '(UnitGetType(libNtve_gf_KillingUnit()) == "MercReaper")')
    rep('libCamp_gf_AddUnitTypeToUnitHelpPanel("SiegeTank", false, gv_pLAYER01_USER);', 'libCamp_gf_AddUnitTypeToUnitHelpPanel("SiegeBreaker", false, gv_pLAYER01_USER);')
    rep('    UnitGroupRemove(gv_p1DoneOldUnits, gv_nova);\n', '    UnitGroupRemove(gv_p1DoneOldUnits, gv_nova);\n    UnitGroupRemove(gv_p1DoneOldUnits, gv_rm24Dehaka);\n')
    rep('    UnitGroupRemove(gv_p2DoneOldUnits, gv_nova);\n', '    UnitGroupRemove(gv_p2DoneOldUnits, gv_nova);\n    UnitGroupRemove(gv_p2DoneOldUnits, gv_rm24Dehaka);\n')
    rep('        if ((auto9B7D66E9_var != gv_nova)) {', '        if ((auto9B7D66E9_var != gv_nova) && (auto9B7D66E9_var != gv_rm24Dehaka)) {')
    rep('    UnitGroupRemove(lv_lingerers, gv_nova);\n', '    UnitGroupRemove(lv_lingerers, gv_nova);\n    UnitGroupRemove(lv_lingerers, gv_rm24Dehaka);\n')
    for pt in (4, 750, 752):
        rep(f'    UnitSetPosition(gv_nova, PointFromId({pt}), false);\n', f'    UnitSetPosition(gv_nova, PointFromId({pt}), false);\n    gf_rm24Follow();\n')
    g = 'auto51D699B1_g = UnitGroup("Marine", c_playerAny, RegionFromId(64), UnitFilter(0, 0, (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32))), 0);\n'
    rep('    ' + g, '    ' + g + '    UnitGroupAddUnitGroup(auto51D699B1_g, UnitGroup("WarPig", c_playerAny, RegionFromId(64), UnitFilter(0, 0, (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32))), 0));  // RM 0.24.1\n')
    a = '//--------------------------------------------------------------------------------------------------\n// Trigger: '
    i = t.index(a); t = t[:i] + SCRIPT + t[i:]
    rep('bool gt_StartGameQ_Func (bool testConds, bool runActions) {\n    // Automatic Variable Declarations\n    // Actions\n    if (!runActions) {\n        return true;\n    }\n\n',
        'bool gt_StartGameQ_Func (bool testConds, bool runActions) {\n    // Automatic Variable Declarations\n    // Actions\n    if (!runActions) {\n        return true;\n    }\n\n    gf_rm24Hero();\n')
    rep('void InitMap () {\n    InitLibs();', 'void InitMap () {\n    AchievementsDisable(1);\n    InitLibs();')
    assert '"Reaper"' not in t.replace('UnitGetType(libNtve_gf_KillingUnit())', '')
    return t


def build(source, folder, output):
    if output.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(source) as prev, tempfile.TemporaryDirectory() as tmp:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt').splitlines()
        root = Path(tmp)
        prev.extractall(root)
        m = root / M
        assert not m.exists()
        shutil.copytree(folder, m)
        gd = m / 'base.sc2data/gamedata'
        ids, ks, kh = set(), {}, {}
        for src, roots, opts in PORTS:
            got = closure(gd, root / src, roots, opts); ids |= got
            s = (root / src / 'kokr.sc2data/localizeddata/gamestrings.txt').read_bytes().decode('utf-8-sig')
            h = (root / src / 'kokr.sc2data/localizeddata/gamehotkeys.txt').read_bytes().decode('utf-8-sig')
            for k, v in B.strip_lines(s, got).items(): ks.setdefault(k, v)
            for k, v in B.strip_lines(h, got).items(): kh.setdefault(k, v)
        exclusivity(gd)
        fixups(gd)
        objects(m)
        sp = m / 'mapscript.galaxy'; raw = sp.read_bytes().decode('utf-8-sig'); nl = '\r\n' if '\r\n' in raw else '\n'
        assert 'AchievementsDisable' not in raw
        sp.write_bytes(script(raw.replace('\r\n', '\n')).replace('\n', nl).encode('utf-8'))
        ko = m / 'kokr.sc2data/localizeddata/gamestrings.txt'
        B.add_lines(ko, {k: v for k, v in ks.items() if not k.startswith('Param/')})
        B.add_lines(ko, STR)
        ko.write_bytes(V35.fix_kokr(ko.read_bytes(), {}, V35.english_sources())[0])
        V35.gate('kokr', ko.read_bytes())
        for loc in V35.OTHER_LOCALES:
            q = m / f'{loc}.sc2data/localizeddata/gamestrings.txt'; q.parent.mkdir(parents=True, exist_ok=True)
            q.write_bytes(V35.other_locale(ko.read_bytes()))
        for loc in B.LOCALES:
            B.add_lines(m / f'{loc}.sc2data/localizeddata/gamehotkeys.txt', kh)
        (root / 'metadata.txt').write_bytes((root / 'metadata.txt').read_bytes().replace(OLD, NEW))
        for f in m.rglob('*.xml'): E.parse(f)
        E.parse(m / 'objects')
        names = prev.namelist()
        extra = sorted(str(p.relative_to(root)).replace('\\', '/') for p in m.rglob('*') if p.is_file())
        try:
            with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as out:
                for info in prev.infolist(): out.writestr(copy.copy(info), (root / info.filename).read_bytes())
                for f in extra:
                    zi = zipfile.ZipInfo(f, (2026, 12, 7, 0, 0, 0)); zi.external_attr = 0o644 << 16
                    out.writestr(zi, (root / f).read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(output) as out:
                assert out.testzip() is None
                for n in names:
                    if n != 'metadata.txt': assert out.read(n) == prev.read(n), n
        except BaseException:
            output.unlink(missing_ok=True); raise
    print(output, len(extra), 'new files')


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('source', type=Path); a.add_argument('folder', type=Path); a.add_argument('output', type=Path)
    a = a.parse_args(); build(a.source, a.folder, a.output)
