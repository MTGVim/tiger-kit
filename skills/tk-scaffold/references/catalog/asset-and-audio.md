# 에셋과 오디오

2D·3D 에셋이나 효과음을 구성할 때 읽습니다. 게임에서 새 배경음악을 요청하면 프로젝트 문맥을 그대로 사용해 [tk-artifacts](../../../tk-artifacts/SKILL.md)의 제작 흐름에서 [tk-music](../../../tk-music/SKILL.md)을 호출합니다. 보컬이 지정되어 있으면 가사와 보컬 지시를 `lyrics`와 `vocal_description`으로 전달하고, 무보컬 요청은 `lyrics: "[Instrumental]"`로 전달합니다. 기존 음악 파일은 재사용 경로를 따르고, 말하는 대사는 tk-tts를 사용합니다. 엔진 가이드는 [게임 개발](gamedev.md#godogen)에 있습니다.

2026-12-03 KST에 조회했습니다. 수치는 GitHub star/fork, 활동은 기본 브랜치 HEAD 시각(UTC)과 제목입니다. 공식 README·라이선스·해당 npm 배포 메타데이터를 확인했습니다. 개별 항목에서 확인한 조건 외에 실제 호스트 로드와 실행, 기능별 비용·권한·인증은 미검증입니다. 설치 대상은 [선택 기준](../selection-policy.md)에 따라 다시 고정합니다.

## Agent Sprite Forge

README의 Codex 로그인 기반 image_gen과 선택 API, Python 처리 도구를 확인했습니다. 설치 스크립트 host/dest, 백업과 수정을 vet합니다. 이 프로젝트의 구독 생성 실행은 미검증입니다.

- **대체재와 선택 조건** [Codex 이미지 대안](#codex-image-route) 또는 기존 승인된 스프라이트. 정적 2D 에셋만 필요하면 승인된 호스트 이미지 도구와 기존 가공 절차를 비교합니다. 영상이나 시트 자동 변환의 동등 대체는 미확인입니다.
- [공식 문서](https://github.com/0x0funky/agent-sprite-forge/blob/539cdd6646ffd77355a2a2c9ce2fe78326561489/README.md) · [기준 commit](https://github.com/0x0funky/agent-sprite-forge/commit/539cdd6646ffd77355a2a2c9ce2fe78326561489) · 라이선스 [MIT](https://github.com/0x0funky/agent-sprite-forge/blob/539cdd6646ffd77355a2a2c9ce2fe78326561489/LICENSE).
- star/fork 6,318/644. HEAD 활동 2026-12-02 · docs: Antigravity (local CLI) in the five READMEs.
- **설치·위치·호스트** 고정 checkout에서 Python requirements의 대상 환경을 확인하고 공식 `tools/install_skills.py --apply --host codex`를 검토합니다. 설치 소스의 Codex 기본은 사용자 수준 `$CODEX_HOME/skills` 또는 `~/.codex/skills`입니다. 프로젝트에 한정하려면 해당 호스트가 읽는 위치를 확인해 `--dest <경로> --skills <선택>`를 따로 승인받습니다. Claude Code plugin과 Grok 경로는 별개입니다. [공식 설치 소스](https://github.com/0x0funky/agent-sprite-forge/blob/539cdd6646ffd77355a2a2c9ce2fe78326561489/tools/install_skills.py).
- **기능·비용·인증·권한** upstream 자동 선택은 설정된 API 키가 우선입니다. 키 없는 이미지 후보는 로그인한 Codex image_gen, Antigravity, Grok 순입니다. 키 없는 영상 경로는 로그인한 Grok ACP이고 FFmpeg가 필요합니다. 구독 사용량은 무료 보장이 아니며 Codex 로그인만으로 영상이 지원되지는 않습니다. API 전송·요금, 설치기의 백업·수정 권한과 선택 경로를 각각 승인받습니다.
- **확인 수준** 고정 공식 문서 읽기 및 설치 스크립트 정적 확인. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## img2threejs

코드 기반 3D 모델. README는 Codex·Hermes·Claude Code·OpenCode의 native vision/browser와 Node/Git/Python을 설명합니다. 기본 install은 여러 호스트에 링크하므로 범위를 한정할 수 있는지 확인할 때까지 보류합니다.

- **대체재와 선택 조건** 기존 모델링 경로 또는 승인된 모델 재사용. 자동 설치가 호스트 범위를 넘거나 모델 요구가 단순하면 기존 모델·도구를 사용합니다. 이미지에서 3D로 변환하는 동등한 대체는 미확인입니다.
- [공식 문서](https://github.com/img2threejs/img2threejs/blob/0c0c49bc168e648dbaf9c8c080474de0b3a941b6/README.md) · [기준 commit](https://github.com/img2threejs/img2threejs/commit/0c0c49bc168e648dbaf9c8c080474de0b3a941b6) · 라이선스 [Apache-2.0](https://github.com/img2threejs/img2threejs/blob/0c0c49bc168e648dbaf9c8c080474de0b3a941b6/LICENSE).
- star/fork 22,445/1,906. HEAD 활동 2026-11-05 · Merge pull request #187 from img2threejs/release/skill-2.0.1.
- **설치·위치·호스트** README의 npx img2threejs install은 발견한 여러 호스트에 링크합니다. Codex·Hermes·Claude Code·OpenCode와 Node/Git/Python 조건이 안내돼 있습니다. 프로젝트만 쓰는 좁은 설치 명령과 경로는 미확인이어서 보류합니다.
- **기능·비용·인증·권한** 기본 모델 변환은 사용하는 에이전트의 vision/browser와 로컬 파일 실행 권한이 필요합니다. 별도 img2 플러그인·서비스의 계정·키·비용은 선택 기능마다 재확인합니다.
- **확인 수준** 고정 공식 문서 읽기. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

## Earshot

README의 로컬 효과음 툴·스킬 설치 경로를 확인했습니다. 선택 Gemini critique는 제외합니다. Python, 모델·가중치 라이선스, CPU/GPU 의존성과 MCP 범위를 별도 확인합니다.

- **대체재와 선택 조건** 프로젝트의 기존 로컬 오디오 도구 또는 재사용이 허용된 효과음. 프로젝트 Python을 사용할 수 없거나 새 합성이 필요하지 않으면 기존 가공·소재를 확인합니다. 동일한 키 없는 합성·MCP를 제공하는 대체는 미확인입니다.
- [공식 문서](https://github.com/Leonxlnx/earshot/blob/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97/README.md) · [기준 commit](https://github.com/Leonxlnx/earshot/commit/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97) · 라이선스 [MIT](https://github.com/Leonxlnx/earshot/blob/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97/LICENSE).
- star/fork 6,303/459. HEAD 활동 2026-11-20 · release: 1.0.0 (#51).
- **설치·위치·호스트** 공식 README의 pip 설치 경로를 위 commit에 고정한 `pip install 'earshot @ git+https://github.com/Leonxlnx/earshot@7a7f7c5c70d4a763a1eca4b3666af7c77e313f97'`로 프로젝트 Python 환경에 CLI/Python 도구를 넣습니다. 스킬 배포는 npx skills add 또는 Claude의 사용자·프로젝트 skills이고, MCP는 mcp extra 후 등록합니다. README의 `claude mcp add earshot --scope user -e EARSHOT_THREADS=3 -- earshot mcp`와 클라이언트 `.mcp.json` 예시는 각각 다른 쓰기 범위입니다. Codex MCP의 정확한 등록 경로는 미확인입니다.
- **기능·비용·인증·권한** 로컬 효과음 생성의 기본 절차는 별도 생성 API 키나 모델을 요구하지 않습니다. 선택 listen 모델과 그 조건은 별개입니다. MCP는 로컬 서버와 입력·출력 파일 접근 권한을 별도로 승인하고, 선택 Gemini critique는 키를 요구하므로 제외합니다. 모델 가중치 조건과 CPU/GPU 추가 비용은 실제 선택에서 확인합니다.
- **확인 수준** 고정 공식 문서 읽기. 이 고정 후보의 실제 설치·호스트 로드·실행은 미검증입니다.

<a id="codex-image-route"></a>
## Codex 이미지 생성 대안

[OpenAI의 Codex 안내](https://openai.com/index/introducing-the-codex-app/)는 이미지 생성으로 게임 에셋을 만드는 경로를 설명합니다. [고정 Codex 이미지 도구 지침](https://github.com/openai/codex/blob/55c21d760bc85e60726822af8be1303d55dabf37/codex-rs/skills/src/assets/samples/imagegen/SKILL.md)은 내장 image_gen과 별도 키가 필요한 CLI 대안을 구분합니다. 승인된 호스트의 세션에서 도구 로드와 계정 권한을 확인한 뒤 생성 이미지를 필요한 에셋 위치에 전달합니다. [Godogen API 경로](https://github.com/htdt/godogen/blob/07eaa1d11e82dc15bfdee1fcda994ec09cb6d965/skills/asset-gen/api.md)의 키와 비용은 별개입니다. Godogen이나 개별 파이프라인이 내장 도구의 결과를 소비하는지 실제 생성·전달로 확인해야 합니다. 이 조사에서는 두 경로를 연결해 실행하지 않았습니다.
