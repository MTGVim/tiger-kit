# 프런트엔드

웹 기반 또는 관련 모듈 도입 시 읽습니다.

2026-12-03 KST에 조회했습니다. 수치는 GitHub star/fork, 활동은 기본 브랜치 HEAD 시각(UTC)과 제목입니다. 공식 README·라이선스·해당 npm 배포 메타데이터를 확인했습니다. 개별 항목에서 확인한 조건 외에 실제 호스트 로드와 실행, 기능별 비용·권한·인증은 미검증입니다. 설치 대상은 [선택 기준](../selection-policy.md)에 따라 다시 고정합니다.

## React

기본 UI 후보. 브라우저 렌더는 react-dom과 호환 버전을 함께 확인합니다.

- [공식 문서](https://github.com/react/react/blob/7d301100cea02e3232f92f180fb6853191d0d16d/README.md) · [기준 commit](https://github.com/react/react/commit/7d301100cea02e3232f92f180fb6853191d0d16d) · 라이선스 [MIT](https://github.com/react/react/blob/7d301100cea02e3232f92f180fb6853191d0d16d/LICENSE).
- star/fork 253,049/51,959. HEAD 활동 2026-12-02 · [RN] Add flushSync to the Fabric renderer (#38475).
- [공식 npm 배포](https://registry.npmjs.org/react/latest) `react@19.3.1` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `react@19.3.1`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 React 프로젝트의 Node 빌드와 브라우저, react-dom과 맞춤입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 UI 렌더 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Vite

개발 서버와 빌드. 신규 프로젝트는 공식 create-vite 템플릿과 Node 요구를 확인합니다.

- [공식 문서](https://github.com/vitejs/vite/blob/7ef42b169dafe5a7cf776f4295c7cf3d430fd3e4/README.md) · [기준 commit](https://github.com/vitejs/vite/commit/7ef42b169dafe5a7cf776f4295c7cf3d430fd3e4) · 라이선스 [MIT](https://github.com/vitejs/vite/blob/7ef42b169dafe5a7cf776f4295c7cf3d430fd3e4/LICENSE).
- star/fork 84,304/9,502. HEAD 활동 2026-12-02 · test(hmr): restore the deleted file before its import in the delete/restore test (#24280).
- [공식 npm 배포](https://registry.npmjs.org/vite/latest) `vite@8.4.1` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `vite@8.4.1`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 프로젝트 Node 실행 환경과 브라우저, 공개 Vite main의 Node 조건 재확인입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 개발 서버·빌드 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## TypeScript

타입 검사. 기존 tsconfig와 스크립트가 우선입니다.

- [공식 문서](https://github.com/microsoft/TypeScript/blob/23091b541b898c22c9695f72b417bdb631261c37/README.md) · [기준 commit](https://github.com/microsoft/TypeScript/commit/23091b541b898c22c9695f72b417bdb631261c37) · 라이선스 [Apache-2.0](https://github.com/microsoft/TypeScript/blob/23091b541b898c22c9695f72b417bdb631261c37/LICENSE.txt).
- star/fork 111,975/14,520. HEAD 활동 2026-12-01 · Parse readonly.Something and keyof.Other (#65669).
- [공식 npm 배포](https://registry.npmjs.org/typescript/latest) `typescript@7.0.2` (Apache-2.0). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `typescript@7.0.2`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 프로젝트 Node CLI와 tsconfig입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 타입 검사 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## pnpm

공식 설치법, 프로젝트 packageManager 및 lockfile을 대조합니다.

- [공식 문서](https://github.com/pnpm/pnpm/blob/c035a9e4f413d3ef6d49e590b7193b7fc5969c4d/README.md) · [기준 commit](https://github.com/pnpm/pnpm/commit/c035a9e4f413d3ef6d49e590b7193b7fc5969c4d) · 라이선스 [MIT](https://github.com/pnpm/pnpm/blob/c035a9e4f413d3ef6d49e590b7193b7fc5969c4d/LICENSE).
- star/fork 37,212/2,019. HEAD 활동 2026-12-02 · feat: install tools from GitHub release assets with gh-release: (#18630).
- [공식 npm 배포](https://registry.npmjs.org/pnpm/latest) `pnpm@12.25.1` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 README의 플랫폼 설치 지침과 프로젝트 packageManager를 따릅니다. 도구 자체를 앱 런타임 의존성으로 추가하지 않습니다. 대상은 공식 설치 지침의 Node와 OS·Corepack 조건을 확인하고 프로젝트 packageManager에 고정입니다.
- **기능·비용·인증·권한** 공개 패키지의 공개 패키지 해석·lockfile, 비공개 레지스트리 인증은 별개 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Vitest

Vite 기반 단위 테스트. 브라우저 인수 검증을 별도로 합니다.

- [공식 문서](https://github.com/vitest-dev/vitest/blob/fe3a7b275625b7eac1916274726d0a8f3ca98095/README.md) · [기준 commit](https://github.com/vitest-dev/vitest/commit/fe3a7b275625b7eac1916274726d0a8f3ca98095) · 라이선스 [MIT](https://github.com/vitest-dev/vitest/blob/fe3a7b275625b7eac1916274726d0a8f3ca98095/LICENSE).
- star/fork 17,609/2,358. HEAD 활동 2026-12-02 · docs: 'renderAriaTree' typo (#12183).
- [공식 npm 배포](https://registry.npmjs.org/vitest/latest) `vitest@5.1.2` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `vitest@5.1.2`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 프로젝트 Node/Vite 테스트 스크립트입니다.
- **기능·비용·인증·권한** 공개 패키지의 단위 테스트, 브라우저 공급자는 별도 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Tailwind CSS v4

기존 토큰 우선. Vite 통합은 @tailwindcss/vite와 v4 브라우저 조건을 확인합니다.

- [공식 문서](https://github.com/tailwindlabs/tailwindcss/blob/f95406ebb8d9c53d377e0ebb5467c318704c93cf/README.md) · [기준 commit](https://github.com/tailwindlabs/tailwindcss/commit/f95406ebb8d9c53d377e0ebb5467c318704c93cf) · 라이선스 [MIT](https://github.com/tailwindlabs/tailwindcss/blob/f95406ebb8d9c53d377e0ebb5467c318704c93cf/LICENSE).
- star/fork 99,093/6,354. HEAD 활동 2026-11-25 · Compile changelog fragments [skip ci].
- [공식 npm 배포](https://registry.npmjs.org/tailwindcss/latest) `tailwindcss@4.3.5` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.

- **설치·위치·호스트** 공식 배포 `tailwindcss@4.3.5`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 프로젝트 CSS 빌드, 선택 @tailwindcss/vite와 브라우저 호환 범위입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 CSS와 토큰, 유료 템플릿은 별도 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

<a id="shadcn"></a>
## shadcn/ui

레지스트리 CLI에서 init/add 대상, components.json과 복사될 소스·의존성을 확인합니다.

- [공식 문서](https://github.com/shadcn-ui/ui/blob/c1ead5c92572ce6e95dc7bb3221feaf2b3aa59a7/README.md) · [기준 commit](https://github.com/shadcn-ui/ui/commit/c1ead5c92572ce6e95dc7bb3221feaf2b3aa59a7) · 라이선스 [MIT](https://github.com/shadcn-ui/ui/blob/c1ead5c92572ce6e95dc7bb3221feaf2b3aa59a7/LICENSE.md).
- star/fork 129,784/11,461. HEAD 활동 2026-11-30 · feat(registry): add 18 community registries (#12906).
- [공식 npm 배포](https://registry.npmjs.org/shadcn/latest) `shadcn@4.23.1` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 CLI의 init/add를 정확한 버전으로 실행하고 승인된 컴포넌트 범위만 추가합니다. 대상은 호환 웹 프로젝트의 init/add 대상, components.json 경로 별칭과 복사 파일입니다.
- **기능·비용·인증·권한** 공개 패키지의 공식 공개 레지스트리, 추가 레지스트리 토큰·쓰기 권한 별도 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## React Testing Library

사용자 관점 컴포넌트 테스트. 필요한 DOM 환경과 @testing-library/dom peer를 확인합니다.

- [공식 문서](https://github.com/testing-library/react-testing-library/blob/20ce75f2907ca0e5c5a8ae595c0e9a4e368c7800/README.md) · [기준 commit](https://github.com/testing-library/react-testing-library/commit/20ce75f2907ca0e5c5a8ae595c0e9a4e368c7800) · 라이선스 [MIT](https://github.com/testing-library/react-testing-library/blob/20ce75f2907ca0e5c5a8ae595c0e9a4e368c7800/LICENSE).
- star/fork 19,697/1,169. HEAD 활동 2026-08-27 · fix: Avoid act() re-entrant when dispatching events (#1468).
- [공식 npm 배포](https://registry.npmjs.org/@testing-library%2Freact/latest) `@testing-library/react@16.3.3` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `@testing-library/react@16.3.3`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 React 프로젝트 테스트 환경, DOM과 peer 대조입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 컴포넌트 검증 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Playwright

브라우저 검증. 테스트 러너 @playwright/test와 공식 브라우저 설치 범위는 별도입니다.

- [공식 문서](https://github.com/microsoft/playwright/blob/1ccfd514654a25046ff5686da864d5312abac631/README.md) · [기준 commit](https://github.com/microsoft/playwright/commit/1ccfd514654a25046ff5686da864d5312abac631) · 라이선스 [Apache-2.0](https://github.com/microsoft/playwright/blob/1ccfd514654a25046ff5686da864d5312abac631/LICENSE).
- star/fork 101,615/7,046. HEAD 활동 2026-12-02 · feat(webkit): roll to r2405 (#44482).
- [공식 npm 배포](https://registry.npmjs.org/playwright/latest) `playwright@1.65.2` (Apache-2.0). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 npm Playwright를 프로젝트 환경에 준비합니다. 브라우저 설치와 실행 소유 경로를 별도로 확인합니다. 대상은 프로젝트 Node 배포, 브라우저 바이너리 설치와 실행 경로 별도입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 브라우저 제어, 대상 사이트 인증은 별도 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## ESLint

기존 정적 검사 설정과 플러그인의 호환성을 확인합니다.

- [공식 문서](https://github.com/eslint/eslint/blob/8cdff472eda228ad2b3f98ec2f72f91f96cca74d/README.md) · [기준 commit](https://github.com/eslint/eslint/commit/8cdff472eda228ad2b3f98ec2f72f91f96cca74d) · 라이선스 [MIT](https://github.com/eslint/eslint/blob/8cdff472eda228ad2b3f98ec2f72f91f96cca74d/LICENSE).
- star/fork 27,668/5,221. HEAD 활동 2026-12-02 · fix: skip rule validation in inline comment when disabled with "off" (#21610).
- [공식 npm 배포](https://registry.npmjs.org/eslint/latest) `eslint@10.16.0` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `eslint@10.16.0`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 프로젝트 Node 검사 스크립트와 설정입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 lint, 외부 서비스 기능 조건 미확인 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Prettier

기존 포맷 설정과 지원 파일을 확인합니다.

- [공식 문서](https://github.com/prettier/prettier/blob/a764172ab76881a10fbff5886baf80b7aa7821b7/README.md) · [기준 commit](https://github.com/prettier/prettier/commit/a764172ab76881a10fbff5886baf80b7aa7821b7) · 라이선스 [MIT](https://github.com/prettier/prettier/blob/a764172ab76881a10fbff5886baf80b7aa7821b7/LICENSE).
- star/fork 52,489/5,070. HEAD 활동 2026-12-02 · Lock file maintenance (#20672).
- [공식 npm 배포](https://registry.npmjs.org/prettier/latest) `prettier@3.10.1` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `prettier@3.10.1`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 프로젝트 Node·에디터 설정입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 포맷, 파일 수정 권한 별도 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Git

기존 CLI나 OS 공식 패키지를 사용합니다. 원문은 GPL-2.0-only 중심이며 일반 버전 관리 도구입니다.

- [공식 문서](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/README.md) · [기준 commit](https://github.com/git/git/commit/566b6997dd4710b625c0882cf10a7443bf52d183) · 라이선스 [GPL-2.0-only](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/COPYING).
- star/fork 64,603/28,722. HEAD 활동 2026-11-30 · Git 2.98-rc0.
- **설치·위치·호스트** OS의 공식 패키지 관리 또는 git-scm 배포를 사용합니다. 프로젝트 Git 기능은 기존 CLI를 우선합니다. 앱이 읽는 실행 파일의 정확한 위치는 OS와 실제 설치에서 확인합니다.
- **기능·비용·인증·권한** 로컬 버전 관리는 서비스 로그인 불필요. 원격을 조회·발행하는 자격 증명과 권한은 별개입니다.
- **확인 수준** 고정 공식 문서 읽기. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## React Router

URL과 여러 화면이 필요할 때 우선 검토합니다. 기존 라우터를 먼저 확인합니다.

- [공식 문서](https://github.com/remix-run/react-router/blob/e6d207480d91d4b9afef0ed8c0fbff584933b20f/README.md) · [기준 commit](https://github.com/remix-run/react-router/commit/e6d207480d91d4b9afef0ed8c0fbff584933b20f) · 라이선스 [MIT](https://github.com/remix-run/react-router/blob/e6d207480d91d4b9afef0ed8c0fbff584933b20f/LICENSE.md).
- star/fork 56,661/10,992. HEAD 활동 2026-12-01 · chore(deps): bump github/gh-aw-actions/setup from 1.4.0 to 1.4.1 (#15855).
- [공식 npm 배포](https://registry.npmjs.org/react-router/latest) `react-router@8.5.3` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `react-router@8.5.3`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 기존 React 프로젝트의 브라우저 또는 프레임워크 모드입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 라우팅, 원격 배포 호스팅은 별도 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## TanStack Router

타입 안전 경로가 중요할 때 React Router와 비교합니다.

- [공식 문서](https://github.com/TanStack/router/blob/7d3d3cac8c8d89a117a2c9eb879593e0b73c3fbe/README.md) · [기준 commit](https://github.com/TanStack/router/commit/7d3d3cac8c8d89a117a2c9eb879593e0b73c3fbe) · 라이선스 [MIT](https://github.com/TanStack/router/blob/7d3d3cac8c8d89a117a2c9eb879593e0b73c3fbe/LICENSE).
- star/fork 15,426/1,955. HEAD 활동 2026-11-30 · refactor(router): remove the unimplemented preloadIntentProximity options (#9031).
- [공식 npm 배포](https://registry.npmjs.org/@tanstack%2Freact-router/latest) `@tanstack/react-router@1.170.46` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `@tanstack/react-router@1.170.46`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 React 프로젝트와 선택한 라우트 빌드 플러그인입니다.
- **기능·비용·인증·권한** 공개 패키지의 타입 안전 라우팅, 호스팅 별도 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## TanStack Query

API 데이터 캐시가 있을 때 검토합니다. 순수 로컬 게임에 요구되지는 않습니다.

- [공식 문서](https://github.com/TanStack/query/blob/e7916a9e2eb695531fe3aa7bc9983e3bc734889a/README.md) · [기준 commit](https://github.com/TanStack/query/commit/e7916a9e2eb695531fe3aa7bc9983e3bc734889a) · 라이선스 [MIT](https://github.com/TanStack/query/blob/e7916a9e2eb695531fe3aa7bc9983e3bc734889a/LICENSE).
- star/fork 50,789/4,237. HEAD 활동 2026-11-27 · chore(*): replace the 'eslint-plugin-react-hooks' JS plugin with Oxlint's native 'react' rules in th.
- [공식 npm 배포](https://registry.npmjs.org/@tanstack%2Freact-query/latest) `@tanstack/react-query@5.108.4` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `@tanstack/react-query@5.108.4`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 React 프로젝트 클라이언트와 실제 API 호스트입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 상태 캐시, 연결 API의 키·권한 별도 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Zustand

실제 복잡한 공유 상태가 있을 때 검토합니다.

- [공식 문서](https://github.com/pmndrs/zustand/blob/5d66d53be80363b94491868b41325ea058fd16bb/README.md) · [기준 commit](https://github.com/pmndrs/zustand/commit/5d66d53be80363b94491868b41325ea058fd16bb) · 라이선스 [MIT](https://github.com/pmndrs/zustand/blob/5d66d53be80363b94491868b41325ea058fd16bb/LICENSE).
- star/fork 59,135/2,476. HEAD 활동 2026-11-23 · Fix Immer middleware documentation example (#3606).
- [공식 npm 배포](https://registry.npmjs.org/zustand/latest) `zustand@5.1.0` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `zustand@5.1.0`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 React 또는 프로젝트의 로컬 JS 실행 환경입니다.
- **기능·비용·인증·권한** 공개 패키지의 공유 상태, 원격 저장 기능은 개별 확인 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## vite-plugin-pwa

설치·오프라인 요구에 적용합니다. [공식 가이드](https://vite-pwa-org.netlify.app/guide/service-worker-strategies-and-behaviors)에서 캐시와 갱신 정책을 확인합니다.

- [공식 문서](https://github.com/vite-pwa/vite-plugin-pwa/blob/073aafc29085a92502a405404a2815489cf2a294/README.md) · [기준 commit](https://github.com/vite-pwa/vite-plugin-pwa/commit/073aafc29085a92502a405404a2815489cf2a294) · 라이선스 [MIT](https://github.com/vite-pwa/vite-plugin-pwa/blob/073aafc29085a92502a405404a2815489cf2a294/LICENSE).
- star/fork 4,319/262. HEAD 활동 2026-12-01 · fix(deps): update playwright to 1.65.1 (#962).
- [공식 npm 배포](https://registry.npmjs.org/vite-plugin-pwa/latest) `vite-plugin-pwa@2.0.0` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `vite-plugin-pwa@2.0.0`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 Vite 설정과 브라우저 서비스워커, HTTPS 또는 localhost입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 manifest·캐시 빌드, 배포 서비스 비용 별도 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Dexie와 IndexedDB

오프라인 저장. 기본 IndexedDB와 비교하고 Dexie Cloud 호스팅 조건은 별도로 확인합니다.

- [공식 문서](https://github.com/dexie/Dexie.js/blob/d9b3642ee2c69423834be47b89e6f85fc76b26e6/README.md) · [기준 commit](https://github.com/dexie/Dexie.js/commit/d9b3642ee2c69423834be47b89e6f85fc76b26e6) · 라이선스 [Apache-2.0](https://github.com/dexie/Dexie.js/blob/d9b3642ee2c69423834be47b89e6f85fc76b26e6/LICENSE).
- star/fork 14,699/724. HEAD 활동 2026-11-28 · Merge pull request #2374 from lee3Q/lee3Q-patch-1.
- [공식 npm 배포](https://registry.npmjs.org/dexie/latest) `dexie@4.4.7` (Apache-2.0). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `dexie@4.4.7`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 IndexedDB를 지원하는 브라우저를 사용하는 프로젝트입니다.
- **기능·비용·인증·권한** 공개 패키지의 IndexedDB 로컬 저장과 Dexie Cloud 계정·비용 구분 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## React Hook Form

입력 상태와 오류가 있는 복잡한 폼에 고려합니다.

- [공식 문서](https://github.com/react-hook-form/react-hook-form/blob/170a9e75bd4deb44d4c90ba7e196628ba95148d1/README.md) · [기준 commit](https://github.com/react-hook-form/react-hook-form/commit/170a9e75bd4deb44d4c90ba7e196628ba95148d1) · 라이선스 [MIT](https://github.com/react-hook-form/react-hook-form/blob/170a9e75bd4deb44d4c90ba7e196628ba95148d1/LICENSE).
- star/fork 44,927/2,539. HEAD 활동 2026-11-28 · 📖 update v7.92.0 CHANGELOG.md.
- [공식 npm 배포](https://registry.npmjs.org/react-hook-form/latest) `react-hook-form@7.92.0` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `react-hook-form@7.92.0`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 React 프로젝트 폼 모듈입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 폼 상태와 유효성 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Zod

외부 입력의 스키마 검증에 고려합니다.

- [공식 문서](https://github.com/colinhacks/zod/blob/9758cb66f47e82328f80ca59974dad0707f9ed48/README.md) · [기준 commit](https://github.com/colinhacks/zod/commit/9758cb66f47e82328f80ca59974dad0707f9ed48) · 라이선스 [MIT](https://github.com/colinhacks/zod/blob/9758cb66f47e82328f80ca59974dad0707f9ed48/LICENSE).
- star/fork 44,579/2,403. HEAD 활동 2026-12-02 · docs: trim the zod/mini recursive union note to its advice (#6791).
- [공식 npm 배포](https://registry.npmjs.org/zod/latest) `zod@4.6.7` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `zod@4.6.7`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 TypeScript 프로젝트의 런타임 입력 경계입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 스키마 파싱, 외부 입력 인증은 별개 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## TanStack Table

정렬·필터가 필요한 테이블과 접근성을 검토합니다.

- [공식 문서](https://github.com/TanStack/table/blob/6d48b56fa6391526b9e38214e13b46e90d5e9501/README.md) · [기준 commit](https://github.com/TanStack/table/commit/6d48b56fa6391526b9e38214e13b46e90d5e9501) · 라이선스 [MIT](https://github.com/TanStack/table/blob/6d48b56fa6391526b9e38214e13b46e90d5e9501/LICENSE).
- star/fork 28,681/3,610. HEAD 활동 2026-11-24 · docs: remove CodeRabbit sponsor logo (#6671).
- [공식 npm 배포](https://registry.npmjs.org/@tanstack%2Freact-table/latest) `@tanstack/react-table@9.3.1` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `@tanstack/react-table@9.3.1`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 React 프로젝트의 표 UI입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 헤드리스 표 상태·정렬 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## TanStack Virtual

큰 목록의 렌더링 비용이 실제 병목일 때 검토합니다.

- [공식 문서](https://github.com/TanStack/virtual/blob/d4a079b165be7429b332e8894f6ee6b63219826c/README.md) · [기준 commit](https://github.com/TanStack/virtual/commit/d4a079b165be7429b332e8894f6ee6b63219826c) · 라이선스 [MIT](https://github.com/TanStack/virtual/blob/d4a079b165be7429b332e8894f6ee6b63219826c/LICENSE).
- star/fork 7,218/503. HEAD 활동 2026-11-30 · ci: Version Packages (#1414).
- [공식 npm 배포](https://registry.npmjs.org/@tanstack%2Freact-virtual/latest) `@tanstack/react-virtual@3.14.31` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `@tanstack/react-virtual@3.14.31`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 React 프로젝트의 가상 렌더 목록입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 윈도잉 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Recharts

React 데이터 차트. 화면 크기와 접근성을 확인합니다.

- [공식 문서](https://github.com/recharts/recharts/blob/3ad6741bc16f049845308e20bb34636a1401c616/README.md) · [기준 commit](https://github.com/recharts/recharts/commit/3ad6741bc16f049845308e20bb34636a1401c616) · 라이선스 [MIT](https://github.com/recharts/recharts/blob/3ad6741bc16f049845308e20bb34636a1401c616/LICENSE).
- star/fork 27,866/2,092. HEAD 활동 2026-12-02 · fix(tooltip): 在图表所属文档查找触摸目标.
- [공식 npm 배포](https://registry.npmjs.org/recharts/latest) `recharts@3.11.3` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `recharts@3.11.3`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 React 프로젝트의 차트 UI입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 차트, 데이터 공급자의 인증은 별개 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## i18next

다국어. React 연동이 필요하면 공식 react-i18next 배포를 확인합니다.

- [공식 문서](https://github.com/i18next/i18next/blob/34e272f8741aef2bde131a91e90ea7e2168e1961/README.md) · [기준 commit](https://github.com/i18next/i18next/commit/34e272f8741aef2bde131a91e90ea7e2168e1961) · 라이선스 [MIT](https://github.com/i18next/i18next/blob/34e272f8741aef2bde131a91e90ea7e2168e1961/LICENSE).
- star/fork 8,672/710. HEAD 활동 2026-12-01 · changelog: #2488 under Unreleased.
- [공식 npm 배포](https://registry.npmjs.org/i18next/latest) `i18next@27.2.10` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `i18next@27.2.10`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 웹 프로젝트 로케일 설정과 필요한 React 어댑터입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 번역 리소스, 호스팅 backend는 별도 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## date-fns

날짜 처리. npm 메타데이터의 MIT 표기와 저장소 원문 위치를 구분합니다.

- [공식 문서](https://github.com/date-fns/date-fns/blob/a9739fb3e5384a810e90d7376446f6d84ecc5029/README.md) · [기준 commit](https://github.com/date-fns/date-fns/commit/a9739fb3e5384a810e90d7376446f6d84ecc5029) · 라이선스 원문 미확인.
- star/fork 36,658/2,268. HEAD 활동 2026-10-23 · Fix dev exports for fp & locale modules.
- [공식 npm 배포](https://registry.npmjs.org/date-fns/latest) `date-fns@4.4.0` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `date-fns@4.4.0`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 웹·Node 프로젝트 날짜 처리 모듈입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 날짜 처리, npm 표기와 저장소 고지의 차이는 재확인 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## MSW

API 테스트 대역입니다. 실제 서버 회귀를 별도로 확인합니다.

- [공식 문서](https://github.com/mswjs/msw/blob/0f87d4695dbd90ca661b6f42c508acf846bf5f51/README.md) · [기준 commit](https://github.com/mswjs/msw/commit/0f87d4695dbd90ca661b6f42c508acf846bf5f51) · 라이선스 [MIT](https://github.com/mswjs/msw/blob/0f87d4695dbd90ca661b6f42c508acf846bf5f51/LICENSE.md).
- star/fork 18,370/655. HEAD 활동 2026-11-26 · chore(release): v3.0.8.
- [공식 npm 배포](https://registry.npmjs.org/msw/latest) `msw@3.0.8` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `msw@3.0.8`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 브라우저 또는 Node의 시험 환경, 브라우저 worker 파일 범위 확인입니다.
- **기능·비용·인증·권한** 공개 패키지의 시험용 요청 대역, 실제 서버 권한을 대체하지 않음 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Storybook

UI 카탈로그. 기존 빌드 통합과 공식 초기화 대상을 확인합니다.

- [공식 문서](https://github.com/storybookjs/storybook/blob/6691118ee5349e63941c2885a76bb9ec1bfdb459/README.md) · [기준 commit](https://github.com/storybookjs/storybook/commit/6691118ee5349e63941c2885a76bb9ec1bfdb459) · 라이선스 [MIT](https://github.com/storybookjs/storybook/blob/6691118ee5349e63941c2885a76bb9ec1bfdb459/LICENSE).
- star/fork 91,855/10,597. HEAD 활동 2026-12-02 · Merge pull request #36152 from storybookjs/kasper/tools-docs-no-index.
- [공식 npm 배포](https://registry.npmjs.org/storybook/latest) `storybook@11.0.1` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 Storybook CLI 초기화 및 기존 프레임워크 통합 위치를 확인합니다. 대상은 지원하는 UI 프레임워크 프로젝트, 초기화·빌드 위치 확인입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 컴포넌트 개발, 선택 호스팅 계정과 요금 별도 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## axe-core

접근성 검사. 일반 개발 도구의 MPL-2.0 조건을 검토합니다.

- [공식 문서](https://github.com/dequelabs/axe-core/blob/b1f3ffcbcbb229a1d25d3a1e00c43b3dc0a08d9f/README.md) · [기준 commit](https://github.com/dequelabs/axe-core/commit/b1f3ffcbcbb229a1d25d3a1e00c43b3dc0a08d9f) · 라이선스 [MPL-2.0](https://github.com/dequelabs/axe-core/blob/b1f3ffcbcbb229a1d25d3a1e00c43b3dc0a08d9f/LICENSE).
- star/fork 7,957/1,018. HEAD 활동 2026-12-02 · feat(dom.queryDom): add dom.queryDom and deprecate utils.querySelectorAll and utils.querySelectorAll.
- [공식 npm 배포](https://registry.npmjs.org/axe-core/latest) `axe-core@4.14.1` (MPL-2.0). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `axe-core@4.14.1`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 지원하는 브라우저의 프로젝트 검사 환경입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 검사, 상용 Deque 서비스의 조건은 별개 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Tailscale

클라이언트 BSD-3-Clause. [Serve](https://tailscale.com/docs/features/tailscale-serve)의 tailnet·HTTPS와 [요금제](https://tailscale.com/pricing)는 별도입니다. 호스트 공식 설치와 계정 승인이 필요하며 Funnel 공개 권한은 따로 확인합니다.

- [공식 문서](https://github.com/tailscale/tailscale/blob/e3ddebe50c7b40ca517d8c9ee51d0007c3bb3cd3/README.md) · [기준 commit](https://github.com/tailscale/tailscale/commit/e3ddebe50c7b40ca517d8c9ee51d0007c3bb3cd3) · 라이선스 [BSD-3-Clause](https://github.com/tailscale/tailscale/blob/e3ddebe50c7b40ca517d8c9ee51d0007c3bb3cd3/LICENSE).
- star/fork 40,095/3,615. HEAD 활동 2026-12-02 · tstest/integration: fail tests when tailscaled logs an [unexpected] line.
- **설치·위치·호스트** OS의 공식 Tailscale 클라이언트 설치를 사용합니다. 서비스 호스트와 승인된 접속 기기의 실제 클라이언트·tailnet 범위를 확인합니다.
- **기능·비용·인증·권한** Serve는 tailnet 멤버·권한과 HTTPS, 요금제의 조건을 확인합니다. Funnel 공개와 인증은 별도 승인입니다. 클라이언트 소스 라이선스로 서비스 요금이나 공개 권한을 추정하지 않습니다.
- **확인 수준** 고정 공식 문서 읽기. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.
