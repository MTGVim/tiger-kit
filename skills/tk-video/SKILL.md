---
name: tk-video
description: "ExplainRoo로 2D 설명 영상과 Three.js를 활용한 3D 영상과 애니메이션을 만들거나, 화면 녹화와 제공 영상을 데모로 조립하고 검증합니다."
disable-model-invocation: false
argument-hint: "[yolo] <영상 제작 요청>"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: adapted
---

직접 호출하거나 상위 작업에서 `yolo`를 이어받으면 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-video [yolo] <영상 제작 요청>
```

- `yolo` · 주제와 자료에 맞게 구성·연출을 정하고 제작과 검증을 진행합니다. 주제를 찾을 수 없으면 주제만 묻습니다. [공통 실행 기준](../tk-writing/references/cli-arguments.md#yolo)을 적용합니다.

```text
/tk-video 일부가 긁힌 QR코드를 읽는 원리를 2D 영상으로 보여 줘
/tk-video yolo 지구와 달의 움직임을 3D로 설명해 줘
/tk-video 화면 녹화 두 편을 하나의 데모로 묶어 줘
```

<!-- tigerkit:universal-authoring-gate -->
## 공통 저작 품질 관문

이 스킬에서 질문·메시지·설명·보고서·Markdown·HTML·대본·자막·문서·스킬 본문 등 사람이 읽는 텍스트를 **새로 작성하거나 의미·표현을 수정하기 전에**, 설치된 글쓰기 공통 참조의 [모든 저작의 공통 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 이번 작업에서 읽고 적용합니다. 최종 산출물을 인계하기 전에 같은 기준으로 원고를 검사하고 문제를 수정합니다. 현재 작업에서 읽은 기준을 재사용하고 기존 작성·검증·승인 절차 안에서 적용합니다. 코드·명령·식별자·기계 판독 형식·인용과 고정 문구는 보호하며, 변경·전송·발행은 원래 승인된 범위에서만 수행합니다. 작성 작업을 수행할 때만 이 기준을 추가로 읽습니다.
<!-- /tigerkit:universal-authoring-gate -->

# 영상 제작

기획·제작·시각 검증을 위임할 때는 [위임 기준](../tk-delegation/references/delegation.md)에 따라 `visual` 티어를 우선합니다. 이 설정은 작업을 맡는 에이전트에 적용하며 제작 도구는 기존 선택을 유지합니다.

`yolo`에서는 요청과 대화, 첨부 자료에서 주제나 편집할 원본을 먼저 찾습니다. 주제를 추론할 단서가 없고 사용자가 주제 선정까지 맡기지 않았다면 질문 도구로 주제 하나만 묻습니다. 주제가 분명하면 대상과 용도에 맞춰 길이·비율·장면 구성과 연출을 정합니다. 요청한 내레이션을 합성할 때는 같은 모드와 지정한 조건을 `tk-audio`에 넘깁니다. 추가 합성 동의나 비용 등 새 권한이 필요하면 해당 단계만 보류합니다.

영상 제작 요청을 받으면 [작업별 경로](references/backend-selection.md)를 구분하고 **자료 조사와 기획 전에** [영상 제작 도구와 음원 점검](references/external-production.md)을 먼저 마칩니다. 대본이나 기획안만 요청받으면 제작 도구 점검을 생략합니다.

새 2D·3D 영상은 도구 점검 직후 [영상 기획](references/motion/workflow.md#video-planning-frontier)을 바로 시작합니다. 메인 세션은 [백엔드와 표현 선택](../tk-questioning/references/questions.md#backend-frontier)에 따라 확정한 조건과 맡긴 선택을 넘기고, 사용자가 직접 정할 사항을 확인합니다. 기본 도구인 [ExplainRoo](references/motion/explainroo.md)에서는 내레이션이 있으면 실측 음성에 맞춰 장면을 만들고, 3D는 Three.js로 구현합니다.

기존 녹화 조립이나 편집, 사용자가 지정한 다른 도구는 [작업별 경로](references/backend-selection.md)와 해당 [영상 워크플로](references/video/workflow.md)를 따릅니다.

<a id="production-approval"></a>
## 제작과 검증 계획

요청 범위에서 되돌릴 수 있는 기획·콘티·제작·검증은 방법과 이유를 한 줄로 알리고 진행합니다. 대표 장면과 전달 MP4·HTML을 안내합니다. 제작 계획에는 사용할 도구·음원과 확인할 화면·재생·음성·자막을 적습니다. 요청받은 Page 등록과 필요한 독립 리뷰 범위도 기록합니다. 시각·모션 검증을 위임할 때는 [위임 기준](../tk-delegation/references/delegation.md)을 적용합니다.

사용자가 직접 정하기로 했거나 사용자만 답할 수 있는 결정은 [공통 질문 기준](../tk-questioning/references/questions.md)에 따라 전용 질문 도구로 한 번에 하나씩 확인합니다. 설치·다운로드·비용·외부 전송·발행 등 별도 권한이 필요한 행동은 실제 대상과 행동을 밝히고 누락된 승인만 한 번 받습니다. 이미 같은 범위를 승인받았으면 재사용합니다.

제작자는 첫 명령 전에 선택한 도구와 실제 프로젝트의 스킬 경로, 입력, 출력 형식을 대조합니다.

[내레이션 선택](references/video/workflow.md#narration-choice)에 따라 요청과 기존 결정을 재사용하고 새 음성은 [tk-audio](../tk-audio/SKILL.md)에 맡깁니다. 요청한 배경음악·효과음도 허용된 범위에서 같은 스킬로 생성합니다. 최종 조립 및 음성·자막 동기 검수는 영상 제작자가 수행합니다. 실제 브라우저 재생 검사에서는 [검증 세션 음소거](../tk-verify/references/browser/workflow.md#media-playback-mute)를 적용합니다. 발음과 음질의 청취 검사는 별도로 수행합니다.

원본 MP4는 작업 묶음에 보관합니다. 최종 영상의 피드백 HTML은 [영상 피드백 빌더](references/video/references/assembly.md#feedback-player)의 `make_feedback_player.py`로 생성합니다. 빌더가 MP4를 내장하고 영상 재생과 시각별 피드백, MP4 다운로드를 같은 HTML에서 제공합니다. 개인 라이브러리 등록을 요청받으면 [tk-artifacts](../tk-artifacts/references/library.md)로 공유 HTML을 등록합니다. 최신 Page에서 자막과 재생 종료를 확인하고 내려받은 MP4를 내장 전 공유 사본과 대조합니다. [공유용 MP4 압축 지침](references/video/references/assembly.md#compressed-video-delivery)에 따라 압축 여부와 크기를 안내합니다. 등록이나 확인이 실패하면 로컬 파일과 원인을 함께 전달합니다.
