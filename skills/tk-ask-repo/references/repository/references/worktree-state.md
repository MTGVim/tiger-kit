# Worktree 상태 경로

TigerKit이 Git worktree에 귀속된 파일을 읽거나 쓰는 분기에서 적용합니다. `<state-root>`는 현재 작업의 Git worktree에 대해 도우미가 출력한 절대 경로입니다. 상위 작업이 다른 검증자나 자식에게 파일을 전달할 때는 원래 worktree, 정확한 파일 절대 경로, 작업 식별 정보를 함께 전달합니다.

## 설치된 도우미와 읽기·쓰기

의존성 검사에서 확인한 설치 디렉터리의 `tk-ask-repo/scripts/worktree_state.py`를 사용합니다. 소유 스킬이 없거나 식별이 다르면 해당 경로가 필요한 분기를 중단하고 설치된 `tk-ask-repo`의 상태를 확인합니다.

```sh
python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_state.py resolve --repo /absolute/worktree
python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_state.py create --repo /absolute/worktree --scope evidence
```

- `resolve`는 읽기 전용입니다. 반환한 경로가 아직 없으면 저장된 상태가 없는 것으로 다룹니다. 경로 확인에 실패하면 원인을 보고합니다.
- `create`는 승인된 파일 쓰기가 실제로 필요한 경우에만 사용합니다. `--scope`에는 `SEED.md`, `handoffs`, `evidence`처럼 쓸 경로의 첫 구성 요소를 지정합니다. `create`는 상태 루트, Git 제외 설정과 식별 메타데이터를 준비하고 이미 존재하는 scope 항목을 검사합니다. scope 항목은 해당 작업이 준비합니다. 일반 상태 경로는 작업 디렉터리의 권한 정책을 따릅니다. 파일 종류, 소유권과 심볼릭 링크 여부를 확인합니다. 사용자에게는 생성과 확인을 마친 실제 파일의 절대 경로를 전달합니다.
- 쓰기·삭제 전에 상태 루트의 `.worktree-write.lock` 디렉터리를 배타 생성하고, 획득 후 같은 `--scope`로 `resolve`를 실행해 worktree 식별과 상태 경로를 재확인합니다. 현재 실행의 변경과 결과 확인을 마친 뒤 획득할 때의 동일한 빈 lock만 `rmdir`로 해제합니다. 충돌이나 중단 후 남은 lock이 있으면 `Blocked`로 보고합니다. 관리 작업의 OS 잠금은 실행 종료 시 해제됩니다. 중단 후 남은 디렉터리 잠금은 해당 worktree의 writer를 먼저 멈추고 잠금 소유자가 없음을 확인한 뒤 정확한 잠금 경로를 복구합니다. Seed writer는 공통 lock 안에서 [Seed 전용 lock](../../../../tk-develop/references/seed-files.md)도 획득합니다.
- 작업별 비밀 기록은 디렉터리 `0700`, 파일 `0600`을 유지합니다. 현재 저장소, worktree, 실행, 환경, origin, 계정 범위와 소비 후 삭제는 인증 계약을 따릅니다.
- 승인된 실행에 비밀 입력 디렉터리가 필요하면 설치된 도우미에 `secret-dir --repo <절대-worktree> --run-id <실행-ID>`를 전달합니다. 도우미는 공통 writer lock을 잡고 `secret-input/<실행-ID>/`을 준비하거나 확인합니다. 다른 사용자가 상태 루트에 쓸 수 있으면 비밀 입력을 준비하지 않습니다. 비밀 경로의 이름, 현재 사용자 소유, 심볼릭 링크 여부, POSIX 모드 `0700`과 `input.json`의 Git 제외를 검사하고 디렉터리 절대 경로만 출력합니다. 입력 파일 생성과 검증은 호출한 업무가 같은 lock 계약에 따라 수행합니다.
- `direct/no-Seed`와 진단 전용 분기는 Seed 파일이나 Seed 전용 lock에 접근하지 않습니다. 임시 파일이나 실행 근거가 필요한 경우에만 각각 `--scope tmp` 또는 `--scope evidence`로 준비합니다. 읽기 전용 동작은 어떤 상태 디렉터리도 만들지 않습니다.

<a id="yolo-report"></a>
## 세션 보고서 저장

