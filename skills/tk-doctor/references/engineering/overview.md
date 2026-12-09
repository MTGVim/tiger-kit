<!-- tigerkit:universal-authoring-gate -->
## 공통 저작 품질 관문

이 스킬에서 질문·메시지·설명·보고서·Markdown·HTML·대본·자막·문서·스킬 본문 등 사람이 읽는 텍스트를 **새로 작성하거나 의미·표현을 수정하기 전에**, 설치된 글쓰기 공통 참조의 [모든 저작의 공통 관문](../../../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../../../tk-writing/references/clear-writing.md)를 이번 작업에서 읽고 적용합니다. 최종 산출물을 인계하기 전에 같은 기준으로 원고를 검사하고 문제를 수정합니다. 현재 작업에서 읽은 기준을 재사용하고 기존 작성·검증·승인 절차 안에서 적용합니다. 코드·명령·식별자·기계 판독 형식·인용과 고정 문구는 보호하며, 변경·전송·발행은 원래 승인된 범위에서만 수행합니다. 작성 작업을 수행할 때만 이 기준을 추가로 읽습니다.
<!-- /tigerkit:universal-authoring-gate -->


<a id="shared-engineering-guidance"></a>
# 공통 엔지니어링 기준

아래 조건에 해당하는 참조만 읽고 기준과 누락 사항을 호출자에게 반환합니다.
범위, 승인과 완료 책임은 호출자가 유지합니다. 참조는 워크플로를 호출하지 않으며
설치, 변경, 비밀, Git 또는 발행 권한을 부여하지 않습니다.

소유자는 현재 설치된 스킬 모음(`dependencies.json`)에서 찾습니다. 기억, 다른 설치본,
하드코딩한 홈이나 소스 checkout 대체 경로에서 찾지 않습니다. 소유자나 자원이 없거나
일치하지 않으면 해당 행동을 차단하고 `tk-doctor`를 안내하며, 필요한 설치는 별도 승인을 받은 뒤에 수행합니다.
`<package>`, "package-local"과 "this package"는 링크가 다른 소유자를 명시하지 않는 한 호출자의 설치된 패키지를 뜻합니다.

<a id="conditional-references"></a>
## 조건부 참조

- [전략 수립](references/project-planning/strategy-planning.md): 장기 목표의 우선순위·대안·성과 마일스톤을 정할 때 읽습니다.

- [UI 패턴](references/ui-pattern.md): 기능별 가이드와 동일 목적·계층·맥락의 선례로 패턴을 정할 수 없거나 구조적 대안이 요청됐을 때 읽습니다.
- [설계 속성 정본과 단계별 프로토타이핑](references/design-attributes.md): 제품 설계 속성·결정 ID·출처·인수 조건을 연결하거나 승인된 설계를 전달할 때 읽습니다. 명확한 버그 수정·내부 리팩터링·비시각 로직에는 강제하지 않습니다.
- [Ready Seed 파일 이름과 충돌 처리](references/seed-files.md): 인계·SDD·PR 작업에서 런타임 Ready Seed를 읽거나 쓸 때 읽습니다. direct/no-Seed와 진단 전용 작업은 읽지 않습니다.
- [과업 기반 사용성 검토](references/usability/workflow.md): 제품 불편을 재현하거나 사용자 과업의 개선 기회를 읽기 전용으로 조사할 때 읽습니다.

- [진단](references/diagnosis.md): 어렵거나 간헐적이거나 성능과 관련된 버그를 진단해야 하거나 최초 재현에 실패했을 때 읽습니다.
- [발견 사항 품질](references/finding-quality.md): 정확한 범위의 리뷰 발견 사항을 걸러내고 근거를 뒷받침할 때 읽습니다.
- [프로젝트 규칙](references/project-rules.md): 저장소나 작업이 규칙 묶음을 지정하거나 선별한 기여 규칙의 작업 과정 근거를 판정할 때 읽습니다.
- [OpenAPI 호환성](references/openapi-compatibility.md): 기존 OpenAPI 명세가 변경되면 비교 입력 확보 여부와 관계없이 읽습니다.
- [React](references/react.md): 정확히 해당하는 코드 리뷰에 React 코드가 포함될 때 읽습니다.
- [위임 권한](references/delegation-permissions.md): 자식을 디스패치하거나 접근·환경이 바뀐 자식을 재개할 때 읽습니다.
- [위임과 독립 평가](references/delegation.md): 자식의 역할·능력 요청, 구현/평가 분리, 재개·재수정과 종료를 정할 때 읽습니다.
- [리뷰 운영](references/review-operations.md): 컨트롤러가 결과를 수락하거나 실행 예약·대기·근거 반박을 처리할 때 해당 절을 읽습니다.
- [리뷰 프로토콜](references/review-protocol.md): 직접 리뷰, SDD Unit 리뷰 또는 전체 변경의 독립 리뷰를 수행할 때 읽습니다.
- [SDD 상호작용](references/sdd-interaction.md): 승인된 SDD 실행이 사용자 상호작용 지점에 도달했을 때 읽습니다.
- [SDD 복구](references/sdd-recovery.md): 승인되었으나 중단된 SDD 실행을 재개할 때 읽습니다.
- [산출물 전달](references/sdd-transport.md): 승인된 자식 작업이나 리뷰의 전달 형식을 선택하거나 파일 자료를 준비·복구할 때 읽습니다.
- [SDD](references/sdd.md): 준비 담당자가 이미 SDD를 선택했을 때 읽습니다.
- [보안 경계](references/security-boundaries.md): 엔지니어링 또는 감사 조사가 안전이나 권한 경계에 도달했을 때 읽습니다.
- [보안](references/security.md): 정확히 해당하는 코드 리뷰에 보안상 민감한 영역이 포함될 때 읽습니다.
- [선택 인계](references/selection-handoff.md): 선택한 prototype이나 비교 결과를 구현에 반영해야 할 때 읽습니다.
- [테스트 대역](references/test-doubles.md): 변경된 테스트가 mock, fake, stub 또는 spy를 사용할 때 읽습니다.
- [테스트](references/testing.md): 소스 변경에 테스트가 필요한 관찰 가능한 동작이 있을 때 읽습니다.
- [TypeScript](references/typescript.md): 정확히 해당하는 코드 리뷰에 TypeScript 코드가 포함될 때 읽습니다.
- [의미적 리뷰 계획](references/review-planning.md): 최종 로컬 구현 승인 전에 Seed나 현재 직접 작업에 리뷰 의무를 보존할 때 읽습니다.
