#!/usr/bin/env python3
"""0.24.13 -> 0.25.1: 차 행성 지옥의 문(TValerian01, Gates of Hell) 추가 (사용자 2026-12-08 "자 다음 차행성 자치령은 내부하가 아닌 동맹으로
많은 병력이 모이면 (내 사령부) 남서쪽 저그기지 정화후 그곳에서 자치령 기지 건설(이후에 나오는 워필드와 별개) 동맹 버튼은 사라지지만
원시저그와 정화자 병력이 각각 20초 동안 번갈아가면서 소규모 병력으로 지원해온(동맹임으로 조종불가)").

원본 maps/original_wol/tvalerian01 (사용자 드라이브의 블리자드 캠페인 추출본). 지형·경로·장식물·지역·트리거 데이터는 원본 그대로.
공통 묶음은 0.24.13의 헤이븐의 몰락(THanson03B) 모드 층을 옮긴다 (gf_m21b_* -> gf_m25_*).
 - 원본 플레이어: 1 레이너, 2·5·6·7·10·11 저그, 3 자치령(붉은, 원작 연출), 4 워필드, 8 구출 대상(낙하 캡슐), 9 자치령 연출.
   원본 8·9번을 12·13번으로 옮긴다 (const, objects, mapinfo 레코드 번호). 동맹 8 정화자·9 원시저그·14 자치령(새 AI 동맹),
   mapinfo 12·13·14번째 레코드라 이름 키 Player12/13/14.
 - 자치령 동맹(14): 낙하 캡슐에서 구출한 병력(건물 아닌 유닛)은 레이너가 아니라 14번이 된다. 구출한 건물(군수 공장·우주공항)은
   원작처럼 레이너 것. 14번은 조종 불가 동맹이고 스크립트가 2초마다 지휘한다:
   0 모임 - 레이너 사령부 앞에 모인다 -> 16기(시험값) 이상이면
   1 정화 - 남서쪽 저그 기지(6번 건물, 중심 (36,30) 30칸)를 친다, 4기 아래로 줄면 사령부 앞으로 물러나 다시 모인다,
   2 건설 - 저그 건물이 다 부서지면 그 자리(원작 부화장·번식지 자리)에 사령부·병영·군수 공장·공학 연구소·보급고 2·벙커(해병 4)·
     미사일 포탑 2를 짓는다(건설 중 모습, 25초 뒤 완성, 시험값; 워필드와 별개) ->
   3 기지 - 기지·레이너 사령부 근처 적을 막고, 30초마다 병영에서 해병 3·불곰 1(두 번에 한 번 의무관), 군수 공장에서 두 번에 한 번
     공성 전차 1 (상한 40기, 시험값). 20기 이상이면 가장 가까운 적 건물을 공격, 8기 아래면 기지로.
 - 동맹 지원 버튼 없음. 대신 정화자·원시저그가 20초마다 번갈아 소규모 병력(지원 묶음 앞 5기, 시험값, 무료)을 레이너 기지 앞에
   보낸다 (동맹 군대 인구 120 안, 기존 동맹 자동 전투로 싸움, 조종 불가).
 - 7-1 저그: 2·5·6·7·10·11 gf_rmZergBuff, 적 AI 한 단계 위(원본 AICampaignStart 앞, 2·5·6·7·10),
   공세 원본 수 x1.5(저그 물량) x1.25(올림) 뒤 AI 칸·시간 배수 (숫자 65줄). 저그 방어 투하 30초.
 - 모드 시작은 원본 gt_StartGame 첫 대기 뒤.
 - 레이너 본진 사령부 (72.5,56.5): 광물 6덩이 풍부·+20%, 가스 간헐천 1곳 풍부·+100% (시험값).
 - 원작 '병력 보급' 목표는 레이너 보급만 센다 (구출 병력은 자치령 것이라 안 셈).
Game not run.

Usage: python3 tools/build_v0_25_1.py <0.24.13 zip> <tvalerian01 folder> <new output zip>
"""
import argparse, copy, math, re, sys, zipfile
import xml.etree.ElementTree as E
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v035 as V35
import build_v0514 as V514
import build_v051 as V51
from build_v041 import merge
from build_v051 import sub1, set_strings
from build_v0111 import blocks, ENV, GD, KO
from build_v0121 import inits_of

OLD, NEW = b'version=0.24.13', b'version=0.25.1'
SRC, DST = 'THanson03B.SC2Map/', 'TValerian01.SC2Map/'
CC = (72.5, 56.5)
OLD_CC = '31.5,131.5'
NAMES = {'MapInfo/Player12/Name': ('정화자', 'Purifiers'), 'MapInfo/Player13/Name': ('원시저그', 'Primal Zerg'),
         'MapInfo/Player14/Name': ('자치령', 'Dominion')}
