---
name: tk-video
description: "2D·3D 설명 영상과 소개 영상, 캐릭터 애니메이션을 만들거나, 화면 녹화와 제공 영상을 데모로 조립하고 검증합니다. 새 영상은 Cinetic Studio로 만들고 요청하면 ExplainRoo를 씁니다."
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
/tk-video 일부가 긁힌 QR코드를 읽는 원리를 2D 영상으로 보여 줘
/tk-video 지구와 달의 움직임을 3D로 설명해 줘
/tk-video 화면 녹화 두 편을 하나의 데모로 묶어 줘
```

## 공통 저작 품질 관문

사람이 읽는 글을 쓰거나 고칠 때만 설치된 [저작 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 먼저 읽고 적용합니다. 같은 작업에서 읽은 기준은 재사용하고 인계 전에 검사해 고칩니다. 코드·명령·식별자·기계 판독 형식·인용·고정 문구를 보존합니다. 기존 작성·검증·승인 절차에서 승인된 변경·전송·발행만 합니다.

# 영상 제작

기획·제작·시각 검증을 위임할 때는 [위임 기준](../tk-delegation/references/delegation.md)에 따라 `visual` 티어를 우선합니다. 이 설정은 작업을 맡는 에이전트에 적용하며 제작 도구는 기존 선택을 유지합니다.

영상 제작 요청을 받으면 [작업별 경로](references/backend-selection.md)를 구분하고 **자료 조사와 기획 전에** [영상 제작 도구와 음원 점검](references/external-production.md)을 먼저 마칩니다. 대본이나 기획안만 요청받으면 제작 도구 점검을 생략합니다.

새 2D·3D 영상은 도구 점검 직후 [영상 기획](references/motion/workflow.md#video-planning-frontier)을 바로 시작합니다. 메인 세션은 [백엔드와 표현 선택](../tk-questioning/references/backend-decisions.md)에 따라 확정한 조건과 맡긴 선택을 넘기고, 사용자가 직접 정할 사항을 확인합니다. 기본 도구인 [Cinetic Studio](references/motion/cinetic.md)에서는 내레이션이 있으면 실측 음성에 맞춰 장면을 만들고, 3D는 필요한 장면만 그 영상의 프로젝트 안에서 구현합니다. 기존 ExplainRoo 프로젝트는 [원래 도구](references/motion/explainroo.md)로 수정하고, 기본 도구를 바꾸려면 [ExplainRoo로 되돌리기](references/backend-selection.md#rollback)를 따릅니다.

기존 녹화 조립이나 편집, 사용자가 지정한 다른 도구는 [작업별 경로](references/backend-selection.md)와 해당 [영상 워크플로](references/video/workflow.md)를 따릅니다.

<a id="production-approval"></a>
## 제작과 검증 계획

요청 범위에서 되돌릴 수 있는 기획·콘티·제작·검증은 방법과 이유를 한 줄로 알리고 진행합니다. 대표 장면과 전달 MP4·썸네일·HTML을 안내합니다. 모든 MP4 전달본에는 [썸네일](references/video/references/assembly.md#영상-미리보기-이미지)을 만들어 0번 프레임에 넣습니다. 제작 계획에는 사용할 도구·음원과 확인할 화면·재생·음성·자막을 적습니다. 요청받은 Page 등록과 필요한 독립 리뷰 범위도 기록합니다. 시각·모션 검증을 위임할 때는 [위임 기준](../tk-delegation/references/delegation.md)을 적용합니다.

사용자가 직접 정하기로 했거나 사용자만 답할 수 있는 결정은 [공통 질문 기준](../tk-questioning/references/questions.md)에 따라 전용 질문 도구로 한 번에 하나씩 확인합니다. 설치·다운로드·비용·외부 전송·발행 등 별도 권한이 필요한 행동은 실제 대상과 행동을 밝히고 누락된 승인만 한 번 받습니다. 이미 같은 범위를 승인받았으면 재사용합니다.

제작자는 첫 명령 전에 선택한 도구와 실제 프로젝트의 스킬 경로, 입력, 출력 형식을 대조합니다.

[자막 선택 기준](references/media-preferences.md#caption-choice)에 따라 직접 만든 영상에서 내레이션·대사·가사를 화면 글로 제때 모두 읽을 수 있으면 별도 자막을 생략합니다. 이때 합성 음성을 썼다면 최종 조립에서 ‘AI 합성 음성’ 고지만 한 번 넣습니다. 사용자가 지정한 자막 방식과 접근성 요청을 우선합니다.

[내레이션 선택](references/video/workflow.md#narration-choice)에 따라 요청과 기존 결정을 재사용하고 새 음성은 [tk-audio](../tk-audio/SKILL.md)에 맡깁니다. 한 영상에 여러 목소리를 쓸 때는 [화자 배정](../tk-audio/references/tts/workflow.md#cast)을 적용합니다. 목소리를 직접 골랐으면 끝까지 만들고, 마지막 응답에 [고른 목소리와 바꿀 수 있다는 안내](../tk-audio/references/tts/workflow.md#voice-notice)를 넣습니다. 요청한 배경음악·효과음도 허용된 범위에서 같은 스킬로 생성합니다. 최종 조립 및 음성·자막 동기 검수는 영상 제작자가 수행합니다. 실제 브라우저 재생 검사에서는 [검증 세션 음소거](../tk-verify/references/browser/references/media-playback-mute.md)를 적용합니다. 발음과 음질의 청취 검사는 별도로 수행합니다.

원본 MP4는 작업 묶음에 보관합니다. 최종 영상의 피드백 HTML은 [영상 피드백 빌더](references/video/references/assembly.md#feedback-player)의 `make_feedback_player.py`로 생성합니다. 빌더가 MP4를 내장하고 영상 재생과 시각별 피드백, MP4 다운로드를 같은 HTML에서 제공합니다. 개인 라이브러리 등록을 요청받으면 [준비](../tk-artifacts/references/library.md#open-artifacts-준비와-복구), [등록](../tk-artifacts/references/library.md#등록-및-전달), [최종 검증](../tk-artifacts/references/library.md#최종-검증)으로 공유 HTML을 등록합니다. 최신 Page에서 자막과 재생 종료를 확인하고 내려받은 MP4를 내장 전 공유 사본과 대조합니다. [공유용 MP4 압축 지침](references/video/references/assembly.md#compressed-video-delivery)에 따라 압축 여부와 크기를 안내합니다. 등록이나 확인이 실패하면 로컬 파일과 원인을 함께 전달합니다.

사용자에게 보내는 마지막 응답은 [종결 카드](../tk-writing/references/delivery.md#closure-card)로 시작합니다. 제목은 새로 만들었으면 `🎬 영상을 만들었습니다`, 피드백을 반영했으면 `🎬 영상을 고쳤습니다`, 요청받은 등록이 실패했으면 `⚠️ 영상을 만들었지만 등록하지 못했습니다`, 등록한 뒤 확인이 실패했으면 `⚠️ 영상을 등록했지만 재생을 확인하지 못했습니다`입니다. 결과물에는 피드백 HTML과 MP4를 쓰고 진행 줄은 생략합니다.
