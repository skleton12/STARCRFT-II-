#!/usr/bin/env python3
"""0.17.12 -> 0.18.1: 제라툴 3번 미래의 메아리(TZeratul03) 추가 (사용자 2026-11-30 "제라툴 3번째 미션",
"그 동맹있잖음 내가 조종하는게 아닌 새 동맹으로", 선택 "1번 댈람(공허의 유산버젼)지원, 2번 정화자 지원, 3번 네라짐 지원",
"그림자의 경계와 같게").

원본: maps/original_wol/tzeratul03 (사용자 드라이브 추출본 36개). 지형·경로·장식물·지역·트리거 데이터는 원본 그대로.
그림자의 경계(TZeratul02, 0.17.12) 모드 층을 옮긴다: 협동전 제라툴·네라짐 유닛 교체, 건물 협동전/이한리 외형, 공허의 유산 층 의존성(대사),
협동전 제라툴 무기 이름·공방업 줄, 보호막 충전소 건물 충전, 연결체 시간 가속(자날판 복원·캠페인 잠금 해제), 고갈되지 않는 자원 1단계,
백인대장 그림자 돌진·기절. 그림자의 경계 전용(버려진 건물 동력 트리거·구조 교체)은 뺀다.
미래의 메아리 맞춤:
  - 원본 플레이어: 1 제라툴, 2·3·4 저그(AI), 5 저그(AI 없음), 6 공허 추적자(아군), 8 초월체 잔해(중립), 10 버려진 프로토스 기지.
    원본 8번을 11번으로 옮긴다 (스크립트 상수 gv_p08_OVERMIND_REMAINS, objects 4개, mapinfo 레코드).
  - 새 AI 동맹 플레이어 셋 (사용자): 7 댈람(공허의 유산 아이어 프로토스), 8 정화자, 9 네라짐. 그림자의 경계의 군단 소환 버튼 자리에
    [댈람 지원](Ctrl+Q)·[정화자 지원](Ctrl+W)·[네라짐 지원](Ctrl+E): 누르고 보이는·지나갈 수 있는 지도 지점을 왼쪽 클릭하면 그 동맹이
    공허 캠페인 병력을 소환한다(오른쪽 클릭 취소). 댈람 광전사 3·용기병 2·불멸자 1 / 정화자 파수병 3·선동자 2·동력기 1 /
    네라짐 백인대장 3·네라짐 추적자 2·네라짐 암흑 기사 1. 무료, 첫 사용 임무 3분, 재사용 120초, 동맹마다 살아 있는 병력 24기 상한 (모두 시험값).
    동맹 병력은 AI 플레이어 소유(명령 불가)이고 3초마다 스크립트가 지휘한다: 제라툴 15칸 또는 제라툴 연결체 18칸 안에 적이 있으면
    그 적, 없고 8기 이상이면 가장 가까운 적 건물, 아니면 제라툴 곁으로 모인다 (7-0 2번 미션부터 규칙, 시험값).
    mapinfo 레코드 순서 = 0~6, 11, 10, 7, 8, 9 -> 동맹 이름 키 Player09/Player10/Player11.
  - 7-1 저그 규칙: 2·3·4 적 AI 한 단계 위(원본 AICampaignStart 앞), 2~5 능력치 난이도별 5/10/15/25%(주는 피해 105~125%·받는 피해 반비례),
    최소 업그레이드 없음, 공세 원본 x1.5(올림) 뒤 그림자의 경계와 같은 AI 칸 배수·임무 시간 배수.
  - 버려진 기지(연결체 57.5,36.5) 광물 풍부 +20%, 가스 풍부 x2(간헐천·융화소 -> 풍부한 판, 그림자의 경계 0.17.9와 같음).
  - 넘겨받은 원작 유닛(차원 소환되는 추적자·고위 기사 등)은 1초마다 협동전 제라툴 유닛으로 바꾼다. 시작 거신 2기는 원작 그대로.
Game not run.

Usage: python3 tools/build_v0181.py <0.17.12 zip> <tzeratul03 folder> <new output zip>
"""
import argparse, copy, math, re, struct, sys, zipfile
import xml.etree.ElementTree as E
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v035 as V35
import build_v0514 as V514
from build_v051 import set_strings

OLD, NEW = b'version=0.17.12', b'version=0.18.1'
SRC, DST = 'TZeratul02.SC2Map/', 'TZeratul03.SC2Map/'
GD = 'base.sc2data/gamedata/'
KO = 'kokr.sc2data/localizeddata/gamestrings.txt'
ENV = {GD + 'lightdata.xml', GD + 'terraindata.xml', GD + 'waterdata.xml', GD + 'gamedata.xml'}
NEXUS = (57.5, 36.5)
MOVE = {8: 11}
ALLIES = (7, 8, 9)
NAMES = {'MapInfo/Player09/Name': ('댈람', 'Daelaam'), 'MapInfo/Player10/Name': ('정화자', 'Purifiers'),
         'MapInfo/Player11/Name': ('네라짐', 'Nerazim')}
