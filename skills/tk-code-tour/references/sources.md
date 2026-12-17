# 코드 투어 설계 근거

2026-12-16에 각 저장소의 기본 브랜치를 아래 커밋으로 고정했습니다. 표의 링크는 판단에 사용한 원본입니다. 구현과 예시를 읽고 동작을 비교했습니다. 외부 패키지를 설치하거나 실행하지 않았고 코드, 템플릿, 문구와 자산도 배포본에 옮기지 않았습니다.

| 참고한 구현과 사례 | 유지하거나 조정한 방법 | 제외한 부분 |
| --- | --- | --- |
| [Guides](https://github.com/plannotator/guides/blob/3fc8c845ef66f0743ec472785aa5f9b7fcda9e21/skills/guided-review/SKILL.md) · guided-plan의 renderer.mjs와 paste-expiry 예시 | adapt. 설명 순서를 파일 정렬과 분리합니다. 장 안에서 같은 파일의 여러 위치를 짚을 수 있습니다. | omit. 계획 그림과 패치 원문을 원고에 넣는 방식은 제외했습니다. |
| [Plannotator](https://github.com/backnotprop/plannotator/blob/0805b75ea22cacbf3c965b380eddac15e71e73e2/packages/guide-viewer/GuideViewportManager.tsx) · GuideFileCard와 ReadOnlyDiffRenderer | adapt. 탐색 중에도 읽던 단계가 유지됩니다. 본문에 코드와 설명을 순서대로 배치하고 긴 투어에서는 화면에 가까워진 구간부터 그립니다. | omit. 전체 문서의 가상 스크롤과 별도 주석 저장소는 두지 않았습니다. |
| [Microsoft CodeTour](https://github.com/microsoft/codetour/blob/29955a004445d3fd2ad5df35dd00f9cc0400ba7d/src/player/index.ts) · .tours/intro.tour | keep. 순서와 줄 선택을 함께 이동합니다. adapt. 브라우저 주소의 단계 번호로 해당 위치를 다시 엽니다. | omit. 명령 실행과 편집기 의존성을 제외했습니다. |
| [Code Guide](https://github.com/seanoliver/code-guide/blob/441a54588d312ac4a154fc8bd4f3afea9c33c01e/skills/code-guide/build.py) · template.html과 sealed-pr-11 | adapt. 원본에서 검증한 위치만 표시합니다. 같은 문장이 반복되는 경우에도 고정 커밋의 줄로 구별합니다. | omit. 확대 캔버스, 외부 구문 강조 자원과 좌표 입력을 제외했습니다. |
| [Trail of Bits](https://github.com/trailofbits/skills/blob/c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5/plugins/review-walkthrough/skills/review-walkthrough/scripts/render_walkthrough.py) · rate-limit-walkthrough 평가 사례 | keep. 이전과 이후 줄을 구별합니다. adapt. Git 변경 구간 사이의 줄과 마지막 구간 뒤의 줄을 원본과 대조합니다. | omit. 모델이 패치를 다시 쓰거나 모든 변경을 리뷰 판정으로 분류할 필요가 없습니다. |
| [PR Lens](https://github.com/coldteadotai/pr-lens/blob/a4ca37731ed80a3fbb2a57144c6417eef7239e79/packages/renderer/src/atlas.ts) · welcome.walkthrough.json | adapt. 단계가 가리키는 대상을 데이터로 식별하고 화면의 위치는 렌더러가 계산합니다. | omit. 별도 그래프와 애니메이션을 제외했습니다. |
| [Projections](https://github.com/githubnext/projections/blob/184be8e954129d22844447e62f2a5be1f02f203b/packages/renderers/text-diff/src/folding.ts) · minimal 렌더러 | adapt. 추출과 표시를 분리합니다. 주변 세 줄을 남기고 생략한 구간은 화면에 그리지 않습니다. | omit. 별도 프레임·통신 규약과 두 번째 diff 알고리즘을 제외했습니다. |
| [PR Tour](https://github.com/YunSinLee/pr-tour/blob/fa31dd717bf559b52bb3d73e1751791ca18bdb82/skills/pr-tour/scripts/build_guide.py) · 한국어 Starlette 예시 | keep. 실제 파일의 줄 범위를 검사합니다. adapt. 파일별 변경 통계와 추가 근거를 같은 화면에서 확인합니다. | omit. 여러 개정판의 리뷰 상태 비교는 제외했습니다. |
| [Code Walkthrough](https://github.com/Alex979/code-walkthrough/blob/02f731a647fc3a75367be81ca8c6fc1bb97c3c9c/skills/code-walkthrough/assets/viewer/app.js) · greeting 예시 | adapt. 원고와 원본을 구분하고 표시할 때만 합칩니다. 여러 단계가 같은 파일을 참조해도 행은 한 벌만 보관합니다. | omit. 중간 편집 이력을 따로 재생하지 않습니다. |
| [PR Review Canvas](https://github.com/vintasoftware/pr-review-canvas/blob/45a1fd58ff7046e1064df53c6d3bda961d3343c7/src/canvas/export.ts) · ADR 0005와 작성 스킬 | adapt. 작성자용 자료와 읽기용 결과를 구분합니다. 피드백 원고 경로를 제외한 단일 파일을 별도로 검증합니다. | omit. 원격 댓글, 인증, 공유 서버는 범위에서 제외했습니다. |

## 배포 경계

루트 고지는 CodeTour, Code Guide, PR Lens, Projections, PR Tour가 MIT, Plannotator가 MIT와 Apache-2.0, PR Review Canvas가 Apache-2.0, Trail of Bits 저장소가 CC BY-SA 4.0입니다. Guides와 Code Walkthrough의 루트 라이선스는 미확인입니다. 모두 설계 참고로 한정했습니다. 생성하는 투어에는 대상 프로젝트의 코드가 들어갑니다. 엔진이 마지막 커밋 루트의 LICENSE, NOTICE, COPYING 계열을 찾아 함께 표시합니다. 파일별 예외, 이전 판에만 있는 고지, 하위 패키지별 권리는 전달 전에 별도로 확인합니다.

## 설계와 비용

원고가 소유하는 정보는 읽는 순서, 설명과 위치입니다. `sources.py`는 작업 폴더의 파일 대신 커밋의 blob을 읽고, Git이 계산한 변경 구간으로 이전·이후 행을 맞춥니다. `tour.py`는 참조 검증과 등록을 담당합니다. `render.py`는 tk-explain의 구문 강조와 전달 셸을 사용합니다. PR 만화의 boards.py에서 사용하는 초록과 빨강을 추가·삭제 줄과 수치에 적용했습니다. 진행 위치는 파란색입니다. 상태를 글자나 기호로도 표시하며 심각도는 매기지 않습니다.

2026-12-17에 [Guides의 변경 파일 규칙](https://github.com/plannotator/guides/blob/3fc8c845ef66f0743ec472785aa5f9b7fcda9e21/skills/guided-review/SKILL.md#coverage-rule-hard-constraint)을 대조했습니다. Git에 나온 파일을 모두 확인합니다(keep). Guides는 각 파일을 한 장이나 `unplacedFiles`에 배정합니다. TigerKit은 여러 장에서 인용한 구간과 앞뒤 세 줄을 합쳐 모든 변경 행과 대조합니다. 원고의 `omit`에 파일을 적으면 개요에 제외 사유를 표시합니다(adapt). 사유 없이 인용 가능한 파일을 건너뛰는 방식은 제외했습니다(omit). Guides의 공개 저장소에서 guided-review 전용 실행 테스트는 확인하지 못했습니다.

엔진은 원고에서 빠진 파일을 인용할 수 있는지 확인합니다. 인용한 파일의 변경 전후 줄을 맞춘 뒤 각 설명에 필요한 구간과 앞뒤 세 줄만 압축합니다. 코드 구간이 겹치면 같은 줄을 한 번만 담습니다. 단일 파일은 최대 600,000바이트, 16,000줄, 줄당 4,000자입니다. [Projections의 문맥 범위 계산](https://github.com/githubnext/projections/blob/e5110c4b66a600f00ba2a8ebf47c959fb956e638/packages/renderers/text-diff/src/folding.ts)과 [접기 테스트](https://github.com/githubnext/projections/blob/e5110c4b66a600f00ba2a8ebf47c959fb956e638/packages/renderers/text-diff/test/view.test.mjs)를 확인했습니다. 앞뒤 세 줄을 유지하고(keep), 인용 범위가 겹치면 합쳐서 용량을 계산합니다(adapt). 생략한 줄을 다시 펼치는 기능은 제외했습니다(omit).

1,500,000바이트 한도는 화면에 담는 코드에 적용합니다. 원본 비교와 공백 무시 보기에 쓰는 줄을 모아 UTF-8 본문과 줄당 줄바꿈 한 바이트를 셉니다. 두 판에서 공유하는 문맥과 같은 판의 같은 줄은 한 번만 셉니다. 엔진은 파일별로 원본을 읽어 검증하고 선택한 구간만 다음 단계에 넘깁니다. PR의 두 커밋을 내려받는 비용은 별도입니다.

브라우저에서 DecompressionStream을 사용할 수 없으면 설명만 표시합니다. 로컬과 갤러리의 저장 버튼은 공용 빌더가 패키징한 피드백 없는 HTML을 내려받습니다. 저장한 파일에 인용한 코드가 남으므로 외부에 전달하기 전에 공개할 범위와 라이선스를 확인합니다.

## 실제 리뷰 화면에서 확인한 차이

2026-12-16에 공유된 Guided Review와 [PR Review Canvas 데모](https://vintasoftware.github.io/pr-review-canvas/#demo-heading)를 브라우저에서 열고 체크, 다시 열기, 다른 단계로 이동, 새로고침을 비교했습니다. 두 데모에서 새로고침 후 방금 표시한 체크가 사라졌습니다. 설치형 제품의 저장 방식은 데모와 구분했습니다.

- [Guided Review 작성 지침](https://github.com/plannotator/guides/blob/3fc8c845ef66f0743ec472785aa5f9b7fcda9e21/skills/guided-review/SKILL.md)과 [GuideView](https://github.com/backnotprop/plannotator/blob/0805b75ea22cacbf3c965b380eddac15e71e73e2/packages/guide-viewer/GuideView.tsx)의 장별로 여러 근거를 묶는 방식을 채택했습니다. [GuideSectionCard](https://github.com/backnotprop/plannotator/blob/0805b75ea22cacbf3c965b380eddac15e71e73e2/packages/guide-viewer/GuideSectionCard.tsx)는 체크한 장을 접고 다시 펼쳐도 체크를 보존합니다. 투어에서도 완료한 장을 접고 다시 열 때 체크를 유지합니다. 접힌 제목은 읽던 자리에 남겨 다음 장으로 강제로 이동하지 않습니다. [데모 뷰어](https://github.com/backnotprop/plannotator/blob/0805b75ea22cacbf3c965b380eddac15e71e73e2/packages/guide-viewer/GuideViewer.tsx)의 세션 한정 저장과 외부 뷰어 의존성은 제외했습니다.
- Canvas의 [개요](https://github.com/vintasoftware/pr-review-canvas/blob/d874fba60cb328d144539df06ab64cc280081aee/static/js/overview.js), [진행률](https://github.com/vintasoftware/pr-review-canvas/blob/d874fba60cb328d144539df06ab64cc280081aee/static/js/progress.js), [변경량 집계](https://github.com/vintasoftware/pr-review-canvas/blob/d874fba60cb328d144539df06ab64cc280081aee/static/js/diffstat.js)와 [개요 테스트](https://github.com/vintasoftware/pr-review-canvas/blob/d874fba60cb328d144539df06ab64cc280081aee/browser/overview.spec.ts)를 비교했습니다. 확인할 질문과 관련 파일을 한곳에 두는 방식을 유지했습니다. Canvas는 한 파일이 여러 관심사에 걸칠 때 각 구간을 나눠 계산합니다. 투어의 설명 범위는 겹칠 수 있으므로 파일 전체 수치를 표시하고 전체 합계에 파일을 한 번씩만 셉니다. 코드 일부만 읽었을 때 파일 전체를 검토한 것으로 오인하지 않도록 장에만 완료 표시를 둡니다. 원격 승인과 댓글은 제외했습니다.
- 두 번째 Guided Review에서 다섯 장과 파일 열세 개를 한 페이지에 표시하는 방식을 확인했습니다. 1280px 화면에서 장 왼쪽 440px에 설명이 고정되고 오른쪽의 파일을 누르면 해당 영역으로 스크롤합니다. 문서 제목 22px, 장 제목 15px, 본문 13px의 비율을 적용했습니다. 본문을 위아래로 이어 읽도록 긴 코드의 별도 세로 스크롤은 생략했습니다.
- [GuideSectionCard](https://github.com/backnotprop/plannotator/blob/0805b75ea22cacbf3c965b380eddac15e71e73e2/packages/guide-viewer/GuideSectionCard.tsx)는 코드, 테스트, 생성 파일을 분류한 뒤 종류별로 저자의 순서를 유지할 수 있습니다. 투어의 파일 목록도 장 안에서 경로별로 한 번씩 표시합니다. 해설과 피드백은 파일 안의 코드 구간별로 유지합니다. 같은 파일의 서로 다른 줄을 다른 근거 사이에 배치할 수 있도록 원고의 순서를 그대로 사용합니다. [GuideFileCard](https://github.com/backnotprop/plannotator/blob/0805b75ea22cacbf3c965b380eddac15e71e73e2/packages/guide-viewer/GuideFileCard.tsx)의 파일 설명을 구간별 설명으로 좁혔습니다.
- 개요와 각 장의 그림은 같은 원고를 사용합니다. 전후 그림에는 이전·이후 판의 근거를 검증한 결과를 표시합니다. 전후 그림은 읽기 전용입니다. 각 결과값을 실제로 검증하는 테스트와 그림 문구를 대조합니다. 엔진은 그림이 설명하는 프로그램을 직접 실행하지 않습니다.

2026-12-17에 PR Review Canvas의 [개요 렌더러](https://github.com/vintasoftware/pr-review-canvas/blob/aaad2dc6279d6d9a3e78f326dafc35713e26d67b/static/js/overview.js)와 [화면 테스트](https://github.com/vintasoftware/pr-review-canvas/blob/aaad2dc6279d6d9a3e78f326dafc35713e26d67b/browser/overview.spec.ts)를 다시 확인했습니다. 화면 동작을 엔진 테스트에서 검사하는 방식은 유지했습니다(keep). 투어에서는 오프라인 파일의 장별 체크와 피드백 위치 복귀를 검사합니다(adapt). 투어마다 별도 서버를 실행하는 절차는 제외했습니다(omit).

[GuideView의 개요와 장 렌더링](https://github.com/backnotprop/plannotator/blob/0805b75ea22cacbf3c965b380eddac15e71e73e2/packages/guide-viewer/GuideView.tsx#L353)과 [PR Review Canvas 개요](https://github.com/vintasoftware/pr-review-canvas/blob/aaad2dc6279d6d9a3e78f326dafc35713e26d67b/static/js/overview.js#L99)는 개요 뒤에 단계 이름을 화살표로 나열하지 않습니다. 직접 작성한 개요 그림과 장별 근거는 유지했습니다(keep). 짧은 단계 이름은 장 제목에 배치하고, 원고의 전후 표와 트리에서 근거 블록으로 이동할 수 있게 했습니다(adapt). 장 제목과 블록 위치를 반복하는 두 자동 흐름도는 제거했습니다(omit).

## 파일 필터와 공백 비교

[GitHub의 PR 검토 문서](https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/reviewing-proposed-changes-in-a-pull-request)에 나온 공백 차이 숨기기와 파일 필터를 채택했습니다. [Linguist의 파일 분류](https://github.com/github-linguist/linguist/blob/ebda35ed17a8c60935e25f0a9845507b1417e479/lib/linguist/blob_helper.rb)와 [속성 목록](https://github.com/github-linguist/linguist/blob/ebda35ed17a8c60935e25f0a9845507b1417e479/docs/overrides.md)에서는 PR 전용 테스트 파일 판정 규칙을 확인하지 못했습니다. TigerKit은 `tests/`, `__tests__/`, `spec/`, `*.test.tsx`, `test_*.py`, `*_test.go`, `*Test.java` 같은 관례를 사용합니다. 프로젝트별 예외는 필터를 해제해 확인합니다. Git의 공백 무시 결과도 같은 줄 번호와 범위 검사를 거쳐 원본과 전환할 수 있습니다.
