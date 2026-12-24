---
name: tk-route
description: "최신 모델의 지능과 비용을 비교하는 HTML을 만들고, 위임 모델 대응표와 현재 worktree의 위임 정책을 관리합니다."
argument-hint: "[compare | recommend | set <inherit|light|standard|top|visual> | unset | map reset]"
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-route [compare | recommend | set <inherit|light|standard|top|visual> | unset | map reset]
```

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

## 공통 저작 품질 관문

사람이 읽는 글을 쓰거나 고칠 때만 설치된 [저작 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 먼저 읽고 적용합니다. 같은 작업에서 읽은 기준은 재사용하고 인계 전에 검사해 고칩니다. 코드·명령·식별자·기계 판독 형식·인용·고정 문구를 보존합니다. 기존 작성·검증·승인 절차에서 승인된 변경·전송·발행만 합니다.

# 위임 모델 추천과 worktree 정책

사용자 호출은 **`tk-route`**입니다. `tk-route`는 사용자 모델 대응표와 현재 worktree의 위임 티어 정책을 관리합니다. 위임 티어는 `light`, `standard`, `top`, `visual`입니다. 이름으로 호출할 때는 각 이름 앞에 `tier-`를 붙입니다. 새 세션의 기본 모델·effort는 사용자가 별도로 선택하면 적용합니다.

실제 업무에서 역할별 티어 선택과 독립 리뷰의 정본은 [위임 계약](../tk-delegation/references/delegation.md)입니다. 저장된 모델 설정은 사용자 대응표에서 읽습니다. 파일이나 티어 설정이 없으면 미설정으로 표시합니다. 대응표와 정책만 조회할 때는 아래 [조회 절차](#조회와-추천-절차)를 따릅니다. 위임은 사용자 override와 실효 정책을 따릅니다. 이름으로 선택할 때는 로드된 티어와 해당 프로필의 모델·effort를 사용합니다. 모델 비교·추천, 후보나 effort 상한 평가, 모델 변경안 작성과 적용 전에는 [선정 원칙](references/selection.md)을 읽습니다. 사용자에게 선택·승인을 요청하기 전 [질문 기준](../tk-questioning/references/questions.md)과 [결과 전달](../tk-writing/references/delivery.md#results)을 적용합니다. 비밀을 포함할 수 있는 파일 조회와 백업 전에 [비밀 보호·지속 백업 기준](../tk-ask-repo/references/output-paths.md)을 확인합니다.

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

인자 없는 호출은 1단계만 수행합니다. 모델 추천이나 추천값 적용을 준비할 때는 [추천 절차와 판단](references/recommendation.md)의 승인 조건을 먼저 확인합니다. `set`, `unset`, `map reset`은 위에 연결된 도우미를 실행하고 결과를 확인한 뒤 종료합니다.

설정을 바꿨거나 `compare`로 비교 페이지를 만들었으면 마지막 응답은 [종결 카드](../tk-writing/references/delivery.md#closure-card)로 시작합니다. 제목은 `🎛️ 위임 설정을 바꿨습니다`나 `🎛️ 모델 비교 페이지를 만들었습니다`이고 진행 줄은 생략합니다. 상태 조회와 승인받기 전의 추천에는 비교 페이지를 함께 만들었어도 쓰지 않습니다.

1. **조회**: `python3 scripts/route_mode.py status`를 읽기 전용으로 실행합니다. 일반 위임 직전에 공급사가 확정됐으면 `status --provider <anthropic|openai|google>`로 해당 표와 현재 정책만 새로 확인합니다. 공급사가 불분명하거나 전체 조회·추천이 필요하면 필터를 생략합니다. 저장된 모델·effort, 미설정 티어, 로컬 정책의 요청값·실효값을 구분합니다. 표 아래 `profile files` 줄은 Claude Code와 Codex의 사용자 수준 티어 프로필에 적힌 모델·effort를 대응표와 대조한 결과이므로 `일치`와 `다름`은 그대로 사용합니다. `확인 못함`인 티어는 그 파일을 직접 확인합니다. 저장소의 `.claude/agents`처럼 프로젝트에 둔 같은 이름의 정의는 따로 확인합니다. 호스트 지원과 실제 위임 결과는 별도 상태로 두고 확인하지 못하면 `unverified`로 표시합니다. `recommend`에서는 전체 상태 출력을 내부 조회에 사용하고, 개인 설정과 변경안은 2단계에서 연결을 확인한 호스트만 표시합니다. 조회로 파일을 만들거나 위임·인증 변경을 하지 않습니다. v1 설정은 읽기 전용 이전 미리보기와 함께 `migration required`로 표시합니다.

`recommend`는 조회에 이어 [추천 절차와 판단](references/recommendation.md)을 읽고 자료 수집부터 승인·검증까지 해당 단계를 적용합니다. 비교 문서에 넣을 항목을 정하거나 후보를 평가할 때도 [평가 기준](references/recommendation.md#평가-기준-및-결과-양식)을 확인합니다.

사용자가 명시적으로 상태 조회만 요청한 경우에는 1단계만 수행합니다. 사용자가 변경까지 승인했더라도 외부 배포, 인증 수정, 다른 프로필의 변경을 승인으로 확대하지 않습니다.

현재 Codex 계정의 정확한 모델 ID는 [Codex 카탈로그 대조](references/hosts.md#codex-모델-카탈로그-대조)에 따라 확인합니다. `luna`, `terra`, `sol`을 이름만 보고 치환하지 않습니다. 정확한 ID/effort와 현재 호스트 적용 가능성을 확인하지 못한 모델은 승인된 설정에도 강제로 쓰지 않습니다. Claude Code, Codex 및 Hermes 세부 절차는 [호스트 안내](references/hosts.md)와 [Hermes 안내](references/hermes-setup.md)를 따릅니다.

<a id="route-host-setup"></a>
## 호스트 설정 적용

정책·대응표·호스트 설정을 변경하기 전, 내부 도우미의 쓰기 범위나 저장 형식을 확인할 때, 구 설정을 발견하거나 이전할 때는 [설정 저장과 검증](references/settings.md)을 먼저 읽습니다. 원본과 승인 밖 설정을 보존하고 호스트별 적용·검증 범위를 지킵니다. 일반 `tk-update`는 기존 규칙과 프로필을 유지합니다.

추천·설정의 검증에는 [회귀 확인](references/regression.md)을 적용합니다. 조회·미리보기는 읽기 전용이며 실제 위임 시험은 적용 승인 후 해당 티어에서만 수행합니다.
