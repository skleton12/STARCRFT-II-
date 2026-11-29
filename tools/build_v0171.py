#!/usr/bin/env python3
"""0.16.7 -> 0.17.1: 제라툴 2번 '그림자의 경계'(TZeratul02) 기본판 (사용자 2026-11-29 "다음미션 제라툴 2번째",
군단 소환 "협동전과 똑같이", 적 "자쿨의 계승자… 공방은 규칙 그대로").

원본: maps/original_wol/tzeratul02 (사용자 드라이브 추출본 36개). 지형·오브젝트·트리거 그대로.
원작 플레이어: 1 제라툴(기지 운영), 2 추적자(원작 연출), 3·4·6 적 프로토스, 5 버려진 건물, 7 중립, 8 감옥, 10 혼종. 동맹 플레이어 없음.
- 군단 소환(협동전 제라툴 상단 능력 ZeratulTopBarWarpTrain 기준): 화면 위 버튼 3개 → 다음 지도 왼쪽 클릭 지점(보이고 지나갈 수
  있는 곳)에 차원 소환. 텔브루스의 군단 = 카라스 + 광전사 4, 조라야의 군단 = 모한다르 + 공허 포격기 4, 세르다스의 군단 = 암흑 집정관
  영웅. 각각 광물 800·재사용 대기 120초(협동전 원본 값), Ctrl+Q/W/E, 오른쪽 클릭 취소. 협동전은 유물로 하나만 고르지만 이 모드는
  유물이 없어 셋 다 쓴다. 군단 능력(돌진·환류·혼돈의 소용돌이·분광 사거리 등 협동전 '전설의 군단 능력'·연구)은 처음부터 열림,
  사령관 레벨 잠금 버튼 제거, PreventDestroy 끔(협동전 부활 장치 없음).
- 7-1 프로토스 규칙(적 3·4·6, 혼종 10 제외): 피해 % 100, 무기 업그레이드 +50%(RM_EH), 지상 무기·장갑 최소 1단계, 적 AI 한 단계 위
  (원본 AICampaignStart 앞), 공세 수 원본 x1.25(올림) + AI 칸별·시간 배수(다른 미션과 같은 gf_rmWave4), 어려움 이상 유닛 연구.
- 업적 끔. 다른 11개 언어는 kokr 영어 부분.
데이터: 협동전 제라툴(드라이브 futurecommanders.xml → tools/split_catalog.py → source/starcoop/commanders/zeratul.sc2mod)을
tools/port_units.py --liberty-base --with-zeratul로. 게임 미실행.
Usage: python3 tools/build_v0171.py <0.16.7 zip> <tzeratul02 folder> <new output zip>
"""
import argparse, copy, math, re, shutil, subprocess, sys, tempfile, zipfile
import xml.etree.ElementTree as E
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v035 as V35
import build_v0101 as B

OLD, NEW = b'version=0.16.7', b'version=0.17.1'
M = 'TZeratul02.SC2Map'
LEGION = ['ZeratulSummonKarass', 'Mohandar', 'ZeratulHeroDarkArchon', 'ZeratulSummonZealot', 'ZeratulSummonVoidRay']
# 플레이어 유닛 (사용자 2026-11-29 "유닛은 제라툴 협동전 유닛으로", 힘든 것은 네라짐 유닛): 원본 -> 새 유닛, 비용·인구는 원본 자날 값(시험값)
SWAP = [('Zealot', 'ZealotShakuras', None), ('Stalker', 'ZeratulStalker', (125, 50, 2)), ('Sentry', 'ZeratulSentry', (50, 100, 2)),
        ('DarkTemplar', 'ZeratulDarkTemplar', (125, 125, 2)), ('HighTemplar', 'ZeratulDarkArchon', (100, 300, 4)),
        ('Immortal', 'ZeratulImmortal', (250, 100, 4)), ('Observer', 'ZeratulObserver', (25, 75, 1)), ('WarpPrism', 'ZeratulWarpPrism', (200, 0, 2)),
        ('WarpPrismPhasing', 'ZeratulWarpPrismPhasing', (200, 0, 2))]
TRAIN = [('GatewayTrain', 1, 'ZealotShakuras'), ('GatewayTrain', 2, 'ZeratulStalker'), ('GatewayTrain', 4, 'ZeratulDarkArchon'),
         ('GatewayTrain', 5, 'ZeratulDarkTemplar'), ('GatewayTrain', 6, 'ZeratulSentry'),
         ('WarpGateTrain', 1, 'ZealotShakuras'), ('WarpGateTrain', 2, 'ZeratulStalker'), ('WarpGateTrain', 4, 'ZeratulDarkArchon'),
         ('WarpGateTrain', 5, 'ZeratulDarkTemplar'), ('WarpGateTrain', 6, 'ZeratulSentry'),
         ('RoboticsFacilityTrain', 1, 'ZeratulWarpPrism'), ('RoboticsFacilityTrain', 2, 'ZeratulObserver'), ('RoboticsFacilityTrain', 4, 'ZeratulImmortal'),
         ]
# 건물 외형 (사용자 "건물도 협동전 외형"): 플레이어 1 소유만, 숨김 표식 RM17_Skin + 액터 ModelSwap (3-1 동맹 외형과 같은 방식)
SKIN = [('Nexus', 'Nexus_Zeratul_COOP'), ('Gateway', 'Gateway_Zeratul_COOP'), ('CyberneticsCore', 'CyberneticsCore_Zeratul_COOP'),
        ('RoboticsFacility', 'RoboticsFacility_Zeratul_COOP'), ('RoboticsBay', 'RoboticsSupportBay_Zeratul_COOP'),
        ('DarkShrine', 'DarkShrine_Zeratul_COOP'), ('PhotonCannon', 'PhotonCannon_Zeratul_COOP'), ('Assimilator', 'Assimilator_Zeratul_COOP'), ('VoidRay', 'VoidRay_Zeratul_COOP')]
