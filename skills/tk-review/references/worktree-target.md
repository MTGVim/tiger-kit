# worktree 지문

커밋하지 않은 변경이 있는 현재 worktree를 리뷰할 때 읽습니다. 커밋 범위나 PR만 리뷰하면 필요하지 않습니다.

worktree는 초기 상태·경로 집합과 내용 지문을 메모리에 고정하고 판정 직전에 모두 다시 읽습니다. 경로나 내용이 달라지면 `Unverifiable`입니다. 충돌·dirty submodule 등으로 대상이 모호하거나 범위 내 untracked 경로를 포함해 전부 읽지 못해도 같은 판정을 내립니다.

지문 고정과 재확인은 설치된 도우미로 한 번씩 수행합니다. 도우미는 파일을 쓰지 않고 index도 갱신하지 않습니다. 기준 `HEAD`·브랜치, 상태 목록, staged diff, 바뀐 tracked 파일과 무시되지 않은 모든 untracked 파일의 내용을 `digest` 하나로 묶습니다. 출력의 `digest`를 기억해 판정 직전 `verify`에 넘깁니다.

```sh
python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_snapshot.py snapshot --repo <worktree>
python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_snapshot.py verify --repo <worktree> --expect <digest>
```

종료 코드 0은 `Snapshot` 또는 `Fresh`, 1은 `Stale`, 2는 `Blocked`(진행 중인 Git 작업, 충돌, dirty submodule, 중첩 저장소처럼 읽을 수 없는 경로, Git 오류)입니다. `Stale`과 `Blocked`는 `Unverifiable`로 판정합니다. 범위 밖 untracked 파일의 변경도 `Stale`로 셉니다. 실제 diff와 untracked 내용은 리뷰에서 직접 읽습니다.
