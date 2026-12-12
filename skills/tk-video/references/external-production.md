# 영상 제작 도구 준비

`tk-update`는 `tk-video`와 TigerKit 의존성을 설치합니다. 새 모션을 제작할 때는 [외부 도구 준비와 기록](../../tk-skill-vet/references/external-tools.md)과 [독립 제작 세션](../../tk-delegation/references/external-production.md#independent-production)을 적용합니다. 승인한 동일 버전과 실행 환경을 재사용합니다.

1. [Motionmaxxing 공식 저장소](https://github.com/Tejashmakwana/motionmaxxing/tree/8c8ec0f2a6f6c9a0da15cd24f7b1298ab298368c)의 아래 커밋에서 루트 패키지를 검토합니다. 로컬 제작에 필요한 파일과 실행 경로, 라이선스, 네트워크·키 접근을 확인합니다. 다른 버전이나 사용자가 지정한 다른 도구는 해당 출처와 버전을 따로 검토합니다.
2. [외부 스킬 캐시](../../tk-skill-vet/references/external-skill-cache.md)에서 승인한 Git 트리를 검증해 프로젝트의 `motionmaxxing` 링크를 만듭니다. 기존 작업에 승인한 사본이 있으면 그대로 사용합니다. 아래 `CACHE`는 외부 스킬 캐시의 절대 경로이며, `PROJECT_SKILLS`는 비공개 작업공간의 호스트별 스킬 디렉터리입니다.
3. [공식 설치 요건](https://github.com/Tejashmakwana/motionmaxxing/blob/8c8ec0f2a6f6c9a0da15cd24f7b1298ab298368c/README.md#install)에 맞는 Node.js 22 이상, Python 3.9 이상, Chrome, FFmpeg와 FFprobe를 확인합니다. `look.py`에는 `drawtext`, 자막·합성음 고지에는 `subtitles` 필터가 필요합니다. `python3 <tk-video>/references/video/scripts/build_movie.py --diagnose-ffmpeg`로 찾은 실행 파일과 실제 PATH를 대조합니다. 3D는 사용할 브라우저에서 WebGL 2와 대표 장면 렌더를 먼저 확인합니다.

```bash
set -euo pipefail
python3 -B "$TK_SKILL_VET/scripts/external_skill_cache.py" \
  --cache "$CACHE" --skill motionmaxxing --tree "$TREE" \
  --link "${PROJECT_SKILLS:?}/motionmaxxing"
```

`TREE`는 검토한 커밋의 `git -C "$SOURCE" rev-parse "$REV^{tree}"` 출력입니다. 캐시에 없으면 승인된 검토용 Git 사본의 `git archive "$REV"`를 비공개 임시 경로의 `motionmaxxing` 디렉터리에 풀어 `--source <절대 경로>`로 넘깁니다. 새 제작 세션에서 `SKILL.md`와 `runtime/`이 검증한 사본에서 로드되는지 확인합니다. 호스트에서 링크 로딩과 캐시의 쓰기 격리를 확인할 수 없으면 검토한 트리의 작업별 사본을 사용합니다. 새 버전은 `/tk-update third-party`에서 요청한 경우에 확인합니다.

기본 실행은 로컬 코드와 승인된 소재만 사용합니다. 키 탐색, 외부 브랜드 수집, 원격 음성·이미지 생성, 게시 기능은 별도 요청과 해당 범위의 승인이 있을 때만 검토합니다. 원본 라이선스와 [NOTICE](https://github.com/Tejashmakwana/motionmaxxing/blob/8c8ec0f2a6f6c9a0da15cd24f7b1298ab298368c/NOTICE)를 보존합니다. GSAP는 로컬 렌더에 쓰고, 소스나 런타임을 배포할 때는 GSAP·Three.js·글꼴과 제3자 자산의 조건을 각각 확인합니다.
