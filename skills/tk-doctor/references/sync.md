# 전체 동기화

`tk-doctor sync [dry-run] [full] [force]`는 현재 전역 스킬을 갱신하고 설치된 TigerKit 스킬에 필요한 도구를 갖춥니다. 명시적인 sync 호출은 이 단계의 실행 승인입니다. `full`은 사용자 소유 sync.d 실행도 승인합니다. 부분 설치나 프로젝트 설치는 기존 범위를 유지합니다.

패키지 루트에서 `python3 scripts/sync.py [--dry-run] [--full] [-f]`를 실행합니다. `dry-run`은 `--dry-run`, `full`은 `--full`, `force`는 `-f`로 넘깁니다. 미리보기는 현재 로컬 설치를 기준으로 대상을 보여 주고, 설치·갱신·데몬 시작·파일 쓰기 없이 끝납니다. 이전 Doctor로 동기화해 이 버전을 받았다면 새 Doctor에서 sync를 한 번 더 실행해 필수 도구를 맞춥니다.

최신 설치기 계약은 [planner CLI](planner-cli.md)를 따릅니다. 원격 HEAD와 대상 스킬이 마지막 성공값과 같으면 TigerKit 재설치를 생략합니다. `-f`는 강제 재설치합니다. 전역 설치에서 카탈로그와 설치 기록으로 TigerKit 출처를 확인한 스킬에 `--copy -y`를 사용합니다. ref가 지정된 스킬은 설치기의 기존 갱신 경로를 따릅니다. 이후 `npx skills update -g`, GitHub CLI 확장 동기화, 설치된 Cua Driver 갱신, 공통 지침과 위임 규칙·프로필 갱신, 의존성·구문 검사, Open Artifacts 동기화를 수행합니다. 단계별 상태는 `~/.config/tiger-kit/sync-history.jsonl`에 기록합니다.

`tk-pr-media` 또는 `tk-pr-open`이 동기화 대상이면 각각 `gh attach` 또는 `gh stack`을 확인하고 누락된 확장을 설치합니다. 출처는 각 스킬의 `references/gh-attach.md`와 `references/split-to-stack.md`를 따릅니다. `gh attach`는 검토된 릴리스 태그가 지정된 커밋으로 해석될 때만 고정 설치합니다. 기존 `gh attach`는 갱신 대상에서 제외합니다. 출처와 태그를 대조하고, 다른 설치는 오류로 보고합니다. 기존 설치의 고정 여부는 GitHub CLI 목록에 표시되지 않습니다.

PATH에 `cua-driver`가 있으면 sync를 호출할 때 공식 `cua-driver update --apply`를 한 번 실행하고 버전을 확인합니다. 기존 정기 예약 상태와 관계없이 갱신하며, 예약 및 에이전트 연결 설정을 유지합니다. 공식 설치기가 갱신 중 기존 데몬을 종료할 수 있습니다. sync는 전후 상태를 조회하고, 갱신 전후에 계속 정지 상태였던 경우를 제외하고, 갱신 후 데몬이 정지했거나 상태를 확인할 수 없으면 경고합니다. 갱신에 실패해도 확인한 버전과 데몬 상태를 표시합니다. 실행 파일이 없다면 이 단계를 건너뜁니다.

`tk-artifacts`가 동기화 대상이면 PATH의 Open Artifacts CLI를 확인합니다. CLI가 누락되면 공식 npm 패키지 `@openartifactsai/cli`를 설치합니다. 현재 전역 npm이 관리하는 사본은 갱신하고, 다른 배포본은 현재 설치를 유지합니다. 이후 PATH에서 찾은 실행 파일의 버전을 확인합니다. 동기화의 `check --python-syntax`는 선택된 TigerKit 스킬과 의존성의 Python 구문을 소스를 실행하거나 바이트코드를 생성하지 않고 검사합니다.

`open-artifacts-daemon`은 상태를 조회하고 정지된 데몬을 시작한 뒤 다시 확인합니다. 상태 응답에 버전, 등록 세션이나 연결 어댑터 목록이 있으면 CLI와의 버전 일치 여부와 각 목록의 개수를 표시합니다. 실행 중인 데몬의 버전이 다르면 경고하고, 등록 세션을 끝낸 뒤 재시작할 방법을 안내합니다.

