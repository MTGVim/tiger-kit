---
name: tk-tts
description: "[user/auto] 텍스트에서 새 음성 파일을 만들어야 하면 합성 전에 반드시 사용합니다. 단독 요청과 영상·게임 등 내외부 제작 스킬에 모두 적용하며, 엔진이나 화자가 이미 정해진 작업도 포함합니다. TTS 엔진·화자 비교에도 사용합니다."
disable-model-invocation: false
argument-hint: "[<텍스트 또는 대본>]"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

# 음성 합성

인자를 해석하기 전에 [공용 스킬 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-tts [<텍스트 또는 대본>]
```

```text
/tk-tts "작업이 완료됐어요."를 한국어로 읽어 줘
/tk-tts 이 대본을 읽을 화자 두 명을 비교해 줘
```

영상 기획과 조립은 tk-video에 맡깁니다.

## 음성 제작

원고·언어·엔진·화자·출력 위치를 받아 실제 음성 파일과 검증 결과를 반환합니다. 영상 기획·조립·발행은 호출자 책임입니다.

음성 엔진과 화자를 고를 때는 [백엔드와 표현 선택](../tk-questioning/references/questions.md#backend-frontier)을 적용합니다.

새 음성 파일은 이 스킬을 먼저 호출한 뒤 합성합니다. 기존 음원을 그대로 쓰거나 무음 영상·대본만 만드는 작업에는 합성 경로를 열지 않습니다.

[음성 합성 워크플로](references/tts/workflow.md)를 읽고 실행합니다. scripts/와 references/는 해당 워크플로 디렉터리 기준입니다. 기존 엔진별 전용 venv·캐시·설치 승인·합성 receipt·청취 검사 계약을 유지합니다. 접근 가능한 음성 파일을 만드는 [호스트 내장 도구와 OS 공식 CLI](references/tts/workflow.md#host-file-synthesis)도 로컬 엔진과 함께 검토하고, 선택되면 tk-tts에서 실행·검증합니다. 현재 요청의 엔진·화자와 유효한 저장 선호를 우선합니다. 산출물에 새 TTS가 필요하고 화자가 열려 있으면 [공통 화자 선택](references/tts/workflow.md#voice-selection)을 적용합니다. 완료 보고에 실제 엔진과 화자를 적습니다. 유효한 승인을 재사용합니다. 외부 백엔드가 합성하더라도 tk-tts가 선택한 실행 경로, 권한과 출력 경로를 확인한 뒤 실행을 맡기고, 반환 오디오를 디코딩해 비유한 값과 무음을 확인하고, 실측 길이와 합성 고지 receipt를 제작자에게 전달합니다. 선택한 경로의 준비나 실행에 실패하면 원인과 필요한 조치를 보고하고, 다른 엔진·화자는 사용자가 선택한 뒤 사용합니다.
