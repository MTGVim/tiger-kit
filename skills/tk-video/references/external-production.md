# 영상 제작 도구와 음원 점검

[외부 도구 준비](../../tk-skill-vet/references/external-tools.md)에 따라 아래에서 이번 영상에 쓰는 항목을 모두 점검한 뒤 필요한 설치에 기존 승인을 적용하고 빠진 승인만 확인합니다. 도구 하나가 없어도 다른 항목의 점검을 계속합니다. 새 버전과 시험 버전은 `check_backends.py tk-video`로 함께 확인하고, 새 소리를 합성하면 `tk-audio`를, 새로 녹화하면 쓰는 도구 이름을 더합니다.

- 새 모션은 선택한 제작 도구의 실행 환경만 확인합니다. 기존 영상만 편집할 때는 조립에 필요한 FFmpeg와 FFprobe를 확인합니다. 사용자가 도구를 지정한 경우에는 해당 도구의 요건을 적용합니다.
- 제품 데모에 새 화면 녹화가 필요하면 [tk-verify](../../tk-verify/SKILL.md)에서 브라우저나 데스크톱에 맞는 도구와 녹화 기능의 사용 가능 여부를 먼저 확인합니다. 실제 조작과 녹화는 승인된 제작 범위에서 진행합니다.
- 음원은 제공받은 파일과 새로 합성할 소리를 구분합니다. 음향 연출을 위임받아 합성 여부가 열려 있으면 기획 전에 후보별 준비 상태를 확인합니다. 채택하지 않은 후보의 누락은 제작을 막지 않습니다. 기존 파일만 쓰는 부분에는 합성 도구가 필요하지 않습니다.
- Page 등록이 포함되면 [Open Artifacts 준비 상태](../../tk-artifacts/references/library.md#open-artifacts-준비와-복구)를 확인합니다. 등록은 완성본 검증 후에 진행합니다.

## 새로 합성하는 소리

tiger-audio를 사용하거나 후보로 검토할 때 [tk-audio의 읽기 전용 확인](../../tk-audio/references/tiger-audio.md#읽기-전용-확인)을 적용합니다. 내레이션은 선택한 엔진과 화자, 배경음악은 무보컬 또는 보컬 모드, 효과음은 Earshot의 상태를 확인합니다. 호스트나 외부 음성 도구를 선택하면 [파일 합성 요건](../../tk-audio/references/tts/workflow.md#host-file-synthesis)을 적용합니다. 필요한 설치·다운로드는 해당 범위의 승인을 확인한 뒤 진행합니다.

## 화면 조립 환경

제작 도구와 관계없이 `python3 <tk-video>/references/video/scripts/build_movie.py --diagnose-ffmpeg`의 종료 코드, 선택 경로, 필요한 필터와 인코더를 확인합니다. 자막과 합성 고지에는 `subtitles` 필터가 필요합니다.

<a id="cinetic-environment"></a>
## Cinetic Studio 실행 환경

[제작 경로](backend-selection.md)에서 Cinetic Studio를 쓰기로 했을 때 다음 항목을 확인합니다.

- `uv --version`이 실행되는지 확인합니다. `film.py`는 uv로 Python 3.12와 고정한 `numpy`, `opencv-python-headless`, `skia-python`, `uharfbuzz`를 실행합니다. uv 캐시에 없으면 첫 실행에서 PyPI와 uv의 Python 배포처에서 내려받습니다. `uv run --offline --no-project --python 3.12 --with numpy==2.5.5 --with opencv-python-headless==5.1.0.95 --with skia-python==144.1 --with uharfbuzz==0.57.0 python -c "import cv2, numpy, skia, uharfbuzz"`가 성공하면 이미 준비된 상태입니다.
- PATH에서 `ffmpeg`와 `ffprobe`가 실행되고 `libx264` 인코더가 있는지 확인합니다. Cinetic의 렌더러가 두 명령을 이름으로 실행합니다.
- 고정 커밋의 `cinetic-studio`는 [프로젝트 도우미](motion/cinetic.md)가 GitHub에서 내려받아 지문을 확인하고 영상 프로젝트 안에만 둡니다. 이미 만든 프로젝트의 `vendor/cinetic-studio`가 있으면 그것을 쓸 수 있습니다.

패키지나 `cinetic-studio`를 새로 내려받아야 하면 출처와 위치를 알리고 [외부 도구 준비](../../tk-skill-vet/references/external-tools.md)의 승인 기준을 적용합니다. 화면은 CPU로 그리므로 GPU와 브라우저는 필요하지 않습니다. 3D가 있으면 대표 장면 1초를 렌더한 시간으로 전체 시간을 어림합니다. Python 패키지 버전은 `film.py` 첫머리에 고정돼 있어 같은 프로젝트는 같은 버전으로 다시 렌더합니다.

<a id="explainroo-environment"></a>
## ExplainRoo 실행 환경

기존 ExplainRoo 프로젝트를 수정하거나, 사용자가 ExplainRoo를 지정하거나, [기본값을 되돌린](backend-selection.md#rollback) 경우에 확인합니다. Node.js 20.11 이상, Chrome 또는 Chromium, FFmpeg와 FFprobe를 확인합니다.

새 프로젝트는 `npm view explainroo dist-tags.latest`로 최신 배포 버전을 확인합니다. 같은 버전의 로컬 CLI가 있으면 재사용합니다. 새 패키지가 필요하면 승인 후 [최신판 실행 명령](motion/explainroo.md)을 사용합니다. 기존 프로젝트는 제작 기록과 호환되는 버전을 우선합니다. 최신판 조회가 실패하면 확인한 로컬 버전과 조회 실패를 알립니다. 선택한 CLI에서 `version`과 `doctor --json`을 실행합니다. `doctor`의 종료 코드와 항목별 상태를 함께 확인합니다. 외부 WAV 조립에서는 내장 음성 런타임·모델, espeak-ng와 misaki의 누락을 화면 렌더에 필요한 Node.js·Chrome·FFmpeg 오류와 구분합니다. 이 경로에서는 `doctor --fetch`와 내장 음성 생성을 생략합니다.

<a id="gpu-render"></a>
ExplainRoo는 GPU를 쓸 수 있으면 반드시 GPU로 렌더합니다. 0.6.2의 기본 헤드리스 브라우저는 macOS에서 WebGL을 CPU(SwiftShader)로 그립니다. macOS에서는 첫 실행 전에 `export EXPLAINROO_CHROME=<tk-video>/references/video/scripts/gpu_chrome.sh`로 [GPU 래퍼](video/scripts/gpu_chrome.sh)의 절대 경로를 지정하고 `still`, `sheet`, 구간 렌더와 최종 렌더에 계속 사용합니다. 래퍼는 CPU 렌더용 인자를 빼고 설치된 Google Chrome이나 Chromium을 Metal로 실행합니다. 실행 권한이 없다는 오류가 나면 래퍼에 `chmod +x`를 적용합니다. 이미 다른 브라우저로 렌더한 프로젝트를 이어받으면 대표 장면의 글꼴과 색을 다시 비교합니다.

3D 장면이 있으면 대표 장면에서 `WEBGL_debug_renderer_info`의 `UNMASKED_RENDERER_WEBGL` 값을 확인하고, 1초 이내 구간을 렌더한 시간으로 전체 소요 시간을 추정합니다. 이름에 `SwiftShader`나 `llvmpipe`가 있으면 CPU로 그리는 상태입니다. GPU가 있는 환경이면 GPU로 바꾼 뒤 전체 렌더를 시작합니다. GPU를 쓸 수 없으면 이유와 늘어난 예상 시간을 먼저 알립니다. 래퍼는 macOS에서만 확인했고 Linux 설정은 미검증입니다.

3D 장면이 있으면 렌더 브라우저의 WebGL 2 지원과 로컬 Three.js, 필요한 애드온과 물리 라이브러리의 사용 가능 여부를 확인합니다. 새 ExplainRoo 3D 프로젝트는 `npm view three dist-tags.latest`로 최신판을 확인합니다. 물리 계산에 cannon-es를 쓸 때만 `npm view cannon-es dist-tags.latest`도 실행합니다. 같은 버전이 있으면 재사용하고, 설치가 필요하면 승인 후 프로젝트 안에서 `three@latest`와 필요한 경우에만 `cannon-es@latest`를 준비합니다. 조회에 실패하면 로컬 버전과 확인하지 못한 항목을 알립니다. 제작 중이거나 기존 영상을 수정할 때는 [프로젝트에 기록한 버전](motion/explainroo.md)을 유지합니다. 버전 기록이 없는 기존 프로젝트는 `vendor/`의 본체와 애드온, 기존 물리 라이브러리와 잠금 파일을 그대로 사용합니다.

## 다른 도구를 지정한 경우

지정한 버전의 공식 설치 요건과 실제 경로를 확인합니다. Motionmaxxing은 설치된 `SKILL.md`, `runtime/`, Node.js, Python, Chrome과 FFmpeg·FFprobe를 확인합니다. 인증 설정과 선택 도구를 조회할 권한이 있을 때만 `scripts/providers.sh`를 실행합니다. 외부 스킬이 필요하면 [정적 검토와 승인](../../tk-skill-vet/references/workflow.md#review-and-approval)을 거쳐 [사용자의 스킬 관리 도구](../../tk-skill-vet/references/external-tools.md#skill-install-manager)로 검토한 버전을 준비합니다.

스크립트가 실패하거나 경로를 확인할 수 없으면 현재 세션에서 OS별 설치 경로와 실제 실행 결과를 확인하고 동일한 검사로 재검증합니다. 필수 기능이 부족하면 허용된 설치·복구를 진행하고 해결하지 못한 기능만 보류합니다. 별도 제작 환경과 버전 고정은 [비교·평가 작업의 독립 제작 세션](../../tk-delegation/references/external-production.md#independent-production)에 사용합니다.