ALLIES = [(8, b'Prot', '정화자', 'Purifiers'), (9, b'Zerg', '원시저그', 'Primal Zerg'), (14, b'Terr', '자치령', 'Dominion')]
MOVE = {8: 12, 9: 13}
ENEMIES = (2, 5, 6, 7, 10, 11)
AI_ENEMIES = (2, 5, 6, 7, 10)
MIN_DEFAULT, GAS_DEFAULT = 1500, 2500

STRINGS = {
    'rm25/DomGo': ('자치령 병력이 충분히 모였습니다. 남서쪽 저그 기지를 정화하러 갑니다.',
                   'The Dominion forces have gathered. They move out to purge the southwest zerg base.'),
    'rm25/DomBack': ('자치령 병력이 크게 줄어 사령부 앞으로 물러납니다.',
                     'The Dominion forces have taken heavy losses and fall back to the command center.'),
    'rm25/DomBuild': ('남서쪽 저그 기지를 정화했습니다. 자치령이 그 자리에 기지를 세웁니다.',
                      'The southwest zerg base is purged. The Dominion is building a base there.'),
    'rm25/DomUp': ('자치령 기지가 완성되었습니다.', 'The Dominion base is complete.'),
    'rm25/AdjSup': ('구출한 자치령 병력은 동맹으로 사령부 앞에 모입니다. 충분히 모이면 남서쪽 저그 기지를 정화하고 그곳에 기지를 세웁니다. 정화자와 원시저그는 20초마다 번갈아 소규모 병력을 보내옵니다.',
                    'Rescued Dominion forces join as allies and gather at the command center. Once enough gather, they purge the southwest zerg base and build there. The Purifiers and Primal Zerg take turns sending small groups every 20 seconds.'),
}

