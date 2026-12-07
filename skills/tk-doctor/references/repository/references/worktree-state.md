# Worktree 상태 경로

TigerKit이 Git worktree에 귀속된 파일을 읽거나 쓰는 분기에서 적용합니다. `<state-root>`는 현재 작업의 Git worktree에 대해 도우미가 출력한 절대 경로입니다. 상위 작업이 다른 검증자나 자식에게 파일을 전달할 때는 원래 worktree, 정확한 파일 절대 경로, 작업 식별 정보를 함께 전달합니다.

## 설치된 도우미와 읽기·쓰기

의존성 검사에서 확인한 설치 디렉터리의 `tk-doctor/scripts/worktree_state.py`를 사용합니다. 소유 스킬이 없거나 식별이 다르면 해당 경로가 필요한 분기를 중단하고 `tk-doctor`를 안내합니다.

```sh
python3 /absolute/installed-skills/tk-doctor/scripts/worktree_state.py resolve --repo /absolute/worktree
python3 /absolute/installed-skills/tk-doctor/scripts/worktree_state.py create --repo /absolute/worktree --scope evidence
```

- `resolve`는 읽기 전용입니다. 반환한 경로가 아직 없으면 저장된 상태가 없는 것으로 다룹니다. 경로 확인에 실패하면 원인을 보고합니다.
- `create`는 승인된 파일 쓰기가 실제로 필요한 경우에만 사용합니다. `--scope`에 쓸 파일 또는 디렉터리의 첫 구성 요소를 지정합니다. 예를 들어 `--scope SEED.md`, `--scope handoffs`, `--scope evidence`를 사용합니다. 해당 레거시 범위의 이전이 필요하면 경로를 보고하고 이전을 먼저 준비합니다. `--scope`를 생략한 `create`는 메타데이터만 준비합니다. 권한 마스크 `077`과 파일 종류·nonsymlink 소유권 점검을 적용합니다. 사용자에게는 생성과 확인을 마친 실제 파일의 절대 경로를 전달합니다.
- 쓰기·삭제 전에 상태 루트의 `.worktree-write.lock` 디렉터리를 모드 `0700`으로 배타 생성하고, 획득 후 같은 `--scope`로 `resolve`를 실행해 worktree 식별, 레거시 상태 및 상태 경로를 재확인합니다. 현재 실행의 변경과 결과 확인을 마친 뒤 획득할 때의 동일한 빈 lock만 `rmdir`로 해제합니다. 충돌이나 중단 후 남은 lock이 있으면 `Blocked`로 보고합니다. 관리 작업의 OS 잠금은 실행 종료 시 해제됩니다. 중단 후 남은 디렉터리 잠금은 해당 worktree의 writer를 먼저 멈추고 잠금 소유자가 없음을 확인한 뒤 정확한 잠금 경로를 복구합니다. Seed writer는 공통 lock 안에서 [Seed 전용 lock](../../engineering/references/seed-files.md)도 획득합니다.
- 작업별 비밀 기록은 디렉터리 `0700`, 파일 `0600`을 유지합니다. 현재 저장소, worktree, 실행, 환경, origin, 계정 범위와 소비 후 삭제는 인증 계약을 따릅니다.
- `direct/no-Seed`와 진단 전용 분기는 Seed 파일이나 Seed 전용 lock에 접근하지 않습니다. 임시 파일이나 실행 근거가 필요한 경우에만 각각 `--scope tmp` 또는 `--scope evidence`로 준비합니다. 읽기 전용 동작은 어떤 상태 디렉터리도 만들지 않습니다.

## Worktree 식별과 기록 보존

Git의 실제 worktree 최상위와 common dir 절대 경로로 `~/.tigerkit/worktrees/<basename>-<key>/`를 결정합니다. 브랜치와 HEAD는 `workspace.json`에 기록하되 키에 포함하지 않습니다. 동일한 저장소에서 같은 절대 경로를 삭제 후 재생성하면 기록을 다시 찾을 수 있습니다. 작업을 재개하려면 해당 Seed/PR/브랜치의 작업 식별자와 현재 승인 범위를 다시 대조합니다. common dir이 교체되거나 저장소 식별이 충돌할 때는 기록을 보존하고 정리·재개를 보류합니다. 이동이나 복제 후 경로가 달라졌다면 이전 경로의 기록과 새 경로의 기록을 각각 확인하고 사용자가 의도한 재연결 범위를 확인합니다.

현재 경로가 실패하면 worktree 귀속 분기를 보류합니다. 신규 상태는 worktree 안의 `.tigerkit/`나 Git ignore 설정을 만들지 않습니다. Git 밖에서 새 독립 제작물을 생성하는 경우에는 설치된 tk-artifacts의 [통합 산출물 경로](../../../../tk-artifacts/references/artifact-paths.md)를 따릅니다. 해당 소유 스킬이 없으면 설치 안내로 돌아갑니다. Artifact Library와 Lab은 `~/.tigerkit/artifacts/`에서 별도로 관리합니다.

## Git 외부 세션 기록

