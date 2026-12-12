# 바이로파지와 스투코프 건물 감염 원본 조사

공개 SC2Mapster/SC2GameData의 `6dd323aae4209a01f110719a00b4e8f7a88389bc` 스냅샷을 조사했다. 공개 사본에서 `Stukov`의 건물 감염, 협동전 임무 유닛 `ACVirophage`, 군심 캠페인의 바이로파지 투사체는 서로 다른 연결을 가진다. [고정 스냅샷](https://github.com/SC2Mapster/SC2GameData/tree/6dd323aae4209a01f110719a00b4e8f7a88389bc)

## 협동전 스투코프 건물 감염

1. 시전 주체는 협동전 UI 유닛 `CoopCasterStukov` 계열이다. `SIStukovInfestStructure`와 `SIStukovInfestStructureUpgraded`는 모두 `SIStukovInfestStructureInitialSet`을 직접 실행한다. 기본형은 사거리 500, 초기 대기 180, 재사용 90이다. 강화형은 적도 지정할 수 있고 3회 충전을 사용한다. [능력 XML](https://github.com/SC2Mapster/SC2GameData/blob/6dd323aae4209a01f110719a00b4e8f7a88389bc/mods/starcoop/starcoop.sc2mod/base.sc2data/GameData/AbilData.xml#L12792)
2. 초기 묶음이 대상의 적대 관계에 따라 `SIStukovInfestStructureEnemyTarget` 또는 `SIStukovInfestStructureFriendlyTarget` 행동을 건다. 이 경로에는 `CEffectLaunchMissile`이 없다. 적 건물은 20.03 데이터초 동안 능력과 위협·탐지 등을 억제한다. 적 행동은 대상이 적이 아니게 되면 제거된다. 적과 우호 행동 모두 1 데이터초마다 `SIStukovInfestStructureSpawnSet`을 실행한다. `SIStukovInfestStructureBroodlingsSwitch`는 지상 `StukovInfestBroodling` 또는 비행 `SIBroodlingFlying`을 3기씩 생성한다. `BroodlingTimedLifeCreatedByAlly`는 시간 제한과 원작 우호 대상 처리를 적용한다. [효과 XML](https://github.com/SC2Mapster/SC2GameData/blob/6dd323aae4209a01f110719a00b4e8f7a88389bc/mods/starcoop/starcoop.sc2mod/base.sc2data/GameData/EffectData.xml#L18856) · [행동 XML](https://github.com/SC2Mapster/SC2GameData/blob/6dd323aae4209a01f110719a00b4e8f7a88389bc/mods/starcoop/starcoop.sc2mod/base.sc2data/GameData/BehaviorData.xml#L6231)
3. `SIStukovInfestStructureModel`은 대상 중심의 `SOpAttachCenterSoft`에 `ContaminateModel`을 붙이고 `Behavior.…Off`에서 종료 애니메이션을 요청한다. 소리 액터는 `Corruptor_CorruptionImpact`, `Stukov_CorruptionLoop`, `Corruptor_CorruptionEnd`를 쓴다. 원본 적 행동에는 만료 효과가 없고 만료 시 일시 억제와 연출이 풀린다. 건물 종류나 소유권을 영구 교체하는 효과는 없다. [액터 XML](https://github.com/SC2Mapster/SC2GameData/blob/6dd323aae4209a01f110719a00b4e8f7a88389bc/mods/starcoop/starcoop.sc2mod/base.sc2data/GameData/ActorData.xml#L30091) · [소리 XML](https://github.com/SC2Mapster/SC2GameData/blob/6dd323aae4209a01f110719a00b4e8f7a88389bc/mods/starcoop/starcoop.sc2mod/base.sc2data/GameData/SoundData.xml#L17186)

원본 연결 발췌

```xml
<Effect index="0" value="SIStukovInfestStructureInitialSet"/>
<EffectArray value="SIStukovInfestStructureEnemyTarget"/>
<Duration value="20.03"/>
<Period value="1"/>
<PeriodicEffect value="SIStukovInfestStructureSpawnSet"/>
<HostSiteOps Ops="SOpAttachCenterSoft"/>
<Model value="ContaminateModel"/>
```

## 바이로파지 유닛과 포자

- 협동전 `Virophage` 레코드는 캠페인 유닛의 점수 값을 덮는다. 별도의 협동전 `ACVirophage`는 `ACVirophageBurrowed`와 잠복 변태를 하고, `AcidicCloud`와 `ACVirophageVileStream`을 사용한다. 산성 구름은 `ACVirophageTurretFace`가 `VirophageTurret`을 조준시킨 뒤 시작한다. 반경 3에서 0.2초마다 25회 탐색하며 적에게 피해를 주고 비행 유닛의 공격 능력을 억제한다. `AcidicCloud` 모델은 `DisablingCloud.m3`를, 음향 액터는 `Spell_DisablingCloud_Impact`를 참조한다. [유닛 XML](https://github.com/SC2Mapster/SC2GameData/blob/6dd323aae4209a01f110719a00b4e8f7a88389bc/mods/starcoop/starcoop.sc2mod/base.sc2data/GameData/UnitData.xml#L26290) · [산성 구름 XML](https://github.com/SC2Mapster/SC2GameData/blob/6dd323aae4209a01f110719a00b4e8f7a88389bc/mods/starcoop/starcoop.sc2mod/base.sc2data/GameData/EffectData.xml#L21216)
- `ACVirophageVileStream` 무기의 `BlightbringerVileStreamPersistent`는 산성 웅덩이를 생성하고 0.2초 간격으로 `BlightbringerVileStreamLaunchMissile`을 발사한다. 투사체는 `BlightbringerVileStream`, 착탄은 `BlightbringerVileStreamImpactDummy`다. `ACVirophage` 액터는 `Virophage_Stand`와 `VileStreamLaunchSound`·`VileStreamLoopSound`를, 사망 시 `ACVirophageDeath`를 사용한다. [무기 XML](https://github.com/SC2Mapster/SC2GameData/blob/6dd323aae4209a01f110719a00b4e8f7a88389bc/mods/starcoop/starcoop.sc2mod/base.sc2data/GameData/WeaponData.xml#L2832) · [공허 효과 XML](https://github.com/SC2Mapster/SC2GameData/blob/6dd323aae4209a01f110719a00b4e8f7a88389bc/campaigns/void.sc2campaign/base.sc2data/GameData/EffectData.xml#L20472) · [협동전 액터 XML](https://github.com/SC2Mapster/SC2GameData/blob/6dd323aae4209a01f110719a00b4e8f7a88389bc/mods/starcoop/starcoop.sc2mod/base.sc2data/GameData/ActorData.xml#L31917)
- 군심 캠페인 투사체는 `VirophageLaunchMissile → VirophageMissile → VirophageImpactDummy`다. `VirophageMissileAttack`과 `VirophageMissileAttackMissile`이 발사와 착탄을 표시한다. `VirophageMissile` 이동기는 유도 방식, 최대 속도 2이며 모델은 `Assets\Effects\Zerg\CreepTumorMissile\CreepTumorMissile.m3`다. 착탄 XML은 빈 묶음이다. 군심 임무의 주둔지 점령과 반복 병력은 임무 단위 동작이다. 이번 확인으로 임무별 Galaxy의 정확한 호출 순서는 확정하지 못했다. [군심 투사체 XML](https://github.com/SC2Mapster/SC2GameData/blob/6dd323aae4209a01f110719a00b4e8f7a88389bc/campaigns/swarm.sc2campaign/base.sc2data/GameData/EffectData.xml#L10986) · [군심 액터 XML](https://github.com/SC2Mapster/SC2GameData/blob/6dd323aae4209a01f110719a00b4e8f7a88389bc/campaigns/swarm.sc2campaign/base.sc2data/GameData/ActorData.xml#L19559) · [군심 임무 자료](https://liquipedia.net/starcraft2/Campaign/Infested)

```xml
<CEffectLaunchMissile id="VirophageLaunchMissile">
    <EditorCategories value="Race:Zerg"/>
    <ImpactEffect value="VirophageImpactDummy"/>
    <AmmoUnit value="VirophageMissile"/>
    <ValidatorArray value="NotDead"/>
</CEffectLaunchMissile>
<CEffectSet id="VirophageImpactDummy"/>
```

## 감염 포자에 사용한 원작 진균 번식

협동전 스투코프 감염된 여왕의 `SIQueenFungalGrowth`는 `SIQueenFungalGrowthLM → SIQueenFungalGrowthInitialSet → SIQueenFungalGrowthSearch → SIQueenFungalGrowthSet`으로 이어진다. 반경 2의 적에게 피해 행동과 이동 억제 행동을 적용한다. 피해 행동은 4.01 데이터초 동안 0.2초마다 피해 4를 실행한다. 발사체 `FungalGrowthMissile`과 이동기 `FungalGrowthWeapon`, 발사·착탄 액터를 연결한다. [원작 효과 XML](https://github.com/SC2Mapster/SC2GameData/blob/6dd323aae4209a01f110719a00b4e8f7a88389bc/mods/starcoop/starcoop.sc2mod/base.sc2data/GameData/EffectData.xml#L3899) · [원작 행동 XML](https://github.com/SC2Mapster/SC2GameData/blob/6dd323aae4209a01f110719a00b4e8f7a88389bc/mods/starcoop/starcoop.sc2mod/base.sc2data/GameData/BehaviorData.xml#L1308)
