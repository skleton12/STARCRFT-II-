#!/usr/bin/env python3
"""0.18.7 -> 0.19.1: 제라툴 마지막 미션 암흑 속에서(TZeratul04) 추가 (사용자 2026-12-01 "다음 미션 제라툴 마지막 미션",
동맹 "살아남은 테란과 원시저그 + 수정탑으로 소환되는 댈람, 탈다림, 정화자", "테란과 원시저그는 클릭 형태로 프로토스 동맹들을 각 200인구수와
모든 병력(댈람은 댈람, 정화자는 정화자, 탈다림은 탈다림 유닛)을 선택 소환 가능한 동맹들의 수정탑 부여 최대 15명 소환 가능",
"그 기록 보관소 좌 우 앞에 수정탑 존재", "한 번에 15기까지, 무료+재사용 대기", 적 "저그 규칙 그대로").

원본: maps/original_wol/tzeratul04 (사용자 드라이브 추출본 36개). 지형·경로·장식물·지역·트리거 데이터는 원본 그대로,
원본 데이터 덮어쓰기(애벌레 생성 SpawnLarva)는 모드 데이터에 합친다.
미래의 메아리(TZeratul03, 0.18.7) 모드 층을 옮긴다: 협동전 제라툴·네라짐 유닛 교체, 건물 협동전/이한리 외형, 공허의 유산 층 의존성(대사),
협동전 제라툴 무기 이름·공방업 줄, 보호막 충전소 건물 충전, 연결체 시간 가속, 고갈되지 않는 자원 1단계, 백인대장 돌진·기절,
공허 암흑 집정관 + 혼돈의 폭풍, 이한리 정화자 거신. 미래의 메아리 전용 동맹(댈람·정화자·네라짐 클릭 소환)은 새 동맹으로 바꾼다.
암흑 속에서 맞춤:
  - 원본 플레이어: 1 제라툴, 2 아군 프로토스, 4·5·6·7 저그(AI), 8 기록 보관소, 10 증원 프로토스. 빈 칸 11~15에 새 AI 동맹 다섯:
    11 테란 생존자, 12 원시저그, 13 댈람, 14 정화자, 15 탈다림. mapinfo 레코드 순서 = 0, 1, 2, 4~8, 10, 11~15 -> 이름 키 Player09~13.
  - 11·12: 화면 위 [테란 지원](Ctrl+Q)·[원시저그 지원](Ctrl+W) -> 지도 왼쪽 클릭 지점에 8기 묶음(해병 4·불곰 2·화염방사병 1·의무관 1 /
    원시 저글링 4·원시 바퀴 2·원시 히드라리스크 2). 무료, 첫 사용 임무 3분, 재사용 120초, 동맹마다 32기 (미래의 메아리와 같은 시험값).
    원시저그 유닛은 탈옥 맵(TTosh03A)의 현재 데이터를 catalog_closure로 떠 온다(연출 액터 포함, 3단계·유전자·합체 가지 제외).
  - 13·14·15: 기록 보관소(65,61) 왼쪽(58,61)·오른쪽(72,61)·앞(65,54)에 그 동맹의 수정탑(무적; 정화자는 협동전 정화자 수정탑,
    탈다림은 탈다림 수정탑 외형). 플레이어가 수정탑을 선택하면 화면 위에 그 진영의 공허 캠페인 병력 버튼 판이 뜨고, 누르면 그 동맹
    소유로 수정탑 옆에 1기 소환. 무료, 한 번에 15기까지, 15기를 다 쓰면 재사용 대기 120초 뒤 다시 15기, 동맹마다 인구 200 (시험값).
    댈람 광전사·파수기·용기병·고위 기사·복수자·불멸자·파괴자(리버)·관측선·불사조·정찰기·우주모함·중재자 / 정화자 파수병·동력기·
    선동자·사도·거신·신기루·폭풍함 / 탈다림 승천자·피의 사냥꾼·선봉대·분노수호자·파멸자·탈다림 우주모함.
  - 동맹 병력(11~15)은 명령 불가(AI 플레이어)이고 3초마다 스크립트가 지휘한다: 병력 12칸 안 적 -> 기록 보관소 25칸·제라툴 연결체 18칸 안 적
    -> 아니면 집결지(프로토스는 자기 수정탑, 테란·원시저그는 기록 보관소 앞)로 10칸 밖·명령 없는 유닛만. 생존 임무라 적 기지는 치지 않는다.
    동맹이 잡은 저그도 원작 처치 수 목표에 센다(원작은 1·2번만 셈).
  - 7-1 저그 규칙: 4~7 적 AI 한 단계 위(원본 CampaignInitAI 앞), 능력치 5/10/15/25%, 최소 업그레이드 없음.
    이 임무의 공세는 AI 공세가 아니라 스크립트 생성(195줄)이라 생성 수 = 원본 x1.5 x 난이도 배수(1.25/1.35/1.5/1.8 = AI 한 단계 위 칸 배수)
    x 임무 시간 배수(0.7 -> 1.4), 한 줄 최대 150 (시험값).
  - 원작 증원(차원 관문으로 오는 아이어 병력, 보급을 쓰지 않음)은 원작 그대로 둔다(보급을 쓰는 유닛만 협동전 제라툴 유닛으로 바꿈).
    연출 중에는 바꾸지 않는다.
  - 제라툴 본진(연결체 27.5,28.5·33.5,22.5) 광물 풍부 +20%, 가스 풍부 x2.
Game not run.

Usage: python3 tools/build_v0191.py <0.18.7 zip> <tzeratul04 folder> <new output zip>
"""
import argparse, copy, math, re, struct, subprocess, sys, zipfile, tempfile
import xml.etree.ElementTree as E
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v035 as V35
import build_v0514 as V514
import build_v0101 as V1
from build_v051 import set_strings

OLD, NEW = b'version=0.18.7', b'version=0.19.1'
SRC, DST = 'TZeratul03.SC2Map/', 'TZeratul04.SC2Map/'
DONOR = 'TTosh03A.SC2Map/'
GD = 'base.sc2data/gamedata/'
KO = 'kokr.sc2data/localizeddata/gamestrings.txt'
ENV = {GD + 'lightdata.xml', GD + 'terraindata.xml', GD + 'waterdata.xml', GD + 'gamedata.xml'}
NEXUSES = ((27.5, 28.5), (33.5, 22.5))
ALLIES = ((11, b'Terr'), (12, b'Zerg'), (13, b'Prot'), (14, b'Prot'), (15, b'Prot'))
NAMES = {'MapInfo/Player09/Name': ('테란 생존자', 'Terran Survivors'), 'MapInfo/Player10/Name': ('원시저그', 'Primal Zerg'),
         'MapInfo/Player11/Name': ('댈람', 'Daelaam'), 'MapInfo/Player12/Name': ('정화자', 'Purifiers'),
         'MapInfo/Player13/Name': ('탈다림', "Tal'darim")}
