#!/usr/bin/env python3
"""감염된 심장 0.1.6 — 감염된 거주민 이동 속도, 적 병영 방어.

사용자 지시 (2026-12-13):
  "감염된 거주민 이속도 빠르게 해줘 그리고 적들도 병영 같은거 있게해서 좀 들어가기 빡세게 만들어봐
   위 자날 모드처럼 너무 쎄게는 하지말고"

바꾼 것
  - 감염된 거주민(InfestedCivilian) 이동 속도 1.25 → 2.25 (감염된 테란·해병과 같게, 시험값).
  - 적 병영 3채 (자치령 원작 병영 Barracks, 원본 적 슬롯 소유). 영웅이 나올 때 같이 세운다.
      2번 플레이어 군수공장 방 (118.5, 57.5)
      2번 플레이어 연구실 포탑 방 (108.5, 88.5)
      5번 플레이어 북동쪽 기지 (115.5, 117.5)
    좌표는 렌더 그림으로 고른 방 안쪽 자리이고, 엔진이 가까운 빈자리로 옮긴다 (통로를 막지 않게 방 안쪽만, 시험값).
  - 병영마다 해병이 지킨다: 처음 3기, 40초마다 1기씩 보충해 최대 5기 (시험값). 병영이 죽거나 감염되면 보충이 멈춘다.
    해병은 스크립트가 관리한다 (적 AI 공세에 끌려가지 않게 AISetUnitScriptControlled). 병영 옆에 서서 다가오는 적만 상대한다.
  - 적 능력치 강화는 넣지 않는다 (감염된 심장 확정: 방어 병력 물량만 약간).
  - 적 병영은 테란 건물이라 불결한 존재가 감염할 수 있다 (0.1.3 건물 감염).

사용: python3 tools/infested_heart/build_v016.py <0.1.5 zip> <출력 zip>
"""
import os, re, shutil, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_v011 as v011

OLD, NEW = '0.1.5', '0.1.6'
MAP = v011.MAP
CIVILIAN_SPEED = '2.25'
# (플레이어 상수, x, y) — 시험값
ENEMY_RAX = [('gv_pLAYER_02_DOMINION', 118.5, 57.5), ('gv_pLAYER_02_DOMINION', 108.5, 88.5),
             ('gv_pLAYER_02_DOMINION3', 115.5, 117.5)]
RAX_START, RAX_CAP, RAX_PERIOD = 3, 5, 40.0   # 시험값

SCRIPT = '''//-- 적 병영 방어 (0.1.6, 시험값)
const int gv_IH_RAX_N = %(n)d;
const int gv_IH_RAX_START = %(start)d;
const int gv_IH_RAX_CAP = %(cap)d;
unit[%(n)d] gv_IH_rax;
int[%(n)d] gv_IH_raxPlayer;
point[%(n)d] gv_IH_raxPt;
unitgroup[%(n)d] gv_IH_raxGuards;
trigger gt_IH_RaxTick;

void gf_IH_RaxSpawn (int lp_i, int lp_n) {
    int lv_k;
    unit lv_u;
    lv_k = 1;
    while (lv_k <= lp_n) {
        UnitCreate(1, "Marine", 0, gv_IH_raxPlayer[lp_i], PointWithOffsetPolar(gv_IH_raxPt[lp_i], RandomFixed(2.5, 4.0), RandomFixed(0.0, 360.0)), RandomFixed(0.0, 360.0));
        lv_u = UnitLastCreated();
        if (lv_u != null) {
            AISetUnitScriptControlled(lv_u, true);
            UnitGroupAdd(gv_IH_raxGuards[lp_i], lv_u);
        }
        lv_k = lv_k + 1;
    }
}

void gf_IH_RaxSetup (int lp_i, int lp_player, point lp_pt) {
    gv_IH_raxPlayer[lp_i] = lp_player;
    gv_IH_raxGuards[lp_i] = UnitGroupEmpty();
    UnitCreate(1, "Barracks", 0, lp_player, lp_pt, 270.0);
    gv_IH_rax[lp_i] = UnitLastCreated();
    if (gv_IH_rax[lp_i] == null) {
        return;
    }
    gv_IH_raxPt[lp_i] = UnitGetPosition(gv_IH_rax[lp_i]);
    gf_IH_RaxSpawn(lp_i, gv_IH_RAX_START);
}

bool gt_IH_RaxTick_Func (bool testConds, bool runActions) {
    int lv_i;
    if (!runActions) {
        return true;
    }
    lv_i = 0;
    while (lv_i < gv_IH_RAX_N) {
        if ((gv_IH_rax[lv_i] != null) && UnitIsAlive(gv_IH_rax[lv_i]) && (UnitGetOwner(gv_IH_rax[lv_i]) == gv_IH_raxPlayer[lv_i])) {
            if (UnitGroupCount(gv_IH_raxGuards[lv_i], c_unitCountAlive) < gv_IH_RAX_CAP) {
                gf_IH_RaxSpawn(lv_i, 1);
            }
        }
        lv_i = lv_i + 1;
    }
    return true;
}

void gf_IH_EnemyRaxStart () {
%(setup)s
    gt_IH_RaxTick = TriggerCreate("gt_IH_RaxTick_Func");
    TriggerAddEventTimePeriodic(gt_IH_RaxTick, %(period).1f, c_timeGame);
}

''' % dict(n=len(ENEMY_RAX), start=RAX_START, cap=RAX_CAP, period=RAX_PERIOD,
           setup='\n'.join(f'    gf_IH_RaxSetup({i}, {p}, Point({x}, {y}));' for i, (p, x, y) in enumerate(ENEMY_RAX)))


def once(text, old, new):
    assert text.count(old) == 1, (old[:80], text.count(old))
    return text.replace(old, new)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out = sys.argv[1], sys.argv[2]
    stage = tempfile.mkdtemp()
    with zipfile.ZipFile(src) as z:
        z.extractall(stage)
    meta = os.path.join(stage, 'metadata.txt')
    m = once(open(meta, encoding='utf-8').read(), f'version={OLD}\n', f'version={NEW}\n')
    with open(meta, 'w', encoding='utf-8', newline='\n') as f:
        f.write(m)
    mapdir = os.path.join(stage, MAP)
    p = os.path.join(mapdir, 'base.sc2data', 'gamedata', 'unitdata.xml')
    t = open(p, encoding='utf-8').read()
    t, n = re.subn(r'(<CUnit id="InfestedCivilian">\s*\n)(\s*)(<CostResource index="Minerals" value="15"\s*/>)',
                   r'\1\2\3\n\2<Speed value="%s"/>' % CIVILIAN_SPEED, t)
    assert n == 1
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)
    p = os.path.join(mapdir, 'mapscript.galaxy')
    s = open(p, encoding='utf-8').read()
    s = once(s, 'void gf_IH_SpawnHero () {', SCRIPT + 'void gf_IH_SpawnHero () {')
    s = once(s, '    gf_IH_TechSetup();\n', '    gf_IH_TechSetup();\n    gf_IH_EnemyRaxStart();\n')
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(meta, 'metadata.txt')
        for base, _, files in os.walk(mapdir):
            for fn in sorted(files):
                q = os.path.join(base, fn)
                z.write(q, os.path.relpath(q, stage))
    shutil.rmtree(stage)
    print(out)


if __name__ == '__main__':
    main()
