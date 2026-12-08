#!/usr/bin/env python3
"""0.24.10 -> 0.24.11: 탈다림 적 방어 병력 = 탈다림 유닛 + 탈다림 모선
(사용자 2026-12-08 "탈다림이 약해 우리 동맹이 쎄고 그러니 방어 병력을 탈다림 병력으로 바꿔줘 모선도").

탈다림이 적인 5개 맵(4 어부지리 TTychus01, 7 정글의 법칙 TTosh02, 15 발굴 작업 TTychus02, 22 초신성 TTychus04,
23 공허의 나락 TTychus05):
  - 공허 캠페인 탈다림 유닛 5종을 port_units로 이식: 승천자(HighTemplarTaldarim), 피의 사냥꾼(DarkTemplarTaldarim),
    선봉대(ImmortalTaldarim), 분노수호자(ColossusTaldarim), 파멸자(VoidRayTaldarim). 능력치는 공허 캠페인 그대로.
  - 적 본진 수비대(0.12.14/0.24.3, gf_rmGuardKind)의 프로토스 줄: 광전사·추적자 -> 피의 사냥꾼·승천자·선봉대·피의 사냥꾼·
    분노수호자·파멸자를 차례로 (상한 수는 그대로, 시험값).
  - 수비대마다 탈다림 모선 1기: 수비대 보충 때 그 적에게 살아 있는 모선이 없으면 본진 앞에 만든다. 죽으면 180초 뒤 다시
    (시험값). 유닛은 자날 모선(Mothership: 소용돌이·대규모 소환·은폐장)이고 외형만 공허 캠페인 탈다림 모선
    (MotherShip_Taldarim.m3, 초상화·파괴 모델 포함). 이 맵들에서 모선은 적만 쓴다.
  - 프로토스 적 방어 소환(0.21.1, 초신성·공허의 나락): 광전사 -> 피의 사냥꾼, 추적자 -> 승천자, 파수기 -> 파멸자,
    불멸자 -> 선봉대.
Game not run.

Usage: python3 tools/build_v0_24_11.py <0.24.10 zip> <new output zip>
"""
import argparse, re, subprocess, sys, tempfile, zipfile
import xml.etree.ElementTree as E
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v035 as V35
import build_v0101 as V1
from build_v0111 import GD, KO
from build_v062 import set_lines
from build_v092 import end_insert

OLD, NEW = b'version=0.24.10', b'version=0.24.11'
MAPS = ['TTychus01', 'TTosh02', 'TTychus02', 'TTychus04', 'TTychus05']
PD_MAPS = {'TTychus04', 'TTychus05'}
UNITS = ['HighTemplarTaldarim', 'DarkTemplarTaldarim', 'ImmortalTaldarim', 'ColossusTaldarim', 'VoidRayTaldarim']
VOID_GD = Path(__file__).resolve().parent.parent / 'source/void.sc2campaign/base.sc2data/gamedata'
VOID_MODELS = VOID_GD / 'modeldata.xml'
# leaves port_units does not reach (Codex): Destroyer charge switch + stack validators, Vanguard launch attach pattern
LEAF_ROOTS = ('VoidRayChargeBeamCounterCheck,AMPatternImmortalTaldarim,VoidRayChargeBeamCounterCheckPhase2Ready,'
              'VoidRayChargeBeamCounterCheckPhase3Ready')
# small leaves copied as-is (following them would pull Alarak campaign chains)
LEAF_DIRECT = {'validatordata.xml': ['NoVoidRayChargeBeamPhase2', 'NoVoidRayChargeBeamPhase3'], 'behaviordata.xml': ['TimeStopImmune']}
# co-op Alarak / Vorazun prestige leftovers (not in these maps): drop the lines that point at them (Codex)
COOP_LINES = re.compile(r'\n[ \t]*<[^\n]*(?:HaveAlarakVanguardIncreaseSplashArea|CommanderPrestigeVorazunStasis|'
                        r'AlarakSupplicantSacrificeCDR|TargetNonHeroicWithoutVorazunStasisPrestige|AlarakVanguardIncreaseSplashArea|NotHaveAlarakPsiOrb|'
                        r'VoidHighTemplarPsiOrbFinalDamage|AlarakACMothershipVoidrayHangar|CommanderPrestigeAlarakMech)[^\n]*/>')