Git 저장소 밖임을 확인한 회고·인계 기록은 같은 도우미의 `session-resolve --cwd <절대 cwd>`(읽기 전용) 또는 `session-create --cwd <절대 cwd>`(승인된 쓰기)로 결정한 `~/.tigerkit/sessions/<cwd 이름>-<key>/`를 상태 루트로 사용합니다. Git 오류의 원인이 불명확하면 대체 경로로 우회하지 않습니다. 새 회고는 별도 전역 `~/.tigerkit/retro/<저장소 이름 또는 dir-폴더 이름>/`을 사용합니다. `scripts/retro_state.py prepare --cwd <절대 cwd>`로 준비하고 2일 지난 비활성 회고를 정리합니다. 기존 worktree·session 회고는 자동 이전하지 않습니다. 기록은 임시이며 마지막 사용 또는 파일 수정 후 최소 14일간 보존한다고 사용자에게 알립니다. 쓰기 전 공통 배타 lock을 획득하고 session-resolve로 경로를 다시 확인합니다.

`tk-doctor cleanup sessions`는 `session-inventory`로 후보를 조회한 뒤 선택한 키에 `session-cleanup-plan <key> ...`을 실행합니다. 정확한 대상과 목적지에 대한 사용자 승인 후에만 `session-cleanup-apply <key> ... --approve <token>`을 실행합니다. 14일 미만 기록, 활성 writer, 불명확한 소유권은 보호합니다. 정리는 영구 삭제 대신 `~/.tigerkit/session-trash/`로 이동합니다. Artifact Library와 Git worktree 상태에는 적용하지 않습니다.

## 이전과 정리

실행 전에 설치된 관련 소비 스킬을 같은 새 판본으로 맞추고 구 판본의 writer를 종료합니다. 구 writer는 새 lock에 협조하지 않습니다. 활성 writer, lock이나 파일 충돌이 확인되면 데이터를 보존합니다.

| 사용자 호출 | 읽기 전용 준비 | 승인된 실행 |
| --- | --- | --- |
| `tk-doctor migrate` | `migrate-plan --repo <worktree>`로 원본, 목적지, 크기, 제외 및 충돌 확인 | `migrate-apply --repo <worktree> --approve <token>`으로 복사 |
| `tk-doctor migrate cleanup` | `legacy-cleanup-plan --repo <worktree>`로 복사가 확인된 원본 목록 조회 | `legacy-cleanup-apply --repo <worktree> --approve <token>`으로 그 원본만 정리 |
| `tk-doctor cleanup` | `inventory`로 상태 확인 후 선택한 키에 대해 `cleanup-plan <key> [<key> ...]` 조회 | `cleanup-apply <key> [<key> ...] --approve <token>`으로 휴지통 이동 |
| `tk-doctor cleanup restore <key>` | `restore-plan <key>`로 휴지통의 기록과 복원 목적지 확인 | `restore-apply <key> --approve <token>`으로 복원 |

적용 전에 [공통 질문 정본](../../questioning/references/questions.md)을 따라 계획의 정확한 경로와 변경을 보여주고 사용자 승인을 받습니다. 토큰은 해당 계획과 선택 대상을 고정하기 위한 값입니다. 계획이 바뀌면 이전 토큰을 사용하지 않습니다. 현재 작업, 등록된 worktree, 경로 이동·재연결 의심, 파일 또는 Git 상태를 확인하지 못한 기록과 활성 writer는 보호합니다. 삭제된 worktree의 기록도 기본 보존하며, 후보에는 절대 경로와 마지막으로 기록한 사용 시각, 크기, 인계·Seed 등 중요한 기록의 존재 여부를 표시합니다.

이전 대상은 확인된 TigerKit 관리 파일입니다. 추적 파일, 소유권이 불명확한 파일, 링크와 구 Goal/Ralph 장부는 그대로 둡니다. 보호된 비밀 입력과 민감 캡처는 일괄 복사와 정리에서 제외합니다. 소유 작업에서 기존 입력과 캡처를 종료하거나 보존하고 새 입력 발급이 필요한지 판단합니다. 복사 후 바이트와 권한을 검증합니다. 원본 정리 전에 도우미는 이전 후보, 새 상태 루트의 문서와 Git 추적 문서에서 레거시 경로 참조를 확인합니다. 동적으로 생성한 링크나 외부 문서는 승인 전에 사용자가 쓰는 실제 경로에서 별도로 확인합니다. 다른 내용의 파일이 양쪽에 있으면 각 사본을 보존합니다. 중단 이후에는 새 계획으로 일치하는 목적지와 미완료 파일을 확인한 뒤 재개합니다. 원본은 별도의 원본 정리 승인 전까지 보존하며, 기존 참조가 발견되면 정리를 보류합니다. 파일을 일부만 선택하려면 계획과 실행에 같은 `--select <레거시 루트 상대 파일>`을 반복합니다. 기존 레거시 ignore 파일은 확인 목록에 남을 수 있습니다. 휴지통으로 옮긴 worktree 기록은 `~/.tigerkit/worktree-trash/`에서 복원할 수 있습니다. 기존 프로젝트 ignore 규칙과 Artifact Library의 산출물에는 이 절차를 적용하지 않습니다.

레거시 복사와 원본 정리에는 파일 작업을 디렉터리 디스크립터에 묶을 수 있는 호스트가 필요합니다. 이 기능이 없는 호스트에서는 계획을 확인하고 원본을 보존합니다. 중단 후 남은 `.migration-*` 임시 파일은 writer가 종료된 뒤 원본 및 게시된 파일의 identity와 바이트를 확인하고 실행 소유 파일만 정리합니다. 원본 복원이 필요하면 검증된 홈 사본을 보존한 상태에서 비어 있는 원래 목적지로 복사하고 승인 계획에 기록된 원본 권한과 참조를 복원합니다.
