# 디자인과 UI 레지스트리

UI나 디자인 기반을 구성할 때 읽습니다. 기존 컴포넌트 → Cult UI 후보 → [shadcn/ui](frontend.md#shadcn) → 직접 구현 순으로 비교합니다.

2026-12-03 KST에 조회했습니다. 수치는 GitHub star/fork, 활동은 기본 브랜치 HEAD 시각(UTC)과 제목입니다. 공식 README·라이선스·해당 npm 배포 메타데이터를 확인했습니다. 개별 항목에서 확인한 조건 외에 실제 호스트 로드와 실행, 기능별 비용·권한·인증은 미검증입니다. 설치 대상은 [선택 기준](../selection-policy.md)에 따라 다시 고정합니다.

## Taste Skill

README의 개별 design-taste-frontend와 Codex plugin 설치 경로를 확인했습니다. Node 22+·Chromium 계열 브라우저, 선택 FFmpeg를 확인합니다. marketplace 권한과 설치 위치, 별도 소재·classics 조건을 나누어 검토합니다.

- **대체재와 선택 조건** 프로젝트 디자인 가이드와 기존 컴포넌트. 요청한 화면에 목적과 계층이 같은 선례가 있거나 브라우저·Node 조건을 제공할 수 없으면 프로젝트 가이드로 검토합니다.
- [공식 문서](https://github.com/Leonxlnx/taste-skill/blob/952435f63acece7d2fcb4b4d3c1786c1c43603e0/README.md) · [기준 commit](https://github.com/Leonxlnx/taste-skill/commit/952435f63acece7d2fcb4b4d3c1786c1c43603e0) · 라이선스 [MIT](https://github.com/Leonxlnx/taste-skill/blob/952435f63acece7d2fcb4b4d3c1786c1c43603e0/LICENSE).
- star/fork 124,609/8,436. HEAD 활동 2026-11-26 · Merge pull request #227 from Leonxlnx/cursor/brandpush-sponsor-readme-ab27.
- **설치·위치·호스트** README의 npx skills add에서 design-taste-frontend를 선택하거나 별도 Codex plugin을 사용합니다. 프로젝트와 사용자 범위, marketplace 변경 여부·Node 22+와 Chromium 계열 설치 요구를 확인합니다. 스킬의 실제 설치 위치·로딩은 미확인입니다.
- **기능·비용·인증·권한** 로컬 디자인 확인과 브라우저 작업을 외부 소재·상표·별도 classics 기능에서 분리합니다. 추가 키나 유료 소재는 선택 범위를 확인합니다.
- **확인 수준** 고정 공식 문서 읽기. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Impeccable

README의 npx impeccable install·새 Codex 세션과 API 키 없는 탐지기를 확인했습니다. UI 검수 후보이며 hook·브라우저·설치 대상 범위를 검토합니다.

- **대체재와 선택 조건** 현재 디자인 리뷰와 검증 경로. 설치 위치·hook 범위를 확정할 수 없거나 실제 화면을 수동 검증할 수 있으면 기존 방식으로 먼저 확인합니다.
- [공식 문서](https://github.com/pbakaus/impeccable/blob/4832897cc8393c2000e5f0c6d92b85bb1cd7940a/README.md) · [기준 commit](https://github.com/pbakaus/impeccable/commit/4832897cc8393c2000e5f0c6d92b85bb1cd7940a) · 라이선스 [Apache-2.0](https://github.com/pbakaus/impeccable/blob/4832897cc8393c2000e5f0c6d92b85bb1cd7940a/LICENSE).
- star/fork 120,856/7,279. HEAD 활동 2026-12-02 · Fix: install and update say a sandbox blocked the write instead of "retry" (#1785) (#1791).
- **설치·위치·호스트** README는 npx impeccable install과 호스트 재로드 후 Codex CLI의 명시 호출을 안내합니다. 설치 파일과 hook 경로는 호스트·대상 프로젝트에서 확인합니다.
- **기능·비용·인증·권한** 키 없는 로컬 감지기와 선택한 브라우저·agent hook을 구분합니다. 원격 서비스나 쓰기 범위는 승인 및 별도 확인이 필요합니다.
- **확인 수준** 고정 공식 문서 읽기. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## UI UX Pro Max Basic

README의 Basic과 Premium 구분, uipro init --ai codex를 확인했습니다. CLI 버전·쓰기 위치를 확인한 뒤 Basic의 필요한 기능만 사용합니다. Premium은 제외합니다.

- **대체재와 선택 조건** 기존 디자인 시스템·토큰과 레퍼런스. 팀 기준이 현재 화면 요구를 설명하거나 후보 기능이 Premium에 의존하면 기존 기준을 사용합니다.
- [공식 문서](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/5b829a25718a9156c809403bc09d259ca87e89b7/README.md) · [기준 commit](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/commit/5b829a25718a9156c809403bc09d259ca87e89b7) · 라이선스 [MIT](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/5b829a25718a9156c809403bc09d259ca87e89b7/LICENSE).
- star/fork 157,512/16,598. HEAD 활동 2026-12-02 · docs: add Turkish README translation (#631).
- **설치·위치·호스트** README는 공개 CLI의 uipro init --ai codex를 안내합니다. 프로젝트에서 사용하는 호스트 위치와 생성 파일 범위는 설치 전 확인합니다.
- **기능·비용·인증·권한** Basic 저장소의 로컬 규칙을 선택합니다. Premium 웹 서비스·인증은 제외하고 Basic의 호스트 실행은 별도 검증합니다.
- **확인 수준** 고정 공식 문서 읽기. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Cult UI

README의 shadcn 직접 URL과 레지스트리 경로를 확인했습니다. 토큰과 맞는 무료 컴포넌트만 선택합니다. Pro 소재·템플릿 및 전체 설치는 제외합니다.

- **대체재와 선택 조건** 기존 컴포넌트 또는 [shadcn/ui](frontend.md#shadcn). 기존 토큰에 맞는 구현을 우선합니다. 필요한 Cult UI 항목이 유료이거나 프로젝트 토큰과 맞지 않으면 shadcn 공식 후보와 비교합니다.
- [공식 문서](https://github.com/nolly-studio/cult-ui/blob/d71b1428b811c2779d46ea41b7ef8c9f9c9991c2/README.md) · [기준 commit](https://github.com/nolly-studio/cult-ui/commit/d71b1428b811c2779d46ea41b7ef8c9f9c9991c2) · 라이선스 [MIT](https://github.com/nolly-studio/cult-ui/blob/d71b1428b811c2779d46ea41b7ef8c9f9c9991c2/LICENSE.md).
- star/fork 7,825/426. HEAD 활동 2026-10-29 · Merge pull request #41 from jerynv/fix/texture-button-background-origin.
- **설치·위치·호스트** README의 shadcn add 직접 URL 방식 또는 @cult-ui 레지스트리 선택을 사용합니다. 현재 웹 프로젝트 components.json의 경로 별칭과 출력 파일을 먼저 확인합니다.
- **기능·비용·인증·권한** 선택한 공개 무료 컴포넌트만 사용합니다. Pro 템플릿의 인증과 별도 비용, 외부 소재 라이선스는 해당 기능의 별도 조건입니다.
- **확인 수준** 고정 공식 문서 읽기. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Magic UI

[공식 설치](https://magicui.design/docs/installation)는 shadcn의 개별 무료 컴포넌트를 안내합니다. Pro 인증 레지스트리는 제외합니다.

- **대체재와 선택 조건** 기존 컴포넌트 또는 [Cult UI](#cult-ui). 장식 모션이 과업에 가치가 없으면 기존 컴포넌트를 사용합니다. 토큰과 맞는 다른 무료 레지스트리 요소가 필요할 때 Cult UI를 비교합니다.
- [공식 문서](https://github.com/magicuidesign/magicui/blob/2ef6969696aa8ddea19dbaf9a77536285e318694/README.md) · [기준 commit](https://github.com/magicuidesign/magicui/commit/2ef6969696aa8ddea19dbaf9a77536285e318694) · 라이선스 [MIT](https://github.com/magicuidesign/magicui/blob/2ef6969696aa8ddea19dbaf9a77536285e318694/LICENSE.md).
- star/fork 23,822/1,327. HEAD 활동 2026-12-01 · fix(registry): respect reduced motion in WordRotate, SpinningText and SparklesText (#1111).
- **설치·위치·호스트** 공식 shadcn registry 문서의 개별 add 경로를 사용합니다. React 프로젝트의 components.json 별칭에 출력 위치가 좌우됩니다.
- **기능·비용·인증·권한** 공개 무료 컴포넌트와 Pro 토큰이 필요한 레지스트리를 구분합니다. Pro 인증은 이번 선택에서 제외합니다.
- **확인 수준** 고정 공식 문서 읽기. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Motion Primitives

독립 UI/모션 요소 후보입니다. HEAD는 배포 무시 파일 변경입니다. [공식 문서](https://motion-primitives.com/docs)에서 실제 컴포넌트별 설치·의존성을 확인합니다. 배포 단위는 미확인입니다.

- **대체재와 선택 조건** 기존 CSS 전환 또는 [Motion](motion-and-3d.md#motion). 단순 전환은 CSS로 처리합니다. 개별 레지스트리 항목의 버전이나 라이선스를 확인하지 못했고 조합이 더 필요하면 Motion 무료 패키지를 검토합니다.
- [공식 문서](https://github.com/ibelick/motion-primitives/blob/120f64f6ca60348e251f929e9c81f11ccbe45eda/README.md) · [기준 commit](https://github.com/ibelick/motion-primitives/commit/120f64f6ca60348e251f929e9c81f11ccbe45eda) · 라이선스 [MIT](https://github.com/ibelick/motion-primitives/blob/120f64f6ca60348e251f929e9c81f11ccbe45eda/LICENCE.md).
- star/fork 7,083/325. HEAD 활동 2026-09-28 · fix: remove .vercelignore.
- **설치·위치·호스트** 개별 컴포넌트와 프로젝트 레지스트리 사용은 공식 문서에서 대상 버전을 다시 확인합니다. 고정 README에서 정확한 설치 명령과 생성 위치는 미확인입니다.
- **기능·비용·인증·권한** 저장소 범위의 무료 모션 UI 후보. 배포 단위의 계정·키·유료 경로는 미확인입니다.
- **확인 수준** 고정 공식 문서 읽기. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## 제외와 관찰 후보

React Bits, Animate UI, Aceternity UI, GSAP, Remotion, Theatre.js는 이전 조사에서 제외한 상태를 유지합니다. 정확한 무료 배포 단위의 공식 조건을 다시 확인하기 전에 재채택하지 않습니다. Fancy Components, Animata, SmoothUI, Kokonut UI의 라이선스와 실행은 미검증입니다.
