# 영상 제작 도구 준비

`tk-sync`는 `tk-video`와 TigerKit 의존성을 설치합니다. 새 모션을 제작할 때는 [외부 스킬 검토와 승인](../../tk-skill-vet/references/workflow.md#review-and-approval)과 [독립 제작 세션](../../tk-delegation/references/external-production.md#independent-production)을 적용합니다. 승인된 같은 버전과 실행 환경을 재사용할 수 있습니다.

1. [Motionmaxxing 공식 저장소](https://github.com/Tejashmakwana/motionmaxxing/tree/8c8ec0f2a6f6c9a0da15cd24f7b1298ab298368c)의 아래 커밋에서 루트 패키지를 검토합니다. 로컬 제작에 필요한 파일과 실행 경로, 라이선스, 네트워크·키 접근을 확인합니다. 다른 버전이나 사용자가 지정한 다른 도구는 해당 출처와 버전을 따로 검토합니다.
2. 검토와 설치 승인을 마친 뒤 호스트별 프로젝트 스킬 디렉터리에 `motionmaxxing` 사본 하나를 만듭니다. 아래는 신뢰할 수 있는 Git 사본 `SOURCE`와 비공개 작업공간의 스킬 상위 디렉터리 `PROJECT_SKILLS`를 확인한 경우입니다. 두 경로는 별개의 실제 절대 경로로 지정합니다. 기존 설치본은 덮어쓰지 않고 일치 여부를 확인합니다.
3. [공식 설치 요건](https://github.com/Tejashmakwana/motionmaxxing/blob/8c8ec0f2a6f6c9a0da15cd24f7b1298ab298368c/README.md#install)에 맞는 Node.js 22 이상, Python 3.9 이상, Chrome, FFmpeg와 FFprobe를 확인합니다. `look.py`에는 `drawtext`, 자막·합성음 고지에는 `subtitles` 필터가 필요합니다. `python3 <tk-video>/references/video/scripts/build_movie.py --diagnose-ffmpeg`로 찾은 실행 파일과 실제 PATH를 대조합니다. 3D는 사용할 브라우저에서 WebGL 2와 대표 장면 렌더를 먼저 확인합니다.

```bash
set -euo pipefail
REV=8c8ec0f2a6f6c9a0da15cd24f7b1298ab298368c
SKILL="${PROJECT_SKILLS:?}/motionmaxxing"
test "$(git -C "${SOURCE:?}" rev-parse "HEAD^{commit}")" = "$REV"
mkdir -m 700 "$SKILL"
git -C "$SOURCE" archive --format=tar "$REV" | tar -xf - -C "$SKILL"
```

검토본과 설치본의 파일 목록·내용·실행 권한을 대조합니다. 새 제작 세션에서 실제로 로드한 `SKILL.md`와 `runtime/`이 이 사본에 있는지 확인합니다. 다른 사본이 로드되면 작업공간과 실제 경로를 바로잡은 뒤 진행합니다. 필요한 도구가 빠졌으면 해당 범위의 설치 승인을 확인합니다.

기본 실행은 로컬 코드와 승인된 소재만 사용합니다. 키 탐색, 외부 브랜드 수집, 원격 음성·이미지 생성, 게시 기능은 별도 요청과 해당 범위의 승인이 있을 때만 검토합니다. 원본 라이선스와 [NOTICE](https://github.com/Tejashmakwana/motionmaxxing/blob/8c8ec0f2a6f6c9a0da15cd24f7b1298ab298368c/NOTICE)를 보존합니다. GSAP는 로컬 렌더에 쓰고, 소스나 런타임을 배포할 때는 GSAP·Three.js·글꼴과 제3자 자산의 조건을 각각 확인합니다.
