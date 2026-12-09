#!/usr/bin/env python3
"""0.25.4 -> 0.25.5: Dominion training queues and a compact TValerian01 base.

Finished Dominion production buildings train their original unit mixes with
at most two orders per building. The 60-unit army cap includes queued units.
Player 14 gets the train commands, supply, and a rally at the Dominion front.
The 12 planned construction sites cluster around the command center, with
the existing placement search available when a planned site is blocked.
Only metadata.txt and the TValerian01 Galaxy script change.

Usage: build_v0_25_5.py <0.25.4 zip> <new out zip>
"""
import copy
import sys
import zipfile
from pathlib import Path

OLD, NEW = b'version=0.25.4', b'version=0.25.5'
SCR = 'TValerian01.SC2Map/mapscript.galaxy'

# Liberty provides the base slots. Liberty Story adds Medic and Firebat.
# TrainN in AbilData maps to zero-based Galaxy ability command N - 1.
TRAIN_COMMANDS = {
    'BarracksTrain': (0, 3, 4, 5),
    'FactoryTrain': (1, 5),
    'StarportTrain': (0, 4, 1),
}

# Job order is significant. The placement search can adjust these trial sites.
JOBS = (
    ('CommandCenter', (25.5, 25.5), (25.5, 25.5)),
    ('Barracks', (25.5, 36.5), (25.5, 35.5)),
    ('Barracks', (31.5, 41.5), (25.5, 30.5)),
    ('Barracks', (18.5, 40.5), (20.5, 30.5)),
    ('Factory', (42.5, 21.5), (30.5, 25.5)),
    ('Starport', (42.5, 30.5), (30.5, 30.5)),
    ('EngineeringBay', (54.5, 24.5), (35.5, 25.5)),
    ('SupplyDepot', (19.0, 18.0), (30.0, 20.0)),
    ('SupplyDepot', (34.0, 35.0), (30.0, 35.0)),
    ('Bunker', (21.5, 45.5), (20.5, 35.5)),
    ('MissileTurret', (45.0, 15.0), (35.0, 20.0)),
    ('MissileTurret', (14.0, 33.0), (34.5, 29.5)),
)

OLD_PRODUCTION = '''int gf_rm25Spawn (int i, string k, int n) {
    point at = UnitTypePlacementFromPoint(k, gv_rm25Dom, UnitGetPosition(gv_rm25B[i]), 8.0);
    if (at == null) { return 0; }
    UnitCreate(n, k, 0, gv_rm25Dom, at, 270.0);
    return n;
}

void gf_rm25Make () {
    // 0.25.4: every finished production building makes units (trial values, cap 60).
    int i;
    int have;
    if (GameGetMissionTime() < gv_rm25NextMake) { return; }
    gv_rm25NextMake = GameGetMissionTime() + 20.0;
    have = UnitGroupCount(gf_rm25Army(), c_unitCountAlive);
    for (i = 1; i <= 3; i += 1) {
        if (!gf_rm25Ready(i) || have + 5 > gv_rm25Cap) { continue; }
        have += gf_rm25Spawn(i, "Marine", 3);
        have += gf_rm25Spawn(i, "Marauder", 1);
        if (ModI(gv_rm25MakeN + i, 2) == 0) { have += gf_rm25Spawn(i, "Medic", 1); }
        else { have += gf_rm25Spawn(i, "Firebat", 1); }
    }
    if (gf_rm25Ready(4) && have + 2 <= gv_rm25Cap) {
        if (ModI(gv_rm25MakeN, 2) == 0) { have += gf_rm25Spawn(4, "SiegeTank", 1); }
        else { have += gf_rm25Spawn(4, "Hellion", 2); }
    }
    if (gf_rm25Ready(5) && have + 1 <= gv_rm25Cap) {
        if (ModI(gv_rm25MakeN, 3) == 0) { have += gf_rm25Spawn(5, "Medivac", 1); }
        else if (ModI(gv_rm25MakeN, 3) == 1) { have += gf_rm25Spawn(5, "VikingFighter", 1); }
        else { have += gf_rm25Spawn(5, "Banshee", 1); }
    }
    gv_rm25MakeN += 1;
}

'''

