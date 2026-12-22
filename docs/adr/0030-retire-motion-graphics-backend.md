# ADR 0030 · Barty-Bart 모션 백엔드 철회

## 상태

새 2D·3D 모션의 기본 경로는 [ADR 0033](0033-motionmaxxing-video-backend.md)에서 변경했고, 현재 기본값은 [ADR 0042](0042-cinetic-studio-video-backend.md)를 따릅니다.

승인됨 · 2026-12-10

## 맥락

[ADR 0025](0025-motion-backend-selection.md)는 설명 모션과 영상 편집에 Barty-Bart/motion-graphics를 채택했습니다. [ADR 0029](0029-motion-backend-explainroo.md)는 설명 모션의 첫 후보를 Explainroo로 바꾸고, 호환이 필요한 HTML·Canvas 설명과 기존 영상 편집에는 motion-graphics를 유지했습니다.

## 결정

2026-12-10 사용자 결정에 따라 Barty-Bart/motion-graphics를 기본 제작 및 설치 후보에서 뺍니다. 대상은 `explainer-default`, `explainer-engaging`, `explainer-high-energy`, `motion-broll`, `object-separation`, `sound-effects`입니다.

- 설명 모션은 [Explainroo](0029-motion-backend-explainroo.md)를 사용합니다.
- 캐릭터 모션은 Stickman Video Director Code Engine, 타임라인 편집은 Open Artifacts Motion을 사용합니다. [제작 백엔드 선택](../../skills/tk-video/references/backend-selection.md#모션영상)
- 당시 효과음은 `tk-sfx`가 맡았습니다. 통합 후에는 [tk-audio](../../skills/tk-audio/SKILL.md#오디오-제작)가 담당합니다.
- 기존 영상의 B-roll 합성과 피사체 분리는 대체 경로 없이 지원 범위에서 뺍니다.

## 근거

한국어 에어컨 설명 영상 한 편을 만든 ADR 0029의 과제 A에서 BB-video는 13분 04초가 걸렸고 실패가 1회 있었습니다. Explainroo는 7분 55초가 걸렸고 실패는 0회였습니다. 이 수치는 해당 과제의 제작 시간과 실패 기록입니다. [ADR 0029 비교 기록](0029-motion-backend-explainroo.md#비교-기록)
