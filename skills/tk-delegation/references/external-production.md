# 외부 도구 검토와 독립 제작 세션

메인 세션은 외부 스킬을 로드하지 않고 공식 원문을 읽어 [제작 조건](../../tk-questioning/references/questions.md#backend-frontier)을 먼저 정합니다. 기획과 질문은 메인 세션이 맡습니다. 설치본 검증을 위한 준비와 승인된 본 제작을 구분합니다.

[외부 도구의 검토와 설치 승인](../../tk-skill-vet/references/workflow.md#review-and-approval)을 적용한 뒤, 승인된 외부 제작 도구를 이 작업공간에서 준비합니다.

<a id="independent-production"></a>
## 작업공간 설치와 실행

1. 제작 세션에는 운영체제의 임시 디렉터리 생성 도구로 작업별 비공개 디렉터리를 할당합니다. 검토용 원본과 제작 디렉터리는 분리하고, 제작 디렉터리는 사용자 저장소, 다른 작업의 디렉터리, 메인 세션의 스킬 탐색 경로 밖에 둡니다. 소유권과 실제 경로를 확인하고 호스트에 필요하면 새 Git 저장소를 초기화합니다. 호출한 업무가 원래 저장소에 근거를 남길 때는 [상태 경로와 쓰기 잠금](../../tk-ask-repo/references/repository/references/worktree-state.md)을 적용합니다.
2. 선택한 패키지와 검토·승인된 필수 의존성만 아래 프로젝트 경로에 설치합니다. Baoyu와 Motionmaxxing은 [검증한 캐시 트리](../../tk-skill-vet/references/external-skill-cache.md)로 프로젝트 링크를 연결합니다. 호스트의 링크 로딩과 작업 코드의 공유 캐시 쓰기 격리가 확인되면 링크를 사용하고, 확인되지 않으면 동일한 파일과 모드의 작업별 사본을 사용합니다. 실제 설치본을 원본과 대조합니다. 패키지 설치기나 런타임은 다운로드한 코드·의존성의 출처와 쓰기 범위를 검증한 경우에만 실행합니다. 공용 런타임과 모델은 확인된 사본을 재사용하고, 스킬 탐색에는 프로젝트 단위로 선택한 패키지만 연결합니다.
3. 호스트의 공식 새 세션에서 제작 디렉터리를 시작 위치로 설정합니다. 사용자 정책과 호스트 권한을 유지하고, 제작 세션이 사용자 저장소, 민감한 파일, 작업과 무관한 설정에 접근할 수 없도록 호스트가 실제 적용하는 읽기·쓰기 범위를 확인합니다. 필요한 입력과 출력 디렉터리만 전달하고 [비밀 보호](../../tk-wizard/references/protected-input.md#secret-safe-inspection)를 적용합니다. 일반 작업 브리프, 사용자 원본 또는 자격 정보를 전달하기 앞서, 실제 세션이 의도한 작업 디렉터리와 프로젝트 패키지를 사용하고 메인 세션이 그 설치본을 발견하지 않는지 확인합니다. 같은 이름의 다른 사본을 로드했거나 이를 구분할 수 없으면 중단합니다.
4. 격리된 제작 워커에게 선택한 스킬의 호출 지시, 확정한 요구와 재량 범위, 필요한 입력 사본, 허용한 작업과 반환할 결과·검증 근거를 전달합니다. 설치본의 기능이 기획과 다르거나 미결인 선호가 발견되면 해당 분기의 선택을 메인 세션으로 돌려줍니다. 제작 세션은 결과와 실행 근거를 작업공간의 합의된 출력 디렉터리에 씁니다. 완료 메시지만으로 성공을 판정하지 않습니다. 결과를 회수하기 전에 실제 경로, 일반 파일 여부, 형식·내용과 필요한 제작 근거를 검사합니다. 공유 경로나 원본으로의 링크는 회수하지 않습니다. 호출한 스킬에서 검증과 전달을 마치고 해당 작업이 소유한 임시 자원만 정리합니다.

| 호스트 | 공식 프로젝트 로딩과 새 세션 |
| --- | --- |
| Codex CLI | `<작업공간>/.agents/skills/<ID>/`에 둡니다. 해당 작업공간에서 `codex`를 새로 시작하거나 해당 버전이 지원하는 `codex exec --cd <작업공간> --sandbox workspace-write`를 사용합니다. 실제 로드 경로와 유효한 sandbox 범위를 확인합니다. [스킬 탐색](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills) · [CLI 명령](https://learn.chatgpt.com/docs/developer-commands?surface=cli) |
| Claude Code CLI | `<작업공간>/.claude/skills/<ID>/`에 두고 작업공간 루트에서 `claude`로 새 세션을 시작합니다. 실제 프로젝트 스킬 로딩과 작업공간 신뢰, sandbox의 유효 범위를 확인합니다. [스킬 로딩](https://code.claude.com/docs/en/skills) · [CLI 명령](https://code.claude.com/docs/en/cli-reference) |
| Hermes | 프로젝트 스킬을 지원하는 버전에서 새 Git 루트의 `.hermes/skills/<ID>/`에 둡니다. 공식 `hermes skills trust`에는 신뢰 설정 변경이 따르므로 정확한 루트와 종료 시 `hermes skills untrust`를 승인 범위에 포함합니다. 이 루트의 새 세션에서 프로젝트 출처와 실행 범위를 확인합니다. [프로젝트 로딩과 신뢰](https://hermesagent.com/docs/user-guide/features/skills#project-local-skills) |

설치와 로딩, 접근 범위 또는 새 세션을 확인할 수 없는 호스트에서는 `Blocked`로 남기고 어떤 조건이 해결되지 않았는지 알립니다. 호스트의 일반 서브에이전트 호출, 전역 설치, 상시 스킬 경로 등록으로 대체하지 않습니다.

[Superpowers의 고정 저작 기준](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/writing-skills/SKILL.md)에서 실패 사례를 확인하는 기준을 유지합니다(`keep`). 프로젝트 발견 경로와 실제 권한 확인에 적용합니다(`adapt`). 호스트별 실행기를 새로 만드는 방식은 생략합니다(`omit`).