MIN_DEFAULT, GAS_DEFAULT = 1500, 2500
LAST = 'bnet:Liberty Story (Campaign)/0.0/999,file:Campaigns/LibertyStory.SC2Campaign'
VOID = ['bnet:Void (Mod)/0.0/999,file:Mods/Void.SC2Mod',
        'bnet:Void (Campaign)/0.0/999,file:Campaigns/Void.SC2Campaign',
        'bnet:Void Story (Campaign)/0.0/999,file:Campaigns/VoidStory.SC2Campaign']
SOURCE = HERE.parent / 'source'
CLOSURE_BASE = [str(p) for p in V1.BASE] + [str(SOURCE / x / 'base.sc2data/gamedata') for x in
                ('void.sc2mod', 'void.sc2campaign', 'voidstory.sc2campaign', 'voidmulti.sc2mod')]
PRIMAL_ROOTS = ('DehakaZerglingLevel2,DehakaRoachLevel2,DehakaHydraliskLevel2,DehakaHydraliskLevel2AttackMissile,'
                'DehakaHydraliskLevel2MeleeAttack,DehakaHydraliskLevel2BurrowedSplat,DehakaRoachLevel2AttackMissile,'
                'DehakaRoachLevel2MeleeAttack,DehakaRoachLevel2BurrowedSplat,DehakaRoachAttackStart,DehakaRoachAttackImpact,'
                'DehakaZerglingLevel2Attack,DehakaZerglingLevel2AttackLaunch,DehakaZerglingLevel2BurrowedSplat')
PRIMAL_OPTS = ['allow=^Dehaka(Zergling|Roach|Hydralisk)Level2$', 'skip=Level3|Gene|Merge|Glevig|MoveSpeed|Igniter|Slivan']

# faction pylon units: (unit, button face)
FACTIONS = {
    1: [('ZealotAiur', 'ZealotAiur'), ('SentryAiur', 'SentryAiur'), ('Dragoon', 'Dragoon'), ('HighArchonTemplar', 'HighTemplarAiur'),
        ('DarkTemplarAiur', 'DarkTemplarAiur'), ('ImmortalAiur', 'ImmortalAiur'), ('Reaver', 'Reaver'), ('Observer', 'Observer'),
        ('PhoenixAiur', 'PhoenixAiur'), ('Scout', 'Scout'), ('CarrierAiur', 'CarrierAiur'), ('ArbiterMP', 'Arbiter')],
    2: [('ZealotPurifier', 'ZealotPurifier'), ('SentryPurifier', 'SentryPurifier'), ('StalkerPurifier', 'StalkerPurifier'),
        ('Adept', 'WarpInAdept'), ('ColossusPurifier', 'ColossusPurifier'), ('PhoenixPurifier', 'VoidPhoenixPurifier'),
        ('TempestPurifier', 'VoidCarrierPurifier')],
    3: [('HighTemplarTaldarim', 'HighTemplarTaldarim'), ('DarkTemplarTaldarim', 'DarkTemplarTaldarim'),
        ('ImmortalTaldarim', 'ImmortalTaldarim'), ('ColossusTaldarim', 'ColossusTaldarim'), ('VoidRayTaldarim', 'VoidRayTaldarim'),
        ('CarrierTaldarim', 'CarrierTaldarim')],
}
PYLONS = {1: (58.0, 61.0), 2: (72.0, 61.0), 3: (65.0, 54.0)}

STRINGS = {
    'rm19/Name1': ('테란 지원', 'Terrans'),
    'rm19/Name2': ('원시저그 지원', 'Primal Zerg'),
    'rm19/Left': ('%s초', '%s s'),
    'rm19/Wait': ('아직 부를 수 없습니다 (%s초).', 'Not ready yet (%s s).'),
    'rm19/Early': ('동맹 지원은 임무 3분부터 부를 수 있습니다.', 'Allied support is available from 3:00.'),
    'rm19/Full': ('그 동맹의 병력이 이미 가득합니다.', 'That ally already has a full army.'),
    'rm19/Aim': ('지원 병력을 보낼 곳을 왼쪽 클릭하세요 (오른쪽 클릭: 취소).', 'Left-click where to send the support (right-click: cancel).'),
    'rm19/BadSpot': ('보이고 지나갈 수 있는 곳을 고르세요.', 'Pick a visible, pathable spot.'),
    'rm19/Arrived': ('동맹 지원군이 도착했습니다.', 'Allied support has arrived.'),
    'rm19/Fac1': ('댈람 수정탑', 'Daelaam Pylon'),
    'rm19/Fac2': ('정화자 수정탑', 'Purifier Pylon'),
    'rm19/Fac3': ('탈다림 수정탑', "Tal'darim Pylon"),
    'rm19/Status': ('소환 가능 %s/15 · 인구 %u/200', 'Can summon %s/15 · Supply %u/200'),
    'rm19/Cool': ('재사용 대기 %s초 · 인구 %u/200', 'Cooldown %s s · Supply %u/200'),
    'rm19/Food': ('인구 %s · 무료 소환', 'Supply %s · free'),
    'rm19/PylonFull': ('이 동맹의 인구가 가득합니다 (200).', 'This ally is at its supply limit (200).'),
    'rm19/PylonWait': ('이번 소환 15기를 다 썼습니다. 재사용 대기 %s초.', 'All 15 summons used. Cooldown %s s.'),
    'rm19/Hint': ('기록 보관소 옆 동맹 수정탑을 선택하면 댈람·정화자·탈다림 병력을 소환할 수 있습니다.',
                  "Select an allied Pylon beside the Archive to summon Daelaam, Purifier or Tal'darim forces."),
    'Button/Tooltip/RM19_Sup1': ('<c val="ffff8a">테란 지원 (Ctrl+Q)</c><n/>살아남은 테란 동맹이 고른 곳에 해병 4·불곰 2·화염방사병 1·의무관 1을 내려보냅니다.<n/>재사용 대기시간 120초. 동맹이 직접 싸웁니다.',
                                 '<c val="ffff8a">Terran Support (Ctrl+Q)</c><n/>The surviving Terrans send 4 Marines, 2 Marauders, 1 Firebat and 1 Medic to the chosen spot.<n/>Cooldown 120 s. The ally fights on its own.'),
    'Button/Tooltip/RM19_Sup2': ('<c val="ffff8a">원시저그 지원 (Ctrl+W)</c><n/>원시저그 동맹이 고른 곳에 원시 저글링 4·원시 바퀴 2·원시 히드라리스크 2를 보냅니다.<n/>재사용 대기시간 120초. 동맹이 직접 싸웁니다.',
                                 '<c val="ffff8a">Primal Zerg Support (Ctrl+W)</c><n/>The Primal Zerg send 4 Primal Zerglings, 2 Primal Roaches and 2 Primal Hydralisks to the chosen spot.<n/>Cooldown 120 s. The ally fights on its own.'),
}


