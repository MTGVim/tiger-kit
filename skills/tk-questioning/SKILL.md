---
name: tk-questioning
description: "사용자의 결정이나 승인이 필요한지 판단하고, 필요한 질문만 호스트의 질문 도구로 하나씩 묻습니다. 일반 대화와 외부 스킬에도 적용합니다."
disable-model-invocation: false
argument-hint: "[yolo] <질문을 만들거나 점검할 상황>"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

직접 호출하거나 상위 작업에서 `yolo`를 이어받으면 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-questioning [yolo] <질문을 만들거나 점검할 상황>
```

- `yolo` · 위임된 판단을 먼저 처리하고 진행을 막는 결정이나 누락된 승인만 하나씩 묻습니다. [공통 실행 기준](../tk-writing/references/cli-arguments.md#yolo)을 적용합니다.

```text
/tk-questioning 이번 구현의 승인 질문을 작성해 줘
/tk-questioning 이 두 선택지가 서로 겹치는지 확인해 줘
```

현재 작업에 필요한 질문의 형식과 조건을 다룹니다. 다른 담당자에게 보낼 초안은 tk-inquiry가 담당합니다.

# 질문과 승인

실제 질문 전에 [공통 질문 정본](references/questions.md)과 [조건부 참조 색인](references/overview.md)을 읽습니다. 조사 가능한 사실을 직접 확인하고 확정된 결정을 재사용합니다. 질문이 필요하면 전용 도구로 지금 결정할 한 가지만 묻고 답변을 반영한 뒤 다음 질문을 정합니다. 미해결 공간 대안에 시각 보조 자료가 필요하면 [시각적 질문](references/visual-questions.md)을 읽고, HTML 전달은 `tk-artifacts`의 공통 셸과 피드백 절차를 사용합니다.

호출만으로 질문이나 새 승인 라운드를 만들지 않습니다. 기존 업무의 목적·권한을 보존하며 User Guidance의 직접 읽기 의무는 자동 선택 여부와 무관하게 유지합니다.

기준을 변경할 때는 [출처와 적용 판단](references/questioning-provenance.md)을 참고합니다.