PRODUCTION = '''void gf_rm25Make () {
    int[6] queued;
    int have = UnitGroupCount(gf_rm25Army(), c_unitCountAlive);
    int i;
    int offset;
    int step;
    int cmd;
    string ability;
    unit b;
    for (i = 1; i <= 5; i += 1) {
        if (!gf_rm25Ready(i)) { continue; }
        queued[i] = UnitQueueGetProperty(gv_rm25B[i], c_unitQueuePropertyUsed);
        have += queued[i];
    }
    // Rotate priority so one building cannot take every opening at the cap.
    for (offset = 0; offset < 5 && have < gv_rm25Cap; offset += 1) {
        i = 1 + ModI(gv_rm25TrainFirst + offset, 5);
        if (!gf_rm25Ready(i) || queued[i] > 1) { continue; }
        b = gv_rm25B[i];
        if (!gv_rm25BFull[i] && queued[i] == 0) {
            gv_rm25BFull[i] = UnitIssueOrder(b, OrderTargetingPoint(AbilityCommand("Rally", 0), gv_rm25Front), c_orderQueueReplace);
        }
        step = gv_rm25TrainStep[i];
        if (i <= 3) {
            ability = "BarracksTrain";
            cmd = 0;
            if (ModI(step, 5) == 3) { cmd = 3; }
            if (ModI(step, 5) == 4) { cmd = 4 + ModI(step / 5 + i, 2); }
        }
        else if (i == 4) {
            ability = "FactoryTrain";
            cmd = 5;
            if (step == 0) { cmd = 1; }
        }
        else {
            ability = "StarportTrain";
            cmd = 0;
            if (step == 1) { cmd = 4; }
            if (step == 2) { cmd = 1; }
        }
        if (UnitIssueOrder(b, Order(AbilityCommand(ability, cmd)), c_orderQueueAddToEnd)) {
            have += 1;
            if (i <= 3) { gv_rm25TrainStep[i] = ModI(step + 1, 10); }
            else { gv_rm25TrainStep[i] = ModI(step + 1, 3); }
        }
    }
    gv_rm25TrainFirst = ModI(gv_rm25TrainFirst + 1, 5);
}

'''


def rep(text, old, new):
    count = text.count(old)
    if count != 1:
        raise ValueError(f'Expected one match for {old[:80]!r}, found {count}')
    return text.replace(old, new)


def script(raw):
    text = raw.decode('utf-8')
    newline = '\r\n' if 'void gf_rm25BuildStart () {\r\n' in text else '\n'

    def lines(value):
        return value.replace('\n', newline)

    text = rep(text, lines('fixed gv_rm25NextMake;\nint gv_rm25MakeN;\n'),
               lines('int[6] gv_rm25TrainStep;\nint gv_rm25TrainFirst;\n'))
    text = rep(text, lines('    gv_rm25NextMake = GameGetMissionTime() + 10.0;\n'), '')
    requirements = '    TechTreeRequirementsEnable(gv_rm25Dom, false);\n'
    permissions = ''.join(
        f'    TechTreeAbilityAllow(gv_rm25Dom, AbilityCommand("{ability}", {cmd}), true);\n'
        for ability, commands in TRAIN_COMMANDS.items() for cmd in commands
    )
    text = rep(text, lines(requirements), lines(requirements + permissions))
    gas = '    PlayerModifyPropertyInt(gv_rm25Dom, c_playerPropVespene, c_playerPropOperSetTo, 5000);\n'
    supply = ''.join(
        f'    PlayerModifyPropertyInt(gv_rm25Dom, c_playerProp{prop}, c_playerPropOperSetTo, 200);\n'
        for prop in ('SuppliesLimit', 'SuppliesMade')
    )
    text = rep(text, lines(gas), lines(gas + supply))

    def job(name, point):
        x, y = point
        return f'    gf_rm25Job("{name}", Point({x:.1f}, {y:.1f}));\n'

    old_jobs = ''.join(job(name, old) for name, old, new in JOBS)
    new_jobs = ''.join(job(name, new) for name, old, new in JOBS)
    text = rep(text, lines(old_jobs), lines(new_jobs))
    text = rep(text, lines(OLD_PRODUCTION), lines(PRODUCTION))
    return text.encode('utf-8')


def build(src, out):
    if out.exists():
        raise ValueError('Output must be new')
    with zipfile.ZipFile(src) as prev:
        bad_member = prev.testzip()
        if bad_member is not None:
            raise ValueError(f'Corrupt input entry {bad_member}')
        metadata = prev.read('metadata.txt')
        if metadata.splitlines().count(OLD) != 1 or metadata.count(OLD) != 1:
            raise ValueError('Expected one version=0.25.4 metadata line')
        changed = {
            'metadata.txt': metadata.replace(OLD, NEW),
            SCR: script(prev.read(SCR)),
        }
        with zipfile.ZipFile(out, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as result:
            for info in prev.infolist():
                data = changed[info.filename] if info.filename in changed else prev.read(info)
                result.writestr(copy.copy(info), data)

        with zipfile.ZipFile(out) as result:
            if result.testzip() is not None or result.namelist() != prev.namelist():
                raise ValueError('Output ZIP integrity or member list check failed')
            for name in prev.namelist():
                expected = changed[name] if name in changed else prev.read(name)
                if result.read(name) != expected:
                    raise ValueError(f'Unexpected output bytes for {name}')
    print(out)


if __name__ == '__main__':
    build(Path(sys.argv[1]), Path(sys.argv[2]))
