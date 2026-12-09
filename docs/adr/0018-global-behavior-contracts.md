# ADR 0018: 공통 행동 규약과 환경 설정의 Doctor 통합

상태: 채택 (2026-12-04)

ADR 0017의 질문 hybrid 진입점 복원 결정을 대체합니다. 사용자 질문 규약의 적용 여부를 스킬 자동 선택에 맡기면 일반 대화와 업무 스킬에서 누락될 수 있습니다. User Guidance는 행동 직전 정본 읽기와 질문 검사 의무를 소유하며, Doctor는 질문·저작·위임 참조와 환경 설정 절차를 소유합니다. 작업 스킬은 업무 범위와 승인 책임을 유지합니다.

독립 tk-questioning 및 tk-route-mode를 제거합니다. 기존 질문 검사기와 라우팅 기본값·스크립트·사용자 설정 경로는 보존합니다. 모델 설정은 Doctor의 route-mode 분기에서 명시 요청과 승인으로 수행합니다. 런타임 인터셉터를 추가하지 않으며 프롬프트 준수를 보장하지 않습니다. 기존 설치본은 검증된 지문과 소비자 확인 후 승인받아 보관합니다.

## 후속 결정 (2026-12-09)

질문 정본과 검사기는 다시 독립 [tk-questioning](../../skills/tk-questioning/SKILL.md)에서 배포합니다. 저작 기준과 위임 판단도 각 [공용 역량 소유자](0004-shared-reference-skills.md)와 함께 배포합니다. 모델 설정은 독립 [tk-route](0010-route-mode-single-mapping.md)에서 기존 사용자 대응표를 보존하고 worktree 정책을 별도로 관리합니다. 적용 시점의 행동 규약은 [TK.md 배포 계약](0010-self-contained-user-guidance.md)이 소유합니다.
