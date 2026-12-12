---
name: tk-sfx
description: "[user/auto] UI, 게임, 영상·인터랙티브 산출물에 쓸 새 효과음, 폴리(동작에 맞춘 소리), 환경음을 Earshot으로 생성하고 WAV를 검증합니다. 단발 효과음, 여러 변형, 반복 환경음과 기본 효과음 세트에 사용합니다."
argument-hint: "<효과음 요청>"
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
/tk-sfx <효과음 요청>
```

```text
/tk-sfx 버튼 클릭 효과음 3종을 만들어 줘
/tk-sfx 반복 재생할 빗소리 환경음을 만들어 줘
```

효과음과 환경음 WAV를 생성합니다. 배경음악은 tk-music, 새 음성은 tk-tts가 담당합니다.

# 효과음 생성

효과음을 고를 때는 [백엔드와 표현 선택](../tk-questioning/references/questions.md#backend-frontier)을 적용합니다.

새 효과음과 환경음은 이 스킬에서 생성합니다. 새 배경음악·보컬곡은 tk-music, 새로 말하는 음성은 tk-tts에서 생성합니다. 제공된 음원은 권리와 사용 조건을 확인해 해당 제작 경로에서 재사용합니다.

1. 상위 제작에서 정한 사건, 재질, 길이, 반복 여부와 변형 수를 이어받습니다. 한국어 요청은 이 조건을 보존한 영어 입력으로 옮깁니다. 효과음이 붙을 장면과 소리의 역할을 함께 확인하고, 원하는 소리의 주체와 동작을 영어 입력에 명시합니다.
2. [Earshot 런타임과 합성](references/earshot.md)에서 확인 명령과 입력 범위를 읽습니다. 로컬 실행기가 없거나 고정 출처가 일치하지 않으면 같은 참조에서 복구 범위를 확인합니다. 기존 제작 승인은 재사용하고 런타임 설치나 다운로드는 해당 범위의 승인을 확인합니다.
3. [통합 산출물 경로](../tk-artifacts/references/artifact-paths.md)의 `audio` 묶음 또는 상위 작업이 정한 위치에 새 출력 디렉터리를 지정합니다. 독립 산출물은 제작 시작 전에 [통합 라이브러리](../tk-artifacts/references/library.md)의 출처를 캡처합니다. 상위 작업이 이미 캡처한 출처는 재사용합니다.
4. `scripts/generate.py`가 검증한 WAV 절대 경로, 실제 길이, 디자인 ID, 원본 revision과 객관적 측정을 인계합니다. 세트에는 `manifest.json`도 포함합니다. 소리가 장면과 맞는지, 이음이 들리는지는 실제로 들은 경우에만 확인으로 보고합니다. 실행 실패와 카탈로그 미지원 및 매칭 보류는 해당 상태로 보고합니다.

독립 호출은 검증한 파일을 전달합니다. 사용자 요청이나 라이브러리 고유 타입에 따른 등록은 tk-artifacts의 기존 절차에서 한 번만 수행합니다. 중간 제작에서는 호출자가 WAV와 측정값을 받아 조립과 최종 등록을 소유합니다.
