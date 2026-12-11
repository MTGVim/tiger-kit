# 전체 동기화

`/tk-sync [agent <호스트>] [dry-run] [full] [force]`는 기존 TigerKit 설치를 갱신하고 선택한 스킬의 필수 TigerKit 의존성을 채웁니다. 외부 도구·백엔드·모델은 상태를 확인하고 필요한 조치를 제안합니다. 설치, 갱신, 데몬 시작은 대상별로 승인받아 수행합니다. 호스트를 지정하지 않은 일반 sync에 `--full`을 명시하면 사용자 소유 `sync.d` 파일 실행도 승인합니다. 특정 스킬이나 도구가 필요하면 [대상 지정 sync](../SKILL.md#procedure)에서 범위를 정합니다.

패키지 루트에서 `python3 scripts/sync.py [--agent <host>] [--dry-run] [--full] [--force]`를 실행하고 명시한 플래그를 그대로 전달합니다. 호출의 `agent <호스트>`, `dry-run`, `full`, `force`를 해당 스크립트 플래그로 각각 변환합니다. 스크립트는 신뢰된 `MTGVim/tiger-kit`의 기본 브랜치를 임시 디렉터리에 얕게 복제하고 checkout의 commit SHA를 확인합니다. 그 checkout의 `sync.py`에 원래 CLI 인자를 그대로 전달하며, 새 프로세스는 checkout SHA가 신뢰된 원격 기본 브랜치와 일치하고 작업 트리가 그대로인지 확인해 재진입을 막습니다. TigerKit 파일, 의존성 카탈로그, 사용자 지침과 설치 성공 기록은 확인한 한 revision을 사용합니다.

`--agent codex`처럼 호스트를 지정하면 해당 전역 컬렉션과 관리 지침만 갱신합니다. 패키지 링크가 다른 기본 컬렉션 안의 동명 폴더를 직접 가리키면 실제 사본이 있는 호스트에서 갱신합니다. 다른 위치를 가리키는 링크는 확인 대상으로 남깁니다. 지정 범위 밖에 설정된 호스트는 `user-guidance:<호스트>`에 건너뛴 이유와 별도 확인·적용 명령을 표시합니다. 다른 호스트의 독립 사본이 전역 Skills lock의 현재 지문으로만 확인되면 해당 사본과 함께 동기화하도록 안내합니다. `--full`은 전체 호스트 동기화에서 사용합니다.

`--dry-run`도 최신 source를 임시로 가져와 현재 설치에서 대상을 계산합니다. 이 분기는 후보를 출력하고 staging을 삭제한 뒤 끝나며, TigerKit 설치·갱신과 관리 지침 변경은 일반 sync에서 수행합니다. staging, revision 확인 또는 staged 진입점 시작에 실패하면 실패 단계와 원인을 출력하고 종료합니다. 이 단계에서는 설치 작업이 시작되지 않아 기존 설치본이 그대로 유지됩니다. staged 프로세스가 시작된 뒤 sync가 실패하면 먼저 완료한 변경이 유지될 수 있습니다. 실패한 단계와 상태를 확인하고 원인을 해결한 뒤 같은 명령을 다시 실행합니다. 새 프로세스가 시작된 뒤의 각 동기화 단계는 성공·실패 상태를 기존 sync 기록과 출력에 남깁니다.

기존 선택을 확인한 호스트 컬렉션마다 카탈로그의 전이 필수 의존성을 계산합니다. 누락된 필수 소유자는 같은 컬렉션에 추가합니다. 구 `tk-route-mode` 사본의 출처와 지문이 확인되면 현행 `tk-route`와 의존성을 추가합니다. 구 사본의 보관은 별도 승인을 받습니다. 외부 도구와 선택 모델은 아래의 설치 후보로 보고합니다.

TigerKit은 검증된 임시 checkout에서 일반 파일을 직접 복사합니다. 기존 사본은 카탈로그와 함께 배포된 구버전 지문, 기존 GitHub lock의 tree SHA 또는 현재 출처의 전체 지문으로 확인합니다. 설치 선언을 읽으려면 승인된 Python 환경에 PyYAML이 있어야 합니다. 로컬 수정, 지원 범위 밖의 링크, 다른 출처 및 별칭 충돌은 확인 대상으로 보고하고 파일을 보존합니다. 원본 Python 파일에 대응하는 생성 캐시는 설치 사본의 지문 비교에서 제외합니다. 전이 의존성에 이미 고정된 스킬이 있으면 현재 revision과 바이트가 일치할 때 그대로 사용합니다. 고정 사본이 없거나 호환 여부를 확인할 수 없으면 패키지 적용을 중단합니다. 기본 컬렉션을 벗어나는 호스트 설정은 해당 설치 범위를 별도로 확인합니다.

패키지 복사 전에 전역 Skills 잠금을 획득하고 설치 기록을 다시 대조합니다. 잠금이 사용 중이면 패키지 교체와 성공 기록 갱신을 보류합니다. 설치 후 같은 checkout과 전체 의존성의 바이트를 대조하고 Python 구문을 검사합니다. 전역 Skills lock에는 확인한 TigerKit ID의 GitHub 출처·commit·tree SHA와 복사 설치 방식을 기록합니다. 기존 ref와 다른 출처의 기록은 보존합니다. 갱신과 검증을 마친 revision과 호스트별 선택은 `last-success.json`에 기록합니다. 같은 revision과 선택을 다시 검증하면 파일 복사를 생략하고, `-f`는 확인된 미고정 대상만 다시 복사합니다. 스킬 교체 중 충돌로 이전 사본을 제자리에 복구할 수 없으면 출력에 보존 경로를 표시합니다. 다른 전역 설치 작업이 끝난 뒤 실패 원인을 해결하고 재실행하면 이미 검증된 사본을 재사용합니다.

이후 공통 지침과 위임 규칙·프로필을 갱신합니다. 외부 스킬의 갱신 후보는 PATH에 Skills CLI가 이미 있을 때 확인합니다. TigerKit 설치 검증이 실패하면 새 공통 지침 배포를 보류합니다. 단계별 상태는 `~/.config/tiger-kit/sync-history.jsonl`에 기록합니다. 직접 설치 계획은 [planner CLI](planner-cli.md)를 따릅니다.

## 채팅 결과

스크립트가 출력한 최종 요약을 일반 Markdown 문장과 목록으로 전달합니다. 제목 행을 되풀이하거나 요약을 코드 블록에 넣는 대신, 첫 줄에 동기화 결과를 쓰고 이어서 실제 변경·보류·실패와 설치 후보를 보여 줍니다. 경로·리비전·버전은 판단에 필요한 값만 표시합니다. 미설정 호스트, 일반 점검에서 정지한 Cua Driver와 단계별 집계는 상세 결과에서 다룹니다. 단계별 출력과 마지막 JSON은 설치 후보를 정확히 확인하거나 문제가 생겼을 때 참고합니다.

터미널의 `tk-sync`도 같은 요약을 출력합니다. 단계별 출력과 마지막 JSON이 필요할 때는 실행 전에 `--output details`를 붙입니다. 이미 실행한 동기화의 단계별 결과는 `sync-history.jsonl`에서 확인할 수 있습니다.

<a id="terminal-command"></a>
## 터미널 명령

`/tk-sync terminal [dry-run]`은 터미널 명령과 실행판을 별도로 준비합니다. 그 후 터미널에서 `tk-sync`, `tk-sync --dry-run`, `tk-sync --agent codex`를 실행할 수 있습니다. 명령은 검증된 최신 TigerKit의 동기화 절차를 사용합니다. 필요한 TigerKit 의존성이 없으면 채우고 기존 관리 사본은 지문을 대조해 갱신합니다. 외부 도구는 승인된 반복 갱신만 적용하고 나머지는 후보로 표시합니다.

1. 설치된 `tk-sync` 패키지에서 `python3 -B scripts/install_terminal.py`로 미리보기합니다. 기본 경로는 `~/.local/bin/tk-sync`입니다. 다른 사용자 소유 bin 디렉터리가 필요하면 절대 경로를 `--bin-dir`로 지정합니다. 현재 PATH에서 같은 이름을 먼저 찾는지와 셸의 alias·함수도 확인합니다. PATH에 디렉터리가 없거나 기존 alias·함수가 가리면 원인과 정확한 조정안을 보여 줍니다. 셸 시작 파일이나 기존 alias·함수를 바꾸려면 대상과 변경을 별도로 승인받습니다.
2. `dry-run`이면 계획을 보고하고 끝냅니다. 나머지 호출은 확인한 경로에서 같은 명령에 `--apply`를 추가해 래퍼와 실행판을 설치합니다. 정상 설치의 해시가 같으면 재사용합니다. 관리 래퍼가 오래됐거나 실행판이 손상됐으면 새 실행판을 확인한 뒤 래퍼를 한 번에 교체합니다. 바뀐 기존 래퍼는 복구용 경로에 보관합니다. TigerKit 소유를 입증할 수 없는 일반 파일은 현행 SHA-256을 표시합니다. 그 파일을 교체하도록 사용자가 승인하면 `--replace-sha256 <확인한 SHA-256>`을 같은 적용 명령에 추가합니다. 해시가 달라지면 다시 확인합니다. 안전하지 않은 경로와 심볼릭 링크는 보존하고 경로를 조정해야 하는 이유를 안내합니다.
3. `tk-sync --help`로 정확한 명령과 실행판을 확인하고 `tk-sync --dry-run`으로 동작을 검증합니다. 최초 설치·갱신·복구는 `dry-run` 검증까지 진행하고 연이어 실제 동기화를 하려면 사용자가 요청한 적용 범위를 따릅니다.

### 고장 난 명령 복구

고장 난 터미널 명령을 거치지 말고 `install_terminal.py`로 명령과 실행판을 다시 확인합니다. 설치 패키지도 깨졌으면 공식 `https://github.com/MTGVim/tiger-kit.git`에서 임시 checkout을 만들고 checkout SHA를 같은 원격의 HEAD와 대조합니다. 검증된 checkout의 `skills/tk-sync/scripts/install_terminal.py`를 직접 실행해 미리보기와 적용을 이어갑니다.

정상 사본으로 교체한 뒤에도 확인에 실패하면 실행 파일 선택, PATH, Python과 Git, 사용자 소유 파일의 실행 권한, 동기화 실패 단계를 차례로 좁힙니다. 기존 승인 범위의 래퍼·실행판 문제를 수리하고 `tk-sync --dry-run`을 다시 실행합니다. 셸 설정·외부 도구 조정은 승인된 변경 범위를 따릅니다. 이전 래퍼와 실행판은 로컬 명령이 손상됐을 때 복구에 사용합니다. 모든 정상 래퍼는 최신 배포본을 가져오므로, 최신 배포본에서 재현되는 오류는 리비전과 실패 단계를 기록하고 TigerKit 소스에서 진단합니다. 자가수리까지 수행했다면 원인과 실제 조치, 재검증 결과를 보고하고 답 끝에 “이번 흐름을 tk-retro로 회고할까요?”라고 묻습니다. 회고는 사용자가 선택하면 시작합니다.

`tk-pr-media` 또는 `tk-pr-open`이 동기화 대상이면 각각 `gh attach` 또는 `gh stack`의 출처를 확인하고 누락 시 `pending-install`에 표시합니다. `gh attach`의 검토된 태그가 고정 커밋을 가리키는지 확인합니다. GitHub CLI의 목록으로 기존 확장의 고정 여부를 확인할 수 없으며, 출처가 다르거나 조회에 실패하면 `unresolved`로 보고합니다. 설치가 필요하면 [gh attach 기준](../../tk-pr-media/references/gh-attach.md) 또는 [gh stack 기준](../../tk-pr-open/references/split-to-stack.md#도구-출처)을 따른 뒤 정확한 대상의 승인을 확인합니다.

`tk-verify`가 대상이면 Cua Driver의 CLI 버전과 데몬 상태를 확인합니다. 실행 파일이 없으면 기본 또는 명시적으로 선택한 제공자일 때 설치 후보에 올립니다. 네이티브 앱 검증에 필요한 데스크톱 세션과 권한은 [Cua Driver 제공자 확인](../../tk-verify/references/verification/references/provider-knowledge.md#cua-driver)을 따릅니다.

별도로 승인된 Cua Driver 갱신에서 공식 설치기는 이전 데몬을 종료하거나 접근성·화면 기록 권한에 영향을 줄 수 있습니다. 설치기 버전에 맞춰 에이전트 등록과 PATH 변경을 생략하는 방법을 확인합니다. 갱신 후 PATH의 CLI 버전과 `cua-driver status`를 확인하고, 재시작이 필요하면 기존 서비스 또는 시작 명령의 인자와 환경을 유지합니다. [Cua Driver 0.73.6 설치기](https://github.com/trycua/cua/tree/f1bb398202c1bdb8faba26f7e0b504fe14e6610b/libs/cua-driver/scripts) · [운영 안내](https://cua.ai/docs/cua-driver/guides/operate)

`tk-artifacts`가 대상이면 Open Artifacts CLI와 데몬 상태를 확인합니다. CLI가 누락되면 설치 후보로 표시합니다. 데몬이 정지하면 산출물 등록을 실제로 할 때 시작합니다. 상세 결과에는 CLI 버전, 실행 중인 데몬 버전, 읽을 수 있는 다음 시작 버전과 등록 세션·연결 어댑터 수를 표시합니다. 버전 차이만 관찰되면 상태로 표시합니다.

사용 목적에 맞춰 [공식 도구 설명](https://open-artifacts.ai/docs/integrating/tools/)과 해당 환경의 공식 연동 README를 확인합니다.

- `tk-artifacts`의 정적 산출물 등록에는 공식 CLI와 로컬 데몬을 사용합니다.
- 에이전트에서 Open Artifacts 도구를 직접 호출하려면 해당 에이전트가 지원하는 MCP 또는 플러그인 연동을 확인합니다.
- Orca 탭에서 산출물을 열고 댓글을 에이전트에 전달하려면 [공식 Orca 플러그인 README](https://github.com/openartifactsai/open-artifacts-orca#readme)를 확인합니다.

동기화 대상에 `tk-artifacts`가 있으면 `open-artifacts-integrations:<host>` 단계에서 선택 연동을 읽기 전용으로 조회합니다. 공유 스킬 디렉터리는 실제로 링크하는 호스트로 풀어 표시합니다. 설정 폴더가 확인된 호스트만 조회하며, 복사 대상은 기존 설치 계획을 따릅니다. Codex는 공식 플러그인 목록과 독립 MCP 목록을 조회합니다. 공식 플러그인이 있으면 설치본의 훅과 MCP 선언도 확인합니다. 훅 승인 상태는 Codex의 `/hooks`에서 확인합니다. [공식 Codex README](https://github.com/openartifactsai/open-artifacts-codex#readme)

Orca는 현재 Mac 또는 로컬 호스트의 플러그인과 MCP 레지스트리를 조회합니다. 에이전트 훅은 해당 에이전트 환경에서 확인합니다. 그 외 호스트에서 자동 조회를 지원하지 않으면 [공식 호스트별 README](https://github.com/openartifactsai/open-artifacts/tree/main/plugins#readme)를 확인합니다.

동일한 PATH 실행 파일이 0.25.1 이상이면 `open-artifacts-agents`에서 `open-artifacts agents list --json`을 최대 5초간 실행합니다. `apps[].plugin`이 확인한 상태, 버전과 출처를 기록합니다. 확인된 managed, directory, git, npm, copy 중 둘 이상이 관찰될 때 출처 차이를 표시합니다. CLI의 자체 설치 출처와 미확인 플러그인 출처는 집계에서 제외합니다. Claude Code에서 이 목록을 볼 수 없으면 `claude plugin list --json`의 사용자 범위 설치 기록을 보조 근거로 사용합니다. 구버전은 건너뜀, 명령 또는 JSON 조회 오류는 실패, 누락·오래된 플러그인 정보와 확인된 출처 차이는 경고로 기록합니다. 경고만으로 sync가 실패하지 않습니다.

공유 데몬의 갱신 후보는 `open-artifacts runtime status --check`로 확인합니다. 실제 공유 런타임 갱신은 사용자가 일반 터미널에서 `open-artifacts runtime update`로 적용합니다. 플러그인 갱신 대상과 Open Artifacts의 호스트 ID가 확인되면 사용자가 일반 터미널에서 `open-artifacts agents update <host>`를 실행합니다. 도구가 외부 출처의 설치본 교체를 요구하고 사용자가 교체를 원할 때만 해당 명령에 `--replace`를 추가합니다. Orca에 플러그인 승인 대기가 표시되면 Orca에서 해당 플러그인을 확인하고 승인합니다.

설치본 선언과 MCP 등록은 세션에서 훅이 발화하거나 MCP가 연결됐다는 근거와 구별합니다. 목록을 읽을 수 없으면 조회 불가로 기록합니다. 선택 연동의 상태는 참고용으로 기록합니다. 선택 연동 단계는 상태를 조회합니다.

## 백엔드 갱신

첫 설치는 `pending-install`로 승인받습니다. 승인된 반복 갱신 스크립트는 `~/.config/tiger-kit/backends.d/`의 `NN-도구ID` 일반 파일로 보관합니다. 소유 스킬이 동기화 대상이면 이름순으로 실행합니다. `--full`과 독립적으로 적용하며 `--dry-run`은 승인된 실행 목록만 출력합니다. `--agent`로 호스트를 제한하면 스크립트에 전달하는 `TIGERKIT_BACKEND_HOSTS`도 그 호스트만 포함합니다. 스크립트는 이 목록의 호스트에만 변경을 적용합니다.

스크립트가 없는 기존 설치는 `pending-backend-drafts`에 도구 ID, 소유 스킬, 측정한 위치·방식·버전과 호스트, 설치 지침 및 지문을 표시합니다. Cua Driver, Open Artifacts, Earshot, Supertonic, FFmpeg, `gh attach`, `gh stack`과 설치 기록을 확인한 외부 제작 스킬에 적용합니다. 승인한 백엔드 스크립트가 관리하는 외부 스킬의 갱신 비교는 `backend-managed-skill-updates`에 표시합니다. `pending-cli-update`에 `backend-managed: true`가 있으면 비교 결과만 보고합니다. 설치 형식이 확인되지 않으면 확인된 실행 파일과 버전을 보고하고 같은 설치를 재현할 갱신 명령을 추측하지 않습니다. 아래 절차로 처리합니다.

1. 같은 도구의 `sync.d` 파일과 범용 갱신 스크립트를 먼저 확인합니다. 기존 백엔드 갱신을 옮길 경우 한 곳만 실행되게 조정합니다. `--full`에서도 승인된 백엔드 스크립트와 이름이 같은 도구의 `sync.d` 파일은 생략합니다.
2. 후보마다 ‘갱신 스크립트 초안을 추가할까요?’라고 묻습니다. 첫 선택지는 **아니오 · 이번 실행에서 건너뜀**입니다. 거절하면 사용자가 선택한 후보의 도구 ID와 지문을 `python3 scripts/sync.py --decline-backend-draft <도구ID> <지문>`으로 기록합니다. 경로, 방식, 호스트 또는 버전 계열이 바뀌면 다시 제안할 수 있습니다.
3. 초안을 선택하면 후보의 정본 설치 절차에서 확인한 출처 URL과 확인일을 주석에 남깁니다. 현행 설치에서 쓰는 절대 경로, OS와 호스트 범위, 필요한 경우 고정 리비전과 체크섬을 적용합니다. 스크립트는 현재 설치가 없으면 `skip:` 첫 줄과 종료 코드 0을 반환합니다. 실행한 갱신 명령이 실패하면 실제 종료 코드를 전달합니다. Open Artifacts처럼 일반 터미널에서 해야 하는 작업은 `manual:` 첫 줄에 확인된 명령을 표시합니다. 외부 도구가 에이전트 안에서 차단한 실행은 그대로 둡니다.
4. 정확한 파일 내용과 저장 경로, 등록 직후 최초 실행에서 예상되는 변경을 보여 주고 등록과 첫 실행의 승인을 함께 받습니다. 승인된 파일을 저장하고 소유자 실행 권한을 준 뒤 `python3 scripts/sync.py --approve-backend-script <파일이름> <SHA-256>`으로 검토한 바이트를 등록합니다. 파일 내용이 바뀌면 현재 SHA-256을 다시 승인받습니다. 디렉터리와 파일은 사용자 소유이며 다른 계정에 쓰기 권한이 없어야 합니다.
5. 승인된 스크립트를 모두 등록한 뒤, 같은 작업에서 `python3 scripts/sync.py --output details`로 일반 동기화를 한 번 실행합니다. 단일 호스트가 승인 범위라면 같은 `--agent`를 전달합니다. 결과에서 새 스크립트마다 실제 갱신, 건너뛴 이유, 수동 절차 또는 실패를 확인하고 보고합니다. 등록 직후 확인에는 일반 동기화의 실행 조건을 적용하므로 `--dry-run`은 계획 확인에, `--full`은 별도로 요청된 사용자 확장 실행에 사용합니다.
6. 자동 실행이 실패하거나 설치 경로와 방식이 초안에 기록한 값과 달라지면 정본 출처를 다시 확인하고 수정안을 제안합니다. 스크립트를 실행하지 않거나 다음 실행으로 미뤄도 버전 비교를 보고합니다. 버전 보고는 이번 실행에서 갱신 스크립트가 시작되기 전에 관찰한 값입니다.

## 사용자 확장 스크립트

`/tk-sync full`은 `~/.config/tiger-kit/sync.d/`에서 현재 사용자 소유이며 실행 권한이 있는 일반 파일만 이름순으로 실행합니다. 이 실행은 대상이나 호스트를 지정하지 않고 `--dry-run`을 쓰지 않았을 때 시작합니다. `/tk-sync full dry-run`은 실행 범위를 알려 주고, `--agent`와 `--full`을 함께 지정하면 오류로 종료합니다.

예를 들어 `~/.config/tiger-kit/sync.d/30-shellcheck-status`를 만들고 `chmod u+x ~/.config/tiger-kit/sync.d/30-shellcheck-status`로 실행 권한을 줍니다.

```sh
#!/bin/sh
if ! command -v shellcheck >/dev/null 2>&1; then
    printf '%s\n' 'skip: shellcheck 미설치'
    exit 0
fi
exec shellcheck --version
```

선택 도구가 없을 때만 첫 출력 줄을 `skip:`으로 시작하고 종료 코드 0을 반환합니다. 도구가 있으면 실제 명령의 종료 코드를 그대로 반환해 실패를 확인할 수 있게 합니다. sync 기록에는 단계 결과를 남기며 사용자 스크립트의 원시 출력이나 비밀을 저장하지 않습니다.

<a id="user-guidance"></a>
## 사용자 공통 지침

명시적 sync는 별도 질문 없이 [TK.md](TK.md)에서 배포물을 갱신합니다. `--dry-run`은 파일별 계획만 보여 줍니다.

- Claude Code의 기본 설정 폴더는 `~/.claude`이며 `CLAUDE_CONFIG_DIR`로 바꿀 수 있습니다. `CLAUDE.md`의 관리 영역에는 `@TK.md`를 두고, 같은 폴더의 TigerKit 관리 `TK.md`에 정본을 배포합니다. Claude Code는 참조를 `CLAUDE.md` 기준으로 해석합니다. [Claude Code 지침 로딩](https://code.claude.com/docs/en/memory#import-additional-files)
- Codex의 기본 설정 폴더는 `~/.codex`이며 `CODEX_HOME`으로 바꿀 수 있습니다. 비어 있지 않은 `AGENTS.override.md`가 있으면 그 파일을, 그 외에는 `AGENTS.md`를 갱신합니다. 활성 파일의 TigerKit 영역에 정본을 직접 넣습니다. [Codex 지침 로딩](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
- Hermes의 `.hermes.md`와 `AGENTS.md`는 작업 디렉터리 범위의 지침입니다. 설정 폴더가 있는 Hermes의 전역 지침 배포는 미검증으로 보고하고 기존 `SOUL.md`의 정체성과 레거시 관리 영역 및 활성 프로필을 보존합니다. [Hermes 지침 로딩](https://hermesagent.com/docs/user-guide/features/context-files)

기본 설정 폴더가 없으면 해당 호스트를 건너뜁니다. 환경변수로 지정한 경로는 이미 존재하는 절대 경로여야 합니다. 심볼릭 링크와 소유권을 확인할 수 없는 경로는 거절합니다. 기존 관리 영역은 `TIGERKIT_USER_GUIDANCE_BEGIN/END` 또는 `MTGVIM_SHARED_AGENT_BASE_START/END`로 식별하고, 이전 `MTGVIM_FLUENT_KOREAN_START/END` 영역은 같은 파일에서 정리합니다. 중복·겹침·깨진 마커나 관리 표식 없는 Claude `TK.md`가 있으면 해당 호스트 적용을 멈춥니다.

바뀌는 기존 파일은 옆에 `<파일명>.bak-*`로 백업한 뒤 원자적으로 교체합니다. Claude Code는 참조 파일보다 `TK.md`를 먼저 씁니다. 중간 실패 후에는 기록된 원인을 해결하고 재실행하면 이미 반영한 파일을 재사용합니다. 이전 상태로 복구하려면 출력된 백업과 현재 파일을 비교해 이후에 추가한 내용을 확인한 뒤 복원합니다. 파일 배치, 새 세션의 실제 로딩, 모델의 지침 준수는 각각 확인합니다.

## 누락 도구와 모델 선택

스크립트는 필요한 설정을 `pending-install`에 담습니다. 전체 sync에서는 설치본을 확인한 전역 스킬의 갱신 가능 여부를 조회합니다. 전역 설치 기록만 남은 스킬도 누락으로 표시합니다. `tk-artifacts`가 대상이면 기존 Baoyu와 Stickman Video Director 설치 기록과 실제 스킬 파일도 대조합니다. 누락된 스킬의 기존 에이전트를 입증할 수 있으면 기존 범위를 제시합니다. 설치 기록에 에이전트가 없으면 전역 범위만 확인된 후보로 표시하고, 에이전트를 먼저 정한 뒤 설치를 묻습니다. TigerKit 스킬은 [대상 지정 sync](../SKILL.md#procedure), 외부 스킬은 [제작 도구 기준](../../tk-artifacts/references/external-production.md)으로 확인합니다. 새 백엔드나 영상 모델은 사용자가 대상을 지정했을 때 [제작 도구 기준](../../tk-artifacts/references/external-production.md)에서 이름과 설치 가능성을 확인합니다. 선택 기록이나 대상 지정 없이 외부 저장소의 전체 목록을 설치 후보로 올리지 않습니다.

대상 지정 sync에서는 설치 계획의 `closure`와 `installed_root`를 `python3 scripts/sync.py --dry-run --agent <에이전트> --installed-root <절대 설치 경로> --skill <closure의 스킬 ID들>`에 전달합니다. 선택한 설치 경로에서 동기화 스크립트를 호출하면 검증된 임시 checkout의 도우미로 사용자 모델 캐시와 ACE-Step Lab을 읽기 전용으로 확인합니다. 다른 범위에서 확인하면 모델 상태를 미해결로 표시합니다. 확인된 후보는 아래 공통 선택 절차에 넘깁니다.

Cua Driver 후보는 전체 sync와 대상 지정 미리보기 모두에서 검증된 staged checkout의 `tk-verify` 선호 설정 도우미를 읽기 전용으로 실행해 판단합니다. 확인 도우미의 경로는 staged checkout에 고정하고, `--installed-root`는 설치 범위를 지정하는 데 사용합니다. staged 소유 스킬이나 도우미가 없거나 안전하게 열 수 없으면 `unresolved`에 `tk-verify` 확인 실패를 표시합니다. 읽기 전용 의존성 설치 계획은 설치된 카탈로그와 같은 배포판의 설치 명세 도우미로 만들 수 있습니다.

- **Cua Driver**는 [공식 설치 안내](https://cua.ai/docs/cua-driver/quickstart)에서 현재 운영체제·아키텍처의 독립 설치 절차를 확인합니다. CLI 경로와 버전을 확인하고, 앱 접근 권한이나 에이전트 MCP 등록이 필요한 경우 별도 범위로 다룹니다.
- **Open Artifacts**는 [공식 호스트별 설치 안내](https://open-artifacts.ai/install/)를 우선합니다. Claude Code는 공식 플러그인 ZIP을 보관할 위치에 풀고 `claude plugin marketplace add <압축을 푼 경로>`, `claude plugin install open-artifacts@open-artifacts`를 사용합니다. 설치 후 `open-artifacts agents list --json`에서 해당 호스트 행을 확인합니다. Codex와 Hermes는 각각 공식 설치 페이지의 절차를 따릅니다. 독립 CLI가 필요한 경우 공식 npm 패키지를 전역에 설치하는 대체 경로로 `npm install -g @openartifactsai/cli`를 제안할 수 있습니다. 실행 파일이 전역 패키지와 다르면 해당 설치 방식을 보존하고, npm 안정판은 비교 기준으로 표시합니다. [공식 런타임과 갱신](https://open-artifacts.ai/docs/integrating/runtime/)
- **제작 백엔드 스킬**은 [제작 도구 기준](../../tk-artifacts/references/external-production.md)에 따라 설치할 이름·출처·리비전과 에이전트·범위를 확인합니다. 전체 저장소 대신 승인된 스킬만 설치하고 설치 후 해당 호스트에서 로딩과 실행 준비 상태를 확인합니다.
- **Supertonic 3 F2**는 `tk-tts`가 대상일 때 기존 모델 캐시의 고정 파일을 읽기 전용으로 확인합니다. 누락 시 설치 후보의 리비전·경로·모델 용량을 보여주고, [TTS 설치 절차](../../tk-artifacts/references/tts/references/installation.md)에 따라 의존성과 디스크 범위를 준비한 뒤 F2 모델을 내려받고 검증합니다.
- **ACE-Step**은 `tk-music`이 대상인 Mac에서 기존 Lab을 확인합니다. 누락되면 [ACE-Step 다운로드와 설치](#ace-step-lab)를 기본으로 제안합니다. 사용자가 보관한 검증 사본을 복원하려는 경우 같은 절차에서 복원 범위를 확인합니다. 기존 파일 검증이 실패하면 미해결로 보고하고 같은 절차에서 보존과 복구 방법을 확인합니다. 선택한 영상 백엔드가 로컬 모델을 요구하면 해당 백엔드의 공식 절차로 모델과 설치 범위를 특정합니다.
- **Earshot**은 `tk-sfx`가 대상일 때 `TIGERKIT_EARSHOT_VENV`에 지정한 가상환경의 소스 설치 기록을 실행 없이 확인합니다. 미지정이면 고정 revision과 SHA-256을 설치 후보에 표시합니다. 기존 경로나 출처 확인에 실패하면 원인을 밝히고 같은 절차에서 복구안을 제안합니다. 설치를 제안할 때 [Earshot 승인과 설치](#earshot-install)에서 가상환경 경로와 환경 변수 등록 방식도 함께 확정합니다.

로컬 도구·모델 후보의 `hosts`에서 `agents`는 공유 컬렉션 `~/.agents/skills`를 뜻합니다. Claude Code가 이 컬렉션의 스킬을 링크로 사용하는 경우에도 표시되며 Codex 설정 유무와는 별개입니다. 호스트 설정을 제안할 때는 현재 호출 호스트와 실제 설정 경로를 확인합니다.

[공통 질문 정본](../../tk-questioning/references/questions.md)을 읽고, 실제 설치 가능한 누락 항목을 한 라운드에 묻습니다. 각 항목의 (a)는 **아니오 · 이번 실행에서 건너뜀**으로 두고, 설치는 사용자가 선택한 항목에만 적용합니다. 질문에는 설치 출처·대상·범위를 적고 모델은 확인된 다운로드 용량 또는 용량 미확인을 표시합니다. 선택하지 않은 항목과 질문에 답할 수 없는 자동 실행에서는 누락만 보고합니다. `--dry-run`은 읽기 전용으로 확인한 후보를 출력하고 승인 질문이나 설치를 진행하지 않습니다. 미지원 환경과 조회 실패는 `unresolved`로 보고합니다. `unresolved`에 `recovery`가 있으면 원인과 해당 절차를 연결합니다. 현재 파일과 설정을 확인하고 복구 범위를 같은 라운드에 제안합니다. 복구에도 별도 설치 승인이 필요합니다.

<a id="open-artifacts-cli-update"></a>
### Open Artifacts npm CLI 갱신

일반 동기화의 `pending-cli-update`는 실제 실행 중인 CLI보다 공식 npm 패키지의 안정판이 새로울 때 표시합니다. 전역 npm, 확인된 사용자 지정 npm prefix와 그 밖의 설치를 구별합니다. 설치 관리자가 확인되지 않은 경우 기존 방식을 유지하고 버전 비교만 보고합니다. 예행 실행에서는 갱신을 실행하지 않습니다.

후보가 있으면 현재 버전, 새 버전과 확인한 설치 범위를 보고합니다. 반복 갱신은 [백엔드 갱신](#백엔드-갱신) 절차를 따릅니다. npm 패키지가 확인된 경우에는 검토할 초안에 기존 npm과 전역 경로 또는 prefix, 승인할 버전, 같은 실행 파일의 갱신 후 확인 명령을 넣습니다. 기존과 다른 경로에 새 CLI를 설치하면 첫 설치 승인 범위를 적용합니다.

공용 런타임은 갱신 뒤 유휴 상태나 다음 시작 시 데몬으로 전환됩니다. CLI 버전을 비교하거나 CLI 패키지만 갱신할 때는 데몬을 재시작하는 명령을 넣지 않습니다. [Open Artifacts 런타임 갱신](https://open-artifacts.ai/docs/integrating/runtime/#updates)

<a id="supertonic-repair"></a>
### Supertonic 3 F2 복구

모델 캐시 검사에서 불일치하면 기존 snapshot을 보존합니다. 정확한 백업 경로와 새 기본 snapshot 경로를 보여 주고 승인을 받습니다. 기존 snapshot을 보관한 뒤 [TTS 설치 절차](../../tk-artifacts/references/tts/references/installation.md)에 따라 같은 revision의 F2 모델을 다시 내려받아 검증합니다. 이전 snapshot에 사용하던 다른 지원 화자가 있으면 복구 승인 범위에 포함해 같은 revision에서 복원하고 각 스타일을 검증합니다. 실패하면 기존 snapshot을 원래 경로에 복구합니다. 캐시 검사는 가상환경을 검사하지 않으므로, 복구 전에 가상환경도 따로 확인하고 런타임 문제는 승인된 범위에서 재구성합니다.

<a id="earshot-install"></a>
### Earshot 승인과 설치

추천 가상환경은 `~/.tigerkit/venvs/earshot`입니다. 질문 전에 절대 경로로 풀고, 해당 위치가 비어 있으며 [런타임 준비](../../tk-sfx/references/earshot.md#런타임-확인과-준비)의 Python·uv 선행 조건을 충족하는지 확인합니다. 기존 가상환경은 설치 기록과 소유권을 확인해 재사용 여부를 제안합니다.

Claude Code에서 새 세션에도 사용하도록 설정할 때는 현재 사용자 `settings.json`의 `env.TIGERKIT_EARSHOT_VENV`에 같은 절대 경로를 등록하도록 추천합니다. `CLAUDE_CONFIG_DIR`가 있으면 실제 설정 경로를 확인합니다. 해당 키의 충돌과 설정 파일의 유효성·쓰기 범위를 먼저 확인합니다. 그 밖의 호스트에서는 등록이 확인된 실행 환경을 제안하거나, Earshot을 호출하는 명령에만 변수를 전달하는 방식을 제안합니다. [Claude Code 사용자 설정](https://code.claude.com/docs/en/settings#settings-files-and-who-they-affect)

기존 `TIGERKIT_EARSHOT_VENV`가 유효하지 않으면 먼저 실제 등록 위치와 가상환경의 설치 기록을 대조합니다. 검증된 가상환경이 남아 있으면 등록 경로 수정만 제안합니다. 가상환경이 없거나 출처가 다르면 기존 파일을 보존하고 비어 있는 경로에 고정 아카이브를 내려받아 재설치하는 조합을 제안합니다.

추천 조합을 확정할 수 있으면 설치 여부, 가상환경 경로, 변수 등록과 별도 마지막 조건부 승인 질문을 같은 라운드에 둡니다. 승인 미리보기에는 고정 출처, 절대 경로, 변경할 설정 키, 설치·대표 WAV 검증·등록 순서와 영향 범위를 적습니다. 사용자가 추천 조합을 모두 선택하고 마지막 질문에 명시적으로 승인하면 같은 범위로 설치와 등록을 마칩니다. 응답이 빠졌거나 선택 또는 전제가 바뀌면 달라진 범위와 필요한 결정·승인만 다시 확인합니다.

설치 승인을 받으면 고정된 소스 아카이브를 내려받아 SHA-256을 검사하고 전용 가상환경에 설치합니다. 등록 수정만 승인받으면 확인된 기존 가상환경을 사용합니다. 현재 명령에 변수를 전달해 출처 검사와 대표 WAV 합성을 실행합니다. 성공한 뒤 승인된 키만 등록하고 다른 설정을 보존합니다. 이후 세션에 적용했는지는 새 세션에서 확인합니다.

<a id="ace-step-model-updates"></a>
### ACE-Step 모델 갱신

`tk-music`을 동기화한 Mac에서 ACE-Step 모델 갱신은 `tk-sync` 스킬에서 다룹니다. 새 반복 갱신 스크립트 후보 목록에서는 ACE-Step을 제외합니다. `dry-run`에서는 설치 상태와 후보만 보고합니다. 상세 결과나 동기화 기록에 `backend:ace-step` 단계가 있거나 `--full`의 `user:<파일>` 단계에서 ACE-Step을 관리하는 스크립트가 실행됐으면, 그 실행에서는 스크립트의 결과를 사용합니다. 스킬 절차로 이전할 때는 사용자가 승인한 기존 스크립트를 실행 목록 밖에 보관합니다.

1. 기존 Lab의 GGUF 해시를 설치 당시 TigerKit 배포 목록과 대조해 현재 리비전을 확인합니다. 새 동기화가 배포 목록을 바꿨다면 이전 설치 리비전의 목록을 사용합니다. 설치 당시 목록을 확인하지 못했거나 파일이 다르면 [ACE-Step 다운로드와 설치](#ace-step-lab)의 복구 절차로 이어갑니다.
2. 설치 리비전을 현재 TigerKit 배포 목록의 `model_revision` 및 [Hugging Face 모델 저장소](https://huggingface.co/Serveurperso/ACE-Step-1.5-GGUF)의 공개 기본 브랜치 리비전과 비교합니다. 다른 커밋에서 현재 쓰는 GGUF 파일의 크기와 SHA-256을 확인합니다. 설치된 파일과 해시가 같으면 기존 파일을 사용합니다. 조회에 실패했거나 필요한 파일이나 해시가 없으면 기존 Lab을 사용하고 확인하지 못한 항목을 보고합니다.
3. 현재 쓰는 파일이 바뀌면 새 리비전, 변경 파일과 다운로드 용량을 보고합니다. TigerKit 배포 목록에서 검증한 모델·실행기 조합은 사용자 승인 후 [다운로드와 설치](#ace-step-lab) 절차로 갱신합니다. Hugging Face에만 새 리비전이 있으면 배포 목록에서 호환성을 검증할 갱신 후보로 보고합니다. 같은 해시의 파일은 재사용하고, 바뀐 파일은 임시 위치에서 해시와 대표 WAV 합성을 확인합니다. 검증이 끝난 Lab을 적용하면서 이전 사본을 복구용으로 보존합니다.

Hugging Face의 [커밋별 다운로드](https://huggingface.co/docs/huggingface_hub/en/guides/download#from-specific-version)를 사용합니다. 공개 기본 브랜치는 후보 조회에 쓰고, 설치에는 TigerKit이 검증한 커밋을 지정합니다.

<a id="ace-step-lab"></a>
### ACE-Step 다운로드와 설치

`tk-sync`가 승인된 설치와 검증을 맡습니다. Lab에는 Metal용 `ace-lm`과 `ace-synth`, 2B Turbo Q4_K_M GGUF와 플래너·텍스트 인코더·VAE용 GGUF, 모델 링크, 오프라인 sandbox 프로필이 들어갑니다. [배포 파일 목록](../../tk-music/scripts/ace-step-files.json)이 파일별 상대 경로와 SHA-256, ACE-Step·GGML·모델 revision을 고정합니다.

경로가 이미 사용 중이거나 검사에 실패하면 원인을 확인합니다. 복원 또는 재설치 전에, 교체할 ACE-Step 파일·하위 경로와 로컬 해시 기록을 확인합니다. 공유 `lab`에 함께 있는 자료는 제자리에 둡니다. 정확한 백업 경로를 승인받아 해당 항목을 먼저 보관하고, 작업이 실패하면 승인된 백업에서 원래 경로를 복구합니다.

최초 설치는 공개 GGUF 다운로드와 Metal 실행 파일 빌드를 기본으로 제안합니다. 승인 전에 macOS Metal, Apple 개발 도구, CMake, Python 3.12, `sandbox-exec`, `ffmpeg`·`ffprobe`와 여유 공간을 확인합니다. 빌드할 소스와 revision, 재사용할 GGUF와 다운로드 용량(전체 약 3.28 GB), 새 작업 경로와 최종 Lab 경로를 보여 줍니다.

1. [고정 GGUF 리비전](https://huggingface.co/Serveurperso/ACE-Step-1.5-GGUF/tree/666ac70204440867d8c01ba4b119cc79c95b370a)의 공개 파일은 로그인 없이 받을 수 있습니다. 이미 받은 `.gguf`는 파일 목록과 SHA-256이 같으면 재사용하고, 나머지 파일을 내려받습니다. 다운로드 URL은 `https://huggingface.co/Serveurperso/ACE-Step-1.5-GGUF/resolve/<model_revision>/<파일명>`입니다. SHA-256이 파일 목록과 하나라도 다르면 중단합니다.

2. 새 작업 경로에서 [acestep.cpp](https://github.com/ServeurpersoCom/acestep.cpp/tree/973517be024ff8b6bbd50e0adc9e308ab2ed71b3)를 복제하고 파일 목록의 `runtime_revision`을 checkout합니다. `git submodule update --init ggml`로 GGML을 가져옵니다. 두 checkout의 HEAD가 각각 `runtime_revision`, `ggml_revision`과 일치하는지 확인한 뒤 깨끗한 소스에서 빌드합니다.

   ```bash
   cmake -S "<source>" -B "<build>" -DCMAKE_BUILD_TYPE=Release \
     -DBUILD_SHARED_LIBS=OFF -DGGML_METAL=ON -DGGML_METAL_EMBED_LIBRARY=ON
   cmake --build "<build>" --target ace-lm ace-synth
   ```

3. 최종 경로는 `~/.tigerkit/artifacts/lab/ace-step`입니다. 같은 파일시스템의 새 비공개 작업 디렉터리에 소유자만 쓸 수 있는 `ace-step` 디렉터리를 만들고, 빌드한 실행 파일 두 개와 검증한 GGUF를 목록의 상대 경로에 배치합니다. `tk-music/scripts/generate.py`의 `MODEL_LINKS`대로 Lab 내부 상대 링크를 만들고, `RUNTIME_RELATIVE["sandbox"]`에 `sandbox_profile(작업 Lab의 실제 절대 경로)`를 저장합니다. 작업 Lab 밖의 소유자만 쓸 수 있는 디렉터리에, 이 Mac에서 빌드한 실행 파일 두 개의 상대 경로를 키로 하고 SHA-256을 값으로 하는 JSON 기록을 만듭니다. 기록 파일도 소유자만 쓸 수 있어야 합니다. 배포 파일 목록의 GGUF 해시는 그대로 사용합니다. 기존 파일이 검사에 실패하면 원인을 확인하고 사용자 승인 범위에서 복구합니다.
4. `python3 -B <tk-music>/scripts/generate.py --check-runtime --lab-root <작업 Lab> --local-build-record <작업 기록>`에서 `verified`를 확인합니다. 같은 Lab과 기록을 지정해 짧은 무보컬과 보컬 입력으로 WAV를 생성하고 전체 디코딩과 길이를 확인합니다. 최종 Lab과 기록 경로가 비어 있는지 재확인합니다. 프로필을 최종 절대 경로에 맞추고 Lab을 옮긴 뒤 승인된 해시 기록을 `~/.config/tiger-kit/ace-step-build-sha256.json`에 배치합니다. 두 디렉터리 모두 심볼릭 링크와 타인의 쓰기 권한을 확인합니다. 기록 배치 후 별도 경로 플래그 없이 런타임 검사를 반복하고 사용자에게 준비된 위치를 알립니다.

사용자가 Lab 복원을 선택하면 이 파일 목록과 일치하는 바이너리와 모델, 해당 바이너리에 필요한 GGML 라이브러리를 보관한 신뢰할 수 있는 사본을 확인합니다. 승인 후 사본을 기본 경로 `~/.tigerkit/artifacts/lab`의 해당 위치에 복원합니다. 모델 링크와 절대 경로를 반영한 프로필을 확인합니다. `--lab-root <복원 경로>`를 지정해 `--check-runtime`과 대표 합성을 실행하고, 기본 경로로도 런타임을 다시 확인합니다. 복원 시 배포 파일 목록의 해시를 사용합니다.

[고정 Superpowers 저작 기준](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/writing-skills/SKILL.md)의 실패 사례 우선 검증은 유지합니다(`keep`). 설치 승인과 실제 준비 검증은 TigerKit의 공통 질문 정본과 읽기 전용 검사에 적용합니다(`adapt`). 설치는 기존 동기화 흐름에서 이어갑니다(별도 실행 도구 `omit`).

## 전역 스킬 갱신과 신규·삭제 후보

`skills check -g <설치 확인된 이름…>`는 설치본을 변경하지 않고 갱신 가능 여부를 조회합니다. 설치기가 자동으로 배치할 에이전트를 고르는 대신, tk-sync는 `pending-update`에 표시된 각 스킬의 기존 에이전트와 lock의 출처·리비전·설치 방식을 확인하고 해당 범위만 지정해 갱신합니다. 별칭은 기존 이름과 출처 패키지의 스킬 이름을 각각 보존합니다. 외부 스킬은 [기존 정적 검토와 승인 절차](../../tk-artifacts/references/external-production.md)를 적용합니다. 설치 범위를 확인할 수 없으면 미해결로 보고합니다. 스크립트만 실행하면 갱신 후보를 출력하고, tk-sync가 정확한 범위에서 갱신과 검증을 이어갑니다.

Skills CLI가 목록에 `status`를 제공하는 경우 `tracked`를 기존 추적 상태로 사용합니다. 이 필드가 없는 CLI는 전역 lock과 실제 설치 경로를 대조합니다. GitHub lock의 `skillFolderHash`가 기록된 커밋 SHA와 같으면 GitHub에서 해당 커밋의 루트 트리 SHA를 조회해 대조합니다. 트리 SHA가 이미 기록돼 있으면 바로 설치본과 대조합니다. 루트 트리는 공개 GitHub API에서 조회합니다. 인증이 필요한 저장소 등에서 조회할 수 없으면 기존 설치본과 lock을 보존합니다. 목록에 여러 호스트가 묶여 있으면 각 호스트의 공유 링크나 동일한 복사본을 확인합니다. 설치 파일·출처·호스트를 확인할 수 없거나 목록과 파일이 일치하지 않으면 `unresolved`에 남깁니다. 설치 기록만 남았고 기본 설치 경로에도 파일이 없을 때 누락 후보로 분류합니다.

설치기 출력의 신규 스킬 안내 및 deleted upstream 경고를 수집하고, 같은 출처의 전역 lock 항목과 `npx skills add <저장소> --list --json`의 전체 목록을 대조합니다. 전역 lock은 기본적으로 `~/.agents/.skill-lock.json`이고, `XDG_STATE_HOME`을 설정하면 그 아래 `skills/.skill-lock.json`을 사용합니다. 설치기가 `--list --json` 조합을 지원하지 않으면 `--list`에서 전체 항목 수와 이름을 대조합니다. 출처·ref·목록 형식이 모호하거나 조회에 실패하면 `unresolved`로 남깁니다. 후보는 실행 기록과 마지막 JSON의 `pending-add`, `pending-remove`에 남깁니다.

sync 종료 후 tk-sync는 누락 도구 질문과 같은 라운드에서 저장소별 신규·삭제 후보를 별도 항목으로 제시합니다. 기본 선택은 없음입니다. 같은 이름의 다른 출처, 기존 호출 대상, 로컬 수정·의존성 및 현재 설치 대상 호스트를 대조합니다. 신규 외부 스킬은 기존 vet·설치 승인 경계를 유지합니다. 정확히 승인한 대상만 `npx skills add <저장소> --skill <이름...> -g --copy`(기록된 ref와 승인된 agent 범위 유지) 또는 `npx skills remove -g -y <이름...>`로 실행합니다. 제거 직전 lock 출처와 이름을 재확인하고 필요한 백업을 보존합니다. 선택하지 않은 항목은 유지하며 실행 후 실제 lock과 설치 상태를 확인합니다. 전역 --prune은 portable installed-content hash 부재로 건너뛸 수 있으므로 대체하지 않습니다.

`tk-route`가 설치되어 있으면 route 관리 블록 재적용과 Codex 티어 파일 갱신을 별도 단계로 기록합니다. TigerKit이 Codex 전역에 설치돼 있으면 `tier-light`, `tier-standard`, `tier-top` 프로필을 확인합니다. Codex App Server의 전체 `model/list`에서 모델과 effort가 확인된 누락 프로필을 생성합니다. 기존 프로필의 두 키는 위임 규칙 관리 블록이 활성화된 경우에만 원본을 백업한 뒤 갱신합니다. 변경 대상에 소유자 쓰기 권한이 없거나 macOS 확장 ACL이 있으면 원본을 보존하고 실패로 기록합니다. macOS 확장 속성은 임시 파일에 복사한 뒤 이름과 값이 일치할 때만 원본을 교체합니다. 복사나 확인에 실패하면 원본을 보존하고 실패로 기록합니다. 별도 `CODEX_HOME`은 건너뜁니다. `tk-route` 설정의 호스트 적용이 입증되지 않으면 해당 호스트를 건너뛰고 미검증으로 표시합니다. 모델 지원을 확인할 수 없거나 소유권·쓰기 권한 검사를 통과하지 못하면 경로와 이유를 보고합니다. 그룹 또는 다른 사용자가 쓸 수 있는 설정 디렉터리는 권한을 확인한 뒤 다시 sync를 실행합니다. 파일을 갱신한 뒤 실제 위임에 반영됐는지는 새 세션에서 확인합니다.