MIN_DEFAULT, GAS_DEFAULT = 1500, 2500
LAST = 'bnet:Liberty Story (Campaign)/0.0/999,file:Campaigns/LibertyStory.SC2Campaign'
VOID = ['bnet:Void (Mod)/0.0/999,file:Mods/Void.SC2Mod',
        'bnet:Void (Campaign)/0.0/999,file:Campaigns/Void.SC2Campaign',
        'bnet:Void Story (Campaign)/0.0/999,file:Campaigns/VoidStory.SC2Campaign']
SHIELD_BATTERY_ORIG = '''    <CUnit id="ShieldBattery">
        <LifeStart value="750" />
        <LifeMax value="750" />
        <ShieldsStart value="750" />
        <ShieldsMax value="750" />
    </CUnit>
'''
STRINGS = {
    'rm18/Name1': ('댈람 지원', 'Daelaam'),
    'rm18/Name2': ('정화자 지원', 'Purifiers'),
    'rm18/Name3': ('네라짐 지원', 'Nerazim'),
    'rm18/Left': ('%s초', '%s s'),
    'rm18/Wait': ('아직 부를 수 없습니다 (%s초).', 'Not ready yet (%s s).'),
    'rm18/Early': ('동맹 지원은 임무 3분부터 부를 수 있습니다.', 'Allied support is available from 3:00.'),
    'rm18/Full': ('그 동맹의 병력이 이미 가득합니다.', 'That ally already has a full army.'),
    'rm18/Aim': ('지원 병력을 보낼 곳을 왼쪽 클릭하세요 (오른쪽 클릭: 취소).', 'Left-click where to send the support (right-click: cancel).'),
    'rm18/BadSpot': ('보이고 지나갈 수 있는 곳을 고르세요.', 'Pick a visible, pathable spot.'),
    'rm18/Arrived': ('동맹 지원군이 도착했습니다.', 'Allied support has arrived.'),
    'Button/Tooltip/RM18_Sup1': ('<c val="ffff8a">댈람 지원 (Ctrl+Q)</c><n/>댈람(아이어 프로토스) 동맹이 고른 곳에 광전사 3·용기병 2·불멸자 1을 소환합니다.<n/>재사용 대기시간 120초. 동맹이 직접 싸웁니다.',
                                 '<c val="ffff8a">Daelaam Support (Ctrl+Q)</c><n/>Your Daelaam ally warps in 3 Zealots, 2 Dragoons and 1 Immortal at the chosen spot.<n/>Cooldown 120 s. The ally fights on its own.'),
    'Button/Tooltip/RM18_Sup2': ('<c val="ffff8a">정화자 지원 (Ctrl+W)</c><n/>정화자 동맹이 고른 곳에 파수병 3·선동자 2·동력기 1을 소환합니다.<n/>재사용 대기시간 120초. 동맹이 직접 싸웁니다.',
                                 '<c val="ffff8a">Purifier Support (Ctrl+W)</c><n/>Your Purifier ally warps in 3 Sentinels, 2 Instigators and 1 Energizer at the chosen spot.<n/>Cooldown 120 s. The ally fights on its own.'),
    'Button/Tooltip/RM18_Sup3': ('<c val="ffff8a">네라짐 지원 (Ctrl+E)</c><n/>네라짐 동맹이 고른 곳에 백인대장 3·네라짐 추적자 2·네라짐 암흑 기사 1을 소환합니다.<n/>재사용 대기시간 120초. 동맹이 직접 싸웁니다.',
                                 '<c val="ffff8a">Nerazim Support (Ctrl+E)</c><n/>Your Nerazim ally warps in 3 Centurions, 2 Nerazim Stalkers and 1 Nerazim Dark Templar at the chosen spot.<n/>Cooldown 120 s. The ally fights on its own.'),
}

