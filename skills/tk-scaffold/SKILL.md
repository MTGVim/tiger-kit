---
name: tk-scaffold
description: "[user/auto] 새 프로젝트를 초기화하거나 기존 프로젝트의 기술 스택, 개발·테스트·문서·에이전트 환경을 구성, 확장 또는 전환하는 요청에 사용합니다."
disable-model-invocation: false
argument-hint: "<프로젝트 또는 개발 환경 구성 요청>"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-scaffold <프로젝트 또는 개발 환경 구성 요청>
```

```text
/tk-scaffold 새 Python CLI 프로젝트를 준비해 줘
/tk-scaffold 기존 앱에 테스트와 개발 명령을 구성해 줘
```

승인된 프로젝트 기반과 개발 환경을 구성합니다. 기능 추가와 버그 수정은 tk-develop이 담당합니다.

# 프로젝트 개발 기반 구성

개발 환경이나 프로젝트 기반 구성이 주목적일 때 시작합니다. 프로젝트 아이디어·목표·방향 탐색은 `tk-brainstorm`, 제품 기능 구현과 그에 필요한 단일 패키지 추가는 `tk-develop`이 맡습니다. 새 제품의 구현 준비에 초기화가 포함되면 구성 기준과 조사 결과를 같은 구현 담당자에게 돌려줍니다. 기존 결정·승인을 이어받고 질문과 실행 책임을 한 번만 처리합니다.

현재 설치 컬렉션의 소유자와 필요한 자원을 확인합니다. 누락되거나 일치하지 않으면 해당 분기를 중단하고 터미널의 `tk-sync`를 안내합니다. 질문 전에는 [공통 질문 정본](../tk-questioning/references/questions.md)을, 산문 작성 전에는 [저작 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를, 완료 보고 전에 [대화 전달](../tk-writing/references/delivery.md)을 읽습니다. 사본이나 checkout으로 필수 참조를 대신하지 않습니다.

1. 읽기 전용으로 대상 루트, 새 디렉터리인지 여부, 기존 Git 상태·lockfile·도구·문서·디자인 선례를 확인합니다. 사용자 과업, 기기, 온라인·오프라인, 데이터·렌더링·테스트 요구와 제약을 확인합니다. 확인 가능한 사실부터 조사하고 결과를 바꾸는 사용자 결정만 질문합니다.
2. 초기화나 기술 변경이면 [프로젝트 구성](references/project-setup.md)과 [스택 검토](references/stack-checklist.md)를, 후보 선정이면 [선택 기준](references/selection-policy.md)과 해당 역할의 카탈로그만 읽습니다. 2D 물리 엔진을 선정·구성할 때는 게임이나 3D 요구가 없어도 [물리 선택](references/catalog/motion-and-3d.md#physics-selection)을 읽습니다. 기존 도구와 프로젝트 관례를 우선합니다.
3. 외부 전문 역량의 구성에는 [에이전트 환경](references/agent-setup.md), 개발 주소와 공유가 범위에 있을 때는 [개발 환경 접근](references/development-access.md)을 읽습니다. 외부 스킬은 정확한 설치본을 정적으로 검토한 뒤 선택하고, 라이브러리·CLI는 자체 공급망을 확인합니다.
4. 채택·미채택과 이유, 실제 설정·문서 변경, 대상·출처·revision·설치 위치·호스트·비용·권한, 기존 동작 보존과 검증·복구를 제시합니다. 기술 결정과 설치·파일 변경·공개 승인 범위는 각각 확인합니다. 같은 대상과 행동의 유효한 승인을 재사용합니다.
5. 승인된 변경만 수행합니다. 기존 제품 코드의 대규모 전환은 [tk-develop](../tk-develop/SKILL.md)의 구현·검토·검증 계약으로 이어갑니다. 프로젝트 문서와 전문 도구 이용 경로는 [tk-docs](../tk-docs/SKILL.md)의 정본·승인 기준을 따릅니다.
6. [구성 검증](references/verification.md)에 따라 실제 실행·동작·접근과 설치된 전문 역량의 로드 여부를 확인합니다. 결과, 근거, 차단·미검증 범위와 필요한 재개 동작을 보고합니다.

카탈로그를 실행 중 자동으로 갱신하거나 모든 후보를 일괄 설치하지 않습니다. 기존 프로젝트 설정과 사용자 편집을 보존합니다. 전역 변경, 외부 인증·공개 및 발행에는 해당 행동의 별도 승인이 필요합니다.
