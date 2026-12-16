# 코드 투어 설계 근거

2026-12-16에 각 저장소의 기본 브랜치를 아래 커밋으로 고정했습니다. 표의 링크는 판단에 사용한 원본입니다. 구현과 예시를 읽고 동작을 비교했습니다. 외부 패키지를 설치하거나 실행하지 않았고 코드, 템플릿, 문구와 자산도 배포본에 옮기지 않았습니다.

| 참고한 구현과 사례 | 유지하거나 조정한 방법 | 제외한 부분 |
| --- | --- | --- |
| [Guides](https://github.com/plannotator/guides/blob/3fc8c845ef66f0743ec472785aa5f9b7fcda9e21/skills/guided-review/SKILL.md) · guided-plan의 renderer.mjs와 paste-expiry 예시 | adapt. 설명 순서를 파일 정렬과 분리합니다. 장 안에서 같은 파일의 여러 위치를 짚을 수 있습니다. | omit. 계획 그림과 패치 원문을 원고에 넣는 방식은 제외했습니다. |
| [Plannotator](https://github.com/backnotprop/plannotator/blob/0805b75ea22cacbf3c965b380eddac15e71e73e2/packages/guide-viewer/GuideViewportManager.tsx) · GuideFileCard와 ReadOnlyDiffRenderer | adapt. 탐색 중에도 읽던 단계가 유지됩니다. 선택한 파일만 화면에 그리고 다른 파일을 본 뒤 안내 위치로 복귀합니다. | omit. 전체 문서의 가상 스크롤과 별도 주석 저장소는 두지 않았습니다. |
| [Microsoft CodeTour](https://github.com/microsoft/codetour/blob/29955a004445d3fd2ad5df35dd00f9cc0400ba7d/src/player/index.ts) · .tours/intro.tour | keep. 순서와 줄 선택을 함께 이동합니다. adapt. 브라우저 주소의 단계 번호로 해당 위치를 다시 엽니다. | omit. 명령 실행과 편집기 의존성을 제외했습니다. |
| [Code Guide](https://github.com/seanoliver/code-guide/blob/441a54588d312ac4a154fc8bd4f3afea9c33c01e/skills/code-guide/build.py) · template.html과 sealed-pr-11 | adapt. 원본에서 검증한 위치만 표시합니다. 같은 문장이 반복되는 경우에도 고정 커밋의 줄로 구별합니다. | omit. 확대 캔버스, 외부 구문 강조 자원과 좌표 입력을 제외했습니다. |
| [Trail of Bits](https://github.com/trailofbits/skills/blob/c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5/plugins/review-walkthrough/skills/review-walkthrough/scripts/render_walkthrough.py) · rate-limit-walkthrough 평가 사례 | keep. 이전과 이후 줄을 구별합니다. adapt. Git 변경 구간 사이의 줄과 마지막 구간 뒤의 줄을 원본과 대조합니다. | omit. 모델이 패치를 다시 쓰거나 모든 변경을 리뷰 판정으로 분류할 필요가 없습니다. |
| [PR Lens](https://github.com/coldteadotai/pr-lens/blob/a4ca37731ed80a3fbb2a57144c6417eef7239e79/packages/renderer/src/atlas.ts) · welcome.walkthrough.json | adapt. 단계가 가리키는 대상을 데이터로 식별하고 화면의 위치는 렌더러가 계산합니다. | omit. 별도 그래프와 애니메이션을 제외했습니다. |
| [Projections](https://github.com/githubnext/projections/blob/184be8e954129d22844447e62f2a5be1f02f203b/packages/renderers/text-diff/src/folding.ts) · minimal 렌더러 | adapt. 추출과 표시를 분리합니다. 문맥은 그대로 두고 다음 변경으로 건너뜁니다. | omit. 별도 프레임·통신 규약과 두 번째 diff 알고리즘을 제외했습니다. |
| [PR Tour](https://github.com/YunSinLee/pr-tour/blob/fa31dd717bf559b52bb3d73e1751791ca18bdb82/skills/pr-tour/scripts/build_guide.py) · 한국어 Starlette 예시 | keep. 실제 파일의 줄 범위를 검사합니다. adapt. 파일별 변경 통계와 추가 근거를 같은 화면에서 확인합니다. | omit. 여러 개정판의 리뷰 상태 비교는 제외했습니다. |
| [Code Walkthrough](https://github.com/Alex979/code-walkthrough/blob/02f731a647fc3a75367be81ca8c6fc1bb97c3c9c/skills/code-walkthrough/assets/viewer/app.js) · greeting 예시 | adapt. 원고와 원본을 구분하고 표시할 때만 합칩니다. 여러 단계가 같은 파일을 참조해도 행은 한 벌만 보관합니다. | omit. 중간 편집 이력을 따로 재생하지 않습니다. |
| [PR Review Canvas](https://github.com/vintasoftware/pr-review-canvas/blob/45a1fd58ff7046e1064df53c6d3bda961d3343c7/src/canvas/export.ts) · ADR 0005와 작성 스킬 | adapt. 작성자용 자료와 읽기용 결과를 구분합니다. 피드백 원고 경로를 제외한 단일 파일을 별도로 검증합니다. | omit. 원격 댓글, 인증, 공유 서버는 범위에서 제외했습니다. |

## 배포 경계

루트 고지는 CodeTour, Code Guide, PR Lens, Projections, PR Tour가 MIT, Plannotator가 MIT와 Apache-2.0, PR Review Canvas가 Apache-2.0, Trail of Bits 저장소가 CC BY-SA 4.0입니다. Guides와 Code Walkthrough의 루트 라이선스는 미확인입니다. 모두 설계 참고로 한정했습니다. 생성하는 투어에는 대상 프로젝트의 코드가 들어갑니다. 엔진이 마지막 커밋 루트의 LICENSE, NOTICE, COPYING 계열을 찾아 함께 표시합니다. 파일별 예외, 이전 판에만 있는 고지, 하위 패키지별 권리는 전달 전에 별도로 확인합니다.

## 설계와 비용

원고가 소유하는 정보는 읽는 순서, 설명과 위치입니다. `sources.py`는 작업 폴더의 파일 대신 커밋의 blob을 읽고, Git이 계산한 변경 구간으로 이전·이후 행을 맞춥니다. `tour.py`는 참조 검증과 등록을 담당합니다. `render.py`는 tk-explain의 구문 강조와 전달 셸을 사용합니다. PR 만화의 boards.py에서 사용하는 초록, 빨강과 주황을 추가, 삭제와 파일 수정 표시에 적용했습니다. 진행 위치는 파란색입니다. 상태를 글자나 기호로도 표시하며 심각도는 매기지 않습니다.

단계와 파일을 오가도 현재 설명과 순서는 유지됩니다. 본문을 한 번 압축하고 현재 파일만 화면에 올립니다. 초기 로드에는 gzip을 푸는 DecompressionStream이 필요합니다. 지원하지 않으면 설명만 읽을 수 있습니다. 브라우저 검색은 포함한 코드에서 문자열을 찾으며 호출 관계를 추론하지 않습니다. 단일 파일의 상한은 600,000바이트, 16,000줄, 줄당 4,000자입니다. 전체는 양쪽 원문 합계 약 1.5 MB까지 참조한 파일부터 넣습니다. 이 한도는 압축 전 코드와 화면에 그릴 행 수를 제한합니다. PR의 두 커밋을 내려받는 비용은 별도입니다.

큰 저장소에서는 전체 파일을 포함하는 비용과 실제로 탐색하는 범위를 먼저 비교합니다. 다음 개선 후보는 한도 초과 파일에 한해 검증한 변경 구간을 담는 방식입니다. GitHub에 전달하려면 공개할 파일과 라이선스, 저장소 권한, 원고 경로를 뺀 파일을 다시 확인해야 합니다. 현재는 개인 라이브러리까지만 등록합니다.