ALLY_CODE = r'''
// 0.18.1: three AI ally players (user 2026-11-30): 7 Daelaam, 8 Purifiers, 9 Nerazim. Top-bar call buttons (trial values).
const fixed gv_rmSupFirst = 180.0;
const fixed gv_rmSupCooldown = 120.0;
const int gv_rmSupCap = 24;
int gv_rmSupDlg = c_invalidDialogId;
int[4] gv_rmSupBtn;
int[4] gv_rmSupLbl;
fixed[4] gv_rmSupReady;
int gv_rmSupAim;
fixed gv_rmSupAimAt;

int gf_rmSupArmy (int a) {
    return UnitGroupCount(UnitGroup(null, a, RegionEntireMap(), UnitFilter(0, 0, (1 << c_targetFilterStructure) | (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32))), 0), c_unitCountAll);
}

void gf_rmSupButton (int k, int x, string icon, string tip) {
    int img;
    DialogControlCreate(gv_rmSupDlg, c_triggerControlTypeLabel);
    gv_rmSupLbl[k] = DialogControlLastCreated();
    DialogControlSetSize(gv_rmSupLbl[k], PlayerGroupAll(), 110, 24);
    DialogControlSetPosition(gv_rmSupLbl[k], PlayerGroupAll(), c_anchorTopLeft, x - 20, 0);
    DialogControlCreate(gv_rmSupDlg, c_triggerControlTypeButton);
    gv_rmSupBtn[k] = DialogControlLastCreated();
    DialogControlSetSize(gv_rmSupBtn[k], PlayerGroupAll(), 64, 64);
    DialogControlSetPosition(gv_rmSupBtn[k], PlayerGroupAll(), c_anchorTopLeft, x, 26);
    DialogControlSetPropertyAsText(gv_rmSupBtn[k], c_triggerControlPropertyTooltip, PlayerGroupAll(), StringExternal(tip));
    DialogControlCreate(gv_rmSupDlg, c_triggerControlTypeImage);
    img = DialogControlLastCreated();
    DialogControlSetSize(img, PlayerGroupAll(), 52, 52);
    DialogControlSetPosition(img, PlayerGroupAll(), c_anchorTopLeft, x + 6, 32);
    DialogControlSetPropertyAsString(img, c_triggerControlPropertyImage, PlayerGroupAll(), icon);
    DialogControlSetPropertyAsInt(img, c_triggerControlPropertyImageType, PlayerGroupAll(), c_triggerImageTypeNormal);
}

void gf_rmSupAim (int k) {
    fixed left = gv_rmSupReady[k] - GameGetMissionTime();
    if (GameGetMissionTime() < gv_rmSupFirst) {
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, StringExternal("rm18/Early"));
        return;
    }
    if (left > 0.0) {
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, TextReplaceWord(StringExternal("rm18/Wait"), StringToText("%s"), IntToText(CeilingI(left)), c_stringReplaceAll, c_stringCase));
        return;
    }
    if (gf_rmSupArmy(6 + k) > gv_rmSupCap - 6) {
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, StringExternal("rm18/Full"));
        return;
    }
    gv_rmSupAim = k;
    gv_rmSupAimAt = GameGetMissionTime();
    UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaSubtitle, StringExternal("rm18/Aim"));
}

bool gt_rmSupBtn_Func (bool testConds, bool runActions) {
    int k;
    if (!runActions) { return true; }
    for (k = 1; k <= 3; k += 1) { if (EventDialogControl() == gv_rmSupBtn[k]) { gf_rmSupAim(k); } }
    return true;
}

bool gt_rmSupKey_Func (bool testConds, bool runActions) {
    if (!runActions) { return true; }
    if (EventKeyPressed() == c_keyQ) { gf_rmSupAim(1); }
    else if (EventKeyPressed() == c_keyW) { gf_rmSupAim(2); }
    else if (EventKeyPressed() == c_keyE) { gf_rmSupAim(3); }
    return true;
}

int gf_rmSupSpawn (int a, string kind, int n, point p, int slot) {
    int i;
    int made = 0;
    point q;
    unitgroup g;
    for (i = 1; i <= n; i += 1) {
        q = PointWithOffsetPolar(p, 1.0 + IntToFixed(slot / 6), IntToFixed(slot * 60 + i * 13));
        slot += 1;
        g = UnitCreate(1, kind, 0, a, q, 270.0);
        made += UnitGroupCount(g, c_unitCountAll);
    }
    return made;
}

bool gt_rmSupMouse_Func (bool testConds, bool runActions) {
    int k = gv_rmSupAim;
    int a;
    int made = 0;
    point p;
    if (!runActions || k == 0 || GameGetMissionTime() < gv_rmSupAimAt + 0.2) { return true; }
    gv_rmSupAim = 0;
    p = Point(EventMouseClickedPosXWorld(), EventMouseClickedPosYWorld());
    if (!PointPathingPassable(p) || !VisIsVisibleForPlayer(1, p)) {
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, StringExternal("rm18/BadSpot"));
        return true;
    }
    a = 6 + k;
    if (gv_inCinematic || gv_gameOver) { return true; }
    if (gf_rmSupArmy(a) > gv_rmSupCap - 6) {
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, StringExternal("rm18/Full"));
        return true;
    }
    if (k == 1) {
        made += gf_rmSupSpawn(a, "ZealotAiur", 3, p, 0);
        made += gf_rmSupSpawn(a, "Dragoon", 2, p, 3);
        made += gf_rmSupSpawn(a, "ImmortalAiur", 1, p, 5);
    }
    else if (k == 2) {
        made += gf_rmSupSpawn(a, "ZealotPurifier", 3, p, 0);
        made += gf_rmSupSpawn(a, "StalkerPurifier", 2, p, 3);
        made += gf_rmSupSpawn(a, "SentryPurifier", 1, p, 5);
    }
    else {
        made += gf_rmSupSpawn(a, "ZealotShakuras", 3, p, 0);
        made += gf_rmSupSpawn(a, "StalkerShakuras", 2, p, 3);
        made += gf_rmSupSpawn(a, "DarkTemplarShakuras", 1, p, 5);
    }
    if (made == 0) {
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, StringExternal("rm18/BadSpot"));
        return true;
    }
    gv_rmSupReady[k] = GameGetMissionTime() + gv_rmSupCooldown;
    UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaSubtitle, StringExternal("rm18/Arrived"));
    return true;
}

bool gt_rmSupCancel_Func (bool testConds, bool runActions) {
    if (!runActions) { return true; }
    gv_rmSupAim = 0;
    return true;
}

bool gt_rmSupTimer_Func (bool testConds, bool runActions) {
    int k;
    fixed left;
    if (!runActions || gv_rmSupDlg == c_invalidDialogId) { return true; }
    for (k = 1; k <= 3; k += 1) {
        left = gv_rmSupReady[k] - GameGetMissionTime();
        if (gv_rmSupFirst - GameGetMissionTime() > left) { left = gv_rmSupFirst - GameGetMissionTime(); }
        if (left > 0.0) { DialogControlSetPropertyAsText(gv_rmSupLbl[k], c_triggerControlPropertyText, PlayerGroupAll(), TextReplaceWord(StringExternal("rm18/Left"), StringToText("%s"), IntToText(CeilingI(left)), c_stringReplaceAll, c_stringCase)); }
        else { DialogControlSetPropertyAsText(gv_rmSupLbl[k], c_triggerControlPropertyText, PlayerGroupAll(), StringExternal("rm18/Name" + IntToString(k))); }
    }
    return true;
}

bool gf_rmSupEnemy (int p) {
    return (p >= 2 && p <= 5);
}

unit gf_rmSupClosest (point c, fixed r, bool structures) {
    unitgroup g;
    unit best = null;
    unit u;
    fixed d;
    fixed bd = 9999.0;
    int i;
    if (structures) { g = UnitGroup(null, c_playerAny, RegionEntireMap(), UnitFilter((1 << c_targetFilterStructure), 0, (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32)) | (1 << (c_targetFilterInvulnerable - 32))), 0); }
    else { g = UnitGroup(null, c_playerAny, RegionCircle(c, r), UnitFilter(0, 0, (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32)) | (1 << (c_targetFilterHidden - 32)) | (1 << (c_targetFilterInvulnerable - 32))), 0); }
    for (i = UnitGroupCount(g, c_unitCountAll); i > 0; i -= 1) {
        u = UnitGroupUnit(g, i);
        if (!gf_rmSupEnemy(UnitGetOwner(u))) { continue; }
        d = DistanceBetweenPoints(c, UnitGetPosition(u));
        if (d < bd) { bd = d; best = u; }
    }
    return best;
}

bool gt_rmSupAI_Func (bool testConds, bool runActions) {
    int a;
    int i;
    unitgroup army;
    unitgroup halls;
    unit t;
    point home;
    point c;
    unit s;
    string[4] line;
    int n;
    if (!runActions || gv_inCinematic || gv_gameOver) { return true; }
    // allies follow Zeratul's Protoss upgrade levels (rule: ally upgrades follow the player's)
    line[1] = "ProtossGroundWeapons"; line[2] = "ProtossGroundArmors"; line[3] = "ProtossShields";
    for (a = 7; a <= 9; a += 1) {
        for (i = 1; i <= 3; i += 1) {
            for (n = 1; n <= 3; n += 1) {
                if (TechTreeUpgradeCount(1, line[i] + "Level" + IntToString(n), c_techCountCompleteOnly) > 0) { gf_rmUnitUpgAdd(a, line[i] + "Level" + IntToString(n)); }
            }
        }
    }
    home = Point(57.5, 36.5);
    if (gv_zeratul != null && UnitIsAlive(gv_zeratul)) { home = UnitGetPosition(gv_zeratul); }
    t = null;
    if (gv_zeratul != null && UnitIsAlive(gv_zeratul)) { t = gf_rmSupClosest(UnitGetPosition(gv_zeratul), 15.0, false); }
    if (t == null) {
        halls = UnitGroup("Nexus", 1, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32))), 0);
        for (i = UnitGroupCount(halls, c_unitCountAll); i > 0 && t == null; i -= 1) { t = gf_rmSupClosest(UnitGetPosition(UnitGroupUnit(halls, i)), 18.0, false); }
    }
    for (a = 7; a <= 9; a += 1) {
        army = UnitGroup(null, a, RegionEntireMap(), UnitFilter(0, 0, (1 << c_targetFilterStructure) | (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32))), 0);
        if (UnitGroupCount(army, c_unitCountAll) == 0) { continue; }
        c = UnitGroupCenterOfGroup(army);
        if (t != null) {
            UnitGroupIssueOrder(army, OrderTargetingPoint(AbilityCommand("attack", 0), UnitGetPosition(t)), c_orderQueueReplace);
        }
        else {
            s = null;
            if (UnitGroupCount(army, c_unitCountAll) >= 8) { s = gf_rmSupClosest(c, 0.0, true); }
            if (s != null) { UnitGroupIssueOrder(army, OrderTargetingPoint(AbilityCommand("attack", 0), UnitGetPosition(s)), c_orderQueueReplace); }
            else {
                // gather per unit: only stragglers farther than 6 from Zeratul get an attack-move back (no stop orders, Codex)
                for (n = UnitGroupCount(army, c_unitCountAll); n > 0; n -= 1) {
                    if (DistanceBetweenPoints(UnitGetPosition(UnitGroupUnit(army, n)), home) > 6.0) {
                        UnitIssueOrder(UnitGroupUnit(army, n), OrderTargetingPoint(AbilityCommand("attack", 0), home), c_orderQueueReplace);
                    }
                }
            }
        }
    }
    return true;
}

void gf_rmSupAlliances () {
    int a;
    int b;
    for (a = 7; a <= 9; a += 1) {
        for (b = 0; b <= 15; b += 1) {
            if (b == a || b == 0) { continue; }
            if (gf_rmSupEnemy(b)) { libNtve_gf_SetAlliance(a, b, libNtve_ge_AllianceSetting_Enemy); }
            else if (b == 11) { libNtve_gf_SetAlliance(a, b, libNtve_ge_AllianceSetting_Neutral); }
            else if (b == 10) { libNtve_gf_SetAlliance(a, b, libNtve_ge_AllianceSetting_Ally); }
            else { libNtve_gf_SetAlliance(a, b, libNtve_ge_AllianceSetting_AllyWithSharedVision); }
        }
        PlayerSetDifficulty(a, 5);
    }
    // Nerazim Centurions get Shadow Charge / Shadow Stun like Zeratul's.
    gf_rmUnitUpgAdd(9, "ZealotResearchShadowCharge");
    gf_rmUnitUpgAdd(9, "ZealotResearchShadowStun");
}

void gf_rmSupUI () {
    trigger t;
    if (gv_rmSupDlg != c_invalidDialogId) { return; }
    DialogCreate(290, 96, c_anchorTop, 0, 4, false);
    gv_rmSupDlg = DialogLastCreated();
    DialogSetImageVisible(gv_rmSupDlg, false);
    gf_rmSupButton(1, 24, "Assets\\Textures\\btn-unit-protoss-zealot-aiur.dds", "Button/Tooltip/RM18_Sup1");
    gf_rmSupButton(2, 112, "Assets\\Textures\\btn-unit-protoss-zealot-purifier.dds", "Button/Tooltip/RM18_Sup2");
    gf_rmSupButton(3, 200, "Assets\\Textures\\btn-unit-protoss-zealot-nerazim.dds", "Button/Tooltip/RM18_Sup3");
    DialogSetVisible(gv_rmSupDlg, PlayerGroupSingle(1), true);
    t = TriggerCreate("gt_rmSupBtn_Func");
    TriggerAddEventDialogControl(t, 1, c_invalidDialogControlId, c_triggerControlEventTypeClick);
    t = TriggerCreate("gt_rmSupKey_Func");
    TriggerAddEventKeyPressed(t, 1, c_keyQ, true, c_keyModifierStateExclude, c_keyModifierStateRequire, c_keyModifierStateExclude);
    TriggerAddEventKeyPressed(t, 1, c_keyW, true, c_keyModifierStateExclude, c_keyModifierStateRequire, c_keyModifierStateExclude);
    TriggerAddEventKeyPressed(t, 1, c_keyE, true, c_keyModifierStateExclude, c_keyModifierStateRequire, c_keyModifierStateExclude);
    t = TriggerCreate("gt_rmSupMouse_Func");
    TriggerAddEventMouseClicked(t, 1, c_mouseButtonLeft, true);
    t = TriggerCreate("gt_rmSupCancel_Func");
    TriggerAddEventMouseClicked(t, 1, c_mouseButtonRight, true);
    t = TriggerCreate("gt_rmSupTimer_Func");
    TriggerAddEventTimePeriodic(t, 0.5, c_timeGame);
    t = TriggerCreate("gt_rmSupAI_Func");
    TriggerAddEventTimePeriodic(t, 3.0, c_timeGame);
}

'''

