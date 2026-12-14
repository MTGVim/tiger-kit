# 저장된 음성 선호

`evidenceMedia.ttsEngine`과 `voice`는 각각 현재 명시 요청·답변, [현재 worktree 상태](../../../../tk-ask-repo/references/repository/references/worktree-state.md)의 `repository.json`, 사용자 `${XDG_CONFIG_HOME:-~/.config}/tigerkit/settings.json`, 팀 `tigerkit.config.json`, 기본값 순으로 확인합니다. 읽기만 할 때 설정 파일을 만들지 않습니다.

기존 설정의 `supertonic3-onnx`는 tiger-audio의 Supertonic 3에 연결합니다. 지원 화자는 `tiger-audio tts --help`에서 확인합니다. 화자만 저장되어 있으면 현재 요청을 지원하는 엔진을 먼저 확인합니다. 다른 경로를 명시적으로 선택하면 저장된 Supertonic 화자값이 적용되지 않는다는 사실을 밝힙니다. Supertonic 3의 기본 화자 `F2`는 [엔진과 화자 선택](../workflow.md#voice-selection)에 따라 적용합니다.

저장되어 있는 퇴역 엔진 `qwen3-mlx-5bit`, `qwen3-mlx-8bit`, `qwen3-pytorch`, `ppaso-onnx`와 퇴역 화자 `serena`, `sohee`는 형식 검사 전 건너뜁니다. 엔진이 퇴역한 계층에서는 해당 화자도 건너뛰고 유효한 하위 값이나 기본값을 적용합니다. 이번 요청에서 퇴역 경로를 지정했으면 지원 종료를 알리고 그 합성을 중단합니다. 잘못된 설정 객체는 보존하고 안전한 대체값 또는 현재 실행의 명시 선택을 사용합니다.
