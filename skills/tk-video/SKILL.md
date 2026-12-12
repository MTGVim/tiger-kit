---
name: tk-video
description: "[user/auto] 설명·소개 영상, 애니메이션, 데모 또는 캡처 조립을 기획·제작·검증합니다. 설명 영상의 기본 백엔드는 Explainroo입니다."
disable-model-invocation: false
argument-hint: "<영상 제작 요청>"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: adapted
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-video <영상 제작 요청>
```

```text
/tk-video 블록체인의 작동 원리를 영상으로 만들어 줘
/tk-video 화면 녹화 두 편을 하나의 데모로 묶어 줘
```

<!-- tigerkit:universal-authoring-gate -->
## 공통 저작 품질 관문

이 스킬에서 질문·메시지·설명·보고서·Markdown·HTML·대본·자막·문서·스킬 본문 등 사람이 읽는 텍스트를 **새로 작성하거나 의미·표현을 수정하기 전에**, 설치된 글쓰기 공통 참조의 [모든 저작의 공통 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 이번 작업에서 읽고 적용합니다. 최종 산출물을 인계하기 전에 같은 기준으로 원고를 검사하고 문제를 수정합니다. 현재 작업에서 읽은 기준을 재사용하고 기존 작성·검증·승인 절차 안에서 적용합니다. 코드·명령·식별자·기계 판독 형식·인용과 고정 문구는 보호하며, 변경·전송·발행은 원래 승인된 범위에서만 수행합니다. 작성 작업을 수행할 때만 이 기준을 추가로 읽습니다.
<!-- /tigerkit:universal-authoring-gate -->

# 영상 제작

영상 제작 의도가 확인되면 [영상 워크플로](references/video/workflow.md)를 적용합니다. 설명·소개 영상은 [영상 기획 합의](references/motion/workflow.md#video-planning-frontier)와 [Explainroo](references/motion/explainroo.md)에서 시작합니다. 이미 정한 매체·길이·비율·내레이션 방식은 재사용합니다. 캐릭터 모션과 사용자가 지정한 백엔드는 해당 모션 절차를 적용합니다.

<a id="production-approval"></a>
## 제작과 검증 계획 승인

본 제작 또는 위임 전에 기획, 대표 장면, 전달 MP4·HTML, Page 등록 범위, 확인할 화면·재생·음성·자막과 독립 리뷰 여부를 제시합니다. 새 모션의 제작안에는 선택한 제작 스킬과 실행 도구, 형식, 내레이션 방식과 사용할 음원을 명시합니다. [공통 질문 기준](../tk-questioning/references/questions.md)에 따라 범위가 확정된 승인을 받습니다. 같은 범위의 기존 승인은 재사용합니다. 시각·모션 검증을 위임할 때는 [위임 기준](../tk-delegation/references/delegation.md)을 적용합니다.

새 모션을 직접 만들거나 위임받은 제작자는 첫 제작 명령을 실행하기 전에 승인된 스킬의 절차와 도구·형식에 맞는지 대조합니다. 명령이 다르면 승인된 방식에 맞게 고칩니다. 제작 방식을 바꿔야 한다면 달라지는 범위만 다시 확인받습니다.

내레이션 선택을 확인하고 새 음성은 [tk-tts](../tk-tts/SKILL.md)에 맡깁니다. 승인된 배경음악·효과음은 각각 tk-music과 tk-sfx를 사용합니다. 최종 조립 및 음성·자막 동기 검수는 영상 제작자가 수행합니다. 실제 브라우저 재생 검사에서는 [검증 세션 음소거](../tk-verify/references/browser/workflow.md#media-playback-mute)를 적용합니다. 발음과 음질의 청취 검사는 별도로 수행합니다.

[tk-artifacts](../tk-artifacts/references/library.md)로 검증한 MP4와 전달용 HTML을 등록합니다. 최신 Page 리비전에서 자막과 재생 종료를 확인하고 다운로드 MP4를 원본과 대조한 뒤 열람 경로를 전달합니다. 등록이나 확인이 실패하면 두 로컬 파일과 원인을 보존합니다.