ENEMY_CODE = '''void gf_rm18Enemy () {
    int p;
    int v;
    v = libNtve_gf_DifficultyValueInt(5, 10, 15, 25);
    for (p=2;p<=5;p+=1) {
        if (p <= 4) { gf_rmAIUp(p); }
        PlayerModifyPropertyInt(p,c_playerPropDamageDealtPercent,c_playerPropOperSetTo,100+v);
        PlayerModifyPropertyInt(p,c_playerPropDamageTakenPercent,c_playerPropOperSetTo,10000/(100+v));
    }
}
'''

# player-1 original Protoss units -> co-op Zeratul / Nerazim units (rescued warp-ins etc.), every tick.
SWAP = [('Zealot', 'ZealotShakuras'), ('Stalker', 'ZeratulStalker'), ('Sentry', 'ZeratulSentry'),
        ('DarkTemplar', 'ZeratulDarkTemplar'), ('HighTemplar', 'ZeratulDarkArchon'), ('Immortal', 'ZeratulImmortal'),
        ('Observer', 'ZeratulObserver'), ('WarpPrism', 'ZeratulWarpPrism'), ('WarpPrismPhasing', 'ZeratulWarpPrismPhasing')]
HELP = {'Zealot': 'ZealotShakuras', 'Stalker': 'ZeratulStalker', 'Immortal': 'ZeratulImmortal', 'Observer': 'ZeratulObserver',
        'DarkTemplar': 'ZeratulDarkTemplar', 'HighTemplar': 'ZeratulDarkArchon'}