def faction_code():
    out = []
    for k, units in FACTIONS.items():
        for unit, face in units:
            out.append(f'    gf_rm19Add({k}, "{unit}", "{face}");\n')
    return ''.join(out)


ALLY_CODE = r'''// 0.19.1 (user 2026-12-01): five AI allies. 11 Terran survivors and 12 Primal Zerg answer top-bar click calls;
// 13 Daelaam, 14 Purifiers, 15 Tal'darim own pylons beside the Archive: select one to summon that faction's units (trial values).
const fixed gv_rmSupFirst = 180.0;
const fixed gv_rmSupCooldown = 120.0;
const int gv_rmSupCap = 32;
int gv_rmSupDlg = c_invalidDialogId;
int[3] gv_rmSupBtn;
int[3] gv_rmSupLbl;
fixed[3] gv_rmSupReady;
int gv_rmSupAim;
fixed gv_rmSupAimAt;
const int gv_rm19Wave = 15;
const fixed gv_rm19Cooldown = 120.0;
const int gv_rm19FoodCap = 200;
unit[4] gv_rm19Pylon;
int[4] gv_rm19Left;
fixed[4] gv_rm19Ready;
int[4] gv_rm19Dlg;
int[4] gv_rm19Lbl;
int[4][13] gv_rm19Btn;
string[4][13] gv_rm19Kind;
int[4] gv_rm19N;
int gv_rm19Slot;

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
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, StringExternal("rm19/Early"));
        return;
    }
    if (left > 0.0) {
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, TextReplaceWord(StringExternal("rm19/Wait"), StringToText("%s"), IntToText(CeilingI(left)), c_stringReplaceAll, c_stringCase));
        return;
    }
    if (gf_rmSupArmy(10 + k) > gv_rmSupCap - 8) {
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, StringExternal("rm19/Full"));
        return;
    }
    gv_rmSupAim = k;
    gv_rmSupAimAt = GameGetMissionTime();
    UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaSubtitle, StringExternal("rm19/Aim"));
}

int gf_rmSupSpawn (int a, string kind, int n, point p, int slot) {
    int i;
    int made = 0;
    point q;
    unitgroup g;
    for (i = 1; i <= n; i += 1) {
        q = PointWithOffsetPolar(p, 1.75, IntToFixed(slot * 45));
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
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, StringExternal("rm19/BadSpot"));
        return true;
    }
    a = 10 + k;
    if (gv_inCinematic || gv_gameOver) { return true; }
    if (gf_rmSupArmy(a) > gv_rmSupCap - 8) {
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, StringExternal("rm19/Full"));
        return true;
    }
    if (k == 1) {
        made += gf_rmSupSpawn(a, "Marine", 4, p, 0);
        made += gf_rmSupSpawn(a, "Marauder", 2, p, 4);
        made += gf_rmSupSpawn(a, "Firebat", 1, p, 6);
        made += gf_rmSupSpawn(a, "Medic", 1, p, 7);
    }
    else {
        made += gf_rmSupSpawn(a, "DehakaZerglingLevel2", 4, p, 0);
        made += gf_rmSupSpawn(a, "DehakaRoachLevel2", 2, p, 4);
        made += gf_rmSupSpawn(a, "DehakaHydraliskLevel2", 2, p, 6);
    }
    if (made == 0) {
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, StringExternal("rm19/BadSpot"));
        return true;
    }
    gv_rmSupReady[k] = GameGetMissionTime() + gv_rmSupCooldown;
    UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaSubtitle, StringExternal("rm19/Arrived"));
    return true;
}

bool gt_rmSupCancel_Func (bool testConds, bool runActions) {
    if (!runActions) { return true; }
    gv_rmSupAim = 0;
    return true;
}

bool gt_rmSupKey_Func (bool testConds, bool runActions) {
    if (!runActions) { return true; }
    if (EventKeyPressed() == c_keyQ) { gf_rmSupAim(1); }
    else if (EventKeyPressed() == c_keyW) { gf_rmSupAim(2); }
    return true;
}

// ---- faction pylons (13 Daelaam, 14 Purifiers, 15 Tal'darim) ----
int gf_rm19Food (string kind) {
    fixed f = StringToFixed(CatalogFieldValueGet(c_gameCatalogUnit, kind, "Food", 0));
    if (f < 0.0) { f = -f; }
    return CeilingI(f);
}

void gf_rm19Label (int k) {
    int a = 12 + k;
    text t;
    fixed left = gv_rm19Ready[k] - GameGetMissionTime();
    if (gv_rm19Left[k] > 0 || left <= 0.0) {
        t = TextReplaceWord(StringExternal("rm19/Status"), StringToText("%s"), IntToText(gv_rm19Left[k]), c_stringReplaceAll, c_stringCase);
    }
    else {
        t = TextReplaceWord(StringExternal("rm19/Cool"), StringToText("%s"), IntToText(CeilingI(left)), c_stringReplaceAll, c_stringCase);
    }
    t = TextReplaceWord(t, StringToText("%u"), IntToText(PlayerGetPropertyInt(a, c_playerPropSuppliesUsed)), c_stringReplaceAll, c_stringCase);
    DialogControlSetPropertyAsText(gv_rm19Lbl[k], c_triggerControlPropertyText, PlayerGroupAll(), StringExternal("rm19/Fac" + IntToString(k)) + StringToText(" - ") + t);
}

void gf_rm19Add (int k, string kind, string face) {
    int n;
    int img;
    int b;
    gv_rm19N[k] += 1;
    n = gv_rm19N[k];
    gv_rm19Kind[k][n] = kind;
    DialogControlCreate(gv_rm19Dlg[k], c_triggerControlTypeButton);
    b = DialogControlLastCreated();
    gv_rm19Btn[k][n] = b;
    DialogControlSetSize(b, PlayerGroupAll(), 56, 56);
    DialogControlSetPosition(b, PlayerGroupAll(), c_anchorTopLeft, 10 + (n - 1) * 58, 34);
    DialogControlSetPropertyAsText(b, c_triggerControlPropertyTooltip, PlayerGroupAll(), StringExternal("Unit/Name/" + kind) + StringToText("<n/>") + TextReplaceWord(StringExternal("rm19/Food"), StringToText("%s"), IntToText(gf_rm19Food(kind)), c_stringReplaceAll, c_stringCase));
    DialogControlCreate(gv_rm19Dlg[k], c_triggerControlTypeImage);
    img = DialogControlLastCreated();
    DialogControlSetSize(img, PlayerGroupAll(), 46, 46);
    DialogControlSetPosition(img, PlayerGroupAll(), c_anchorTopLeft, 15 + (n - 1) * 58, 39);
    DialogControlSetPropertyAsString(img, c_triggerControlPropertyImage, PlayerGroupAll(), CatalogFieldValueGet(c_gameCatalogButton, face, "Icon", 0));
    DialogControlSetPropertyAsInt(img, c_triggerControlPropertyImageType, PlayerGroupAll(), c_triggerImageTypeNormal);
}

void gf_rm19Summon (int k, int j) {
    int a = 12 + k;
    string kind = gv_rm19Kind[k][j];
    unitgroup g;
    fixed left;
    if (gv_inCinematic || gv_gameOver || kind == "") { return; }
    if (gv_rm19Pylon[k] == null || !UnitIsAlive(gv_rm19Pylon[k])) { return; }
    if (gv_rm19Left[k] <= 0) {
        left = gv_rm19Ready[k] - GameGetMissionTime();
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, TextReplaceWord(StringExternal("rm19/PylonWait"), StringToText("%s"), IntToText(CeilingI(left)), c_stringReplaceAll, c_stringCase));
        return;
    }
    if (PlayerGetPropertyInt(a, c_playerPropSuppliesUsed) + gf_rm19Food(kind) > gv_rm19FoodCap) {
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, StringExternal("rm19/PylonFull"));
        return;
    }
    gv_rm19Slot += 1;
    g = UnitCreate(1, kind, 0, a, PointWithOffsetPolar(UnitGetPosition(gv_rm19Pylon[k]), 3.0, IntToFixed(gv_rm19Slot * 47)), 270.0);
    if (UnitGroupCount(g, c_unitCountAll) == 0) {
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, StringExternal("rm19/BadSpot"));
        return;
    }
    gv_rm19Left[k] -= 1;
    if (gv_rm19Left[k] <= 0) { gv_rm19Ready[k] = GameGetMissionTime() + gv_rm19Cooldown; }
    gf_rm19Label(k);
}

bool gt_rmSupBtn_Func (bool testConds, bool runActions) {
    int k;
    int j;
    int c;
    if (!runActions) { return true; }
    c = EventDialogControl();
    for (k = 1; k <= 2; k += 1) { if (c == gv_rmSupBtn[k]) { gf_rmSupAim(k); return true; } }
    for (k = 1; k <= 3; k += 1) {
        for (j = 1; j <= gv_rm19N[k]; j += 1) { if (c == gv_rm19Btn[k][j]) { gf_rm19Summon(k, j); return true; } }
    }
    return true;
}

void gf_rm19Refresh () {
    int k;
    bool shown = false;
    unitgroup sel = UnitGroupSelected(1);
    for (k = 1; k <= 3; k += 1) {
        if (!shown && gv_rm19Pylon[k] != null && UnitGroupHasUnit(sel, gv_rm19Pylon[k])) {
            shown = true;
            gf_rm19Label(k);
            DialogSetVisible(gv_rm19Dlg[k], PlayerGroupSingle(1), true);
        }
        else { DialogSetVisible(gv_rm19Dlg[k], PlayerGroupSingle(1), false); }
    }
}

bool gt_rm19Select_Func (bool testConds, bool runActions) {
    if (!runActions) { return true; }
    gf_rm19Refresh();
    return true;
}

bool gt_rmSupTimer_Func (bool testConds, bool runActions) {
    int k;
    fixed left;
    if (!runActions || gv_rmSupDlg == c_invalidDialogId) { return true; }
    for (k = 1; k <= 2; k += 1) {
        left = gv_rmSupReady[k] - GameGetMissionTime();
        if (gv_rmSupFirst - GameGetMissionTime() > left) { left = gv_rmSupFirst - GameGetMissionTime(); }
        if (left > 0.0) { DialogControlSetPropertyAsText(gv_rmSupLbl[k], c_triggerControlPropertyText, PlayerGroupAll(), TextReplaceWord(StringExternal("rm19/Left"), StringToText("%s"), IntToText(CeilingI(left)), c_stringReplaceAll, c_stringCase)); }
        else { DialogControlSetPropertyAsText(gv_rmSupLbl[k], c_triggerControlPropertyText, PlayerGroupAll(), StringExternal("rm19/Name" + IntToString(k))); }
    }
    for (k = 1; k <= 3; k += 1) {
        if (gv_rm19Left[k] <= 0 && GameGetMissionTime() >= gv_rm19Ready[k]) { gv_rm19Left[k] = gv_rm19Wave; }
        gf_rm19Label(k);
        // free army: interceptors / scarabs are paid from the ally's own bank (kept full)
        PlayerModifyPropertyInt(12 + k, c_playerPropMinerals, c_playerPropOperSetTo, 50000);
        PlayerModifyPropertyInt(12 + k, c_playerPropVespene, c_playerPropOperSetTo, 50000);
    }
    return true;
}

bool gf_rmSupEnemy (int p) {
    return (p >= 4 && p <= 7);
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
    int n;
    unitgroup army;
    unitgroup halls;
    unit t;
    unit h;
    point c;
    point home;
    string[4] line;
    if (!runActions || gv_inCinematic || gv_gameOver) { return true; }
    // allies follow Zeratul's Protoss upgrade levels (rule: ally upgrades follow the player's)
    line[1] = "ProtossGroundWeapons"; line[2] = "ProtossGroundArmors"; line[3] = "ProtossShields";
    for (n = 1; n <= 3; n += 1) {
        for (i = 1; i <= 3; i += 1) {
            if (TechTreeUpgradeCount(1, line[i] + "Level" + IntToString(n), c_techCountCompleteOnly) > 0) {
                for (a = 13; a <= 15; a += 1) { gf_rmUnitUpgAdd(a, line[i] + "Level" + IntToString(n)); }
            }
        }
        if (TechTreeUpgradeCount(1, "ProtossGroundWeaponsLevel" + IntToString(n), c_techCountCompleteOnly) > 0) { gf_rmUnitUpgAdd(11, "TerranInfantryWeaponsLevel" + IntToString(n)); }
        if (TechTreeUpgradeCount(1, "ProtossGroundArmorsLevel" + IntToString(n), c_techCountCompleteOnly) > 0) { gf_rmUnitUpgAdd(11, "TerranInfantryArmorsLevel" + IntToString(n)); }
    }
    halls = UnitGroup("Nexus", 1, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32))), 0);
    for (a = 11; a <= 15; a += 1) {
        army = UnitGroup(null, a, RegionEntireMap(), UnitFilter(0, 0, (1 << c_targetFilterStructure) | (1 << c_targetFilterMissile), (1 << (c_targetFilterDead - 32))), 0);
        if (UnitGroupCount(army, c_unitCountAll) == 0) { continue; }
        c = UnitGroupCenterOfGroup(army);
        // 1) enemies around this army, 2) the Archive, 3) Zeratul's nexuses (nearest to this army)
        t = gf_rmSupClosest(c, 12.0, false);
        if (t == null) { t = gf_rmSupClosest(Point(65.0, 61.0), 25.0, false); }
        for (i = UnitGroupCount(halls, c_unitCountAll); i > 0 && t == null; i -= 1) {
            h = UnitGroupClosestToPoint(halls, c);
            t = gf_rmSupClosest(UnitGetPosition(h), 18.0, false);
            UnitGroupRemove(halls, h);
        }
        halls = UnitGroup("Nexus", 1, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterDead - 32))), 0);
        if (t != null) {
            UnitGroupIssueOrder(army, OrderTargetingPoint(AbilityCommand("attack", 0), UnitGetPosition(t)), c_orderQueueReplace);
            continue;
        }
        // no threat: idle stragglers more than 10 away walk back to the gather point (survival mission: no base attacks)
        if (a == 11) { home = Point(62.0, 51.0); }
        else if (a == 12) { home = Point(68.0, 51.0); }
        else if (gv_rm19Pylon[a - 12] != null) { home = PointWithOffsetPolar(UnitGetPosition(gv_rm19Pylon[a - 12]), 4.0, 270.0); }
        else { home = Point(65.0, 54.0); }
        if (!PointPathingPassable(home)) { home = Point(65.0, 54.0); }
        for (n = UnitGroupCount(army, c_unitCountAll); n > 0; n -= 1) {
            if (UnitOrderCount(UnitGroupUnit(army, n)) == 0 && DistanceBetweenPoints(UnitGetPosition(UnitGroupUnit(army, n)), home) > 10.0) {
                UnitIssueOrder(UnitGroupUnit(army, n), OrderTargetingPoint(AbilityCommand("attack", 0), home), c_orderQueueReplace);
            }
        }
    }
    return true;
}

void gf_rmSupAlliances () {
    int a;
    int b;
    for (a = 11; a <= 15; a += 1) {
        for (b = 1; b <= 15; b += 1) {
            if (b == a) { continue; }
            if (gf_rmSupEnemy(b)) { libNtve_gf_SetAlliance(a, b, libNtve_ge_AllianceSetting_Enemy); }
            else if (b == 3 || b == 9) { libNtve_gf_SetAlliance(a, b, libNtve_ge_AllianceSetting_Neutral); }
            else { libNtve_gf_SetAlliance(a, b, libNtve_ge_AllianceSetting_AllyWithSharedVision); }
        }
        PlayerSetDifficulty(a, 5);
    }
}

void gf_rm19Pylons () {
    int k;
    unitgroup g;
    point p;
    for (k = 1; k <= 3; k += 1) {
        if (k == 1) { p = Point(PYLON1); }
        else if (k == 2) { p = Point(PYLON2); }
        else { p = Point(PYLON3); }
        DialogCreate(740, 100, c_anchorTop, 0, 104, false);
        gv_rm19Dlg[k] = DialogLastCreated();
        DialogControlCreate(gv_rm19Dlg[k], c_triggerControlTypeLabel);
        gv_rm19Lbl[k] = DialogControlLastCreated();
        DialogControlSetSize(gv_rm19Lbl[k], PlayerGroupAll(), 700, 26);
        DialogControlSetPosition(gv_rm19Lbl[k], PlayerGroupAll(), c_anchorTopLeft, 16, 6);
        DialogSetVisible(gv_rm19Dlg[k], PlayerGroupAll(), false);
        gv_rm19Left[k] = gv_rm19Wave;
        g = UnitCreate(1, "Pylon", 0, 12 + k, p, 270.0);
        if (UnitGroupCount(g, c_unitCountAll) == 0) { g = UnitCreate(1, "Pylon", c_unitCreateIgnorePlacement, 12 + k, p, 270.0); }
        gv_rm19Pylon[k] = UnitGroupUnit(g, 1);
        if (gv_rm19Pylon[k] == null) { continue; }
        UnitSetState(gv_rm19Pylon[k], c_unitStateInvulnerable, true);
        if (k == 2) { UnitBehaviorAdd(gv_rm19Pylon[k], "RM19_SkinP", gv_rm19Pylon[k], 1); }
        if (k == 3) { UnitBehaviorAdd(gv_rm19Pylon[k], "RM19_SkinT", gv_rm19Pylon[k], 1); }
    }
FACTIONS}

void gf_rmSupUI () {
    trigger t;
    if (gv_rmSupDlg != c_invalidDialogId) { return; }
    DialogCreate(200, 96, c_anchorTop, 0, 4, false);
    gv_rmSupDlg = DialogLastCreated();
    DialogSetImageVisible(gv_rmSupDlg, false);
    gf_rmSupButton(1, 24, CatalogFieldValueGet(c_gameCatalogButton, "Marine", "Icon", 0), "Button/Tooltip/RM19_Sup1");
    gf_rmSupButton(2, 112, CatalogFieldValueGet(c_gameCatalogButton, "DehakaZergling", "Icon", 0), "Button/Tooltip/RM19_Sup2");
    DialogSetVisible(gv_rmSupDlg, PlayerGroupSingle(1), true);
    gf_rm19Pylons();
    t = TriggerCreate("gt_rmSupBtn_Func");
    TriggerAddEventDialogControl(t, 1, c_invalidDialogControlId, c_triggerControlEventTypeClick);
    t = TriggerCreate("gt_rmSupKey_Func");
    TriggerAddEventKeyPressed(t, 1, c_keyQ, true, c_keyModifierStateExclude, c_keyModifierStateRequire, c_keyModifierStateExclude);
    TriggerAddEventKeyPressed(t, 1, c_keyW, true, c_keyModifierStateExclude, c_keyModifierStateRequire, c_keyModifierStateExclude);
    t = TriggerCreate("gt_rmSupMouse_Func");
    TriggerAddEventMouseClicked(t, 1, c_mouseButtonLeft, true);
    t = TriggerCreate("gt_rmSupCancel_Func");
    TriggerAddEventMouseClicked(t, 1, c_mouseButtonRight, true);
    t = TriggerCreate("gt_rmSupTimer_Func");
    TriggerAddEventTimePeriodic(t, 0.5, c_timeGame);
    t = TriggerCreate("gt_rmSupAI_Func");
    TriggerAddEventTimePeriodic(t, 3.0, c_timeGame);
    t = TriggerCreate("gt_rm19Select_Func");
    TriggerAddEventUnitSelected(t, null, 1, true);
    TriggerAddEventUnitSelected(t, null, 1, false);
    t = TriggerCreate("gt_rm19Hint_Func");
    TriggerAddEventTimeElapsed(t, 20.0, c_timeGame);
}

bool gt_rm19Hint_Func (bool testConds, bool runActions) {
    if (!runActions) { return true; }
    UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaSubtitle, StringExternal("rm19/Hint"));
    return true;
}

'''.replace('Point(PYLON1)', 'Point(%.1f, %.1f)' % PYLONS[1]).replace('Point(PYLON2)', 'Point(%.1f, %.1f)' % PYLONS[2]) \
   .replace('Point(PYLON3)', 'Point(%.1f, %.1f)' % PYLONS[3]).replace('FACTIONS}', faction_code() + '}')

