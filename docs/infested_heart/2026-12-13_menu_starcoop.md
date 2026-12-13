# 2026-12-13 감염된 심장 0.1.45 메뉴바 복구

사용자 확인에서 StarCoop이 빠진 0.1.37은 메뉴바가 보였고, 의존성이 복귀한 0.1.44는 메뉴바가 사라져도 F10으로 메뉴가 열렸다. 0.1.45는 스투코프 감염 SCV 외형을 위해 의존성을 유지한다.

## 원인

- StarCoop의 `DescIndex.SC2Layout`은 `Coop_CustomMutatorSelection.SC2Layout`을 일반 Include로 불러온다. 이 레이아웃은 공용 `GameUI/UIContainer/FullscreenUpperContainer`의 `MutatorSelectionState` 기본값을 `Active`로 잡는다. 이때 메뉴바 알파는 0이고 마우스 입력을 받는 `MouseBlocker`가 표시된다. `Inactive`는 알파를 255로 되돌리고 차단기를 숨긴다. 기존 0.1.44의 `UISetFrameVisible`은 프레임 가시성을 켜지만 이 상태를 전환하지 않으므로 F10만 작동하는 증상을 설명한다. [DescIndex](https://github.com/SC2Mapster/SC2GameData/blob/master/mods/starcoop/starcoop.sc2mod/base.sc2data/UI/Layout/DescIndex.SC2Layout#L22-L29) · [프레임과 차단기](https://github.com/SC2Mapster/SC2GameData/blob/master/mods/starcoop/starcoop.sc2mod/base.sc2data/UI/Layout/Coop_CustomMutatorSelection.SC2Layout#L4-L13) · [상태 정의](https://github.com/SC2Mapster/SC2GameData/blob/master/mods/starcoop/starcoop.sc2mod/base.sc2data/UI/Layout/Coop_CustomMutatorSelection.SC2Layout#L59-L86)
- StarCoop의 `GameUIData.xml`은 `<Catalog/>`로 비어 있다. DescIndex의 일반 Include 27개에서 메뉴바 관련 항목을 대조했다. `Coop_GameUI`의 관련 두 줄은 도움말 팁 위치를 메뉴바 앵커에 연결한다. [GameUIData](https://github.com/SC2Mapster/SC2GameData/blob/master/mods/starcoop/starcoop.sc2mod/base.sc2data/GameData/GameUIData.xml) · [Coop_GameUI](https://github.com/SC2Mapster/SC2GameData/blob/master/mods/starcoop/starcoop.sc2mod/base.sc2data/UI/Layout/Coop_GameUI.SC2Layout#L160-L165)
- 협동전 임무 초기화는 채팅바를 일반 모드로 바꾼다. `CM_ChatBarSetMode`는 상단 컨테이너를 연결하고 일반 모드에서 `DialogControlSetAnimationState`로 같은 상태를 `Inactive`로 전환한다. 0.1.44 맵의 `InitLibs`는 Ntve·Lbty·Hots·SwaC를 초기화하므로 이 협동전 임무 초기화 경로를 거치지 않는다. [협동전 초기화](https://github.com/SC2Mapster/SC2GameData/blob/master/mods/starcoop/starcoop.sc2mod/base.sc2data/LibCOMI.galaxy#L12446-L12454) · [상태 전환](https://github.com/SC2Mapster/SC2GameData/blob/master/mods/starcoop/starcoop.sc2mod/base.sc2data/LibCOMI.galaxy#L11870-L11887)

## 빌드와 시험

- `InfestedHeart_HotS_CCM.zip`과 `test_menu_A.zip`은 동일한 Galaxy 수정본이다. 기존 연출 복구 함수에서 UI를 표시한 뒤 상단 컨테이너를 연결하고 상태를 `Inactive`로 설정한다. 원래 호출 지점 여섯 곳에서 적용되며 연결 핸들을 재사용한다.
- `test_menu_B.zip`은 맵 UI 레이아웃에서 동일 상태 그룹의 기본값만 `Inactive`로 덮어쓴다. 맵과 StarCoop 간 레이아웃 병합 순서에 따라 적용 여부가 결정되므로 별도 시험본으로 둔다. [맵 레이아웃 덮어쓰기 형식](https://sc2mapster.github.io/mkdocs/setup/)
- 재현은 `python3 tools/infested_heart/build_v0145.py <0.1.44.zip> <출력.zip>`으로 한다. B에는 `--variant layout`을 붙인다. 두 시험본의 내부 버전은 0.1.45다.
- 배포 검사에서 A와 B 모두 실패 0건이다. B는 검사기의 고정 파일명 규칙에 맞춰 임시 경로에서 배포 파일명으로 검사했다. Galaxy 컴파일과 SC2 실행은 미실행이다. 새 임무에서 도입 연출 시청·건너뛰기 후 메뉴·도움말 클릭과 F10, 감염 SCV 외형을 확인하면 된다.