def sub1(t, a, b, n=1):
    assert t.count(a) == n, (a[:80], t.count(a)); return t.replace(a, b)


def cut(t, start, end):
    a = t.index(start); b = t.index(end, a)
    return t[:a] + t[b:]


def mod_blocks(mod):
    """Mod code from the TZeratul02 script: the main block (after InitGlobals) and the regen function."""
    a = mod.index('// 0.17.1 (user 2026-11-29): enemy rules')
    b = mod.index('void gf_rm17Init () {', a); b = mod.index('\n}\n', b) + 3
    main = mod[a:b]
    r = mod.index('unitgroup gv_rm17RegenDone;')
    r2 = mod.index('\nvoid InitTriggers () {', r)
    regen = mod[r:r2]
    regen = regen[:regen.index('// Abandoned buildings:')] + regen[regen.index('// 0.17.6: Inexhaustible'):] if '// Abandoned buildings:' in regen else regen
    return main, regen


def adapt(main):
    # enemy: Zerg rules replace the Protoss block
    a = main.index('void gf_rm17Enemy () {'); b = main.index('\n}\n', a) + 3
    main = main[:a] + ENEMY_CODE + main[b:]
    # legion calls -> AI ally support
    main = cut(main, '// Legion calls', '// Player units -> co-op Zeratul')
    main = sub1(main, '// Player units -> co-op Zeratul', ALLY_CODE.lstrip('\n') + '// Player units -> co-op Zeratul')
    # tick: swap original units the mission hands over
    swap = ''.join(f'        else if (ty == "{o}") {{ if (gf_rm18Aged(u)) {{ libNtve_gf_ReplaceUnit(u, "{n}", libNtve_ge_ReplaceUnitOptions_OldUnitsRelative); }} continue; }}\n' for o, n in SWAP)
    main = sub1(main, '''        ty = UnitGetType(u);
''', '''        ty = UnitGetType(u);
        if (ty == "") { continue; }
''' + swap)
    main = sub1(main, '// Player units -> co-op Zeratul', '''// 0.18.1: units handed over by the mission are swapped 8 s after they become Zeratul's, so rescue transmissions
// and camera pans that still use the original unit finish first (Codex). Custom value slot 7 = first seen time.
bool gf_rm18Aged (unit u) {
    fixed seen = UnitGetCustomValue(u, 7);
    if (seen <= 0.0) { UnitSetCustomValue(u, 7, GameGetMissionTime() + 0.01); return false; }
    // swap only an idle unit, so orders given right after the rescue are not lost (Codex)
    return GameGetMissionTime() - seen >= 8.0 && UnitOrderCount(u) == 0;
}

// Player units -> co-op Zeratul''')
    main = sub1(main, '''    gf_rmUnitUpgAdd(1, "ZeratulImmortalRange");''', '''    gf_rmUnitUpgAdd(1, "ZeratulImmortalRange");''')
    init_old = main[main.index('void gf_rm17Init () {'):]
    init_new = '''void gf_rm17Init () {
    AchievementsDisable(1);
    gf_rmSupAlliances();
    gf_rm17Units();
    gf_rmSupUI();
    TriggerAddEventTimePeriodic(TriggerCreate("gt_rm17Regen_Func"), 0.5, c_timeGame);
}
'''
    main = main.replace(init_old, init_new)
    assert 'gt_rm17Power_Func' not in main and 'gf_rmLeg' not in main
    return main


