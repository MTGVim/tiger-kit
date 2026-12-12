# 영상 제작 도구와 음원 점검

[외부 도구 준비](../../tk-skill-vet/references/external-tools.md)에 따라 아래에서 이번 영상에 쓰는 항목을 모두 점검한 뒤 필요한 설치를 제안합니다. 도구 하나가 없어도 다른 항목의 점검을 계속합니다.

- 새 모션을 만들 때는 아래 Motionmaxxing 설치 상태와 실행 환경을 확인합니다. 기존 영상만 편집할 때는 조립에 필요한 FFmpeg와 FFprobe를 확인합니다. 사용자가 도구를 지정한 경우에는 해당 도구의 요건을 적용합니다.
- 제품 데모에 새 화면 녹화가 필요하면 [tk-verify](../../tk-verify/SKILL.md)에서 브라우저나 데스크톱에 맞는 도구와 녹화 기능의 사용 가능 여부를 먼저 확인합니다. 실제 조작과 녹화는 승인된 제작 범위에서 진행합니다.
- 음원은 제공받은 파일과 새로 합성할 소리를 구분합니다. 음향 연출을 위임받아 합성 여부가 열려 있으면 기획 전에 후보별 준비 상태를 확인합니다. 채택하지 않은 후보의 누락은 제작을 막지 않습니다. 기존 파일만 쓰는 부분에는 합성 도구가 필요하지 않습니다.
- Page 등록이 포함되면 [Open Artifacts 준비 상태](../../tk-artifacts/references/library.md)를 확인합니다. 등록은 완성본 검증 후에 진행합니다.

## 새로 합성하는 소리

설치된 담당 스킬에서 다음 검사를 실행합니다. 음악과 효과음의 `--check-runtime`은 종료 코드가 0이어도 `status`가 `missing`이면 준비가 필요합니다. `verified`는 실행 환경 검사 결과입니다.

- 내레이션은 [tk-tts의 음성 선택](../../tk-tts/references/tts/workflow.md#voice-selection)에 따라 확인합니다. Supertonic 3는 전용 환경에서 선택한 화자로 [모델과 런타임 검사](../../tk-tts/references/tts/references/installation.md)를 실행합니다. 화자 ID를 `--voice`로 지정하고 `--verify`를 실행합니다. 다운로드는 별도 승인을 받습니다.
- 효과음은 [Earshot 준비 절차](../../tk-sfx/references/earshot.md)에 따라 `python3 -B <tk-sfx>/scripts/generate.py --check-runtime`으로 확인합니다. 설치 기록이 `verified`이면 같은 전용 환경에서 `"$TIGERKIT_EARSHOT_VENV/bin/python" -IB -m earshot make --help`가 성공하는지도 확인합니다. 실제 WAV 합성은 제작 승인 후 검증합니다.
- 배경음악은 [ACE-Step 준비 절차](../../tk-music/references/ace-step.md)에 따라 합성에 필요한 `sandbox-exec`, `ffmpeg`, `ffprobe`의 실행 경로를 확인합니다. 설치된 Python 3.12로 `python3.12 -B <tk-music>/scripts/generate.py --check-runtime`을 실행해 모델과 실행 파일도 검사합니다. uv에서 Python을 관리하면 `python3.12` 대신 `uv run --offline --no-python-downloads --no-project --python 3.12 python`을 사용합니다. 합성할 때도 [tk-music의 실행 예시](../../tk-music/SKILL.md)에서 `-B` 앞부분을 검사에 사용한 Python 호출 방식으로 맞춥니다.

[Motionmaxxing으로 음원을 배치하고 믹싱](motion/motionmaxxing.md)할 때는 기존 파일이나 위 스킬이 만든 WAV를 사용합니다. 이 파일들은 ElevenLabs API 키 없이 로컬에서 믹싱할 수 있습니다.

## Motionmaxxing 설치 상태

새 2D·3D 모션은 현재 세션에서 Motionmaxxing으로 제작합니다. [공식 설치 안내](https://github.com/Tejashmakwana/motionmaxxing#install)를 확인하고 실제 호스트에서 로드한 `SKILL.md`와 `runtime/`을 확인합니다. 현재 설치본이 필요한 기능을 제공하면 그대로 사용합니다.

Motionmaxxing이 없으면 [외부 스킬 검토와 승인](../../tk-skill-vet/references/workflow.md#review-and-approval)에 따라 설치 또는 중단을 사용자에게 제시합니다. 설치를 승인받았으면 [공식 저장소](https://github.com/Tejashmakwana/motionmaxxing)를 사용해 승인된 호스트의 사용자 스킬 경로에 등록합니다. 별도 Git 사본이 있으면 공식 `install.sh`의 `--dir`로 해당 경로를 지정해 기본 심볼릭 링크 방식을 사용합니다. 설치기의 대상과 기존 파일을 확인한 뒤 실행합니다. 설치 후 현재 호스트에서 로드되지 않으면 호스트의 스킬 새로고침 또는 재시작 절차를 안내합니다.

공식 저장소를 별도 사본으로 준비할 경우, 승인한 실제 절대 경로에 다음 절차를 사용합니다. `TARGET`은 사용자 전역 스킬 디렉터리 아래의 `motionmaxxing` 경로입니다.

```sh
git clone https://github.com/Tejashmakwana/motionmaxxing "$SOURCE"
bash "$SOURCE/install.sh" --dir "$TARGET"
```

## 실행 환경 확인

Motionmaxxing이 없으면 공식 설치 요건으로 나머지 도구를 먼저 확인합니다. 설치된 경우에는 인증 설정과 선택 도구를 조회할 권한이 있을 때만 `scripts/providers.sh`를 실행합니다. 그 외에는 필요한 실행 파일과 필터만 직접 검사합니다. 두 경우 모두 Node.js, Python, Chrome, FFmpeg·FFprobe를 확인합니다. `ready`와 별도로 누락된 필터와 도구 경로를 확인합니다. TigerKit 조립기까지 필요한 환경은 `python3 <tk-video>/references/video/scripts/build_movie.py --diagnose-ffmpeg`로 실제 사용할 FFmpeg에서 두 제작 경로의 필터·인코더를 함께 확인합니다. FFmpeg 후보가 여러 개면 Motionmaxxing도 같은 바이너리를 사용하도록 PATH를 맞춥니다. 3D 제작에서는 실제 사용할 브라우저에서 WebGL을 확인하고 제작 승인 후 대표 장면을 렌더링합니다.

스크립트가 실패하거나 경로를 확인할 수 없으면 현재 세션에서 OS별 설치 경로와 실제 실행 결과를 확인하고 동일한 검사로 재검증합니다. 필수 기능이 부족하면 필요한 도구의 설치·보완 또는 중단을 제안합니다. 별도 제작 환경과 버전 고정은 [비교·평가 작업의 독립 제작 세션](../../tk-delegation/references/external-production.md#independent-production)에 사용합니다.
