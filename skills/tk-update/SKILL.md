---
name: tk-update
description: "TigerKit과 전역 스킬, 등록된 공통 사용자 지침을 갱신합니다. 요청에 따라 패키지 관리자와 사용자 갱신 스크립트도 실행합니다."
argument-hint: "[full | force | dry-run | setup-guidance | alias]"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

## 사용법

```text
/tk-update [full | force | dry-run | setup-guidance | alias]
```

```text
/tk-update
/tk-update full
/tk-update dry-run
/tk-update setup-guidance
/tk-update alias
```

- 인자 없이 호출하면 TigerKit, 설치된 전역 스킬과 등록된 공통 사용자 지침을 갱신합니다. `full`은 설치된 도구의 전체 갱신, `force`는 같은 리비전의 TigerKit 재설치, `dry-run`은 실행할 명령 확인입니다.
- `setup-guidance`는 공통 사용자 지침의 최초 등록에 사용합니다.
- `alias`는 터미널에서 같은 스크립트를 호출하는 별칭을 설정합니다. [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 따릅니다.

처음 설치할 때는 [TigerKit 설치 안내](https://github.com/MTGVim/tiger-kit#설치)의 `npx skills add`를 사용합니다. 이 스킬과 터미널 별칭은 설치된 `scripts/tk-update.sh`를 Bash로 실행합니다. 스킬 인자 `full`, `force`, `dry-run`은 각각 `--full`, `--force`, `--dry-run`으로 전달합니다. 새 리비전의 TigerKit은 전체 스킬을 지정한 세 호스트에 추가하고, 이후 Skills CLI로 설치된 전역 스킬을 갱신합니다. 전역 스킬 갱신은 표준 입력을 닫고 실행합니다. 실행 결과에는 완료와 실패 항목을 적습니다. 폐기된 기존 스킬 사본은 [이전 안내](https://github.com/MTGVim/tiger-kit/blob/main/MIGRATION.md#sync-handoff)에 따라 확인하고 보관합니다.

Windows에서는 에이전트와 TigerKit을 설치한 WSL 배포판 안에서 실행합니다. [TigerKit 지원 환경](https://github.com/MTGVim/tiger-kit/blob/main/docs/adr/0034-use-wsl-on-windows.md)

`--full`은 설치된 Bun, Homebrew, GitHub CLI 확장, Rustup, 전역 npm 패키지를 각 관리자로 갱신합니다. 마지막에 `~/.config/tiger-kit/sync.d/`에서 사용자 소유의 실행 가능한 일반 파일을 파일명 순으로 실행합니다. CodeGraph나 Oh My Zsh를 별도 방식으로 설치한 경우에는 [사용자 갱신 스크립트](references/user-updates.md)를 참고합니다.

미설치 외부 도구는 실제로 사용할 작업의 담당 스킬에서 확인합니다. Open Artifacts도 [등록·조회가 필요할 때](../tk-artifacts/references/library.md) 확인합니다.

## 사용자 공통 지침

일반 갱신은 설치 패키지에 포함된 [TK.md](scripts/TK.md)를 기존 관리 구역에 적용합니다. Claude Code는 `CLAUDE.md` 안의 관리된 `@TK.md` 참조와 `TK.md`를 확인합니다. Codex는 현재 활성 사용자 지침 파일의 관리 구역을 갱신합니다. 관리 구역 바깥의 사용자 글은 보존하고 변경하는 기존 파일만 백업합니다. Hermes Agent는 전역 지침 파일을 확인할 수 없어 현재 설정을 보존합니다. Python 3.10 이상을 사용합니다.

공통 지침의 관리 구역은 `TIGERKIT_USER_GUIDANCE_BEGIN/END`입니다. 일반 갱신과 최초 공통 지침 등록은 기존 `TIGERKIT_ROUTE_MODE_BEGIN/END`와 호스트 티어 프로필을 보존합니다. 위임 규칙과 프로필의 신규 설정·변경은 `/tk-route recommend`의 승인된 호스트 적용 절차를 따릅니다.

명시적으로 처음 등록하는 경우에는 `bash <실제 스크립트 경로>/tk-update.sh --setup-guidance --dry-run`으로 변경할 파일과 승인 지문을 확인합니다. 사용자가 계획을 승인하면 `--setup-guidance=<승인 지문>`으로 적용합니다. 대상이나 내용이 바뀌면 다시 미리봅니다. 터미널에서 사용자가 직접 등록할 때는 `tk-update --setup-guidance`를 실행할 수 있습니다.

## 터미널 별칭

설치된 `scripts/shell_alias.py`와 `scripts/tk-update.sh`의 실제 경로를 사용해 셸 변경을 미리봅니다.

```text
python3 -B <shell_alias.py 절대 경로> --shell <zsh|bash> --rc <설정 파일 절대 경로> --launcher <tk-update.sh 절대 경로>
```

대상 셸 설정과 백업 계획을 승인받은 뒤 `--apply <승인 지문>`으로 적용합니다. 설치기는 구문을 검사하고 기존 셸 설정을 백업합니다. 기존 TigerKit 관리 구역은 새 `tk-update` 별칭으로 교체합니다.
