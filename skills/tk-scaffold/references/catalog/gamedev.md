# 게임 개발

게임 프로젝트에만 읽습니다. 기획·UI·밸런싱·플레이테스트·엔진 요구를 구별하고 2D는 DOM/CSS부터 검토합니다.

Phaser나 PixiJS를 쓰는 프로젝트에 물리 시뮬레이션이 필요하면 [물리 선택](motion-and-3d.md#physics-selection)을 읽습니다.

2026-12-03 KST에 조회했습니다. 수치는 GitHub star/fork, 활동은 기본 브랜치 HEAD 시각(UTC)과 제목입니다. 공식 README·라이선스·해당 npm 배포 메타데이터를 확인했습니다. 개별 항목에서 확인한 조건 외에 실제 호스트 로드와 실행, 기능별 비용·권한·인증은 미검증입니다. 설치 대상은 [선택 기준](../selection-policy.md)에 따라 다시 고정합니다.

## Awesome Gamedev Agent Skills

README에서 npx skills add와 Codex·Claude Code 지원을 확인했습니다. 장르·UI·엔진·테스트에서 필요한 개별 SKILL.md만 고정·vet합니다. 번들 라우터와 스폰서 API는 채택 범위 밖입니다.

- **대체재와 선택 조건** 엔진 공식 문서와 설치된 전문 스킬. 선택한 엔진·장르·과업 범위를 기존에 설치된 도구가 충족하면 재사용합니다. 번들 중 필요한 개별 역할만 검증합니다.
- [공식 문서](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/blob/93d39af1870675611f2542b4aa417cd42b2314a0/README.md) · [기준 commit](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/commit/93d39af1870675611f2542b4aa417cd42b2314a0) · 라이선스 [Apache-2.0](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/blob/93d39af1870675611f2542b4aa417cd42b2314a0/LICENSE).
- star/fork 12,893/1,362. HEAD 활동 2026-11-30 · Merge pull request #72 from gamedev-skills/abhishek/refresh-docs-router-versions.

- **설치·위치·호스트** 공식 npx skills add의 대상 프로젝트·호스트와 선택할 개별 SKILL.md를 확인합니다. README는 Codex·Claude Code 등을 지원한다고 명시합니다. 설치기가 선택한 정확한 출력 경로는 호스트 설정에서 확인합니다.
- **기능·비용·인증·권한** 공개 가이드의 관련 역할만 읽습니다. 선택한 엔진·테스트 도구의 설치·실행 권한 및 스폰서 API 계정은 별개입니다. 모든 스킬의 무료 실행을 보장하지 않습니다.
- **확인 수준** 고정 공식 문서 읽기. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

<a id="godogen"></a>
## Godogen

README의 npx skills add 및 프로젝트 .agents/skills의 Codex 경로를 확인했습니다. 엔진 가이드와 asset-gen을 구분합니다. 유료 제공자 API 경로는 보류하고 무료 로컬 3D·음성·사운드의 NVIDIA GPU와 모델 조건을 따로 확인합니다. [Codex 생성 대안](asset-and-audio.md#codex-image-route)은 문서상 후보입니다.

- **대체재와 선택 조건** 엔진 공식 가이드와 [Codex 이미지 대안](asset-and-audio.md#codex-image-route). 엔진 구성은 공식 가이드로 수행하고 승인된 호스트 이미지 도구가 실제로 작동할 때만 에셋을 외부 생성 경로로 넘깁니다. 전체 Godogen 파이프라인의 대체는 미확인입니다.
- [공식 문서](https://github.com/htdt/godogen/blob/07eaa1d11e82dc15bfdee1fcda994ec09cb6d965/README.md) · [기준 commit](https://github.com/htdt/godogen/commit/07eaa1d11e82dc15bfdee1fcda994ec09cb6d965) · 라이선스 [MIT](https://github.com/htdt/godogen/blob/07eaa1d11e82dc15bfdee1fcda994ec09cb6d965/LICENSE.md).
- star/fork 7,485/691. HEAD 활동 2026-11-21 · asset-gen: Gemini calls use API v1beta.
- **설치·위치·호스트** README의 npx skills add htdt/godogen은 Codex·Antigravity의 프로젝트 .agents/skills와 Claude Code 경로를 안내합니다. 고정 엔진 가이드와 asset-gen의 선택 범위를 나눕니다.
- **기능·비용·인증·권한** 엔진 가이드와 로컬 제작, 키·비용이 따르는 asset-gen API를 분리합니다. [고정 API 원문](https://github.com/htdt/godogen/blob/07eaa1d11e82dc15bfdee1fcda994ec09cb6d965/skills/asset-gen/api.md)의 이미지·영상·음성·3D 키 경로는 보류합니다. 로컬 모델의 GPU·라이선스는 따로 확인합니다.
- **확인 수준** 고정 공식 문서 읽기. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Three.js Game Skills

README는 Codex·Claude Code·Antigravity 및 전역 설치 예시를 안내합니다. 필요한 가이드와 외부 키 없는 프로젝트 경로를 확인할 때까지 보류합니다. HEAD는 실제 외부 API 통합 변경으로 이전의 활동 부족 판단을 그대로 적용할 근거가 아닙니다.

- **대체재와 선택 조건** [Three.js](motion-and-3d.md#threejs) 공식 자료와 현재 프로젝트 가이드. 현재 개발자가 로컬 3D 구조와 검증만 필요로 하면 엔진 지침을 사용합니다. 외부 키를 요구하는 아트·음성 경로는 개별 승인과 비용 검토 전 보류합니다.
- [공식 문서](https://github.com/majidmanzarpour/threejs-game-skills/blob/8cbda8bbfeb9b47b4c683bc32edb9bf04e3e16e2/README.md) · [기준 commit](https://github.com/majidmanzarpour/threejs-game-skills/commit/8cbda8bbfeb9b47b4c683bc32edb9bf04e3e16e2) · 라이선스 [MIT](https://github.com/majidmanzarpour/threejs-game-skills/blob/8cbda8bbfeb9b47b4c683bc32edb9bf04e3e16e2/LICENSE).
- star/fork 3,331/345. HEAD 활동 2026-11-27 · Update Tripo, Gemini Image, and ElevenLabs integrations to current 2026 APIs.
- **설치·위치·호스트** README는 Codex·Claude Code·Antigravity의 전역 설치와 install.sh를 안내합니다. Codex 전역 경로는 ~/.agents/skills이며 프로젝트에 한정한 선택 설치 위치는 미확인입니다.
- **기능·비용·인증·권한** 가이드와 VFX·3D·이미지·음성 통합을 나누고 키 없는 가이드만 검증합니다. API가 있는 기능의 권한·비용을 확인하기 전에는 보류합니다.
- **확인 수준** 고정 공식 문서 읽기. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## OpenGame

보류. README는 npm 독립 앱과 모델·이미지 제공자 설정을 안내합니다. Codex 스킬 설치 후보에서 제외하며 유료 키와 호스팅 조건은 별개입니다.

- **대체재와 선택 조건** 현재 Codex 작업 흐름과 [게임 가이드 후보](#awesome-gamedev-agent-skills). 목표가 별도 에이전트 앱 운영이 아니라 기존 Codex 작업 안에서 가이드를 사용하는 것이라면 기존 호스트에 적합한 개별 스킬을 검토합니다.
- [공식 문서](https://github.com/leigest519/OpenGame/blob/c9bea37786af524bf3bbe802f2b67d23816fa5c0/README.md) · [기준 commit](https://github.com/leigest519/OpenGame/commit/c9bea37786af524bf3bbe802f2b67d23816fa5c0) · 라이선스 [Apache-2.0](https://github.com/leigest519/OpenGame/blob/c9bea37786af524bf3bbe802f2b67d23816fa5c0/LICENSE).
- star/fork 3,509/488. HEAD 활동 2026-09-03 · Update project page link in README.
- **설치·위치·호스트** README의 npm 설치 및 앱 실행은 독립 프로젝트 환경에 대한 절차입니다. Codex 스킬 경로는 확인되지 않았습니다.
- **기능·비용·인증·권한** 호스트 앱의 계정·모델과 이미지 제공자 키 설정을 분리합니다. 사용 가능한 로컬/무료 제공자 경로는 미확인입니다.
- **확인 수준** 고정 공식 문서 읽기. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Phaser

게임 루프·입력·씬이 요구될 때 PixiJS와 비교합니다.

- **대체재와 선택 조건** DOM/CSS 또는 [PixiJS](#pixijs). 턴제 UI가 DOM 상태로 충분하면 엔진을 추가하지 않습니다. 자체 게임 루프와 규칙이 있고 렌더링만 필요하면 PixiJS와 비교합니다.
- [공식 문서](https://github.com/phaserjs/phaser/blob/0b1f27c2e65607534674d99ee4e46406e450e9e1/README.md) · [기준 commit](https://github.com/phaserjs/phaser/commit/0b1f27c2e65607534674d99ee4e46406e450e9e1) · 라이선스 [MIT](https://github.com/phaserjs/phaser/blob/0b1f27c2e65607534674d99ee4e46406e450e9e1/LICENSE.md).
- star/fork 40,865/7,207. HEAD 활동 2026-12-02 · Updated the 4.3 Change Log with the Group.get performance results, and #7127.
- [공식 npm 배포](https://registry.npmjs.org/phaser/latest) `phaser@4.2.1` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `phaser@4.2.1`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 브라우저용 게임 프로젝트와 실제 렌더러입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 2D 엔진, 별도 에셋 라이선스와 제공 비용 구분 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## PixiJS

2D 렌더링 요구가 있을 때. 게임 규칙과 UI를 별도로 구현할 비용을 고려합니다.

- **대체재와 선택 조건** DOM/CSS 또는 [Phaser](#phaser). 단순한 보드라면 DOM/CSS로 구성합니다. 렌더뿐 아니라 게임 루프·씬·입력이 한 엔진에서 필요하면 Phaser를 검토합니다.
- [공식 문서](https://github.com/pixijs/pixijs/blob/5e6694b9b23ba16d0449d3a7a2ff053d8ed9aaa5/README.md) · [기준 commit](https://github.com/pixijs/pixijs/commit/5e6694b9b23ba16d0449d3a7a2ff053d8ed9aaa5) · 라이선스 [MIT](https://github.com/pixijs/pixijs/blob/5e6694b9b23ba16d0449d3a7a2ff053d8ed9aaa5/LICENSE).
- star/fork 48,986/5,195. HEAD 활동 2026-11-30 · chore(skills): the sync replaces only this repo's skill folders (#12389).
- [공식 npm 배포](https://registry.npmjs.org/pixi.js/latest) `pixi.js@8.23.0` (MIT). 설치는 현재 프로젝트 패키지 관리자에서 정확한 버전을 선택합니다.
- **설치·위치·호스트** 공식 배포 `pixi.js@8.23.0`를 해당 프로젝트 패키지 관리자에서 고정해 설치합니다. 대상은 브라우저 2D 렌더링 프로젝트, 기기의 GPU 지원입니다.
- **기능·비용·인증·권한** 공개 패키지의 로컬 렌더링, 외부 게임 서비스는 별도 범위를 검토했습니다. 선택 외부 서비스·인증 요구는 실제 구성에서 별도 확인합니다.
- **확인 수준** 고정 공식 문서와 npm 배포 메타데이터 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.
