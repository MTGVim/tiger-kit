---
name: tk-docs
description: "저장소가 계속 관리할 문서를 작성·정리·갱신하거나 탐색 구조, 도메인 용어, ADR, 재현 가능한 트러블슈팅을 정리해 달라는 요청에 사용합니다."
disable-model-invocation: false
argument-hint: "[yolo] <저장소 문서 요청>"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

직접 호출하거나 상위 작업에서 `yolo`를 이어받으면 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-docs [yolo] <저장소 문서 요청>
```

- `yolo` · 기존 용어와 관례를 적용해 요청한 문서 작성과 검증을 마칩니다. [공통 실행 기준](../tk-writing/references/cli-arguments.md#yolo)을 적용합니다.

```text
/tk-docs README 설치 절차를 최신 명령에 맞춰 고쳐 줘
/tk-docs 이 설계 결정을 ADR에 정리해 줘
```

저장소가 계속 관리할 문서를 다룹니다. 별도로 전달할 독립 산출물은 tk-artifacts가 담당합니다.

<!-- tigerkit:universal-authoring-gate -->
## 공통 저작 품질 관문

이 스킬에서 질문·메시지·설명·보고서·Markdown·HTML·대본·자막·문서·스킬 본문 등 사람이 읽는 텍스트를 **새로 작성하거나 의미·표현을 수정하기 전에**, 설치된 글쓰기 공통 참조의 [모든 저작의 공통 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 이번 작업에서 읽고 적용합니다. 최종 산출물을 인계하기 전에 같은 기준으로 원고를 검사하고 문제를 수정합니다. 현재 작업에서 읽은 기준을 재사용하고 기존 작성·검증·승인 절차 안에서 적용합니다. 코드·명령·식별자·기계 판독 형식·인용과 고정 문구는 보호하며, 변경·전송·발행은 원래 승인된 범위에서만 수행합니다. 작성 작업을 수행할 때만 이 기준을 추가로 읽습니다.
<!-- /tigerkit:universal-authoring-gate -->

# 프로젝트 문서와 지식 관리

저장소가 계속 관리하는 문서의 작성·정리·갱신, 문서 탐색 구조, 저장소 고유 용어와 ADR, 재현 가능한 문제 해결 기록을 담당합니다.

- 저장소 문서 작성이나 구조 정리, 트러블슈팅 기록에는 [프로젝트 문서 관리](references/project-documentation.md)를 읽습니다.
- 용어집, 맥락 분리 또는 지속적 결정을 다룰 때는 [저장소 용어와 지속적 결정](references/domain-and-decisions.md)을 읽습니다. 문서 요청에 포함된 해당 항목에만 적용합니다.
- 구현에 수반되는 문서 변경은 승인된 구현 담당자(`tk-develop` 등)가 기존 절차에서 처리합니다. 현재 문서를 읽기 전용으로 감사하는 요청은 `tk-audit`가 맡습니다. 여러 완료 PR에서 반복 문제를 분석하는 `tk-compound`는 제안까지 담당하며, 승인된 기록은 문서 또는 해당 구현 담당자가 작성합니다.
- 채팅 설명은 `tk-writing`을 적용합니다. 설명 HTML은 `tk-explain`, 설명 영상은 `tk-video`가 맡습니다.

<a id="shared-references"></a>
## 공통 참조

분기 조건에 해당하는 기준은 현재 설치된 소유 스킬에서 읽습니다. 소유자나 자원이 없거나 일치하지
않으면 해당 행동을 차단합니다. 기억, 다른 설치본이나 승인되지 않은 설치 대신 `/tk-update dry-run`으로 갱신 방법을 확인합니다. 참조는 지식으로 사용하고 업무 실행과 변경은 기존 승인 범위에서만 수행합니다.

- 사용자 결정이나 승인이 필요해 보이면 [질문 기준](../tk-questioning/references/questions.md)을 적용합니다. 질문 직전에 [참조 색인](../tk-questioning/references/overview.md)과 질문 기준을 끝까지 읽고, 전용 도구로 한 번에 하나만 묻습니다.
- 사용자에게 완료 보고, 산출물 경로 인계 또는 여러 속성을 비교하는 채팅 답변을 하기 전에 [채팅 전달](../tk-writing/references/delivery.md)을 읽습니다. 작업의 구체적인 출력 계약이 우선합니다.

<a id="approval-continuity"></a>
## 승인 연속성

활성 상태인 같은 작업의 승인은 여러 턴과 자식 단계(baseline/after 포함)에 걸쳐 재사용하며,
기존 담당자를 통해 승인된 작업만 계속합니다. 자식/baseline 근거를 반환하고 승인된 담당 작업을
재개합니다. 실제 산출물과 검증 결과로 완료를 판정합니다. 새로운 중대한 결정, 범위/권한 변경 또는 누락된 사용자
전용 입력이 있을 때만 질문합니다. 호출과 복구한 산출물은 권한을 부여하지 않습니다. 원격 및
파괴적 행동에는 명시적인 행동/대상 승인이 필요하며, 로컬 승인에서 추론하지 않습니다.

## 완료 보고

변경 경로, 용어·결정 또는 문서의 목적, 확인한 근거와 검증 결과를 전달합니다. 실제 상태 하나를 표시합니다.
`Pass | Blocked | Unverifiable | Fail`.

요청한 다음 단계가 사용자 전용 스킬이면 `/<skill>`을 담은 한 줄을 제공하고 현재 대화가 이어진다고
말합니다. 다른 세션에만 전체 인계 프롬프트를 제공합니다. `disable-model-invocation`을 존중하며
호출하거나 모의 실행하지 않습니다.

<a id="artifact-paths"></a>
## 산출물 경로

저장소 문서·용어집·ADR은 프로젝트가 Git으로 추적할 경로에 둡니다. 임시 증거·원시 로그·비밀·세션 장부와 사용자 메모리는 각각의 기존 담당 경로에 둡니다.

승인된 산출물 쓰기, checkout·전송 또는 임시 입력 사용 전에
[산출물 경로](../tk-ask-repo/references/output-paths.md)를 읽습니다. 저장소 임시 파일에는 안전한 소유
nonsymlink 경계를 확인합니다. 검사 실패는 해당 파일 분기를 중단합니다.
명시적인 최종 목적지와 소유자별 기본값을 보존합니다. 미리 채운 입력은 완료된 입력이 아닙니다.
정리는 cwd 상대 경로나 glob 대신 기록된 리터럴 형태의 해석된 절대 실행 소유 경로만 대상으로 합니다.