메인 세션에서만 [실행 보고서 작성 기준](../../../../tk-writing/references/cli-arguments.md#yolo-report)에 맞춘 이번 요청의 `## ` 절 하나를 UTF-8 표준 입력으로 전달합니다. 세션과 요청 ID는 영문자나 숫자로 시작하는 영문자·숫자·밑줄·하이픈 1~128자입니다. 이 형식에 맞지 않는 호스트 ID는 원본 전체의 SHA-256 소문자 16진수로 변환합니다. 기존 파일 내용이나 내부 식별 주석은 입력에 포함하지 않습니다.

처음 확인한 Git 여부와 기준 디렉터리의 실제 절대 경로를 세션에서 유지합니다. Git 안에서는 `resolve --repo <작업-위치> --scope yolo`가 반환한 상태 루트의 부모를 `--repo`에 지정합니다. Git 밖에서는 `session-resolve --cwd <작업-위치>`로 확인한 상태 루트의 부모를 `--cwd`에 지정합니다. 작업 폴더가 달라져도 최초 인자를 재사용합니다.

```sh
python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_state.py yolo-report --repo <최초-worktree-최상위> --session <메인-세션-ID> --request <요청-ID>
```

도우미는 Git 안에서는 최초 worktree의 `yolo` 범위, Git 밖에서는 최초 작업 디렉터리의 상태 루트를 사용합니다. 공통 쓰기 잠금 안에서 위치와 소유권을 재확인하고 `yolo/<session-id>/REPORT.md`에 이전 내용을 보존해 이번 절을 추가합니다. 추가 후 내용을 다시 읽어 확인하고 절대 경로를 출력합니다. 이 명령에 별도로 잠금을 걸지 않습니다.

같은 요청 ID와 본문으로 재시도하면 기존 경로를 반환합니다. 같은 ID의 내용이 다르거나 파일 식별·경로·잠금이 충돌하면 기존 기록을 보존하고 실패합니다. 이전 스킬별 실행 보고서는 그대로 둡니다.

## Worktree 식별과 기록 보존

Git의 실제 worktree 최상위에서 `.tigerkit/`을 상태 루트로 사용합니다. 처음 쓰기 전에 추적 파일이 있는지 확인합니다. 새 `.tigerkit/.gitignore`에는 `*` 한 줄을 씁니다. 기존 제외 규칙이 이미 모두 제외하면 그대로 씁니다. 추적 파일, 충돌하는 제외 규칙 또는 안전하지 않은 경로를 발견하면 대상 경로를 보고합니다. 저장소 루트의 `.gitignore`는 그대로 둡니다.

작업 공간 안의 새 인계, Seed, 임시 파일, 근거는 작업 공간과 수명을 같이합니다. 작업 공간 삭제 뒤에 필요한 자료는 사전에 승인된 목적지에 보관합니다. 등록된 산출물과 목록은 [통합 라이브러리](../../../../tk-artifacts/references/library.md)에서 관리합니다.

## Git 외부 세션 기록

Git 저장소 밖에서는 `session-resolve --cwd <절대 cwd>`와 `session-create --cwd <절대 cwd>`가 지정한 작업 디렉터리의 `.tigerkit/`을 사용합니다. 새 회고도 `retro_state.py prepare --cwd <절대 cwd>`가 작업 디렉터리의 `.tigerkit/retro/`에 준비합니다. Git 안에서는 실제 worktree 최상위를 사용합니다. 회고를 만들 때는 전역 보관 자료를 정리하지 않습니다.

## 기존 전역 자료와 정리

기존 `~/.tigerkit/worktrees/`, `~/.tigerkit/sessions/`, `~/.tigerkit/retro/` 자료는 명시한 경로에서 열 수 있습니다. 이전이나 정리는 정확한 대상과 별도 승인을 확인한 뒤에만 수행합니다. 기존 세션은 `worktree_state.py session-inventory`로 읽기 전용으로 확인합니다. 회고는 [tk-retro](../../../../tk-retro/SKILL.md)의 전역 회고 정리 절차를 따릅니다. 세션 기록 중 사용자가 정리를 요청한 경로는 `session-cleanup-plan <key> [<key> ...]`의 원본 경로와 대조하고, 별도 승인 뒤 같은 키와 토큰으로 `session-cleanup-apply <key> [<key> ...] --approve <token>`을 실행해 휴지통으로 옮깁니다. 회고는 사용자가 승인한 절대 경로 하나를 `retro_state.py cleanup --run <절대 경로>`에 전달합니다. 도우미는 같은 경로의 적격 여부를 다시 확인합니다. 아래 레거시 이전 도구는 로컬 상태가 이미 활성화된 작업 디렉터리를 보호합니다.

실행 전에 설치된 관련 소비 스킬을 같은 새 판본으로 맞추고 구 판본의 writer를 종료합니다. 구 writer는 새 lock에 협조하지 않습니다. 활성 writer, lock이나 파일 충돌이 확인되면 데이터를 보존합니다.

| 사용자 호출 | 읽기 전용 준비 | 승인된 실행 |
| --- | --- | --- |
| 레거시 상태 이전 | `migrate-plan --repo <worktree>`로 원본, 목적지, 크기, 제외 및 충돌 확인 | `migrate-apply --repo <worktree> --approve <token>`으로 복사 |
| 복사된 레거시 원본 정리 | `legacy-cleanup-plan --repo <worktree>`로 복사가 확인된 원본 목록 조회 | `legacy-cleanup-apply --repo <worktree> --approve <token>`으로 그 원본만 정리 |
| 이전 전역 상태 정리 | `inventory`로 상태 확인 후 선택한 키에 대해 `cleanup-plan <key> [<key> ...]` 조회 | `cleanup-apply <key> [<key> ...] --approve <token>`으로 휴지통 이동 |
| 휴지통의 상태 복원 | `restore-plan <key>`로 휴지통의 기록과 복원 목적지 확인 | `restore-apply <key> --approve <token>`으로 복원 |

적용 전에 [공통 질문 정본](../../../../tk-questioning/references/questions.md)을 따라 계획의 정확한 경로와 변경을 보여주고 사용자 승인을 받습니다. 토큰은 해당 계획과 선택 대상을 고정하기 위한 값입니다. 계획이 바뀌면 이전 토큰을 사용하지 않습니다. 현재 작업, 등록된 worktree, 경로 이동·재연결 의심, 파일 또는 Git 상태를 확인하지 못한 기록과 활성 writer는 보호합니다. 삭제된 worktree의 기록도 기본 보존하며, 후보에는 절대 경로와 마지막으로 기록한 사용 시각, 크기, 인계·Seed 등 중요한 기록의 존재 여부를 표시합니다.

이전 대상은 확인된 TigerKit 관리 파일입니다. 추적 파일, 소유권이 불명확한 파일, 링크와 구 Goal/Ralph 장부는 그대로 둡니다. 보호된 비밀 입력과 민감 캡처는 일괄 복사와 정리에서 제외합니다. 소유 작업에서 기존 입력과 캡처를 종료하거나 보존하고 새 입력 발급이 필요한지 판단합니다. 복사 후 바이트와 권한을 검증합니다. 원본 정리 전에 도우미는 이전 후보, 새 상태 루트의 문서와 Git 추적 문서에서 레거시 경로 참조를 확인합니다. 동적으로 생성한 링크나 외부 문서는 승인 전에 사용자가 쓰는 실제 경로에서 별도로 확인합니다. 다른 내용의 파일이 양쪽에 있으면 각 사본을 보존합니다. 중단 이후에는 새 계획으로 일치하는 목적지와 미완료 파일을 확인한 뒤 재개합니다. 원본은 별도의 원본 정리 승인 전까지 보존하며, 기존 참조가 발견되면 정리를 보류합니다. 파일을 일부만 선택하려면 계획과 실행에 같은 `--select <레거시 루트 상대 파일>`을 반복합니다. 기존 레거시 ignore 파일은 확인 목록에 남을 수 있습니다. 휴지통으로 옮긴 worktree 기록은 `~/.tigerkit/worktree-trash/`에서 복원할 수 있습니다. 기존 프로젝트 ignore 규칙과 Artifact Library의 산출물에는 이 절차를 적용하지 않습니다.

레거시 복사와 원본 정리에는 파일 작업을 디렉터리 디스크립터에 묶을 수 있는 호스트가 필요합니다. 이 기능이 없는 호스트에서는 계획을 확인하고 원본을 보존합니다. 중단 후 남은 `.migration-*` 임시 파일은 writer가 종료된 뒤 원본 및 게시된 파일의 identity와 바이트를 확인하고 실행 소유 파일만 정리합니다. 원본 복원이 필요하면 검증된 홈 사본을 보존한 상태에서 비어 있는 원래 목적지로 복사하고 승인 계획에 기록된 원본 권한과 참조를 복원합니다.
