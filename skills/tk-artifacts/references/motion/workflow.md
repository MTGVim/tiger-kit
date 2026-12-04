# 모션 제작

[Barty-Bart/motion-graphics](https://github.com/Barty-Bart/motion-graphics)를 1급 제작 백엔드로 사용합니다. [외부 제작 도구](../../../tk-doctor/references/external-production.md)에서 설치와 선행 조건을 확인합니다. [위임 기준](../../../tk-doctor/references/engineering/references/delegation.md)에 따라 기획·제작·독립 검증 모두 최상위 티어, 기본 medium으로 위임합니다.

## 형식과 내레이션

부모 컨트롤러가 제작 위임 전에 미확정 사항을 한 질문 라운드로 묻습니다. 선택지 라벨에만 백엔드를 표시합니다.

- explainer-high-energy [motion-graphics] · 12~20초 홍보·티저
- explainer-engaging [motion-graphics] · 10~30초 원테이크 흐름
- explainer-default [motion-graphics] · 45~90초 제품 데모
- motion-broll [motion-graphics] · 영상과 대본이 있을 때

영상·대본이 없으면 motion-broll을 제외합니다. Open Artifact Motion 및 개념 설명 증류 가이드 선택지는 제공하지 않습니다. 부모가 형식, 내레이션(설치된 TTS 엔진·화자와 '사용 안 함'을 한 질문에 제시), 영상 파일(MP4) 필요 여부 및 확보 경로, 장면 순서 초안을 한 라운드에서 확인합니다. PR 공유용이면 MP4를 권장합니다. 영상 확보 경로는 DOM/SVG + 에이전트 render.mjs 렌더(권장 기본 경로), canvas + studio 브라우저 저장 중 실제 지원되는 선택지를 제시합니다. 영상이 필요하지 않으면 경로 질문은 생략합니다. motion-broll의 내레이션이 제공 영상·대본으로 확정된 경우 중복 질문하지 않습니다. 추천안 위임은 사용자 선택으로 기록하고 무음을 임의 기본값으로 정하지 않습니다. 사용자가 이미 결정한 사항은 다시 묻지 않습니다. 질문 직전에 [공통 질문 정본](../../../tk-doctor/references/questioning/references/questions.md)을 다시 읽고 검사합니다. 선택지가 질문 도구 한도를 넘으면 정본의 채팅 대체 형식을 사용합니다.

## 제작과 내레이션 결합

1. 위임 brief에 선택한 외부 스킬의 실제 호출(`Skill <explainer-형식>` 또는 호스트의 동등한 호출 방식)을 명시합니다. 작업자는 스킬을 호출해 실제 지침을 적용하고 근거·원고·장면을 설계합니다. 부모는 결과 수령 시 접근 가능한 하위 호출 기록을 직접 확인해 호출 여부를 보고합니다. 확인 가능한 사실을 미확인으로 보고하지 않으며 기록 접근이 불가능하면 그 한계를 명시합니다. 아래 계약이 외부 explainer의 fetch 기반 음성 처리, 개별 재생 UI, 자동 영상 렌더 지시보다 우선합니다.
2. 내레이션이 있으면 [TTS](../tts/workflow.md) 합성 전에 예상 길이를 계산합니다. Supertonic 3 F1의 이번 한국어 실측 기준은 공백 포함 초당 약 6.8자와 장면 사이 0.8초입니다. 예상 초 = 원고 문자 수 / 6.8 + 0.8 × 장면 간 전환 수. 목표 길이를 넘으면 원고를 먼저 줄입니다. 이 속도는 해당 음성·실험의 초기 추정값이며 다른 음성에 그대로 보장하지 않습니다. 합성 후 실제 길이로 타이밍을 확정합니다. 제공 음성은 재사용하고 내레이션 없음은 무음 원본으로 유지합니다.
3. 장면 타이밍을 측정 음성에 맞추고 단일 UTF-8 HTML을 제작합니다. `<meta charset="utf-8">`을 필수로 넣고 사용 문자를 포함하는 라이선스 허용 폰트 subset을 우선 임베드합니다. 동적 문자열·숫자·기호까지 포함하고 누락 글리프를 확인합니다.
4. 내레이션은 AAC 48kbps 모노를 base64로 임베드합니다. `atob` → `Uint8Array` → `decodeAudioData`로 읽고 외부 음악도 같은 방식으로 처리합니다(음악의 채널은 보존). CSP 환경에서 실패하는 `fetch("data:...")`는 사용하지 않습니다. 음성 준비 실패를 표시하되 시각 재생을 차단하지 않습니다. sound-effects와 음악 덕킹을 적용하고 사용자 재생 제스처로 AudioContext를 활성화합니다.
5. explainer의 `VIDEO`, `seek(t)`, `buildAudio` 계약을 유지하고 [모션 studio 계약](studio.md)에 따라 공용 재생·공유·내보내기를 결합합니다. `scripts/make_studio.py`로 studio 전달본을 생성합니다. 기본 전달은 studio HTML 한 개입니다. MP4 등 영상 파일은 명시적으로 요청된 경우에만 에이전트가 렌더합니다.
6. 병렬 제작 브리프마다 서로 겹치지 않는 결과물 절대 경로와 임시 폴더 절대 경로를 지정하고, 의존성 설치·package.json·node_modules·렌더 중간물도 해당 임시 폴더 안에서만 작성하게 합니다. 저장소 루트와 다른 작업자의 경로는 읽기 전용입니다. [산출물 경로](../artifact-paths.md)의 소유권과 제외 검사를 적용합니다.
7. 실제 HTML 재생·장면·음향·동기화·마지막 프레임·무음 실패 경로와 모바일 화면을 확인하고 독립 검증 결과를 남깁니다. 설치된 Chrome을 우선 사용합니다. Playwright의 `chromium.launch({ channel: 'chrome' })`를 먼저 시도하고 실패 시 이미 설치된 호환 Chromium을 사용합니다. 새 브라우저 다운로드는 필요한 경우 기존 설치 승인 절차를 따릅니다.
8. DOM/SVG/canvas를 모두 허용하며 studio 저장을 위해 canvas로 강제 전환하지 않습니다. DOM/SVG 영상이 필요하면 선택한 explainer의 실제 `render.mjs`와 `seek(t)` 캡처 계약으로 30fps 초안 MP4를 렌더합니다. 설치된 Chrome 우선 정책을 적용하고 원본 HTML의 `?render` 모드를 사용해 제어 UI를 제외합니다. 영상 파일이 요청 또는 질문 라운드에서 승인된 경우에만 [영상 검증](../video/workflow.md#assemble-and-inspect)의 미디어 점검과 렌더를 수행합니다. 별도 MP4 피드백 플레이어를 요청한 경우 원본 HTML과 충돌하지 않는 `<stem>.player.html`을 [조립 가이드](../video/references/assembly.md#feedback-player)에 따라 생성합니다.

## 보류된 개념 설명 실험

기존 개념 설명 주제 하나를 explainer-engaging으로 다시 제작하고 이전 결과와 비교하기 전에는 별도 형식을 추가하지 않습니다. 부족함이 확인되면 Open Artifact 모션 가이드(Apache-2.0)의 증류 및 출처 표기를 별도 검토합니다.
