---
name: tk-delegation
description: "위임의 필요성을 판단하거나 실제 위임 전에 역할·능력 티어·독립 리뷰·재수정 기준을 정할 때 사용합니다. 외부 스킬의 위임에도 적용합니다."
disable-model-invocation: false
argument-hint: "[yolo] <위임 상황 또는 판단할 내용>"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

직접 호출하거나 상위 작업에서 `yolo`를 이어받으면 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-delegation [yolo] <위임 상황 또는 판단할 내용>
```

- `yolo` · 위임 필요성과 역할을 판단합니다. 실행 권한은 원래 작업에서 확인합니다. [공통 실행 기준](../tk-writing/references/cli-arguments.md#yolo)을 적용합니다.

```text
/tk-delegation 이 변경의 구현과 독립 리뷰 역할을 나눠 줘
/tk-delegation 이 작업에 필요한 위임 티어를 판단해 줘
```

현재 업무의 위임 여부와 역할을 판단합니다. 사용자 모델 대응표와 worktree 정책은 tk-route가 관리합니다.

# 위임과 독립 평가

[위임과 독립 평가](references/delegation.md)에서 위임 여부, 역할별 기본 티어와 결과 검증 기준을 정합니다. 승인된 작업에 실제 위임이 필요하면 [위임 권한](references/delegation-permissions.md)을 읽고 현재 호스트의 기능과 실효 접근 범위를 확인한 뒤 호출합니다.

작업공간에 외부 제작 도구를 준비하고 공식 새 제작 세션을 열 때는 [외부 도구 검토와 독립 제작 세션](references/external-production.md)을 적용합니다.

`tk-route`는 모델 대응표와 worktree 정책 설정을 관리합니다. 설정과 사용자 override는 실제로 위임을 호출할 때만 적용합니다.
