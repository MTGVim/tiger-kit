---
name: tk-writing
description: "[user/auto] 사람이 읽는 글을 작성·수정·검수할 때 명확한 글쓰기, 저작 품질 및 전달 기준을 적용합니다. 외부 스킬과 일반 대화에도 사용합니다."
disable-model-invocation: false
argument-hint: "<저작 또는 글 검수 요청>"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-doctor/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-writing <저작 또는 글 검수 요청>
```

```text
/tk-writing 이 공지가 처음 읽는 사람에게 명확한지 검수해 줘
/tk-writing 설치 절차에서 동작 주체가 모호한 문장을 찾아 줘
```

현재 작업의 글쓰기 기준을 적용합니다. 기존 글 자체의 재작성은 tk-rewrite가 담당합니다.

# 글쓰기 품질

사람이 읽는 글을 작성·수정·검수할 때 [저작 관문](references/authoring-gate.md)과 [명확한 글쓰기](references/clear-writing.md)를 적용합니다. 최종 결과를 채팅으로 전달할 때는 [채팅 전달](references/delivery.md)을 읽습니다.

문서의 목적과 독자에 맞는 구성을 정할 때는 [Diátaxis](references/diataxis.md)를, 설명 문서의 서식을 정할 때는 [독자용 서식](references/reader-formatting.md)을 읽습니다. 작성한 산문은 인계 전에 [저작 검사와 결과 보존](references/writing-checks.md)으로 검사합니다.

현재 업무의 저작 단계 안에서 적용하며 별도 수정 업무·에이전트·승인 라운드를 시작하지 않습니다. 원문의 의미·사실·권한·리터럴과 호출자의 출력 계약을 유지합니다. 글 자체의 재작성을 요청받은 업무는 `tk-rewrite` 등 원래 담당자가 소유합니다.
