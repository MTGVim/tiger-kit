# 전체 동기화

`tk-doctor sync [--full] [-f]`는 현재 전역 설치를 갱신합니다. 명시적 호출은 기본 단계의 승인이고 --full은 사용자 소유 sync.d 실행 승인입니다. 부분 설치나 프로젝트 설치를 전역 설치로 확대하지 않습니다.

패키지 루트에서 `python3 scripts/sync.py [--full] [-f]`를 실행합니다. 셸 래퍼는 실제 설치 경로를 지정한 한 줄 호출이면 충분합니다. 최신 설치기 계약은 [planner CLI](planner-cli.md)를 따릅니다. 원격 HEAD가 마지막 성공값과 같으면 TigerKit 재설치를 생략하며 -f는 강제 재설치합니다. 기존 전역 컬렉션에서 TigerKit 출처로 확인된 스킬을 대상으로 --copy -y를 사용합니다.

순서: TigerKit 재설치 → npx skills update -g → gh extension upgrade --all 및 출처·핀 점검 → 공통 지침 갱신 → route-mode 실효값 재적용 → 선택한 TigerKit 의존성 및 Python 구문 검사 → Open Artifacts CLI, 데몬 및 선택 연동 점검 → --full일 때 sync.d 실행. 단계별 성공·경고·실패·건너뜀을 집계하고 ~/.config/tiger-kit/sync-history.jsonl에 기록합니다. gh 확장 기준은 tk-pr-media/references/gh-attach.md 및 tk-pr-open/references/split-to-stack.md에서 읽으며 불일치는 자동 수정하지 않습니다. 공통 도구는 TigerKit 스킬이 이름을 들어 요구하는 도구로 한정합니다.

`open-artifacts-check` 단계는 동기화 대상에 `tk-artifacts`가 있는 경우, 현재 PATH의 CLI를 찾아 `open-artifacts --version`을 최대 5초간 실행합니다. 누락되거나 버전 확인에 실패하면 별도 실패 상태와 다음 조치를 기록합니다. CLI 설치는 별도로 진행합니다. 동기화의 `check --python-syntax`는 선택된 TigerKit 스킬과 의존성의 Python 구문을 소스를 실행하거나 바이트코드를 생성하지 않고 검사합니다.

CLI 확인에 성공하면 `open-artifacts-daemon` 단계에서 `open-artifacts daemon status`를 최대 5초간 실행합니다. CLI가 반환한 실행 중과 정지 상태는 모두 조회 성공으로 기록하며, 명령 실패나 해석할 수 없는 응답은 조회 오류로 기록합니다. 데몬이 실행 중이면 상태 응답의 버전을 표시하고 CLI와 비교합니다. 같은 응답에 등록 세션과 연결 어댑터 목록이 있으면 각각 개수를 표시합니다. 버전이 응답에 없거나 형식이 다르면 조회 불가로 기록합니다.

