# 호스트별 출발점

2026-11-17 사용자 제공 조사 자료의 요약입니다. 현재 호스트 문서와 도구 스키마로 다시 확인한 뒤 적용합니다.

| 호스트 | 설정 위치 | 모델 및 effort | 주의 사항 |
|---|---|---|---|
| Claude Code | `~/.claude/agents/tier-<티어>.md` | frontmatter `model`, `effort` | 호출 인자 및 `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`, `CLAUDE_CODE_EFFORT_LEVEL`의 우선순위를 확인합니다. |
| Codex | `~/.codex/agents/tier-<티어>.toml` | `model`, `model_reasoning_effort` | 에이전트 파일, 호출값, 기본값과 부모 세션의 우선순위를 확인합니다. 스킬 자체의 모델 지정과 혼동하지 않습니다. |
| Hermes | 활성 Hermes 프로필의 `config.yaml` 아래 `delegation.backends.model_map.options` | `name`, `description`, `provider`, `model`, `reasoning_effort` | [Hermes 전용 설정·검증](hermes-setup.md)에 따라 0.22.5 이상·프로필별 설치·`hermes delegation config`·새 CLI 세션·`delegate_task.option`과 결과 route를 확인합니다. |

출처: [Claude Code subagents](https://code.claude.com/docs/en/sub-agents), [model configuration](https://code.claude.com/docs/en/model-config), [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents), [Hermes advanced delegation](https://hermes-agent.nousresearch.com/docs/plugins/advanced-delegation).

사용자 제공 Claude Code 실험에서는 파일 변경 직후 같은 턴의 위임에 이전 정의가 사용됐으며, /reload-plugins 뒤 새 값이 반영됐습니다. 세션의 subagents/agent-<id>.jsonl에서 assistant의 message.model과 effort, .meta.json의 agentType을 대조했습니다. 이번 저장소 변경에서는 호스트별 실행을 재현하지 않았습니다. 같은 방법이 현재 호스트에서도 유효한지 확인합니다.

선택 이름은 tier-light, tier-standard, tier-top, tier-visual이며 Hermes의 선택지형 호스트는 light, standard, top, visual을 사용합니다. 지원되지 않는 effort는 unverified로 남깁니다.

<a id="configured-hosts"></a>
## 추천에 포함할 호스트

기본 추천표에는 OpenAI, Anthropic, Google을 모두 표시합니다. 현재 실행 중인 호스트 또는 설치와 계정·프로필의 사용 가능 상태를 읽기 전용으로 확인한 공급사에만 ✅를 붙입니다. 카탈로그나 과거 대응표, 실행 파일 존재만으로 연결을 판단하지 않습니다. 예를 들어 Antigravity CLI에서 사용 가능해도 T3 Code의 공급자가 비활성 상태라면 표 아래에 확인한 환경을 구분합니다. 연결 표시는 개별 모델 접근이나 실제 위임 성공을 보장하지 않습니다. 상태를 확인하지 못한 공급사도 공개 자료 비교에 포함하되 변경안과 승인 대상에서는 제외합니다.

## Codex의 프로필 로드와 실제 선택

[Codex subagents 공식 문서](https://learn.chatgpt.com/docs/agent-configuration/subagents)에 따르면 사용자 custom agent는 `~/.codex/agents/`의 standalone TOML 파일로 정의할 수 있습니다. 필수 키는 `name`, `description`, `developer_instructions`이며 모델과 effort는 `model`, `model_reasoning_effort`를 사용합니다. 이름의 정본은 `name`입니다. 파일에 지정한 모델과 effort의 우선순위 및 지원 범위를 현재 문서와 대조합니다.

현재 호출 도구의 스키마에 이름 선택 인자가 없다는 사실과 호스트 전체의 custom agent 지원 여부는 별개입니다. 먼저 실제 클라이언트 버전과 현재 문서로 지원 여부를 확인합니다. 파일 작성·TOML 검사, 세션의 agent_type 목록 등 로드 증거, 이름을 선택한 실제 위임 실행과 호스트 기록을 따로 확인합니다. 파일이나 목록만으로 실행을 검증했다고 보고하지 않습니다. 현재 세션에서 이름이 보이지 않으면 새 세션이나 확인된 reload 후 다시 확인하고, 그래도 선택 또는 실효값 확인이 불가능하면 unverified로 둡니다. 사용자 수준 지침의 실제 로드 여부와 동등한 티어 선택 규칙도 검사합니다.

## Codex 모델 카탈로그 대조

[Codex App Server 공식 `model/list`](https://learn.chatgpt.com/docs/app-server)은 현재 인증·공급자에 따라 `model`, `id`, `supportedReasoningEfforts`, `hidden`을 반환합니다. 상태 조회에서 이 목록을 **읽기 전용**으로 확인합니다. 모델 ID가 목록에 존재한다는 사실과 실제 위임 실행 성공은 별도 결과입니다.

1. 현재 사용 중인 Codex 계정·공급자 및 `CODEX_HOME`(또는 기본 사용자 설정 위치)을 확인합니다. 단일 대응표의 OpenAI light/standard/top/visual 값과 `agents/tier-light.toml`, `agents/tier-standard.toml`, `agents/tier-top.toml`, `agents/tier-visual.toml`에 실제로 저장된 `model` 및 `model_reasoning_effort`를 원본 변경 없이 확인합니다. 파일이 없거나 다른 이름의 agent라면 해당 사실을 표시하며 임의로 생성하지 않습니다. 비밀 파일과 인증 값은 출력하지 않습니다.
2. 현재 Codex App Server의 `model/list`를 호출합니다. `includeHidden: true`로 숨김 모델도 포함하고 `nextCursor`가 없어질 때까지 모든 페이지를 조회합니다. 별도 공급자를 사용하는 경우 현재 설정에 맞는 `modelProvider`를 사용합니다. 인증·provider 오류, 부분 페이지만 성공, 호스트 조회 기능 부재는 `unverified`로 표시합니다. 별도 작업 스레드나 추론 요청은 만들지 않습니다.
3. 대응표와 agent에 저장된 각 모델 값은 카탈로그 항목의 **`model` 문자열과 문자 단위로 정확히 비교**합니다. `id` 또는 `displayName`을 `model`의 대용으로 사용하지 않습니다. `luna`와 `gpt-6-luna`, `terra`와 `gpt-6.1-terra`처럼 의미가 유사한 값은 명시적으로 검증된 매핑이 없다면 `alias-unresolved`입니다. 실제 agent TOML에 있는 정확한 ID가 일치한다면 원래 대응표 별칭 및 agent ID를 각각 표시합니다.
4. 일치한 모델은 `supportedReasoningEfforts`에서 해당 effort를 확인해 `supported`·`not-listed`·`unverified`로 분류합니다. 전체 카탈로그에 정확한 모델이 없으면 `not-listed`로 표시합니다. 수동 입력한 모델 ID는 목록에 없더라도 실행될 수 있으므로 `not-listed`는 `invalid`나 `unavailable`을 의미하지 않습니다. effort 정보가 없으면 미확인으로 기록합니다.
5. 각 티어마다 `대응표 모델/effort | Codex agent 모델/effort | 정확한 모델 ID 목록 결과 | effort 목록 결과 | 실제 위임 기록`을 보고합니다. 프로필을 적용하기 전에 저장된 ID가 현재 호스트에 허용되는지 점검하고, `not-listed` 또는 `alias-unresolved`이면 자동으로 유사한 다른 ID를 쓰거나 설정을 저장하지 않습니다. 마지막 열은 실제 실행 근거가 확인된 경우에만 `verified`로 기록합니다. 인증 오류, 설정과 실제 agent 파일의 불일치도 한 번에 보고하며 수정 전에 승인을 받습니다.

OpenAI 공용 API의 `/v1/models`, `codex debug models --bundled`, 저장된 `models_cache.json`, CLI의 `/model` 표시 목록은 **현재 계정의 완전한 실효 모델 목록**을 대신하지 못할 수 있습니다. 해당 결과를 현재 Codex의 모델 지원 증거로 대체하거나 `codex models list`와 같은 미확인 명령을 가정하지 않습니다. 조회가 불가능하면 이유와 `unverified`를 명시합니다.


Hermes의 `model_map`에는 위임 대상 이름을 `option`으로, `profile_routes`에는 `profile`로 전달합니다. 현 연동 도구의 스키마 제한과 Hermes CLI의 기능 지원은 분리합니다. 현재 세션에 옛 스키마가 남아 있으면 새 세션으로 확인합니다.


<a id="session-defaults"></a>
## 새 세션 기본값 설정

기본값을 비교할 때는 실제 앱과 적용 범위, 새 세션의 실효값과 기본 관점 Standard의 모델 ID와 effort를 표시합니다. 값이 다르면 변경 여부를 독립 항목으로 승인받습니다. 기본 Standard 후보가 다른 위임 관점의 저장값과 다르면 둘을 각각 표시합니다. 비교할 후보나 호스트 지원을 확인할 수 없으면 미확인 사유를 적고 변경을 보류합니다.

새 세션을 여는 앱과 그 앱이 실행하는 에이전트를 각각 확인합니다. 앱에 우선하는 모델 선택이 있으면 그 선택과 적용 범위를 승인 항목에 넣습니다. 앱과 에이전트 설정을 모두 바꿀 때는 각 변경을 표시합니다. 프로젝트 설정, 프로필이나 실행 옵션이 저장값보다 우선하면 새 세션에 어떤 값이 적용되는지와 그 이유를 안내합니다. 현재 프로젝트만 요청했다면 그 프로젝트를 대상으로 합니다. 환경 전체의 기본값은 대상 환경이 명시된 경우에만 변경합니다.

- **Codex**는 `$CODEX_HOME/config.toml`(기본 `~/.codex/config.toml`)의 최상위 `model`과 `model_reasoning_effort`를 사용합니다. `route_mode.py codex-session-default --tier standard --model <모델 ID> --effort <effort>`로 미리보고, 승인 후 같은 명령에 `--apply <미리보기의 approval 값>`을 붙입니다. 이 도우미는 적용 직전에 승인한 값과 선택한 저장 티어가 일치하는지 확인합니다. 현재 위임 관점의 저장값과 기본 Standard 후보가 다르면 정확한 모델 ID와 effort 지원을 확인하고 별도로 승인받은 세션 설정에서 두 키만 변경합니다. 기존 파일의 백업은 미리보기에 표시하는 사용자 홈의 `~/.config/route-mode/backups` 아래에 저장합니다. Codex가 설치 파일과 별도로 모델을 지정하는 호스트에서 시작된다면 실제 시작 설정도 확인합니다. [Codex 설정 문서](https://learn.chatgpt.com/docs/config-file/config-reference)
- **Claude Code**는 사용자 `settings.json`(기본 `~/.claude/settings.json`)의 `model`과 `modelSettings.<정규 모델 ID>.effortLevel`을 사용합니다. 모델별 키는 Claude Code v2.1.251 이상에서 지원합니다. 최신 Claude 모델의 사용자 범위 effort는 모델별 키로 지정합니다. 기존 JSON의 다른 모델별 키, 프로젝트 설정과 관리 설정을 보존합니다. [Claude Code 설정 문서](https://code.claude.com/docs/en/settings-reference#modelsettings)
- **Hermes Agent**는 활성 프로필 `config.yaml`의 `model.default`에 모델을, `agent.reasoning_overrides`에서 그 모델에 해당하는 항목에 effort를 지정합니다. 모델별 설정이 전역 `agent.reasoning_effort`보다 우선합니다. 기본 Standard 후보에 다른 공급자 경로가 필요하면 적용 전에 현재 프로필에서 지원되는지 확인하고 공급자 변경도 승인에 포함합니다. 다른 모델의 override, 위임 경로, 인증 설정을 보존합니다. [Hermes 설정 문서](https://hermesagent.com/docs/user-guide/configuration#reasoning-effort)

파일은 원본을 백업하고, 앱 설정은 현재 값과 원래 상속 여부를 확인해 되돌릴 수 있게 합니다. 저장된 값과 새 세션에서 읽힌 값을 구분해 보고합니다. 실행 검증은 승인된 새 세션에서 모델이나 effort를 따로 지정하지 않은 상태로 수행합니다.

### T3 Code

비교 결과와 승인 화면에 현재 환경과 대상 프로젝트의 이름을 표시합니다. 프로젝트가 지정한 값이 환경 기본값보다 우선합니다. 기본값 변경은 현재 프로젝트를 대상으로 제안하고, 다른 프로젝트나 환경 전체에는 각각 명시한 승인 범위를 적용합니다. [T3 Code 설정 상속](https://github.com/pingdotgg/t3code/blob/d51a0e8ac4a0748219955f6a42afc775c59a8a3b/docs/user/project-settings.md#scope-and-inheritance)

1. `t3_project_list`와 `t3_project_read`로 프로젝트 ID와 `defaultModelSelection`을 확인합니다. 프로젝트 지정값과 상속값을 구분하고 새 스레드에 적용될 공급자 인스턴스, 모델 ID와 effort를 확인합니다. 상속하거나 일부 값이 비어 있으면 설정 화면에서 적용 출처와 실효값을 확인합니다. 현재 스레드의 실행값이나 Codex 파일만 확인했다면 새 스레드 기본값은 미확인으로 둡니다. 현재 환경에서 대상 공급자를 사용할 수 있는지, 해당 모델과 effort를 지원하는지도 확인합니다. 도구로 조회할 수 없으면 설정 화면에서 확인합니다.
2. 상속 중인 프로젝트에 값을 지정하면 이후 환경 기본값이 바뀌어도 프로젝트 지정값을 사용합니다. 승인 전에 이 영향과 상속 복구 방법을 안내합니다. 적용 직전에 프로젝트, 실효값, 상속 여부와 승인받은 기본 Standard 후보를 다시 확인합니다. 승인한 내용과 다르면 변경안을 갱신해 다시 승인받습니다.
3. 프로젝트 설정을 승인받으면 `t3_project_update`로 해당 프로젝트의 `defaultModelSelection`을 적용합니다. Codex는 대상 인스턴스 ID, 모델 ID와 `options.reasoningEffort`를 사용합니다. 대상 모델에서도 지원하는 기존 추가 옵션은 보존합니다. 호환되지 않는 옵션도 바꿔야 한다면 영향을 승인에 포함합니다. 환경 기본값을 승인받은 경우 T3 Code 설정 화면에서 그 환경을 선택하고 새 스레드의 Model과 effort를 적용합니다. 사용 중인 버전에서 프로젝트 도구를 쓸 수 없으면 해당 프로젝트를 선택한 설정 화면을 사용합니다.
4. 프로젝트나 환경의 저장값을 다시 읽고, 앱이 새 스레드에 적용할 설정과 대조합니다. 프로젝트 도구의 응답만으로 실효값을 확인할 수 없다면 설정 화면에서 확인합니다. 이전 값이 적용될 상태라면 승인한 프로젝트를 선택한 설정 화면에서 적용합니다. 기존 스레드는 보존합니다. 원래 환경 값을 상속했다면 복구할 때 설정 화면에서 상속으로 되돌리고 실효값을 다시 확인합니다.

### Orca

Orca가 실행하는 호스트와 에이전트, 현재 실행 방식(Chat 또는 CLI)을 먼저 확인합니다. Orca가 모델·effort를 따로 지정하지 않으면 실행하는 에이전트의 기본값을 상속합니다. 에이전트 기본값을 바꾸기로 승인받았다면 위의 Codex·Claude Code·Hermes 절차에서 실제 프로필을 확인하고 적용합니다. Orca에서만 기본값을 지정하거나 갱신하기로 승인받았다면 해당 호스트의 **Settings → Agents**에서 대상 에이전트의 새 세션 모델·effort를 설정합니다. 기존 실행 명령, 다른 인자, 계정과 권한 설정을 보존합니다. [Orca 에이전트 설정](https://orca.dev/docs/settings#agents), [Orca 실행 기본값](https://orca.dev/docs/model/agents-sessions#launch-defaults)

설치된 버전에서 실행 옵션이나 공식 설정 화면을 확인할 수 없으면 Orca 기본값은 미검증으로 표시하고 기존 에이전트 설정을 보존합니다. 한 번의 실행만 요청받았다면 설치된 CLI에서 지원을 확인하고 `orca agent launch --agent <에이전트> --model <모델 ID> --effort <effort>`를 사용합니다. 다음 실행의 기본값을 확인할 때는 일회성 플래그를 생략합니다. [Orca CLI 문서](https://orca.dev/docs/cli/reference#launch-an-agent-in-an-existing-workspace)
