<a id="external-production-tools"></a>
## 외부 제작 도구

Baoyu 제작 백엔드는 [목적별 목록](../../tk-artifacts/references/backend-selection.md#baoyu-선별-채택)의 7개 스킬을 선별 관리합니다. 현재 호스트의 설치와 실제 실행 기능을 읽기 전용으로 확인하고 [공식 문서](https://github.com/JimLiu/baoyu-skills)를 따릅니다. 필요한 개별 스킬만 `npx skills add JimLiu/baoyu-skills --skill <선택한-ID>` 형태로 설치 대상으로 제시하며 실제 설치기 지원 문법과 호스트·범위를 확인합니다. 전체 7개를 준비하는 승인된 요청에는 아래 ID를 선택합니다. 전체 저장소나 나머지 스킬을 자동 설치하지 않습니다.

`baoyu-infographic`, `baoyu-xhs-images`, `baoyu-comic`, `baoyu-article-illustrator`, `baoyu-cover-image`, `baoyu-slide-deck`, `baoyu-diagram`.

`baoyu-image-gen`은 기존 호스트 도구로 필요한 이미지 생성 기능을 충족하지 못하고 해당 호출 도구가 적합할 때만 별도로 검토합니다. 기존 설치본의 다른 스킬을 이 정책만으로 자동 제거하지 않습니다.

설명 모션은 [Explainroo 0.6.2](../../tk-artifacts/references/motion/explainroo.md)의 설치된 실행 경로, revision, 지원 언어 및 기록된 WAV 입력을 확인합니다. 필요한 버전이 없으면 아래 정적 검토와 승인 절차를 적용합니다. 한국어가 필요하면 승인된 호환 제작 경로를 확인합니다.

MP4 자막이나 합성 음성 고지에 libass가 필요할 때, 설치된 tk-artifacts의 `references/video/scripts/build_movie.py --diagnose-ffmpeg`를 Python으로 실행합니다. `subtitles_filter: true`를 확인하고 출력된 실행 파일을 사용합니다. 이 도우미는 PATH의 FFmpeg에 필터가 없을 때 `brew --prefix ffmpeg-full`의 실행 파일에서 필터를 검증한 경우에만 그 경로를 반환합니다. 필요한 도구를 설치할 경우 아래 승인 절차를 따릅니다.

HTML·Canvas 설명과 기존 영상 편집은 [Barty-Bart/motion-graphics](https://github.com/Barty-Bart/motion-graphics)(MIT)를 사용합니다. 설치된 스킬 디렉터리에서 `explainer-high-energy`, `explainer-engaging`, `explainer-default`, `motion-broll`, `object-separation`, `sound-effects` 중 선택한 스킬의 존재를 읽기 전용으로 확인합니다. 없으면 아래 정적 검토 및 승인 절차를 거쳐 `npx skills add Barty-Bart/motion-graphics --skill <선택한-ID>`로 선택한 스킬을 준비합니다. 렌더 선행 조건인 Playwright Chromium과 `ffmpeg`도 확인합니다.

[Stickman Video Director](https://github.com/kaomei/stickman-video-director)를 선택한 모션은 설치된 `directing-stickman-videos`와 해당 Code Engine 스타일의 공식 실행 경로를 읽기 전용으로 확인합니다. 공개 스타일은 공식 목록에서 확인하고, Node.js·FFmpeg/FFprobe·해당 스타일의 렌더러·글꼴·음성·에셋 선행 조건을 대조합니다. 없으면 아래 정적 검토 및 승인 절차를 거쳐 공식 설치 명령 `npx skills add kaomei/stickman-video-director --skill directing-stickman-videos`를 안내합니다.

1. 설치·업데이트할 외부 스킬·플러그인의 출처, 정확한 불변 revision과 패키지 경로를 확정합니다. 업데이트는 기존 기준도 확인합니다. 이 참조를 직접 읽은 호출자가 [외부 스냅샷 정적 검토](../../tk-skill-vet/references/workflow.md)를 적용해 실제 대상의 코드와 지침을 실행하지 않고 검토합니다.
2. 검토 범위 안의 설치 권고가 나온 대상만 설치 후보로 제시합니다. 출처·대상·revision이 미확정이거나 판정이 `Hold`·`Reject`이면 해당 설치 분기를 중단하고 근거와 가능한 대안을 안내합니다.
3. 권고 범위의 출처·revision·호스트·설치 범위·대상·명령을 알리고 별도 설치 승인을 받습니다. 승인이나 사용자 결정을 묻기 직전에 현재 설치된 [공통 질문 정본](../../tk-questioning/references/questions.md)을 읽습니다. 정본이 없으면 해당 분기를 중단하고 tk-doctor를 안내합니다.

승인되면 해당 호스트의 공식 설치 절차를 실행하고 실제 스킬 로딩과 필요한 기능을 확인한 뒤 원래 작업을 재개합니다. 새 세션이 필요하면 그 사실과 재개 방법을 알립니다. 거절하면 요청에 맞는 독립 파일 또는 채팅으로 대체할 수 있는 범위를 알리고 진행하며, 충족하지 못한 기능은 미완료로 남깁니다. Archify를 자동 폴백이나 설치 후보로 선택하지 않습니다. 외부 스킬을 TigerKit 내부 카탈로그의 패키지인 것처럼 등록하지 않습니다. 설치 제안은 호출자가 담당하며 tk-doctor는 사용자 요청에 따른 설정을 지원합니다.
