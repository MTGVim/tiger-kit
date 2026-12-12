# ADR 0035 · 목표 중심 자율 실행과 검증

## 배경

구현 방법을 바로 바꿀 수 있어도 목표와 완료 기준을 함께 바꾸면 사용자는 무엇을 승인했는지 알 수 없습니다. 반대로 방법이 바뀔 때마다 승인을 받으면 에이전트가 처리할 수 있는 판단도 사용자에게 돌아갑니다. 2026년 12월 13일 기준 `fefa4845`에는 승인 연속성, 독립 리뷰, 기준별 확인과 연구 결과 보존이 있었습니다. 전략을 다시 검토할 시점과 위임받은 담당자가 바꿀 수 있는 방법의 범위를 명확히 할 여지가 있었습니다.

Addy Osmani는 목표의 크기를 다시 생각하고, 결과를 확인하고 수용 여부를 결정하는 데 드는 비용을 살피자고 제안했습니다. X에서 원문을 직접 열람할 수 없어 2026년 12월 2일자 영문 전재본을 대조했습니다. [원 게시물](https://x.com/addyosmani/status/2128026328871952420) · [영문 전재본](https://threadnavigator.com/thread/2128026328871952420/) · [두 번째 전재본](https://www.techtwitter.com/articles/your-ambition-is-your-agent-s-bottleneck-2128026328871952420)

## 결정

1. 프로젝트 방향, 장기 목표나 대규모 개편에서 업무 구조를 바꾸는 대안을 비교합니다. 비용과 일정의 배수는 무엇이 바뀌어야 하는지 찾는 가정으로만 사용합니다.
2. 사용자와 합의한 목표·권한·인수 기준 안에서 담당자가 구현 방법과 가역적인 순서를 바꿉니다. 범위나 제품 결정에 영향이 생기면 해당 작업을 멈추고 결정을 확인합니다. 결과마다 관찰과 검증 방법을 연결하고, 구현·검증·사용자 수용·발행은 각각의 근거로 보고합니다. 승인 제안의 섹션 순서는 작업 근거 참조에서 관리합니다. 필수 독립 리뷰, 사용자에게 보이는 항목을 승인받는 기준과 후보에 결부한 검증을 유지합니다.
3. 회고는 중복 개입과 재작업을 기존 출력에서 근거와 연결합니다. 다시 시험할 가치가 있는 실패는 기존 회고나 연구 기록에서 찾을 수 있게 합니다. 연구는 실행 결과와 정식 채택을 구분하고, 판단에 영향을 주는 지속 비용과 재검토 조건을 밝힙니다.

## 출처별 적용

- **keep** · [Superpowers의 SDD·완료 검증](https://github.com/obra/superpowers/tree/522986dabe61efd8bee711a6ffe30df679cf6195/skills)에서 명세와 품질의 독립 평가, 최신 후보 근거를 유지합니다. [pm-skills의 outcome-roadmap](https://github.com/phuryn/pm-skills/blob/9af7bfd0bc47fdad43c2eaa7a43cd13918e7aaef/pm-execution/skills/outcome-roadmap/SKILL.md)의 결과 중심 마일스톤은 기존 전략 참조를 통해 유지합니다.
- **adapt** · Superpowers의 `writing-skills`에서 지침 변경 전후의 행동 비교를 가져와 변경에 해당하는 사례만 사용합니다. Osmani의 실패 재시험은 기존 회고·연구 기록에서 다룹니다. 회고는 세션의 실제 근거를 사용하고, 연구는 비교에 쓴 출처와 확인 범위를 남깁니다. [Pocock의 retro](https://github.com/mattpocock/skills/blob/8497ce434abe59d36dc159ef47d46b4f84912c4f/skills/engineering/retro/SKILL.md) · [the-researcher의 research-verification](https://github.com/rohankgeorge/the-researcher/blob/1184d246c290a4ff772ea669ac6b9f9914d3f7da/plugins/researcher/skills/research-verification/SKILL.md)
- **omit** · 전용 `IMPOSSIBLE.md`, 매 작업마다 하위 에이전트를 생성하는 절차, 자동 재시험, 일괄 기한과 배수 목표는 제외합니다. [ADR 0004](0004-shared-reference-skills.md)의 참조 소유권, [ADR 0007](0007-retire-tk-goal-use-ralphex-plan.md)의 실행기 폐기, [ADR 0019](0019-progressive-product-design-and-seed-path.md)의 승인과 인계 구분, [ADR 0021](0021-model-invocable-cross-skill-capabilities.md)의 독립 스킬 기준, [ADR 0026](0026-retire-tk-lab.md)의 비교 실험 통합을 유지합니다.

## 절충과 재검토

재량이 커지면 잘못된 범위 해석을 늦게 발견할 수 있습니다. 인수 가능한 범위는 검증 근거가 뒷받침해야 합니다. 회고의 입력을 줄이면 재시험이 어려워질 수 있으므로 접근 가능한 근거와 확인하지 못한 조건을 함께 남깁니다. 검증 누락으로 인한 재작업이나 반려 증가, 반복되는 권한 이탈, 모델과 도구가 바뀌어 기존 제약이 필요 없어졌다는 비교 근거가 있으면 결정을 재검토합니다. 사용자 개입 시간 대비 검증된 유효 결과가 늘었는지는 조건이 비교 가능한 작업에서 확인합니다.
