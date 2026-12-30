<a id="sdd-artifact-transport"></a>
# SDD 산출물 전달

자식에게 전달할 자료의 형식을 선택하거나 파일 기반 자료를 준비·복구할 때 읽습니다.


짧은 목표·승인 범위·전역 제약·AC·판정은 직접 호스트 payload와 자식 반환값으로 전달합니다. 큰 diff·테스트 로그·조사 원문은 담당 자식이 직접 읽을 수 있는 파일로 전달합니다. 가능하면 명령 출력을 곧바로 파일에 저장해 컨트롤러의 원문 재작성 대신 경로로 전달합니다. 작은 메시지는 직접 전달합니다. 컨트롤러는 계약 충돌·결과 모순·구체적인 위험 판단과 최종 통합에 필요한 부분을 집중 조회하며, 전달만을 위한 전체 읽기를 반복하지 않습니다.

파일 전달에는 평면적인 `<state-root>/sdd-tmp/`를 사용합니다. 처음 쓰기 전에 [산출물 경로](../../tk-ask-repo/references/output-paths.md)에 따라 현재 worktree에 귀속된 실행 소유 경로를 확인합니다. 필요한 파일이 안전하게 쓰일 수 없거나 자식에게 보이지 않으면 디스패치 전에 `Blocked | Unverifiable`을 반환합니다.

실행별 또는 계획별 계층을 만들지 않습니다. 작업 식별자(있는 경우 Seed·`Unit`)와 범위를 포함한 고유 파일명을 사용합니다. 저장소·작업·정확한 revision/변경 범위와 자식 환경에서 접근 가능한 경로를 브리프에 결합합니다. 미커밋 변경은 HEAD만으로 식별하지 않습니다. 설치된 `tk-ask-repo` 도우미의 `snapshot`을 한 번 실행해 HEAD·브랜치·상태와 staged·unstaged diff, 무시되지 않은 모든 untracked 내용을 묶은 `digest`를 브리프에 결합합니다. 자식이 읽는 동안 원본을 그대로 보존합니다. 컨트롤러는 읽기만 하는 자식의 판정을 채택하기 전에 같은 `digest`로 `verify`를 실행합니다.

```sh
python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_snapshot.py snapshot --repo <worktree>
python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_snapshot.py verify --repo <worktree> --expect <digest>
```

`snapshot`이 종료 코드 2(`Blocked`: 진행 중인 Git 작업, 충돌, dirty submodule, 중첩 저장소처럼 읽을 수 없는 경로)를 반환하면 디스패치 전에 `Blocked | Unverifiable`을 반환합니다. `verify`가 1(`Stale`)이나 2를 반환하면 그 자식 판정을 `Unverifiable`로 다룹니다. 범위 밖 untracked 파일의 변경도 `Stale`로 셉니다.

자식은 [diff 파일 분할 읽기](../../tk-review/references/diff-file-reading.md) 기준으로 필요한 전체 근거를 확인합니다. 경로 접근 실패·잘림·revision/범위 불일치는 성공이 아닙니다. 원본을 보존하고 권한 안에서 누락된 부분을 충실하게 분할 전달하거나 같은 후보의 접근 가능한 묶음으로 복구합니다. 확인하지 못한 범위는 `Unverifiable`로 남깁니다. 파일 전달은 검토 범위를 줄이거나 새 접근 권한을 부여하지 않습니다.

반환은 완료/부분 상태, 중요한 변경·이탈, 검증 요약, 전체 근거 위치, 띄운 개발 서버의 run ID나 PID·주소와 종료 여부, 미해결 사항을 중심으로 짧게 구성합니다. 큰 원문은 근거 경로로 분리하되 실패·불확실성이나 보고할 결함 수를 제한하지 않습니다. 담당 복구·정리 조건을 충족한 뒤 실행 소유 파일만 정리합니다. 산출물에 비밀을 넣지 않습니다.

