# 저장된 음성 선호

`evidenceMedia.ttsEngine`과 `voice`는 각각 현재 명시 요청·답변, [현재 worktree 상태](../../../../tk-ask-repo/references/repository/references/worktree-state.md)의 `repository.json`, 사용자 `${XDG_CONFIG_HOME:-~/.config}/tigerkit/settings.json`, 팀 `tigerkit.config.json`, 기본값 순으로 확인합니다. 저장된 값은 해설 목소리에만 적용합니다. 읽기만 할 때 설정 파일을 만들지 않습니다.

기존 설정의 `supertonic3-onnx`는 tiger-audio의 Supertonic 3에 연결합니다. `pulip`은 tiger-audio의 PulipTTS에 연결하며 기본 화자는 `baram`입니다. `voxcpm2`는 tiger-audio의 VoxCPM2에 연결하며 정해진 화자가 없습니다. 지원 화자는 `tiger-audio tts --help`에서 확인합니다. 화자만 저장되어 있으면 현재 요청을 지원하는 엔진을 먼저 확인합니다. 다른 경로를 명시적으로 선택하면 저장된 Supertonic 화자값이 적용되지 않는다는 사실을 밝힙니다. 저장된 값이 없을 때의 기본은 [엔진과 화자 선택](../workflow.md#voice-selection)을 따릅니다.

저장되어 있는 폐기한 엔진 `qwen3-mlx-5bit`, `qwen3-mlx-8bit`, `qwen3-pytorch`, `ppaso-onnx`와 화자 `serena`, `sohee`에는 형식 검사 전에 [폐기한 설정값](../../../../tk-ask-repo/references/repository-context.md#retired-settings) 규칙을 적용합니다. 폐기한 엔진과 같은 계층에 저장된 화자에도 적용합니다. 이번 요청에서 폐기한 엔진이나 화자를 지정했으면 지원 종료를 알리고 그 합성을 중단합니다. 잘못된 설정 객체는 보존하고 안전한 대체값 또는 현재 실행의 명시 선택을 사용합니다.
