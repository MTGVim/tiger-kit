---
name: tk-writing
description: "사람이 읽는 글을 작성·수정·검수할 때 명확한 글쓰기, 저작 품질 및 전달 기준을 적용합니다. 외부 스킬과 일반 대화에도 사용합니다."
disable-model-invocation: false
argument-hint: "[yolo] <저작 또는 글 검수 요청>"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

직접 호출하거나 상위 작업에서 `yolo`를 이어받으면 실행 전에 [공통 CLI 인자 규칙](references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-writing [yolo] <저작 또는 글 검수 요청>
```

- `yolo` · 요청과 기존 문체를 바탕으로 작성하거나 검수합니다. [공통 실행 기준](references/cli-arguments.md#yolo)을 적용합니다.

```text
/tk-writing 이 공지가 처음 읽는 사람에게 명확한지 검수해 줘
/tk-writing 설치 절차에서 동작 주체가 모호한 문장을 찾아 줘
```

현재 작업의 글쓰기 기준을 적용합니다. 기존 글 자체의 재작성은 tk-rewrite가 담당합니다.

# 글쓰기 품질

사람이 읽는 글을 작성·수정·검수할 때 [저작 관문](references/authoring-gate.md)과 [명확한 글쓰기](references/clear-writing.md)를 적용합니다. 최종 결과를 채팅으로 전달할 때는 [채팅 전달](references/delivery.md)을 읽습니다.

문서의 목적과 독자에 맞는 구성을 정할 때는 [Diátaxis](references/diataxis.md)를, 설명 문서의 서식을 정할 때는 [독자용 서식](references/reader-formatting.md)을 읽습니다. 작성한 산문은 인계 전에 [저작 검사와 결과 보존](references/writing-checks.md)으로 검사합니다.

현재 업무의 저작 단계 안에서 적용하며 별도 수정 업무·에이전트·승인 라운드를 시작하지 않습니다. 원문의 의미·사실·권한·리터럴과 호출자의 출력 계약을 유지합니다. 글 자체의 재작성을 요청받은 업무는 `tk-rewrite` 등 원래 담당자가 소유합니다.

## 채팅 답변과 설명

채팅에서는 상대가 이 설명으로 이해하거나 판단할 것을 기준으로 첫 사례와 설명의 깊이를 정합니다. 확인한 동작을 실제 입력 하나에서 결과까지 연결하고, 설계 이유는 기록된 근거나 추론의 확실성을 보존합니다. 관련 근거 조사에는 해당 담당 스킬을 사용합니다. 이해가 끊겼다는 말이나 실제 답변이 있을 때만 [후속 설명](references/follow-up.md)을 읽습니다. 설명 HTML이나 영상 제작을 요청하면 정해진 매체의 담당자인 tk-explain 또는 tk-video에 확인한 내용과 제약을 넘깁니다.

[교육·설명 출처](references/teaching-provenance.md)
