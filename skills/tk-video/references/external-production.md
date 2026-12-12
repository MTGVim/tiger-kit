# 영상 제작 도구

Explainroo와 Stickman은 선택한 도구만 [외부 도구 검토와 독립 제작 세션](../../tk-delegation/references/external-production.md)에 따라 준비합니다. 기획 단계에는 공식 문서에서 지원 기능을 확인하고, 설치 후 실제 도구와 다시 대조합니다.

- [Explainroo 0.6.2](motion/explainroo.md)의 고정 revision에 포함된 스킬과 공식 CLI를 사용합니다. CLI를 npm으로 설치하는 경우 고정 패키지와 무결성을 확인하고 공식 설치 안내에 따라 작업공간의 로컬 prefix에 설치합니다. 설치된 작업공간 실행 파일의 `--version`, `docs`, `formats`를 확인합니다. 이미 확인된 공용 실행 경로와 캐시는 해당 작업에서 쓸 수 있는 경우에 재사용합니다. 한국어는 별도 WAV 조립 절차를 따릅니다.
- [Stickman Video Director](https://github.com/kaomei/stickman-video-director)는 선택한 revision의 `directing-stickman-videos` 패키지를 사용합니다. Code Engine 스타일과 Node.js·FFmpeg/FFprobe·렌더러·글꼴·음성·에셋 요구를 공식 문서와 작업공간 설치본에서 대조합니다.

MP4 자막이나 합성 음성 고지에 libass가 필요하면 설치된 tk-video의 `references/video/scripts/build_movie.py --diagnose-ffmpeg`를 Python으로 실행합니다. `subtitles_filter: true`를 확인하고 출력된 실행 파일을 사용합니다. PATH에서 필터를 찾지 못하면 도우미가 `brew --prefix ffmpeg-full`에 있는 필터를 검사합니다. 도구가 없으면 [FFmpeg 공식 설치 안내](https://ffmpeg.org/download.html)와 [검토와 설치 승인](../../tk-skill-vet/references/workflow.md#review-and-approval)을 따릅니다.
