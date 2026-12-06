# Ready Seed 파일 이름과 충돌 처리

작업 인계·SDD·PR 자식 등 Ready Seed 파일을 읽거나 쓸 때 읽습니다. 읽기 전용 진단과 direct/no-Seed 작업에는 적용하지 않습니다.

## 정본과 하위 호환

새 작업 Ready Seed의 정본은 [현재 worktree의 상태 루트](../../repository/references/worktree-state.md) 아래 `SEED.md`입니다. 승인된 Seed 흐름에서 기존 checkout의 `.tigerkit/SEED.md`와 `.tigerkit/seed.md`는 읽기 전용 호환 후보입니다. 이전은 `tk-doctor migrate`의 별도 계획과 승인으로 처리합니다. 과거 기록, 문서 링크와 무관한 사용자 파일을 일괄 변경하지 않습니다.

이 계약은 런타임 파일 이름만 바꿉니다. 구현 스킬의 package-local `references/seed.md`는 Ready Seed 작성·갱신 계약을 소유하는 문서이며 기존 소문자 이름을 유지합니다.

승인 전 기존 Seed를 읽는 일은 제안과 충돌 설명을 위한 읽기 전용 조사이며, 그때 확인한 파일 ID·hash·소유권은 승인된 writer가 재사용할 수 있는 쓰기 스냅샷이 아닙니다. 실제 writer는 승인 뒤 공통 worktree write lock과 Seed lock을 획득한 다음 상태 루트, 정본과 승인된 레거시 후보의 `lstat` 정보, 기존 파일 내용, 현재 작업 ID, checkout/PR head와 Seed 소유권을 다시 확인합니다. 경로 구성요소나 파일이 심볼릭 링크이거나 일반 파일이 아니면 해당 Seed 분기를 중단하고 모두 보존합니다. 쓰기 전에 목적지가 같은 worktree 상태 루트 안의 안전한 소유 경로인지 확인합니다.

기존 파일 하나만 있으면 새 파일을 만들거나 바이트를 바꾸지 않고 승인 전 그대로 보존합니다. 유효한 legacy Seed는 읽을 수 있습니다. 홈 상태로 옮길 때는 `tk-doctor migrate`를 사용하고 저장 이후 cleanup도 별도 승인으로 수행합니다. 중간 실패 뒤에는 경로를 다시 조사하고 두 복사본을 덮어쓰거나 지우지 않습니다.

레거시 checkout의 두 이름이 모두 나타나면 실제 파일 identity를 검사합니다. 두 경로가 `samefile`/동등한 파일 ID로 같은 파일임을 보이면 하나의 복사본으로 취급하고 원래 표시 이름을 기록합니다. 이 확인은 대소문자 비구분 파일시스템에서 두 이름이 같은 파일을 찾는 경우와 같은 inode를 공유하는 두 hardlink에도 적용합니다. 대소문자 구분 파일시스템에서 두 파일이 서로 다른 inode라면 내용이 같아도 작업·소유권을 추측하지 않고 둘 다 보존한 채 차단합니다. 경로 문자열만 비교해 두 파일이라고 하거나 하나를 지우지 않습니다.

새 대문자 경로에 다른 파일이 있거나 파일 ID·작업·소유권이 모호하면 덮어쓰지 않습니다. 레거시와 홈에 사본이 함께 있으면 tk-doctor의 이전 계획과 검증한 바이트를 대조합니다. 검증된 복사와 다른 변경이 섞인 경우에는 기존 파일을 보존합니다. 쓰기·재시도 전후에 이름, inode/파일 ID, 크기와 SHA-256을 비교하고 성공한 후에도 기존 계약의 Ready 마커와 작업 식별 정보를 검증합니다.

## 같은 checkout의 writer 조정

Seed를 생성·수정하는 writer는 **최종 재확인부터 임시 파일 publish와 결과 확인까지** 같은 worktree의 배타 lock을 사용합니다. 같은 worktree 상태 루트를 공유하는 `tk-develop`, SDD와 PR follow-up writer는 같은 lock 경로를 사용하며 대화 턴·worker 분리·개별 스킬 실행 순서를 상호 배제로 취급하지 않습니다. 새 runtime이나 공용 상태 관리자를 만들지 않습니다.