def waves(t):
    n = 0
    def rep(m):
        nonlocal n; n += 1
        a = [int(x) for x in m.group(1).split(',')]
        a = [math.ceil(x * 1.5) for x in a]
        return f'gf_rmWave4({a[0]}, {a[1]}, {a[2]}, {a[3]}, {m.group(2)})'
    t = re.sub(r'AIAttackWaveAddUnits4\(\s*(\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*\d+)\s*,\s*("[^"]+")\)', rep, t)
    return t, n


def script(raw, mod):
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    mod = mod.replace('\r\n', '\n')
    main, regen = mod_blocks(mod)
    main = adapt(main)
    t = sub1(t, 'const int gv_p08_OVERMIND_REMAINS = 8;', 'const int gv_p08_OVERMIND_REMAINS = 11;')
    # insert the mod block right after InitGlobals
    g = t.index('void InitGlobals () {'); g = t.index('\n}\n', g) + 3
    t = t[:g] + '\n' + main + '\n' + t[g:]
    t = sub1(t, '\nvoid InitTriggers () {', '\n' + regen.rstrip('\n') + '\n\nvoid InitTriggers () {')
    t = sub1(t, '    AICampaignStart(gv_p02_ZERG_LOW_GROUND_AI);\n', '    gf_rm18Enemy();\n    AICampaignStart(gv_p02_ZERG_LOW_GROUND_AI);\n')
    t, n = waves(t)
    assert n >= 10, n
    print('waves', n)
    for o, nn in HELP.items():
        t = sub1(t, f'libCamp_gf_AddUnitTypeToUnitHelpPanel("{o}", false, gv_p01_USER);', f'libCamp_gf_AddUnitTypeToUnitHelpPanel("{nn}", false, gv_p01_USER);')
    t = sub1(t, '(UnitGetType(EventUnit()) != "Observer")', '(UnitGetType(EventUnit()) != "Observer") && (UnitGetType(EventUnit()) != "ZeratulObserver")', 2)
    t = sub1(t, '    InitTriggers();\n}', '    InitTriggers();\n    gf_rm17Init();\n}')
    return t.replace('\n', '\r\n').encode('utf-8')