MODULE = r'''
// ---- 0.25.1 Char (Gates of Hell): Dominion ally 14 + automatic ally support (user 2026-12-08) ----
// Rescued drop-pod units go to the Dominion ally (structures stay with Raynor). Gather at Raynor's command center,
// purge the southwest Zerg base (player 6), build a Dominion base there (separate from Warfield). No support buttons:
// the Purifiers and Primal Zerg alternate a small free group every 20 s. All numbers are trial values.
const int gv_rm25Dom = 14;
const int gv_rm25Need = 16;
const int gv_rm25Low = 4;
const int gv_rm25Cap = 40;
const int gv_rm25SupMax = 5;
const fixed gv_rm25SupCD = 20.0;
const fixed gv_rm25BuildTime = 25.0;
int gv_rm25Phase;
bool gv_rm25Raid;
point gv_rm25Gather;
point gv_rm25SW;
point gv_rm25Front;
point gv_rm25SupAt;
point[12] gv_rm25BAt;
unit gv_rm25Tgt;
int gv_rm25BN;
unit[12] gv_rm25B;
string[12] gv_rm25BKind;
fixed gv_rm25BDone;
fixed gv_rm25NextMake;
int gv_rm25MakeN;
bool gv_rm25SupP;
bool gv_rm25SupOn;

int gf_rm25RescueTo (unit u) {
    if (UnitTypeTestAttribute(UnitGetType(u), c_unitAttributeStructure)) { return 1; }
    return gv_rm25Dom;
}

unitgroup gf_rm25Army () {
    return UnitGroup(null, gv_rm25Dom, RegionEntireMap(), UnitFilter(0, 0, (1 << c_targetFilterStructure) | (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32))), 0);
}

unitgroup gf_rm25Foes (point c, fixed r) {
    return UnitGroupAlliance(gv_rm25Dom, c_unitAllianceEnemy, RegionCircle(c, r), UnitFilter(0, 0, (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32)) | (1 << (c_targetFilterInvulnerable - 32))), 0);
}

unitgroup gf_rm25SWLeft () {
    unitgroup g = UnitGroup(null, 6, RegionCircle(gv_rm25SW, 30.0), UnitFilter((1 << c_targetFilterStructure), 0, 0, (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32)) | (1 << (c_targetFilterInvulnerable - 32))), 0);
    unitgroup o = UnitGroupEmpty();
    unit u;
    string t;
    int i;
    for (i = 1; i <= UnitGroupCount(g, c_unitCountAll); i += 1) {
        u = UnitGroupUnit(g, i);
        t = UnitGetType(u);
        if (t != "CreepTumor" && t != "CreepTumorBurrowed" && t != "CreepTumorQueen" && t != "Food1000") { UnitGroupAdd(o, u); }
    }
    return o;
}

void gf_rm25Order (unitgroup g, point at, bool all) {
    unit u;
    int i;
    if (at == null) { return; }
    for (i = 1; i <= UnitGroupCount(g, c_unitCountAll); i += 1) {
        u = UnitGroupUnit(g, i);
        if (!all && UnitOrderCount(u) > 0) { continue; }
        if (!all && DistanceBetweenPoints(UnitGetPosition(u), at) <= 6.0) { continue; }
        UnitIssueOrder(u, OrderTargetingPoint(AbilityCommand("attack", 0), at), c_orderQueueReplace);
    }
}

void gf_rm25Msg (string k) {
    UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaSubtitle, StringExternal(k));
}

void gf_rm25Site (string k, point at) {
    unit u = null;
    if (gv_rm25BN >= 12) { return; }
    UnitCreate(1, k, c_unitCreateConstruct | c_unitCreateIgnorePlacement, gv_rm25Dom, at, 270.0);
    u = UnitLastCreated();
    if (u != null && UnitGetType(u) != k) { u = null; }
    // Keep the index even when creation fails (index 1 = Barracks, 2 = Factory).
    gv_rm25B[gv_rm25BN] = u;
    gv_rm25BKind[gv_rm25BN] = k;
    gv_rm25BAt[gv_rm25BN] = at;
    gv_rm25BN += 1;
}

void gf_rm25BuildStart () {
    gv_rm25BN = 0;
    gv_rm25BDone = GameGetMissionTime() + gv_rm25BuildTime;
    // Original Zerg hall / building spots of the southwest base (footprints fit the Terran buildings).
    gf_rm25Site("CommandCenter", Point(25.5, 25.5));
    gf_rm25Site("Barracks", Point(25.5, 36.5));
    gf_rm25Site("Factory", Point(42.5, 21.5));
    gf_rm25Site("EngineeringBay", Point(54.5, 24.5));
    gf_rm25Site("SupplyDepot", Point(19.0, 18.0));
    gf_rm25Site("SupplyDepot", Point(33.0, 35.0));
    gf_rm25Site("Bunker", Point(21.5, 44.5));
    gf_rm25Site("MissileTurret", Point(45.0, 15.0));
    gf_rm25Site("MissileTurret", Point(14.0, 33.0));
}

void gf_rm25BuildTick () {
    int i;
    unit u;
    fixed c;
    point at;
    bool done = (GameGetMissionTime() >= gv_rm25BDone);
    for (i = 0; i < gv_rm25BN; i += 1) {
        u = gv_rm25B[i];
        if (u == null || !UnitIsAlive(u)) { continue; }
        if (!UnitTestState(u, c_unitStateUnderConstruction)) { continue; }
        if (!done) {
            // Show progress (no SCV builds it); it is swapped for a finished building when the time is up.
            c = UnitGetProgressComplete(u, 1);
            if (c < 90.0) { UnitSetProgressComplete(u, 1, FloorI(c) + 7); }
            continue;
        }
        at = UnitGetPosition(u);
        UnitRemove(u);
        UnitCreate(1, gv_rm25BKind[i], c_unitCreateIgnorePlacement, gv_rm25Dom, at, 270.0);
        gv_rm25B[i] = UnitLastCreated();
        if (gv_rm25BKind[i] == "Bunker" && gv_rm25B[i] != null) { UnitCargoCreate(gv_rm25B[i], "Marine", 4); }
    }
    if (done && gv_rm25Phase == 2) {
        gv_rm25Phase = 3;
        gv_rm25NextMake = GameGetMissionTime() + 10.0;
        gf_rm25Msg("rm25/DomUp");
    }
}

// Codex review: a building lost while the area is quiet is put back up (construction again, 25 s).
void gf_rm25Rebuild () {
    int i;
    unit u;
    bool any = false;
    for (i = 0; i < gv_rm25BN; i += 1) {
        if (gv_rm25B[i] != null && UnitIsAlive(gv_rm25B[i])) { continue; }
        UnitCreate(1, gv_rm25BKind[i], c_unitCreateConstruct | c_unitCreateIgnorePlacement, gv_rm25Dom, gv_rm25BAt[i], 270.0);
        u = UnitLastCreated();
        if (u != null && UnitGetType(u) != gv_rm25BKind[i]) { u = null; }
        gv_rm25B[i] = u;
        if (u != null) { any = true; }
    }
    if (any) { gv_rm25BDone = GameGetMissionTime() + gv_rm25BuildTime; }
}

bool gf_rm25Ready (int i) {
    unit b = gv_rm25B[i];
    return (b != null && UnitIsAlive(b) && !UnitTestState(b, c_unitStateUnderConstruction));
}

void gf_rm25Make () {
    point at;
    if (GameGetMissionTime() < gv_rm25NextMake) { return; }
    gv_rm25NextMake = GameGetMissionTime() + 30.0;
    if (UnitGroupCount(gf_rm25Army(), c_unitCountAlive) + 5 > gv_rm25Cap) { return; }  // a full batch must fit (codex)
    if (gf_rm25Ready(1)) {
        at = UnitTypePlacementFromPoint("Marine", gv_rm25Dom, UnitGetPosition(gv_rm25B[1]), 8.0);
        if (at != null) {
            UnitCreate(3, "Marine", 0, gv_rm25Dom, at, 270.0);
            UnitCreate(1, "Marauder", 0, gv_rm25Dom, at, 270.0);
            if (ModI(gv_rm25MakeN, 2) == 0) { UnitCreate(1, "Medic", 0, gv_rm25Dom, at, 270.0); }
        }
    }
    if (gf_rm25Ready(2) && ModI(gv_rm25MakeN, 2) == 1) {
        at = UnitTypePlacementFromPoint("SiegeTank", gv_rm25Dom, UnitGetPosition(gv_rm25B[2]), 8.0);
        if (at != null) { UnitCreate(1, "SiegeTank", 0, gv_rm25Dom, at, 270.0); }
    }
    gv_rm25MakeN += 1;
}

bool gt_rm25Dom_Func (bool testConds, bool runActions) {
    unitgroup army;
    unitgroup e;
    unitgroup s;
    int n;
    unit t;
    if (!runActions || gv_gameOver) { return true; }
    if (gv_inCinematic) { return true; }  // codex: nothing new appears during the mid-mission cinematic
    if (gv_rm25Phase >= 2) { gf_rm25BuildTick(); }
    if (gv_rm25Phase == 3) {
        gf_rm25Make();
        if (UnitGroupCount(gf_rm25Foes(gv_rm25SW, 22.0), c_unitCountAlive) == 0) { gf_rm25Rebuild(); }
    }
    army = gf_rm25Army();
    n = UnitGroupCount(army, c_unitCountAlive);
    if (n == 0) { return true; }
    if (gv_rm25Phase == 0) {
        gf_rm25Order(army, gv_rm25Gather, false);
        // Codex review: only units actually gathered at the command center count.
        if (UnitGroupCount(UnitGroup(null, gv_rm25Dom, RegionCircle(gv_rm25Gather, 12.0), UnitFilter(0, 0, (1 << c_targetFilterStructure) | (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32))), 0), c_unitCountAlive) >= gv_rm25Need) {
            gv_rm25Phase = 1;
            gv_rm25Tgt = null;
            gf_rm25Msg("rm25/DomGo");
        }
        return true;
    }
    if (gv_rm25Phase == 1) {
        s = gf_rm25SWLeft();
        if (UnitGroupCount(s, c_unitCountAlive) == 0) {
            gv_rm25Phase = 2;
            gf_rm25BuildStart();
            gf_rm25Msg("rm25/DomBuild");
            gf_rm25Order(army, gv_rm25Front, true);
            return true;
        }
        if (n < gv_rm25Low) {
            gv_rm25Phase = 0;
            gf_rm25Msg("rm25/DomBack");
            gf_rm25Order(army, gv_rm25Gather, true);
            return true;
        }
        t = UnitGroupClosestToPoint(s, UnitGroupCenterOfGroup(army));
        gf_rm25Order(army, UnitGetPosition(t), (t != gv_rm25Tgt));
        gv_rm25Tgt = t;
        return true;
    }
    // Base phases: defend the new base and Raynor's command center first.
    e = gf_rm25Foes(gv_rm25SW, 22.0);
    UnitGroupAddUnitGroup(e, gf_rm25Foes(Point(72.5, 56.5), 18.0));
    if (UnitGroupCount(e, c_unitCountAlive) > 0) {
        t = UnitGroupClosestToPoint(e, UnitGroupCenterOfGroup(army));
        gf_rm25Order(army, UnitGetPosition(t), (t != gv_rm25Tgt));
        gv_rm25Tgt = t;
        return true;
    }
    if (gv_rm25Raid && n < 8) {
        gv_rm25Raid = false;
        gf_rm25Order(army, gv_rm25Front, true);  // codex: pull every raider back
        return true;
    }
    if (!gv_rm25Raid && n >= 20) { gv_rm25Raid = true; }
    if (gv_rm25Raid && gf_m25_EnemyBase(gv_rm25SW)) {
        gf_rm25Order(army, gv_m25_enemyBase, false);
        return true;
    }
    gf_rm25Order(army, gv_rm25Front, false);
    return true;
}

bool gt_rm25Sup_Func (bool testConds, bool runActions) {
    int p = 9;
    int i;
    fixed food = 0.0;
    point c;
    if (!runActions || gv_gameOver || gv_inCinematic || !gv_m25_ready) { return true; }
    if (gv_rm25SupP) { p = 8; }
    gv_rm25SupP = !gv_rm25SupP;
    gf_m25_SupFill(p);
    if (gv_m25_supN[p] > gv_rm25SupMax) { gv_m25_supN[p] = gv_rm25SupMax; }
    for (i = 0; i < gv_m25_supN[p]; i += 1) { food += gf_m25_UnitFood(gv_m25_supKind[p][i]); }
    if (gv_m25_supN[p] == 0 || gf_m25_Food(p) + food > 120.0) { return true; }
    c = UnitTypePlacementFromPoint("Marine", p, gv_rm25SupAt, 8.0);
    if (c == null) { return true; }
    gf_m25_CallSpots(p, c);
    if (p == 8) {
        gv_m25_supTurn += 1;
        TriggerExecute(gv_m25_callTrig8, false, false);
    }
    else { TriggerExecute(gv_m25_callTrig9, false, false); }
    return true;
}

void gf_rm25AutoInit () {
    if (gv_rm25SupOn) { return; }
    gv_rm25SupOn = true;
    gv_m25_callTrig8 = TriggerCreate("gt_m25_CallGo_Func");
    gv_m25_callTrig9 = TriggerCreate("gt_m25_CallGo_Func");
    gv_m25_tier[8] = gf_m25_Tier(8);
    gv_m25_tier[9] = gf_m25_Tier(9);
    gv_rm25SupP = true;
    TriggerAddEventTimePeriodic(TriggerCreate("gt_rm25Sup_Func"), gv_rm25SupCD, c_timeGame);
}

void gf_rm25Init () {
    int p;
    for (p = 0; p <= 15; p += 1) {
        if (p == gv_rm25Dom) { continue; }
        if (gf_m25_IsEnemy(p)) {
            libNtve_gf_SetAlliance(gv_rm25Dom, p, libNtve_ge_AllianceSetting_Enemy);
            libNtve_gf_SetAlliance(p, gv_rm25Dom, libNtve_ge_AllianceSetting_Enemy);
        }
        else if (p == 1 || p == 3 || p == 4 || p == 8 || p == 9) {
            libNtve_gf_SetAlliance(gv_rm25Dom, p, libNtve_ge_AllianceSetting_AllyWithSharedVision);
            libNtve_gf_SetAlliance(p, gv_rm25Dom, libNtve_ge_AllianceSetting_AllyWithSharedVision);
        }
        else {
            libNtve_gf_SetAlliance(gv_rm25Dom, p, libNtve_ge_AllianceSetting_Neutral);
            libNtve_gf_SetAlliance(p, gv_rm25Dom, libNtve_ge_AllianceSetting_Neutral);
        }
    }
    // Raynor never controls the Dominion ally (allied, not commandable).
    PlayerSetAlliance(gv_rm25Dom, c_allianceIdControl, 1, false);
    PlayerSetAlliance(1, c_allianceIdControl, gv_rm25Dom, false);
    PlayerModifyPropertyInt(gv_rm25Dom, c_playerPropSuppliesMade, c_playerPropOperSetTo, 200);
    PlayerModifyPropertyInt(gv_rm25Dom, c_playerPropSuppliesLimit, c_playerPropOperSetTo, 200);
    gv_rm25SW = Point(36.0, 30.0);
    gv_rm25Gather = UnitTypePlacementFromPoint("Marine", gv_rm25Dom, Point(66.0, 63.0), 8.0);
    if (gv_rm25Gather == null) { gv_rm25Gather = Point(66.0, 63.0); }
    gv_rm25SupAt = UnitTypePlacementFromPoint("Marine", 1, Point(76.0, 66.0), 8.0);
    if (gv_rm25SupAt == null) { gv_rm25SupAt = gv_rm25Gather; }
    gv_rm25Front = UnitTypePlacementFromPoint("Marine", gv_rm25Dom, Point(36.0, 32.0), 8.0);
    if (gv_rm25Front == null) { gv_rm25Front = gv_rm25SW; }
    TriggerAddEventTimePeriodic(TriggerCreate("gt_rm25Dom_Func"), 2.0, c_timeGame);
}

'''


