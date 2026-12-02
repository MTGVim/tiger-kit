# 모션과 3D

모션·3D 요구가 있을 때 읽습니다. 모션 없는 기존 프로젝트에는 필요한 다른 카탈로그만 읽습니다.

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

## React Three Rapier

실제 충돌·물리 요구가 있을 때만 검토합니다. 오래된 기본 HEAD와 현재 배포의 호환성을 대조합니다.

- **대체재와 선택 조건** 기존 물리 구현 또는 좁은 충돌 규칙. 충돌 처리가 단순하거나 기존 물리 계약이 검증됐으면 유지합니다. 중력·조인트 등 실제 물리 요구가 있을 때 통합 후보와 호환을 비교합니다.
- [공식 문서](https://github.com/pmndrs/react-three-rapier/blob/ae5c3fede5ca489fd7eaa8271e9d9c5eabc88e98/readme.md) · [기준 commit](https://github.com/pmndrs/react-three-rapier/commit/ae5c3fede5ca489fd7eaa8271e9d9c5eabc88e98) · 라이선스 [MIT](https://github.com/pmndrs/react-three-rapier/blob/ae5c3fede5ca489fd7eaa8271e9d9c5eabc88e98/LICENSE).
- star/fork 1,856/138. HEAD 활동 2025-11-03 · Merge pull request #775 from pmndrs/changeset-release/main.
- [공식 npm 배포](https://registry.npmjs.org/@react-three%2Frapier/latest) `@react-three/rapier@2.2.0` (메타데이터 미확인). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `@react-three/rapier@2.2.0`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 기존 Fiber 프로젝트, React/Rapier와 브라우저 물리 런타임입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 충돌·물리, 별도 호스팅 없음으로 추정하지 않고 선택 기능 확인 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.
