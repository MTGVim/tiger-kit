---
name: tk-explain
description: "개념·원리·코드·시스템·변경을 시각적 또는 대화형 HTML 설명 자료로 제작합니다. 지식 도감도 포함하며 채팅 설명은 tk-writing이 맡습니다."
disable-model-invocation: false
argument-hint: "[yolo] <HTML 설명 주제> | playground"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: adapted
---

직접 호출하거나 상위 작업에서 `yolo`를 이어받으면 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-explain [yolo] <HTML 설명 주제> | playground
```

- `yolo` · 주제와 독자에 맞게 구성과 표현을 정하고 요청한 자료를 검증합니다. [공통 실행 기준](../tk-writing/references/cli-arguments.md#yolo)을 적용합니다.
- `playground` · 설치된 디자인 시스템 예시를 엽니다.

```text
/tk-explain 블록체인의 작동 원리를 설명해 줘
/tk-explain playground
```

<!-- tigerkit:universal-authoring-gate -->
## 공통 저작 품질 관문

이 스킬에서 질문·메시지·설명·보고서·Markdown·HTML·대본·자막·문서·스킬 본문 등 사람이 읽는 텍스트를 **새로 작성하거나 의미·표현을 수정하기 전에**, 설치된 글쓰기 공통 참조의 [모든 저작의 공통 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 이번 작업에서 읽고 적용합니다. 최종 산출물을 인계하기 전에 같은 기준으로 원고를 검사하고 문제를 수정합니다. 현재 작업에서 읽은 기준을 재사용하고 기존 작성·검증·승인 절차 안에서 적용합니다. 코드·명령·식별자·기계 판독 형식·인용과 고정 문구는 보호하며, 변경·전송·발행은 원래 승인된 범위에서만 수행합니다. 작성 작업을 수행할 때만 이 기준을 추가로 읽습니다.
<!-- /tigerkit:universal-authoring-gate -->

# HTML 설명 제작

설명 자료에 제작 백엔드를 쓸 때는 [백엔드와 표현 선택](../tk-questioning/references/questions.md#backend-frontier)을 적용합니다.

명시 호출 또는 HTML 설명을 원한다는 요청에서 시작합니다. 주제·독자·확인된 근거·목적지를 재사용하고 [설명 제작과 정확성](references/explanation/workflow.md)을 적용합니다. 이미 선택한 HTML을 다시 묻지 않습니다. 저장소 동작의 조사에는 [변경 근거](../tk-ask-repo/references/change-evidence.md)를, 표현에는 [시각 문법](references/html/references/visual-grammar.md)을 사용합니다.

<a id="production-approval"></a>
## 제작과 검증 계획 승인

요청 범위에서 되돌릴 수 있는 제작과 검증은 방법과 이유를 한 줄로 알리고 진행합니다. 독자가 이해할 관계, 대표 표현, 확인할 화면·동작과 독립 리뷰 여부를 정합니다. 외부 발행 등 별도 승인이 필요하면 [공통 질문 기준](../tk-questioning/references/questions.md)에 따라 정확한 대상과 범위에 한 번만 받습니다. 승인된 독립 리뷰는 최신 전달본에서 수행합니다.

직접 작성과 공용 빌더는 모두 [HTML 출력](references/html/references/html-output.md)의 오프라인·접근성·Feedback Studio 및 반응형 검사 기준을 따릅니다. 새 그림이 필요할 때만 tk-image의 승인된 경로를 적용합니다. 최종 HTML은 작업공간에 보관하고 전달합니다. 개인 라이브러리 등록을 요청받으면 [tk-artifacts](../tk-artifacts/references/library.md)로 공유 HTML과 지정한 부속 파일을 `page`에 등록합니다. 등록한 리비전을 열어 원본과 동일한 콘텐츠, 상호작용과 공개 부속 경로를 확인한 뒤 Page 경로를 전달합니다. 등록이나 확인이 막히면 보존한 로컬 파일과 실패 이유를 전달합니다.

## Playground 열람

`playground` 단독 호출은 [설치된 Playground](references/design-system-playground.html)를 읽기 전용으로 엽니다. 호스트에 열람 기능이 없으면 확인한 절대 경로를 전달합니다.