SEEDS = LEGION + [n for _, n, _ in SWAP if n not in LEGION]
WAVE_MULT = 1.25
STR = {
 'Unit/Name/ZealotShakuras': '백인대장 /// Centurion',
 'Unit/Name/ZeratulStalker': '젤나가 매복자 /// Xel’Naga Ambusher',
 'Unit/Name/ZeratulSentry': '젤나가 방패수호기 /// Xel’Naga Shieldguard',
 'Unit/Name/ZeratulDarkTemplar': '공허 기사 /// Void Templar',
 'Unit/Name/ZeratulDarkArchon': '암흑 집정관 /// Dark Archon',
 'Unit/Name/ZeratulImmortal': '젤나가 집행자 /// Xel’Naga Enforcer',
 'Unit/Name/ZeratulObserver': '젤나가 감시자 /// Xel’Naga Watcher',
 'Unit/Name/ZeratulWarpPrism': '젤나가 공허 전송기 /// Xel’Naga Void Array',
 'Unit/Name/ZeratulWarpPrismPhasing': '젤나가 공허 전송기 /// Xel’Naga Void Array',
 'Button/Name/ImmortalBarrierBase': '방어막 /// Barrier',
 'Button/Tooltip/ImmortalBarrierBase': '10초 동안 피해를 최대 100 흡수합니다. /// Absorbs up to 100 damage for 10 seconds.',
 'Button/Name/ZeratulImmortalBarrierPassive': '방어막 /// Barrier',
 'Button/Tooltip/ZeratulImmortalBarrierPassive': '방어막을 쓸 수 있습니다. /// Can use Barrier.',
 'Button/Name/HaveZeratulImmortalRange': '위력포 /// Force Cannon',
 'Button/Tooltip/HaveZeratulImmortalRange': '대공 공격이 적을 밀쳐내고 주변에도 피해를 줍니다. /// Anti-air attacks knock enemies back and damage nearby enemies.',
 'Button/Name/HaveZeratulImmortalImprovedBarrier': '영원 방어막 /// Eternity Barrier',
 'Button/Tooltip/HaveZeratulImmortalImprovedBarrier': '방어막 흡수량이 400으로 늘고 발동 시 생명력을 모두 회복합니다. /// Barrier absorbs 400 and fully heals on activation.',
 'Button/Name/MorphtoZeratulObserverSiege': '감시 모드 /// Surveillance Mode',
 'Button/Tooltip/MorphtoZeratulObserverSiege': '고정하고 시야가 50% 늘어납니다. /// Roots in place and increases sight by 50%.',
 'Button/Name/PermanentlyCloakedZeratulObserver': '영구 은폐 /// Permanently Cloaked',
 'Button/Tooltip/PermanentlyCloakedZeratulObserver': '항상 은폐 상태입니다. /// Always cloaked.',
 'Button/Name/ZeratulObserverSightRange': '감지기 배열 /// Sensor Array',
 'Button/Tooltip/ZeratulObserverSightRange': '시야가 50% 늘어납니다. /// Increases sight range by 50%.',
 'Button/Name/ZeratulGraviticBoostersPassive': '중력 가속기 /// Gravitic Boosters',
 'Button/Tooltip/ZeratulGraviticBoostersPassive': '이동 속도가 50% 늘어납니다. /// Increases movement speed by 50%.',
 'Button/Name/PredictiveBlinkPassive': '예측 점멸 /// Predictive Blink',
 'Button/Tooltip/PredictiveBlinkPassive': '예측 점멸을 쓸 수 있습니다. /// Can use Predictive Blink.',
 'Button/Name/ZeratulStalkerShadowBlink': '예측 점멸 /// Predictive Blink',
 'Button/Tooltip/ZeratulStalkerShadowBlink': '지정 위치로 순간이동합니다. 자동 시전 시 피해를 받으면 안전한 곳으로 피합니다. /// Teleports to the target. On autocast, escapes when damaged.',
 'Button/Name/ZeratulStalkerGhost': '공허의 복수 /// Vengeance of the Void',
 'Button/Tooltip/ZeratulStalkerGhost': '점멸 후 남은 잔상이 적을 한 번 공격합니다. /// After blinking, an afterimage attacks once.',
 'Button/Name/ZeratulStalkerBlinkCharges': '위상 축전지 /// Phase Battery',
 'Button/Tooltip/ZeratulStalkerBlinkCharges': '예측 점멸을 최대 3회 저장합니다. /// Stores up to 3 Predictive Blink charges.',
 'Button/Name/VoidSentryShieldRepair': '보호막 재충전 /// Shield Recharge',
 'Button/Tooltip/VoidSentryShieldRepair': '아군 프로토스 유닛의 보호막을 충전합니다. /// Recharges the shields of an allied Protoss unit.',
 'Button/Name/ZeratulShieldRechargePassive': '보호막 재충전 /// Shield Recharge',
 'Button/Tooltip/ZeratulShieldRechargePassive': '보호막 재충전을 쓸 수 있습니다. /// Can use Shield Recharge.',
 'Button/Name/ZeratulSentryEnergyRegen': '일월식 프로토콜 /// Eclipse Protocol',
 'Button/Tooltip/ZeratulSentryEnergyRegen': '에너지 재생 속도가 100% 늘어납니다. /// Increases energy regeneration by 100%.',
 'Button/Name/ZeratulReflectionShield': '반사 보호막 /// Reflection Shield',
 'Button/Tooltip/ZeratulReflectionShield': '범위 안의 적 투사체를 50% 확률로 되돌립니다. /// Reflects enemy projectiles in the area with a 50% chance.',
 'Button/Name/ZeratulReflectionShieldPassive': '반사 보호막 /// Reflection Shield',
 'Button/Tooltip/ZeratulReflectionShieldPassive': '반사 보호막을 쓸 수 있습니다. /// Can use Reflection Shield.',
 'Button/Name/VoidZealotShadowCharge': '그림자 돌진 /// Shadow Charge',
 'Button/Tooltip/VoidZealotShadowCharge': '적 지상 대상에게 돌진하며 잠시 은폐합니다. /// Charges an enemy ground target while briefly cloaked.',
 'Button/Name/VoidZealotShadowChargeStun': '암흑고리 /// Darkcoil',
 'Button/Tooltip/VoidZealotShadowChargeStun': '대상과 주변 적 지상 유닛을 2.5초 기절시킵니다. /// Stuns the target and nearby enemy ground units for 2.5 seconds.',
 'Button/Name/ZeratulDarkTemplarBlink': '점멸 /// Blink',
 'Button/Tooltip/ZeratulDarkTemplarBlink': '지정 위치로 순간이동합니다. /// Teleports to the target location.',
 'Button/Name/ZeratulDarkTemplarBlinkPassive': '점멸 /// Blink',
 'Button/Tooltip/ZeratulDarkTemplarBlinkPassive': '점멸을 쓸 수 있습니다. /// Can use Blink.',
 'Button/Name/ZeratulDarkTemplarShadowStrike': '공허 격노 /// Void Fury',
 'Button/Tooltip/ZeratulDarkTemplarShadowStrike': '점멸 경로의 적에게 피해 50을 줍니다. /// Deals 50 damage to enemies along the blink path.',
 'Button/Name/ZeratulWarpPrismPhasingRegenAura': '보호막 증폭기 /// Shield Boosters',
 'Button/Tooltip/ZeratulWarpPrismPhasingRegenAura': '웜홀 모드에서 주변 아군의 보호막 재생이 초당 2 늘어납니다. /// In Wormhole Mode, nearby allies regenerate 2 more shields per second.',
 'Button/Name/ZeratulWarpPrismTransferLink': '전송 연결 /// Transfer Link',
 'Button/Tooltip/ZeratulWarpPrismTransferLink': '한 전송기에 탄 유닛을 다른 전송기에서 내보냅니다. /// Units loaded in one array can unload from another.',
 'Button/Name/ZeratulWarpPrismWormholeMode': '웜홀 모드 /// Wormhole Mode',
 'Button/Tooltip/ZeratulWarpPrismWormholeMode': '고정하고 연결망 탑승·하차를 켭니다. /// Roots in place and enables network loading.',
 'Button/Name/ZeratulWarpPrismFlightMode': '비행 모드 /// Flight Mode',
 'Button/Tooltip/ZeratulWarpPrismFlightMode': '다시 이동할 수 있게 됩니다. /// Returns to flight.',
 'Button/Name/ZeratulWarpPrismLoad': '탑승 /// Load',
 'Button/Tooltip/ZeratulWarpPrismLoad': '유닛을 태웁니다. /// Loads a unit.',
 'Button/Name/ZeratulWarpPrismUnload': '모두 내리기 /// Unload All',
 'Button/Tooltip/ZeratulWarpPrismUnload': '태운 유닛을 모두 내립니다. /// Unloads all units.',
 'Button/Name/ZeratulWarpPrismAutoUnloadOn': '자동 하차 켜기 /// Auto Unload On',
 'Button/Tooltip/ZeratulWarpPrismAutoUnloadOn': '도착하면 자동으로 내립니다. /// Automatically unloads.',
 'Button/Name/ZeratulWarpPrismAutoUnloadOff': '자동 하차 끄기 /// Auto Unload Off',
 'Button/Tooltip/ZeratulWarpPrismAutoUnloadOff': '자동 하차를 끕니다. /// Turns off auto unload.',
 'Button/Name/ZeratulWarpPrismSelectVoidRift': '연결망 선택 /// Select Network',
 'Button/Tooltip/ZeratulWarpPrismSelectVoidRift': '연결된 전송기를 선택합니다. /// Selects the linked arrays.',
 'Button/Tooltip/ZeratulHaveGraviticBooster': '이동 속도가 50% 늘어납니다. /// Increases movement speed by 50%.',
 'Button/Tooltip/RM17_DarkArchon': '정신 제어와 혼돈의 폭풍을 쓰는 암흑 집정관입니다. /// A dark archon that uses Mind Control and Maelstrom.',
 'Unit/Name/ZeratulSummonKarass': '카라스 /// Karass',
 'Unit/Name/Mohandar': '모한다르 /// Mohandar',
 'Unit/Name/ZeratulHeroDarkArchon': '세르다스 /// Serdath',
 'Unit/Name/ZealotAiur': '광전사 /// Zealot',
 'Unit/Name/ZeratulSummonVoidRay': '공허 포격기 /// Void Ray',
 'Button/Name/ZealotAiur': '광전사 /// Zealot',
 'Button/Tooltip/ZealotAiur': '텔브루스 군단의 광전사입니다. /// A zealot of the Legion of Talbruus.',
 'Button/Tooltip/VoidRayShakuras': '조라야 군단의 공허 포격기입니다. /// A void ray of the Legion of Zoraya.',
 'Button/Tooltip/ZeratulKarassDescription': '텔브루스 군단의 지휘관입니다. 사이오닉 폭풍과 환류를 씁니다. /// Leader of the Legion of Talbruus. Uses Psionic Storm and Feedback.',
 'Button/Tooltip/ZorayaDescription': '조라야 군단의 지휘관입니다. /// Leader of the Legion of Zoraya.',
 'Button/Tooltip/SerdathDescription': '세르다스 군단의 암흑 집정관입니다. 정신 제어와 혼돈의 폭풍을 씁니다. /// The dark archon of the Legion of Serdath. Uses Mind Control and Maelstrom.',
 'Button/Name/PsiStormTelbrus': '사이오닉 폭풍 /// Psionic Storm',
 'Button/Tooltip/PsiStormTelbrus': '대상 지역에 사이오닉 폭풍을 일으켜 적에게 피해를 줍니다. /// Creates a psionic storm that damages enemies in the area.',
 'Button/Name/VoidZealotWhirlwind': '소용돌이 /// Whirlwind',
 'Button/Tooltip/VoidZealotWhirlwind': '주위를 회전하며 근처 적 지상 유닛에게 피해를 줍니다. /// Spins, damaging nearby enemy ground units.',
 'Abil/Name/VoidZealotWhirlwind': '소용돌이 /// Whirlwind',
 'Button/Name/ZeratulDarkArchonMindControl': '정신 제어 /// Mind Control',
 'Button/Tooltip/ZeratulDarkArchonMindControl': '적 유닛 하나를 영구히 아군으로 만듭니다. /// Permanently takes control of an enemy unit.',
 'Behavior/Name/DarkArchonMindControl': '정신 제어 /// Mind Control',
 'Button/Name/ZeratulDarkArchonMaelstrom': '혼돈의 폭풍 /// Maelstrom',
 'Button/Tooltip/ZeratulDarkArchonMaelstrom': '대상 지역의 생체 유닛을 잠시 기절시킵니다. /// Briefly stuns biological units in the area.',
 'Button/Name/VoidRayPrismaticAlignmentBase': '분광 정렬 /// Prismatic Alignment',
 'Button/Tooltip/VoidRayPrismaticAlignmentBase': '잠시 중장갑 대상 피해가 늘어나고 이동 속도가 줄어듭니다. /// Temporarily increases damage against armored targets and reduces movement speed.',
 'Button/Name/ZeratulZorayaVoidPrismaticRange': '분광 사거리 /// Prismatic Range',
 'Button/Tooltip/ZeratulZorayaVoidPrismaticRange': '분광 정렬 중 사거리가 늘어납니다. /// Increases range during Prismatic Alignment.',
 'Button/Name/VoidRayVoidPrismaticRange': '분광 사거리 /// Prismatic Range',
 'Button/Tooltip/VoidRayVoidPrismaticRange': '분광 정렬 중 사거리가 늘어납니다. /// Increases range during Prismatic Alignment.',
 'Weapon/Name/PsiDischarge': '사이오닉 방출 /// Psi Discharge',
 'Weapon/Tip/PsiDischarge': '사이오닉 에너지로 적을 공격합니다. /// Attacks with psionic energy.',
 'Weapon/Name/DarkArchonHeroWeapon': '사이오닉 충격파 /// Psionic Shockwave',
 'Weapon/Name/SolariteReaper': '사이오닉 검 /// Psi Blades',
 'Weapon/Name/VoidRayChargeBeamRange': '분광 광선 /// Prismatic Beam',
 'Button/Tooltip/RM17_Leg1': '텔브루스 군단 (Ctrl+Q)<n/>광물 800, 재사용 대기 120초<n/>카라스와 광전사 4기를 지정한 지점에 차원 소환합니다. /// Legion of Talbruus (Ctrl+Q)<n/>800 minerals, 120 second cooldown<n/>Warps in Karass and 4 zealots at the target point.',
 'Button/Tooltip/RM17_Leg2': '조라야 군단 (Ctrl+W)<n/>광물 800, 재사용 대기 120초<n/>모한다르와 공허 포격기 4기를 지정한 지점에 차원 소환합니다. /// Legion of Zoraya (Ctrl+W)<n/>800 minerals, 120 second cooldown<n/>Warps in Mohandar and 4 void rays at the target point.',
 'Button/Tooltip/RM17_Leg3': '세르다스 군단 (Ctrl+E)<n/>광물 800, 재사용 대기 120초<n/>암흑 집정관 세르다스를 지정한 지점에 차원 소환합니다. /// Legion of Serdath (Ctrl+E)<n/>800 minerals, 120 second cooldown<n/>Warps in the dark archon Serdath at the target point.',
 'rm17/Name1': '텔브루스 군단 /// Talbruus',
 'rm17/Name2': '조라야 군단 /// Zoraya',
 'rm17/Name3': '세르다스 군단 /// Serdath',
 'rm17/Left': '%s초 /// %ss',
 'rm17/Wait': '군단 소환 재사용 대기 중: %s초 /// Legion call on cooldown: %s seconds',
 'rm17/NoMoney': '광물이 부족합니다 (800). /// Not enough minerals (800).',
 'rm17/Aim': '군단을 소환할 지점을 왼쪽 클릭하세요 (오른쪽 클릭 취소). /// Left-click where the legion warps in (right-click to cancel).',
 'rm17/BadSpot': '보이고 지나갈 수 있는 지점에만 소환할 수 있습니다. /// Legions can only warp in to a visible, pathable spot.',
}
HOT = {'Button/Hotkey/PsiStormTelbrus': 'T', 'Button/Hotkey/VoidZealotWhirlwind': 'W', 'Button/Hotkey/ZeratulDarkArchonMindControl': 'C',
       'Button/Hotkey/ZeratulDarkArchonMaelstrom': 'E', 'Button/Hotkey/VoidRayPrismaticAlignmentBase': 'E'}
