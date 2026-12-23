<a id="media-choices-and-saved-defaults"></a>
# 미디어 선택과 저장된 기본값

직접적인 영상 요청과 상위 작업의 인계를 포함하여, 영상·내레이션을 처음 선택하기 전에 읽습니다.
선택적인 `evidenceMedia` 필드는 각각 독립적으로 다음 우선순위에 따라 높은 쪽부터 결정합니다. 현재 명시적 요청
또는 현재 실행에서 답변한 선택 > [현재 worktree 상태](../../tk-ask-repo/references/repository/references/worktree-state.md)의 `repository.json` > 사용자
`${XDG_CONFIG_HOME:-~/.config}/tigerkit/settings.json` > 팀 `tigerkit.config.json` > 기본값입니다.
상위 계층에 없는 필드는 하위 값을 유지합니다. 기존 파일을 생성하지 않고 검사합니다.
각 값이 요청, 저장된 필드, 대체값 중 어디에서 왔는지 보존합니다. 대체값은 사용자가 답변한 선택이 아닙니다. PR 전후 비교에 넣는 짧은 WebP의 형식과 생략 조건은 [PR용 움직이는 비교](../../tk-verify/references/browser/references/pr-motion.md)를 따릅니다.
모든 TTS 엔진과 외부 합성 도구에서 생성한 음성이 들어간 산출물에는 합성 음성 사용 사실을 고지합니다. 제작 도구에 관계없이 [음성 모듈의 합성 고지](../../tk-audio/references/tts/workflow.md#synthetic-speech-disclosure)와 해당 제작 경로의 기존 표기 계약을 따릅니다.

| 필드 | 타입 / 값 | 대체값 |
| --- | --- | --- |
| `enabled` | boolean | `false` |
| `ttsEngine`, `voice` | [음성 선호](../../tk-audio/references/tts/references/voice-preferences.md) | 음성 선호의 기본값 |
| `explainerRenderer` | `cards`, `cinetic`, `explainroo` | `cinetic` |

다음 표현은 저장하지 않고 영상마다 정합니다. 현재 요청과 앞서 결정한 선택을 먼저 적용하고, 남은 값은 아래 기준으로 정합니다.

| 표현 | 값 | 기준 |
| --- | --- | --- |
| `format` | `auto`, `gif`, `mp4` | `auto` |
| `narration` | boolean | [내레이션 선택](video/workflow.md#narration-choice) |
| `captions` | `none`, `band`, `overlay`, `overlay-rounded` | 관찰 캡처는 `band`입니다. [별도 자막이 필요할 때](#caption-choice) 카드는 `band`, 설명 모션은 `overlay-rounded`입니다. |
| `emphasis` | `in-slide`, `zoom`, `none` | 작성한 슬라이드에는 `in-slide`를, 선택한 캡처 강조 영역에는 `zoom`을 사용합니다. |
| `callouts` | boolean | `false` |
| `slideTheme` | `light`, `dark` | `light` |

예전 설정에 저장된 위 여섯 표현과 `manimTheme`, `explainerRenderer`의 `motionmaxxing`과 `manim`에는 [폐기한 설정값](../../tk-ask-repo/references/repository-context.md#retired-settings) 규칙을 적용합니다. 사용하기 전에 객체와 저장 필드의 타입·enum을 검증합니다. 미디어 객체 형식이 잘못되면 이번 실행에서는 저장된 미디어
설정을 사용할 수 없습니다. 이를 알리고 파일을 보존하며, 하위 계층의 참여 설정 대신
안전한 대체값과 현재 실행의 명시적 답변을 사용합니다. 관련 없는 설정의
우선순위를 바꾸지 않습니다. 엔진·화자 유효성과 기본값은 [음성 선호](../../tk-audio/references/tts/references/voice-preferences.md)를 따릅니다. 직접적인 영상 요청은 `enabled`가 false여도 이번 실행에서 미디어를 선택한 것으로 봅니다.
어떤 선호 설정도 설치, 캡처 변경이나 발행 권한을 부여하지 않습니다.

<a id="one-choice-round-before-production"></a>
## 제작에 반영할 선택

현재 요청과 앞서 결정한 선택, 저장 필드의 유효한 값을 재사용합니다. 정해지지 않은 자막·강조·콜아웃·슬라이드 테마는 대체값과 이유를 한 줄로 안내하고 적용합니다. 테마는 작성한 슬라이드에만 적용합니다.

[내레이션 선택](video/workflow.md#narration-choice)을 적용합니다. 새 음성은 [tk-audio](../../tk-audio/SKILL.md)에 사용자가 정한 엔진·화자, 저장 선호와 출처, 합성 승인 범위를 넘깁니다. tk-audio는 지원 범위를 확인해 맡긴 값을 정합니다. 선택한 경로가 막히면 원인을 알리고, 사용자가 지정한 엔진이나 화자를 바꿔야 할 때는 필요한 결정만 확인합니다.

미디어 포함 여부를 사용자만 결정할 수 있다면 먼저 그 결정을 묻습니다. 요청한 GIF에 내레이션이 꼭 필요한 경우에는 소리가 있는 MP4와 자막을 쓰는 GIF의 차이를 알려 전달 형식을 확인합니다. 실제 질문은 [공통 질문 기준](../../tk-questioning/references/questions.md)에 따라 전용 질문 도구로 하나씩 진행합니다.

기본값 저장은 사용자가 요청한 경우에 처리합니다. 사용자가 정확한 저장 위치와 필드·값을 지정해 저장을 요청했으면 그 범위를 사용합니다. 누락된 저장 결정이나 권한이 있으면 먼저 정확한 범위를 정한 뒤 한 번만 확인합니다. 현재 실행에만 적용한 선택과 저장 요청은 구분합니다. 사용자 결정, 적용한 값의 출처와 저장 범위는 하위 실행 담당자에게 전달합니다.

<a id="caption-choice"></a>
## 화면 글과 별도 자막

현재 요청과 접근성 자막 요구, 이미 정한 방식을 먼저 적용합니다. 별도 선택이 없고 직접 만든 영상에 내레이션·대사·가사가 있으면 다음 기준으로 정합니다.

- 자동 자막을 끈 상태에서 원고의 각 구절을 해당 시점의 장면 문구나 말풍선과 대조합니다. 소리 없이 정상 속도로 재생해도 모든 구절의 뜻을 제때 읽을 수 있으면 [별도 자막 없이 조립](video/references/assembly.md#narrated-output-bundle)합니다. 합성 음성을 썼다면 조립기가 넣은 고지가 장면 글을 가리지 않는지 최종 영상에서 확인합니다.
- 제목이나 요약만 보이거나, 빠진 내용이 있거나, 가독성과 시점을 확인하기 어려우면 첫 발화부터 자막을 표시합니다.

직접 만든 설명 MP4에 별도 자막을 넣을 때는 기본으로 hard 자막본과 SRT를 제공합니다. 내레이션이 있으면 자막 없는 MP4도 만듭니다.

<a id="approved-save-only"></a>
## 승인된 경우에만 저장

사용자가 저장 위치와 정확한 필드·값을 승인했을 때만 저장합니다. 현재
JSON·버전과 경로 소유권을 다시 검증합니다. 승인한 `evidenceMedia` 키만 같은 디렉터리에서
원자적으로 병합하거나 제거하고, `html`과 `verificationDataPolicy`를 포함한 관련 없는 키를 보존합니다.
계속하기 전에 다시 읽고 승인한 모든 값을 검증합니다. 동시에 변경된 내용이 있으면 새로
병합해야 합니다. 형식이 잘못되었거나 지원되지 않는 설정은 대체하지 말고 보존하여 보고합니다. 거절했거나
저장 동의가 없으면 현재 실행의 선택으로만 사용합니다. 이 제한된 쓰기만 설정의 유일한 예외이며,
팀에서 추적하는 설정에는 별도의 명시적 변경·검토 권한이 필요합니다.

<a id="translate-resolved-presentation-into-the-manifest"></a>
## 결정된 표현 설정을 manifest에 반영

`captions`를 `caption_style`에 대응시킵니다. `none`은 자막 출력·범위만 명시적으로 비활성화하며,
선택한 내레이션이나 오디오 누락·무음 점검은 절대로 비활성화하지 않습니다. 자막을 꺼도 렌더링된
프레임에 출처 태그를 계속 표시합니다. `callouts: false`는 콜아웃 행 없음으로 대응시킵니다. true이면 기하 구조를 지어내는 대신
작성하고 시간을 지정한 콜아웃을 선택합니다. `slideTheme`는 카드 작성자에게 전달합니다. 새 설명 모션의 테마는 영상 기획에서 확인합니다.
작성한 슬라이드에서는 현재 내레이션 중인 요소만 바꾸어 `in-slide`를 구현하고,
조립기의 zoom은 끕니다. 캡처만 입력된 경우 `in-slide`는 조립기 확대를 하지 않는다는 뜻입니다.
실제로 캡처된 단서를 유지하고 슬라이드 형태의 UI 상태를 지어내지 않습니다. 캡처한 UI에서 `zoom`은 기존 좌표·출처 점검을 거친,
의도적으로 선택한 강조 영역에만 적용하며 모든 프레임에 자동 동작을 적용하지 않습니다. 작성한 슬라이드에 대한 명시적인
zoom 요청은 선택된 예외로서 준수하고 검사해야 합니다.
`none`은 강조 없음이라는 뜻입니다. 어떤 표현 방식을 사용하든 눈에 보이는 비교와 출처의 사실을 보존합니다.

`explainerRenderer`는 새 설명 영상의 제작자에게 전달합니다. 현재 요청과 기존 프로젝트의 [제작 경로](backend-selection.md)가 우선합니다. 저장된 `explainroo`는 사용자가 정한 값이므로 새 영상에도 [ExplainRoo](motion/explainroo.md)를 씁니다. 기본값을 되돌리는 범위별 방법은 [ExplainRoo로 되돌리기](backend-selection.md#rollback)에 있습니다. 사용자가 새 값의 저장을 요청하면 위 저장 절차를 적용합니다. 저장 승인과 atomic merge/readback은 다른 미디어 필드와 동일합니다.
