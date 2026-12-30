# 발행 전 로컬 커밋

같은 세션에서 이미 구현·검증한 관련 미커밋 변경만 있을 때 읽습니다. 현재 저장소·브랜치·부모 `HEAD`, staged/unstaged/untracked 전체 경로와 diff를 조사하여 작업 소유권과 기존 검증의 대응을 입증합니다. rename·삭제·새 파일·파일 모드도 범위에 포함합니다. 무관한 변경, 미해결 충돌이나 진행 중인 merge/rebase 등 Git 작업이 있으면 `Blocked`로 보존하고 구현 담당자에게 반환합니다. 아직 필요한 구현·검증이 남아 있으면 이 분기에서 대신 수행하지 않습니다.

승인 자료에 `로컬 커밋` 행동으로 정확한 경로 목록·전체 후보 diff·부모 `HEAD`·커밋 메시지·검증 근거를 제시합니다. 같은 작업에서 요청한 구현 범위에 속하는 가역적 로컬 커밋은 작업 소유권과 검증을 확인하고 한 줄로 알린 뒤 진행합니다. 사용자 소유 변경이나 별도 승인이 필요한 커밋은 해당 권한을 먼저 확인합니다. PR 호출만으로 무관한 변경을 포함하지 않습니다. 원격 발행의 최종 확인은 실제 커밋 결과를 얻은 뒤에 받으므로, 이 단계의 승인을 원격 쓰기에 사용하지 않습니다.

승인 뒤 stage하기 전에 저장소·브랜치·부모 `HEAD`와 경로별 현재 내용·전체 작업 상태가 승인 자료와 같고 진행 중인 Git 작업이 없음을 다시 확인합니다. 불일치하면 변경하지 않고 보류합니다. 이 대조는 설치된 도우미로 합니다. 승인 자료에 넣을 후보 diff를 읽은 직후 `snapshot`의 `digest`를 자료에 적고, stage 직전에 `verify`로 확인합니다. stage하면 staged diff가 바뀌어 `Stale`이 되므로 커밋 직전 재확인에는 `verify`를 쓰지 않습니다. 종료 코드 0(`Fresh`)일 때만 계속하고, 1(`Stale`)이나 2(`Blocked`: 진행 중인 Git 작업, 충돌, dirty submodule, 읽을 수 없는 경로)이면 보류합니다. 도우미는 index와 파일을 쓰지 않으며, 경로 목록과 diff가 승인한 후보와 같은지는 직접 대조합니다.

```sh
python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_snapshot.py snapshot --repo <worktree>
python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_snapshot.py verify --repo <worktree> --expect <digest>
```

전체 stage나 `commit -a` 대신 승인된 정확한 경로만 stage합니다. staged 전체 경로·diff가 승인된 후보와 같고 검증 근거가 그 전체 후보를 다룸을 확인한 뒤 `git write-tree`로 예상 tree를 고정합니다. 커밋 직전에도 저장소·브랜치·부모 `HEAD`가 승인 값 그대로인지 재확인하고, 불일치하면 stage 결과를 보존한 채 보류합니다. 일치할 때만 저장소의 정상 commit·hook·서명 절차로 커밋 하나를 만듭니다. hook·서명 요건을 끄거나 우회하지 않습니다.

커밋 뒤 실제 부모·메시지·변경 경로·head/tree가 승인 내용과 고정한 tree에 맞는지, 추적·미추적·staged 상태에 예상하지 못한 변경이 없는지 확인합니다. hook이 후보를 수정했거나 실패·불확실성이 있으면 원격 쓰기를 보류하고 실제 결과를 보존합니다. 자동 amend·reset이나 구현 수정으로 맞추지 않습니다. 성공하면 승인 자료에 실제 head/tree를 기록하고 그 commit을 입력으로 사전 점검·검토 대상 대조·최종 발행 확인을 계속합니다. 예상 SHA를 최종 head로 미리 확정하지 않습니다.
