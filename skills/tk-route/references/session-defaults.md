<a id="session-defaults"></a>
# 새 세션 기본값 설정

기본값을 비교할 때는 실제 앱과 적용 범위, 새 세션의 실효값과 추천한 Top의 모델 ID와 effort를 표시합니다. 값이 다르면 차이를 알립니다. 기본값 변경을 요청받은 경우에만 별도 항목으로 명시해 승인 범위를 확인합니다. Top 후보가 현재 Top 위임 설정과 다르면 둘을 각각 표시합니다. 비교할 후보나 호스트 지원을 확인할 수 없으면 미확인 사유를 적고 변경을 보류합니다.

새 세션을 여는 앱과 그 앱이 실행하는 에이전트를 각각 확인합니다. 앱에 우선하는 모델 선택이 있으면 그 선택과 적용 범위를 승인 항목에 넣습니다. 앱과 에이전트 설정을 모두 바꿀 때는 각 변경을 표시합니다. 프로젝트 설정, 프로필이나 실행 옵션이 저장값보다 우선하면 새 세션에 어떤 값이 적용되는지와 그 이유를 안내합니다. 현재 프로젝트만 요청했다면 그 프로젝트를 대상으로 합니다. 환경 전체의 기본값은 대상 환경이 명시된 경우에만 변경합니다.