def adapt(block):
    t = re.sub(r'\b(g[vft])_m21b_', r'\1_m25_', block)
    t = re.sub(r"// Mission 21B = THanson03B.*?docs/missions/21b_havens_fall\.md\)\.",
               "// Mission 25 = TValerian01 (Gates of Hell, Char), ported from mission 21B (0.24.13). Allies: 8 Purifiers, 9 Primal Zerg,\n"
               "// 14 Dominion (the original players 8 rescuable / 9 Dominion actors moved to 12 / 13). Enemies: 2, 5, 6, 7, 10, 11 (Zerg).\n"
               "// Coordinates and timings are trial values (docs/missions/25_gates_of_hell.md).", t, count=1, flags=re.S)
    assert "Mission 25 = TValerian01" in t
    t = sub1(t, '    return ((p>=2 && p<=4) || p==7 || p==10);', '    return (p==2 || (p>=5 && p<=7) || p==10 || p==11);')
    t = sub1(t, f'Point({OLD_CC})', f'Point({CC[0]},{CC[1]})', 4)
    t = sub1(t, 'rally=Point(44.0,126.0);', 'rally=Point(66.0,63.0);')
    t = sub1(t, 'rally=Point(44.0,129.0);', 'rally=Point(68.0,62.0);')
    t = sub1(t, 'Point(43.5,127.0)', 'Point(66.5,62.0)')
    t = sub1(t, 'Point(42.5+1.0*i,127.0)', 'Point(65.5+1.0*i,62.0)')
    t = sub1(t, 'Point(41.5,128.0)', 'Point(64.5,63.0)')
    t = sub1(t, '    gf_rmEnemyFastProd(2,4);\n    gf_rmEnemyFastProd(7,7);\n    gf_rmEnemyFastProd(10,10);\n',
             '    gf_rmEnemyFastProd(2,2);\n    gf_rmEnemyFastProd(5,7);\n    gf_rmEnemyFastProd(10,11);\n')
    t = sub1(t, '        for (p=1;p<=11;p+=1) {\n            if (p!=ally) {', '        for (p=1;p<=15;p+=1) {\n            if (p!=ally) {')
    t = sub1(t, 'else if (p==1 || (p>=8 && p<=9))', 'else if (p==1 || p==3 || p==4 || (p>=8 && p<=9) || p==14)')
    t = sub1(t, 'const fixed gv_rmZDCD = 20.0;  // 0.21.2: 20 s (user 2026-12-06)', 'const fixed gv_rmZDCD = 30.0;')
    s = '    gv_m25_zBaseN=0;\n    for (p=2;p<=10;p+=1) {\n'
    t = sub1(t, s, s.replace('p<=10', 'p<=11'))
    a = t.index('void gf_m25_EnemyRules () {'); b = t.index('\n}\n', a) + 3
    t = t[:a] + ('void gf_m25_EnemyRules () {\n'
                 '    // 7-1 Zerg (user 2026-10-17/24): more units (literal attack waves x1.5) and the Zerg rules (defence drop included).\n'
                 + ''.join(f'    gf_rmZergBuff({p});\n' for p in ENEMIES) + '}\n') + t[b:]
    # 0.25.1 (user 2026-12-08): no ally support buttons on Char; automatic alternating small groups instead.
    t = sub1(t, '    gf_m25_CallUI();\n', '    gf_rm25AutoInit();  // 0.25.1: no buttons, automatic groups every 20 s\n')
    t = sub1(t, 'StringExternal("rm5/AdjSup")', 'StringExternal("rm25/AdjSup")')
    i = t.index('bool gt_m25_Arrive_Func')
    t = t[:i] + MODULE.lstrip('\n') + t[i:]
    for bad in ('_m21b_', OLD_CC, 'THanson03B', 'gf_rmZergBuff(3);', 'gf_rmZergBuff(4);'):
        assert bad not in t, bad
    return t


