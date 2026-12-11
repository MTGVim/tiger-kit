# 영상 제작 도구

설명 모션은 [Explainroo 0.6.2](motion/explainroo.md)의 설치된 실행 경로, revision, 지원 언어 및 기록된 WAV 입력을 확인합니다. 필요한 버전이 없으면 [설치 검토와 승인](../../tk-sync/references/external-production.md)를 적용합니다. 한국어가 필요하면 승인된 호환 제작 경로를 확인합니다.

MP4 자막이나 합성 음성 고지에 libass가 필요할 때, 설치된 tk-video의 `references/video/scripts/build_movie.py --diagnose-ffmpeg`를 Python으로 실행합니다. `subtitles_filter: true`를 확인하고 출력된 실행 파일을 사용합니다. 이 도우미는 PATH의 FFmpeg에 필터가 없을 때 `brew --prefix ffmpeg-full`의 실행 파일에서 필터를 검증한 경우에만 그 경로를 반환합니다. 필요한 도구를 설치할 경우 [설치 검토와 승인](../../tk-sync/references/external-production.md)를 따릅니다.

[Stickman Video Director](https://github.com/kaomei/stickman-video-director)를 선택한 모션은 설치된 `directing-stickman-videos`와 해당 Code Engine 스타일의 공식 실행 경로를 읽기 전용으로 확인합니다. 공개 스타일은 공식 목록에서 확인하고, Node.js·FFmpeg/FFprobe·해당 스타일의 렌더러·글꼴·음성·에셋 선행 조건을 대조합니다. 없으면 [설치 검토와 승인](../../tk-sync/references/external-production.md)를 거쳐 공식 설치 명령 `npx skills add kaomei/stickman-video-director --skill directing-stickman-videos`를 안내합니다.