ENEMY_CODE = '''void gf_rm18Enemy () {
    int p;
    int v;
    v = libNtve_gf_DifficultyValueInt(5, 10, 15, 25);
    for (p=4;p<=7;p+=1) {
        gf_rmAIUp(p);
        PlayerModifyPropertyInt(p,c_playerPropDamageDealtPercent,c_playerPropOperSetTo,100+v);
        PlayerModifyPropertyInt(p,c_playerPropDamageTakenPercent,c_playerPropOperSetTo,10000/(100+v));
    }
}
// 0.19.1: scripted waves (this mission spawns its attacks directly): original x1.5 (Zerg rule) x difficulty multiplier
// (= the 7-1 AI-slot multiplier one step up) x mission-time ramp, at most 150 per line (trial values).
const fixed gv_rm19ZergMult = 1.5;
const int gv_rm19WaveMax = 150;
int gf_rm19Wave (int a, int b, int c, int d) {
    int n = CeilingI(IntToFixed(libNtve_gf_DifficultyValueInt(a, b, c, d)) * gv_rm19ZergMult);
    n = gf_rmWaveN(n, libNtve_gf_DifficultyValueFixed(gv_rmWaveMult3, gv_rmWaveMult4, gv_rmWaveMult5, gv_rmEliteWaveMult));
    if (n > gv_rm19WaveMax) { n = gv_rm19WaveMax; }
    return n;
}
'''