RMEH = '''    <CUpgrade id="RM_EH_ProtossGroundWeapons">
        <Race value="Prot" />
        <MaxLevel value="3" />
        <EditorCategories value="Race:Protoss,UpgradeType:AttackBonus" />
        <EffectArray Reference="Effect,DisruptionBeamDamage,Amount" Value="0.5" />
        <EffectArray Reference="Effect,ParticleDisruptorsU,Amount" Value="0.5" />
        <EffectArray Reference="Effect,PhaseDisruptors,Amount" Value="1" />
        <EffectArray Reference="Effect,PhaseDisruptors,AttributeBonus[Armored]" Value="1.5" />
        <EffectArray Reference="Effect,PsiBlades,Amount" Value="0.5" />
        <EffectArray Reference="Effect,PsionicShockwaveDamage,Amount" Value="1.5" />
        <EffectArray Reference="Effect,PsionicShockwaveDamage,AttributeBonus[Biological]" Value="0.5" />
        <EffectArray Reference="Effect,ThermalLancesMU,Amount" Value="1" />
        <EffectArray Reference="Effect,WarpBlades,Amount" Value="2.5" />
    </CUpgrade>
'''+'''    <CUpgrade id="RM_EH_ProtossAirWeapons">
        <Race value="Prot" />
        <MaxLevel value="3" />
        <EditorCategories value="Race:Protoss,UpgradeType:AttackBonus" />
        <EffectArray Reference="Effect,InterceptorBeamDamage,Amount" Value="0.5" />
        <EffectArray Reference="Effect,IonCannonsU,Amount" Value="0.5" />
        <EffectArray Reference="Effect,MothershipBeamDamage,Amount" Value="0.5" />
        <EffectArray Reference="Effect,PrismaticBeamMUx1,Amount" Value="0.5" />
        <EffectArray Reference="Effect,PrismaticBeamMUx2,Amount" Value="0.5" />
        <EffectArray Reference="Effect,PrismaticBeamMUx2,AttributeBonus[Armored]" Value="0.5" />
        <EffectArray Reference="Effect,PrismaticBeamMUx3,Amount" Value="1" />
        <EffectArray Reference="Effect,PrismaticBeamMUx3,AttributeBonus[Armored]" Value="1" />
    </CUpgrade>
'''
FUNCS = r'''// 0.17.1 (user 2026-11-29): enemy rules (7-1 Protoss) and co-op Zeratul legion calls.
const int gv_rmAIStepUp = 1;
bool[16] gv_rmAIUpDone;
void gf_rmAIUp (int p) {
    int d;
    if (gv_rmAIUpDone[p]) { return; }
    gv_rmAIUpDone[p]=true;
    d=PlayerDifficulty(p)+gv_rmAIStepUp;
    if (d>=6) { d=7; }
    PlayerSetDifficulty(p,d);
}
const fixed gv_rmEliteWaveMult = 1.8;
const fixed gv_rmWaveMult2 = 1.25;
const fixed gv_rmWaveMult3 = 1.25;
const fixed gv_rmWaveMult4 = 1.35;
const fixed gv_rmWaveMult5 = 1.5;
const fixed gv_rmRampStart = 0.7;
const fixed gv_rmRampEnd = 1.4;
const fixed gv_rmRampMinutes = 24.0;
fixed gf_rmWaveRamp () {
    fixed m = GameGetMissionTime() / 60.0;
    if (m > gv_rmRampMinutes) { m = gv_rmRampMinutes; }
    return gv_rmRampStart + (gv_rmRampEnd - gv_rmRampStart) * m / gv_rmRampMinutes;
}
int gf_rmWaveN (int n, fixed mult) {
    if (n<=0) { return 0; }
    return CeilingI(IntToFixed(n)*mult*gf_rmWaveRamp());
}
void gf_rmWave4 (int n1, int n2, int n3, int n4, string kind) {
    int d;
    AIAttackWaveAddUnits(2,gf_rmWaveN(n1,gv_rmWaveMult2),kind);
    AIAttackWaveAddUnits(3,gf_rmWaveN(n2,gv_rmWaveMult3),kind);
    AIAttackWaveAddUnits(4,gf_rmWaveN(n3,gv_rmWaveMult4),kind);
    AIAttackWaveAddUnits(5,gf_rmWaveN(n4,gv_rmWaveMult5),kind);
    for (d=6;d<=10;d+=1) { AIAttackWaveAddUnits(d,gf_rmWaveN(n4,gv_rmEliteWaveMult),kind); }
}
bool[16] gv_rmEHOn;
void gf_rmEHSync (int p, string line) {
    int n;
    int want = 0;
    int have;
    for (n=1;n<=3;n+=1) {
        if (TechTreeUpgradeCount(p,line+"Level"+IntToString(n),c_techCountCompleteOnly)>0) { want=n; }
    }
    have=TechTreeUpgradeCount(p,"RM_EH_"+line,c_techCountCompleteOnly);
    if (want>have) { TechTreeUpgradeAddLevel(p,"RM_EH_"+line,want-have); }
}
bool gt_rmEH_Func (bool testConds, bool runActions) {
    int p;
    if (!runActions) { return true; }
    for (p=0;p<=15;p+=1) {
        if (gv_rmEHOn[p]) {
            gf_rmEHSync(p,"ProtossGroundWeapons");
            gf_rmEHSync(p,"ProtossAirWeapons");
        }
    }
    return true;
}
void gf_rmUnitUpgAdd (int p, string u) {
    if (TechTreeUpgradeCount(p, u, c_techCountCompleteOnly) < 1) { TechTreeUpgradeAddLevel(p, u, 1); }
}
void gf_rm17Enemy () {
    int p;
    trigger t;
    for (p=3;p<=6;p+=1) {
        if (p == 5) { continue; }
        gf_rmAIUp(p);
        PlayerModifyPropertyInt(p,c_playerPropDamageDealtPercent,c_playerPropOperSetTo,100);
        PlayerModifyPropertyInt(p,c_playerPropDamageTakenPercent,c_playerPropOperSetTo,100);
        gv_rmEHOn[p]=true;
        TechTreeUpgradeAddLevel(p,"ProtossGroundWeaponsLevel1",MaxI(0,1-TechTreeUpgradeCount(p,"ProtossGroundWeaponsLevel1",c_techCountCompleteOnly)));
        TechTreeUpgradeAddLevel(p,"ProtossGroundArmorsLevel1",MaxI(0,1-TechTreeUpgradeCount(p,"ProtossGroundArmorsLevel1",c_techCountCompleteOnly)));
        if (libNtve_gf_DifficultyValueInt(0, 0, 1, 1) == 1) {
            gf_rmUnitUpgAdd(p, "Charge");
            gf_rmUnitUpgAdd(p, "BlinkTech");
            gf_rmUnitUpgAdd(p, "GraviticDrive");
            gf_rmUnitUpgAdd(p, "ExtendedThermalLance");
            gf_rmUnitUpgAdd(p, "PsiStormTech");
            gf_rmUnitUpgAdd(p, "HighTemplarKhaydarinAmulet");
        }
    }
    gt_rmEH_Func(true, true);  // apply at once, not after the first 2 s tick (Codex)
    t=TriggerCreate("gt_rmEH_Func");
    TriggerAddEventTimePeriodic(t,2.0,c_timeGame);
}

// Legion calls (co-op Zeratul top bar ZeratulTopBarWarpTrain: 800 minerals, cooldown 120 each).
const int gv_rmLegCost = 800;
const fixed gv_rmLegCooldown = 120.0;
const int gv_rmLegEscort = 4;
int gv_rmLegDlg = c_invalidDialogId;
int[4] gv_rmLegBtn;
int[4] gv_rmLegLbl;
fixed[4] gv_rmLegReady;
int gv_rmLegAim;
fixed gv_rmLegAimAt;

void gf_rmLegButton (int k, int x, string icon, string tip) {
    int img;
    DialogControlCreate(gv_rmLegDlg, c_triggerControlTypeLabel);
    gv_rmLegLbl[k] = DialogControlLastCreated();
    DialogControlSetSize(gv_rmLegLbl[k], PlayerGroupAll(), 110, 24);
    DialogControlSetPosition(gv_rmLegLbl[k], PlayerGroupAll(), c_anchorTopLeft, x - 20, 0);
    DialogControlCreate(gv_rmLegDlg, c_triggerControlTypeButton);
    gv_rmLegBtn[k] = DialogControlLastCreated();
    DialogControlSetSize(gv_rmLegBtn[k], PlayerGroupAll(), 64, 64);
    DialogControlSetPosition(gv_rmLegBtn[k], PlayerGroupAll(), c_anchorTopLeft, x, 26);
    DialogControlSetPropertyAsText(gv_rmLegBtn[k], c_triggerControlPropertyTooltip, PlayerGroupAll(), StringExternal(tip));
    DialogControlCreate(gv_rmLegDlg, c_triggerControlTypeImage);
    img = DialogControlLastCreated();
    DialogControlSetSize(img, PlayerGroupAll(), 52, 52);
    DialogControlSetPosition(img, PlayerGroupAll(), c_anchorTopLeft, x + 6, 32);
    DialogControlSetPropertyAsString(img, c_triggerControlPropertyImage, PlayerGroupAll(), icon);
    DialogControlSetPropertyAsInt(img, c_triggerControlPropertyImageType, PlayerGroupAll(), c_triggerImageTypeNormal);
}

void gf_rmLegAim (int k) {
    fixed left = gv_rmLegReady[k] - GameGetMissionTime();
    if (left > 0.0) {
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, TextReplaceWord(StringExternal("rm17/Wait"), StringToText("%s"), IntToText(CeilingI(left)), c_stringReplaceAll, c_stringCase));
        return;
    }
    if (PlayerGetPropertyInt(1, c_playerPropMinerals) < gv_rmLegCost) {
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, StringExternal("rm17/NoMoney"));
        return;
    }
    gv_rmLegAim = k;
    gv_rmLegAimAt = GameGetMissionTime();
    UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaSubtitle, StringExternal("rm17/Aim"));
}

bool gt_rmLegBtn_Func (bool testConds, bool runActions) {
    int k;
    if (!runActions) { return true; }
    for (k = 1; k <= 3; k += 1) { if (EventDialogControl() == gv_rmLegBtn[k]) { gf_rmLegAim(k); } }
    return true;
}

bool gt_rmLegKey_Func (bool testConds, bool runActions) {
    if (!runActions) { return true; }
    if (EventKeyPressed() == c_keyQ) { gf_rmLegAim(1); }
    else if (EventKeyPressed() == c_keyW) { gf_rmLegAim(2); }
    else if (EventKeyPressed() == c_keyE) { gf_rmLegAim(3); }
    return true;
}

int gf_rmLegSpawn (string kind, int n, point p) {
    int i;
    int made = 0;
    point q;
    for (i = 1; i <= n; i += 1) {
        q = p;
        if (n > 1) { q = PointWithOffsetPolar(p, 1.5, IntToFixed(i) * 360.0 / IntToFixed(n)); }
        made += UnitGroupCount(UnitCreate(1, kind, 0, 1, q, 270.0), c_unitCountAll);
    }
    return made;
}

bool gt_rmLegMouse_Func (bool testConds, bool runActions) {
    int k = gv_rmLegAim;
    int made;
    point p;
    if (!runActions || k == 0 || GameGetMissionTime() < gv_rmLegAimAt + 0.2) { return true; }
    gv_rmLegAim = 0;
    p = Point(EventMouseClickedPosXWorld(), EventMouseClickedPosYWorld());
    if (!PointPathingPassable(p) || !VisIsVisibleForPlayer(1, p)) {
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, StringExternal("rm17/BadSpot"));
        return true;
    }
    if (PlayerGetPropertyInt(1, c_playerPropMinerals) < gv_rmLegCost) {
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, StringExternal("rm17/NoMoney"));
        return true;
    }
    if (k == 1) { made = gf_rmLegSpawn("ZeratulSummonKarass", 1, p); if (made > 0) { gf_rmLegSpawn("ZeratulSummonZealot", gv_rmLegEscort, p); } }
    else if (k == 2) { made = gf_rmLegSpawn("Mohandar", 1, p); if (made > 0) { gf_rmLegSpawn("ZeratulSummonVoidRay", gv_rmLegEscort, p); } }
    else { made = gf_rmLegSpawn("ZeratulHeroDarkArchon", 1, p); }
    if (made == 0) {
        UIDisplayMessage(PlayerGroupSingle(1), c_messageAreaError, StringExternal("rm17/BadSpot"));
        return true;
    }
    // pay and start the cooldown only when the legion actually arrived (Codex)
    PlayerModifyPropertyInt(1, c_playerPropMinerals, c_playerPropOperSubtract, gv_rmLegCost);
    gv_rmLegReady[k] = GameGetMissionTime() + gv_rmLegCooldown;
    return true;
}

bool gt_rmLegCancel_Func (bool testConds, bool runActions) {
    if (!runActions) { return true; }
    gv_rmLegAim = 0;
    return true;
}

bool gt_rmLegTimer_Func (bool testConds, bool runActions) {
    int k;
    fixed left;
    if (!runActions || gv_rmLegDlg == c_invalidDialogId) { return true; }
    for (k = 1; k <= 3; k += 1) {
        left = gv_rmLegReady[k] - GameGetMissionTime();
        if (left > 0.0) { DialogControlSetPropertyAsText(gv_rmLegLbl[k], c_triggerControlPropertyText, PlayerGroupAll(), TextReplaceWord(StringExternal("rm17/Left"), StringToText("%s"), IntToText(CeilingI(left)), c_stringReplaceAll, c_stringCase)); }
        else { DialogControlSetPropertyAsText(gv_rmLegLbl[k], c_triggerControlPropertyText, PlayerGroupAll(), StringExternal("rm17/Name" + IntToString(k))); }
    }
    return true;
}

void gf_rmLegUI () {
    trigger t;
    if (gv_rmLegDlg != c_invalidDialogId) { return; }
    DialogCreate(290, 96, c_anchorTop, 0, 4, false);
    gv_rmLegDlg = DialogLastCreated();
    DialogSetImageVisible(gv_rmLegDlg, false);
    gf_rmLegButton(1, 24, "Assets\\Textures\\btn-ability-zeratul-topbar-telbruslegion.dds", "Button/Tooltip/RM17_Leg1");
    gf_rmLegButton(2, 112, "Assets\\Textures\\btn-ability-zeratul-topbar-zorayalegion.dds", "Button/Tooltip/RM17_Leg2");
    gf_rmLegButton(3, 200, "Assets\\Textures\\btn-ability-zeratul-topbar-serdathlegion.dds", "Button/Tooltip/RM17_Leg3");
    DialogSetVisible(gv_rmLegDlg, PlayerGroupSingle(1), true);
    t = TriggerCreate("gt_rmLegBtn_Func");
    TriggerAddEventDialogControl(t, 1, c_invalidDialogControlId, c_triggerControlEventTypeClick);
    t = TriggerCreate("gt_rmLegKey_Func");
    TriggerAddEventKeyPressed(t, 1, c_keyQ, true, c_keyModifierStateExclude, c_keyModifierStateRequire, c_keyModifierStateExclude);
    TriggerAddEventKeyPressed(t, 1, c_keyW, true, c_keyModifierStateExclude, c_keyModifierStateRequire, c_keyModifierStateExclude);
    TriggerAddEventKeyPressed(t, 1, c_keyE, true, c_keyModifierStateExclude, c_keyModifierStateRequire, c_keyModifierStateExclude);
    t = TriggerCreate("gt_rmLegMouse_Func");
    TriggerAddEventMouseClicked(t, 1, c_mouseButtonLeft, true);
    t = TriggerCreate("gt_rmLegCancel_Func");
    TriggerAddEventMouseClicked(t, 1, c_mouseButtonRight, true);
    t = TriggerCreate("gt_rmLegTimer_Func");
    TriggerAddEventTimePeriodic(t, 0.5, c_timeGame);
}

// Player units -> co-op Zeratul / Nerazim units, buildings -> co-op Zeratul look (user 2026-11-29).
bool gt_rm17Tick_Func (bool testConds, bool runActions) {
    unitgroup g;
    unit u;
    int i;
    string ty;
    if (!runActions) { return true; }
%%ALLOW%%
    g = UnitGroup(null, 1, RegionEntireMap(), UnitFilter(0, 0, 0, (1 << (c_targetFilterUnderConstruction - 32)) | (1 << (c_targetFilterDead - 32))), 0);
    for (i = UnitGroupCount(g, c_unitCountAll); i > 0; i -= 1) {
        u = UnitGroupUnit(g, i);
        ty = UnitGetType(u);
        if ((%%SKINTEST%%) && !UnitHasBehavior2(u, "RM17_Skin")) { UnitBehaviorAdd(u, "RM17_Skin", u, 1); }
    }
    return true;
}

void gf_rm17Units () {
    trigger t;
%%TRAIN%%
    CatalogFieldValueSet(c_gameCatalogButton, "Zealot", "Name", 1, "Unit/Name/ZealotShakuras");
    CatalogFieldValueSet(c_gameCatalogButton, "HighTemplar", "Name", 1, "Unit/Name/ZeratulDarkArchon");
    CatalogFieldValueSet(c_gameCatalogButton, "HighTemplar", "Tooltip", 1, "Button/Tooltip/RM17_DarkArchon");
    TechTreeUpgradeAddLevel(1, "ZeratulArtifactTier1", 1);
    TechTreeUpgradeAddLevel(1, "ZeratulArtifactTier2", 1);
    TechTreeUpgradeAddLevel(1, "ZeratulArtifactTier3", 1);
    gf_rmUnitUpgAdd(1, "ZealotResearchShadowCharge");
    gf_rmUnitUpgAdd(1, "ZeratulImmortalRange");
    gf_rmUnitUpgAdd(1, "ZeratulSentryEnergyRegen");
    gt_rm17Tick_Func(true, true);
    t = TriggerCreate("gt_rm17Tick_Func");
    TriggerAddEventTimePeriodic(t, 1.0, c_timeGame);
}

void gf_rm17Init () {
    AchievementsDisable(1);
    TechTreeUnitAllow(1, "ZeratulSummonKarass", true);
    TechTreeUnitAllow(1, "Mohandar", true);
    TechTreeUnitAllow(1, "ZeratulHeroDarkArchon", true);
    TechTreeUnitAllow(1, "ZeratulSummonZealot", true);
    TechTreeUnitAllow(1, "ZeratulSummonVoidRay", true);
    gf_rm17Units();
    gf_rmLegUI();
}

'''