- **Codex**는 `$CODEX_HOME/config.toml`(기본 `~/.codex/config.toml`)의 최상위 `model`과 `model_reasoning_effort`를 사용합니다. `route_mode.py codex-session-default --tier top --model <모델 ID> --effort <effort>`로 미리보고, 승인 후 같은 명령에 `--apply <미리보기의 approval 값>`을 붙입니다. 이 도우미는 적용 직전에 승인한 값과 선택한 저장 티어가 일치하는지 확인합니다. 현재 위임 설정과 Top 후보가 다르면 정확한 모델 ID와 effort 지원을 확인하고 최종 승인에 명시된 세션 설정에서 두 키만 변경합니다. 기존 파일의 백업은 미리보기에 표시하는 사용자 홈의 `~/.config/route-mode/backups` 아래에 저장합니다. Codex가 설치 파일과 별도로 모델을 지정하는 호스트에서 시작된다면 실제 시작 설정도 확인합니다. [Codex 설정 문서](https://learn.chatgpt.com/docs/config-file/config-reference)
- **Claude Code**는 사용자 `settings.json`(기본 `~/.claude/settings.json`)의 `model`과 `modelSettings.<정규 모델 ID>.effortLevel`을 사용합니다. 모델별 키는 Claude Code v2.1.251 이상에서 지원합니다. 최신 Claude 모델의 사용자 범위 effort는 모델별 키로 지정합니다. 기존 JSON의 다른 모델별 키, 프로젝트 설정과 관리 설정을 보존합니다. [Claude Code 설정 문서](https://code.claude.com/docs/en/settings-reference#modelsettings)
- **Hermes Agent**는 활성 프로필 `config.yaml`의 `model.default`에 모델을, `agent.reasoning_overrides`에서 그 모델에 해당하는 항목에 effort를 지정합니다. 모델별 설정이 전역 `agent.reasoning_effort`보다 우선합니다. Top 후보에 다른 공급자 경로가 필요하면 적용 전에 현재 프로필에서 지원되는지 확인하고 공급자 변경도 승인에 포함합니다. 다른 모델의 override, 위임 경로, 인증 설정을 보존합니다. [Hermes 설정 문서](https://hermesagent.com/docs/user-guide/configuration#reasoning-effort)

파일은 원본을 백업하고, 앱 설정은 현재 값과 원래 상속 여부를 확인해 되돌릴 수 있게 합니다. 저장된 값과 새 세션에서 읽힌 값을 구분해 보고합니다. 실행 검증은 승인된 새 세션에서 모델이나 effort를 따로 지정하지 않은 상태로 수행합니다.

## T3 Code

비교 결과와 승인 화면에 현재 환경과 대상 프로젝트의 이름을 표시합니다. 프로젝트가 지정한 값이 환경 기본값보다 우선합니다. 기본값 변경은 현재 프로젝트를 대상으로 제안하고, 다른 프로젝트나 환경 전체에는 각각 명시한 승인 범위를 적용합니다. [T3 Code 설정 상속](https://github.com/pingdotgg/t3code/blob/d51a0e8ac4a0748219955f6a42afc775c59a8a3b/docs/user/project-settings.md#scope-and-inheritance)

1. `t3_project_list`와 `t3_project_read`로 프로젝트 ID와 `defaultModelSelection`을 확인합니다. 프로젝트 지정값과 상속값을 구분하고 새 스레드에 적용될 공급자 인스턴스, 모델 ID와 effort를 확인합니다. 상속하거나 일부 값이 비어 있으면 설정 화면에서 적용 출처와 실효값을 확인합니다. 현재 스레드의 실행값이나 Codex 파일만 확인했다면 새 스레드 기본값은 미확인으로 둡니다. 현재 환경에서 대상 공급자를 사용할 수 있는지, 해당 모델과 effort를 지원하는지도 확인합니다. 도구로 조회할 수 없으면 설정 화면에서 확인합니다.
2. 상속 중인 프로젝트에 값을 지정하면 이후 환경 기본값이 바뀌어도 프로젝트 지정값을 사용합니다. 승인 전에 이 영향과 상속 복구 방법을 안내합니다. 적용 직전에 프로젝트, 실효값, 상속 여부와 승인받은 Top 후보를 다시 확인합니다. 승인한 내용과 다르면 변경안을 갱신해 다시 승인받습니다.
3. 프로젝트 설정을 승인받으면 `t3_project_update`로 해당 프로젝트의 `defaultModelSelection`을 적용합니다. Codex는 대상 인스턴스 ID, 모델 ID와 `options.reasoningEffort`를 사용합니다. 대상 모델에서도 지원하는 기존 추가 옵션은 보존합니다. 호환되지 않는 옵션도 바꿔야 한다면 영향을 승인에 포함합니다. 환경 기본값을 승인받은 경우 T3 Code 설정 화면에서 그 환경을 선택하고 새 스레드의 Model과 effort를 적용합니다. 사용 중인 버전에서 프로젝트 도구를 쓸 수 없으면 해당 프로젝트를 선택한 설정 화면을 사용합니다.
4. 프로젝트나 환경의 저장값을 다시 읽고, 앱이 새 스레드에 적용할 설정과 대조합니다. 프로젝트 도구의 응답만으로 실효값을 확인할 수 없다면 설정 화면에서 확인합니다. 이전 값이 적용될 상태라면 승인한 프로젝트를 선택한 설정 화면에서 적용합니다. 기존 스레드는 보존합니다. 원래 환경 값을 상속했다면 복구할 때 설정 화면에서 상속으로 되돌리고 실효값을 다시 확인합니다.

## Orca

Orca가 실행하는 호스트와 에이전트, 현재 실행 방식(Chat 또는 CLI)을 먼저 확인합니다. Orca가 모델·effort를 따로 지정하지 않으면 실행하는 에이전트의 기본값을 상속합니다. 에이전트 기본값을 바꾸기로 승인받았다면 위의 Codex·Claude Code·Hermes 절차에서 실제 프로필을 확인하고 적용합니다. Orca에서만 기본값을 지정하거나 갱신하기로 승인받았다면 해당 호스트의 **Settings → Agents**에서 대상 에이전트의 새 세션 모델·effort를 설정합니다. 기존 실행 명령, 다른 인자, 계정과 권한 설정을 보존합니다. [Orca 에이전트 설정](https://orca.dev/docs/settings#agents), [Orca 실행 기본값](https://orca.dev/docs/model/agents-sessions#launch-defaults)

설치된 버전에서 실행 옵션이나 공식 설정 화면을 확인할 수 없으면 Orca 기본값은 미검증으로 표시하고 기존 에이전트 설정을 보존합니다. 한 번의 실행만 요청받았다면 설치된 CLI에서 지원을 확인하고 `orca agent launch --agent <에이전트> --model <모델 ID> --effort <effort>`를 사용합니다. 다음 실행의 기본값을 확인할 때는 일회성 플래그를 생략합니다. [Orca CLI 문서](https://orca.dev/docs/cli/reference#launch-an-agent-in-an-existing-workspace)
