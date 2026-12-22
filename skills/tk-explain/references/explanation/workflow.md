# 설명 자료 제작과 정확성

<a id="explain-template"></a>
## `explain` 설명 자료

한 페이지 설명 자료는 공용 HTML 출력에서 [제작 경로](../html/references/html-output.md#choose-html-path), [공용 컴포넌트](../html/references/html-output.md#frozen-delivery-theme), [문서 탐색](../html/references/html-output.md#document-navigation), [오프라인·접근성](../html/references/html-output.md#common-single-html-contract), [독자 계약](../html/references/html-output.md#reader-contract), [공통 테마](../html/references/html-output.md#shared-theme), [섹션 설명](../html/references/html-output.md#section-level-explanation-techniques), [정적 검사](../html/references/html-output.md#static-checks-and-render-verification)를 읽습니다. 페이지에 그 내용이 있을 때만 [비교표](../html/references/html-output.md#comparison-table), [표현 프로필](../html/references/html-output.md#presentation-profiles), [코드 인용](../html/references/html-output.md#code-and-reference-components), [관찰 근거](../html/references/html-output.md#observable-evidence-and-precedents), [다운로드](../html/references/html-output.md#download-and-file-sharing), [시각 블록 간격](../html/references/html-output.md#visual-block-rhythm), [도해](../html/references/html-output.md#conditional-figure-authoring), [미디어 내장](../html/references/html-output.md#self-contained-media)을 추가로 읽습니다. 이 분기에서는 독자가 이해해야 할 관계와 설명의 정확성을 확인합니다.

독자, 이해할 관계, 확정된 사실과 사례, 형식·경로 등 사용자가 제시하거나 위임한 제약을 재사용합니다. 기존 페이지를 제작 선례로 삼을 때는 같은 작업에서 확정했거나 사용자가 지목한 페이지를 적용합니다. [설명 표현](references/visual-output.md)을 읽고 목적에 필요한 매체만 선택합니다. 기본 설명 페이지는 결론, 이해에 도움이 되는 그림 한 장, 부연, 근거 순으로 구성합니다. 사용자 결정·승인·미충족 선행 조건을 묻기 직전에 현재 설치된 [공통 질문 정본](../../../tk-questioning/references/questions.md)을 실제로 읽습니다. 정본을 확인하지 못하면 해당 분기를 중단하고 `/tk-update dry-run`으로 갱신 방법을 안내합니다.

<a id="illustration"></a>
독자가 무엇을 이해해야 하는지에 따라 그림 형식을 고릅니다. 인물마다 다르게 이해한 상황, 감정과 동기, 시간에 따른 행동은 [소책자 만화](references/explanation-techniques.md#04-zine-comic)로 보여 줍니다. 수나 상태를 비교하거나 구조와 순서를 한눈에 짚을 때는 도식을 씁니다.

<a id="tiger-comics"></a>
만화를 고르기 전에 `tiger-comics doctor --json`의 `ok`가 `true`인지 확인합니다. 명령이 없거나 실패하면 도식으로 설명하고, 사용자가 만화를 요청했을 때만 [설치 방법](https://github.com/MTGVim/tiger-comics#readme)을 알립니다. 설치하기 전에 승인을 받습니다. 대본은 `tiger-comics` 스킬의 제작 지침에 따라 씁니다. 스킬이 설치되어 있지 않으면 [공개된 지침](https://github.com/MTGVim/tiger-comics/blob/main/skills/tiger-comics/SKILL.md)을 읽습니다. 대본에는 독자와 선수 지식, 마지막에 답할 질문, 확인된 사실과 같은 사례에서 추적할 값을 반영합니다. 결론에 필요한 행동과 근거는 본편에 두고, 추가 증명이나 반례는 펼쳐 읽도록 구성합니다. 컷마다 따로 저장한 WebP와 대체 텍스트를 [만화 배치](../html/references/html-assembly.md#comic)에 따라 넣습니다.

<a id="explanation-selection"></a>
과거 산출물의 형식과 기법 ID는 보존합니다. 새 자료를 만들 때는 기존 기법 ID와 형식 카탈로그를 제외하고 독자의 목적에 맞는 매체 하나를 고릅니다. 사용자가 지정한 설명 방식이나 여러 변형 요청을 우선합니다.

- [설명 페이지 작성·검사](references/author-check.md)는 페이지를 만들거나 고칠 때, [기술 스택 맵](references/stack-map.md)은 해당 도식을 요청받았을 때 읽습니다.
- [그림 배치](references/illustration-planning.md), [AI 그림 위임](references/raster-illustration.md), [정밀 PNG](references/summary-image.md), [독립 애니메이션 SVG](references/animated-svg.md), [영상](references/video-output.md)은 선택된 제작 방식에만 적용합니다.

호스트의 아티팩트 폴더에 HTML을 넣는 경우에도 [공용 전달 절차](../html/references/feedback-studio.md#deliver-procedure)의 `deliver_page.py` 또는 `add_feedback_studio.py` 전달본을 그 폴더의 진입 HTML로 복사합니다. 복사한 진입 파일에 `check_page.py <최종.html> --require-feedback-studio`를 실행하고 결과를 완료 보고에 적습니다. 직접 작성한 HTML에는 `--profile gallery`를 함께 지정합니다. 셸 제외는 사용자가 명시적으로 요청한 경우에 적용합니다.

독립 HTML·이미지 설명 자료에는 명시적 목적지 또는 작업공간의 `.tigerkit/artifacts/<slug>/` 아래 최종 파일의 [산출물 경로](../../../tk-artifacts/references/artifact-paths.md)를 확인합니다. 최종 산출물 경로는 설치된 tk-artifacts의 `scripts/durable_artifacts.py`로 확인합니다. 원고, 검토, 근거와 캡처는 쓰기 경계를 확인한 뒤 이번 실행이 소유한 tmp·evidence 디렉터리에 저장합니다. 소유권과 덮어쓰기 권한이 확인되지 않은 기존 자료를 보존합니다.

## 4. 정확성 확인

설명 페이지에는 독립 리뷰를 권고하고 [제작과 검증 계획](../../SKILL.md#production-approval)에서 시행 여부를 정합니다. 리뷰를 진행하기로 했으면 결과를 확인한 뒤 등록·전달합니다. 승인된 리뷰를 확보하지 못한 경우에는 `Unverifiable`과 구체적인 차단 사유를 기록하고 Pass로 전달하지 않습니다.

모든 수치는 현재 세션에서 확보한 원본 집계 출력을 다시 읽고 옮깁니다. 기억이나 이전 요약에서 전사하지 않습니다. 원본 출력이 없거나 대조할 수 없으면 수치 옆에 미확인을 표시합니다.

`change`에는 요약 PNG와 래스터 일러스트레이션을 포함해 내용의 정확성을 확인하는 독립 리뷰를 권고합니다. 장면 그림이나 실시간 상호작용이 있으면 그 요소를 승인안의 리뷰 범위에 포함합니다. 리뷰 생략을 승인받은 `concept`는 소스를 확인하고, 파일이 있으면 해당 정적 검사를 사용합니다.

제작자는 요약 PNG와 래스터 일러스트레이션의 최종 이미지를 원본 근거와 대조하고 각 형식의 필수 자체 검사를 수행합니다. 사용자가 독립 리뷰를 사전 승인한 경우에만 새 리뷰어에게 최종 이미지, 소스 콘텐츠, `evidence.md`와 독자 제약을 제공합니다. 발견한 사실 오류를 수정하고 변경된 부분을 다시 검사합니다.
승인된 설명 페이지 리뷰에서는 새 리뷰어에게 전체 [리뷰 기준](references/review-rubric.md), 정확히 저장된 산출물, `evidence.md`, 독자의 목표·제약, 추출한 텍스트와 장면·캡처 이미지를 제공합니다. HTML에는 `scripts/visible_text.py`를 사용할 수 있습니다. 다른 형식은 해당 타입의 원본과 공식 검사 도구를 사용합니다. 로컬 Chrome을 사용할 수 있으면 설치된 tk-explain의 [캡처 도우미](../html/scripts/capture-page.mjs)를 사용합니다. 캡처 누락은 공개해야 할 시각 근거 공백입니다. 중요한 그림을 검사할 수 없거나 승인된 독립 리뷰를 확보할 수 없으면 `Pass`가 불가능합니다.
하위 에이전트를 호출하거나 재개하기 전에 [위임과 독립 평가](../../../tk-delegation/references/delegation.md)를 따릅니다. 능력 티어와 effort를 별도로 정하고 실제 호스트가 지원하는 설정만 명시합니다. 모델명·필드명·상속 동작을 보편 규칙으로 고정하지 않습니다.
낮은 심각도를 포함하여 근거 있는 H/B/O/N/V 콘텐츠 오류를 모두 수정합니다. 독립 리뷰에서 나온 high/medium/suspect 항목을 수정한 후에는 새 독립 리뷰어가 열린 발견 사항과 정확한 수정 범위, 직접 영향받는 경계를 검사하여 `ADDRESSED | NOT ADDRESSED`로 반환합니다. 기존 제작자를 재개해 수정하고, 공통 위임 계약의 재수정 한도와 조기 종료를 적용합니다. 최종 산출물에서 변경되었거나 근거가 없는 부분을 검사합니다. 메인 세션은 해당 검사 근거를 확인합니다. 영향받지 않는 제목, 레이블과 문체를 보존합니다. 레이블 자체가 잘못되었다면 최소한의 사실 수정을 할 수 있습니다. 렌더러 소유 P/R 한계는 콘텐츠 실패와 분리합니다.
작성한 콘텐츠를 변경한 뒤에는 다시 생성하고 검사를 최종 바이트에 결합합니다.
렌더링한 HTML 전달에는 설치된 글쓰기 공통 참조의 [공통 작성자 검사](../html/references/html-render.md#responsive-author-checks)를 기본으로 적용합니다. 설명의 정확성 및 교육 품질과 독립 리뷰 기준은 이 제작 분기에서 검사합니다. 별도 요청이 필요한 확장 브라우저·기기 행렬과 기본 검사를 구분합니다. 승인된 독립 검수를 마치지 못하면 해당 관문은 `Unverifiable`로 남깁니다.

[출처](references/sources.md)와 [라이선스](../../THIRD_PARTY_NOTICES.txt)를 보존합니다.
