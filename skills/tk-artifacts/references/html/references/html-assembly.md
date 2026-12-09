<a id="document-assembly"></a>
# Markdown 원고를 HTML로 조립하는 빌더

[HTML 출력](html-output.md)에서 빌더 사용을 선택했을 때 읽습니다. 반복되는 문서 배치를 빠르게 조립할 때 사용합니다. 빌더는 50rem 폭의 본문 한 열과 우상단 플로팅 버튼을 기본으로 제공하고 `page.css`와 `page.js`를 인라인으로 포함합니다. 목차는 [문서 탐색 규격](html-output.md#document-navigation)을 따릅니다.

UTF-8 Markdown 원고의 첫 줄은 `# 제목`, 절 제목은 `## 절 제목`으로 작성합니다. 대화형 HTML·CSS·JavaScript가 필요한 자리에 `[[figure:이름]]`을 적고 `<figures>/이름.html`에 검토한 조각을 둡니다. 신뢰한 로컬 조각만 사용합니다. 원고와 조각은 설치 패키지 밖의 승인된 위치에 보존합니다.

```bash
python3 <tk-artifacts>/references/html/scripts/build_page.py <scratch>/manuscript.md <evidence>/report.html --figures <scratch>/figures
```

`<tk-artifacts>`는 현재 설치된 소유 패키지의 경로입니다. 그림 조각이 없으면 `--figures`를 생략합니다. 원고 문법과 옵션의 정본은 `build_page.py --help`입니다. `--allow-missing-figures`는 검증용 임시 출력에만 사용합니다. 다운로드를 호스트가 담당하거나 금지하면 `--no-download`로 조립하고 export payload도 삽입하지 않습니다.

- 독자가 요청했거나 핵심 판단에 필요 없는 부록은 `## 부록 ~~`로 접습니다. 목차에는 한 항목으로 표시합니다.
- 막대에는 `caption:`으로 측정 대상, `unit:`으로 단위를 적습니다. 빌더는 0을 허용하고 음수·비유한 값·누락된 지표를 거부합니다. 비율처럼 기준이 정해졌다면 `max: 100`처럼 모든 값 이상인 양의 유한한 기준을 지정합니다. 생략하면 최댓값을 씁니다. 차트에는 축 이름과 선의 뜻을 글자로 적습니다.
- 그림 조각은 `tk-figure-spacing` 래퍼의 위 24px, 아래 48px 간격을 사용합니다. 본문보다 넓은 그림은 `[[figure-wide:id]]`를 사용하고 실제 화면에서 올바르게 배치되는지 확인합니다.

원본을 확인한 뒤 [공용 전달 절차](feedback-studio.md)를 적용합니다.

## 변형 갤러리 빌더

기존 [변형 갤러리 빌더](../scripts/build_variant_gallery.py)는 기준 항목을 정확히 하나 요구하고, ID 중복과 로컬 파일 누락 또는 허용 범위 이탈을 거부합니다. 링크와 썸네일은 출력 경로를 기준으로 만듭니다. 상위 공유 산출물 폴더를 사용하면 `--root`로 허용 범위를 명시합니다. 브라우저에 저장한 유지·제외 기록은 로컬 편의 기능입니다.
