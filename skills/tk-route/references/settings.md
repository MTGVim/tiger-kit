# 설정 저장과 검증

## 내부 도우미와 저장 형식

```bash
python3 scripts/route_mode.py status
python3 scripts/route_mode.py inherit
python3 scripts/route_mode.py light
python3 scripts/route_mode.py standard
python3 scripts/route_mode.py top
python3 scripts/route_mode.py visual
python3 scripts/route_mode.py clear
python3 scripts/route_mode.py resolve --tier standard --delegation
python3 scripts/route_mode.py reset
python3 scripts/route_mode.py path
python3 scripts/route_mode.py validate
python3 scripts/route_mode.py plan --provider openai
python3 scripts/route_mode.py migrate                # 읽기 전용 미리보기
python3 scripts/route_mode.py migrate --save --accept-inactive-modes  # 마이그레이션 승인 후
python3 scripts/route_mode.py apply --set openai.visual=gpt-6.3-astra:medium  # 해당 설정을 승인한 경우의 예시
python3 scripts/route_mode.py apply --set openai.standard=gpt-6.2-sol:medium  # 변경 승인 후
python3 scripts/route_mode.py apply --unset openai.standard             # 저장한 티어 설정 제거 승인 후
python3 scripts/route_mode.py rule status --file /absolute/path/to/AGENTS.md      # 구형·신형 마커를 모두 인식
python3 scripts/route_mode.py rule migrate --file /absolute/path/to/AGENTS.md --host codex  # 별도 승인 후 마커만 이전
```

내부 명령에 붙는 인자는 사용자 스킬 호출 인자가 아닙니다. `status`, `path`, `plan`, `validate`, 기본 `migrate`, `rule status`, `resolve`는 읽기 전용입니다. 다섯 정책 명령은 `.tigerkit/route.json`만 저장하고 `clear`는 그 파일만 제거합니다. `reset`, `apply`, `migrate --save`, `rule on/off/migrate`는 각자 소유한 범위만 변경합니다. 지침 블록은 `TIGERKIT_ROUTE_MODE_BEGIN/END`를 사용합니다. 기존 `route-mode:begin/end`도 인식하며 `rule migrate`는 승인 후 본문을 보존하고 마커만 바꿉니다. `derive`, `derive --save`, 모드 `use`·`add`·`list`·`update <mode>`는 지원하지 않습니다.

사용자 대응표는 `ROUTE_MODE_CONFIG` 또는 `$XDG_CONFIG_HOME/route-mode/routes.json` (XDG 설정이 없으면 `~/.config/route-mode/routes.json`)입니다. **v2 설정**에는 `version`, `tiers`, `efforts`, 단일 `providers`와 `overrides`만 둡니다. 기존 `providers`에 저장된 칸을 그대로 읽고, 승인받은 칸만 추가하거나 바꿉니다. `standard`라는 **티어 키**는 유지하지만 `active`, `modes.standard`, `modes.economy`, `extends`는 저장하지 않습니다. 기존 `modes.json`을 발견해도 자동 전환하지 않습니다. 선택된 과거 활성 모드의 실효값과 사용자 override를 읽기 전용으로 미리 보고하고, 사용하지 않을 과거 모드 목록과 그 설정이 새 파일로 이동하지 않는다는 점을 승인받습니다. 이전 시 원본은 보존하고 지속 백업을 만든 뒤 새 파일에 저장합니다. 이미 존재하는 새 파일은 덮어쓰지 않습니다.

## 적용 및 실제 검증

기존 설정의 소유권·심볼릭 링크 여부를 확인하고 변경 대상의 정확한 경로, 키, 비밀 없는 전후 diff와 복원 경로를 제시합니다. 인증 정보를 출력하거나 원본 설정에서 따로 추출하지 않습니다. 설정 파일 전체를 백업할 때는 사용자 소유의 제한된 경로에 저장합니다. 사용자 설정은 설치 패키지나 저장소에 기록하지 않습니다. 기존 백업/적용 기록은 사용자 설정 경로의 `backups/`, `applied/`에 둡니다. 확인되지 않은 기록을 근거로 이미 적용됐다고 판단하지 않습니다.