사용 목적에 맞춰 [공식 도구 설명](https://open-artifacts.ai/docs/integrating/tools/)과 해당 환경의 공식 연동 README를 확인합니다.

- `tk-artifacts`의 정적 산출물 등록에는 공식 CLI와 로컬 데몬을 사용합니다.
- 에이전트에서 Open Artifacts 도구를 직접 호출하려면 해당 에이전트가 지원하는 MCP 또는 플러그인 연동을 확인합니다.
- Orca 탭에서 산출물을 열고 댓글을 에이전트에 전달하려면 [공식 Orca 플러그인 README](https://github.com/openartifactsai/open-artifacts-orca#readme)를 확인합니다.

동기화 대상에 `tk-artifacts`가 있으면 `open-artifacts-integrations:<host>` 단계에서 선택 연동을 읽기 전용으로 조회합니다. Codex는 공식 플러그인 목록과 독립 MCP 목록을 조회합니다. 공식 플러그인이 있으면 설치본의 훅과 MCP 선언도 확인합니다. 훅 승인 상태는 Codex의 `/hooks`에서 확인합니다. [공식 Codex README](https://github.com/openartifactsai/open-artifacts-codex#readme)

Orca는 현재 Mac 또는 로컬 호스트의 플러그인과 MCP 레지스트리를 조회합니다. 에이전트 훅은 해당 에이전트 환경에서 확인합니다. 그 외 호스트에서 자동 조회를 지원하지 않으면 [공식 호스트별 README](https://github.com/openartifactsai/open-artifacts/tree/main/plugins#readme)를 확인합니다.

동일한 PATH 실행 파일이 0.25.1 이상이면 `open-artifacts-agents`에서 `open-artifacts agents list --json`을 최대 5초간 실행합니다. `apps[].plugin`이 확인한 상태, 버전과 출처를 기록합니다. 확인된 managed, directory, git, npm, copy 중 둘 이상이 관찰될 때 출처 차이를 표시합니다. CLI의 자체 설치 출처와 미확인 플러그인 출처는 집계에서 제외합니다. 구버전은 건너뜀, 명령 또는 JSON 조회 오류는 실패, 누락·오래된 플러그인 정보와 확인된 출처 차이는 경고로 기록합니다. 경고만으로 sync가 실패하지 않습니다.

갱신 대상과 Open Artifacts의 호스트 ID가 확인되면 사용자가 일반 터미널에서 `open-artifacts agents update <host>`를 실행합니다. 도구가 외부 출처의 설치본 교체를 요구하고 사용자가 교체를 원할 때만 해당 명령에 `--replace`를 추가합니다. Orca에 플러그인 승인 대기가 표시되면 Orca에서 해당 플러그인을 확인하고 승인합니다. 구버전에서 데몬을 시작해야 하는 경우 사용자가 일반 터미널에서 `open-artifacts daemon ensure`를 시도한 뒤 상태를 다시 조회할 수 있습니다. sync의 데몬 단계는 상태만 조회합니다.

설치본 선언과 MCP 등록은 세션에서 훅이 발화하거나 MCP가 연결됐다는 근거와 구별합니다. 목록을 읽을 수 없으면 조회 불가로 기록합니다. 선택 연동의 상태는 참고용으로 기록합니다. 기본 sync와 정적 Page는 기존 CLI 및 데몬 조건을 따릅니다. 이 단계의 실행 범위는 상태 조회입니다.

sync.d는 사용자 소유의 실행 가능한 일반 파일만 이름순으로 실행합니다. 코드 그래프·세션 기록 등 개인 환경 도구는 여기에 둡니다. 링크나 비소유 파일은 실행하지 않습니다. 사용자 스크립트의 원시 출력·비밀은 기록에 저장하지 않습니다. route-mode의 자동 적용이 입증되지 않은 호스트는 건너뛰고 미검증으로 표시합니다.

## 신규·삭제 스킬 선택

`skills update -g`는 `--discover`와 `--prune` 없이 실행합니다. update 출력의 신규 스킬 안내 및 deleted upstream 경고를 수집하고, 같은 출처의 전역 lock(`~/.agents/.skill-lock.json`) 항목과 `npx skills add <저장소> --list --json`의 전체 목록을 대조합니다. 축약된 미리보기만으로 후보를 만들지 않습니다. 출처·ref·목록 형식이 모호하거나 조회에 실패하면 `unresolved`로 남기고 읽기 전용 `--list`로 확인하며 추측하지 않습니다. 후보는 실행 기록과 마지막 JSON의 `pending-add`, `pending-remove`에 남깁니다.

sync 종료 후 tk-doctor는 [공통 질문 정본](questioning/references/questions.md)을 다시 읽고 저장소별 다중 선택으로 추가·제거할 이름을 묻습니다. 기본 선택은 없음입니다. 같은 이름의 다른 출처, 기존 호출 대상, 로컬 수정·의존성 및 현재 설치 대상 호스트를 대조합니다. 신규 외부 스킬은 기존 vet·설치 승인 경계를 유지합니다. 정확히 승인한 대상만 `npx skills add <저장소> --skill <이름...> -g --copy`(기록된 ref와 승인된 agent 범위 유지) 또는 `npx skills remove -g -y <이름...>`로 실행합니다. 제거 직전 lock 출처와 이름을 재확인하고 필요한 백업을 보존합니다. 선택하지 않은 항목은 유지하며 실행 후 실제 lock과 설치 상태를 확인합니다. 전역 --prune은 portable installed-content hash 부재로 건너뛸 수 있으므로 대체하지 않습니다.

route-mode는 관리 블록 재적용과 Codex 티어 파일 갱신을 별도 단계로 기록합니다. TigerKit Codex 전역 설치와 관리 블록이 있는 경우, 기존 `tier-light`, `tier-standard`, `tier-top` 프로필의 이름과 파일을 대조합니다. 값이 다른 프로필은 Codex App Server의 전체 `model/list`에서 정확한 모델과 effort가 확인된 경우에만 두 키를 백업 후 갱신합니다. 변경 대상에 소유자 쓰기 권한이 없거나 macOS 확장 ACL이 있으면 원본을 보존하고 실패로 기록합니다. macOS 확장 속성은 임시 파일에 복사한 뒤 이름과 값이 일치할 때만 원본을 교체합니다. 복사나 확인에 실패하면 원본을 보존하고 실패로 기록합니다. 누락된 프로필과 별도 `CODEX_HOME`은 건너뜀으로, 지원 미확인과 안전한 검사·쓰기 실패는 실패로 기록합니다. 파일을 갱신한 뒤 실제 위임에 반영됐는지는 새 세션에서 확인합니다.
