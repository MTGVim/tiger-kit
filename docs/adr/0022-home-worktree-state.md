# ADR 0022 · Worktree 상태를 사용자 홈에 저장

상태: 저장 위치는 [`f0e511c`](https://github.com/MTGVim/tiger-kit/commit/f0e511ca)로 대체, 나머지는 채택

## 현재 저장 위치

12월 8일 커밋 `f0e511c`부터 새 작업 상태는 사용자 홈 대신 작업 디렉터리의 `.tigerkit/`에 저장합니다. Git 저장소에서는 실제 worktree 최상위입니다. worktree를 지우면 그 안의 기록도 함께 사라집니다. 홈의 `~/.tigerkit/worktrees/`는 이전 자료를 열거나 옮길 때만 사용합니다. 아래 배경, 결정과 결과는 채택 당시의 내용입니다.

상류용 회고 파일은 예외로 `~/.tigerkit/retro/<소유자>-<저장소>/`에 둡니다. 다른 저장소에 전달하기 전에 worktree와 함께 사라지면 안 되고, 여러 worktree에서 만든 회고 가운데 아직 반영되지 않은 것을 한 폴더에서 확인해야 하기 때문입니다.

## 배경

TigerKit이 worktree의 `.tigerkit/`에 저장한 인계, Seed와 검증 근거는 checkout과 수명이 같았습니다. Git의 무시 규칙을 적용해도 worktree를 제거하면 자료를 잃을 수 있고, 강제 제거를 요구하거나 빌드의 스캔 범위에 영향을 줄 수 있었습니다. 동시에 브랜치 이동만으로 동일한 checkout의 기록이 분리되면 재개 작업이 어려워집니다.

## 결정

정규화한 Git common dir과 worktree의 절대 경로를 함께 해시하고, 읽기 쉬운 basename을 붙여 `~/.tigerkit/worktrees/<basename>-<key>/`에 저장합니다. 브랜치, HEAD와 최근 사용 시점은 별도 메타데이터입니다. 저장소 교체는 common dir 등의 보조 식별 근거로 확인합니다. 같은 경로를 다시 만들면 기존 기록을 찾을 수 있으며, 현재 작업 승인과 재개 조건은 각 스킬에서 확인합니다. 경로가 바뀌면 별도 기록을 사용하고 이전 기록은 보존합니다.

설치된 tk-ask-repo의 일회성 도우미가 상태 경로를 해석합니다. 쓰기와 레거시 이전, 분리된 기록의 휴지통 이동과 복원은 각각 명시적 행동입니다. 레거시 원본 정리는 검증된 복사와 별도 승인이 필요합니다. 추적 문서와 프로젝트 설정, 기존 ignore 정책, 외부 도구 파일은 원래 소유자의 범위에 둡니다. 이 결정 당시의 독립 산출물과 Lab은 기존 `~/.tigerkit/artifacts/`에 남습니다. 새 작업에는 [현재 산출물 경로 기준](../../skills/tk-artifacts/references/artifact-paths.md)을 적용합니다.

[ADR 0019](0019-progressive-product-design-and-seed-path.md)의 로컬 Seed와 설계 저장 위치를 이 결정으로 갱신합니다. Ready Seed 이름, 승인 및 동시 쓰기 계약은 이어집니다. [ADR 0007](0007-retire-tk-goal-use-ralphex-plan.md)의 폐기된 실행 기록은 원래 위치에 보존합니다.

독립 산출물과 Lab의 보관 경로를 유지하면서 신규 결과의 기본 열람 목록은 [ADR 0023](0023-open-artifacts-page-backend.md)에서 Open Artifacts로 갱신합니다.

## 결과

worktree 제거와 TigerKit 상태 보존을 독립적으로 처리할 수 있습니다. 상태가 사용자 홈에 있으므로 다른 사용자나 컴퓨터로 프로젝트를 복제해도 같은 기록을 자동으로 공유하지 않습니다. worktree가 이동했거나 저장소 식별이 불확실할 때는 `tk-ask-repo`로 이전 경로와 기록을 확인합니다. 구 설치의 writer는 새 lock을 쓰지 않으므로 이전 전에 관련 소비 스킬을 갱신하고 기존 writer를 종료합니다. 실행 계약은 [공통 worktree 상태 경로](../../skills/tk-ask-repo/references/repository/references/worktree-state.md)에 둡니다.
