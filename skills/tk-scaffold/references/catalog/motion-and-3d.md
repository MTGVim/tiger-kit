# 모션과 3D

모션·3D 요구가 있거나 2D·3D 물리 엔진을 검토할 때 해당 항목을 읽습니다.

2026-12-03 KST에 조회했습니다. 수치는 GitHub star/fork, 활동은 기본 브랜치 HEAD 시각(UTC)과 제목입니다. 공식 README·라이선스·해당 npm 배포 메타데이터를 확인했습니다. 개별 항목에서 확인한 조건 외에 실제 호스트 로드와 실행, 기능별 비용·권한·인증은 미검증입니다. 설치 대상은 [선택 기준](../selection-policy.md)에 따라 다시 고정합니다.

## MengTo Skills

README는 Codex에서 필요한 agent-skills 아래 SKILL.md를 쓰는 경로를 안내합니다. Aura 같은 외부 서비스 없이 실행 가능한 개별 스킬만 선택합니다.

- **대체재와 선택 조건** 기존 디자인 참조와 설치된 호스트 도구. 현재 도구로 모션·렌더링을 확인할 수 있거나 구체적인 스킬의 Aura 비의존성을 입증하지 못하면 기존 경로를 유지합니다.
- [공식 문서](https://github.com/MengTo/Skills/blob/d84065d6b19f4a2cf69b550e342d651a82411840/README.md) · [기준 commit](https://github.com/MengTo/Skills/commit/d84065d6b19f4a2cf69b550e342d651a82411840) · 라이선스 [MIT](https://github.com/MengTo/Skills/blob/d84065d6b19f4a2cf69b550e342d651a82411840/LICENSE).
- star/fork 8,919/1,019. HEAD 활동 2026-12-02 · sponsored-tutorial-film: drafts 8 and 9, round 6 and the latest workflow.
- **설치·위치·호스트** 고정 README는 Codex에서 agent-skills 아래 선택 SKILL.md를 읽고 Claude Code에서 참조 또는 복사하도록 안내합니다. 승인된 프로젝트 호스트의 실제 경로를 확인합니다.
- **기능·비용·인증·권한** 개별 로컬 지침과 Aura 계정·외부 생성 경로를 구분합니다. Aura에 의존하는 기능은 선정하지 않으며 스킬별 키·비용은 미확인입니다.
- **확인 수준** 고정 공식 문서 읽기. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Motion

무료 MIT 패키지만 선택합니다. Motion+·별도 MCP와 motion-ai 설치는 별개입니다.

- **대체재와 선택 조건** CSS 전환 또는 [React Spring](#react-spring). 간단한 상태 전환은 CSS, React의 스프링 동작에 집중하면 React Spring을 비교합니다. Motion+ 기능은 무료 경로를 대신할 수 없습니다.
- [공식 문서](https://github.com/motiondivision/motion/blob/6390e6d2ddde40128258aaa0499587505f008f1e/README.md) · [기준 commit](https://github.com/motiondivision/motion/commit/6390e6d2ddde40128258aaa0499587505f008f1e) · 라이선스 [MIT](https://github.com/motiondivision/motion/blob/6390e6d2ddde40128258aaa0499587505f008f1e/LICENSE.md).
- star/fork 36,007/1,666. HEAD 활동 2026-11-26 · Merge pull request #4135 from motiondivision/claude/project-thread-t28xnx.
- [공식 npm 배포](https://registry.npmjs.org/motion/latest) `motion@14.14.0` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `motion@14.14.0`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 프로젝트의 JS/React 배포와 브라우저입니다.
- **기능·비용·인증·권한** 공개 패키지의 MIT 런타임, Motion+와 별도 에이전트/MCP 경로는 제외 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Anime.js

복합 타임라인의 대안입니다. HEAD 후원 변경을 기능 유지보수로 해석하지 않습니다.

- **대체재와 선택 조건** CSS 전환 또는 [Motion](#motion). 타임라인이 필요 없으면 CSS로 충분한지 확인합니다. 기존 Motion에서 동일한 타임라인을 유지할 수 있으면 엔진 추가를 보류합니다.
- [공식 문서](https://github.com/juliangarnier/anime/blob/7c07a1fe1c6d434164261cfc54ba78f809b9f9f5/README.md) · [기준 commit](https://github.com/juliangarnier/anime/commit/7c07a1fe1c6d434164261cfc54ba78f809b9f9f5) · 라이선스 [MIT](https://github.com/juliangarnier/anime/blob/7c07a1fe1c6d434164261cfc54ba78f809b9f9f5/LICENSE.md).
- star/fork 75,420/5,142. HEAD 활동 2026-12-01 · Update FUNDING.yml.
- [공식 npm 배포](https://registry.npmjs.org/animejs/latest) `animejs@5.0.0` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `animejs@5.0.0`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 프로젝트 JS 배포와 브라우저입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 타임라인, 별도 외부 서비스 조건 미확인 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## React Spring

물리 기반 모션. Web 배포와 peer를 확인합니다.

- **대체재와 선택 조건** 현재 CSS 또는 [Motion](#motion). 스프링 물리 없이 표현할 수 있으면 CSS를 유지합니다. 기존 Motion 사용 프로젝트는 해당 패키지로 같은 동작을 표현할 수 있는지 비교합니다.
- [공식 문서](https://github.com/pmndrs/react-spring/blob/f04909a395ef580b60bbc5601a356b99f48be23b/README.md) · [기준 commit](https://github.com/pmndrs/react-spring/commit/f04909a395ef580b60bbc5601a356b99f48be23b) · 라이선스 [MIT](https://github.com/pmndrs/react-spring/blob/f04909a395ef580b60bbc5601a356b99f48be23b/LICENSE).
- star/fork 29,365/1,253. HEAD 활동 2026-12-01 · chore(deps): lock file maintenance (#2673).
- [공식 npm 배포](https://registry.npmjs.org/@react-spring%2Fweb/latest) `@react-spring/web@10.1.2` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `@react-spring/web@10.1.2`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 React 웹 프로젝트의 @react-spring/web와 peer입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 스프링 모션, 네이티브/Three 배포는 별도 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Three.js

3D 렌더러. 실제 기기와 기존 렌더링 계약을 확인합니다.

- **대체재와 선택 조건** 기존 렌더러 또는 DOM/CSS 표현. 3D 상호작용이 실제 요구가 아니면 2D 표현을 유지합니다. 현재 렌더러로 필요한 장면과 성능을 충족하면 교체하지 않습니다.
- [공식 문서](https://github.com/mrdoob/three.js/blob/0992325457251e7935a427a0bd38a9773a7cb134/README.md) · [기준 commit](https://github.com/mrdoob/three.js/commit/0992325457251e7935a427a0bd38a9773a7cb134) · 라이선스 [MIT](https://github.com/mrdoob/three.js/blob/0992325457251e7935a427a0bd38a9773a7cb134/LICENSE).
- star/fork 120,079/37,124. HEAD 활동 2026-12-02 · Bump cross-spawn from 7.0.6 to 7.1.2 (#35799).
- [공식 npm 배포](https://registry.npmjs.org/three/latest) `three@0.187.0` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `three@0.187.0`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 브라우저 3D와 지원 GPU, 노드 빌드 배포입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 렌더링, 3D 에셋 라이선스와 비용 별도 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## React Three Fiber

React용 Three.js 렌더러. React·Three peer를 대조합니다.

- **대체재와 선택 조건** 직접 [Three.js](#threejs) 또는 기존 렌더러. React가 없거나 렌더러를 React의 장면 그래프와 통합할 필요가 없으면 직접 Three.js를 사용합니다.
- [공식 문서](https://github.com/pmndrs/react-three-fiber/blob/d74622ea8ed717f7212d7e19d65ff3e325508389/readme.md) · [기준 commit](https://github.com/pmndrs/react-three-fiber/commit/d74622ea8ed717f7212d7e19d65ff3e325508389) · 라이선스 [MIT](https://github.com/pmndrs/react-three-fiber/blob/d74622ea8ed717f7212d7e19d65ff3e325508389/LICENSE).
- star/fork 34,099/2,161. HEAD 활동 2026-10-14 · fix(fiber): port the Portal leak fixes from v10 (#4030).
- [공식 npm 배포](https://registry.npmjs.org/@react-three%2Ffiber/latest) `@react-three/fiber@9.8.2` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `@react-three/fiber@9.8.2`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 React 프로젝트, React와 Three peer·실제 브라우저입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 3D 렌더러, 에셋과 별도 서비스 조건 재확인 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Drei

Fiber 헬퍼. 필요한 기능만 선택합니다.

- **대체재와 선택 조건** [React Three Fiber](#react-three-fiber)와 [Three.js](#threejs)의 필요한 구현. 소수의 헬퍼만 필요하고 현재 구현이 동작하면 별도 모듈을 설치하지 않습니다.
- [공식 문서](https://github.com/pmndrs/drei/blob/bf6f4addf47467d3885de272d94ca5127f6ef68f/README.md) · [기준 commit](https://github.com/pmndrs/drei/commit/bf6f4addf47467d3885de272d94ca5127f6ef68f) · 라이선스 [MIT](https://github.com/pmndrs/drei/blob/bf6f4addf47467d3885de272d94ca5127f6ef68f/LICENSE).
- star/fork 10,224/884. HEAD 활동 2026-09-30 · docs: explicit Badges instead of shields.io tags (#2864).
- [공식 npm 배포](https://registry.npmjs.org/@react-three%2Fdrei/latest) `@react-three/drei@10.7.9` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `@react-three/drei@10.7.9`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 기존 Fiber/Three/React 프로젝트입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 헬퍼, 별도 내려받는 소재의 라이선스와 네트워크 확인 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

<a id="physics-selection"></a>
## 물리 선택

CSS, Motion, Anime.js, React Spring은 시간에 따른 화면 전환과 움직임을 표현합니다. 물리 엔진은 중력을 받는 강체, 복합 충돌의 반응, 조인트로 연결된 물체, 겹침을 감지하는 센서처럼 물체의 상태와 상호작용을 시뮬레이션합니다. 렌더러와 물리 엔진은 각각 필요한지 판단합니다.

| 프로젝트 조건 | 선택 |
|---|---|
| 일반 시각화, 순수 모션, 단순 겹침·적중 판정, 턴제·카드·방치형의 규칙 처리 | 과업을 충족하는 렌더링과 상태·판정 규칙만 사용합니다. |
| 기존 물리 엔진이 요구를 충족 | 현재 엔진을 유지합니다. |
| 기존 프로젝트에 물리만 추가 | 기존 렌더러, 입력, 게임 루프, 저장 동작을 보존하고 필요한 시뮬레이션을 연결합니다. |
| React 없이 Three.js에서 3D 물리 필요 | 현재 Three.js에 [Rapier 3D](#rapier)를 연결합니다. |
| React Three Fiber에서 3D 물리 필요 | 현재 React·Fiber 조합과 맞는 [React Three Rapier](#react-three-rapier)를 검토합니다. |
| PixiJS나 자체 2D 렌더러에서 2D 물리 필요 | 현재 렌더러에 [Rapier 2D](#rapier)를 연결합니다. |
| Phaser에서 물리 필요 | 내장 [Arcade Physics](https://docs.phaser.io/phaser/concepts/physics/arcade) 또는 [Matter Physics](https://docs.phaser.io/phaser/concepts/physics/matter)부터 요구에 대조합니다. 내장으로 충족되지 않는 요구가 있을 때 외부 엔진을 비교합니다. |

## Rapier

- [공식 사이트](https://rapier.rs/) · [JavaScript 시작 가이드](https://rapier.rs/docs/user_guides/javascript/getting_started_js/) · [JS 바인딩 소스](https://github.com/dimforge/rapier/tree/b716d375efc0201003f0cd9ef7168eee0b62c177/bindings/typescript) · [원본 라이선스 Apache-2.0](https://github.com/dimforge/rapier/blob/b716d375efc0201003f0cd9ef7168eee0b62c177/bindings/typescript/LICENSE). [보관된 rapier.js](https://github.com/dimforge/rapier.js/blob/9f638c5384c282a8abd22515973ac7c82ccfbc43/README.md)는 메인 저장소로 이전을 공지합니다. 공지의 `typescript` 경로는 이후 [`bindings/typescript`로 이동](https://github.com/dimforge/rapier/commit/09ca067a1558a674449ea1476e3d0660d9a5de9c)했습니다.
- star/fork 6,168/457. [기본 브랜치 HEAD](https://github.com/dimforge/rapier/commit/475caa3ff4646fd9a796b67d14116256f4962bc7) 활동 2026-10-10 · Release bevy_rapier v0.37.0 (#1036). 네 JS 배포의 `latest`는 모두 2026-09-25에 게시된 `0.21.0`이며 `gitHead`는 엔진 태그 `v0.36.0`과 같은 [`b716d375`](https://github.com/dimforge/rapier/commit/b716d375efc0201003f0cd9ef7168eee0b62c177)입니다. 이후 엔진 태그 [`v0.36.1`](https://github.com/dimforge/rapier/tree/v0.36.1)은 2026-10-06의 별도 소스 릴리스입니다.
- **공식 npm 배포** 2D [`@dimforge/rapier2d@0.21.0`](https://registry.npmjs.org/@dimforge%2Frapier2d/0.21.0) · [`@dimforge/rapier2d-compat@0.21.0`](https://registry.npmjs.org/@dimforge%2Frapier2d-compat/0.21.0). 3D [`@dimforge/rapier3d@0.21.0`](https://registry.npmjs.org/@dimforge%2Frapier3d/0.21.0) · [`@dimforge/rapier3d-compat@0.21.0`](https://registry.npmjs.org/@dimforge%2Frapier3d-compat/0.21.0).
- **설치·위치·호스트** 대상 브라우저 프로젝트의 패키지 관리자와 lockfile에서 필요한 차원과 배포 형태를 하나 고정합니다. standard는 번들러의 WASM 모듈 처리를 확인하고 비동기 WASM 로드가 끝난 뒤 월드를 만듭니다. 별도 `.wasm`을 내보내는 구성에서는 배포 URL과 응답을 확인합니다. `-compat`는 JS에 base64로 WASM을 포함하고 `await RAPIER.init()`로 초기화합니다. 대상 번들러에서 WASM을 처리하기 어렵거나 로딩 방식을 바꿔야 할 때 초기 JS 크기와 배포 경로를 비교해 선택합니다.
- **기능·비용·인증·권한** 공개 Apache-2.0 패키지의 브라우저 시뮬레이션에는 유료 서비스, 계정, API 키가 필요 없습니다. 소스나 번들을 재배포할 때 [Apache-2.0 §4](https://github.com/dimforge/rapier/blob/b716d375efc0201003f0cd9ef7168eee0b62c177/bindings/typescript/LICENSE#L91)에 따라 라이선스 사본을 포함하고, 수정한 파일의 변경 표시와 해당 소스 고지를 보존합니다. 원본 배포에 `NOTICE`가 포함된 경우 해당 고지를 파생 배포에 포함합니다.
- **확인 수준** 고정 공식 소스·배포 메타데이터와 패키지 파일을 대조했습니다. Webpack 5.113.0의 `asyncWebAssembly` 구성과 Chrome 150에서 네 배포의 2D·3D 초기화, 중력, 충돌 이벤트와 의도적으로 유도한 WASM 실패를 개발·production 빌드로 확인했습니다. standard는 별도 WASM 파일을 요청했고, `-compat`는 별도 WASM 요청 없이 초기화했습니다. Vite 8.4.1에서는 `-compat`가 개발·production에서 동작했고, standard는 WASM 플러그인을 사용한 개발 서버에서 동작했으나 시험한 production 빌드에서는 초기화가 완료되지 않았습니다. 번들러 없는 실행과 대상 모바일·성능은 미검증입니다.

## React Three Rapier

- [공식 문서](https://github.com/pmndrs/react-three-rapier/blob/ae5c3fede5ca489fd7eaa8271e9d9c5eabc88e98/packages/react-three-rapier/readme.md) · [기준 commit](https://github.com/pmndrs/react-three-rapier/commit/ae5c3fede5ca489fd7eaa8271e9d9c5eabc88e98) · 원본 라이선스 [MIT 2.2.0](https://github.com/pmndrs/react-three-rapier/blob/ae5c3fede5ca489fd7eaa8271e9d9c5eabc88e98/LICENSE), [MIT 1.5.0](https://github.com/pmndrs/react-three-rapier/blob/09c7847e029fbce88bfba41834ea4489ca8cf03f/LICENSE). 두 npm 배포의 `license` 필드는 비어 있습니다.
- star/fork 1,867/139. HEAD 활동 2025-11-03 · Merge pull request #775 from pmndrs/changeset-release/main. 공식 릴리스 태그 [`@react-three/rapier@2.2.0`](https://github.com/pmndrs/react-three-rapier/releases/tag/%40react-three%2Frapier%402.2.0)와 [`@react-three/rapier@1.5.0`](https://github.com/pmndrs/react-three-rapier/tree/%40react-three%2Frapier%401.5.0)은 각각 npm의 `gitHead` [`ae5c3fed`](https://github.com/pmndrs/react-three-rapier/commit/ae5c3fede5ca489fd7eaa8271e9d9c5eabc88e98), [`09c7847e`](https://github.com/pmndrs/react-three-rapier/commit/09c7847e029fbce88bfba41834ea4489ca8cf03f)에 대응합니다.

| 공식 npm 배포 | npm peer 범위 | 공식 사용 조합 | 전이 의존성 |
|---|---|---|---|
| [`@react-three/rapier@2.2.0`](https://registry.npmjs.org/@react-three%2Frapier/2.2.0) (`latest`) | React `^19`, Fiber `^9.0.4`, Three `>=0.159.0` | React 19 / Fiber 9 | `@dimforge/rapier3d-compat@0.19.2` |
| [`@react-three/rapier@1.5.0`](https://registry.npmjs.org/@react-three%2Frapier/1.5.0) | React `>=18.0.0`, Fiber `>=8.9.0`, Three `>=0.139.0` | React 18 / Fiber 8 | `@dimforge/rapier3d-compat@0.14.0` |

- **설치·위치·호스트** 공식 조합에 맞춰 기존 React·Fiber·Three 및 React DOM의 peer를 대조하고, 어댑터와 전이 Rapier 버전을 lockfile에서 확인합니다. 어댑터의 `<Physics>`는 Rapier를 지연 초기화하므로 공식 사용 예시의 `<Suspense>` 경계를 확인합니다.
- **기능·비용·인증·권한** 공개 MIT 어댑터의 브라우저 물리에는 유료 서비스, 계정, API 키가 필요 없습니다. 번들을 배포할 때 어댑터의 버전별 MIT 고지와 [전이 Rapier의 Apache-2.0 고지 조건](#rapier)을 적용합니다. `@dimforge/rapier3d-compat@0.14.0`은 npm 배포에 포함된 `LICENSE`를 사용합니다. `0.19.2` npm 배포에는 `LICENSE`와 `NOTICE` 파일이 없으므로, npm `gitHead`에 고정된 [공식 Apache-2.0 원문](https://github.com/dimforge/rapier.js/blob/f072e6efa75f4f61a290bd0b58b61c443685ec01/LICENSE)의 사본을 배포에 포함합니다.
- **확인 수준** 고정 공식 소스·배포 메타데이터와 설치된 의존성을 대조했습니다. Vite 8.4.1과 Chrome 150에서 React·React DOM 18.3.1 / Fiber 8.18.0 / 어댑터 1.5.0 및 React·React DOM 19.3.1 / Fiber 9.8.2 / 어댑터 2.2.0 조합을 검증했습니다. 두 조합 모두 Three 0.187.0을 사용했고, 개발·production에서 충돌 이벤트가 발생하고 렌더 위치가 강체 위치를 따라가는 것을 확인했습니다. 다른 조합과 대상 모바일은 미검증입니다.
