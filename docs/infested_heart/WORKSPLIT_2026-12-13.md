# 감염된 심장 재시작 — Claude·Codex 역할 분담 (2026-12-13)

사용자 지시 (2026-12-13): "컨셉 그대로 0.1.1부터 시작", "불결한 존재에 파멸충 능력과 감염충 능력", "역병과 진균 번식이 테란이 맞으면 감염, 저그나 플토는 공생충 토해내는 걸로", "애벌레도 만들 수 있게 (드론과 대군주 때문)", "코덱스랑 같이 만들어".

이전 시도(`origin/codex/infested-heart-0.1.21`, 0.3.7까지)는 사용자 판단으로 실패. 그 브랜치는 **참고만** 하고 이어서 쌓지 않는다. 새 판은 이 브랜치(`claude/lucid-franklin-ed0eko`)의 `releases/InfestedHeart_HotS_CCM.zip`, 버전 0.1.1부터.

## 진행 원칙 (이번에 바꾼 것)

- **한 판에 기능 하나.** 사용자가 게임에서 확인하고 "됐다"고 해야 다음 기능을 얹는다.
- 첫 판(0.1.1)은 **StarCoop 의존성을 넣지 않는다** (이전 0.1.44에서 메뉴바가 사라진 원인). 군심 층(core·liberty.sc2mod·swarm.sc2mod·swarm 캠페인·swarmstory)에 있는 데이터·모델만 쓴다.
- 두 AI는 같은 브랜치에 올린다. 올리기 전 `git fetch`, 남이 먼저 올렸으면 그 위에 다음 번호로.

## 판 순서

| 판 | 내용 | 담당 |
|---|---|---|
| 0.1.1 | 실험실 쥐 원본 + 영웅 불결한 존재 (감염충·파멸충 능력, 역병·진균 번식 사망 시 감염/공생충) | Claude |
| 0.1.2 | 기생 폭탄(공허 데이터 이식) + 포자 공격(지상·공중) | Claude |
| 0.1.3 | 테란 건물 감염(바이로파지 채널 → 같은 자리에 아군 감염 건물), 영웅 에너지 재생 2배, 감염된 테란 이동 속도 | Claude |
| 0.1.4 | 감염된 건물의 생산: 감염된 사령부 → 감염된 SCV·애벌레(드론·대군주) = 목표 1, 스투코프식 감염 유닛 | Claude 구현, Codex 사전 조사 |
| 0.1.3~ | 방어 병력 물량 약간 추가 등 | 사용자 확인 뒤 |

## Codex 몫 (지금 바로 할 수 있는 것)

1. **배포 전 검사 도구 보강** `tools/infested_heart/check_release.py` — Claude가 0.1.1용 기본판(버전·번역·업적·선언 순서·IH_ 참조 ID·액터 부모)을 올렸다. 이전 브랜치의 같은 파일을 참고해 아래 항목을 더한다. ZIP 이름 `InfestedHeart_HotS_CCM.zip`, 맵 `zlab01.SC2Map`. 항목: 0.x 버전, `한국어 /// English`·11개 언어, 모델 경로, 정의되지 않은 부모, 대상 없는 Create/ModelSwap, 사령관 레벨 ID, 효과·행동이 부르는 ID가 맵 또는 군심 층에 정의돼 있는지, 영웅 액터 부모가 실제 유닛 액터가 아닌지, `AchievementsDisable(1)`.
2. **0.1.1 검토** — Claude가 올린 `tools/infested_heart/build_v011.py`와 ZIP을 읽고 데이터 연결 오류를 찾아 `docs/infested_heart/review_v011.md`에 적는다. 고칠 것은 Claude에게 넘기거나 0.1.1 다음 번호로 직접 고친다.
3. **0.1.4 사전 조사** — `docs/infested_heart/research_v014.md`:
   - StarCoop 의존성 없이 스투코프 감염된 사령부(`SICommandCenter`, 모델 `CommandCenter_Stukov_COOP`)·감염된 SCV(`SISCV`, `SCV_Stukov_Coop`) 외형을 띄울 수 있는가 (모델 파일을 맵에 넣을 수 있는가). 안 되면 의존성 + 메뉴바 수정(이전 0.1.45 `test_menu_A/B` 중 사용자 시험 결과)을 쓸지.
   - 감염된 사령부가 애벌레를 만들게 하는 방법 (부화장의 애벌레 생성 행동 ID, 애벌레 → 드론·대군주).
   - 원본 실험실 쥐 튜토리얼(시작 일벌레 → 부화장)과 감염된 사령부를 어디에 둘지. 이전 판은 (43.5, 76.5)에 두었는데 원본 부화장 자리와 같다 — 겹치지 않는 자리 후보.

## Claude 몫

0.1.1·0.1.2 구현·빌드·검사, 0.1.3 구현. 데이터 이식은 `tools/port_units.py --hots-base` (공허 → 군심 맵, 카탈로그별 중복 판정), 미러 연결은 `tools/infested_heart/link_mirror.py`. 검사: `check_release.py <zip> <미러> <원본 zlab01 폴더>` (원본 폴더를 주면 이식 레코드 참조도 검사). 상세는 각 build 도구 docstring.
