# 게임 개발

게임 프로젝트에만 읽습니다. 기획·UI·밸런싱·플레이테스트·엔진 요구를 구별하고 2D는 DOM/CSS부터 검토합니다.

2026-12-03 KST에 조회했습니다. 수치는 GitHub star/fork, 활동은 기본 브랜치 HEAD 시각(UTC)과 제목입니다. 공식 README·라이선스·해당 npm 배포 메타데이터를 확인했습니다. 개별 항목에서 확인한 조건 외에 실제 호스트 로드와 실행, 기능별 비용·권한·인증은 미검증입니다. 설치 대상은 [선택 기준](../selection-policy.md)에 따라 다시 고정합니다.

## Awesome Gamedev Agent Skills

README에서 npx skills add와 Codex·Claude Code 지원을 확인했습니다. 장르·UI·엔진·테스트에서 필요한 개별 SKILL.md만 고정·vet합니다. 번들 라우터와 스폰서 API는 채택 범위 밖입니다.

- [공식 문서](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/blob/93d39af1870675611f2542b4aa417cd42b2314a0/README.md) · [기준 commit](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/commit/93d39af1870675611f2542b4aa417cd42b2314a0) · 라이선스 [Apache-2.0](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/blob/93d39af1870675611f2542b4aa417cd42b2314a0/LICENSE).
- star/fork 12,893/1,362. HEAD 활동 2026-11-30 · Merge pull request #72 from gamedev-skills/abhishek/refresh-docs-router-versions.

<a id="godogen"></a>
## Godogen

README의 npx skills add 및 프로젝트 .agents/skills의 Codex 경로를 확인했습니다. 엔진 가이드와 asset-gen을 구분합니다. 유료 제공자 API 경로는 보류하고 무료 로컬 3D·음성·사운드의 NVIDIA GPU와 모델 조건을 따로 확인합니다. [Codex 생성 대안](asset-and-audio.md#codex-image-route)은 문서상 후보입니다.

- [공식 문서](https://github.com/htdt/godogen/blob/07eaa1d11e82dc15bfdee1fcda994ec09cb6d965/README.md) · [기준 commit](https://github.com/htdt/godogen/commit/07eaa1d11e82dc15bfdee1fcda994ec09cb6d965) · 라이선스 [MIT](https://github.com/htdt/godogen/blob/07eaa1d11e82dc15bfdee1fcda994ec09cb6d965/LICENSE.md).
- star/fork 7,485/691. HEAD 활동 2026-11-21 · asset-gen: Gemini calls use API v1beta.

## Three.js Game Skills

README는 Codex·Claude Code·Antigravity 및 전역 설치 예시를 안내합니다. 필요한 가이드와 외부 키 없는 프로젝트 경로를 확인할 때까지 보류합니다. HEAD는 실제 외부 API 통합 변경으로 이전의 활동 부족 판단을 그대로 적용할 근거가 아닙니다.

- [공식 문서](https://github.com/majidmanzarpour/threejs-game-skills/blob/8cbda8bbfeb9b47b4c683bc32edb9bf04e3e16e2/README.md) · [기준 commit](https://github.com/majidmanzarpour/threejs-game-skills/commit/8cbda8bbfeb9b47b4c683bc32edb9bf04e3e16e2) · 라이선스 [MIT](https://github.com/majidmanzarpour/threejs-game-skills/blob/8cbda8bbfeb9b47b4c683bc32edb9bf04e3e16e2/LICENSE).
- star/fork 3,331/345. HEAD 활동 2026-11-27 · Update Tripo, Gemini Image, and ElevenLabs integrations to current 2026 APIs.

## OpenGame

보류. README는 npm 독립 앱과 모델·이미지 제공자 설정을 안내합니다. Codex 스킬 설치 후보에서 제외하며 유료 키와 호스팅 조건은 별개입니다.

- [공식 문서](https://github.com/leigest519/OpenGame/blob/c9bea37786af524bf3bbe802f2b67d23816fa5c0/README.md) · [기준 commit](https://github.com/leigest519/OpenGame/commit/c9bea37786af524bf3bbe802f2b67d23816fa5c0) · 라이선스 [Apache-2.0](https://github.com/leigest519/OpenGame/blob/c9bea37786af524bf3bbe802f2b67d23816fa5c0/LICENSE).
- star/fork 3,509/488. HEAD 활동 2026-09-03 · Update project page link in README.

## Phaser

게임 루프·입력·씬이 요구될 때 PixiJS와 비교합니다.

- [공식 문서](https://github.com/phaserjs/phaser/blob/0b1f27c2e65607534674d99ee4e46406e450e9e1/README.md) · [기준 commit](https://github.com/phaserjs/phaser/commit/0b1f27c2e65607534674d99ee4e46406e450e9e1) · 라이선스 [MIT](https://github.com/phaserjs/phaser/blob/0b1f27c2e65607534674d99ee4e46406e450e9e1/LICENSE.md).
- star/fork 40,865/7,207. HEAD 활동 2026-12-02 · Updated the 4.3 Change Log with the Group.get performance results, and #7127.
- [공식 npm 배포](https://registry.npmjs.org/phaser/latest) `phaser@4.2.1` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.

## PixiJS

2D 렌더링 요구가 있을 때. 게임 규칙과 UI를 별도로 구현할 비용을 고려합니다.

- [공식 문서](https://github.com/pixijs/pixijs/blob/5e6694b9b23ba16d0449d3a7a2ff053d8ed9aaa5/README.md) · [기준 commit](https://github.com/pixijs/pixijs/commit/5e6694b9b23ba16d0449d3a7a2ff053d8ed9aaa5) · 라이선스 [MIT](https://github.com/pixijs/pixijs/blob/5e6694b9b23ba16d0449d3a7a2ff053d8ed9aaa5/LICENSE).
- star/fork 48,986/5,195. HEAD 활동 2026-11-30 · chore(skills): the sync replaces only this repo's skill folders (#12389).
- [공식 npm 배포](https://registry.npmjs.org/pixi.js/latest) `pixi.js@8.23.0` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
