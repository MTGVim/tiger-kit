---
name: tk-audio
description: "텍스트에서 새 음성을 합성하거나 새 음악·효과음·환경음을 만들 때 사용합니다. 단독 제작과 영상·게임의 음원 제작, TTS 엔진·화자 비교를 포함합니다."
disable-model-invocation: false
argument-hint: "<음성·음악·효과음 요청>"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
    role: production
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-audio <음성·음악·효과음 요청>
```

```text
/tk-audio 이 대본을 한국어 내레이션으로 만들어 줘
/tk-audio 반복 재생할 20초 빗소리를 만들어 줘
/tk-audio 은은한 피아노 배경음악을 30초 만들어 줘
```

## 오디오 제작

새 음성을 합성하기 전에 이 스킬을 호출합니다. 상위 제작에서 확정한 엔진과 화자가 있는 경우에도 같은 경로를 사용합니다. 기존 오디오만 쓰는 작업은 제작자가 권리와 사용 조건을 확인하고 해당 파일로 이어갑니다.

1. 새 말소리는 [음성 합성](references/tts/workflow.md)을 읽습니다. 음악과 효과음에는 [백엔드와 표현 선택](../tk-questioning/references/backend-decisions.md)을 적용합니다. 이미 확정한 보컬, 분위기, 길이, 반복 여부와 변형 수를 전달받고 결과를 바꾸는 미결 사항을 확인합니다.
2. 로컬 합성에는 [tiger-audio 준비와 실행](references/tiger-audio.md)을 적용합니다. 준비된 도구로 요청한 오디오를 만들 수 있으면 적용할 방법과 이유를 한 줄로 알리고 합성합니다. 기존 합성 요청과 상위 제작의 승인 범위를 재사용합니다. 별도 권한이 필요한 설치·다운로드·외부 전송·비용·인증은 대상과 영향을 확인하고, 확정된 실행 범위에서 누락된 승인만 한 번 요청합니다. [공통 질문 기준](../tk-questioning/references/questions.md)을 적용합니다.
3. [통합 산출물 경로](../tk-artifacts/references/artifact-paths.md)의 `audio` 묶음이나 상위 제작에서 지정한 절대 경로를 사용합니다. 독립 산출물의 출처는 [출처 캡처](../tk-artifacts/references/library.md#capture-source)로 제작 전에 확정합니다. 상위 제작에서 캡처한 출처는 재사용합니다.
4. 검증된 절대 경로, 실제 길이와 사용한 엔진 정보를 반환합니다. TTS에는 화자마다 쓴 엔진과 목소리, [합성 고지 기록](references/tts/workflow.md#synthetic-speech-disclosure), 효과음 세트에는 파일 목록을 담은 manifest, 음악에는 사용한 seed를 전달합니다. 기술 검사와 사람의 청취 결과는 각각 확인한 내용을 적습니다.

사용자에게 보내는 마지막 응답은 [종결 카드](../tk-writing/references/delivery.md#closure-card)로 시작합니다. 제목은 `🎧 오디오를 만들었습니다`이고 진행 줄은 생략합니다. 결과물에는 파일 링크와 길이를 쓰고 4번의 나머지 정보는 카드 아래에 씁니다. 목소리를 직접 골랐으면 [바꿀 수 있다는 안내](references/tts/workflow.md#voice-notice)도 넣습니다.

기존 제작자가 받은 파일로 장면 조립과 최종 전달을 수행합니다. 독립 요청의 개인 라이브러리 등록은 사용자가 요청하면 [tk-artifacts](../tk-artifacts/SKILL.md)에 맡깁니다.
