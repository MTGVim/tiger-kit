# Worktree 상태 경로

TigerKit이 Git worktree에 귀속된 파일을 읽거나 쓰는 분기에서 적용합니다. `<state-root>`는 현재 작업의 Git worktree에 대해 도우미가 출력한 절대 경로입니다. 상위 작업이 다른 검증자나 자식에게 파일을 전달할 때는 원래 worktree, 정확한 파일 절대 경로, 작업 식별 정보를 함께 전달합니다.

## 설치된 도우미와 읽기·쓰기

의존성 검사에서 확인한 설치 디렉터리의 `tk-ask-repo/scripts/worktree_state.py`를 사용합니다. 소유 스킬이 없거나 식별이 다르면 해당 경로가 필요한 분기를 중단하고 설치된 `tk-ask-repo`의 상태를 확인합니다.

```sh
python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_state.py resolve --repo /absolute/worktree
python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_state.py create --repo /absolute/worktree --scope evidence
printf '%s\n' '기록 내용' | python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_state.py state-write --repo /absolute/worktree --path evidence/<작업>/<실행>/start.md
python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_state.py state-run --repo /absolute/worktree --scope evidence -- sh <<'SH'
<근거 폴더에 여러 파일을 쓰는 명령> "$TIGERKIT_STATE_ROOT/evidence/<작업>/<실행>"
SH
```

- `resolve`는 읽기 전용입니다. 반환한 경로가 아직 없으면 저장된 상태가 없는 것으로 다룹니다. 경로 확인에 실패하면 원인을 보고합니다.
- `create`는 승인된 파일 쓰기가 실제로 필요한 경우에만 사용합니다. `--scope`에는 `SEED.md`, `handoffs`, `evidence`처럼 쓸 경로의 첫 구성 요소를 지정합니다. `create`는 상태 루트, Git 제외 설정과 식별 메타데이터를 준비하고 이미 존재하는 scope 항목을 검사합니다. scope 항목은 해당 작업이 준비합니다. 일반 상태 경로는 작업 디렉터리의 권한 정책을 따릅니다. 파일 종류, 소유권과 심볼릭 링크 여부를 확인합니다. 사용자에게는 생성과 확인을 마친 실제 파일의 절대 경로를 전달합니다.
- 쓰기와 삭제는 상태 루트의 `.worktree-write.lock` 디렉터리를 배타로 잡은 동안에만 합니다. 아래 두 명령으로 할 수 있는 쓰기에는 잠금 절차를 셸에 직접 쓰지 않고 그 명령을 실행합니다. 충돌이나 중단 후 남은 lock이 있으면 `Blocked`로 보고합니다.
  - `evidence`·`handoffs`·`tmp` 같은 상태 디렉터리 아래 기록 한 건은 `state-write`로 씁니다. 도우미가 표준 입력을 받아 lock 획득, worktree 재확인, 하위 디렉터리 생성, 원자 교체, 다시 읽기 대조와 해제를 한 번에 합니다. 기존 기록을 바꿀 때만 현재 SHA-256을 `--expect`로 넘깁니다.
  - 스크립트 실행처럼 상태 디렉터리에 파일을 여러 개 쓰거나 지우는 명령은 `state-run --repo <절대-worktree> --scope <상태 디렉터리> -- <명령>`으로 실행합니다. 명령은 상태 루트를 환경 변수 `TIGERKIT_STATE_ROOT`로 받습니다. 여러 줄은 `-- sh`의 표준 입력으로 넘기고, 쓰는 상태 디렉터리가 둘 이상이면 `--scope`를 반복합니다. 도우미는 명령의 종료 코드로 끝납니다. 명령 안에서는 파일을 직접 씁니다. `state-write`처럼 같은 lock을 잡는 하위 명령은 lock이 이미 있어 1로 끝납니다.
  - 두 명령은 `create`로 상태 루트를 준비한 뒤 실행합니다. 상태 루트, 인자, 경로나 lock 조건에 맞지 않으면 쓰거나 실행하지 않고 실패합니다. 호출자가 lock을 잡은 상태에서는 부르지 않습니다.
  - `repository.json`처럼 상태 루트 바로 아래의 파일을 쓸 때, 두 명령을 쓸 수 없어 lock을 직접 잡을 때, 도우미가 거절한 이유를 찾을 때, 남은 lock을 복구할 때, Seed를 쓸 때, 비밀 입력 디렉터리를 준비할 때는 먼저 [직접 잠금과 복구](worktree-lock.md)를 읽습니다.
- 작업별 비밀 기록은 디렉터리 `0700`, 파일 `0600`을 유지합니다. 현재 저장소, worktree, 실행, 환경, origin, 계정 범위와 소비 후 삭제는 인증 계약을 따릅니다.
- `direct/no-Seed`와 진단 전용 분기는 Seed 파일이나 Seed 전용 lock에 접근하지 않습니다. 임시 파일이나 실행 근거가 필요한 경우에만 각각 `--scope tmp` 또는 `--scope evidence`로 준비합니다. 읽기 전용 동작은 어떤 상태 디렉터리도 만들지 않습니다.

## Worktree 식별과 기록 보존

Git의 실제 worktree 최상위에서 `.tigerkit/`을 상태 루트로 사용합니다. 처음 쓰기 전에 추적 파일이 있는지 확인합니다. 새 `.tigerkit/.gitignore`에는 `*` 한 줄을 씁니다. 기존 제외 규칙이 이미 모두 제외하면 그대로 씁니다. 추적 파일, 충돌하는 제외 규칙 또는 안전하지 않은 경로를 발견하면 대상 경로를 보고합니다. 저장소 루트의 `.gitignore`는 그대로 둡니다.

작업 공간 안의 새 인계, Seed, 임시 파일, 근거는 작업 공간과 수명을 같이합니다. 작업 공간 삭제 뒤에 필요한 자료는 사전에 승인된 목적지에 보관합니다. 등록된 산출물과 목록은 [통합 라이브러리](../../../../tk-artifacts/references/library-management.md#관리-및-피드백)에서 관리합니다.

## Git 외부 세션 기록

Git 저장소 밖에서는 `session-resolve --cwd <절대 cwd>`와 `session-create --cwd <절대 cwd>`가 지정한 작업 디렉터리의 `.tigerkit/`을 사용합니다. 새 회고도 `retro_state.py prepare --cwd <절대 cwd>`가 작업 디렉터리의 `.tigerkit/retro/`에 준비합니다. 상류용 회고 파일만 `~/.tigerkit/retro/<소유자>-<저장소>/`에 둡니다. Git 안에서는 실제 worktree 최상위를 사용합니다. 회고를 만들 때는 전역 보관 자료를 정리하지 않습니다.

## 기존 전역 자료와 정리

기존 `~/.tigerkit/worktrees/`, `~/.tigerkit/sessions/`와 `~/.tigerkit/retro/`의 이전 실행 폴더는 명시한 경로에서 열 수 있습니다. 이 자료와 레거시 worktree 자료의 조회·이전·정리·복원을 사용자가 명시적으로 요청했을 때만 [레거시 상태 이전과 정리](legacy-state.md)를 읽고 따릅니다.
