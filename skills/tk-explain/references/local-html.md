# 로컬 HTML 제작

개념·상황·변경을 설명하는 페이지는 [설명 자료](explanation/workflow.md) 분기를 먼저 읽고, 그 분기가 고른 HTML 출력 절과 `explanations` 경로·정확성 확인을 따릅니다. 문서·조사 페이지·DAG·화이트보드는 [HTML 확인 절](html/references/html-output.md#gate-html-checks)에서 항상 읽을 절, 문서 페이지의 절과 페이지에 내용이 있는 조건부 절을 읽습니다. [공용 컴포넌트](html/references/html-output.md#frozen-delivery-theme)와 [독자 계약](html/references/html-output.md#reader-contract)도 항상 읽습니다. DAG와 화이트보드에도 문서 페이지의 절을 적용합니다. 흐름도·DAG·화이트보드의 도형과 연결은 도해 절에 해당합니다. 유형별 검토는 제작 경로 표의 해당 행을 따릅니다.

문서·조사 페이지·DAG·화이트보드는 로컬 단일 HTML로 만듭니다. 슬라이드·시트는 지원하지 않으며 요청하면 그 사실과 HTML 대안을 알립니다.

목적·독자·근거와 확정 형식을 재사용합니다. 필요한 질문만 공통 질문 정본에 따라 묻습니다. [산출물 경로](../../tk-artifacts/references/artifact-paths.md)와 설명 자료에는 [정확성 기준](explanation/workflow.md)을 적용합니다. 시각 자료의 기획·제작·시각 검증을 위임할 때는 Visual 티어를 우선합니다.

공용 템플릿을 바꿀 때 대표 자료에서 화면과 동작을 확인합니다. 최종 HTML 절대 경로와 검증 결과를 전달합니다. 외부 게시나 전송은 별도 승인을 따릅니다.

최종 목적지는 공통 경로 결정 도우미로 정합니다. 문서·조사 페이지·DAG는 `--kind documents`, 화이트보드는 `--kind whiteboards`를 사용하며 기본값은 작업공간의 `.tigerkit/artifacts/<slug>/`입니다. 설명 전용 자료는 explanations를 사용합니다.

본문 HTML을 만든 뒤 [공용 HTML 전달 절차](html/references/feedback-studio.md#deliver-procedure)를 적용합니다.
