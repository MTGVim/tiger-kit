---
name: tk-artifacts
description: "[user/auto] 독립 문서·슬라이드·화이트보드·모션·데이터·페이지·그림·카드뉴스·만화·영상·음원·지식 도감·제작 비교 갤러리를 명시적으로 요청하거나 제작을 위임받았을 때 사용합니다. 설명·소개 영상의 기획, 제작 비교 결과 갱신과 사용자 결정 기록도 담당합니다. 저장소가 계속 관리하는 README·AGENTS·docs의 작성과 갱신은 tk-docs가 담당합니다."
disable-model-invocation: false
argument-hint: "<산출물 요청> | --playground"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: adapted
    role: production
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-artifacts <산출물 요청> | --playground
```

- `--playground` · 설치본의 [Design System Playground](references/design-system-playground.html)를 읽기 전용으로 엽니다.

```text
/tk-artifacts 이 원고로 독립 HTML 설명 페이지를 만들어 줘
/tk-artifacts --playground
```

산출물 제작은 요청 범위와 매체별 승인 조건을 따릅니다. 저장소가 계속 관리하는 문서는 tk-docs가 담당합니다.

## Playground 열람

명시 호출의 인자가 `--playground` 하나이면 현재 설치된 `tk-artifacts`의 일반 파일 `references/design-system-playground.html`을 확인합니다. 확인한 파일을 호스트의 로컬 HTML 열람 기능으로 열고 종료합니다. 호스트에서 열 수 없으면 확인한 절대 경로를 링크로 반환합니다. 파일이 없거나 소유자가 다르면 해당 경로와 `tk-sync tk-artifacts`를 안내합니다. 이 분기는 제작, 파일 생성, 복사, 등록 또는 발행을 시작하지 않습니다. `--playground`에 다른 요청이나 인자를 섞으면 오류와 사용법을 출력합니다.

인자가 정확히 `template`이면 “Playground 열람은 `/tk-artifacts --playground`로 이동했습니다.” 한 줄을 출력하고 종료합니다.

<!-- tigerkit:universal-authoring-gate -->
## 공통 저작 품질 관문

이 스킬에서 질문·메시지·설명·보고서·Markdown·HTML·대본·자막·문서·스킬 본문 등 사람이 읽는 텍스트를 **새로 작성하거나 의미·표현을 수정하기 전에**, 설치된 글쓰기 공통 참조의 [모든 저작의 공통 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 이번 작업에서 읽고 적용합니다. 최종 산출물을 인계하기 전에 같은 기준으로 원고를 검사하고 문제를 수정합니다. 현재 작업에서 읽은 기준을 재사용하고 기존 작성·검증·승인 절차 안에서 적용합니다. 코드·명령·식별자·기계 판독 형식·인용과 고정 문구는 보호하며, 변경·전송·발행은 원래 승인된 범위에서만 수행합니다. 작성 작업을 수행할 때만 이 기준을 추가로 읽습니다.
<!-- /tigerkit:universal-authoring-gate -->


# 산출물 제작

요청된 결과 형식과 목적, 독자, 출처와 인계 제약을 확인합니다. 독립 문서나 자료의 제작 방식이 위임되면 목표에 맞는 매체를 선택합니다. 저장소가 관리할 README.md·AGENTS.md·docs의 작성·갱신은 `tk-docs`를 안내합니다. 승인된 구현에 필요한 문서 갱신은 `tk-develop` 등 기존 구현 담당자의 범위에 둡니다. 채팅 설명은 [tk-explain](../tk-explain/SKILL.md)에서 다룹니다.

현재 형식과 승인된 경계에 맞는 실행 참조만 읽습니다. 명령 예시의 모듈 경로는 해당 workflow.md가 있는 디렉터리입니다.

## 질문과 권한

사용자 결정, 승인 또는 미충족 선행 조건을 묻기 **직전에** 같은 설치 컬렉션의 [공통 질문 정본](../tk-questioning/references/questions.md)을 실제로 읽고 적용합니다. 에이전트가 사용자에게 보내는 모든 질문은 외부 제작 도구나 artifact type 문서가 질문 방식·도구·묶음을 따로 지정하더라도 이 정본의 형식·도구 우선순위·검사를 따릅니다. 외부 문서에서는 물을 항목, 선택지 후보, 미리보기 내용만 재사용합니다. 이미 답했거나 위임한 매체·스타일·옵션과 기존 유효 승인을 재사용합니다. 버전·설치·경로 등 조사할 수 있는 사실은 먼저 확인합니다. 선택과 설치·외부 전송·발행 등 권한 승인은 별개입니다. 정본이나 소유자가 누락되면 영향을 받는 분기를 중단하고 tk-sync를 안내합니다.

채팅 질문을 보내기 직전에 [공통 형식 검사](../tk-questioning/references/questions.md#채팅-대체-경로의-포콕식-형식)를 최종 질문 전체에 적용합니다. 마지막 답변 안내까지 검사한 본문을 보냅니다.

<a id="production-approval"></a>
## 제작과 검증 계획 승인

설명·소개 영상이나 모션은 기획 초안을 제시하기 전에 [영상 기획 합의](references/motion/workflow.md#video-planning-frontier)를 적용합니다. 기획만 요청하거나 외부 제작 스킬을 직접 지정한 경우에도 적용합니다.

본 제작을 시작하거나 제작을 위임하기 전에 산출물과 전달 형태, 기존 빌더·제작 도구의 검사에서 재사용할 근거, 새 전달 경계에서 실제 전달본으로 직접 확인할 항목을 제안하고 사용자에게 명시 승인을 받습니다. 독립 리뷰를 수행할지 또는 생략할지와 권고 이유를 승인안에 명시합니다. 수행을 권고하면 리뷰가 답할 질문, 대상, 검토 범위 또는 표본을 적습니다.

외부 제작 백엔드를 쓰는 제작안에는 [제작 전 기능과 외부 라이브러리 확인](references/external-production.md#production-capabilities)을 적용합니다. 라이브러리 등록을 제안하는 제작안에는 [등록 대상과 범위](references/library.md#등록-및-전달)를 포함합니다.

승인된 계획은 같은 범위의 후속 후보에도 적용합니다. 새 위험으로 독립 리뷰를 추가하거나 확대해야 하면 이유와 변경분만 제안하고 승인받은 뒤 수행합니다. 동일 파일과 동일 전달 조건에 적용되는 검사 근거를 재사용하고, 달라졌거나 근거가 없는 부분만 확인합니다. 승인된 독립 리뷰와 직접 검사 결과를 최종 전달본에 연결하고, 승인된 생략과 수행하지 못한 검사를 구별해 보고합니다.

외부 도구가 요구하는 제작 검사와 TigerKit 저장소 변경에 필요한 릴리스 리뷰는 이 승인안의 독립 리뷰 선택과 별개로 적용합니다.

## 자동 브라우저 재생 검사

제작·미리보기·전달 검증에서 브라우저를 사용해 미디어를 재생하기 전에 [검증 세션 음소거](../tk-verify/references/browser/workflow.md#media-playback-mute)를 적용합니다. 직접 실행한 Chrome과 외부 제작 도구의 브라우저 검사에도 같은 조건을 적용합니다.

## 형식과 실행 참조

분석 보고서는 [문서 구성과 개념 의존성](../tk-writing/references/reader-formatting.md#document-dependency)을 읽고 순서를 정합니다. 선택 UI가 필요한 HTML 결정 요청에는 [결정 요청 상자](references/html/references/html-components.md#decision-picker)를 적용합니다. 비율을 그래프나 캡션에 적을 때는 [명확한 글쓰기의 분자·분모 기준](../tk-writing/references/clear-writing.md#3-독자가-아는-말로-씁니다)을 적용합니다.

시각·모션·설명 자료의 기획·제작·검증에는 시각 판단 역량이 필요합니다. 현재 담당자가 그 역량과 실제 화면을 확인할 수단을 갖췄으면 승인 범위에서 직접 진행할 수 있습니다. 위임이 필요하면 [위임 기준](../tk-delegation/references/delegation.md)에 따라 해당 역할에 최상위 티어를 기본으로 요청합니다. 승인된 독립 리뷰는 제작과 분리된 검토자가 수행합니다.

- 직전 설명을 독립 문서로 남기는 요청은 지정 형식을 유지하고 [설명 자료](references/explanation/workflow.md)를 먼저 읽습니다. 일반 독립 문서·조사 페이지·DAG·화이트보드는 [로컬 HTML](references/local-html.md)을 읽습니다. 개념·상황·변경을 설명하는 페이지라면 [설명 자료](references/explanation/workflow.md) 분기를 먼저 읽고 `explanations` 경로와 정확성 확인을 따릅니다.
- 이미지 기반 PNG 슬라이드(Baoyu Slide Deck 또는 Ian Handdrawn PPT)는 [제작 백엔드 선택](references/backend-selection.md)에서 선택한 백엔드의 산출물과 이미지 생성 조건을 확인합니다.
- 모션 그래픽과 캐릭터 애니메이션은 [모션 제작](references/motion/workflow.md)을 읽습니다. 렌더한 MP4와 피드백용 HTML을 함께 전달합니다. 사용자가 네이티브 타입을 선택한 경우에는 [선택한 백엔드의 전달 계약](references/backend-selection.md#선택과-질문)을 적용합니다.
- 데모·설명 영상, MP4/GIF 및 원본 캡처 조립은 [영상](references/video/workflow.md)을 읽습니다.
- 영상 제작 백엔드가 요청에 맞는 음악을 자체 합성하면 그 음악을 사용합니다. 별도 배경음악이나 보컬곡 합성이 필요할 때는 [tk-music](../tk-music/SKILL.md)을 사용해 한 번의 요청 안에서 합성하고 검증합니다. 영상·게임의 새 음악은 현재 전달된 제작 문맥을 먼저 사용하고, 단독 음악의 필수 정보만 빠졌을 때 용도·분위기·길이·루프 여부 중 필요한 항목을 묻습니다. 배경음악은 인스트루멘탈, 보컬곡은 여성 리드 보컬을 기본으로 합니다. 사용자 의도에 맞춰 보컬 여부를 먼저 확정하고 구조화 필드를 구성합니다. `caption`에는 장르·분위기·악기·사용 문맥과 구조화 필드에 일치하는 지시만 담습니다. 영상·게임에서 부르는 가사는 `lyrics`, 명시한 보컬 지시는 `vocal_description`, 보컬 언어는 `vocal_language`로 전달합니다. 무보컬 요청은 `lyrics: "[Instrumental]"`로 전달하고 보컬 필드는 생략합니다. 재사용할 음원은 기존 제작 경로로 전달합니다. 말하는 음성은 다음 항목의 tk-tts 경로를 사용합니다.
- 새 말하는 음성이 필요하면 내장 도구·CLI·외부 제작 백엔드가 합성하기 전에 [tk-tts](../tk-tts/SKILL.md)를 호출합니다. 기정 엔진·화자와 유효한 승인을 전달하고 검증한 파일·길이·고지 receipt를 받아 조립합니다. 기존 음원 재사용과 무음 제작은 선택한 제작 경로로 진행합니다. 원고·장면·조립과 최종 검수는 제작 담당자가 유지합니다.
- 새 효과음·폴리·환경음을 생성할 때는 [tk-sfx](../tk-sfx/SKILL.md)에 장면, 역할, 길이와 반복 조건을 전달합니다. 제작 담당자가 검증한 WAV를 조립하고 최종 묶음의 전달과 등록을 맡습니다.
- 실제 래스터 이미지 생성·편집은 [tk-image-gen](../tk-image-gen/SKILL.md)의 백엔드 계약을 적용합니다. 기획·콘티·조판과 최종 검수는 해당 제작 분기가 담당합니다.
- 그림·삽화·표지·다이어그램·인포그래픽·카드뉴스와 프롬프트 인계는 [이미지](references/image/workflow.md), 페이지 연속성이 필요한 교육용 만화는 [만화](references/comic/workflow.md)를 읽습니다.
- 단일 HTML 지식 도감은 [도감](references/atlas/workflow.md)을 읽습니다.
- 제작 비교를 이어가거나 기존 제작 비교에서 새 실행 없이 사용자 채택·보류만 기록할 때는 [비교 실험 기록](references/comparison-records.md)을 읽습니다. 결정 기록만 요청받으면 기존 Markdown에 결정을 추가합니다.
- **비교 갤러리 `gallery`.** 기법별 결과와 계측을 함께 보여주는 오픈 테스트는 [gallery 템플릿](references/open-comparison.md#gallery-template)으로 조립합니다. 후보명을 가리는 비교는 [블라인드 비교](references/blind-comparison/workflow.md)를 따릅니다.
- 스킬·백엔드·모델·실행 경로를 바꾼 제작 실험은 [오픈 테스트](references/open-comparison.md)의 계측·검증 기준을 적용합니다.
- 설명 자료를 제작하거나 수정할 때만 [설명 자료 제작과 정확성](references/explanation/workflow.md)을 함께 읽습니다. 설명의 기존 근거와 목적지를 인계받아 사용합니다.

최종 산출물은 공통 [산출물 경로](references/artifact-paths.md)의 `~/.tigerkit/artifacts/<type>/<slug>/` 계약과 경로 결정 도우미를 사용합니다. 명시적 목적지와 상위 담당자의 증거 경로를 우선합니다. 쓰기 전에 [산출물 경로](references/artifact-paths.md)를, 비밀이나 인증이 필요한 분기에서는 [설정 조회 중 비밀 보호](references/artifact-paths.md#secret-safe-inspection) 및 [인증](references/authentication.md)을 읽습니다. 사용자가 직접 자격 증명을 입력해야 하면 승인된 앱과 경계를 확인하고 tk-wizard에 인계합니다. 제작 중 안전 규칙만 필요한 다른 업무는 해당 참조를 직접 읽습니다.

새 독립 산출물은 제작 시작 전에 [통합 라이브러리](references/library.md)의 출처 캡처를 실행하고 그 값을 등록 단계까지 보관합니다. 사용자가 아티팩트 라이브러리 적재를 명시했거나 라이브러리 고유 타입을 요청한 경우에만 같은 참조의 등록 명령을 사용합니다. 그 밖에는 파일을 전달합니다. 나중에 사용자가 아티팩트로 만들자고 하면 적재 승인으로 사용합니다. 대상 라이브러리가 없거나 불명확하면 짧게 확인하고 적재 시 실제 주소를 전달합니다. 사용자가 선택한 네이티브 타입은 해당 타입의 URL로 전달합니다. 로컬 경로를 전달할 때는 실제 존재하는 절대 경로를 사용합니다.

최종 파일 또는 URL, 적용한 실제 정적·화면·동작 검사, 차단 또는 미검증 범위를 전달합니다. 설치된 [채팅 전달 기준](../tk-writing/references/delivery.md)을 따릅니다. 외부 전송이나 발행은 별도로 승인된 범위에서 수행합니다.

<a id="external-production-tools"></a>
## 외부 제작 도구

백엔드 추천이나 선택이 필요하면 [제작 백엔드 선택](references/backend-selection.md)을 읽습니다. 외부 스킬을 쓰거나 설치·갱신을 제안할 때는 [외부 제작 도구의 설치 확인과 권한](references/external-production.md)을 읽습니다.
