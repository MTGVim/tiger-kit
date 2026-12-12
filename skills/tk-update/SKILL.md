---
name: tk-update
description: "[user/auto] TigerKit과 전역 스킬을 갱신하고, 요청에 따라 패키지 관리자와 사용자 갱신 스크립트를 실행합니다."
argument-hint: "[full | force | dry-run | alias]"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

## 사용법

```text
/tk-update [full | force | dry-run | alias]
```

```text
/tk-update
/tk-update full
/tk-update dry-run
/tk-update alias
```

- 인자 없이 호출하면 TigerKit과 전역 스킬을 갱신합니다. `full`은 설치된 도구의 전체 갱신, `force`는 같은 리비전의 TigerKit 재설치, `dry-run`은 실행할 명령 확인입니다.
- `alias`는 터미널에서 같은 스크립트를 호출하는 별칭을 설정합니다. [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 따릅니다.

처음 설치할 때는 [TigerKit 설치 안내](https://github.com/MTGVim/tiger-kit#설치)의 `npx skills add`를 사용합니다. 이 스킬과 터미널 별칭은 설치된 `scripts/tk-update.sh`를 Bash로 실행합니다. 스킬 인자 `full`, `force`, `dry-run`은 각각 `--full`, `--force`, `--dry-run`으로 전달합니다. 새 리비전의 TigerKit은 전체 스킬을 지정한 세 호스트에 추가하고, 이후 Skills CLI로 설치된 전역 스킬을 갱신합니다. 실행 결과에는 완료와 실패 항목을 적습니다. 폐기된 기존 스킬 사본은 [이전 안내](https://github.com/MTGVim/tiger-kit/blob/main/MIGRATION.md#sync-handoff)에 따라 확인하고 보관합니다.

Windows에서는 에이전트와 TigerKit을 설치한 WSL 배포판 안에서 실행합니다. [TigerKit 지원 환경](https://github.com/MTGVim/tiger-kit/blob/main/docs/adr/0034-use-wsl-on-windows.md)

`--full`은 설치된 Bun, Homebrew, GitHub CLI 확장, Rustup, 전역 npm 패키지를 각 관리자로 갱신합니다. 마지막에 `~/.config/tiger-kit/sync.d/`에서 사용자 소유의 실행 가능한 일반 파일을 파일명 순으로 실행합니다. CodeGraph나 Oh My Zsh를 별도 방식으로 설치한 경우에는 [사용자 갱신 스크립트](references/user-updates.md)를 참고합니다.

미설치 외부 도구는 실제로 사용할 작업의 담당 스킬에서 확인합니다. Open Artifacts도 [등록·조회가 필요할 때](../tk-artifacts/references/library.md) 확인합니다.

## 터미널 별칭

[셸 별칭 설치기](../tk-sync/SKILL.md#터미널-alias)에 `--command tk-update`와 `--launcher <tk-update.sh의 실제 절대 경로>`를 전달해 대상과 백업을 미리봅니다. 해당 범위를 승인받은 뒤 지문으로 적용합니다. 새 `tk-update`와 호환 별칭 `tk-sync`는 같은 Bash 스크립트를 실행합니다.
