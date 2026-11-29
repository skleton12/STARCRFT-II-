# Wings of Mengsk(WoM 1.3 Armory) 의존성 구조 — 2026-11-29 조사

출처: 사용자 드라이브 `Wings of Mengsk (Zishen) - Translated` ZIP 안의 `WoM-1.3_Armory.zip` (DocumentInfo만 읽음, 파일은 가져오지 않음).

## 구조
- 미션 맵(traynor01·tzeratul02·tstory01 등): `Liberty.SC2Mod` → `Liberty.SC2Campaign` → `LibertyStory.SC2Campaign` → **`Mods\WingsOfMengsk.SC2Mod`**. 블리자드 자날 층은 우리와 같고, 끝에 자기 모드 하나를 더 붙인다.
- `WingsOfMengsk.SC2Mod`: 자기 하위 모드 4개를 묶는다 — WoMTriggerEditExample·WoMNightmareDependency·WoMNovaDependency·WoMRoyalGuards.
- 하위 모드가 공허·노바 층을 끌어온다:
  - WoMNightmareDependency: Liberty 3층 + **Void.SC2Mod + Void.SC2Campaign + VoidStory.SC2Campaign**
  - WoMRoyalGuards(멩스크 근위대 모델·유닛): LibertyStory + **Void.SC2Campaign**
  - WoMTriggerEditExample: **Void.SC2Mod** + LibertyStory
  - WoMNovaDependency: campaigncommon.sc2mod + **NovaStoryAssets.SC2Mod**(노바 비밀 작전 에셋) + LibertyStory
- CCM ZIP 안에 맵과 함께 `.SC2Mod`를 같이 넣어 배포한다.

## 우리 모드와의 차이
- 우리 맵은 Liberty 3층만 불러온다. 그래서 공허 캠페인(VoidStory)에 정의된 소리(백인대장 ZealotNerazim_*, 선동자 Instigator_*, 집행자 Annihilator_* 등)·연결체 시간 가속 같은 공허 기능이 없다.
- WoM은 "자기 모드 → 공허 캠페인 층" 의존성으로 공허 데이터·에셋을 자날 캠페인 위에 얹었다.

## 적용 후보 (미결정)
- 우리도 CCM에 `RaynorMercs.SC2Mod`(가칭)를 하나 넣고 그 모드가 Void.SC2Mod·Void.SC2Campaign·VoidStory.SC2Campaign(필요하면 NovaStoryAssets)에 의존하게 한 뒤, 맵 의존성 끝에 붙인다.
- 위험: 공허 층이 자날 층 뒤에 오므로 같은 ID는 공허 값이 덮어쓴다(유닛 능력치·연구·캠페인 동작). 맵 하나(TZeratul02)로 먼저 시험한다.
- 게임 실행 확인은 사용자 몫. 정적 확인만 함.
