# ADR 0020 · 제작 경로와 피드백 studio의 렌더러 독립성

## 상태

승인됨 · 2026-12-04

## 맥락

TigerKit은 Archify Explainer의 설명 구성, 테마, 피드백 방식을 참고했습니다. 동글탁 설명 실험에서 Archify의 단계 강조와 분기 탐색은 설명을 따라가는 데 유용했습니다. 모션·영상의 피드백 화면까지 같은 렌더러로 통합하려면 기존 재생, 재생 시각과 화면 영역을 지정하는 피드백, MP4 다운로드를 다시 연결해야 합니다. [모션 피드백 플레이어 계약](../../skills/tk-artifacts/references/motion/studio.md)

## 결정

TigerKit의 기본 제작 경로와 공통 피드백 studio는 특정 렌더러에 의존하지 않도록 유지합니다. Archify에서 참고한 설명 구성, 테마, 피드백 방식은 TigerKit의 기존 경로에서 활용합니다. 결과물은 각 제작 경로에서 렌더링하고, 피드백 기능은 결과물 형식에 맞춰 연결합니다. [렌더러 계약](../../skills/tk-doctor/references/writing/references/renderer-contract.md) · [피드백 studio](../../skills/tk-doctor/references/writing/references/feedback-studio.md)

## 재검토 조건

단계 강조와 분기 탐색이 필요한 설명을 반복 제작할 수요가 생기면, 그 설명 유형에 Archify Explainer를 적용할지 다시 검토합니다.

🤖 본 ADR은 AI가 작성했습니다.
