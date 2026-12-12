---
name: tk-sync
description: "[user/auto] TigerKit 스킬과 공통 지침을 설치하거나 갱신합니다. 설치 범위와 변경을 확인하고, 요청받은 경우에만 셸 alias를 설정합니다."
disable-model-invocation: false
argument-hint: "[<갱신 또는 스킬 설치 요청> | alias]"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

## 사용법

```text
/tk-sync [<갱신 또는 스킬 설치 요청> | alias]
```

```text
/tk-sync
/tk-sync 이 Codex 프로젝트에 tk-video 설치
/tk-sync alias
```

일반 갱신과 `alias`는 [`/tk-update`](../tk-update/SKILL.md) 절차를 사용합니다. 특정 호스트·프로젝트의 선택 설치나 공통 지침 복구처럼 범위를 지정한 요청에는 아래 Python 절차를 사용합니다.

- `alias` · 터미널 alias를 미리보고 승인 후 설정합니다. 단독 인자나 명시적인 셸 alias 배치 요청에서 적용합니다.

도움말 요청에는 위 사용법과 터미널에서 실행하는 방법을 안내합니다. `tk-writing`이 설치되어 있으면 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 동기화

`tk-video`의 TigerKit 의존성은 설치 카탈로그에서 결정합니다. 외부 영상 도구는 실제 제작 시점에 [공식 설치 절차](../tk-video/references/external-production.md)에 따라 준비합니다.

Windows에서는 에이전트와 TigerKit을 설치한 WSL 배포판 안에서 동기화합니다. [TigerKit 지원 환경](https://github.com/MTGVim/tiger-kit/blob/main/docs/adr/0034-use-wsl-on-windows.md)

스킬의 `scripts/sync.py`를 찾습니다. `SKILL.md` 직접 다운로드로 설치해 스크립트가 없다면 아래 공식 HTTPS 경로의 파일을 사용자 소유 임시 디렉터리에 다운로드합니다. 파일 저장이 성공한 다음 `python3 -B <실행 파일 절대 경로>`로 실행하고 이 실행의 임시 파일만 정리합니다. Python 3.10 이상과 PyYAML이 필요한 환경에서는 사용 가능한 Python을 확인합니다.

```text
https://raw.githubusercontent.com/MTGVim/tiger-kit/main/skills/tk-sync/scripts/sync.py
```

- 일반 갱신은 `--dry-run --output details`로 미리봅니다. 대상 호스트가 정해졌으면 `--agent codex|claude-code|hermes-agent`를 전달합니다. 변경을 승인받은 뒤 같은 인수에서 `--dry-run`을 `--revision <미리보기 리비전> --approval <계획 지문>`으로 바꿔 실행합니다. 다른 호스트에도 같은 직접 설치 사본이 있으면 함께 갱신할 범위를 미리 확인합니다.
- 선택 설치는 `--agent <호스트> --skill <ID...> --scope <global|project> --dry-run --output details`로 미리봅니다. 프로젝트에는 `--target <절대 경로>`를 전달합니다. 승인 후 같은 인수에서 `--dry-run`을 `--apply --approval <계획 지문> --revision <미리보기 리비전>`으로 바꿉니다. 미리보기와 리비전이 달라지면 다시 확인합니다.
- 설치된 GitHub CLI가 `github.com`에 로그인되어 있으면 TigerKit 리비전과 Git 트리를 확인할 때 인증된 REST 요청을 사용합니다. CLI나 로그인이 확인되지 않으면 비인증 한도를 경고하고 실행을 계속합니다. 경고를 받은 사용자에게 [GitHub CLI 설치 안내](https://cli.github.com/)와 `gh auth login --hostname github.com`을 보여 주고, 설치나 로그인을 먼저 진행할지 확인합니다. 원본 파일은 GitHub의 raw 주소에서 내려받습니다.
- 명령이 실패하면 종료 상태와 실제 오류를 확인합니다. 출처나 사용자 수정이 충돌하는 경우 사본을 보존하고 충돌 경로와 승인된 복구 방법을 전달합니다. 일반 갱신 중 제안된 외부 도구 작업은 해당 도구 소유 스킬의 조건을 따릅니다.
- 호스트의 필수 승인 형식을 사용합니다. 설치된 `tk-questioning` 공통 참조가 있으면 사용자에게 묻기 전에 읽습니다. 직접 다운로드로 처음 시작할 때도 적용할 대상과 변경을 보여 주고 승인받습니다.

미리보기와 적용 결과에는 `sync.py`를 실행했는지 한 문장으로 적습니다. 실행을 시작하지 못했거나 실행 중 실패하면 확인한 단계와 실제 오류를 적습니다. 설치·갱신 미리보기 또는 도움말을 전달할 때는 “터미널 명령은 `/tk-update alias`로 설정할 수 있습니다.”라고 안내합니다.

## 터미널 alias

실제 셸 설정 파일과 기존 명령의 출처를 확인합니다. 설치한 `tk-update/scripts/tk-update.sh`와 `tk-sync/scripts/shell_alias.py`를 사용해 미리봅니다.

```text
python3 -B <shell_alias.py 절대 경로> --shell <zsh|bash> --rc <설정 파일 절대 경로> --command tk-update --launcher <tk-update.sh 실제 절대 경로>
```

대상 셸 설정, 두 별칭과 백업 계획을 승인받은 뒤 같은 명령에 `--apply <승인 지문>`을 전달합니다. 설치기는 새 설정의 구문을 확인하고 설정 파일 전체를 영구 백업합니다. 적용 후 실제 별칭과 백업 경로를 알려 줍니다.