def port(m):
    subprocess.run([sys.executable, str(HERE / 'port_units.py'), '--liberty-base', '--with-zeratul', '--drop=^AbathurSymbiote', str(m)] + SEEDS, check=True, capture_output=True)


def data(gd):
    p = gd / 'unitdata.xml'; t = p.read_text('utf-8')
    t, n = re.subn(r'\s*<LayoutButtons [^>]*Requirements="ZeratulLevel\d+"[^>]*/>', '', t)
    assert n >= 15, n
    t = t.replace(' Requirements="HaveLegendaryLegionAbilities"', '')
    for u in SEEDS:
        if f'<CUnit id="{u}"' not in t: continue
        s = t.index(f'<CUnit id="{u}"'); e = t.index('</CUnit>', s)
        t = t[:s] + t[s:e].replace('<FlagArray index="PreventDestroy" value="1" />', '<FlagArray index="PreventDestroy" value="0" />') + t[e:]
    for old, new, cost in SWAP:
        if not cost: continue
        s = t.index(f'<CUnit id="{new}"'); e = t.index('</CUnit>', s); u = t[s:e]
        u = re.sub(r'<CostResource index="Minerals" value="\d+" />', f'<CostResource index="Minerals" value="{cost[0]}" />', u)
        u = re.sub(r'<CostResource index="Vespene" value="\d+" />', f'<CostResource index="Vespene" value="{cost[1]}" />', u)
        if 'index="Vespene"' not in u and cost[1]:
            u = u.replace(f'<CostResource index="Minerals" value="{cost[0]}" />', f'<CostResource index="Minerals" value="{cost[0]}" />\n        <CostResource index="Vespene" value="{cost[1]}" />', 1)
        if '<Food value=' in u: u = re.sub(r'<Food value="-?[\d.]+" />', f'<Food value="-{cost[2]}" />', u)
        else: u = u.replace(f'<CUnit id="{new}"', f'<CUnit id="{new}"', 1).replace('>', f'>\n        <Food value="-{cost[2]}" />', 1)
        t = t[:s] + u + t[e:]
    assert 'ZeratulLevel' not in t and 'HaveLegendaryLegionAbilities' not in t
    p.write_text(t, 'utf-8')
    # coop artifact tiers count coop buildings and the commander upgrade: count this map's buildings instead (tiers granted at start)
    rn = gd / 'requirementnodedata.xml'; rt = rn.read_text('utf-8')
    for b in ('CyberneticsCore', 'DarkShrine', 'RoboticsBay'):
        rt = rt.replace(f'<Count Link="Zeratul{b}" State="CompleteOnly" />', f'<Count Link="{b}" State="CompleteOnly" />')
    rn.write_text(rt, 'utf-8')
    rq = gd / 'requirementdata.xml'; rt = rq.read_text('utf-8')
    rt = re.sub(r'\s*<NodeArray index="Show" Link="CountUpgradeZeratulCommanderCompleteOnly" />', '', rt)
    rt, n = re.subn(r'\s*<CRequirement id="ZeratulLevel\d+">.*?</CRequirement>', '', rt, flags=re.S)
    assert n >= 1 and 'ZeratulLevel' not in rt, n
    rq.write_text(rt, 'utf-8')
    # building skins
    zm = {e.get('id'): e for e in E.parse(HERE.parent / 'source/starcoop/commanders/zeratul.sc2mod/base.sc2data/gamedata/modeldata.xml').getroot()}
    md = gd / 'modeldata.xml'; mt = md.read_text('utf-8'); add = ''
    for _, m in SKIN:
        if f'<CModel id="{m}"' not in mt: add += '    ' + E.tostring(zm[m], encoding='unicode').strip() + '\n'
    i = mt.rindex('</Catalog>'); md.write_text(mt[:i] + add + mt[i:], 'utf-8')
    ac = gd / 'actordata.xml'; at = ac.read_text('utf-8'); add = ''
    for b, m in SKIN:
        line = f'        <On Terms="Behavior.RM17_Skin.On" Send="ModelSwap {m}" />\n'
        k = at.find(f'<CActorUnit id="{b}">')
        if k >= 0:
            j = at.index('\n', k) + 1; at = at[:j] + line + at[j:]
        else: add += f'    <CActorUnit id="{b}">\n{line}    </CActorUnit>\n'
    i = at.rindex('</Catalog>'); ac.write_text(at[:i] + add + at[i:], 'utf-8')
    bh = gd / 'behaviordata.xml'; bt = bh.read_text('utf-8'); i = bt.rindex('</Catalog>')
    bh.write_text(bt[:i] + '    <CBehaviorBuff id="RM17_Skin">\n        <InfoFlags index="Hidden" value="1" />\n    </CBehaviorBuff>\n' + bt[i:], 'utf-8')
    ac = gd / 'actordata.xml'; at = ac.read_text('utf-8')
    at, n = re.subn(r'\s*<On [^>]*Send="Create (?:[A-Za-z]+_Land|DarkTemplar_BlinkRangedVO|ObserverObservationMode)"[^>]*/>', '', at)  # HotS/LotV-only actors not in this map
    assert n >= 5, n
    ac.write_text(at, 'utf-8')
    a = gd / 'abildata.xml'; t = a.read_text('utf-8')
    for r in ('HaveLegendaryLegionAbilities', 'HaveResearchWhirlwind', 'HaveDarkArchonMindControl'):
        t = re.sub(r'( State="Restricted")? Requirements="' + r + '"', '', t)
    a.write_text(t, 'utf-8')
    q = gd / 'upgradedata.xml'; body = q.read_text('utf-8')
    assert 'RM_EH_' not in body
    i = body.rindex('</Catalog>'); q.write_text(body[:i] + RMEH + body[i:], 'utf-8')



