# 전체 동기화

`tk-doctor sync [dry-run] [full] [force]`는 현재 전역 스킬을 갱신하고 설치된 TigerKit 스킬에 필요한 도구를 갖춥니다. 명시적인 sync 호출은 기존 설치의 갱신과 이 문서에 명시된 필수 확장 동기화를 승인합니다. 누락된 선택 도구·백엔드·모델은 별도로 선택합니다. `full`은 사용자 소유 sync.d 실행도 승인합니다. 스킬이나 도구 하나를 준비하려면 [대상 지정 sync](../SKILL.md#procedure)에서 에이전트와 전역·프로젝트 범위를 정합니다.

패키지 루트에서 `python3 scripts/sync.py [--dry-run] [--full] [-f]`를 실행합니다. `dry-run`은 `--dry-run`, `full`은 `--full`, `force`는 `-f`로 넘깁니다. 스크립트는 신뢰된 `MTGVim/tiger-kit`의 기본 브랜치를 임시 디렉터리에 얕게 복제하고 checkout의 commit SHA를 확인합니다. 그 checkout의 `sync.py`에 원래 CLI 인자를 그대로 전달하며, 새 프로세스는 checkout SHA가 신뢰된 원격 기본 브랜치와 일치하고 작업 트리가 그대로인지 확인해 재진입을 막습니다. TigerKit 파일, 의존성 카탈로그, 사용자 지침과 설치 성공 기록은 확인한 한 revision을 사용합니다.

`dry-run`도 최신 source를 임시로 가져와 현재 설치에서 대상을 계산합니다. 이 분기는 후보를 출력하고 staging을 삭제한 뒤 끝나며, 설치·갱신·데몬 시작·영속 설정 변경 단계는 일반 sync에서 수행합니다. staging, revision 확인 또는 staged 진입점 시작에 실패하면 실패 단계와 원인을 출력하고 종료합니다. 이 단계에서는 설치 작업이 시작되지 않아 기존 설치본이 그대로 유지됩니다. staged 프로세스가 시작된 뒤 sync가 실패하면 먼저 완료한 변경이 유지될 수 있습니다. 실패한 단계와 상태를 확인하고 원인을 해결한 뒤 같은 명령을 다시 실행합니다. 새 프로세스가 시작된 뒤의 각 동기화 단계는 성공·실패 상태를 기존 sync 기록과 출력에 남깁니다.

기존 선택을 확인한 호스트 컬렉션마다 카탈로그의 전이 필수 의존성을 계산합니다. 누락된 필수 소유자는 같은 컬렉션에 추가합니다. 구 `tk-route-mode` 사본의 출처와 지문이 확인되면 현행 `tk-route`와 의존성을 추가합니다. 구 사본의 보관은 별도 승인을 받습니다. 외부 도구와 선택 모델은 아래의 설치 후보로 보고합니다.

TigerKit은 검증된 임시 checkout에서 일반 파일을 직접 복사합니다. 기존 사본은 카탈로그와 함께 배포된 구버전 지문, 기존 GitHub lock의 tree SHA 또는 현재 출처의 전체 지문으로 확인합니다. 설치 선언을 읽으려면 승인된 Python 환경에 PyYAML이 있어야 합니다. 수정·심볼릭 링크·다른 출처·별칭 충돌은 보존하고 확인이 필요한 경로를 표시합니다. 전이 의존성에 이미 고정된 스킬이 있으면 현재 revision과 바이트가 일치할 때 그대로 사용합니다. 고정 사본이 없거나 호환 여부를 확인할 수 없으면 패키지 적용을 중단합니다. 기본 컬렉션을 벗어나는 호스트 설정은 해당 설치 범위를 별도로 확인합니다.

패키지 복사 전에 전역 Skills 잠금을 획득하고 설치 기록을 다시 대조합니다. 잠금이 사용 중이면 패키지 교체와 성공 기록 갱신을 보류합니다. 설치 후 같은 checkout과 전체 의존성의 바이트를 대조하고 Python 구문을 검사합니다. 전역 Skills lock에는 확인한 TigerKit ID의 GitHub 출처·commit·tree SHA와 복사 설치 방식을 기록합니다. 기존 ref와 다른 출처의 기록은 보존합니다. 갱신과 검증을 마친 revision과 호스트별 선택은 `last-success.json`에 기록합니다. 같은 revision과 선택을 다시 검증하면 파일 복사를 생략하고, `-f`는 확인된 미고정 대상만 다시 복사합니다. 스킬 교체 중 충돌로 이전 사본을 제자리에 복구할 수 없으면 출력에 보존 경로를 표시합니다. 다른 전역 설치 작업이 끝난 뒤 실패 원인을 해결하고 재실행하면 이미 검증된 사본을 재사용합니다.

이후 범위를 보존하는 전역 스킬 확인, GitHub CLI 확장 동기화, 설치된 Cua Driver 갱신, 공통 지침과 위임 규칙·프로필 갱신, Open Artifacts 동기화를 수행합니다. TigerKit 설치 검증이 실패하면 새 공통 지침 배포를 보류합니다. 단계별 상태는 `~/.config/tiger-kit/sync-history.jsonl`에 기록합니다. 직접 설치 계획은 [planner CLI](planner-cli.md)를 따릅니다.

`tk-pr-media` 또는 `tk-pr-open`이 동기화 대상이면 각각 `gh attach` 또는 `gh stack`을 확인하고 누락된 확장을 설치합니다. 출처는 각 스킬의 `references/gh-attach.md`와 `references/split-to-stack.md`를 따릅니다. `gh attach`는 검토된 릴리스 태그가 지정된 커밋으로 해석될 때만 고정 설치합니다. 기존 `gh attach`는 갱신 대상에서 제외합니다. 출처와 태그를 대조하고, 다른 설치는 오류로 보고합니다. 기존 설치의 고정 여부는 GitHub CLI 목록에 표시되지 않습니다.

macOS와 Linux에서 PATH에 `cua-driver`가 있으면 sync는 공식 `cua-driver update --apply`를 한 번 실행합니다. 설치기에 `CUA_DRIVER_NO_CONNECT=1`, `CUA_DRIVER_NO_TEST=1`, `CUA_DRIVER_RS_NO_MODIFY_PATH=1`을 전달해 에이전트 등록, 권한 부여 안내, 설치 후 자체 테스트와 셸 PATH 수정을 건너뜁니다. macOS에서 새 앱의 서명 요구사항이 기존 앱과 호환되지 않으면 공식 설치기가 기존 Accessibility와 Screen Recording 설정을 초기화할 수 있습니다. Windows 공식 갱신은 로그인 시 자동 시작 작업을 등록하거나 관리자 권한을 요청할 수 있으므로 별도 승인 경로로 안내합니다. [Cua Driver 0.73.6 설치기](https://github.com/trycua/cua/tree/f1bb398202c1bdb8faba26f7e0b504fe14e6610b/libs/cua-driver/scripts)

공식 설치기는 이전 데몬을 종료할 수 있고, 종료에 실패하면 기존 바이너리를 실행하는 데몬이 남을 수 있습니다. sync는 갱신 전후 버전과 데몬 상태를 확인하고 갱신 후 PATH에서 CLI를 다시 찾습니다. 데몬이 시작 중이거나 응답이 없거나 갱신 뒤 새로 정지한 경우에는 1초 뒤 상태를 한 번 더 조회합니다. 갱신 실패 시에도 확인한 설치 버전과 데몬 상태를 표시합니다. CLI 버전과 데몬 상태는 기록하고, 실제 앱과 검증 권한은 [Cua Driver 제공자 확인](../../tk-verify/references/verification/references/provider-knowledge.md#cua-driver)에서 확인합니다.

데몬이 정지하거나 이전 바이너리를 계속 사용해 복구가 필요하면, 승인된 데스크톱 세션에서 원래의 시작 방식과 실행 옵션을 사용합니다. 직접 실행에 쓰던 `cua-driver serve` 명령이 있다면 기존 인자와 환경을 유지합니다. 이미 관리자가 설정한 서비스가 있다면 같은 서비스의 기존 시작 경로를 사용합니다. macOS 0.73.6의 `cua-driver autostart` CLI는 Windows에서만 동작합니다. macOS 재로그인이나 재부팅 후 자동 실행에는 미리 구성된 LaunchAgent 같은 별도 시작 설정이 필요합니다. [Cua Driver 운영 안내](https://cua.ai/docs/cua-driver/guides/operate)

`tk-verify`가 동기화 대상이고 실행 파일이 없으면 기본 또는 명시적으로 선택한 Cua Driver를 설치 후보에 올립니다. 다른 제공자만 선택한 설정은 유지합니다.

`tk-artifacts`가 동기화 대상이면 PATH의 Open Artifacts CLI를 확인합니다. CLI가 누락되면 공식 npm 패키지 `@openartifactsai/cli`를 설치 후보에 올립니다. 현재 전역 npm이 관리하는 사본은 갱신하고, 다른 배포본은 현재 설치를 유지합니다. 이후 PATH에서 찾은 실행 파일의 버전을 확인합니다. 동기화의 `check --python-syntax`는 선택된 TigerKit 스킬과 의존성의 Python 구문을 소스를 실행하거나 바이트코드를 생성하지 않고 검사합니다.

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

sync.d는 사용자 소유의 실행 가능한 일반 파일만 이름순으로 실행합니다. 코드 그래프·세션 기록 등 개인 환경 도구는 여기에 둡니다. 링크나 비소유 파일은 실행하지 않습니다. 사용자 스크립트의 원시 출력·비밀은 기록에 저장하지 않습니다. `tk-route` 설정의 호스트 적용이 입증되지 않은 경우 해당 호스트를 건너뛰고 미검증으로 표시합니다.

<a id="user-guidance"></a>
## 사용자 공통 지침

명시적 sync는 별도 질문 없이 [TK.md](TK.md)에서 배포물을 갱신합니다. `dry-run`은 파일별 계획만 보여 줍니다.

- Claude Code의 기본 설정 폴더는 `~/.claude`이며 `CLAUDE_CONFIG_DIR`로 바꿀 수 있습니다. `CLAUDE.md`의 관리 영역에는 `@TK.md`를 두고, 같은 폴더의 TigerKit 관리 `TK.md`에 정본을 배포합니다. Claude Code는 참조를 `CLAUDE.md` 기준으로 해석합니다. [Claude Code 지침 로딩](https://code.claude.com/docs/en/memory#import-additional-files)
- Codex의 기본 설정 폴더는 `~/.codex`이며 `CODEX_HOME`으로 바꿀 수 있습니다. 비어 있지 않은 `AGENTS.override.md`가 있으면 그 파일을, 그 외에는 `AGENTS.md`를 갱신합니다. 활성 파일의 TigerKit 영역에 정본을 직접 넣습니다. [Codex 지침 로딩](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
- Hermes의 `.hermes.md`와 `AGENTS.md`는 작업 디렉터리 범위의 지침입니다. 전역 지침 배포는 미검증으로 보고하고 기존 `SOUL.md`의 정체성과 레거시 관리 영역 및 활성 프로필을 보존합니다. [Hermes 지침 로딩](https://hermesagent.com/docs/user-guide/features/context-files)

기본 설정 폴더가 없으면 해당 호스트를 건너뜁니다. 환경변수로 지정한 경로는 이미 존재하는 절대 경로여야 합니다. 심볼릭 링크와 소유권을 확인할 수 없는 경로는 거절합니다. 기존 관리 영역은 `TIGERKIT_USER_GUIDANCE_BEGIN/END` 또는 `MTGVIM_SHARED_AGENT_BASE_START/END`로 식별하고, 이전 `MTGVIM_FLUENT_KOREAN_START/END` 영역은 같은 파일에서 정리합니다. 중복·겹침·깨진 마커나 관리 표식 없는 Claude `TK.md`가 있으면 해당 호스트 적용을 멈춥니다.

바뀌는 기존 파일은 옆에 `<파일명>.bak-*`로 백업한 뒤 원자적으로 교체합니다. Claude Code는 참조 파일보다 `TK.md`를 먼저 씁니다. 중간 실패 후에는 기록된 원인을 해결하고 재실행하면 이미 반영한 파일을 재사용합니다. 이전 상태로 복구하려면 출력된 백업과 현재 파일을 비교해 이후에 추가한 내용을 확인한 뒤 복원합니다. 파일 배치, 새 세션의 실제 로딩, 모델의 지침 준수는 각각 확인합니다.

## 누락 도구와 모델 선택

스크립트는 필요한 설정을 `pending-install`에 담습니다. 전체 sync에서는 설치본을 확인한 전역 스킬의 갱신 가능 여부를 조회합니다. 전역 설치 기록만 남은 스킬도 누락으로 표시합니다. `tk-artifacts`가 대상이면 기존 Baoyu·motion-graphics·Stickman Video Director 설치 기록과 실제 스킬 파일도 대조합니다. 누락된 스킬의 기존 에이전트를 입증할 수 있으면 기존 범위를 제시합니다. 설치 기록에 에이전트가 없으면 전역 범위만 확인된 후보로 표시하고, 에이전트를 먼저 정한 뒤 설치를 묻습니다. TigerKit 스킬은 [대상 지정 sync](../SKILL.md#procedure), 외부 스킬은 [제작 도구 기준](external-production.md)으로 확인합니다. 새 백엔드나 영상 모델은 사용자가 대상을 지정했을 때 [제작 도구 기준](external-production.md)에서 이름과 설치 가능성을 확인합니다. 선택 기록이나 대상 지정 없이 외부 저장소의 전체 목록을 설치 후보로 올리지 않습니다.

대상 지정 sync에서는 설치 계획의 `closure`와 `installed_root`를 `python3 scripts/sync.py --dry-run --agent <에이전트> --installed-root <절대 설치 경로> --skill <closure의 스킬 ID들>`에 전달합니다. 선택한 설치 경로에서 Doctor를 호출하면 검증된 임시 checkout의 도우미로 사용자 모델 캐시와 ACE-Step Lab을 읽기 전용으로 확인합니다. 다른 범위의 Doctor로 확인하면 모델 상태를 미해결로 표시합니다. 확인된 후보는 아래 공통 선택 절차에 넘깁니다.

Cua Driver 후보는 전체 sync와 대상 지정 미리보기 모두에서 검증된 staged checkout의 `tk-verify` 선호 설정 도우미를 읽기 전용으로 실행해 판단합니다. 확인 도우미의 경로는 staged checkout에 고정하고, `--installed-root`는 설치 범위를 지정하는 데 사용합니다. staged 소유 스킬이나 도우미가 없거나 안전하게 열 수 없으면 `unresolved`에 `tk-verify` 확인 실패를 표시합니다. 읽기 전용 의존성 설치 계획은 설치된 Doctor의 카탈로그만으로 만들 수 있습니다.

- **Cua Driver**는 [공식 설치 안내](https://cua.ai/docs/cua-driver/quickstart)에서 현재 운영체제·아키텍처의 독립 설치 절차를 확인합니다. CLI 경로와 버전을 확인하고, 앱 접근 권한이나 에이전트 MCP 등록이 필요한 경우 별도 범위로 다룹니다.
- **Open Artifacts CLI**는 npm 전역 범위로 `npm install -g @openartifactsai/cli`를 실행합니다. CLI 버전을 확인한 뒤 `open-artifacts daemon ensure`와 `open-artifacts daemon status`로 준비 상태를 확인합니다.
- **제작 백엔드 스킬**은 [제작 도구 기준](external-production.md)에 따라 설치할 이름·출처·리비전과 에이전트·범위를 확인합니다. 전체 저장소 대신 승인된 스킬만 설치하고 설치 후 해당 호스트에서 로딩과 실행 준비 상태를 확인합니다.
- **Supertonic 3 F2**는 `tk-tts`가 대상일 때 기존 모델 캐시의 고정 파일을 읽기 전용으로 확인합니다. 누락 시 설치 후보의 리비전·경로·모델 용량을 보여주고, [TTS 설치 절차](../../tk-artifacts/references/tts/references/installation.md)에 따라 의존성과 디스크 범위를 준비한 뒤 F2 모델을 내려받고 검증합니다.
- **ACE-Step**은 `tk-music`이 대상인 Mac에서 기존 Metal Lab을 확인합니다. 누락 시 기록된 revision과 Lab 경로를 보고하고 [음악 스킬의 검증 조건](../../tk-music/SKILL.md#실행)에 맞는 신뢰 가능한 Lab 복원본을 확인합니다. 준비된 복원본이 없거나 해시가 다르면 미해결로 보고합니다. 선택한 영상 백엔드가 로컬 모델을 요구하면 그 백엔드의 공식 절차로 모델과 설치 범위를 특정합니다.
- **Earshot**은 `tk-sfx`가 대상일 때 `TIGERKIT_EARSHOT_VENV`에 지정한 가상환경의 소스 설치 기록을 실행 없이 확인합니다. 환경을 지정하지 않았으면 고정 revision과 SHA-256을 설치 후보에 표시합니다. 경로 또는 출처 확인에 실패하면 미해결로 보고합니다. 사용자가 선택한 경우에만 [Earshot 런타임 준비](../../tk-sfx/references/earshot.md#런타임-확인과-준비)에 따라 전용 가상환경을 준비합니다.

[공통 질문 정본](../../tk-questioning/references/questions.md)을 읽고, 실제 설치 가능한 누락 항목을 한 라운드에 묻습니다. 각 항목의 (a)는 **아니오 · 이번 실행에서 건너뜀**으로 두고, 설치는 사용자가 선택한 항목에만 적용합니다. 질문에는 설치 출처·대상·범위를 적고 모델은 확인된 다운로드 용량 또는 용량 미확인을 표시합니다. 선택하지 않은 항목과 질문에 답할 수 없는 자동 실행에서는 누락만 보고합니다. `dry-run`은 읽기 전용으로 확인한 후보를 출력하고 승인 질문이나 설치를 진행하지 않습니다. 모델 확인에 실패했거나 호환성을 확인할 수 없으면 `unresolved`로 보고합니다.

## 전역 스킬 갱신과 신규·삭제 후보

`skills check -g <설치 확인된 이름…>`는 설치본을 변경하지 않고 갱신 가능 여부를 조회합니다. 설치기가 자동으로 배치할 에이전트를 고르는 대신, Doctor는 `pending-update`에 표시된 각 스킬의 기존 에이전트와 lock의 출처·리비전·설치 방식을 확인하고 해당 범위만 지정해 갱신합니다. 별칭은 기존 이름과 출처 패키지의 스킬 이름을 각각 보존합니다. 외부 스킬은 [기존 정적 검토와 승인 절차](external-production.md)를 적용합니다. 설치 범위를 확인할 수 없으면 미해결로 보고합니다. 스크립트만 실행하면 갱신 후보를 출력하고, Doctor가 정확한 범위에서 갱신과 검증을 이어갑니다.

설치기 출력의 신규 스킬 안내 및 deleted upstream 경고를 수집하고, 같은 출처의 전역 lock 항목과 `npx skills add <저장소> --list --json`의 전체 목록을 대조합니다. 전역 lock은 기본적으로 `~/.agents/.skill-lock.json`이고, `XDG_STATE_HOME`을 설정하면 그 아래 `skills/.skill-lock.json`을 사용합니다. 설치기가 `--list --json` 조합을 지원하지 않으면 `--list`에서 전체 항목 수와 이름을 대조합니다. 출처·ref·목록 형식이 모호하거나 조회에 실패하면 `unresolved`로 남깁니다. 후보는 실행 기록과 마지막 JSON의 `pending-add`, `pending-remove`에 남깁니다.

sync 종료 후 tk-doctor는 누락 도구 질문과 같은 라운드에서 저장소별 신규·삭제 후보를 별도 항목으로 제시합니다. 기본 선택은 없음입니다. 같은 이름의 다른 출처, 기존 호출 대상, 로컬 수정·의존성 및 현재 설치 대상 호스트를 대조합니다. 신규 외부 스킬은 기존 vet·설치 승인 경계를 유지합니다. 정확히 승인한 대상만 `npx skills add <저장소> --skill <이름...> -g --copy`(기록된 ref와 승인된 agent 범위 유지) 또는 `npx skills remove -g -y <이름...>`로 실행합니다. 제거 직전 lock 출처와 이름을 재확인하고 필요한 백업을 보존합니다. 선택하지 않은 항목은 유지하며 실행 후 실제 lock과 설치 상태를 확인합니다. 전역 --prune은 portable installed-content hash 부재로 건너뛸 수 있으므로 대체하지 않습니다.

`tk-route`가 설치되어 있으면 route 관리 블록 재적용과 Codex 티어 파일 갱신을 별도 단계로 기록합니다. TigerKit이 Codex 전역에 설치돼 있으면 `tier-light`, `tier-standard`, `tier-top` 프로필을 확인합니다. Codex App Server의 전체 `model/list`에서 모델과 effort가 확인된 누락 프로필을 생성합니다. 기존 프로필의 두 키는 위임 규칙 관리 블록이 활성화된 경우에만 원본을 백업한 뒤 갱신합니다. 변경 대상에 소유자 쓰기 권한이 없거나 macOS 확장 ACL이 있으면 원본을 보존하고 실패로 기록합니다. macOS 확장 속성은 임시 파일에 복사한 뒤 이름과 값이 일치할 때만 원본을 교체합니다. 복사나 확인에 실패하면 원본을 보존하고 실패로 기록합니다. 별도 `CODEX_HOME`은 건너뜁니다. 모델 지원을 확인할 수 없거나 소유권·쓰기 권한 검사를 통과하지 못하면 경로와 이유를 보고합니다. 그룹 또는 다른 사용자가 쓸 수 있는 설정 디렉터리는 권한을 확인한 뒤 다시 sync를 실행합니다. 파일을 갱신한 뒤 실제 위임에 반영됐는지는 새 세션에서 확인합니다.