STR = {
    'Unit/Name/HighTemplarTaldarim': '승천자 /// Ascendant',
    'Unit/Name/DarkTemplarTaldarim': '피의 사냥꾼 /// Blood Hunter',
    'Unit/Name/ImmortalTaldarim': '선봉대 /// Vanguard',
    'Unit/Name/ColossusTaldarim': '분노수호자 /// Wrathwalker',
    'Unit/Name/VoidRayTaldarim': '파멸자 /// Destroyer',
    'Unit/Name/Mothership': '탈다림 모선 /// Tal\'darim Mothership',
    'Weapon/Name/Ascendant': '사이오닉 구체 /// Psionic Orb',
    'Weapon/Name/DarkTemplarTaldarim': '차원 칼날 /// Warp Blades',
    'Weapon/Name/ImmortalTaldarim': '분열 포 /// Disruption Cannon',
    'Weapon/Name/ColossusTaldarimChargedBeam': '충전 광선 /// Charged Beam',
    'Weapon/Name/ColossusTaldarimChargedBeamFast': '충전 광선 /// Charged Beam',
    'Weapon/Name/VoidRayChargeBeamBounce': '튕기는 분열 광선 /// Bouncing Disruption Beam',
}

GUARD_OLD = '    if (r == "Prot") { if (ModI(n, 2) == 1) { return "Stalker"; } return "Zealot"; }\n'
GUARD_NEW = ('    // 0.24.11 (user 2026-12-08): Tal\'darim garrison units (trial)\n'
             '    if (r == "Prot") {\n'
             '        if (ModI(n, 6) == 1) { return "HighTemplarTaldarim"; }\n'
             '        if (ModI(n, 6) == 2) { return "ImmortalTaldarim"; }\n'
             '        if (ModI(n, 6) == 4) { return "ColossusTaldarim"; }\n'
             '        if (ModI(n, 6) == 5) { return "VoidRayTaldarim"; }\n'
             '        return "DarkTemplarTaldarim";\n'
             '    }\n')
MOM_DECL = ('// 0.24.11 (user 2026-12-08): one Tal\'darim mothership per Protoss garrison, 180 s respawn (trial).\n'
            'unit[16] gv_rmMom;\n'
            'fixed[16] gv_rmMomDead;\n'
            'const fixed gv_rmMomRespawn = 180.0;\n\n'
            'void gf_rmMomDeadCheck (int p) {\n'
            '    if (gv_rmMom[p] != null && !UnitIsAlive(gv_rmMom[p])) { gv_rmMom[p] = null; gv_rmMomDead[p] = GameGetMissionTime(); }\n'
            '}\n\n'
            '// slot kept free for the mothership while it is dead, so the garrison stays at its cap (Codex)\n'
            'int gf_rmMomSlot (int p) {\n'
            '    if (PlayerRace(p) != "Prot") { return 0; }\n'
            '    if (gv_rmMom[p] != null && UnitIsAlive(gv_rmMom[p])) { return 0; }\n'
            '    return 1;\n'
            '}\n\n'
            'void gf_rmMomCheck (int p, point pt, point home) {\n'
            '    point at;\n'
            '    if (PlayerRace(p) != "Prot") { return; }\n'
            '    if (gv_rmMom[p] != null && UnitIsAlive(gv_rmMom[p])) {\n'
            '        if (!UnitGroupHasUnit(gv_rmGuard[p], gv_rmMom[p])) { AISetUnitScriptControlled(gv_rmMom[p], true); UnitGroupAdd(gv_rmGuard[p], gv_rmMom[p]); }\n'
            '        return;\n'
            '    }\n'
            '    gf_rmMomDeadCheck(p);\n'
            '    if (gv_rmMomDead[p] > 0.0 && (GameGetMissionTime() - gv_rmMomDead[p]) < gv_rmMomRespawn) { return; }\n'
            '    at = UnitTypePlacementFromPoint("Mothership", p, pt, 8.0);\n'
            '    if (at == null) { at = pt; }\n'
            '    UnitCreate(1, "Mothership", 0, p, at, 270.0);\n'
            '    if (UnitLastCreated() == null) { return; }\n'
            '    gv_rmMom[p] = UnitLastCreated();\n'
            '    AISetUnitScriptControlled(gv_rmMom[p], true);\n'
            '    UnitGroupAdd(gv_rmGuard[p], gv_rmMom[p]);\n'
            '}\n\n')