def script(t):
    def rep(a, b, n=1):
        nonlocal t
        assert t.count(a) == n, (a[:70], t.count(a)); t = t.replace(a, b)
    def up(mm):
        return mm.group(1) + ', '.join(str(math.ceil(int(x) * WAVE_MULT)) for x in mm.group(2).split(', ')) + mm.group(3)
    t, n = re.subn(r'(AIAttackWaveAddUnits4\()(\d+(?:, \d+){3})(, ")', up, t)
    assert n == 49, n
    t = t.replace('AIAttackWaveAddUnits4(', 'gf_rmWave4(')
    rep('    libNtve_gf_RescueUnit(gv_darkTemplar01, gv_p1_USER, true);\n    libNtve_gf_RescueUnit(gv_darkTemplar02, gv_p1_USER, true);\n',
        '    libNtve_gf_RescueUnit(gv_darkTemplar01, gv_p1_USER, true);\n    libNtve_gf_RescueUnit(gv_darkTemplar02, gv_p1_USER, true);\n'
        '    libNtve_gf_ReplaceUnit(gv_darkTemplar01, "ZeratulDarkTemplar", libNtve_ge_ReplaceUnitOptions_OldUnitsRelative);\n    gv_darkTemplar01 = libNtve_gf_LastReplacedUnit();\n'
        '    libNtve_gf_ReplaceUnit(gv_darkTemplar02, "ZeratulDarkTemplar", libNtve_ge_ReplaceUnitOptions_OldUnitsRelative);\n    gv_darkTemplar02 = libNtve_gf_LastReplacedUnit();\n')
    rep('        libNtve_gf_RescueUnit(auto921B2536_var, gv_p1_USER, true);\n',
        '        libNtve_gf_RescueUnit(auto921B2536_var, gv_p1_USER, true);\n        libNtve_gf_ReplaceUnit(auto921B2536_var, "ZeratulImmortal", libNtve_ge_ReplaceUnitOptions_OldUnitsRelative);\n')
    rep('        libNtve_gf_RescueUnit(auto3D5A3A34_var, gv_p1_USER, true);\n',
        '        libNtve_gf_RescueUnit(auto3D5A3A34_var, gv_p1_USER, true);\n        libNtve_gf_ReplaceUnit(auto3D5A3A34_var, "ZeratulDarkArchon", libNtve_ge_ReplaceUnitOptions_OldUnitsRelative);\n')
    rep('if (!((UnitGetType(EventUnit()) != "DarkTemplar"))) {', 'if (!((UnitGetType(EventUnit()) != "DarkTemplar") && (UnitGetType(EventUnit()) != "ZeratulDarkTemplar"))) {', 7)
    rep('if (!((UnitGetType(libNtve_gf_KillingUnit()) == "DarkTemplar"))) {', 'if (!((UnitGetType(libNtve_gf_KillingUnit()) == "DarkTemplar") || (UnitGetType(libNtve_gf_KillingUnit()) == "ZeratulDarkTemplar"))) {')
    rep('if (!((UnitGetType(EventUnit()) == "Stalker"))) {', 'if (!((UnitGetType(EventUnit()) == "Stalker") || (UnitGetType(EventUnit()) == "ZeratulStalker"))) {', 2)
    rep('UnitGroup("Immortal", gv_p1_USER', 'UnitGroup("ZeratulImmortal", gv_p1_USER', 2)
    rep('UnitGroup("HighTemplar", gv_p1_USER', 'UnitGroup("ZeratulDarkArchon", gv_p1_USER', 2)
    for o, n, _ in SWAP:
        a = f'libCamp_gf_AddUnitTypeToUnitHelpPanel("{o}", false, gv_p1_USER);'
        if a in t: t = t.replace(a, f'libCamp_gf_AddUnitTypeToUnitHelpPanel("{n}", false, gv_p1_USER);')
    rep('    AICampaignStart(gv_p3_PROTOSS_ENEMY);\n', '    gf_rm17Enemy();\n    AICampaignStart(gv_p3_PROTOSS_ENEMY);\n')
    a = '//--------------------------------------------------------------------------------------------------\n// Global Function Declarations'
    assert t.count(a) == 1
    i = t.index(a); t = t[:i] + FUNCS + t[i:]
    t = t.replace('%%ALLOW%%', '\n'.join(f'    TechTreeUnitAllow(1, "{n}", TechTreeUnitIsAllowed(1, "{o}"));' for o, n, _ in SWAP))
    t = t.replace('%%SKINTEST%%', ' || '.join(f'ty == "{b}"' for b, _ in SKIN))
    t = t.replace('%%TRAIN%%', '\n'.join(f'    CatalogFieldValueSet(c_gameCatalogAbil, "{a}", "InfoArray[Train{n}].Unit[0]", 1, "{u}");' for a, n, u in TRAIN))
    rep('void InitMap () {\n    InitLibs();\n    InitGlobals();\n    InitTriggers();\n}',
        'void InitMap () {\n    InitLibs();\n    InitGlobals();\n    InitTriggers();\n    gf_rm17Init();\n}')
    return t


