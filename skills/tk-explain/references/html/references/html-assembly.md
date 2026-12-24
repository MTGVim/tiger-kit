<a id="document-assembly"></a>
# Markdown 원고를 HTML로 조립하는 빌더

빌더를 쓰기로 했으면 [제작 경로](html-output.md#choose-html-path), [공용 컴포넌트](html-output.md#frozen-delivery-theme), [오프라인·접근성](html-output.md#common-single-html-contract), [독자 계약](html-output.md#reader-contract), [공통 테마](html-output.md#shared-theme), [섹션 설명](html-output.md#section-level-explanation-techniques), [정적 검사](html-output.md#static-checks-and-render-verification)를 읽습니다. 그 내용이 있을 때만 [비교표](html-output.md#comparison-table), [표현 프로필](html-output.md#presentation-profiles), [코드와 참조](html-output.md#code-and-reference-components), [관찰 근거](html-output.md#observable-evidence-and-precedents), [다운로드](html-packaging.md#download-and-file-sharing), [시각 블록 간격](html-output.md#visual-block-rhythm), [도해](html-output.md#conditional-figure-authoring), [미디어 내장](html-packaging.md#self-contained-media)을 추가로 읽습니다. 반복되는 문서 배치를 빠르게 조립할 때 사용합니다. 빌더는 50rem 폭의 본문 한 열을 기본으로 제공하고 `page.css`와 `page.js`를 인라인으로 포함합니다. 목차는 [문서 탐색 규격](html-output.md#document-navigation)을 따릅니다.

UTF-8 Markdown 원고는 선택 YAML 속성 뒤에 `# 제목`을 두고, 절 제목은 `## 절 제목`으로 작성합니다. 대화형 HTML·CSS·JavaScript가 필요한 자리에 `[[figure:이름]]`을 적고 `<figures>/이름.html`에 검토한 조각을 둡니다. 신뢰한 로컬 조각만 사용합니다. 원고와 조각은 설치 패키지 밖의 승인된 위치에 보존합니다.

```bash
python3 <tk-explain>/references/html/scripts/build_page.py <scratch>/manuscript.md <evidence>/report.html --figures <scratch>/figures
```

`<tk-artifacts>`는 현재 설치된 소유 패키지의 경로입니다. 그림 조각이 없으면 `--figures`를 생략합니다. 원고 문법과 옵션의 정본은 `build_page.py --help`입니다. `--allow-missing-figures`는 검증용 임시 출력에만 사용합니다. 다운로드를 호스트가 담당하거나 금지하면 `--no-download`로 조립하고 export payload도 삽입하지 않습니다.

- 그림이나 구성 요소의 CSS를 기본 문서 스타일에 덧붙일 때는 `--extra-css <파일>`을 사용합니다. `--css <파일>`은 기본 `page.css`를 교체합니다. 교체하는 CSS에도 본문 스타일과 `--text`, `--panel` 토큰 정의를 포함합니다.
- 독자가 요청했거나 핵심 판단에 필요 없는 부록은 `## 부록 ~~`로 접습니다. 목차에는 한 항목으로 표시합니다.
- 막대에는 `caption:`으로 측정 대상, `unit:`으로 단위를 적습니다. 빌더는 0을 허용하고 음수·비유한 값·누락된 지표를 거부합니다. 비율처럼 기준이 정해졌다면 `max: 100`처럼 모든 값 이상인 양의 유한한 기준을 지정합니다. 생략하면 최댓값을 씁니다. 차트에는 축 이름과 선의 뜻을 글자로 적습니다.
- 절 안의 부연이나 상세 근거는 `:::details 제목`으로 열고 `:::`으로 닫습니다. 접기 제목과 내부 문단·목록·표에는 본문과 같은 인라인 문법을 씁니다. 세부 제목은 `#### 제목`으로 작성합니다. 본문에서 지원하는 제목 수준은 H2–H4입니다.
- 그림 조각의 바깥 세로 간격은 래퍼에서 정합니다. 본문은 위 24px·아래 32px, 접힘 블록이나 콜아웃 안은 위 8px·아래 4px입니다. `check_page.py --browser`는 보고서의 연속 블록 사이가 40px를 넘으면 경고합니다. 새 페이지에서는 `[[figure:이름]]`으로 그림을 본문 열에 맞춥니다. 비교 도해의 레이블이나 값이 기본 50rem에서 읽기 어려우면 `--page-width wide`를 지정해 문단·표·그림의 열을 함께 최대 74rem으로 넓힙니다. 기존 원고의 `[[figure-wide:이름]]`은 넓은 그림 배치를 유지하며, 넓은 문서 모드에서는 본문 열에 맞춥니다.

원본을 확인한 뒤 [공용 전달 절차](feedback-studio.md#deliver-procedure)를 적용합니다.

<a id="comic"></a>
## 만화 배치

원고에 `[[figure:comic]]`을 넣고 `comic.html`에 읽는 순서대로 컷을 배치합니다. 아래 `…`은 각 이미지의 실제 Base64 데이터로, `image/webp`는 실제 형식으로 바꿉니다. 한 장짜리 만화는 `li` 하나에 넣습니다. 첫 컷 이미지의 제목과 도입을 유지하고, 대체 텍스트에 장면과 대사의 의미를 함께 씁니다.

```html
<ol class="comic" role="list">
  <li><img src="data:image/webp;base64,…" alt="먼저 도착한 손님이 주문표를 받아 듭니다."></li>
  <li><img src="data:image/webp;base64,…" alt="직원이 주문표의 번호를 부르자 손님이 음료를 받습니다."></li>
</ol>
```

빌더는 본문 폭이 690px 이상이면 두 열로, 더 좁으면 한 열로 표시합니다. 1280px와 390px에서 순서와 [확대 동작](feedback-studio.md#comic-zoom)을 확인합니다. 휴대폰에서 실제 이미지 폭을 재고, 그 폭에서 글자가 14px 이상으로 보이는지 확인합니다. 작으면 큰 글자로 만든 그림을 요청합니다.

## 대화 내역 공유

AI와 사용자의 발화를 시간순으로 공유하는 Page는 [대화 내역용 본문과 등록 절차](../../../../tk-artifacts/references/conversation-page.md)를 적용합니다.

## 제목 아래 속성과 결정 블록

저장소, 기준 커밋, 확인일과 기획 문서를 표시할 때는 원고 맨 앞의 `---` 사이에 YAML 속성을 적습니다. 제목 아래에 라벨과 값이 두 열로 표시됩니다. 값에는 한 개의 스칼라와 Markdown 인라인 링크를 사용할 수 있습니다. 링크 라벨 안의 백틱 코드는 코드로 표시됩니다. 속성에는 PyYAML이 필요하며, 제목 아래의 기존 한 줄 부제와 함께 쓸 수 있습니다.

```markdown
---
프론트: "[프론트 저장소](https://example.com/frontend)"
확인일: 2026-12-10
---
# 진입 경로 검토
```

`:::decision` 안에 주제 한 문장, 첫 열을 A·B·C 순서로 표기한 선택지 표, A안 이름을 담은 추천을 차례로 씁니다. 표 바로 아래에 `저장을 추천합니다. 변경 이력을 보존할 수 있습니다.`처럼 쓰거나 `> 추천: A. 저장`으로 콜아웃을 엽니다. 콜아웃 아래에 `> - 필요한 권한을 확인하세요.`처럼 목록을 붙일 수 있습니다. 선택지 순서나 추천을 확인하지 못하면 빌더가 표준 오류에 경고를 남기고 HTML을 생성합니다.

기본 `python3`에 PyYAML이 없고 승인된 로컬 uv 캐시에 설치본이 있으면 다음처럼 조립합니다.

```bash
uv run --offline --no-project --with PyYAML python -B <tk-explain>/references/html/scripts/build_page.py <scratch>/manuscript.md <evidence>/report.html
```

<a id="report-section-ids"></a>
## 절 링크와 목록 번호

`## 유형별 결과 {#results}`처럼 고정 ID를 주면 제목이 바뀌거나 절을 옮겨도 같은 위치를 가리킵니다. 접는 절은 `## 참고 ~~ {#references}` 형태를 씁니다. 고정 ID에는 영문자로 시작하는 영문·숫자·하이픈·밑줄 또는 `{#section-조사-근거}`처럼 기존 제목 기반 ID를 그대로 사용합니다. ID가 없으면 제목을 바탕으로 ID를 만들고, 제목이 중복되면 접미사를 붙입니다. 중복 제목의 절을 재배치하거나 제목을 바꿀 계획이 있으면 고정 ID를 적습니다. 기존 `#s1` 같은 순서 앵커는 현재 순서의 호환 링크입니다. 새 링크와 피드백 위치에는 고정 ID나 제목 기반 ID를 사용합니다.

원고의 번호 목록을 `3. 항목`으로 시작하면 HTML도 3번부터 표시합니다. 중첩 목록도 같은 규칙을 적용합니다.

<a id="concept-order-check"></a>
## 개념 순서 검사

[문서 구성과 개념 의존성](../../../../tk-writing/references/reader-formatting.md#document-dependency)을 정리한 다음, 확인할 개념마다 이름·사용 패턴·정의 패턴을 원고와 같은 작업 영역의 JSON 배열로 적습니다.

```json
[{"name":"유형 A","use":"유형 A","definition":"유형 A는 "}]
```

`python3 -B check_concept_order.py manuscript.md concepts.json --figures figures`를 실행합니다. 명시한 정규식으로 원고와 삽입 그림의 글·대체 텍스트를 읽는 순서에 따라 대조합니다. 제목과 접힌 영역은 펼친 정의로 세지 않습니다. ‘요약’ 절의 괄호 풀이와 화면에서 실제로 보이는 문구는 직접 확인합니다. 검사기는 표현의 뜻을 추론하거나 이미지 픽셀에서 글을 읽지 않습니다.


## 변형 갤러리 빌더

기존 [변형 갤러리 빌더](../../../../tk-brainstorm/scripts/build_variant_gallery.py)는 기준 항목을 정확히 하나 요구하고, ID 중복과 로컬 파일 누락 또는 허용 범위 이탈을 거부합니다. 링크와 썸네일은 출력 경로를 기준으로 만듭니다. 상위 공유 산출물 폴더를 사용하면 `--root`로 허용 범위를 명시합니다. 브라우저에 저장한 유지·제외 기록은 로컬 편의 기능입니다.

표의 열 너비는 필요할 때 머리글과 구분 줄 사이에 `| 4rem | 6rem | * | 8rem |` 같은 한 줄로 지정합니다. 양수 `px`·`rem`은 열 너비의 기준이고 `*`는 남은 공간을 나눕니다. 칸 안의 `<br>`은 줄바꿈으로 처리하며 코드 표기와 다른 HTML은 글자로 표시합니다. 넓은 표는 포커스로 접근할 수 있는 자체 스크롤 영역 안에 둡니다.
