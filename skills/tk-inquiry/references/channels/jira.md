# Jira

- 대상 화면이 초안을 실질적으로 바꾸는 경우에만 이를 확인합니다. Jira Cloud REST API v3의 댓글 본문은 Atlassian Document Format (ADF)을 사용합니다. Jira Server/Data Center와 레거시 연동은 Wiki Markup을 비롯한 다른 형식 경로를 사용할 수 있습니다. 실제 Jira 렌더링 방식에 맞춰 서식을 확인합니다. 사용자가 Jira Cloud 웹 편집기에 직접 붙여 넣는 복사용 초안은 편집기가 인식하는 Markdown 단축 문법(`-` 목록, `1.` 번호, 백틱 코드)으로 씁니다. Wiki Markup은 Server/Data Center나 Wiki Markup을 받는 연동 경로에만 씁니다. 대상이 불분명하면 웹 편집기 붙여 넣기를 기본으로 합니다.
- 일반적인 복사용 댓글은 제목 없이 짧고 서로 연결되는 몇 개의 문단으로 작성합니다. 구체적인 동작과 질문 또는 검토 요청을 명시합니다. 서로 다른 답변을 하기 쉬워질 때만 개별 질문에 번호를 붙입니다. 보고서식 구획과 불필요한 중첩이나 표를 피합니다.
- 관련 근거나 행동을 댓글에서 설명합니다. 근거 문서·티켓·디자인 시안과 코드의 링크에는 모순 예외를 포함한 본 스킬의 근거 링크 규칙을 따릅니다.
- 검증된 경우에만 이슈 키와 관련된 현재 상태를 명시합니다. 각 요청에 답하거나 요청을 종결하는 데 필요한 근거를 포함합니다.
- 의도한 Jira 계정이 검증되었고 목적지에서 해당 계정을 식별할 수 있을 때만 사람 멘션을 사용합니다. 멘션 문법과 계정 식별자는 확인된 값만 사용합니다. 웹 편집기에 붙여 넣은 `@이름`은 글자로 남을 수 있으므로, 붙여 넣은 뒤 자동 완성에서 사람을 다시 골라야 한다고 초안 밖에 알립니다. 승인받아 도구로 등록할 때는 그 도구가 지원하는 멘션 문법에 확인한 계정 식별자를 넣고, 등록 뒤 저장된 댓글에서 멘션과 링크를 확인합니다.

<a id="official-references"></a>
## 공식 참조

- [Jira Cloud REST API v3](https://developer.atlassian.com/cloud/jira/platform/rest/v3/intro/)
- [Atlassian Document Format](https://developer.atlassian.com/cloud/jira/platform/apis/document/structure/)
- [Atlassian Document Format과 Wiki Markup 소개](https://developer.atlassian.com/platform/framework/adf-builder/technical/about-adf/)

<a id="linked-report-draft"></a>
## 상세 보고서 링크가 있는 댓글

수신자가 상세 보고서를 열 수 있으면 첫 줄에 무엇을 했는지 한 문장으로 알리고 다음 줄에 링크를 둡니다. 링크 아래 핵심 결과를 불릿 3~5개로 정리합니다. 불릿 하나는 한두 문장으로 쓰고, 판단을 바꾸는 이유나 수치만 덧붙입니다. 요청은 마지막 한 줄에 둡니다. 예를 들어 “문서에 정리한 2건(분류 조건, 적용 시점)마다 1안과 2안 중 어느 쪽이 맞는지 답해 주세요.”와 같이 씁니다.

제목이나 굵은 구획을 사용하지 않습니다. 세부 수치, 근거와 추천 이유는 보고서에서 읽을 수 있게 합니다. 붙여 넣기 전 링크를 뺀 본문이 10줄 안팎인지, 요청 문장에 각 확인 항목 이름이 있는지 확인합니다. 링크가 없거나 수신자가 열 수 없으면 답변에 필요한 맥락을 본문에 씁니다.
