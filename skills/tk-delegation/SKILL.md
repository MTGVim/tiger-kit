---
name: tk-delegation
description: "[user/auto] 다른 에이전트에 작업을 위임하거나 역할·능력 티어·독립 리뷰·재수정 반복을 결정할 때 사용합니다. 외부 스킬의 위임에도 적용합니다."
disable-model-invocation: false
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

# 위임과 독립 평가

[위임과 독립 평가](../tk-doctor/references/engineering/references/delegation.md) 및 해당 분기의 [위임 권한](../tk-doctor/references/engineering/references/delegation-permissions.md)을 읽고 적용합니다. 실제 호스트의 위임 기능을 확인하고 사용자 능력 티어 대응표, 작업 범위, 최소 컨텍스트, 독립 검수와 반복 종료 조건을 보존합니다.

호출 자체로 워커 생성이나 새로운 작업 권한이 생기지 않습니다. 기존 담당자가 승인 범위에서 실행하며 가역적인 중간 조정마다 사용자를 호출하지 않습니다. 대응표 조회·변경은 tk-doctor route-mode가 담당합니다. 별도 런타임·라우터는 만들지 않습니다.
