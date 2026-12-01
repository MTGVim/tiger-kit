<a id="adaptive-execution-shape"></a>
# 작업에 맞는 실행 형태

저장소 조사를 통해 구체적인 구현 구조를 확립한 뒤에만 선택합니다. 사용자에게는 분류 보고서가 아니라 실질적인 영향을 설명합니다.
실제 작업의 독립성·의존성과 검증 경계로 실행 형태를 결정합니다.

여러 PR로 전달할 계획이 있을 때만 승인 전에 [병합 안전성](../../tk-setup-skills/references/pr/references/multi-pr-delivery.md)을 읽습니다.
완전한 Unit 단위로 PR 그룹에 배정하고, 중간 병합 상태를 검증하며, 발행 시에도 그룹 구성을 유지합니다.

- 지속 맥락 `none`: 같은 세션의 작업이 작고 명확하며 대화와 저장소 상태만으로 충분합니다.
- 지속 맥락 `seed`: 새 세션으로의 인계, 맥락 압축 후 복구, 역량이 더 낮은 실행자, SDD 또는 복잡한 검증에 독립적으로 이해할 수 있는 계약이 도움이 됩니다.
- 실행 `direct`: 구현/테스트/검토를 하나의 일관된 판단 범위로 다룰 수 있습니다. 함께 검토할 수 있는 작고 같은 형태의 변경도 포함하며 Seed 유무와 관계없습니다.
- 실행 `sdd`: 여러 실질적인 Unit에 독립적인 구현/테스트/검토 판단 반복이 필요합니다. Ready Seed가 필수입니다.
- 실행 `handoff`: Ready Seed를 준비하고 다른 세션/실행자를 위해 중단합니다.

작고 명확하며 메인이 필요한 맥락을 이미 가진 작업은 direct를 유지합니다. 메인의 구현 자체를 금지하지 않습니다.
긴 탐색·큰 출력을 격리할 이점이 브리프 작성·디스패치·결과 대조 비용보다 클 때만 단일 worker 위임을 검토합니다.
하나의 일관된 작업을 위임한다는 이유만으로 다중 Unit·Seed·SDD나 추가 리뷰 단계를 만들지 않습니다.
이 경우 실행 형태는 direct로 유지하고 [로컬 실행](local-execution.md#direct-execution-and-completion)의 단일 worker 경계를 적용합니다.

첫 작업의 순서는 근거가 부족하고 틀렸을 때 재작업 비용이 큰 연결을 작은 실행으로 확인할 수
있는지에 따라 정합니다. 해당할 때 [불확실한 연결 검증](../../tk-setup-skills/references/engineering/references/testing.md#uncertain-contract-check)을
읽고 기존 작업의 테스트 주기에 포함하되, 선행 의존성과 안전한 순서를 보존합니다. 충분한 기존
근거가 있거나 명확한 작은 수정이면 추가 준비나 별도 prototype 없이 기존 direct 경로를 유지합니다.

복잡성은 보호 수준을 높이는 방향으로만 작용할 수 있습니다. 순서는 대화 내 direct → Seed direct → SDD/재준비입니다. 편의를 위해 조용히 낮추지 않습니다.
Direct/no-Seed는 해당 직접 실행 지침만 읽습니다. SDD를 선택한 뒤에만 [비공개 SDD](../../tk-setup-skills/references/engineering/references/sdd.md)를 읽습니다.

지속 맥락이 `seed`이거나, 실행이 `sdd`이거나, 결과가 `handoff`이면 승인 전에 [Ready Seed 계약](seed.md)을 읽습니다.
승인 전에는 기존 Seed를 보존합니다. direct/no-Seed에서는 형식적인 절차를 만들기 위해 Seed 계약을 읽지 않습니다.