HELP = {'Zealot': 'ZealotShakuras', 'Stalker': 'ZeratulStalker', 'Immortal': 'ZeratulImmortal', 'Colossus': 'ColossusPurifier',
        'Observer': 'ZeratulObserver', 'DarkTemplar': 'ZeratulDarkTemplar', 'HighTemplar': 'DarkArchon', 'WarpPrism': 'ZeratulWarpPrism',
        'Sentry': 'ZeratulSentry'}
SPAWN_LARVA = '''    <CBehaviorSpawn id="SpawnLarva">
        <InfoArray index="0" Unit="Larva" MaxCount="3" Delay="0.2"/>
    </CBehaviorSpawn>
'''
BEHAVIORS = '''    <CBehaviorBuff id="RM19_SkinP">
        <InfoFlags index="Hidden" value="1" />
    </CBehaviorBuff>
    <CBehaviorBuff id="RM19_SkinT">
        <InfoFlags index="Hidden" value="1" />
    </CBehaviorBuff>
'''
MODELS = '''    <CModel id="RM19_PylonPurifier" parent="Building" Race="Protoss">
        <Model value="Assets\\Buildings\\Protoss\\Pylon_Purifier_COOP\\Pylon_Purifier_COOP.m3" />
        <Radius value="1.000000" />
        <SelectionRadius value="1.176200" />
        <ShadowRadius value="1.176200" />
        <ScaleMax value="0.850000,0.850000,0.850000" />
        <ScaleMin value="0.850000,0.850000,0.850000" />
    </CModel>
    <CModel id="RM19_PylonTaldarim" parent="Building" Race="Protoss">
        <Model value="Assets\\Buildings\\Protoss\\Pylon_Taldarim_Collection\\Pylon_Taldarim_Collection.m3" />
        <Radius value="1.000000" />
        <SelectionRadius value="1.176200" />
        <ShadowRadius value="1.176200" />
        <ScaleMax value="0.850000,0.850000,0.850000" />
        <ScaleMin value="0.850000,0.850000,0.850000" />
    </CModel>
'''