def build(source, folder, output):
    if output.exists(): raise ValueError('Output must be new')
    with zipfile.ZipFile(source) as prev, tempfile.TemporaryDirectory() as tmp:
        assert prev.testzip() is None and OLD in prev.read('metadata.txt').splitlines()
        root = Path(tmp); prev.extractall(root)
        m = root / M; assert not m.exists()
        shutil.copytree(folder, m)
        gd = m / 'base.sc2data/gamedata'
        port(m)
        data(gd)
        sp = m / 'mapscript.galaxy'; raw = sp.read_bytes().decode('utf-8-sig'); nl = '\r\n' if '\r\n' in raw else '\n'
        assert 'AchievementsDisable' not in raw
        sp.write_bytes(script(raw.replace('\r\n', '\n')).replace('\n', nl).encode('utf-8'))
        ko = m / 'kokr.sc2data/localizeddata/gamestrings.txt'
        B.add_lines(ko, STR)
        ko.write_bytes(V35.fix_kokr(ko.read_bytes(), {}, V35.english_sources())[0])
        V35.gate('kokr', ko.read_bytes())
        for loc in V35.OTHER_LOCALES:
            q = m / f'{loc}.sc2data/localizeddata/gamestrings.txt'; q.parent.mkdir(parents=True, exist_ok=True)
            q.write_bytes(V35.other_locale(ko.read_bytes()))
        for loc in B.LOCALES:
            B.add_lines(m / f'{loc}.sc2data/localizeddata/gamehotkeys.txt', HOT)
        (root / 'metadata.txt').write_bytes((root / 'metadata.txt').read_bytes().replace(OLD, NEW))
        for f in m.rglob('*.xml'): E.parse(f)
        extra = sorted(str(p.relative_to(root)).replace('\\', '/') for p in m.rglob('*') if p.is_file())
        try:
            with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as out:
                for info in prev.infolist(): out.writestr(copy.copy(info), (root / info.filename).read_bytes())
                for f in extra:
                    zi = zipfile.ZipInfo(f, (2026, 11, 29, 0, 0, 0)); zi.external_attr = 0o644 << 16
                    out.writestr(zi, (root / f).read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(output) as out: assert out.testzip() is None
        except BaseException:
            output.unlink(missing_ok=True); raise
    print(output, len(extra), 'new files')


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('source', type=Path); a.add_argument('folder', type=Path); a.add_argument('output', type=Path)
    a = a.parse_args(); build(a.source, a.folder, a.output)
