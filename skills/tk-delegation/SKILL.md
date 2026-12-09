---
name: tk-delegation
description: "[user/auto] 위임의 필요성을 판단하거나 실제 위임 전에 역할·능력 티어·독립 리뷰·재수정 기준을 정할 때 사용합니다. 외부 스킬의 위임에도 적용합니다."
disable-model-invocation: false
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

# 위임과 독립 평가

[위임과 독립 평가](references/delegation.md)에서 위임 여부, 역할별 기본 티어와 결과 검증 기준을 정합니다. 승인된 작업에 실제 위임이 필요하면 [위임 권한](references/delegation-permissions.md)을 읽고 현재 호스트의 기능과 실효 접근 범위를 확인한 뒤 호출합니다.

`tk-route`는 모델 대응표와 worktree 정책 설정을 관리합니다. 설정과 사용자 override는 실제로 위임을 호출할 때만 적용합니다.
