# Earshot 런타임과 합성

## 런타임 확인과 준비

미설치 상태에서 Earshot이 작업에 적합하면 [외부 도구 준비와 기록](../../tk-skill-vet/references/external-tools.md)에 따라 설치와 기존 대안을 제안합니다. 설치나 기존 사본 검증을 마치면 확인한 출처와 버전을 기록합니다.

`python3 -B <installed-tk-sfx>/scripts/generate.py --check-runtime`으로 준비 상태를 확인합니다. `TIGERKIT_EARSHOT_VENV`는 Python 3.10 이상으로 만든 전용 가상환경의 절대 경로입니다. 확인 명령은 경로와 설치 기록의 archive SHA-256을 대조합니다. 실행 가능 여부는 대표 WAV를 합성해 확인합니다.

가상환경이 없거나 출처 검사를 통과하지 못하면 Python과 설치 기록부터 확인합니다. 검증된 전용 환경이 남아 있으면 해당 실행에 경로만 지정합니다. 다시 설치해야 하면 기존 환경을 보존하고 비어 있는 경로를 준비합니다. 추천 경로는 `~/.tigerkit/venvs/earshot`이며, 제안하는 경로를 절대 경로로 확인합니다.

[공통 질문 정본](../../tk-questioning/references/questions.md)에 따라 고정 출처, 가상환경 경로, 대표 WAV 검증과 설정 변경 범위를 보여 주고 승인을 받습니다. 기본 범위는 현재 실행에만 환경 변수를 지정하는 방식입니다. 이후 세션에도 적용해야 하면 호스트의 공식 설정과 해당 키의 기존 값을 확인하고 승인된 키만 바꿉니다. [Claude Code 사용자 설정](https://code.claude.com/docs/en/settings#settings-files-and-who-they-affect)

사용자가 승인한 경로에만 가상환경을 준비합니다. 검토한 [소스 revision](https://github.com/Leonxlnx/earshot/tree/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97)의 기본 Python 의존성만 사용합니다. 아래 명령의 `<venv>`, `<python>`과 `<scratch>`는 승인된 전용 가상환경, 호환 Python 및 새 작업 디렉터리의 절대 경로로 바꿉니다. 아카이브 해시가 다르면 중단합니다.

```bash
uv --no-config venv --python "<python>" "<venv>"
uv --no-config pip install --python "<venv>/bin/python" --index-url https://pypi.org/simple \
  --only-binary :all: 'setuptools>=69' 'numpy>=1.26' 'scipy>=1.11' 'soundfile>=0.12' 'soxr>=0.3' 'numba>=0.58'
curl -fL 'https://codeload.github.com/Leonxlnx/earshot/tar.gz/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97' \
  -o "<scratch>/earshot.tar.gz"
printf '%s  %s\n' '136763a49f1ad0c9d11ee3f4db8cd9afb0d838ce71366cd88e68943cadd31efa' "<scratch>/earshot.tar.gz" \
  | shasum -a 256 -c - &&
uv --no-config pip install --offline --no-deps --no-build-isolation --python "<venv>/bin/python" \
  'earshot @ file://<scratch>/earshot.tar.gz#sha256=136763a49f1ad0c9d11ee3f4db8cd9afb0d838ce71366cd88e68943cadd31efa'
```

`file://` URI의 경로에 공백 등 특수 문자가 있으면 URI에 맞게 인코딩합니다. 실행 프로세스에 `TIGERKIT_EARSHOT_VENV=<venv>`를 지정해 출처 확인과 대표 합성으로 검증합니다. 지속 설정을 승인받았으면 검증 후 등록하고 새 세션에서 적용을 확인합니다. 임시 설치 검증에서는 다운로드 캐시와 빌드 임시 디렉터리도 작업 경로에 둡니다. 기본 WAV 경로는 CPU와 동봉 데이터만 사용합니다. MCP, `build`, 외부 녹음 소싱, API와 CLAP·AudioSet 등 선택 청취 모델은 별도 요청에서 각각의 출처와 설치·전송 범위를 검토합니다.

## 실행과 해석

```bash
python3 -B <installed-tk-sfx>/scripts/generate.py --want "notification sound" --n 2 --output /absolute/notifications
python3 -B <installed-tk-sfx>/scripts/generate.py --want "rain" --loop --duration 20 --output /absolute/rain
python3 -B <installed-tk-sfx>/scripts/generate.py --set film --output /absolute/film-effects
```

- `--n`은 변형 수입니다. 반복 동작이 한 파일 안에 들어가는 요청은 영어 입력에 동작과 횟수를 적습니다. 수치 길이는 `--duration`으로 지정합니다. 길이 제어를 지원하지 않는 디자인은 요청 길이에서 0.1초를 넘게 벗어나면 미지원으로 보고합니다. 환경음의 반복은 `--loop`, 한 번 재생은 `--no-loop`로 요청합니다.
- 세트는 고정된 `ui`, `game`, `arcade`, `film`을 WAV로 생성합니다. 개별 디자인의 목록은 전용 환경의 `<venv>/bin/python -IB -m earshot sounds --search "<English words>" --json`으로 확인합니다. 요청에 맞는 ID를 작업자가 확인하고 사용 범위에 맞게 선택한 경우 `--want` 대신 `--sound <id>`를 사용합니다.
- 출력 디렉터리의 부모는 이미 존재해야 합니다. `verified`인 경우에만 새 결과 디렉터리를 남깁니다. `unsupported`는 생략된 내용·제약 또는 미지원 디자인을 나타냅니다. `needs_review`는 Earshot이 불확실한 매칭이나 다른 표면을 제시한 경우입니다. 가까운 후보를 사용하려면 원래 요청에 맞는지 확인하고 필요한 경우 사용자 선택을 받은 뒤 새 요청으로 실행합니다.
- 기술 검사는 48 kHz 모노·스테레오 PCM 전체 디코드, 길이, 무음·풀스케일 샘플, 샘플 피크와 RMS를 포함합니다. 반복 요청은 Earshot의 루프 표시와 마지막·첫 샘플의 채널별 최대 차이를 기록합니다. Earshot이 보고한 최대 구간 LUFS와 자체 검사 결과도 함께 표시합니다. 자체 검사 경고, 의미 적합성, 영상 타이밍과 루프 이음의 청취 평가는 사용 용도에 맞춰 확인합니다.

## 출처와 범위

Earshot 코드는 [MIT](https://github.com/Leonxlnx/earshot/blob/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97/LICENSE)입니다. 기본 효과음은 합성하거나 녹음의 분석 데이터에서 다시 렌더합니다. 녹음 출처는 [폴리](https://github.com/Leonxlnx/earshot/blob/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97/earshot/data/resyn/CREDITS.md), [환경음](https://github.com/Leonxlnx/earshot/blob/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97/earshot/data/textures/CREDITS.md), [타악기](https://github.com/Leonxlnx/earshot/blob/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97/earshot/data/drums/CREDITS.md), [악기 음표](https://github.com/Leonxlnx/earshot/blob/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97/earshot/data/notes/CREDITS.md)의 CC0 또는 공개 도메인 선언을 따릅니다. Earshot은 기본 렌더의 상업 이용과 무표기 사용을 허용한다고 안내합니다. 개별 녹음의 원 배포 페이지나 사용자가 추가한 외부 녹음은 따로 확인합니다. [Earshot 이용 조건](https://github.com/Leonxlnx/earshot/blob/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97/README.md#licence)

- `keep`은 upstream `earshot`의 `make`, `sounds`와 기본 세트입니다. CLI의 입력과 카탈로그는 [upstream 제작 문서](https://github.com/Leonxlnx/earshot/blob/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97/docs/MAKE.md)를 따릅니다.
- `adapt`는 불확실한 결과를 인계에서 보류하고 실제 WAV를 검사하는 부분입니다. Superpowers의 [고정 저작 스킬](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/writing-skills/SKILL.md)에서 실패 사례를 실행해 계약을 확인하는 방향을 적용합니다.
- `omit`은 `real-sound`의 외부 녹음 수집·음악 편집·믹싱, 별도 청취 모델과 실행 프레임워크입니다. 이 호출의 로컬 효과음 합성에 필요한 범위는 기본 CLI까지입니다.