def objects(data):
    root = E.fromstring(data)
    rich = gas = moved = 0
    for el in root:
        if el.tag != 'ObjectUnit': continue
        p = int(el.get('Player', '0'))
        if p in MOVE:
            el.set('Player', str(MOVE[p])); moved += 1
        ut = el.get('UnitType')
        x, y = (float(v) for v in el.get('Position').split(',')[:2])
        if math.hypot(x - NEXUS[0], y - NEXUS[1]) > 12: continue
        if ut == 'MineralField':
            el.set('UnitType', 'RichMineralField'); mult, base = (6, 5), MIN_DEFAULT; rich += 1
        elif ut == 'VespeneGeyser':
            el.set('UnitType', 'RichVespeneGeyser'); mult, base = (2, 1), GAS_DEFAULT; gas += 1
        elif ut == 'Assimilator':
            el.set('UnitType', 'AssimilatorRich'); mult, base = (2, 1), GAS_DEFAULT; gas += 1
        else: continue
        el.set('Resources', str(int(el.get('Resources') or base) * mult[0] // mult[1]))
        for r in el.findall('Resources'):
            r.set('Value', str(int(r.get('Value')) * mult[0] // mult[1]))
    print('rich minerals', rich, 'gas', gas, 'moved', moved)
    assert moved == 4 and gas == 2 and rich >= 6, (rich, gas, moved)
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
    assert seen == [1, 2, 3, 4, 5, 6, 8, 10], seen
    recs = b''.join(bytes([n, 2]) + b'\0' * 3 + (-1).to_bytes(4, 'little', signed=True) + b'Prot' + b'\0' * 14 for n in ALLIES)
    out = bytes(out[:pos]) + recs + bytes(out[pos:])
    out = bytearray(out)
    out[co:co + 4] = (count + len(ALLIES)).to_bytes(4, 'little')
    return bytes(out)


def header(d):
    saved = V514.NAMES; V514.NAMES = NAMES
    try: d = V514.set_header(d)   # names first: set_header reads the entries right after the LibertyStory dependency
    finally: V514.NAMES = saved
    i = d.index(b'bnet:'); n = struct.unpack('<I', d[i - 4:i])[0]; assert n == 3
    end = d.index((LAST + '\x00').encode()) + len(LAST) + 1
    return d[:i - 4] + struct.pack('<I', n + len(VOID)) + d[i:end] + b''.join(a.encode() + b'\x00' for a in VOID) + d[end:]


def docinfo(d):
    t = d.decode('utf-8-sig'); a = '<Value>' + LAST + '</Value>'
    assert t.count(a) == 1
    return t.replace(a, a + ''.join('\n        <Value>' + x + '</Value>' for x in VOID)).encode('utf-8')


def strings(orig, mod, orig_src_keys):
    text = orig.decode('utf-8-sig').replace('\r\n', '\n').rstrip('\n')
    have = {l.split('=', 1)[0] for l in text.split('\n') if '=' in l}
    add = {}
    for line in mod.decode('utf-8-sig').replace('\r\n', '\n').split('\n'):
        if '=' not in line: continue
        k, v = line.split('=', 1)
        if k in have or k in orig_src_keys or k.startswith('MapInfo/'): continue
        add[k] = v
    out = (text + '\n' + '\n'.join(f'{k}={v}' for k, v in add.items()) + '\n').replace('\n', '\r\n').encode('utf-8')
    return set_strings(out, {k: f'{ko} /// {en}' for k, (ko, en) in {**NAMES, **STRINGS}.items()})


def unitdata(mod):
    t = mod.decode('utf-8-sig')
    t = sub1(t, SHIELD_BATTERY_ORIG, '') if SHIELD_BATTERY_ORIG in t else sub1(t, SHIELD_BATTERY_ORIG.replace('\n', '\r\n'), '')
    return t.encode('utf-8')


def build(source, folder, output):
    if output.exists(): raise ValueError('Output must be new')
    orig = {str(p.relative_to(folder)).replace('\\', '/'): p.read_bytes() for p in folder.rglob('*') if p.is_file()}
    assert 't3texturemasks' in orig, len(orig)
    with zipfile.ZipFile(source) as prev:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt').splitlines()
        assert not any(n.startswith(DST) for n in prev.namelist())
        files = dict(orig)
        mod = {n[len(SRC):]: prev.read(n) for n in prev.namelist() if n.startswith(SRC)}
        osrc = HERE.parent / 'maps/original_wol/tzeratul02'
        for rel, data in mod.items():
            low = rel.lower()
            if low.startswith('assets/'):
                files[rel] = data
            elif rel.startswith(GD) and rel not in ENV:
                files[rel] = unitdata(data) if rel == GD + 'unitdata.xml' else data
            elif low.endswith('gamehotkeys.txt'):
                files[rel] = data
        osk = {l.split('=', 1)[0] for l in (osrc / KO).read_text(encoding='utf-8-sig').splitlines() if '=' in l}
        files[KO] = strings(orig[KO], mod[KO], osk)
        files['objects'] = objects(files['objects'])
        files['mapinfo'] = mapinfo(files['mapinfo'])
        files['documentheader'] = header(files['documentheader'])
        files['documentinfo'] = docinfo(files['documentinfo'])
        files['mapscript.galaxy'] = script(files['mapscript.galaxy'], mod['mapscript.galaxy'].decode('utf-8-sig'))
        V35.gate('kokr', files[KO])
        for loc in V35.OTHER_LOCALES:
            files[f'{loc}.sc2data/localizeddata/gamestrings.txt'] = V35.other_locale(files[KO])
        for name, data in orig.items():
            if name.startswith('t3') or name in ('triggers', 'regions', 'paintedpathinglayer', 'minimap.tga'):
                assert files[name] == data, name
        for name, data in files.items():
            if name.endswith('.xml') or name == 'objects': E.fromstring(data)
        try:
            with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as out:
                for info in prev.infolist():
                    d = prev.read(info.filename)
                    if info.filename == 'metadata.txt': d = d.replace(OLD, NEW)
                    out.writestr(copy.copy(info), d, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
                for name in sorted(files):
                    zi = zipfile.ZipInfo(DST + name, date_time=(2026, 11, 30, 0, 0, 0))
                    zi.external_attr = 0o644 << 16; zi.compress_type = zipfile.ZIP_DEFLATED
                    out.writestr(zi, files[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(output) as out:
                assert out.testzip() is None and len(out.namelist()) == len(set(out.namelist()))
        except BaseException:
            output.unlink(missing_ok=True); raise
    print(output, len(files), 'TZeratul03 files')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path); p.add_argument('folder', type=Path); p.add_argument('output', type=Path)
    a = p.parse_args(); build(a.source, a.folder, a.output)