사용 목적에 맞춰 [공식 도구 설명](https://open-artifacts.ai/docs/integrating/tools/)과 해당 환경의 공식 연동 README를 확인합니다.

- `tk-artifacts`의 정적 산출물 등록에는 공식 CLI와 로컬 데몬을 사용합니다.
- 에이전트에서 Open Artifacts 도구를 직접 호출하려면 해당 에이전트가 지원하는 MCP 또는 플러그인 연동을 확인합니다.
- Orca 탭에서 산출물을 열고 댓글을 에이전트에 전달하려면 [공식 Orca 플러그인 README](https://github.com/openartifactsai/open-artifacts-orca#readme)를 확인합니다.

동기화 대상에 `tk-artifacts`가 있으면 `open-artifacts-integrations:<host>` 단계에서 선택 연동을 읽기 전용으로 조회합니다. Codex는 공식 플러그인 목록과 독립 MCP 목록을 조회합니다. 공식 플러그인이 있으면 설치본의 훅과 MCP 선언도 확인합니다. 훅 승인 상태는 Codex의 `/hooks`에서 확인합니다. [공식 Codex README](https://github.com/openartifactsai/open-artifacts-codex#readme)

Orca는 현재 Mac 또는 로컬 호스트의 플러그인과 MCP 레지스트리를 조회합니다. 에이전트 훅은 해당 에이전트 환경에서 확인합니다. 그 외 호스트에서 자동 조회를 지원하지 않으면 [공식 호스트별 README](https://github.com/openartifactsai/open-artifacts/tree/main/plugins#readme)를 확인합니다.

동일한 PATH 실행 파일이 0.25.1 이상이면 `open-artifacts-agents`에서 `open-artifacts agents list --json`을 최대 5초간 실행합니다. `apps[].plugin`이 확인한 상태, 버전과 출처를 기록합니다. 확인된 managed, directory, git, npm, copy 중 둘 이상이 관찰될 때 출처 차이를 표시합니다. CLI의 자체 설치 출처와 미확인 플러그인 출처는 집계에서 제외합니다. 구버전은 건너뜀, 명령 또는 JSON 조회 오류는 실패, 누락·오래된 플러그인 정보와 확인된 출처 차이는 경고로 기록합니다. 경고만으로 sync가 실패하지 않습니다.

갱신 대상과 Open Artifacts의 호스트 ID가 확인되면 사용자가 일반 터미널에서 `open-artifacts agents update <host>`를 실행합니다. 도구가 외부 출처의 설치본 교체를 요구하고 사용자가 교체를 원할 때만 해당 명령에 `--replace`를 추가합니다. Orca에 플러그인 승인 대기가 표시되면 Orca에서 해당 플러그인을 확인하고 승인합니다.

설치본 선언과 MCP 등록은 세션에서 훅이 발화하거나 MCP가 연결됐다는 근거와 구별합니다. 목록을 읽을 수 없으면 조회 불가로 기록합니다. 선택 연동의 상태는 참고용으로 기록합니다. 선택 연동 단계는 상태를 조회합니다.

sync.d는 사용자 소유의 실행 가능한 일반 파일만 이름순으로 실행합니다. 코드 그래프·세션 기록 등 개인 환경 도구는 여기에 둡니다. 링크나 비소유 파일은 실행하지 않습니다. 사용자 스크립트의 원시 출력·비밀은 기록에 저장하지 않습니다. route-mode의 자동 적용이 입증되지 않은 호스트는 건너뛰고 미검증으로 표시합니다.

## 신규·삭제 스킬 선택

`skills update -g`는 `--discover`와 `--prune` 없이 실행합니다. update 출력의 신규 스킬 안내 및 deleted upstream 경고를 수집하고, 같은 출처의 전역 lock(`~/.agents/.skill-lock.json`) 항목과 `npx skills add <저장소> --list --json`의 전체 목록을 대조합니다. 설치기가 `--list --json` 조합을 지원하지 않으면 `--list`에서 전체 항목 수와 이름을 대조합니다. 축약된 미리보기만으로 후보를 만들지 않습니다. 출처·ref·목록 형식이 모호하거나 조회에 실패하면 `unresolved`로 남기고 읽기 전용 `--list`로 확인하며 추측하지 않습니다. 후보는 실행 기록과 마지막 JSON의 `pending-add`, `pending-remove`에 남깁니다.

sync 종료 후 tk-doctor는 [공통 질문 정본](questioning/references/questions.md)을 다시 읽고 저장소별 다중 선택으로 추가·제거할 이름을 묻습니다. 기본 선택은 없음입니다. 같은 이름의 다른 출처, 기존 호출 대상, 로컬 수정·의존성 및 현재 설치 대상 호스트를 대조합니다. 신규 외부 스킬은 기존 vet·설치 승인 경계를 유지합니다. 정확히 승인한 대상만 `npx skills add <저장소> --skill <이름...> -g --copy`(기록된 ref와 승인된 agent 범위 유지) 또는 `npx skills remove -g -y <이름...>`로 실행합니다. 제거 직전 lock 출처와 이름을 재확인하고 필요한 백업을 보존합니다. 선택하지 않은 항목은 유지하며 실행 후 실제 lock과 설치 상태를 확인합니다. 전역 --prune은 portable installed-content hash 부재로 건너뛸 수 있으므로 대체하지 않습니다.

route-mode는 관리 블록 재적용과 Codex 티어 파일 갱신을 별도 단계로 기록합니다. TigerKit이 Codex 전역에 설치돼 있으면 `tier-light`, `tier-standard`, `tier-top` 프로필을 확인합니다. Codex App Server의 전체 `model/list`에서 모델과 effort가 확인된 누락 프로필을 생성합니다. 기존 프로필의 두 키는 위임 규칙 관리 블록이 활성화된 경우에만 원본을 백업한 뒤 갱신합니다. 변경 대상에 소유자 쓰기 권한이 없거나 macOS 확장 ACL이 있으면 원본을 보존하고 실패로 기록합니다. macOS 확장 속성은 임시 파일에 복사한 뒤 이름과 값이 일치할 때만 원본을 교체합니다. 복사나 확인에 실패하면 원본을 보존하고 실패로 기록합니다. 별도 `CODEX_HOME`은 건너뜁니다. 모델 지원을 확인할 수 없거나 소유권·쓰기 권한 검사를 통과하지 못하면 경로와 이유를 보고합니다. 그룹 또는 다른 사용자가 쓸 수 있는 설정 디렉터리는 권한을 확인한 뒤 다시 sync를 실행합니다. 파일을 갱신한 뒤 실제 위임에 반영됐는지는 새 세션에서 확인합니다.