승인 전 읽기는 제안 근거로만 사용하며 lock을 잡고 기다리지 않습니다. 그때 읽은 기존 파일 ID·hash·내용·소유권과 작업 정보는 승인된 writer의 snapshot으로 넘기지 않습니다. 실제 writer는 승인을 받은 뒤 안전한 상태 경로를 확인하고 공통 worktree write lock을 획득한 상태에서 `<state-root>/.seed-write.lock` 디렉터리를 원자적으로 `mkdir`하여 획득합니다. lock을 얻은 뒤에만 writer의 모든 기존 파일 존재·identity·hash 조회, task/scope/owner/approval 대조와 쓰기 전 재확인을 시작합니다. 현재 호스트·파일시스템에서 서로 다른 process가 같은 lock을 상호 배타적으로 관찰할 수 있음을 입증할 수 없으면 쓰기를 `Blocked`로 멈춥니다. lock 경로가 이미 있거나 심볼릭 링크·예상 밖 항목·identity 충돌이 있으면 기다리며 덮어쓰거나 lock을 지우지 않고 `Blocked`를 반환합니다. direct/no-Seed와 진단 전용 흐름은 lock 경로를 포함해 홈과 레거시 위치의 Seed 상태에 접근하지 않습니다.

lock을 획득한 뒤 현재 checkout, PR/head, task, scope, Seed 소유권, 해당 파일의 `lstat` identity, 크기와 SHA-256 및 승인 대상 내용을 다시 읽습니다. 승인 대기 전 스냅샷을 이미 가지고 있으면 같은 항목과 byte hash가 여전히 일치할 때만 사용합니다. 하나라도 달라지면 아무 파일도 publish·rename·삭제하지 않고 실행 소유 임시 파일만 정리한 뒤, lock을 해제하고 `Blocked`로 돌아가 갱신된 근거와 필요한 승인으로 준비를 다시 합니다. 오래된 승인이나 snapshot을 새 내용에 자동 재적용하지 않습니다.

검증된 기존 경로와 완전히 일치할 때만 검증된 상태 루트와 같은 파일시스템의 run-owned 임시 파일을 준비합니다. publish 직전에 target identity·hash, task·owner·scope와 approval을 다시 대조하고 달라졌으면 `os.replace`를 실행하지 않습니다. 원자 교체 뒤 출력의 marker·task identity·hash를 다시 읽습니다. 레거시 원본 정리는 별도로 승인된 tk-doctor 단계에서 수행합니다. 비동시 실패 후 retry도 새로운 lock을 획득하고 모든 기존 경로와 바이트를 다시 읽는 것으로 시작하며, 기존 임시 파일을 재사용하거나 오래된 읽기로 덮어쓰지 않습니다.

성공·실패 모두에서 실행 소유자가 획득 시 기록한 lock directory identity와 동일하고 lock이 비었음을 다시 확인한 다음 `rmdir`로 해제합니다. 해제가 실패하거나 lock owner를 입증할 수 없으면 lock을 강제로 지우지 말고 `Blocked`와 정확한 경로를 보고합니다. 중단으로 남은 lock은 살아 있는 owner가 없는지 입증되기 전까지 다른 writer가 건드리지 않습니다.

이 절차는 같은 lock에 협조하는 TigerKit writer 사이의 동시 갱신을 직렬화합니다. 일반 사용자 편집기나 같은 lock을 쓰지 않는 외부 writer는 보장하지 않습니다. 외부 writer와 경합할 수 있고 현재 호스트가 검사와 publish를 하나의 신뢰 가능한 compare-and-swap으로 묶지 못하면 write를 `Blocked`로 두며, `os.replace` 자체를 lost-update 방지로 설명하지 않습니다.

## direct/no-Seed

정당한 direct/no-Seed 진입점은 홈과 레거시의 Seed 경로나 잠금에 접근하지 않습니다. 파일이 존재한다는 이유만으로 승인된 실행을 막지 않습니다. 실행 과정에서 기존 Seed를 사용하거나 바꾸어야 하는 사실이 생겼을 때만 담당 준비 경로로 돌아가 현재 작업 식별과 소유권을 먼저 확정합니다.

## 담당자 포인터

- Seed를 준비·갱신하는 구현 흐름은 [`tk-develop` Ready Seed 계약](../../../../tk-develop/references/seed.md)을 따릅니다.
- SDD는 이 기준과 SDD의 현재 작업 식별 계약을 함께 적용합니다.
- 인수인계·PR 후속 작업은 자신의 범위에서 Seed를 읽을 때 이 identity·충돌 기준을 유지합니다.