def waves(t):
    def up(m):
        return m.group(1) + ', '.join(str(math.ceil(math.ceil(int(n) * 1.5) * 1.25)) for n in m.group(2).split(', ')) + m.group(3)
    t, n = re.subn(r'(AIAttackWaveAddUnits4\()(\d+(?:, \d+){3})(, ")', up, t)
    assert n == 65, n
    return t.replace('AIAttackWaveAddUnits4(', 'gf_rmWave4(')


def free_block(mod):
    a = mod.index('// 0.4.109: Hyperion mercenary contracts bought for free')
    b = mod.index('bool gt_Initialization_Func (bool testConds, bool runActions) {')
    t = mod[a:b]
    assert 'gt_rmGeyser' not in t and 'gt_rmAdvCon_Func' in t and 'void gf_rmFreeMercContracts' in t
    return t


def script(raw, mod):
    a, b, c, _ = blocks(mod)
    inits = re.sub(r'\b(g[vft])_m21b_', r'\1_m25_', inits_of(mod))
    assert '_m21b_' not in inits and 'gf_rmLabInit();' in inits
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    t = sub1(t, 'const int gv_p08_RESCUABLE = 8;', 'const int gv_p08_RESCUABLE = 12;  // RM 0.25.1: moved from 8 (ally slot)')
    t = sub1(t, 'const int gv_p09_ACTORDOMINION = 9;', 'const int gv_p09_ACTORDOMINION = 13;  // RM 0.25.1: moved from 9 (ally slot)')
    t = waves(t)
    # 0.25.1: rescued drop-pod units join the Dominion ally (14); rescued structures stay with Raynor.
    t, n = re.subn(r'libNtve_gf_RescueUnit\((\w+), gv_p01_USER, true\)', r'libNtve_gf_RescueUnit(\1, gf_rm25RescueTo(\1), true)', t)
    assert n == 5, n
    inc = 'include "TriggerLibs/CampaignLib"\n'
    mark = '\n// @@RM_SPLIT@@\n'
    a, b, c = adapt(a + mark + b + mark + c + mark).split(mark)[:3]
    assert 'gf_rm25RescueTo' in b
    t = sub1(t, inc, inc + a)
    t = sub1(t, 'void InitGlobals () {', b + 'void InitGlobals () {')
    t = sub1(t, 'bool gt_Initialization_Func (bool testConds, bool runActions) {', free_block(mod) + 'bool gt_Initialization_Func (bool testConds, bool runActions) {')
    t = sub1(t, '    libCamp_gf_LoadCampaignData(libCamp_ge_MapID_MapTValerian01);\n',
             '    libCamp_gf_LoadCampaignData(libCamp_ge_MapID_MapTValerian01);\n'
             '    // 0.4.109: every Hyperion mercenary contract that is not locked counts as bought, free (user 2026-10-25).\n'
             '    gf_rmFreeMercContracts();\n'
             '    TriggerExecute(TriggerCreate("gt_rmAdvCon_Func"), false, false);\n'
             '    TriggerExecute(TriggerCreate("gt_rmRefHelp_Func"), false, false);\n')
    t = sub1(t, '    libCamp_gf_PurchaseStorymodeTech();\n', '    libCamp_gf_PurchaseStorymodeTech();\n    gf_m25_Init();\n    gf_rm25Init();\n')
    t = sub1(t, '    AICampaignStart(gv_p02_ZERG_PURPLE_NE);\n', '    // 7-1: enemy AI one step up (0.6.18), before the campaign AI starts.\n'
             + ''.join(f'    gf_rmAIUp({p});\n' for p in AI_ENEMIES) + '    AICampaignStart(gv_p02_ZERG_PURPLE_NE);\n')
    s = '    Wait(2.0, c_timeGame);\n    TriggerExecute(gt_ObjectiveTroopSupplyCreateQ, true, false);\n'
    # Codex review: the starport branch re-orders the Raven/Medivac only while they are still rescuable (not the Dominion ally).
    t = sub1(t, '    if ((UnitGetOwner(lv_raven) != gv_p01_USER) && (UnitGetOwner(lv_medivac) != gv_p01_USER)) {',
             '    if ((UnitGetOwner(lv_raven) == gv_p08_RESCUABLE) && (UnitGetOwner(lv_medivac) == gv_p08_RESCUABLE)) {  // RM 0.25.1')
    # The mid-mission cinematic also hides the allies' units (8, 9, 14) and shows them again afterwards.
    s2 = '    gv_midHiddenUnitGroup = UnitGroup(null, gv_p01_USER, RegionEntireMap(), UnitFilter(0, 0, 0, 0), 0);\n'
    t = sub1(t, s2, s2 + ''.join(f'    UnitGroupAddUnitGroup(gv_midHiddenUnitGroup, UnitGroup(null, {q}, RegionEntireMap(), UnitFilter(0, 0, 0, 0), 0));  // RM 0.25.1\n' for q in (8, 9, 14)))
    t = sub1(t, s, '    Wait(2.0, c_timeGame);\n    gf_m25_Start();\n    TriggerExecute(gt_ObjectiveTroopSupplyCreateQ, true, false);\n')
    t = sub1(t, 'void InitMap () {\n', c + 'void InitMap () {\n')
    t = sub1(t, 'void InitMap () {\n    InitLibs();\n    InitGlobals();\n    InitTriggers();\n}',
             'void InitMap () {\n    InitLibs();\n'
             '    TriggerAddEventTimePeriodic(TriggerCreate("gt_rmDefBoost_Func"), 2.0, c_timeGame);  // 0.11.9\n'
             '    AchievementsDisable(1);\n    InitGlobals();\n    InitTriggers();\n'
             '    // 0.11.3: mod set-up after the original triggers are registered (a mod error cannot stop them).\n' + inits + '}')
    for bad in ('_m21b_', 'MapTHanson03B', 'Mission 21B =', 'AIAttackWaveAddUnits4(', 'gv_p08_ZERG_SOUTH'):
        assert bad not in t, bad
    assert 'gf_rm21VikingInit();' in t and 'gt_rmZD_Func' in t and 'gf_rm25AutoInit();' in t
    return t.replace('\n', '\r\n').encode('utf-8')