호스트 설정 변경 전에는 정확한 모델 ID·effort를 검증하고, Codex는 [모델 카탈로그](codex-catalog.md)와 실효 agent TOML을 각각 확인합니다. Hermes의 현재 프로필·백엔드, Claude Code와 Codex의 사용자 수준 에이전트 정의·티어 선택 규칙을 별개로 검사합니다. 프로필과 규칙을 변경할 때에는 동등한 규칙이 있으면 중복 생성하지 않습니다. 복구는 자신이 변경한 범위와 지문이 확인된 원본만 사용합니다.

검증은 (1) 단일 표와 별칭 검사, (2) 파일 생성, (3) 현재 호스트 프로필 로드, (4) 위임 티어의 실제 선택, (5) 호스트가 기록한 실효 모델·effort를 분리합니다. 단순 조회에서 새 위임을 하지 않고 **적용 승인 후에만** 적용한 티어에 짧은 읽기 전용 위임을 실행합니다. 자식의 자기 보고만으로 `verified`라고 하지 않습니다. 현재 세션이 설정을 재로드하지 않았다면 `unverified`이고, 재로드 뒤 값이 다르면 `mismatch`입니다. Terra 시범 검증은 모델과 effort를 새 세션 시작부터 고정하며 중간 변경을 피합니다.

<a id="route-host-setup"></a>
## 호스트 설정 적용

일반 `tk-update`는 기존 위임 규칙과 프로필을 보존합니다. 사용자 설정에 위임 규칙을 추가하거나 바꿀 때는 아래 호스트별 적용 절차를 따릅니다. 관리 구역이 겹치거나 마커가 Markdown 코드 블록 안에 있으면 파일을 보존하고 적용을 중단합니다. 목록·HTML과 섞여 코드 블록의 경계가 불분명하면 코드 예시를 명시적으로 닫고 마커를 문서 최상위에 둡니다.

Codex에서는 Python 3.11 이상과 Codex App Server가 필요합니다. 먼저 정확한 모델 ID·effort, 실제 지침 파일, 대상 TOML을 읽기 전용으로 확인합니다. 승인 후 `route_mode.py apply --set PROVIDER.TIER=MODEL:EFFORT`로 승인된 칸만 저장합니다.

- `route_mode.py codex-profiles --create-missing --tier <티어>`로 변경 대상을 확인한 뒤 같은 명령에 `--apply`를 붙여 반영합니다. 승인된 티어마다 `--tier`를 지정합니다. 파일을 적용하기 전 `plan --provider openai`로 승인된 모델·effort와 저장값이 일치하는지 대조하고 `codex-profiles --snapshot --tier <티어>`로 대상 지문을 받습니다. 미리보기와 실제 적용에 같은 `--expected-state '<지문 JSON>'`을 전달합니다. 기존 관리 프로필은 모델과 effort만 변경하고, 파일이 없으면 지원을 확인한 뒤 생성합니다. 기존 비관리 프로필과 사용자 지정 `CODEX_HOME`은 승인한 파일을 직접 편집하고 확인합니다.
- 프로필이 준비된 뒤, 관리 규칙 설치나 갱신도 승인받았다면 `route_mode.py rule on --host codex --file <지침 파일의 절대 경로>`로 적용합니다. `AGENTS.override.md`가 활성 파일이면 그 파일을 확인합니다. 이미 동등한 사용자 규칙이 있으면 그 규칙을 사용합니다. 등록된 프로필이 없는 티어는 기존 호스트 또는 사용자 설정을 따릅니다.
- Claude Code와 Hermes는 [호스트 안내](hosts.md)와 [Hermes 안내](hermes-setup.md)의 파일 및 재로드 절차를 같은 추천 호출에서 적용합니다. 실제 실행 검증은 호스트별 절차를 따릅니다.

새 세션 기본값 적용은 [호스트별 기본값 설정](session-defaults.md#session-defaults)을 따릅니다. 사용자가 다른 티어에 맞춰 달라고 명시하면 그 티어의 저장값과 실제 앱의 지원을 확인한 뒤 승인된 범위에 적용합니다.

`route_mode.py effective`는 저장된 대응표를 읽기 전용으로 출력합니다. 저장된 대응표와 위임 설정은 이 스킬의 명시적인 설정 절차에서 적용합니다. 새 세션 기본값은 승인한 `tk-route` 호출에서 한 번 적용하며, 이후 위임 티어가 바뀔 때마다 따라가게 설정하지 않습니다.
