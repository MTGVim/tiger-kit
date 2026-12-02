# 스택 필수 검토

새 프로젝트를 초기화하거나 기존 기술 기반을 변경할 때 적용합니다. 현재 기술·디자인 시스템·패키지 관리자가 맞으면 유지합니다. 웹 기본 선호는 React, Vite, TypeScript, pnpm, Vitest입니다. Tailwind CSS v4, Testing Library, Playwright, ESLint/Prettier, Git도 검토합니다. 필요한 항목만 설치하며 각 영역에 채택·미채택 근거를 짧게 남깁니다.

| 영역 | 검토 조건과 후보 |
|---|---|
| 라우팅 | URL·여러 화면에는 React Router 우선, TanStack Router 비교 |
| 서버 상태 | API·캐시가 필요하면 TanStack Query |
| 공유 상태 | 실제로 복잡한 공유 상태에 Zustand |
| PWA | 설치·모바일·오프라인이면 vite-plugin-pwa와 서비스워커 갱신·캐시 |
| 로컬 저장 | 저장·오프라인에는 IndexedDB와 Dexie |
| 폼과 검증 | React Hook Form과 Zod |
| 데이터 화면 | TanStack Table/Virtual, Recharts |
| 다국어와 날짜 | i18next, date-fns |
| 개발 검증 | MSW, Storybook, axe-core, Vitest, Testing Library, Playwright |
| 2D | DOM/CSS 먼저, Phaser와 PixiJS는 실제 엔진 요구에 비교 |
| 3D | Three.js, React Three Fiber, Drei |
| 모션 | Motion 무료 영역, Anime.js, React Spring |
| 물리 | 중력을 받는 강체, 복합 충돌, 조인트나 센서 등 실제 시뮬레이션 요구와 기존 물리 구현을 확인하고, [물리 선택](catalog/motion-and-3d.md#physics-selection)에서 렌더링과 별도로 검토 |
| 서버·저장·배포 | 요구와 기존 서비스에 맞춰 평가, 서버가 불필요하면 로컬 구성 |
| 접근 | localhost부터 확인, 비공개 공유에 Tailscale Serve 검토, Funnel은 공개 승인 때만 |

UI는 기존 컴포넌트 → 목적에 맞는 Cult UI 후보 → shadcn 공식 레지스트리 → 직접 구현 순으로 검토합니다. Cult UI는 필요한 컴포넌트와 토큰만 선택합니다. 장식 효과가 사용자 목적에 맞지 않으면 기본 컴포넌트를 사용합니다. 기존 UI의 선례로 해결되지 않는 구조를 논의하면 [UI 패턴 기준](../../tk-doctor/references/engineering/references/ui-pattern.md)을 읽습니다.
