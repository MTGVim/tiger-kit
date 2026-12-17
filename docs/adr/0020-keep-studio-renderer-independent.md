# ADR 0020 · 제작 경로와 피드백 studio의 렌더러 독립성

## 상태

승인됨 · 2026-12-04

## 맥락

TigerKit은 Archify Explainer의 설명 구성, 테마, 피드백 방식을 참고했습니다. 동글탁 설명 실험에서 Archify의 단계 강조와 분기 탐색은 설명을 따라가는 데 유용했습니다. 모션·영상의 피드백 화면까지 같은 렌더러로 통합하려면 기존 재생, 재생 시각과 화면 영역을 지정하는 피드백, MP4 다운로드를 다시 연결해야 합니다. [모션 피드백 플레이어 계약](../../skills/tk-video/references/motion/studio.md)

## 결정

TigerKit의 기본 제작 경로와 공통 피드백 studio는 특정 렌더러에 의존하지 않도록 유지합니다. Archify에서 참고한 설명 구성, 테마, 피드백 방식은 TigerKit의 기존 경로에서 활용합니다. 결과물은 각 제작 경로에서 렌더링하고, 피드백 기능은 결과물 형식에 맞춰 연결합니다. [HTML 출력](../../skills/tk-explain/references/html/references/html-output.md) · [피드백 studio](../../skills/tk-explain/references/html/references/feedback-studio.md#deliver-procedure) · [기존 Archify 산출물](../../skills/tk-explain/references/html/references/feedback-studio.md#selected-archify-branch)

## 후속 결정 (2026-12-09)

직접 작성한 HTML과 선택적으로 사용하는 문서 빌더에 같은 전달·피드백 계약을 적용합니다. 공통 디자인은 탐색, 표면, 조작 요소와 전달 셸을 맡고, 본문 구성과 시각 표현은 산출물의 목적에 맞게 정합니다. [Design System Playground](../../skills/tk-explain/references/design-system-playground.html)는 내부 템플릿 도감 대신 실제 배포 자산과 전달 동작을 검수하는 페이지입니다.

일반 제작 기법은 요청에 맞게 적용하고, 외부 백엔드는 지원하는 기능을 직접 수행합니다. TigerKit은 승인과 폴백, 화면·조작·출력 파일을 확인하는 절차를 소유합니다. 이 경계는 중복 제작 지침을 줄이면서 두 HTML 경로의 결과와 기존 피드백 동작을 검증할 수 있게 합니다.

## 재검토 조건

단계 강조와 분기 탐색이 필요한 설명을 반복 제작할 수요가 생기면, 그 설명 유형에 Archify Explainer를 적용할지 다시 검토합니다.
