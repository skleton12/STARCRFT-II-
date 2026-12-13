# 실험실 쥐 산란못의 저글링 연구 조사

2026-12-13 기준으로 원본 `zlab01`과 감염된 심장 0.1.53의 카탈로그·스크립트·의존성을 비교했다. 모드 맵에는 산란못 유닛이나 `SpawningPoolResearch`를 재정의한 레코드가 없다. 산란못 연구 버튼은 의존성이 제공한다. 원본은 `SwarmStory.SC2Campaign`을 불러오며 모드는 여기에 StarCoop과 공허 캠페인·스토리 의존성을 둔다. [카탈로그 원본 미러](https://github.com/SC2Mapster/SC2GameData)

| 명령 | 업그레이드 | 출처와 표시 조건 | 원본 실험실 쥐 |
|---|---|---|---|
| `Research1` | 아드레날린 분비선 `zerglingattackspeed` | Liberty 기본 산란못, `LearnAdrenalGlands`. StarCoop이 `Restricted`를 `Available`로 바꾸며 비용 150/150, 데이터 시간 60을 지정한다. | 기본 명령 정의는 상속되지만 캠페인 전장 연구로 제공되지 않는다. 군심 캠페인의 공격 속도 돌연변이는 아드레날린 과부하다. |
| `Research2` | 대사 촉진 `zerglingmovementspeed` | Liberty 기본 산란못, `LearnMetabolicBoost`. StarCoop이 `Restricted`를 `Available`로 바꾸며 데이터 시간 60을 지정한다. | 산란못에서 연구하지 않는다. 대사 촉진 돌연변이는 이후 진화 구덩이에서 선택한다. |
| `Research3` | 강화 갑피 `HotSZerglingHealth` | StarCoop의 연구·명령 카드 추가. 군심 돌연변이 효과를 재사용한다. `LearnHardenedCarapace`가 표시와 사용을 제어한다. | 진화 구덩이 돌연변이이며 첫 임무에서 미해금이다. |
| `Research4` | 저글링 방어력 감소 `ZerglingArmorShred` | StarCoop의 연구·명령 카드 추가. `LearnZerglingArmorShred`의 사용 조건에 군락이 있고, 대기열에 있거나 완료하면 숨긴다. | 협동전 연구로 원본 산란못에 없다. |

StarCoop은 `Research5`·`Research6`도 추가한다. 두 항목은 담즙 발사기 사거리·재사용 대기시간 연구다. 강화 갑피와 방어력 감소에는 잠금 안내용 수동 버튼도 별도로 정의되어 있다. 표시 후보와 실제 구매 가능 여부는 명령별 요구조건과 플레이어 상태에 따라 달라진다. [StarCoop 능력](https://github.com/SC2Mapster/SC2GameData/blob/master/mods/starcoop/starcoop.sc2mod/base.sc2data/GameData/AbilData.xml) · [StarCoop 산란못 카드](https://github.com/SC2Mapster/SC2GameData/blob/master/mods/starcoop/starcoop.sc2mod/base.sc2data/GameData/UnitData.xml)

군심의 세 돌연변이(강화 갑피·아드레날린 과부하·대사 촉진)는 이후 진화 구덩이에서 하나를 고른다. 랩터·군단충은 이후 저글링 진화 임무에서 고르는 변종이다. 군심 `SpawningPool`의 `ZerglingRaptorPassive`·`ZerglingSwarmlingPassive`는 선택된 변종을 보여 주는 수동 아이콘이다. 각각 `HotSHaveRaptorSpawningPool`·`HotSHaveSwarmlingSpawningPool`로 선택 상태를 검사한다. 공허 캠페인의 산란못 덮어쓰기는 여왕·가시 촉수·포자 촉수 수동 아이콘을 재배치·추가하며 저글링 연구 명령은 추가하지 않는다. [군심 저글링 해금 순서](https://liquipedia.net/starcraft2/Zergling_%28Heart_of_the_Swarm_Campaign%29) · [군심 산란못 데이터](https://github.com/SC2Mapster/SC2GameData/blob/master/campaigns/swarm.sc2campaign/base.sc2data/GameData/UnitData.xml) · [공허 산란못 데이터](https://github.com/SC2Mapster/SC2GameData/blob/master/campaigns/void.sc2campaign/base.sc2data/GameData/UnitData.xml)

원본 `mapscript.galaxy`와 0.1.53에는 모두 `PurchaseStorymodeTech`와 `SetTechRestrictionsCallback`이 있다. 군심 라이브러리의 `ZS_ApplyArmyTech`는 캠페인 분류 해금과 구매 상태를 읽어 선택된 효과와 연결 명령을 적용한다. 맵 튜토리얼은 `ZergBuild`와 `LarvaTrain` 등을 직접 제어하지만 `SpawningPoolResearch`를 직접 허용하거나 숨기지 않는다. 원본 첫 임무에선 기본 저글링을 해금하며 진화·돌연변이는 아직 선택되지 않는다. 모드에서 보고된 연구 노출을 설명하는 직접적인 데이터 차이는 StarCoop의 기본 명령 활성화와 추가 연구 카드다. 게임 내 칸 겹침, 잠금 버튼의 실제 노출 및 구매는 실행 검증하지 않았다. [군심 캠페인 기술 적용 스크립트](https://github.com/SC2Mapster/SC2GameData/blob/b7587cca570f6a7ce27efa3336a6495d54a71720/campaigns/swarmstory.sc2campaign/base.sc2data/TriggerLibs/SwarmCampaignLib.galaxy#L10272-L10362)