def sub1(t, a, b, n=1):
    assert t.count(a) == n, (a[:80], t.count(a)); return t.replace(a, b)


def mod_blocks(mod):
    a = mod.index('// 0.17.1 (user 2026-11-29): enemy rules')
    b = mod.index('void gf_rm17Init () {', a); b = mod.index('\n}\n', b) + 3
    r = mod.index('unitgroup gv_rm17RegenDone;')
    r2 = mod.index('\nvoid InitTriggers () {', r)
    return mod[a:b], mod[r:r2]


def adapt(main):
    a = main.index('void gf_rm18Enemy () {'); b = main.index('\n}\n', a) + 3
    main = main[:a] + ENEMY_CODE + main[b:]
    a = main.index('// 0.18.1: three AI ally players'); b = main.index('// 0.18.1: units handed over by the mission', a)
    main = main[:a] + ALLY_CODE + main[b:]
    # do not swap during cinematics or the mission's free (supply-less) Aiur reinforcements
    main = sub1(main, '''bool gf_rm18Aged (unit u) {
    fixed seen = UnitGetCustomValue(u, 7);
''', '''bool gf_rm18Aged (unit u) {
    fixed seen = UnitGetCustomValue(u, 7);
    if (gv_inCinematic || gv_gameOver || !UnitTestState(u, c_unitStateUsingSupply)) { return false; }
''')
    init_old = main[main.index('void gf_rm17Init () {'):]
    main = main.replace(init_old, '''void gf_rm17Init () {
    AchievementsDisable(1);
    gf_rmSupAlliances();
    gf_rm17Units();
    gf_rmSupUI();
    TriggerAddEventTimePeriodic(TriggerCreate("gt_rm17Regen_Func"), 0.5, c_timeGame);
}
''')
    assert 'gf_rmLeg' not in main and 'ZealotAiur", 3' not in main
    return main