TOP_OLD = ('        if (gf_rmGuardIntrudersFor(p, UnitGetPosition(h), 25.0)) { continue; }\n'
           '        for (k = UnitGroupCount(gv_rmGuard[p], c_unitCountAlive); k < gf_rmGuardCap(); k += 1) {\n')
TOP_NEW = ('        if (gf_rmGuardIntrudersFor(p, UnitGetPosition(h), 25.0)) { continue; }\n'
           '        gf_rmMomCheck(p, pt, home);\n'
           '        for (k = UnitGroupCount(gv_rmGuard[p], c_unitCountAlive); k < gf_rmGuardCap() - gf_rmMomSlot(p); k += 1) {\n')
ACT_OLD = ('    for (p = 2; p <= 15; p += 1) {\n'
           '        if (gv_rmGuard[p] == null || UnitGroupCount(gv_rmGuard[p], c_unitCountAlive) == 0) { continue; }\n')
ACT_NEW = ('    for (p = 2; p <= 15; p += 1) {\n'
           '        gf_rmMomDeadCheck(p);  // 0.24.11: start the respawn timer at death (3 s tick)\n'
           '        if (gv_rmGuard[p] == null || UnitGroupCount(gv_rmGuard[p], c_unitCountAlive) == 0) { continue; }\n')
PD_OLD = ('if (k == 0) { kind[n] = "Zealot"; } else if (k == 1) { kind[n] = "Stalker"; } '
          'else if (k == 2) { kind[n] = "Sentry"; } else { kind[n] = "Immortal"; }')
PD_NEW = ('if (k == 0) { kind[n] = "DarkTemplarTaldarim"; } else if (k == 1) { kind[n] = "HighTemplarTaldarim"; } '
          'else if (k == 2) { kind[n] = "VoidRayTaldarim"; } else { kind[n] = "ImmortalTaldarim"; }')
MOM_ACTOR = ('<CActorUnit id="Mothership"><Model value="TaldarimMothership" />'
             '<DeathArray index="Normal" ModelLink="RM24_TalMomDeath" />'
             '<PortraitModel value="MothershipTaldarimPortrait" /></CActorUnit>')
MOM_DEATH = ('<CModel id="RM24_TalMomDeath">'
             '<Model value="Assets\\Units\\Protoss\\MotherShip_Taldarim_Death\\MotherShip_Taldarim_Death.m3" /></CModel>')


def sub1(s, a, b):
    if s.count(a) == 0 and s.count(a.replace('\n', '\r\n')) == 1:  # original CRLF lines
        a, b = a.replace('\n', '\r\n'), b.replace('\n', '\r\n')
    assert s.count(a) == 1, (s.count(a), a[:100])
    return s.replace(a, b)


def drop_land(t):
    # landing sound actors (*_Land) live in the Swarm layer, not loaded here: drop those Create lines from the ported actors
    for u in UNITS:
        m = re.search(r'<CActorUnit id="%s".*?</CActorUnit>' % u, t, re.S); assert m, u
        s = re.sub(r'\s*<On Terms="[^"]*" Send="Create \w+_Land"\s*/>', '', m.group(0))
        t = t[:m.start()] + s + t[m.end():]
    return t


def void_models():
    t = VOID_MODELS.read_text('utf-8')
    out = []
    for i in ('TaldarimMothership', 'MothershipTaldarimPortrait'):
        m = re.search(r'<CModel id="%s".*?</CModel>' % i, t, re.S); out.append(m.group(0))
    return '\n'.join(out) + '\n' + MOM_DEATH


def script(s, m):
    s = sub1(s, GUARD_OLD, GUARD_NEW)
    s = sub1(s, 'bool gt_rmGuardTop_Func (bool testConds, bool runActions) {\n', MOM_DECL + 'bool gt_rmGuardTop_Func (bool testConds, bool runActions) {\n')
    s = sub1(s, TOP_OLD, TOP_NEW)
    s = sub1(s, ACT_OLD, ACT_NEW)
    if m in PD_MAPS:
        s = sub1(s, PD_OLD, PD_NEW)
    else:
        assert PD_OLD not in s, m
    return s


