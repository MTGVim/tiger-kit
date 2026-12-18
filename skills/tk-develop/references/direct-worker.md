<a id="direct-worker-delegation"></a>
# 단일 worker 위임

direct 실행에서 worker에 위임하는 경우에만 디스패치 전에 읽습니다. 실행 형태와 구현자 선택은 [실행 형태 정본](execution-shape.md#adaptive-execution-shape)을 따릅니다.

디스패치 전 [위임 권한](../../tk-delegation/references/delegation-permissions.md), [위임과 독립 평가](../../tk-delegation/references/delegation.md)과 [산출물 전달](sdd-transport.md)을 읽습니다.
같은 시점의 작업 식별자·정확한 workspace·`BASE = git rev-parse HEAD`와 관련 미커밋 변경을 결합해 기록하고 브리프에 넘깁니다.
컨트롤러는 승인된 목표·범위·AC·전역 제약과 이전 결정을 전달하고, worker에게 필요한 자료를 전달하고 구현 분석은 worker에게 맡깁니다.
worker는 재위임 없는 리프이며 승인된 격리 checkout에서만 변경합니다. 구현자를 동시에 실행하지 않고 원격 발행 권한을 주지 않습니다.
위임은 [직접 실행과 완료](local-execution.md#direct-execution-and-completion)의 테스트·자체 단순화·정확한 전체 변경의 독립 리뷰·최종 검증·승인된 commit 의무를 대체하거나 리뷰 단계를 추가하지 않습니다.
중단 결과가 불명확하면 디스패치 때 결합한 작업·workspace·BASE, 실제 commit·미커밋 변경과 이전 worker의 쓰기 종료를 확인하기 전 재실행·교체하지 않습니다.
결합이나 종료를 입증하지 못하면 `Blocked | Unverifiable`로 반환합니다. 단일 worker 위임만으로 Seed나 SDD 상세 문서를 읽지 않습니다.