def waves(t):
    n = 0
    def rep(m):
        nonlocal n; n += 1
        return f'CreateUnitsWithDefaultFacing(gf_rm19Wave({m.group(1)}), {m.group(2)}, lv_thisAIPlayer,'
    t = re.sub(r'CreateUnitsWithDefaultFacing\(libNtve_gf_DifficultyValueInt\((\s*\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*\d+\s*)\), ("[A-Za-z]+", [^,]+), lv_thisAIPlayer,', rep, t)
    return t, n


def script(raw, mod):
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    main, regen = mod_blocks(mod.replace('\r\n', '\n'))
    main = adapt(main)
    g = t.index('void InitGlobals () {'); g = t.index('\n}\n', g) + 3
    t = t[:g] + '\n' + main + '\n' + t[g:]
    t = sub1(t, '\nvoid InitTriggers () {', '\n' + regen.rstrip('\n') + '\n\nvoid InitTriggers () {')
    t = sub1(t, '    CampaignInitAI();\n', '    gf_rm18Enemy();\n    CampaignInitAI();\n')
    t, n = waves(t)
    assert n == 195, n
    # fixed-count Infestor batches and the Swarm Wave loop counts get the same scaling (Codex)
    t = sub1(t, 'CreateUnitsWithDefaultFacing(2, "Infestor", 0, lv_thisAIPlayer,', 'CreateUnitsWithDefaultFacing(gf_rm19Wave(2, 2, 2, 2), "Infestor", 0, lv_thisAIPlayer,', 2)
    parts = re.split(r'(?=\n// Trigger: )', t)
    loops = 0
    for i, part in enumerate(parts):
        if part.startswith('\n// Trigger: Swarm Wave'):
            parts[i], k = re.subn(r'(auto\w+_n) = libNtve_gf_DifficultyValueInt\(', r'\1 = gf_rm19Wave(', part)
            loops += k
    t = ''.join(parts)
    assert loops >= 9, loops
    print('swarm wave loops', loops)
    for o, nn in HELP.items():
        t = sub1(t, f'libCamp_gf_AddUnitTypeToUnitHelpPanel("{o}", false, gv_p01_PLAYER);', f'libCamp_gf_AddUnitTypeToUnitHelpPanel("{nn}", false, gv_p01_PLAYER);')
    # kills by the new allies count toward the mission's kill quota (original: players 1 and 2 only)
    t = sub1(t, '(UnitGetOwner(libNtve_gf_KillingUnit()) == gv_p02_ALLIED_PROTOSS)))) {',
             '(UnitGetOwner(libNtve_gf_KillingUnit()) == gv_p02_ALLIED_PROTOSS) || ((UnitGetOwner(libNtve_gf_KillingUnit()) >= 11) && (UnitGetOwner(libNtve_gf_KillingUnit()) <= 15))))) {')
    t = sub1(t, '    InitTriggers();\n}', '    InitTriggers();\n    gf_rm17Init();\n}')
    return t.replace('\n', '\r\n').encode('utf-8')


def objects(data):
    root = E.fromstring(data)
    rich = gas = 0
    for el in root:
        if el.tag != 'ObjectUnit': continue
        ut = el.get('UnitType')
        x, y = (float(v) for v in el.get('Position').split(',')[:2])
        if min(math.hypot(x - a, y - b) for a, b in NEXUSES) > 12: continue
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
    print('rich minerals', rich, 'gas', gas)
    assert rich >= 8 and gas >= 2, (rich, gas)
    return E.tostring(root, encoding='utf-8', xml_declaration=True)


def mapinfo(d):
    shift = d.index(b'\x01\x01\x00\x00\x00', 0x90) - 0xa2
    co = 0x87 + shift
    count = int.from_bytes(d[co:co + 4], 'little')
    pos = 0xa2 + shift
    seen = []
    for _ in range(1, count):
        seen.append(d[pos]); pos = d.index(0, pos + 26) + 1
    assert seen == [1, 2, 4, 5, 6, 7, 8, 10], seen
    recs = b''.join(bytes([n, 2]) + b'\0' * 3 + (-1).to_bytes(4, 'little', signed=True) + race + b'\0' * 14 for n, race in ALLIES)
    out = bytearray(d[:pos] + recs + d[pos:])
    out[co:co + 4] = (count + len(ALLIES)).to_bytes(4, 'little')
    return bytes(out)


def header(d):
    saved = V514.NAMES; V514.NAMES = NAMES
    try: d = V514.set_header(d)
    finally: V514.NAMES = saved
    i = d.index(b'bnet:'); n = struct.unpack('<I', d[i - 4:i])[0]; assert n == 3
    end = d.index((LAST + '\x00').encode()) + len(LAST) + 1
    return d[:i - 4] + struct.pack('<I', n + len(VOID)) + d[i:end] + b''.join(a.encode() + b'\x00' for a in VOID) + d[end:]


