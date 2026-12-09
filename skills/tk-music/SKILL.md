---
name: tk-music
description: "[user/auto] 새 배경음악이나 보컬곡을 생성할 때 ACE-Step 로컬 합성을 실행하고 WAV 파일을 검증합니다. 영상·게임·다른 산출물에서 새 음악이 필요할 때도 이 진입점을 재사용합니다."
disable-model-invocation: false
argument-hint: "<음악 생성 요청>"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
    role: production
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-doctor/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-music <음악 생성 요청>
```

```text
/tk-music 대사 아래에 깔 30초 잔잔한 피아노곡을 만들어 줘
/tk-music 한국어 보컬이 있는 밝은 일렉트로닉 곡을 합성해 줘
```

새 배경음악이나 노래를 합성합니다. 말하는 음성은 tk-tts가 담당합니다.

<!-- tigerkit:universal-authoring-gate -->
## 공통 저작 품질 관문

이 스킬에서 질문·메시지·설명·보고서·Markdown·HTML·문서·스킬 본문 등 사람이 읽는 텍스트를 **새로 작성하거나 의미·표현을 수정하기 전에**, 설치된 글쓰기 공통 참조의 [모든 저작의 공통 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 이번 작업에서 읽고 적용합니다. 최종 산출물을 인계하기 전에 같은 기준으로 원고를 검사하고 문제를 수정합니다. 현재 작업에서 읽은 기준을 재사용하고 기존 제작·검증·승인 절차 안에서 적용합니다. 코드·명령·식별자·기계 판독 형식·인용과 고정 문구는 보호하며, 변경·전송·발행은 원래 승인된 범위에서만 수행합니다. 작성 작업을 수행할 때만 이 기준을 추가로 읽습니다.
<!-- /tigerkit:universal-authoring-gate -->

# 음악 합성

ACE-Step 1.5 2B Turbo Q4_K_M의 검증된 Mac Metal GGUF 실행을 공통 합성 경로로 사용합니다. 새 배경음악은 인스트루멘탈로, 단독 보컬곡은 여성 리드 보컬로 기본 설정합니다. 사용자가 보컬 여부를 지정하면 그에 맞춰 실행 입력을 구성합니다. 가사는 사용자가 준 내용이 있으면 그대로 보존하고, 없으면 확정된 음악 설명에 맞춰 [tk-writing](../tk-writing/SKILL.md)의 저작 기준을 적용해 작성합니다.

영상·게임·다른 제작의 음악은 전달받은 문맥으로 용도, 분위기, 길이와 루프 요구를 채웁니다. 문맥만으로 핵심 조건을 정할 수 없을 때만 [tk-questioning](../tk-questioning/SKILL.md)과 [공통 질문 정본](../tk-questioning/references/questions.md)을 적용해 필요한 항목을 간단히 질문합니다. 단독 음악이 최종 결과인데 필수 조건이 빠진 경우에도 같은 기준을 적용합니다. 재사용할 기존 파일은 현재 재생·등록 경로에 전달합니다. 말하는 내레이션은 [tk-tts](../tk-tts/SKILL.md)를 사용합니다.

이 스킬은 합성 기본값, 로컬 ACE-Step 실행, WAV 디코드·길이와 런타임·모델 검증을 담당합니다. 청취 확인이 필요한 음색 지시, 가사 전달과 음악 적합성은 측정된 WAV 검사와 별도로 기록합니다. 사용자가 새 후보 비교를 요청하면 [비교 실험 기록](../tk-artifacts/references/comparison-records.md)에서 공통 과제와 청취·측정 근거를 관리합니다.

## 실행

합성 전에 [통합 산출물 경로](../tk-artifacts/references/artifact-paths.md)에서 새 출력 위치를 정하고 필요한 등록 출처를 보관합니다. 실행 입력은 UTF-8 JSON입니다. `kind`는 `bgm` 또는 `song`, `caption`은 장르·분위기·악기·사용 문맥, `duration`은 초 단위 정수입니다. `kind`에는 배경음악 또는 곡이라는 사용 용도를 담습니다. 보컬을 요청하면 용도에 관계없이 `lyrics`에 가사를 넣고 명시한 보컬 지시는 `vocal_description`으로 전달합니다. 무보컬은 `lyrics: "[Instrumental]"`로 지정합니다. `seed`와 `bpm`은 선택 항목이며, `vocal_language`와 `vocal_description`은 보컬 요청에서 필요할 때 지정합니다. `vocal_description`을 지정하면 보컬 지시를 합성 요청에 포함합니다. 이 필드를 생략하면 `caption`에 명시한 보컬 지시를 사용하며, 그런 지시가 없으면 `Solo female lead`를 적용합니다. `caption`의 명시적인 보컬 여부가 구조화 필드와 상충하면 제출 전에 오류를 반환합니다. 가사와 보컬 필드에 맞춰 `caption`의 상충하는 지시를 바로잡습니다. 가사와 보컬 요청을 생략한 `bgm`은 인스트루멘탈로 생성합니다.

`scripts/generate.py`는 입력과 ACE-Step Lab의 실행 파일 및 모델 SHA-256을 먼저 확인합니다. Lab은 Metal 실행 파일, GGUF 모델과 오프라인 실행 설정을 모은 로컬 디렉터리입니다. Lab이 없거나 검증에 실패하면 합성을 멈추고 [tk-doctor의 ACE-Step Lab 준비](../tk-doctor/references/sync.md#ace-step-lab)에서 복원 또는 새 빌드를 진행합니다. Doctor가 런타임 검사와 대표 합성을 마치면 원래 음악 요청을 재개합니다.

```bash
uv run --offline --no-project --python 3.12 python -B <tk-music>/scripts/generate.py \
  --input <request.json> --output <새-WAV-절대경로>
```

실행기는 Metal `MTL0`에서 로컬 ACE-Step `ace-lm` 계획기와 `ace-synth` 합성기를 사용합니다. 보컬곡에만 계획기를 실행하고 입력 가사·설명·길이가 유지되는지 확인합니다. `sandbox-exec`의 Lab 오프라인 프로필로 네트워크를 끊고 검증된 모델 경로를 읽기 전용으로 사용합니다. 검증한 WAV는 새 출력 경로에만 씁니다. `ffmpeg`로 WAV 전체를 디코드하고 `ffprobe`로 PCM16 코덱, 샘플 레이트, 채널과 실제 길이를 검사합니다. 오류가 있으면 원인과 함께 실패를 반환합니다.

결과에는 절대 경로, `ACE-Step 1.5 2B Turbo Q4_K_M`, 실제 runtime revision, 디코드 검증과 측정 길이를 포함합니다. 최종 전달·라이브러리 등록은 [tk-artifacts](../tk-artifacts/SKILL.md)가 맡습니다. 사용자가 `tk-music`을 직접 요청하면 한 번의 흐름에서 `tk-artifacts` 등록까지 마칩니다. 청취 확인은 WAV 기술 검증과 구분해 기록합니다.
