---
name: tk-questioning
description: "[user/auto] 사용자에게 명확화·결정·선택·확인·승인 또는 선행 조건을 질문할 때 호출합니다. 외부 스킬과 일반 대화의 질문 형식 및 검사에도 적용합니다."
disable-model-invocation: false
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

# 질문과 승인

실제 질문 전에 [공통 질문 정본](../tk-doctor/references/questioning/references/questions.md)과 [조건부 참조 색인](../tk-doctor/references/questioning/overview.md)을 읽습니다. 조사 가능한 사실을 직접 확인하고 확정된 결정을 재사용합니다. 네이티브 도구 우선순위, 결정과 승인 분리, 채팅 대체 형식 및 [질문 검사기](../tk-doctor/references/questioning/scripts/check_chat_questions.py)를 정본에 따라 적용합니다. 미해결 공간 대안에 시각 보조 자료가 필요하면 [시각적 질문](references/visual-questions.md)을 읽고, HTML 전달은 `tk-artifacts`의 공통 셸과 피드백 절차를 사용합니다.

호출만으로 질문이나 새 승인 라운드를 만들지 않습니다. 기존 업무의 목적·권한을 보존하며 User Guidance의 직접 읽기 의무는 자동 선택 여부와 무관하게 유지합니다.
