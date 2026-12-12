# 자유의 날개 바이로파지와 건물 감염

## 헤이븐의 몰락에서의 실제 연결

자유의 날개 **헤이븐의 몰락**(`thanson03b.sc2map`)에서 바이로파지는 건설이 끝나면 정착지를 감염시킨다. `gt_VirophageConstructionEnds`는 완성된 유닛이 `Virophage`인지 확인하고, 지역 내 식민지 건물의 소유권을 넘긴 뒤 시전자를 해당 바이로파지로 지정해 `UnitBehaviorAdd`로 `ColonyInfestation`을 건다. `gt_VirophageProjectileVomiting`은 별도로 10 데이터초마다 건물을 골라 `attack` 명령을 내린다. 따라서 착탄은 원작에서 감염 완료 신호를 보내지 않는다. [건설 완료 트리거](https://github.com/SC2Mapster/SC2GameData/blob/b7587cca570f6a7ce27efa3336a6495d54a71720/campaigns/liberty.sc2campaign/base.sc2maps/maps/campaign/thanson03b.sc2map/MapScript.galaxy#L1416-L1504) · [포자 발사 트리거](https://github.com/SC2Mapster/SC2GameData/blob/b7587cca570f6a7ce27efa3336a6495d54a71720/campaigns/liberty.sc2campaign/base.sc2maps/maps/campaign/thanson03b.sc2map/MapScript.galaxy#L2086-L2129)

## 카탈로그 출처

아래 XML은 SC2Mapster/SC2GameData의 고정 스냅샷 `6dd323aae4209a01f110719a00b4e8f7a88389bc` 기준이다. 각 파일은 해당 층의 `base.sc2data/GameData` 아래에 있다. [고정 스냅샷](https://github.com/SC2Mapster/SC2GameData/tree/6dd323aae4209a01f110719a00b4e8f7a88389bc)

| 층과 파일 | 원본 레코드와 역할 |
|---|---|
| `liberty.sc2campaign`의 `UnitData.xml`, `WeaponData.xml`, `TurretData.xml` | `Virophage`는 `VirophageTurret`에 무기 `VileStream`을 달고 있다. 무기 효과는 `VileStream`이다. |
| `liberty.sc2campaign`의 `EffectData.xml`, `UnitData.xml` | 무기 효과 `VileStream`은 0.2 데이터초마다 20회 `VileStreamLM`을 실행한다. 투사체 유닛 `VileStreamWeapon`과 착탄 `VileStreamImpact`로 이어진다. 착탄의 영역 효과에는 적용할 효과가 지정되어 있지 않다. |
| `liberty.sc2campaign`의 `AbilData.xml`, `EffectData.xml`, `ValidatorData.xml` | 능력 `ColonyInfestation`은 사거리 6이며 공용 능력 XML의 실행 효과 슬롯은 비어 있다. 동일 ID의 지속 효과는 `ColonyInfestationLM → ColonyInfestationWeapon → ColonyInfestationDummy`를 0.2 데이터초마다 150회 실행한다. 정상 만료 때 `ColonyInfestationAB`가 행동을 건다. 원래 대상 검증은 `InfestableHut`·`InfestableBiodome`이고, 주기 검증은 대상과 시전자의 생존을 확인한다. |
| `liberty.sc2campaign`의 `BehaviorData.xml`, `ActorData.xml` | 행동 `ColonyInfestation`에는 시전자 지정과 음성·색상·건물 감염물 액터를 연결하는 이벤트가 있다. 행동 자체에 시간 제한, 공생충 생성 또는 건물 교체 효과는 없다. 액터 `ColonyInfestationTinter`는 감염 색상을 적용하고 행동 종료 시 복구한다. |
| `liberty.sc2campaign`의 `ActorData.xml`, `ModelData.xml`, `SoundData.xml` | `Plaguebringer`는 `Virophage`의 유닛 액터다. `VileStream`, `VileStreamMissile`, `VileStreamLaunch`, `VileStreamImpact`가 포자 연출을 구성하며 `Desecrator_VileStreamLaunch`·`Desecrator_VileStreamLoop`가 음향을 제공한다. 발사·투사체·착탄 모델은 설치된 `InfestorInfestationMissile*` 에셋을 참조한다. |
| `libertystory.sc2campaign`의 `UnitData.xml` | `Overlord`·`Overseer`에 `ColonyInfestation`을 연결한다. |
| `liberty.sc2mod`의 `ActorData.xml`, `ValidatorData.xml` | 사령부 등 공용 테란 액터의 `Behavior.ColonyInfestation.On` 장식 이벤트와 `CasterNotDead`·`NotDead` 검증기를 제공한다. |

## 0.1.23 적용

불결한 존재의 `IH_InfestStructure`에 자날의 `ColonyInfestation` 능력과 지속 효과를 연결했다. 채널의 150회·0.2 데이터초를 유지하고, 각 주기에 헤이븐의 몰락 바이로파지의 `VileStreamLM → VileStreamWeapon → VileStreamImpact`와 발사·착탄·음향 액터를 사용한다. 공개 사본에서 원래 `VileStream` 이동기 정의를 확보하지 못해 Core의 `MissileDefault`를 사용했다. 발사 소켓도 바이로파지 포탑에서 불결한 존재의 기본 소켓으로 바꿨다.

건설 완료를 기다리던 헤이븐 트리거의 역할은 채널 정상 만료가 맡는다. `IH_ApplyInfestation`이 자날 행동 복제본 `IH_Infesting`을 적용하면서 `IH_InfestationComplete`를 보내고, 기존 `IH_Convert`가 건물을 같은 자리의 스투코프 감염 건물로 교체한다. 이 대상은 기존 대응표에 있는 지상 테란 건물이며 중립 사령부를 포함한다. 교체에 실패해도 다시 감염할 수 있도록 완료 행동은 1 데이터초만 지속한다. 기존 감염 포자와 SCV 생산 목표는 별도의 코드로 실행된다.
