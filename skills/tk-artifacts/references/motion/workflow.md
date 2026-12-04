# 모션 제작

[Barty-Bart/motion-graphics](https://github.com/Barty-Bart/motion-graphics)를 1급 제작 백엔드로 사용합니다. [외부 제작 도구](../../../tk-doctor/references/external-production.md)에서 설치와 선행 조건을 확인합니다. [위임 기준](../../../tk-doctor/references/engineering/references/delegation.md)에 따라 기획·제작·독립 검증 모두 최상위 티어, 기본 medium으로 위임합니다.

## 형식과 내레이션

미확정 형식만 질문합니다. 선택지 라벨에만 백엔드를 표시합니다.

- explainer-high-energy [motion-graphics] · 12~20초 홍보·티저
- explainer-engaging [motion-graphics] · 10~30초 원테이크 흐름
- explainer-default [motion-graphics] · 45~90초 제품 데모
- motion-broll [motion-graphics] · 영상과 대본이 있을 때

영상·대본이 없으면 motion-broll을 제외합니다. Open Artifact Motion 및 개념 설명 증류 가이드 선택지는 제공하지 않습니다. 내레이션 유무가 미정이면 묻고, motion-broll이면 생략합니다. 사용자가 이미 결정한 사항은 다시 묻지 않습니다. 질문 직전에 [공통 질문 정본](../../../tk-doctor/references/questioning/references/questions.md)을 다시 읽고 검사합니다. 선택지가 질문 도구 한도를 넘으면 정본의 채팅 대체 형식을 사용합니다.

## 제작과 내레이션 결합

1. 선택한 외부 스킬의 실제 지침을 읽고 근거·원고·장면을 설계합니다.
2. 내레이션이 있으면 [TTS](../tts/workflow.md)로 합성하고 음성 길이를 측정합니다. 제공 음성은 재사용하고 내레이션 없음은 무음 원본으로 유지합니다.
3. 장면 타이밍을 측정 음성에 맞추고 렌더합니다.
4. sound-effects로 필요한 음향을 구성하고 음악 덕킹을 적용합니다. buildAudio에 외부 음성을 넣을 수 없으면 무음 렌더 뒤 ffmpeg로 음성·음악을 합칩니다. 외부 WAV 지원은 미검증이며 첫 실제 제작에서 동작 경로를 확인해 이 문장을 확정합니다.
5. [영상 검증](../video/workflow.md#assemble-and-inspect)의 미디어 점검을 적용합니다. 실제 재생·장면·자막·음향·동기화 및 최종 프레임을 확인하고 독립 검증 결과를 남깁니다. [산출물 경로](../artifact-paths.md)에 따라 HTML 원본·MP4·점검 이미지를 전달합니다. MP4 옆에 원본 HTML과 충돌하지 않는 `<stem>.player.html` 이름으로 [피드백 플레이어](../video/references/assembly.md#feedback-player)를 만들고 영상 다음 줄에 HTML 절대 경로를 반환합니다. 자막이 없으면 --captions를 생략합니다.

## 보류된 개념 설명 실험

기존 개념 설명 주제 하나를 explainer-engaging으로 다시 제작하고 이전 결과와 비교하기 전에는 별도 형식을 추가하지 않습니다. 부족함이 확인되면 Open Artifact 모션 가이드(Apache-2.0)의 증류 및 출처 표기를 별도 검토합니다.