def docinfo(d):
    t = d.decode('utf-8-sig'); a = '<Value>' + LAST + '</Value>'
    assert t.count(a) == 1
    return t.replace(a, a + ''.join('\n        <Value>' + x + '</Value>' for x in VOID)).encode('utf-8')


def strings(orig, mod, orig_src_keys, donor, ported):
    text = orig.decode('utf-8-sig').replace('\r\n', '\n').rstrip('\n')
    have = {l.split('=', 1)[0] for l in text.split('\n') if '=' in l}
    add = {}
    for line in mod.decode('utf-8-sig').replace('\r\n', '\n').split('\n'):
        if '=' not in line: continue
        k, v = line.split('=', 1)
        if k in have or k in orig_src_keys or k.startswith('MapInfo/') or k.startswith('rm18/') or 'RM18_Sup' in k: continue
        add[k] = v
    # strings of the ported Primal Zerg records (names, weapons, buttons)
    for line in donor.decode('utf-8-sig').replace('\r\n', '\n').split('\n'):
        if '=' not in line: continue
        k, v = line.split('=', 1)
        if k.rsplit('/', 1)[-1] in ported and k not in have and k not in add: add[k] = v
    out = (text + '\n' + '\n'.join(f'{k}={v}' for k, v in add.items()) + '\n').replace('\n', '\r\n').encode('utf-8')
    return set_strings(out, {k: f'{ko} /// {en}' for k, (ko, en) in {**NAMES, **STRINGS}.items()})


def insert_end(data, block):
    t = data.decode('utf-8-sig'); i = t.rindex('</Catalog>')
    nl = '\r\n' if '\r\n' in t else '\n'
    return (t[:i] + block.replace('\n', nl) + t[i:]).encode('utf-8')


def actordata(data):
    t = data.decode('utf-8-sig')
    for nl in ('\n', '\r\n'):
        a = f'<CActorUnit id="Pylon">{nl}        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap Pylon_Ihanrii" />{nl}'
        if a in t:
            t = sub1(t, a, a + f'        <On Terms="Behavior.RM19_SkinP.On" Send="ModelSwap RM19_PylonPurifier" />{nl}'
                     f'        <On Terms="Behavior.RM19_SkinT.On" Send="ModelSwap RM19_PylonTaldarim" />{nl}')
            return t.encode('utf-8')
    raise AssertionError('Pylon actor')


def primal(prev, files):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for n in prev.namelist():
            if n.startswith(DONOR + GD) or n.startswith(DST + GD): pass
            if n.startswith(DONOR + GD): prev.extract(n, root)
        src = root / DONOR / GD
        dst = root / 'dst'; dst.mkdir()
        for rel, data in files.items():
            if rel.startswith(GD) and rel.endswith('.xml'): (dst / rel[len(GD):]).write_bytes(data)
        out = subprocess.run([sys.executable, str(HERE / 'catalog_closure.py'), str(src), PRIMAL_ROOTS, ','.join(CLOSURE_BASE), *PRIMAL_OPTS],
                             check=True, capture_output=True, text=True).stdout
        items, ids = {}, set()
        for line in out.splitlines():
            i, fs = line.split(' ', 1); ids.add(i)
            for fn in fs.split(','): items.setdefault(fn, []).append(i)
        print('primal records +', V1.add_records(dst, src, items))
        # co-op leftovers not ported: roach merge (merge branch skipped) and the 0.5-supply helper buff
        u = dst / 'unitdata.xml'; ut = u.read_text('utf-8')
        for line in ('        <AbilArray Link="PrimalRoachMergeable" />\n', '        <AbilArray Link="PrimalRoachMerge" />\n',
                     '            <LayoutButtons Face="DehakaRoachMerge" Type="AbilCmd" AbilCmd="PrimalRoachMerge,SelectedUnits" Row="2" Column="2" />\n'):
            ut = sub1(ut, line, '')
        ut = sub1(ut, '        <BehaviorArray Link="SupplyLT1" />\n', '', 2)
        u.write_text(ut, 'utf-8')
        for p in dst.glob('*.xml'): files[GD + p.name] = p.read_bytes()
    return ids


def build(source, folder, output):
    if output.exists(): raise ValueError('Output must be new')
    orig = {str(p.relative_to(folder)).replace('\\', '/'): p.read_bytes() for p in folder.rglob('*') if p.is_file()}
    assert 't3texturemasks' in orig, len(orig)
    with zipfile.ZipFile(source) as prev:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt').splitlines()
        assert not any(n.startswith(DST) for n in prev.namelist())
        files = dict(orig)
        mod = {n[len(SRC):]: prev.read(n) for n in prev.namelist() if n.startswith(SRC)}
        osrc = HERE.parent / 'maps/original_wol/tzeratul03'
        for rel, data in mod.items():
            low = rel.lower()
            if low.startswith('assets/') or low.endswith('gamehotkeys.txt'): files[rel] = data
            elif rel.startswith(GD) and rel not in ENV: files[rel] = data
        b = files[GD + 'behaviordata.xml']
        assert b'id="SpawnLarva"' not in b
        files[GD + 'behaviordata.xml'] = insert_end(b, SPAWN_LARVA + BEHAVIORS)
        files[GD + 'modeldata.xml'] = insert_end(files[GD + 'modeldata.xml'], MODELS)
        files[GD + 'actordata.xml'] = actordata(files[GD + 'actordata.xml'])
        ported = primal(prev, files)
        osk = {l.split('=', 1)[0] for l in (osrc / KO).read_text(encoding='utf-8-sig').splitlines() if '=' in l}
        files[KO] = strings(orig[KO], mod[KO], osk, prev.read(DONOR + KO), ported)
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
                    zi = zipfile.ZipInfo(DST + name, date_time=(2026, 12, 1, 0, 0, 0))
                    zi.external_attr = 0o644 << 16; zi.compress_type = zipfile.ZIP_DEFLATED
                    out.writestr(zi, files[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(output) as out:
                assert out.testzip() is None and len(out.namelist()) == len(set(out.namelist()))
        except BaseException:
            output.unlink(missing_ok=True); raise
    print(output, len(files), 'TZeratul04 files')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path); p.add_argument('folder', type=Path); p.add_argument('output', type=Path)
    a = p.parse_args(); build(a.source, a.folder, a.output)
