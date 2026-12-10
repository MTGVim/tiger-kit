# TigerKit HTML 디자인 시스템

TigerKit이 전달하는 독립 HTML은 [공용 컴포넌트 CSS](skills/tk-artifacts/references/html/assets/artifact-components.css)를 사용합니다. 공용 전달 셸이 CSS를 파일에 포함하므로 HTML은 오프라인에서도 열립니다. 구조와 동작은 HTML과 JavaScript로 작성하고, 템플릿은 내용에 필요한 배치를 선택합니다.

## 공용 표면과 콘텐츠

공용 셸은 밝은 모드에서 흰 페이지와 중립색 표면을, 어두운 모드에서 짙은 남색 페이지와 한 톤 밝은 표면을 사용합니다. 상태는 색과 함께 테두리, 표시 또는 라벨로 구분합니다. 표준 서체는 Pretendard입니다. 문서 빌더와 Playground에는 Pretendard Regular를 포함해 오프라인에서도 같은 서체로 표시합니다. 실제 값은 공용 컴포넌트 CSS에서 관리합니다.

문서의 타이포그래피와 배치는 [문서 CSS](skills/tk-artifacts/references/html/assets/page.css) 또는 직접 작성한 문서 스타일에서 관리합니다. 콘텐츠는 관계와 정보를 전달하기에 적합한 배치를 선택합니다. 예를 들어 흐름도는 방향과 분기를, 화이트보드는 위치와 관찰을, 지식 도감은 분류와 항목의 차이를 보여 줍니다. 어두운 `stage` 배경과 카드, 콜아웃 같은 표현은 콘텐츠가 필요로 할 때 조합합니다.

## 컴포넌트와 조작

공용 상단바와 표면, 버튼, 입력, 선택 상태의 마크업은 [공용 컴포넌트 규격](skills/tk-artifacts/references/html/references/html-output.md#frozen-delivery-theme)을 따릅니다. 제목과 문서 탐색은 [문서 목차와 상단 조작](skills/tk-artifacts/references/html/references/html-output.md#document-navigation)를 적용합니다. 테마, 새로고침, 다운로드 및 피드백의 공용 UI는 [전달 셸](skills/tk-artifacts/references/html/references/feedback-studio.md)에서 제공합니다.

블라인드 일대일 비교는 본문에 제목과 단계 이동을 배치합니다. 결과 복사와 결과 다운로드는 접힌 메뉴 밖의 본문에 나란히 둡니다. 도감에서는 선택된 행과 분류 태그를 다른 배경으로 표시하고 미리보기를 본문과 함께 이동시킵니다. 데스크톱의 항목 탐색은 상단바 아래에 고정하고 목록만 스크롤합니다. 탐색은 공용 페이지 바탕과 구분선을 사용합니다. 모바일에서는 상단바의 항목 목록 버튼으로 같은 탐색을 엽니다. 검색과 분류 결과의 행은 콘텐츠 높이에 맞추고 원본 파일 링크는 해당 항목 제목 아래에 둡니다.

## 적용과 갱신

[Design System Playground](skills/tk-artifacts/references/design-system-playground.html)에서 공용 컴포넌트와 목차, 테마, 다운로드, 피드백을 확인합니다. 변경할 때는 [원고](docs/design-system-playground/manuscript.md)와 해당 HTML 조각을 수정하고, 공용 스타일의 변경은 CSS 정본에 반영합니다.

저장소 루트에서 다음 명령을 실행합니다. `scratch`에는 현재 실행에 할당한 빈 작업 디렉터리의 절대 경로를 지정합니다.

```sh
html_tools=skills/tk-artifacts/references/html/scripts
playground=docs/design-system-playground
python3 -B "$html_tools/build_page.py" "$playground/manuscript.md" "$scratch/playground-source.html" --figures "$playground" &&
python3 -B "$html_tools/deliver_page.py" "$scratch/playground-source.html" "$scratch/design-system-playground.html" --owner-skill tk-artifacts
```

생성본을 브라우저에서 확인한 뒤 `skills/tk-artifacts/references/design-system-playground.html`을 갱신합니다. 피드백을 전달할 때는 공용 피드백 버튼으로 위치와 의견을 기록하고 목록에서 복사합니다.
