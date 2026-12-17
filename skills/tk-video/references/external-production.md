# 영상 제작 도구와 음원 점검

[외부 도구 준비](../../tk-skill-vet/references/external-tools.md)에 따라 아래에서 이번 영상에 쓰는 항목을 모두 점검한 뒤 필요한 설치에 기존 승인을 적용하고 빠진 승인만 확인합니다. 도구 하나가 없어도 다른 항목의 점검을 계속합니다.

- 새 모션은 선택한 제작 도구의 실행 환경만 확인합니다. 기존 영상만 편집할 때는 조립에 필요한 FFmpeg와 FFprobe를 확인합니다. 사용자가 도구를 지정한 경우에는 해당 도구의 요건을 적용합니다.
- 제품 데모에 새 화면 녹화가 필요하면 [tk-verify](../../tk-verify/SKILL.md)에서 브라우저나 데스크톱에 맞는 도구와 녹화 기능의 사용 가능 여부를 먼저 확인합니다. 실제 조작과 녹화는 승인된 제작 범위에서 진행합니다.
- 음원은 제공받은 파일과 새로 합성할 소리를 구분합니다. 음향 연출을 위임받아 합성 여부가 열려 있으면 기획 전에 후보별 준비 상태를 확인합니다. 채택하지 않은 후보의 누락은 제작을 막지 않습니다. 기존 파일만 쓰는 부분에는 합성 도구가 필요하지 않습니다.
- Page 등록이 포함되면 [Open Artifacts 준비 상태](../../tk-artifacts/references/library.md#open-artifacts-준비와-복구)를 확인합니다. 등록은 완성본 검증 후에 진행합니다.

## 새로 합성하는 소리

tiger-audio를 사용하거나 후보로 검토할 때 [tk-audio의 읽기 전용 확인](../../tk-audio/references/tiger-audio.md#읽기-전용-확인)을 적용합니다. 내레이션은 선택한 화자, 배경음악은 무보컬 또는 보컬 모드, 효과음은 Earshot의 상태를 확인합니다. 호스트나 외부 음성 도구를 선택하면 [파일 합성 요건](../../tk-audio/references/tts/workflow.md#host-file-synthesis)을 적용합니다. 필요한 설치·다운로드는 해당 범위의 승인을 확인한 뒤 진행합니다.

## ExplainRoo 실행 환경

Node.js 20.11 이상, Chrome 또는 Chromium, FFmpeg와 FFprobe를 확인합니다. `python3 <tk-video>/references/video/scripts/build_movie.py --diagnose-ffmpeg`의 종료 코드, 선택 경로, 필요한 필터와 인코더를 확인합니다. 자막과 합성 고지에는 `subtitles` 필터가 필요합니다.

새 프로젝트는 `npm view explainroo dist-tags.latest`로 최신 배포 버전을 확인합니다. 같은 버전의 로컬 CLI가 있으면 재사용합니다. 새 패키지가 필요하면 승인 후 [최신판 실행 명령](motion/explainroo.md)을 사용합니다. 기존 프로젝트는 제작 기록과 호환되는 버전을 우선합니다. 최신판 조회가 실패하면 확인한 로컬 버전과 조회 실패를 알립니다. 선택한 CLI에서 `version`과 `doctor --json`을 실행합니다. `doctor`의 종료 코드와 항목별 상태를 함께 확인합니다. 외부 WAV 조립에서는 내장 음성 런타임·모델, espeak-ng와 misaki의 누락을 화면 렌더에 필요한 Node.js·Chrome·FFmpeg 오류와 구분합니다. 이 경로에서는 `doctor --fetch`와 내장 음성 생성을 생략합니다.

3D 장면이 있으면 렌더 브라우저의 WebGL 2 지원과 로컬 Three.js, 필요한 애드온과 물리 라이브러리의 사용 가능 여부를 확인합니다. 새 ExplainRoo 3D 프로젝트는 `npm view three dist-tags.latest`로 최신판을 확인합니다. 물리 계산에 cannon-es를 쓸 때만 `npm view cannon-es dist-tags.latest`도 실행합니다. 같은 버전이 있으면 재사용하고, 설치가 필요하면 승인 후 프로젝트 안에서 `three@latest`와 필요한 경우에만 `cannon-es@latest`를 준비합니다. 조회에 실패하면 로컬 버전과 확인하지 못한 항목을 알립니다. 제작 중이거나 기존 영상을 수정할 때는 [프로젝트에 기록한 버전](motion/explainroo.md)을 유지합니다. 버전 기록이 없는 기존 프로젝트는 `vendor/`의 본체와 애드온, 기존 물리 라이브러리와 잠금 파일을 그대로 사용합니다.

## 다른 도구를 지정한 경우

지정한 버전의 공식 설치 요건과 실제 경로를 확인합니다. Motionmaxxing은 설치된 `SKILL.md`, `runtime/`, Node.js, Python, Chrome과 FFmpeg·FFprobe를 확인합니다. 인증 설정과 선택 도구를 조회할 권한이 있을 때만 `scripts/providers.sh`를 실행합니다. 외부 스킬이 필요하면 [정적 검토와 승인](../../tk-skill-vet/references/workflow.md#review-and-approval)을 거쳐 [사용자의 스킬 관리 도구](../../tk-skill-vet/references/external-tools.md#skill-install-manager)로 검토한 버전을 준비합니다.

스크립트가 실패하거나 경로를 확인할 수 없으면 현재 세션에서 OS별 설치 경로와 실제 실행 결과를 확인하고 동일한 검사로 재검증합니다. 필수 기능이 부족하면 허용된 설치·복구를 진행하고 해결하지 못한 기능만 보류합니다. 별도 제작 환경과 버전 고정은 [비교·평가 작업의 독립 제작 세션](../../tk-delegation/references/external-production.md#independent-production)에 사용합니다.