def patch(files, tmp):
    changed = set()
    for m in MAPS:
        root = tmp / m; mp = root / f'{m}.SC2Map'
        pre = f'{m}.SC2Map/'
        for k, v in files.items():
            if k.startswith(pre):
                p = root / k; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(v)
        gd = mp / GD
        ut = (gd / 'unitdata.xml').read_text('utf-8')
        for u in UNITS: assert f'<CUnit id="{u}"' not in ut, (m, u)
        before = {str(p.relative_to(root)).replace('\\', '/'): p.read_bytes() for p in mp.rglob('*') if p.is_file()}
        # VoidRayCampaignBase (VoidRayTaldarim parent) and AscendantWeapon (missile unit) are units port_units does not follow (Codex)
        subprocess.run([sys.executable, str(HERE / 'port_units.py'), str(mp), '--liberty-base', '--skip-existing', *UNITS,
                        'VoidRayCampaignBase', 'AscendantWeapon'],
                       check=True, stdout=subprocess.DEVNULL)
        (mp / 'ported_shared_refs.txt').unlink(missing_ok=True)
        out = subprocess.run([sys.executable, str(HERE / 'catalog_closure.py'), str(VOID_GD), LEAF_ROOTS, ','.join(map(str, V1.BASE))],
                             check=True, capture_output=True, text=True).stdout
        items = {}
        for line in out.splitlines():
            i, fs = line.split(' ', 1)
            for fn in fs.split(','): items.setdefault(fn, []).append(i)
        print(m, 'leaf records +', V1.add_records(gd, VOID_GD, items), V1.add_records(gd, VOID_GD, LEAF_DIRECT))
        for f in gd.glob('*.xml'):
            x = f.read_text('utf-8'); y = COOP_LINES.sub('', x).replace(' Requirements="CommanderPrestigeAlarakDeathFleet"', '')
            if y != x: f.write_text(y, 'utf-8')

        def ed(name, f):
            p = gd / name; p.write_text(f(p.read_text('utf-8')), 'utf-8')
        mt = (gd / 'modeldata.xml').read_text('utf-8')
        assert 'id="TaldarimMothership"' not in mt and 'id="MothershipTaldarimPortrait"' not in mt, m
        ed('modeldata.xml', lambda t: end_insert(t, void_models()))
        at = (gd / 'actordata.xml').read_text('utf-8')
        assert '<CActorUnit id="Mothership"' not in at, m
        ed('actordata.xml', lambda t: end_insert(drop_land(t), MOM_ACTOR))
        sp = mp / 'mapscript.galaxy'; sp.write_bytes(script(sp.read_bytes().decode('utf-8-sig'), m).encode('utf-8'))
        ko = mp / KO; kb = set_lines(ko.read_bytes(), STR); V35.gate('kokr', kb); ko.write_bytes(kb)
        for loc in V35.OTHER_LOCALES:
            (mp / f'{loc}.sc2data/localizeddata/gamestrings.txt').write_bytes(V35.other_locale(kb))
        for f in gd.glob('*.xml'): E.parse(f)
        for p in mp.rglob('*'):
            if not p.is_file(): continue
            k = str(p.relative_to(root)).replace('\\', '/')
            if before.get(k) != p.read_bytes():
                files[k] = p.read_bytes(); changed.add(k)
        print(m, 'ok')
    return changed


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src', type=Path); ap.add_argument('dst', type=Path); a = ap.parse_args()
    if a.dst.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(a.src) as zi:
        files = {i.filename: zi.read(i) for i in zi.infolist()}; order = [i.filename for i in zi.infolist()]; dates = {i.filename: i.date_time for i in zi.infolist()}
    assert OLD in files['metadata.txt']; files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
    with tempfile.TemporaryDirectory() as tmp:
        changed = patch(files, Path(tmp))
    with zipfile.ZipFile(a.dst, 'x', zipfile.ZIP_DEFLATED) as zo:
        for name in order + sorted(set(files) - set(order)):
            z = zipfile.ZipInfo(name, dates.get(name, (2026, 12, 8, 0, 0, 0))); z.external_attr = 0o644 << 16; z.compress_type = zipfile.ZIP_DEFLATED
            zo.writestr(z, files[name])
    print(a.dst, len(changed), 'changed')


if __name__ == '__main__':
    main()
