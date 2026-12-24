# 호스트별 출발점

2026-11-17 사용자 제공 조사 자료의 요약입니다. 현재 호스트 문서와 도구 스키마로 다시 확인한 뒤 적용합니다.

| 호스트 | 설정 위치 | 모델 및 effort | 주의 사항 |
|---|---|---|---|
| Claude Code | `~/.claude/agents/tier-<티어>.md` | frontmatter `model`, `effort` | 호출 인자 및 `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`, `CLAUDE_CODE_EFFORT_LEVEL`의 우선순위를 확인합니다. |
| Codex | `~/.codex/agents/tier-<티어>.toml` | `model`, `model_reasoning_effort` | 에이전트 파일, 호출값, 기본값과 부모 세션의 우선순위를 확인합니다. 스킬 자체의 모델 지정과 혼동하지 않습니다. |
| Hermes | 활성 Hermes 프로필의 `config.yaml` 아래 `delegation.backends.model_map.options` | `name`, `description`, `provider`, `model`, `reasoning_effort` | [Hermes 전용 설정·검증](hermes-setup.md)에 따라 0.22.5 이상·프로필별 설치·`hermes delegation config`·새 CLI 세션·`delegate_task.option`과 결과 route를 확인합니다. |

출처: [Claude Code subagents](https://code.claude.com/docs/en/sub-agents), [model configuration](https://code.claude.com/docs/en/model-config), [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents), [Hermes advanced delegation](https://hermes-agent.nousresearch.com/docs/plugins/advanced-delegation).

사용자 제공 Claude Code 실험에서는 파일 변경 직후 같은 턴의 위임에 이전 정의가 사용됐으며, /reload-plugins 뒤 새 값이 반영됐습니다. 세션의 subagents/agent-<id>.jsonl에서 assistant의 message.model과 effort, .meta.json의 agentType을 대조했습니다. 이번 저장소 변경에서는 호스트별 실행을 재현하지 않았습니다. 같은 방법이 현재 호스트에서도 유효한지 확인합니다.

선택 이름은 tier-light, tier-standard, tier-top, tier-visual입니다. 지원되지 않는 effort는 unverified로 남깁니다.

## Codex·Hermes 세부 절차

현재 호스트가 Codex이거나 Codex 프로필을 적용할 때는 [프로필 로드와 실제 선택](codex-catalog.md#codex-profile-load)을 읽습니다. 저장된 Codex 모델 ID와 effort를 현재 계정에서 쓸 수 있는지 확인하거나 Codex 프로필을 적용하기 전에는 [Codex 모델 카탈로그 대조](codex-catalog.md)를 읽습니다. 모델 ID가 확인되지 않아도 비슷한 이름의 다른 ID로 바꾸지 않으며, 상태 표기는 그 문서를 따릅니다.

현재 호스트가 Hermes이면 선택 이름과 전달 인자가 다르므로 [Hermes의 위임 대상 인자](hermes-setup.md#hermes-target)를 읽습니다.

<a id="session-defaults"></a>
## 새 세션 기본값 설정

<a id="t3-code"></a>
<a id="orca"></a>
새 세션의 기본값을 조회·비교·변경·검증하거나 Orca에서 일회성 모델을 지정할 때는 [앱별 절차](session-defaults.md)를 읽습니다. 위임 티어 승인은 기본값 변경 권한을 주지 않습니다. 기본값 변경은 승인된 대상과 범위에만 적용하고 빠진 승인만 받습니다.
