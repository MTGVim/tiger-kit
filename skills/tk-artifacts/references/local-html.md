# 로컬 HTML 제작

개념·상황·변경을 설명하는 페이지는 [설명 자료](explanation/workflow.md) 분기를 먼저 읽고 `explanations` 경로와 정확성 확인을 따릅니다. 한 페이지 문서·설명 페이지는 [HTML 조립](../../tk-doctor/references/writing/references/html-assembly.md)의 보고서 프로필로 Markdown 원고를 조립합니다. 상호작용 그림은 `[[figure:이름]]` 조각으로 넣습니다. 빌더로 표현할 수 없는 고유 기법만 직접 작성하며 그 사유를 `evidence.md`에 남깁니다.

문서·조사 페이지·DAG·화이트보드는 로컬 단일 HTML로 만듭니다. 슬라이드·시트는 지원하지 않으며 요청하면 그 사실과 HTML 대안을 알립니다.

목적·독자·근거와 확정 형식을 재사용합니다. 필요한 질문만 공통 질문 정본에 따라 묻습니다. [산출물 경로](artifact-paths.md)와 설명 자료에는 [정확성 기준](explanation/workflow.md)을 적용합니다. 시각 자료의 기획·제작·검증에는 최상위 티어를 적용합니다.

HTML에 필요한 CSS·스크립트를 내장하고 외부 서비스 없이 열 수 있게 합니다. 콘텐츠와 관계를 의미 구조로 표현하고 작은 화면에서도 읽을 수 있게 합니다. DAG는 방향과 연결, 화이트보드는 공간 관계와 범례를 유지합니다. 공용 템플릿을 바꿀 때 대표 자료에서 화면과 동작을 확인합니다. 최종 HTML 절대 경로와 검증 결과를 전달합니다. 외부 게시나 전송은 별도 승인을 따릅니다.

최종 목적지는 공통 경로 결정 도우미로 정합니다. 문서·조사 페이지·DAG는 `--kind documents`, 화이트보드는 `--kind whiteboards`를 사용하며 기본값은 `<state-root>/artifacts/<type>/<slug>/`입니다. 설명 전용 자료는 explanations를 사용합니다.

본문 HTML을 만든 뒤 공용 전달 셸로 조립합니다. 테마, 페이지 피드백과 공용 영상 재생은 셸에서 제공합니다. [공용 HTML 전달 규칙](../../tk-doctor/references/writing/references/feedback-studio.md)을 따릅니다.
