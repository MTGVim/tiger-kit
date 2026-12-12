# tk-sync 운영 참고

<a id="terminal-command"></a>
## 스킬과 터미널 실행

[tk-update](../../skills/tk-update/SKILL.md)는 TigerKit 스킬과 관리 설정을 갱신합니다. 선택형 터미널 별칭은 `tk-update`와 호환 별칭 `tk-sync`를 같은 실행 파일로 연결합니다. 외부 도구의 버전 점검은 에이전트에서 `/tk-update third-party`로 요청합니다. 아래 레거시 확장과 등록된 외부 도구 스크립트가 필요한 기존 환경은 설치한 `tk-sync/scripts/sync.py`에 `--legacy-backends`를 명시해 사용합니다. Open Artifacts CLI는 새 명령에서도 등록 및 승인한 갱신 스크립트를 사용합니다.

영상 제작은 `--skill tk-video`로 선택합니다. 의존성에는 한국어 음성, 음악, 효과음과 전달 도구가 포함됩니다. 외부 모델과 Motionmaxxing 패키지는 [영상 제작 시점](../../skills/tk-video/references/external-production.md)에 준비합니다. 일반 동기화에서 기존 `production-skills` 유지보수 스크립트는 `tk-image`가 설치 범위에 있고 스크립트 지문이 승인된 경우에만 실행합니다.

[tk-sync 스킬](../../skills/tk-sync/SKILL.md)을 설치하고 새 세션에서 `/tk-sync`를 엽니다. 스킬과 선택형 alias는 같은 실행 파일을 사용합니다. 승인 인수 없이 실행하면 미리봅니다. 아래의 `tk-sync`는 `python3 -B <설치된 스킬>/scripts/sync.py`로 실행할 수 있습니다. alias가 필요하면 `/tk-sync alias`에서 설정 경로와 기존 파일 백업을 확인합니다.

## 기존 설치 갱신과 선택 설치

터미널 alias는 `--pretty`를 기본으로 사용합니다. 미리보기에서 대상과 변경 사항을 확인한 뒤 표시된 적용 명령을 실행할 수 있습니다.

`tk-sync`는 확인한 TigerKit 리비전과 기존 관리 설치본을 비교하고 갱신합니다. `--dry-run`은 변경 계획만 출력합니다. 승인한 일반 갱신에는 미리보기의 `--revision <SHA> --approval <계획 지문>`을 전달합니다. `--agent`는 `codex`, `claude-code`, `hermes-agent` 중 하나로 제한합니다. 자세한 결과가 필요하면 `--output details`, 요약이 필요하면 `--output summary`를 사용합니다. `--force`는 일반 갱신에서 검증된 관리 사본의 바이트가 같아도 다시 복사하도록 요청합니다.

```sh
tk-sync --agent codex --skill tk-verify --scope global --dry-run --output details
tk-sync --agent codex --skill tk-verify --scope global --apply --approval "$PREVIEW_APPROVAL"
```

`PREVIEW_APPROVAL`에 미리보기의 `approval` 값을 지정합니다. 적용할 때 대상 경로나 설치 목록이 바뀌면 다시 미리봅니다. 선택 설치의 `--target`은 프로젝트 범위에서 기존 프로젝트 디렉터리의 절대 경로를 받습니다. 전역 범위의 대상은 현재 사용자 홈입니다. 프로젝트와 전역 컬렉션의 상대 경로는 Codex가 `.agents/skills`, Claude Code가 `.claude/skills`, Hermes Agent가 `.hermes/skills`입니다. 미리보기에서 실제 목적지, 의존성 전체 목록과 설치·덮어쓰기 후보를 확인한 뒤 승인 범위에 적용합니다. 프로젝트 범위는 현재 홈과 전역 스킬 컬렉션을 보호합니다. 프로젝트의 호스트 설정 디렉터리 아래 `.tigerkit-skill-lock.json`에 설치 출처와 트리 지문을 기록합니다. 갱신할 때 필요한 이전 판본의 트리는 공식 소스에서 대조합니다. `--installed-root`와 `--dry-run`을 같이 쓰는 이전 호출은 지정한 스킬에 해당하는 외부 도구 후보를 읽는 호환 경로입니다.

## 사용자 갱신 자동화

일반 갱신은 해당 도구의 소유 스킬이 선택된 호스트에서 `~/.config/tiger-kit/backends.d/`의 승인된 갱신 스크립트를 실행합니다. 파일의 출처·실행 범위와 현재 SHA-256을 확인해 승인받은 후 `tk-sync --approve-backend-script <파일명> <SHA-256>`으로 승인 기록을 갱신합니다. 이전 갱신 초안의 거절 기록과 `tk-sync --decline-backend-draft <도구 ID> <지문>` 호출은 이전 설치와의 호환용으로 남겨 둡니다. 새 갱신 초안은 생성하지 않습니다. `--full`은 전체 호스트 범위에서 외부 설치 현황을 조사하고 사용자 소유의 실행 가능한 `~/.config/tiger-kit/sync.d/` 확장을 실행합니다. `--full --dry-run`은 실행 후보를 보여 줍니다. 상세 출력에서 건너뛸 파일과 이유를 확인합니다. 같은 도구에 승인된 백엔드 갱신과 `sync.d` 파일이 있으면 승인된 백엔드 갱신을 사용합니다. 새 제작 도구와 모델은 사용할 때 담당 스킬에서 준비합니다.

<a id="user-guidance"></a>
## 사용자 공통 지침

일반 갱신 전에 `--dry-run --output details`로 지침 대상 파일과 Codex 프로필 갱신 후보를 확인합니다. 선택 설치 명령은 스킬과 의존성을 적용합니다. Claude Code 관리 영역은 `@TK.md`를 포함하고 Codex는 활성 사용자 지침에 [TK.md](TK.md) 관리 영역을 둡니다. Hermes의 전역 지침 로딩은 미확인 상태입니다. 마커가 겹치거나 깨졌다면 해당 호스트의 파일과 출력 경로를 확인합니다. 복구 전에 출력에 표시된 백업과 현재 파일을 비교해 이후에 추가된 사용자 지침을 확인합니다. 새 세션에서 실제 지침 로딩을 확인합니다.

<a id="upgrade-and-retirement"></a>
## 업그레이드 계획과 구 사본 보관

승인된 신뢰 checkout에서 `python3 -B scripts/skill_dependencies.py plan --help`, `check --help`, `retire --help`로 기존 도우미의 인수를 확인합니다. `plan --upgrade`는 `--root`와 `--source`에 같은 깨끗한 Git checkout을 받습니다. 설치를 적용한 뒤 같은 checkout을 지정한 `check --root`로 설치 사본과 전체 의존성의 파일을 확인합니다.

`retire`에 같은 호스트·범위와 [폐기 목록](retired-skills.json)의 ID, 필요한 `--replacement`, 같은 파일시스템에서 스킬 탐색 범위 밖에 있는 `--backup`을 지정해 `--preview`를 실행합니다. 대체 ID가 있으면 실행 중인 도우미와 같은 Git checkout을 `--root`로 지정합니다. 미리보기의 출처·후보와 대체 지문·남은 소비자·백업 위치를 확인한 뒤 별도로 승인받습니다. 승인한 범위의 `--preview`를 `--approval <미리보기 지문>`으로 바꿔 적용합니다. `preserved`에 남은 사본과 일부 이동 실패는 출력에 적힌 원래 경로와 백업을 비교합니다. 복구 시 승인을 받은 뒤 백업 사본을 비어 있는 원래 위치에 돌려놓습니다. [현재 이전 순서](../../MIGRATION.md#sync-handoff)
