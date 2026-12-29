# ADR 0033 · 2D와 3D 모션에 Motionmaxxing 채택

## 상태

2026년 12월 14일 Claude Code에서 제작 시간이 길어 사용자 결정으로 새 모션의 기본 도구를 [ExplainRoo](https://github.com/MTGVim/tiger-kit/blob/3859fc7f344eeae0f09912db52146c77391c9b78/skills/tk-video/references/motion/explainroo.md)로 변경했습니다. 기존 프로젝트 수정과 명시적 도구 선택은 [영상 제작 경로](../../skills/tk-video/references/backend-selection.md)를 따릅니다. 2026년 12월 23일 새 모션의 기본 도구는 [ADR 0042](0042-cinetic-studio-video-backend.md)에서 Cinetic Studio로 변경했습니다.

## 당시 결정

2026년 12월 12일 사용자 선택에 따라 새 모션은 [tk-video](../../skills/tk-video/SKILL.md)에서 Motionmaxxing을 기본으로 사용합니다. [ADR 0025](0025-motion-backend-selection.md), [ADR 0029](0029-motion-backend-explainroo.md), [ADR 0030](0030-retire-motion-graphics-backend.md)의 백엔드별 기본 배정을 대체합니다. 실제 녹화 조립과 명시적으로 요청한 도구, 편집 가능한 타임라인은 [해당 제작 경로](../../skills/tk-video/references/backend-selection.md)를 유지합니다.

## 관찰과 판단

한국어 40초 영상 두 편에서 같은 스킬로 2D와 번들 Three.js 기반 3D를 렌더했습니다. 2D는 영화표의 같은 숫자를 손상부터 복원까지 따라갔습니다. 3D는 한 조각의 이동에서 충돌 후 파편이 퍼지는 장면으로 이어졌습니다. 도입과 장면 연결, 외부 WAV 입력과 하나의 제작 경로를 채택 이유로 삼았습니다. 월드컵에서 2D는 일곱 편이 공동 1위였고 3D는 Claude Animation Skills가 우승했습니다. 사용자 선택과 대회 결과를 구분합니다.

두 편 모두 전체 렌더가 중단돼 한 번씩 재시도했습니다. 최종 렌더만 각각 약 576초와 507초였습니다. 긴 작업 시간만으로 검수에 쓴 시간을 추정할 수 없습니다. 토큰은 캐시를 뺀 입력과 출력을 합쳐 각각 216,095개와 238,791개였습니다. 다음 검토에서는 같은 조건에서 장면 연결, 시청자 이해도, 렌더 안정성, 재시도 비용과 라이선스 변화를 확인합니다.

## 적용 범위

[공식 소스 8c8ec0f2](https://github.com/Tejashmakwana/motionmaxxing/tree/8c8ec0f2a6f6c9a0da15cd24f7b1298ab298368c)의 스킬, 연출 지침, 런타임, 믹서와 렌더·검수 명령을 대조했습니다.

- 유지(`keep`)합니다. 도입의 질문, 장면별 역할과 전환 계획, 핵심 장면을 먼저 검증하는 절차를 사용합니다.
- 조정(`adapt`)합니다. TigerKit의 문장별 음성을 공식 믹서에 배치하고 기존 자막·고지·피드백·등록 절차로 마무리합니다. [ADR 0032](0032-separate-installation-from-agent-setup.md)에 따라 동기화는 TigerKit 패키지를 관리하고 외부 스킬은 제작 시 격리된 작업공간에 준비합니다.
- 제외(`omit`)합니다. 기존 도구별 추천 목록, 전역 설치, 자동 키 탐색과 유료 미디어 생성을 기본 경로에서 뺍니다. 외부 코드와 제3자 자산을 TigerKit에 번들하지 않습니다. [NOTICE](https://github.com/Tejashmakwana/motionmaxxing/blob/8c8ec0f2a6f6c9a0da15cd24f7b1298ab298368c)의 GSAP와 글꼴 조건을 별도로 적용합니다.