def objects(data):
    root = E.fromstring(data)
    rich = gas = moved = 0
    for el in root:
        if el.tag != 'ObjectUnit': continue
        p = int(el.get('Player', '0'))
        assert p not in (12, 13, 14), el.get('Id')
        if p in MOVE:
            el.set('Player', str(MOVE[p])); moved += 1
        ut = el.get('UnitType')
        x, y = (float(v) for v in el.get('Position').split(',')[:2])
        if math.hypot(x - CC[0], y - CC[1]) > 16: continue
        if ut == 'MineralField':
            el.set('UnitType', 'RichMineralField'); mult, base = (6, 5), MIN_DEFAULT; rich += 1
        elif ut == 'VespeneGeyser':
            el.set('UnitType', 'RichVespeneGeyser'); mult, base = (2, 1), GAS_DEFAULT; gas += 1
        else: continue
        el.set('Resources', str(int(el.get('Resources') or base) * mult[0] // mult[1]))
        for r in el.findall('Resources'):
            r.set('Value', str(int(r.get('Value')) * mult[0] // mult[1]))
    print('rich', rich, 'gas', gas, 'moved', moved)
    assert (rich, gas) == (6, 1), (rich, gas)
    return E.tostring(root, encoding='utf-8', xml_declaration=True)


def mapinfo(d):
    shift = d.index(b'\x01\x01\x00\x00\x00', 0x90) - 0xa2
    co = 0x87 + shift
    count = int.from_bytes(d[co:co + 4], 'little')
    pos = 0xa2 + shift
    out = bytearray(d)
    seen = []
    for _ in range(1, count):
        seen.append(out[pos])
        if out[pos] in MOVE: out[pos] = MOVE[out[pos]]
        pos = d.index(0, pos + 26) + 1
    assert seen == list(range(1, 12)), seen
    saved = V51.ALLIES; V51.ALLIES = ALLIES
    try: return V51.mapinfo(bytes(out))
    finally: V51.ALLIES = saved


def strings(orig, mod, orig_src_keys):
    text = orig.decode('utf-8-sig').replace('\r\n', '\n').rstrip('\n')
    have = {l.split('=', 1)[0] for l in text.split('\n') if '=' in l}
    add = {}
    for line in mod.decode('utf-8-sig').replace('\r\n', '\n').split('\n'):
        if '=' not in line: continue
        k, v = line.split('=', 1)
        if k in have or k in orig_src_keys or k.startswith('MapInfo/') or k.startswith('Param/Value/RM12_') or k.startswith('Param/Value/RM15_'): continue
        add[k] = v
    for k, (ko, en) in STRINGS.items(): add[k] = f'{ko} /// {en}'
    out = (text + '\n' + '\n'.join(f'{k}={v}' for k, v in add.items()) + '\n').replace('\n', '\r\n').encode('utf-8')
    return set_strings(out, {k: f'{ko} /// {en}' for k, (ko, en) in NAMES.items()})


def port(files_prev, folder):
    orig = {str(p.relative_to(folder)).replace('\\', '/'): p.read_bytes() for p in folder.rglob('*') if p.is_file()}
    assert 't3texturemasks' in orig, len(orig)
    files = dict(orig)
    mod = {n[len(SRC):]: d for n, d in files_prev.items() if n.startswith(SRC)}
    osrc = HERE.parent / 'maps/original_wol/thanson03b'
    for rel, data in mod.items():
        low = rel.lower()
        if low.startswith('assets/'):
            files[rel] = data
        elif low.startswith(GD) and rel not in ENV:
            files[rel] = merge(data, orig[rel]) if rel in orig else data
        elif low.endswith('gamehotkeys.txt'):
            files[rel] = data
    osk = {l.split('=', 1)[0] for l in (osrc / KO).read_text(encoding='utf-8-sig').splitlines() if '=' in l}
    files[KO] = strings(orig[KO], mod[KO], osk)
    files['objects'] = objects(files['objects'])
    files['mapinfo'] = mapinfo(files['mapinfo'])
    saved = V514.NAMES
    V514.NAMES = NAMES
    try: files['documentheader'] = V514.set_header(files['documentheader'])
    finally: V514.NAMES = saved
    files['mapscript.galaxy'] = script(files['mapscript.galaxy'], mod['mapscript.galaxy'].decode('utf-8-sig'))
    for name, data in orig.items():
        if name.startswith('t3') or name in ('triggers', 'regions', 'paintedpathinglayer', 'documentinfo', 'minimap.tga'):
            assert files[name] == data, name
    return {DST + k: v for k, v in files.items()}


def build(source, folder, output):
    if output.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(source) as prev:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt').splitlines()
        assert not any(n.startswith(DST) for n in prev.namelist())
        files = {k: prev.read(k) for k in prev.namelist()}
        files['metadata.txt'] = files['metadata.txt'].replace(OLD, NEW)
        changed = {'metadata.txt'}
        new = port(files, folder)
        files.update(new)
        ko = files[DST + KO]
        V35.gate('kokr', ko)
        for loc in V35.OTHER_LOCALES:
            files[f'{DST}{loc}.sc2data/localizeddata/gamestrings.txt'] = V35.other_locale(ko)
            new[f'{DST}{loc}.sc2data/localizeddata/gamestrings.txt'] = files[f'{DST}{loc}.sc2data/localizeddata/gamestrings.txt']
        for name, data in new.items():
            if name.endswith('.xml') or name.endswith('/objects'): E.fromstring(data)
        try:
            with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as out:
                for info in prev.infolist():
                    out.writestr(copy.copy(info), files[info.filename], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
                for name in sorted(new):
                    zi = zipfile.ZipInfo(name, date_time=(2026, 12, 8, 0, 0, 0))
                    zi.external_attr = 0o644 << 16; zi.compress_type = zipfile.ZIP_DEFLATED
                    out.writestr(zi, files[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(output) as out:
                assert out.testzip() is None and len(out.namelist()) == len(set(out.namelist()))
                for n in prev.namelist():
                    if n not in changed: assert out.read(n) == prev.read(n), n
        except BaseException:
            output.unlink(missing_ok=True); raise
    print(output, len(new), 'TValerian01 files')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path); p.add_argument('folder', type=Path); p.add_argument('output', type=Path)
    a = p.parse_args(); build(a.source, a.folder, a.output)
