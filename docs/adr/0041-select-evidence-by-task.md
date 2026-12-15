# ADR 0041 · 작업별 검증 근거와 실행 권한을 따로 판단한다

상태 · 2026-12-15 채택

## 배경

같은 버튼 오류라도 원인만 묻는 요청과 로컬 수정을 맡긴 요청은 종료점이 다릅니다. 권한에 따라 버튼이 사라진다면 화면과 접근 권한도 함께 검증해야 합니다. 작업 이름 하나로 절차를 결정하면 한쪽을 놓칠 수 있습니다.

개발 진입 지침을 네 문단으로 줄여 다섯 요청을 인계하는 예비 비교에서 여섯 실행 중 두 건은 파일을 읽지 못했다고 답했습니다. 나머지 네 답변에서 축약 조건은 지정한 탐색 위임을, 원문 조건은 독립 리뷰를 명시하지 않았습니다. 실제 구현 결과나 모델별 우열을 입증한 실험은 아닙니다. 이 관찰을 반영해 담당자 지정과 최종 리뷰 조건을 각각 보존합니다.

## 결정

- [개발](../../skills/tk-develop/SKILL.md)은 원인만 묻는 요청에서 진단으로 끝냅니다. 구현은 버그, 기능, 동작 보존과 성능에 해당하는 변경 전후 근거를 함께 적용합니다. 실행 형태는 계속 [판단 단위와 인계 필요](../../skills/tk-develop/references/execution-shape.md)에 따라 정합니다. [ADR 0040](0040-separate-decisions-from-execution.md)의 미결 사항과 승인 경계를 유지합니다.
- [시제품](../../skills/tk-brainstorm/references/prototyping.md)은 실제 비교가 결정을 바꿀 때만 복수 후보를 만듭니다. [후보 선택과 합성](../../skills/tk-delegation/references/candidate-comparison.md)은 생성 결과를 고르는 절차입니다. [독립 리뷰](../../skills/tk-review/references/review-protocol.md)는 최종 변경의 위반을 찾습니다. 심사로 필수 리뷰를 대체하지 않습니다.
- [연구](../../skills/tk-research/SKILL.md)는 행동 평가와 성능 측정 방법을 소유합니다. 실제 앱의 [검증](../../skills/tk-verify/references/verification/references/verification.md)은 사용 경로를 다시 확인하고, 정확한 일치가 요구된 영역에서만 픽셀 비교를 추가합니다.
- [회고](../../skills/tk-retro/SKILL.md)는 재발을 막는 구조와 검사를 먼저 검토합니다. [지침 감사](../../skills/tk-groom/references/grooming/instruction-economy.md)는 중복 문장이 없어도 보호 조건이 지켜지는지 확인합니다. [글쓰기](../../skills/tk-writing/references/clear-writing.md)는 공통 의미·검수 기준을 유지하고 상세 교정 예시를 조건부로 읽습니다.

## 비교한 원본과 선택 근거

2026-12-15에 [공식 pstack](https://github.com/cursor/plugins/tree/4d99b0d5c119e2fed3ae9bc64f5430d3653328a1/pstack)의 스킬, 플레이북과 호출 관계를 확인했습니다. 감사 시점과 구현 시점의 pstack 디렉터리는 같은 Git 트리입니다. 방법을 참고해 한국어로 별도 작성했고 원문·코드·자산은 배포하지 않습니다. [원본 MIT 고지](https://github.com/cursor/plugins/blob/4d99b0d5c119e2fed3ae9bc64f5430d3653328a1/pstack/LICENSE)의 저작권자는 Lauren Tan입니다.

- 유지(`keep`) · [Superpowers의 작업별 검토와 전체 리뷰](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/subagent-driven-development/SKILL.md)처럼 최종 통합 결과를 별도로 봅니다. TigerKit의 기존 리뷰 구성과 예외 조건을 유지합니다.
- 조정(`adapt`) · [poteto-mode](https://github.com/cursor/plugins/blob/4d99b0d5c119e2fed3ae9bc64f5430d3653328a1/pstack/skills/poteto-mode/SKILL.md)의 절차 선택을 여러 영향 조건에 적용합니다. sharpen과 reframe은 범위를 유지하는 요구 정제에, [arena](https://github.com/cursor/plugins/blob/4d99b0d5c119e2fed3ae9bc64f5430d3653328a1/pstack/skills/arena/SKILL.md)는 후보 비교에, interrogate와 blast-radius는 전제를 깨는 반례 조사에 사용합니다.
- 조정(`adapt`) · [플레이북](https://github.com/cursor/plugins/tree/4d99b0d5c119e2fed3ae9bc64f5430d3653328a1/pstack/skills/poteto-mode/playbooks)의 eval, hillclimb, visual-parity와 benchmark-checklist에서 대조 조건, 같은 작업량과 상태별 차이를 확인하는 방식을 가져옵니다. 검증 스킬 생성·유지의 기능별 경로는 기존 문서에서 재사용합니다. correct와 no-prose는 권고와 검증에 한정합니다.
- 제외(`omit`) · 일괄 경쟁, 특정 모델이나 전용 플러그인, 자동 PR 개설, 평균 점수에 따른 지침 삭제는 채택하지 않습니다. 새 명령이나 상시 평가 체계 없이 기존 담당자가 필요한 참조만 엽니다.

## 비용과 재검토 조건

후보 생성과 반복 측정은 실행 시간과 검토 비용을 늘립니다. 지침을 옮기면 짧은 요청의 입력은 줄 수 있지만 참조를 놓칠 위험이 있습니다. 동일 과제에서 실제 파일 열람, 필수 행동의 누락, 재작업과 총비용을 함께 비교합니다. 생략한 필수 행동이 확인되면 해당 분기의 진입 조건을 먼저 고칩니다. 독립 실행 권한이나 별도 완료 조건이 반복해서 필요해지면 [독립 스킬 기준](0021-model-invocable-cross-skill-capabilities.md)을 다시 적용합니다.
