# ADR 0025 · 외부 모션 백엔드 기본 채택과 재검토 조건

## 상태

새 2D·3D 모션의 기본 경로는 [ADR 0033](0033-motionmaxxing-video-backend.md)에서 변경했고, 현재 기본값은 [ADR 0042](0042-cinetic-studio-video-backend.md)를 따릅니다.

승인됨 · 2026-12-06

설명 모션의 기본 경로는 [ADR 0029](0029-motion-backend-explainroo.md)에서 갱신했습니다.

motion-graphics 경로는 [ADR 0030](0030-retire-motion-graphics-backend.md)에서 철회했습니다.

## 맥락

외부 모션 도구를 설명 영상과 짧은 이야기 제작에 비교 적용했습니다. 기본 제작 경로에 도구를 추가하면 설치와 호환성 검증 범위가 늘어납니다. 비교에서는 기존 경로와 다른 표현이나 기능을 제공하는지, 초안 완성까지 얼마나 수정해야 하는지를 함께 살폈습니다.

## 결정

외부 기본 경로는 설명 모션과 영상 편집에 Barty-Bart motion-graphics, 캐릭터 애니메이션에 Stickman Video Director를 사용합니다. 편집 가능한 타임라인은 제작 목적에 따라 Open Artifacts Motion을 검토합니다. 제작 경로와 피드백 도구의 렌더러 독립성은 ADR 0020을 따릅니다. [제작 백엔드 선택](../../skills/tk-video/references/backend-selection.md#모션영상) · [ADR 0020](0020-keep-studio-renderer-independent.md)

## 재검토 조건

| 후보 | 이번 평가 기록 | 다시 검토할 조건 |
| --- | --- | --- |
| Bang Motion | 단편 시험에서 결과물의 연출이 목표 스타일에 맞지 않았습니다. | 목표 스타일을 명시한 짧은 단편으로 다시 비교합니다. |
| Huashu Art Motion | 오류와 반복 수정에 드는 수고에 비해 뚜렷한 이점이 확인되지 않았습니다. | 같은 과제에서 오류와 수정 횟수가 줄고 시각적 이점이 확인되면 다시 검토합니다. |
| Lanshu | 캐릭터가 진행하는 설명 영상 용도가 Stickman B5와 겹쳤습니다. | 실사형 AI 진행자와 입 모양 동기화가 필요한 작업에서 검토합니다. |
| Anidoodle | 손그림 표현에 긍정적인 평가가 있었고 최종본은 공식 검사를 통과했습니다. 제외 사유는 기록에서 확인되지 않았습니다. | 손그림 연출이 중요한 과제에서 기본 경로와 비교합니다. |
