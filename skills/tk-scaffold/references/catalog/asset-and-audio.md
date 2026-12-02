# 에셋과 오디오

2D·3D 에셋이나 효과음을 구성할 때 읽습니다. 엔진 가이드는 [게임 개발](gamedev.md#godogen)에 있습니다.

2026-12-03 KST에 조회했습니다. 수치는 GitHub star/fork, 활동은 기본 브랜치 HEAD 시각(UTC)과 제목입니다. 공식 README·라이선스·해당 npm 배포 메타데이터를 확인했습니다. 개별 항목에서 확인한 조건 외에 실제 호스트 로드와 실행, 기능별 비용·권한·인증은 미검증입니다. 설치 대상은 [선택 기준](../selection-policy.md)에 따라 다시 고정합니다.

## Agent Sprite Forge

README의 Codex 로그인 기반 image_gen과 선택 API, Python 처리 도구를 확인했습니다. 설치 스크립트 host/dest, 백업과 수정을 vet합니다. 이 프로젝트의 구독 생성 실행은 미검증입니다.

- [공식 문서](https://github.com/0x0funky/agent-sprite-forge/blob/539cdd6646ffd77355a2a2c9ce2fe78326561489/README.md) · [기준 commit](https://github.com/0x0funky/agent-sprite-forge/commit/539cdd6646ffd77355a2a2c9ce2fe78326561489) · 라이선스 [MIT](https://github.com/0x0funky/agent-sprite-forge/blob/539cdd6646ffd77355a2a2c9ce2fe78326561489/LICENSE).
- star/fork 6,318/644. HEAD 활동 2026-12-02 · docs: Antigravity (local CLI) in the five READMEs.

## img2threejs

코드 기반 3D 모델. README는 Codex·Hermes·Claude Code·OpenCode의 native vision/browser와 Node/Git/Python을 설명합니다. 기본 install은 여러 호스트에 링크하므로 범위를 한정할 수 있는지 확인할 때까지 보류합니다.

- [공식 문서](https://github.com/img2threejs/img2threejs/blob/0c0c49bc168e648dbaf9c8c080474de0b3a941b6/README.md) · [기준 commit](https://github.com/img2threejs/img2threejs/commit/0c0c49bc168e648dbaf9c8c080474de0b3a941b6) · 라이선스 [Apache-2.0](https://github.com/img2threejs/img2threejs/blob/0c0c49bc168e648dbaf9c8c080474de0b3a941b6/LICENSE).
- star/fork 22,445/1,906. HEAD 활동 2026-11-05 · Merge pull request #187 from img2threejs/release/skill-2.0.1.

## Earshot

README의 로컬 효과음 툴·스킬 설치 경로를 확인했습니다. 선택 Gemini critique는 제외합니다. Python, 모델·가중치 라이선스, CPU/GPU 의존성과 MCP 범위를 별도 확인합니다.

- [공식 문서](https://github.com/Leonxlnx/earshot/blob/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97/README.md) · [기준 commit](https://github.com/Leonxlnx/earshot/commit/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97) · 라이선스 [MIT](https://github.com/Leonxlnx/earshot/blob/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97/LICENSE).
- star/fork 6,303/459. HEAD 활동 2026-11-20 · release: 1.0.0 (#51).

<a id="codex-image-route"></a>
## Codex 이미지 생성 대안

[OpenAI의 Codex 안내](https://openai.com/index/introducing-the-codex-app/)는 이미지 생성으로 게임 에셋을 만드는 경로를 설명합니다. [고정 Codex 이미지 도구 지침](https://github.com/openai/codex/blob/55c21d760bc85e60726822af8be1303d55dabf37/codex-rs/skills/src/assets/samples/imagegen/SKILL.md)은 내장 image_gen과 별도 키가 필요한 CLI 대안을 구분합니다. 승인된 호스트의 세션에서 도구 로드와 계정 권한을 확인한 뒤 생성 이미지를 필요한 에셋 위치에 전달합니다. [Godogen API 경로](https://github.com/htdt/godogen/blob/07eaa1d11e82dc15bfdee1fcda994ec09cb6d965/skills/asset-gen/api.md)의 키와 비용은 별개입니다. Godogen이나 개별 파이프라인이 내장 도구의 결과를 소비하는지 실제 생성·전달로 확인해야 합니다. 이 조사에서는 두 경로를 연결해 실행하지 않았습니다.
