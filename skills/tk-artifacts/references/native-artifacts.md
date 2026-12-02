# Open Artifact 제작과 피드백

후속 요청의 요소가 기존 산출물에 이미 들어 있으면 먼저 그 위치와 확인 방법을 알려 줍니다. 별도 영상 등 새 매체가 필요한지 불명확하면 제작 전에 공통 질문 계약에 따라 한 번 확인합니다. 명시적인 새 매체 요청은 그대로 수행합니다.

자유형 Page를 새로 제작할 때 시각 방향이 미결이고 적용 가능한 디자인 가이드나 선례가 없으면 [신규 웹 UI 디자인](../../tk-setup-skills/references/engineering/references/frontend-design.md)을 읽습니다. 네이티브 타입·피드백 계약과 공식 제작 도구의 기준을 우선하며 문서·슬라이드 등 다른 매체에 웹 디자인 규칙을 강제하지 않습니다.

사용자 결정·승인·미충족 선행 조건을 묻기 직전에 현재 설치된 [공통 질문 정본](../../tk-setup-skills/references/questioning/references/questions.md)을 실제로 읽습니다. 정본을 확인하지 못하면 해당 분기를 중단하고 tk-setup-skills를 안내합니다. 이미 정했거나 위임한 선택과 유효 승인 범위를 재사용합니다.

적합한 자료는 Open Artifact를 기본 제작 백엔드로 사용합니다. [외부 제작 도구](../SKILL.md#external-production-tools)를 먼저 확인합니다. 문서 중심은 Docs, 구조·관계는 Whiteboard, 시간 변화는 Motion, 순차 교육은 Slides, 데이터는 Data/Sheets, 자유로운 상호작용과 HTML은 Page를 사용합니다. 지정한 매체를 존중하고 네이티브 타입을 우선합니다. 그림이 필요하면 baoyu-skills의 적합한 스킬을 활용하고 원본 사실과 그림의 텍스트를 대조합니다. 영상은 [영상 모듈](video/workflow.md)의 제작 기준을 적용합니다. Archify는 신규 제작과 설치 제안에서 제외합니다.

Page는 `capabilities: {"comments": true}`를 선언합니다. 기존 선언을 변경할 때 필요한 다른 capability도 보존합니다. [공식 Page 명세](https://github.com/JimLiu/open-artifact/blob/main/artifact-types/page/artifact-type/reference/capabilities.md)의 comments API를 읽고 Open Artifact 상단 바의 기본 코멘트 모드(요소 hover 하이라이트와 클릭 앵커)를 사용합니다. 페이지에 별도 코멘트 버튼을 만들지 않습니다. 별도 진입점이 꼭 필요한 경우에만 실제 대상 DOM 요소를 전달하는 `openComposer({ element })`를 사용합니다. `{ anchor, label }`을 넘기지 않습니다. 대표 설명 영역이 페이지 전체가 아닌 의도한 요소에 앵커링되는지 확인합니다. API 부재 시 읽기와 본래 동작을 보존하고 피드백 불가를 밝힙니다. 자체 저장소나 studio를 새로 만들지 않고 comments.json을 직접 수정하지 않습니다.

대표 영역의 코멘트 입력, 앵커 식별, 저장·조회와 Send to agent 경로를 확인합니다. 승인된 테스트 아티팩트에서만 실제 전송을 검증하고 사용자 메시지를 위조하지 않습니다. 미실행 왕복 검사는 Unverifiable로 기록합니다. 피드백을 기다리느라 세션을 차단하지 않습니다. 기존 아티팩트의 수정은 최신 파일을 읽고 사용자 편집을 보존하며 ArtifactComments로 응답합니다. 필요하면 tk-rewrite로 보완합니다.

독립 파일을 명시적으로 요청했거나 설치를 거절한 경우에는 지원되는 일반 파일 형식을 사용하고 네이티브 편집·피드백의 한계를 알립니다. 기존 HTML은 보존하며 [HTML 출력](../../tk-setup-skills/references/writing/references/html-output.md)과 해당 정적·브라우저 검사를 적용합니다. 신규 아티팩트에 레거시 HTML 조립기나 studio를 강제하지 않습니다.

선택한 타입의 설치 버전에서 공식 편집·내보내기·피드백 계약을 확인합니다. 네이티브 피드백을 제공하는 다른 타입도 해당 API로 대표 상태의 저장·조회를 검사하고, 실제 검증하지 않은 왕복은 결과에 명시합니다. 사용자 승인 범위를 벗어난 전송은 검증에 포함하지 않습니다. 실제로 열린 URL, 내보낸 파일과 적용된 검사 근거를 전달합니다.
