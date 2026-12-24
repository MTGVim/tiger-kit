---
name: tk-explain
description: "개념·원리·코드·시스템·변경을 시각적 또는 대화형 HTML 설명 자료로 제작합니다. 지식 도감도 포함하며 채팅 설명은 tk-writing이 맡습니다."
disable-model-invocation: false
argument-hint: "<HTML 설명 주제> | playground"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: adapted
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-explain <HTML 설명 주제> | playground
```

- `playground` · 설치된 디자인 시스템 예시를 엽니다.

```text
/tk-explain 블록체인의 작동 원리를 설명해 줘
/tk-explain playground
```

## 공통 저작 품질 관문

사람이 읽는 글을 쓰거나 고칠 때만 설치된 [저작 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 먼저 읽고 적용합니다. 같은 작업에서 읽은 기준은 재사용하고 인계 전에 검사해 고칩니다. 코드·명령·식별자·기계 판독 형식·인용·고정 문구를 보존합니다. 기존 작성·검증·승인 절차에서 승인된 변경·전송·발행만 합니다.

# HTML 설명 제작

설명 자료에 제작 백엔드를 쓸 때는 [백엔드와 표현 선택](../tk-questioning/references/backend-decisions.md)을 적용합니다.

명시 호출 또는 HTML 설명을 원한다는 요청에서 시작합니다. 주제·독자·확인된 근거·목적지를 재사용하고 [설명 제작과 정확성](references/explanation/workflow.md)을 적용합니다. 이미 선택한 HTML을 다시 묻지 않습니다. 저장소 동작의 조사에는 [변경 근거](../tk-ask-repo/references/change-evidence.md)를, 표현에는 [시각 문법](references/html/references/visual-grammar.md)을 사용합니다.

<a id="production-approval"></a>
## 제작과 검증 계획 승인

요청 범위에서 되돌릴 수 있는 제작과 검증은 방법과 이유를 한 줄로 알리고 진행합니다. 독자가 이해할 관계, 대표 표현, 확인할 화면·동작과 독립 리뷰 여부를 정합니다. 외부 발행 등 별도 승인이 필요하면 [공통 질문 기준](../tk-questioning/references/questions.md)에 따라 정확한 대상과 범위에 한 번만 받습니다. 승인된 독립 리뷰는 최신 전달본에서 수행합니다.

직접 작성과 공용 빌더는 모두 [오프라인·접근성](references/html/references/html-output.md#common-single-html-contract), [정적 검사](references/html/references/html-output.md#static-checks-and-render-verification), [공용 전달 절차](references/html/references/feedback-studio.md#deliver-procedure)를 따릅니다. 독자가 이해할 내용을 가장 잘 보여 주는 [그림 형식](references/explanation/workflow.md#illustration)을 고릅니다. 새 AI 일러스트가 필요하면 tk-image의 승인된 경로를 적용합니다. 최종 HTML은 작업공간에 보관하고 전달합니다. 개인 라이브러리 등록을 요청받으면 [준비](../tk-artifacts/references/library.md#open-artifacts-준비와-복구)와 [등록](../tk-artifacts/references/library.md#등록-및-전달)으로 공유 HTML과 지정한 부속 파일을 `page`에 등록합니다. 등록한 리비전을 열어 원본과 동일한 콘텐츠, 상호작용과 공개 부속 경로를 확인한 뒤 Page 경로를 전달합니다. 등록이나 확인이 막히면 보존한 로컬 파일과 실패 이유를 전달합니다.

사용자에게 보내는 마지막 응답은 [종결 카드](../tk-writing/references/delivery.md#closure-card)로 시작합니다. 제목은 새로 만들었으면 `🎓 설명 페이지를 만들었습니다`, 피드백을 반영했으면 `🎓 설명 페이지를 고쳤습니다`, 요청받은 등록이 막혔으면 `⚠️ 설명 페이지를 만들었지만 등록하지 못했습니다`, 등록한 뒤 확인이 막혔으면 `⚠️ 설명 페이지를 등록했지만 열어서 확인하지 못했습니다`입니다. 진행 줄은 생략합니다. Playground만 열 때는 쓰지 않습니다.

## Playground 열람

`playground` 단독 호출은 [설치된 Playground](references/design-system-playground.html)를 읽기 전용으로 엽니다. 호스트에 열람 기능이 없으면 확인한 절대 경로를 전달합니다.
