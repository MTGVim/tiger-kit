---
name: tk-route
description: "최신 모델의 지능과 비용을 비교하는 HTML을 만들고, 위임 모델 대응표와 현재 worktree의 위임 정책을 관리합니다."
argument-hint: "[yolo] [compare | recommend | set <inherit|light|standard|top|visual> | unset | map reset]"
---

직접 호출하거나 상위 작업에서 `yolo`를 이어받으면 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-route [yolo] [compare | recommend | set <inherit|light|standard|top|visual> | unset | map reset]
```

- `yolo` · 근거에 따라 모델과 설정을 추천합니다. 변경은 승인된 대상과 값에 한정합니다. [공통 실행 기준](../tk-writing/references/cli-arguments.md#yolo)을 적용합니다.
- `compare` · 공식 구독 요금제에서 제공하는 모델의 지능과 비용을 비교하는 HTML을 작업공간에 만듭니다. 개인 라이브러리 등록을 요청받으면 Open Artifacts에 등록합니다.
- `recommend` · 단일 추천표에서 OpenAI, Anthropic, Google을 비교하고 연결된 공급사에 ✅를 붙입니다. T3 Code에서는 새 스레드 기본값과 Top 추천값을 매번 비교합니다.
- `set <inherit|light|standard|top|visual>` · 현재 worktree의 위임 정책을 지정합니다.
- `unset` · 현재 worktree의 위임 정책 파일을 제거합니다.
- `map reset` · 사용자 대응표를 백업한 뒤 제거합니다.

이번 릴리스에서는 단독 `inherit`, `light`, `standard`, `top`을 `set`의 해당 값으로, `clear`를 `unset`으로, 단독 `reset`을 `map reset`으로 처리합니다. 다음 릴리스부터 새 문법을 사용합니다.

```text
/tk-route
/tk-route compare
/tk-route set standard
/tk-route map reset
```

모델 비교, 사용자 대응표와 현재 worktree의 위임 정책을 담당합니다. 실제 역할 선택과 위임은 해당 업무의 tk-delegation 기준을 따릅니다.

<!-- tigerkit:universal-authoring-gate -->
## 공통 저작 품질 관문

이 스킬에서 질문·메시지·설명·보고서·Markdown·HTML·대본·자막·문서·스킬 본문 등 사람이 읽는 텍스트를 **새로 작성하거나 의미·표현을 수정하기 전에**, 설치된 글쓰기 공통 참조의 [모든 저작의 공통 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 이번 작업에서 읽고 적용합니다. 최종 산출물을 인계하기 전에 같은 기준으로 원고를 검사하고 문제를 수정합니다. 현재 작업에서 읽은 기준을 재사용하고 별도 재작성 스킬·에이전트·승인 라운드 없이 기존 작성·검증·승인 절차 안에서 적용합니다. 코드·명령·식별자·기계 판독 형식·인용과 고정 문구는 보호하며, 변경·전송·발행은 원래 승인된 범위에서만 수행합니다. 작성 작업을 수행할 때만 이 기준을 추가로 읽습니다.
<!-- /tigerkit:universal-authoring-gate -->

# 위임 모델 추천과 worktree 정책

사용자 호출은 **`tk-route`**입니다. `tk-route`는 사용자 모델 대응표와 현재 worktree의 위임 티어 정책을 관리합니다. 위임 티어는 `light`, `standard`, `top`, `visual`입니다. 이름으로 호출할 때는 각 이름 앞에 `tier-`를 붙입니다. 새 세션의 기본 모델·effort는 사용자가 별도로 선택하면 적용합니다.

실제 업무에서 역할별 티어 선택과 독립 리뷰의 정본은 [위임 계약](../tk-delegation/references/delegation.md)입니다. 저장된 모델 설정은 사용자 대응표에서 읽습니다. 파일이나 티어 설정이 없으면 미설정으로 표시합니다. 대응표를 조회하거나 추천할 때 [선정 원칙](references/selection.md)을 읽습니다. 사용자에게 선택·승인을 요청하기 전 [질문 기준](../tk-questioning/references/questions.md)과 [결과 전달](../tk-writing/references/delivery.md#results)을 적용합니다. 비밀을 포함할 수 있는 파일 조회와 백업 전에 [비밀 보호·지속 백업 기준](../tk-ask-repo/references/output-paths.md)을 확인합니다.

## 모델 비교

`compare`를 호출하면 [모델 비교](references/compare.md)를 읽고 최신 자료를 조사하고 작업공간에 공유용 HTML을 만들어 검증합니다. 비교 화면의 결측과 측정 조건을 표시하고, 티어 추천과 설정 변경은 `recommend`의 승인 절차에서 처리합니다.

## Visual 사용법

모션·이미지·영상의 기획, 제작, 시각 검증을 위임할 때 `visual`을 사용합니다. `/tk-route recommend`에서 Visual만 요청해도 됩니다. 선택한 모델과 effort는 제작을 맡는 에이전트에 적용됩니다. 이미지 생성 엔진이나 렌더러는 개별 제작 스킬에서 정합니다. `/tk-route set visual`은 해당 worktree의 모든 위임을 Visual로 고정하므로 시각 작업에만 쓰려면 이 명령을 생략합니다.

Visual 설정을 해제하려면 해당 공급자와 범위를 확인하고 승인 후 `python3 scripts/route_mode.py apply --unset openai.visual`처럼 해당 칸만 제거합니다. 기존 호스트 프로필은 보존합니다. 대응표가 비어 있으면 남은 Visual 프로필을 무시하고 Top을 사용합니다. worktree에 명시한 정책은 별도로 유지합니다.

## worktree 위임 정책

인자 없는 `tk-route`는 사용자 대응표와 worktree 정책 상태를 읽습니다. `recommend`는 최신 근거를 조사해 사용자 대응표 변경을 제안합니다. 승인된 경우에만 대응표를 갱신합니다. `map reset`은 v2 사용자 대응표 파일만 안전하게 백업한 뒤 제거합니다. 기존 호스트 프로필은 그대로 두며 새 모델을 채우지 않습니다. 기존 v1 또는 별도 `modes.json`은 자동 삭제하거나 이전하지 않습니다.

`set <정책>`은 `python3 scripts/route_mode.py <정책>`으로 호출해 현재 Git worktree의 `.tigerkit/route.json`에 정책 하나를 저장합니다. `unset`은 도우미의 `clear`를 호출해 그 파일만 제거합니다. 두 실행에는 [공통 worktree 쓰기 잠금](../tk-ask-repo/references/repository/references/worktree-state.md)을 적용합니다. `map reset`은 도우미의 `reset`을 호출해 사용자 대응표만 초기화합니다. 정책이 없으면 상태 조회는 파일을 만들지 않습니다.

로컬 정책은 실제 위임 직전에만 적용합니다. 정책이 없으면 원래 업무 티어를 그대로 사용합니다. `inherit`은 현재 세션 모델과 effort 상속을 요청합니다. 도우미는 정책 설정과 티어 선택만 표현하며 위임을 시작하거나 호스트 지원을 보장하지 않습니다. 호스트의 요청값, 실효 정책, 지원 상태와 실제 위임 기록을 분리하고 확인되지 않은 상태는 `unverified`로 표시합니다.

## 조회와 추천 절차

인자 없는 호출은 1단계만, `recommend`는 아래 추천 절차를 따릅니다. `set`, `unset`, `map reset`은 위에 연결된 도우미를 실행하고 결과를 확인한 뒤 종료합니다.

1. **조회**: `python3 scripts/route_mode.py status`를 읽기 전용으로 실행합니다. 저장된 모델·effort, 미설정 티어, 로컬 정책의 요청값·실효값을 구분합니다. 호스트 지원과 실제 위임 결과는 별도 상태로 두고 확인하지 못하면 `unverified`로 표시합니다. `recommend`에서는 전체 상태 출력을 내부 조회에 사용하고, 개인 설정과 변경안은 2단계에서 연결을 확인한 호스트만 표시합니다. 조회로 파일을 만들거나 위임·인증 변경을 하지 않습니다. v1 설정은 읽기 전용 이전 미리보기와 함께 `migration required`로 표시합니다.
2. **추천 대상과 비교 문서**: [호스트 안내](references/hosts.md#configured-hosts)에 따라 사용자가 설정한 공급자와 호스트를 읽기 전용으로 확인합니다. [비교 문서](references/compare.md#recommendation-evidence)를 만들고 HTML과 데이터를 검증합니다. 개인 Page 등록은 사용자가 명시적으로 요청한 경우에만 진행합니다. 세 공급사의 공개 자료로 검증한 `research.json`을 [계산 스크립트](references/selection.md#recommendation-calculator)에 전달합니다. T3 Code에서는 [현재 프로젝트의 새 스레드 기본값](references/hosts.md#t3-code)도 읽기 전용으로 조회합니다.
3. **추천표**: 검증한 비교 문서 링크와 [단일 추천표](references/selection.md#option-preview)를 제시합니다. Standard와 Top은 한 설정씩, Visual은 추천과 다른 모델이 있을 때만 바로 아래에 `↳ 대안 모델`을 표시합니다. Visual만 요청하면 해당 행들만 보여 줍니다. 연결된 호스트가 없으면 공개 비교로 마칩니다.
4. **후보 평가**: [추천 표](references/selection.md#recommendation-output)에 현재값, 제안값과 이유를 표시합니다. 미리보기와 달라진 값은 이유를 밝힙니다. 비교에 사용한 수치와 조건은 표에서 연결한 비교 문서에 둡니다.
5. **승인 경계**: 추천만 요청받으면 비교와 권고로 마칩니다. 적용할 때는 사용자가 바꾸려는 항목별로 비밀 없는 diff, 대상, 백업·복원, 검증 방법을 한 번에 보여 주고 누락된 승인만 한 번 받습니다. 일반 티어를 추천하면서 현재 호스트의 Top 변경을 제안하거나 T3 Code의 일반 티어를 추천할 때는 [새 세션 기본값](references/hosts.md#session-defaults)도 Top 추천값과 비교합니다. 계산 결과의 `session_default_candidate`를 사용합니다. 두 값이 다르고 지원이 확인되면 새 스레드 행의 제안 칸에 모델과 effort만 표시합니다. 일치하면 일치 사실을 알립니다. 후보나 지원을 확인할 수 없으면 변경을 보류하고 이유를 적습니다.
6. **적용 및 검증**: 승인된 칸만 저장합니다. 같은 호출에서 [호스트 설정 절차](#route-host-setup)에 따라 승인된 프로필과 위임 규칙을 적용하고 원본을 백업합니다. 새 세션 기본값은 명시적으로 승인한 모델·effort와 범위에만 적용합니다. 호스트별 절차에서 대상·값·영향을 다시 대조하고 같은 변경에 대한 승인을 재사용합니다. 설정 파일, 새 세션에서 읽힌 값, 실제 위임의 실효값을 각각 확인하고 실패 또는 미검증 상태를 보고합니다.

사용자가 명시적으로 상태 조회만 요청한 경우에는 1단계만 수행합니다. 사용자가 변경까지 승인했더라도 외부 배포, 인증 수정, 다른 프로필의 변경을 승인으로 확대하지 않습니다.

## 평가 기준 및 결과 양식

후보를 고르기 전에 [선정 기준과 effort 상한](references/selection.md#recommendation-perspectives)을 적용합니다. Standard와 Top에서 Astra·Fable은 제외합니다. [Visual](references/selection.md#visual)은 공급사별로 한 설정만 승인 범위에 포함합니다. Visual만 요청하면 새 세션 기본값 변경은 건너뜁니다. 현재 설정은 실제 effort로 표시합니다. 승인된 모델·effort는 위임에 사용할 호스트 프로필에 저장합니다.

추천 표와 비교 문서에 넣을 항목은 [추천 출력](references/selection.md#recommendation-output)을 따릅니다. 모델 변경과 구식 Codex 별칭 정리는 별개 항목으로 표시하고 명시적으로 승인한 항목만 적용합니다.

판정은 세 가지입니다.
- `변경 제안`: 같은 측정 조건에서 확인한 이점 또는 명시된 사용자 운영 정책에 따라 변경을 제안합니다. 미설정 티어에는 최신 근거가 뒷받침하는 첫 설정을 제안합니다.
- `후보만 제시`: 출시·다른 effort·커뮤니티 사례에서 가능성이 있지만 현재값 대비 직접 비교 우위가 입증되지 않은 상태입니다.
- `유지`: 비교 조건이 부족하거나 변경의 이점이 충분히 확인되지 않았습니다.

실효 구현·리뷰 신뢰성은 작업 범위, 실패·재시도·조기 종료, 검증 통과 여부를 따로 판단합니다. 좁은 구현 성공 사례를 독립 리뷰 품질의 증거로 확장하지 않습니다. Terra 6.1의 Effort 변경 위험은 [ADR 0009](../../docs/adr/0009-route-mode-terra-retrial.md)의 관찰과 미검증 구분을 유지합니다. 새 정책 결정은 [ADR 0010](../../docs/adr/0010-route-mode-single-mapping.md)을 따릅니다.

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

현재 Codex 계정의 정확한 모델 ID는 [Codex 카탈로그 대조](references/hosts.md#codex-모델-카탈로그-대조)에 따라 확인합니다. `luna`, `terra`, `sol`을 이름만 보고 치환하지 않습니다. 정확한 ID/effort와 현재 호스트 적용 가능성을 확인하지 못한 모델은 승인된 설정에도 강제로 쓰지 않습니다. Claude Code, Codex 및 Hermes 세부 절차는 [호스트 안내](references/hosts.md)와 [Hermes 안내](references/hermes-setup.md)를 따릅니다.

## 적용 및 실제 검증

기존 설정의 소유권·심볼릭 링크 여부를 확인하고 변경 대상의 정확한 경로, 키, 비밀 없는 전후 diff와 복원 경로를 제시합니다. 인증 정보를 출력하거나 원본 설정에서 따로 추출하지 않습니다. 설정 파일 전체를 백업할 때는 사용자 소유의 제한된 경로에 저장합니다. 사용자 설정은 설치 패키지나 저장소에 기록하지 않습니다. 기존 백업/적용 기록은 사용자 설정 경로의 `backups/`, `applied/`에 둡니다. 확인되지 않은 기록을 근거로 이미 적용됐다고 판단하지 않습니다.

호스트 설정 변경 전에는 정확한 모델 ID·effort를 검증하고, Codex는 모델 카탈로그와 실효 agent TOML을 각각 확인합니다. Hermes의 현재 프로필·백엔드, Claude Code와 Codex의 사용자 수준 에이전트 정의·티어 선택 규칙을 별개로 검사합니다. 프로필과 규칙을 변경할 때에는 동등한 규칙이 있으면 중복 생성하지 않습니다. 복구는 자신이 변경한 범위와 지문이 확인된 원본만 사용합니다.

검증은 (1) 단일 표와 별칭 검사, (2) 파일 생성, (3) 현재 호스트 프로필 로드, (4) 위임 티어의 실제 선택, (5) 호스트가 기록한 실효 모델·effort를 분리합니다. 단순 조회에서 새 위임을 하지 않고 **적용 승인 후에만** 적용한 티어에 짧은 읽기 전용 위임을 실행합니다. 자식의 자기 보고만으로 `verified`라고 하지 않습니다. 현재 세션이 설정을 재로드하지 않았다면 `unverified`이고, 재로드 뒤 값이 다르면 `mismatch`입니다. Terra 시범 검증은 모델과 effort를 새 세션 시작부터 고정하며 중간 변경을 피합니다.

## 회귀 확인

- `tk-route`의 recommend 흐름은 조회 → 검증한 로컬 비교 문서 → 추천표 → 설정 변경 승인 순서로 진행됩니다. 조회와 미리보기에서 설정을 쓰거나 위임을 시작하지 않습니다.
- 적용 요청이 있으면 추천표에서 확정한 범위로 설정 변경 승인을 확인합니다. 별도 모드를 묻지 않고, 사용자가 선택한 Visual 대안은 해당 공급사에만 반영합니다.
- 기본 표에 세 공급사와 버전이 표시되고 연결이 확인된 공급사만 ✅로 표시되는지 확인합니다. 동일한 Light는 생략하고, 근거가 부족하거나 상한을 넘은 설정의 이유를 밝힙니다.
- [계산 결과](references/selection.md#recommendation-calculator)가 비교 JSON과 일치하는지 확인합니다. 현재값보다 낮아지는 지표와 적용에 필요한 근거가 비어 있는 항목을 표시합니다.
- Light는 `low`, Standard와 Top은 `medium`과 `high`만 제안합니다. Visual은 `low`, `medium`, `high`를 비교합니다. 기존 `xhigh` 이상은 현재값에 표시합니다.
- 저장 파일에 모드 키가 없어야 하고 능력 티어 `standard`는 유지되어야 합니다.
- 벤치마크 결측·호스트 불일치·별칭 미확인 시 추측하거나 자동 적용하지 않아야 합니다.
- v1의 활성 실효값·override를 이전 미리보기에서 보존하고 비활성 모드가 소실됨을 명시해야 합니다.
- 제안은 별도 `변경 제안`·`후보만 제시`·`유지`로 구분합니다. 연결되지 않은 공급사는 공개 자료 비교에만 포함합니다.
- T3 Code에서는 위임 티어를 유지해도 새 스레드와 Top의 모델 또는 effort가 다르면 그 차이를 알리고, 요청받은 기본값 변경만 승인 범위에 넣습니다. 상속한 값까지 일치하면 묻지 않고, 실효값을 확인하지 못하면 변경을 보류합니다. 현재 스레드의 일회성 선택은 비교에서 제외합니다.
- 위임 티어만 승인하면 세션 기본값을 보존합니다. 새 세션 기본값을 현재 프로젝트만 승인하면 그 프로젝트에 적용합니다. 앱의 프로젝트·환경 설정과 실제 위임 값을 각각 확인합니다.

<a id="route-host-setup"></a>
## 호스트 설정 적용

일반 `tk-update`는 기존 위임 규칙과 프로필을 보존합니다. 사용자 설정에 위임 규칙을 추가하거나 바꿀 때는 아래 호스트별 적용 절차를 따릅니다. 관리 구역이 겹치거나 마커가 Markdown 코드 블록 안에 있으면 파일을 보존하고 적용을 중단합니다. 목록·HTML과 섞여 코드 블록의 경계가 불분명하면 코드 예시를 명시적으로 닫고 마커를 문서 최상위에 둡니다.

Codex에서는 Python 3.11 이상과 Codex App Server가 필요합니다. 먼저 정확한 모델 ID·effort, 실제 지침 파일, 대상 TOML을 읽기 전용으로 확인합니다. 승인 후 `route_mode.py apply --set PROVIDER.TIER=MODEL:EFFORT`로 승인된 칸만 저장합니다.

- `route_mode.py codex-profiles --create-missing --tier <티어>`로 변경 대상을 확인한 뒤 같은 명령에 `--apply`를 붙여 반영합니다. 승인된 티어마다 `--tier`를 지정합니다. 파일을 적용하기 전 `plan --provider openai`로 승인된 모델·effort와 저장값이 일치하는지 대조하고 `codex-profiles --snapshot --tier <티어>`로 대상 지문을 받습니다. 미리보기와 실제 적용에 같은 `--expected-state '<지문 JSON>'`을 전달합니다. 기존 관리 프로필은 모델과 effort만 변경하고, 파일이 없으면 지원을 확인한 뒤 생성합니다. 기존 비관리 프로필과 사용자 지정 `CODEX_HOME`은 승인한 파일을 직접 편집하고 확인합니다.
- 프로필이 준비된 뒤, 관리 규칙 설치나 갱신도 승인받았다면 `route_mode.py rule on --host codex --file <지침 파일의 절대 경로>`로 적용합니다. `AGENTS.override.md`가 활성 파일이면 그 파일을 확인합니다. 이미 동등한 사용자 규칙이 있으면 그 규칙을 사용합니다. 등록된 프로필이 없는 티어는 기존 호스트 또는 사용자 설정을 따릅니다.
- Claude Code와 Hermes는 [호스트 안내](references/hosts.md)와 [Hermes 안내](references/hermes-setup.md)의 파일 및 재로드 절차를 같은 추천 호출에서 적용합니다. 실제 실행 검증은 호스트별 절차를 따릅니다.

새 세션 기본값 적용은 [호스트별 기본값 설정](references/hosts.md#session-defaults)을 따릅니다. 사용자가 다른 티어에 맞춰 달라고 명시하면 그 티어의 저장값과 실제 앱의 지원을 확인한 뒤 승인된 범위에 적용합니다.

`route_mode.py effective`는 저장된 대응표를 읽기 전용으로 출력합니다. 저장된 대응표와 위임 설정은 이 스킬의 명시적인 설정 절차에서 적용합니다. 새 세션 기본값은 승인한 `tk-route` 호출에서 한 번 적용하며, 이후 위임 티어가 바뀔 때마다 따라가게 설정하지 않습니다.
