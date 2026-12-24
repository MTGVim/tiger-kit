# Codex 모델 카탈로그 대조

[Codex App Server 공식 `model/list`](https://learn.chatgpt.com/docs/app-server)은 현재 인증·공급자에 따라 `model`, `id`, `supportedReasoningEfforts`, `hidden`을 반환합니다. 상태 조회에서 이 목록을 **읽기 전용**으로 확인합니다. 모델 ID가 목록에 존재한다는 사실과 실제 위임 실행 성공은 별도 결과입니다.

1. 현재 사용 중인 Codex 계정·공급자 및 `CODEX_HOME`(또는 기본 사용자 설정 위치)을 확인합니다. 단일 대응표의 OpenAI light/standard/top/visual 값과 `agents/tier-light.toml`, `agents/tier-standard.toml`, `agents/tier-top.toml`, `agents/tier-visual.toml`에 실제로 저장된 `model` 및 `model_reasoning_effort`를 `route_mode.py status --provider openai`의 `profile files` 줄로 확인하고, `확인 못함`인 티어만 파일을 원본 변경 없이 엽니다. 파일이 없거나 다른 이름의 agent라면 해당 사실을 표시하며 임의로 생성하지 않습니다. 비밀 파일과 인증 값은 출력하지 않습니다.
2. 현재 Codex App Server의 `model/list`를 호출합니다. `includeHidden: true`로 숨김 모델도 포함하고 `nextCursor`가 없어질 때까지 모든 페이지를 조회합니다. 별도 공급자를 사용하는 경우 현재 설정에 맞는 `modelProvider`를 사용합니다. 인증·provider 오류, 부분 페이지만 성공, 호스트 조회 기능 부재는 `unverified`로 표시합니다. 별도 작업 스레드나 추론 요청은 만들지 않습니다.
3. 대응표와 agent에 저장된 각 모델 값은 카탈로그 항목의 **`model` 문자열과 문자 단위로 정확히 비교**합니다. `id` 또는 `displayName`을 `model`의 대용으로 사용하지 않습니다. `luna`와 `gpt-6-luna`, `terra`와 `gpt-6.1-terra`처럼 의미가 유사한 값은 명시적으로 검증된 매핑이 없다면 `alias-unresolved`입니다. 실제 agent TOML에 있는 정확한 ID가 일치한다면 원래 대응표 별칭 및 agent ID를 각각 표시합니다.
4. 일치한 모델은 `supportedReasoningEfforts`에서 해당 effort를 확인해 `supported`·`not-listed`·`unverified`로 분류합니다. 전체 카탈로그에 정확한 모델이 없으면 `not-listed`로 표시합니다. 수동 입력한 모델 ID는 목록에 없더라도 실행될 수 있으므로 `not-listed`는 `invalid`나 `unavailable`을 의미하지 않습니다. effort 정보가 없으면 미확인으로 기록합니다.
5. 각 티어마다 `대응표 모델/effort | Codex agent 모델/effort | 정확한 모델 ID 목록 결과 | effort 목록 결과 | 실제 위임 기록`을 보고합니다. 프로필을 적용하기 전에 저장된 ID가 현재 호스트에 허용되는지 점검하고, `not-listed` 또는 `alias-unresolved`이면 자동으로 유사한 다른 ID를 쓰거나 설정을 저장하지 않습니다. 마지막 열은 실제 실행 근거가 확인된 경우에만 `verified`로 기록합니다. 인증 오류, 설정과 실제 agent 파일의 불일치도 한 번에 보고하며 수정 전에 승인을 받습니다.

OpenAI 공용 API의 `/v1/models`, `codex debug models --bundled`, 저장된 `models_cache.json`, CLI의 `/model` 표시 목록은 **현재 계정의 완전한 실효 모델 목록**을 대신하지 못할 수 있습니다. 해당 결과를 현재 Codex의 모델 지원 증거로 대체하거나 `codex models list`와 같은 미확인 명령을 가정하지 않습니다. 조회가 불가능하면 이유와 `unverified`를 명시합니다.
