<a id="index-only-commit-steps"></a>
# Index-only 커밋 절차

[코드 변경 실행](code-change.md#index-only-commit)의 선택 조건과 승인을 충족한 index-only 경로에서만 읽습니다.

1. 승인된 PR head를 `RESPONSE_BASE`로 고정합니다. 저장소/PR/브랜치/식별 정보를 새로 읽고 구성 전에 원격 head가 일치하도록 요구합니다. 부모 index를 새로 고치지 않은 채 부모의 HEAD/브랜치, 실제 index 바이트와 추적/미추적 작업 상태를 설치된 `tk-ask-repo` 도우미로 한 번에 기록합니다. 출력의 `digest`를 이후 확인에 씁니다. 도우미는 index를 갱신하지 않고 호출자의 `GIT_INDEX_FILE`을 무시하며, 종료 코드 2(`Blocked`)이면 구성 전에 계획 변경을 위해 중단합니다. 기존 무관한 변경은 그대로 보존하며 승인된 변경만 이 commit의 입력으로 사용합니다.

   ```sh
   python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_snapshot.py snapshot --index-bytes --repo <parent-worktree>
   python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_snapshot.py verify --index-bytes --repo <parent-worktree> --expect <digest>
   ```
2. 쓰기에 필요한 `<state-root>`는 부모 checkout에 대해 해석하고 산출물 경로 안전/소유권 검사를 적용합니다. 경로가 안전하게 확인되지 않으면 `Blocked`를 반환합니다.
   후보 바이트와 처음에는 존재하지 않는 절대 경로 `GIT_INDEX_FILE`에 고유한 실행 소유 `<state-root>/tmp/tk-pr-respond/<run-id>/`를 사용합니다. 변수 범위를 각 index 명령이나 subshell로 한정하고 이후 호출자 환경을 복원합니다. `-u` 없이 `git read-tree "$RESPONSE_BASE"`로 채웁니다. 부모 checkout이 아니라 정확한 해당 Git tree에서 소스 바이트와 파일 모드를 읽습니다. checkout, stage, reset, stash나 브랜치 전환을 하지 않으며 부모의 HEAD, 실제 index 또는 로컬 branch ref를 갱신하지 않습니다.
3. `commit-tree`는 commit hook(Husky/commitlint 포함)을 우회하므로 저장소의 commit 메시지 및 서명 요건을 명시적으로 검증합니다. `RESPONSE_BASE`를 기준으로 검증한 설정/의존성을 사용해 `--stdin-filepath <original-path>` 또는 지원되는 동등한 기능으로 후보 stdin에 저장소 formatter를 실행합니다. 포맷된 바이트를 비교하고 매핑된 변경만 유지합니다. 필수 포맷, 서명이나 다른 hook 의무를 checkout 없이 충족할 수 없으면 workspace 경로를 사용합니다. 무관한 부모 파일에 대해 빌드/테스트를 실행하지 않습니다.
4. `git hash-object -w`로 승인된 후보 바이트만 저장합니다. 정규 저장 blob 형식으로 편집했으면 `--no-filters`를 사용합니다. 작업 형식 바이트에는 `RESPONSE_BASE`를 기준으로 attributes/filters를 검증한 경우에만 `--path=<original-path>`를 사용합니다. 더러운 부모의 attributes를 적용하거나 이미 정규화된 blob을 두 번 clean 처리하지 않습니다. 임시 index를 사용해 `git update-index --cacheinfo <original-mode>,<blob>,<path>`로 항목을 교체합니다.
   `git write-tree`로 tree를 만듭니다. 정확한 name-status, diffstat, 전체 diff와 지적 매핑을 조사하고 기존 독립 검토 프로토콜을 적용합니다. `git commit-tree <tree> -p "$RESPONSE_BASE"`로 commit 하나를 만들기 전에 head 변경을 다시 확인합니다. SHA를 `COMMIT`으로 기록합니다. `RESPONSE_BASE..COMMIT`을 비교하고 push 전과 발행 후에 같은 `digest`로 `verify --index-bytes`를 실행해 부모 상태가 바뀌지 않았는지 검증합니다. 종료 코드가 1(`Stale`)이나 2(`Blocked`)이면 push 전에는 push하지 않고 후보를 보존한 채 계획 변경을 위해 중단합니다. 발행 후에는 부모 상태를 입증할 수 없으므로 `Unverifiable`로 보고합니다. worktree 외부 실행 파일과 허용된 object store 쓰기만 허용합니다.
5. 검토 범위, 조상 관계, 발행과 현재 head 근거에는 무관한 부모의 `HEAD`가 아니라 `COMMIT`을 사용합니다.
   기존의 모든 발행 보호 조건을 다시 확인하고 원격 head가 여전히 `RESPONSE_BASE`와 같아야 합니다. `git push <remote> "${COMMIT}:refs/heads/<approved-branch>"`로 일반 fast-forward만 push합니다. 중괄호는 zsh의 `$C:r` modifier가 refspec을 손상하지 않도록 합니다. force, rebase 또는 변경된 상태의 덮어쓰기를 하지 않습니다. 상태 변경/거절 시에는 승인 없이 새 head를 대상으로 재시도하지 말고 후보를 보존하고 계획 변경을 위해 중단합니다.
6. push 후 정확한 원격 head와 CI 빌드/테스트 결과를 새로 읽습니다. 대기 중인 검사는 `Pending`, 실패한 검사는 `Fail`, 없거나 검증할 수 없는 필수 검증 범위는 `Unverifiable`입니다. 현재 head 빌드/테스트 성공과 기존의 모든 답글/스레드/요약/재검토 의무를 충족한 뒤에만 `Pass`를 주장합니다. 이 경로는 추가 발행 또는 정리 권한을 부여하지 않습니다. 미발행 후보 복구 데이터를 보존합니다. 성공 후에는 소유한 임시 파일만 제거합니다.
