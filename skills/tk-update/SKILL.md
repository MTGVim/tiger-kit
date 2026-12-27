---
name: tk-update
description: "TigerKit, 공통 사용자 지침과 uv로 설치한 tiger-audio를 갱신합니다. full로 호출하면 타사 전역 스킬과 패키지 관리자도 갱신하고 사용자 갱신 스크립트를 실행합니다."
argument-hint: "[full | force | dry-run | alias]"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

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

- 인자 없이 호출하면 TigerKit을 갱신하고 공통 사용자 지침을 등록하거나 갱신합니다. uv로 설치한 `tiger-audio`도 함께 갱신합니다. 외부 도구의 최신 버전을 매번 조회하고, 설치된 픽셀 도구는 검토한 버전으로 호환성 검사를 통과하면 갱신합니다. `full`은 설치된 타사 전역 스킬과 도구도 갱신합니다. `force`는 같은 리비전의 TigerKit 재설치, `dry-run`은 실행할 명령과 지침 대상 확인입니다.
- `alias`는 터미널에서 같은 스크립트를 호출하는 별칭을 설정합니다.

처음 설치할 때는 [TigerKit 설치 안내](https://github.com/MTGVim/tiger-kit#설치)의 `npx skills@latest add`를 사용합니다. 이 스킬과 터미널 별칭은 설치된 `scripts/tk-update.sh`를 Bash로 실행합니다. 스킬 인자 `full`, `force`, `dry-run`은 각각 `--full`, `--force`, `--dry-run`으로 전달합니다. 새 리비전의 TigerKit은 전체 스킬을 지정한 세 호스트에 추가합니다. 이후 Skills CLI가 설치본을 확인하는 범위는 기본 실행에서 TigerKit 저장소이고, `full`에서는 모든 전역 스킬입니다. Skills CLI가 원본에서 삭제됐다고 보고한 스킬은 설치 장부와 대조한 뒤 자동으로 정리합니다. 설치 사본은 사용자 수정까지 포함해 `$XDG_STATE_HOME/tiger-kit/retired-skills/`(기본 위치 `~/.local/state/tiger-kit/retired-skills/`)에 먼저 백업합니다. 각 백업의 `restore.json`에서 원래 위치를 확인할 수 있습니다. 백업에 실패하거나 설치 대상이 바뀌면 해당 사본을 보존합니다. 기존 음성·음악·효과음 스킬은 해당 설치 위치마다 `tk-audio`가 등록되고 `tiger-audio` 0.0.3 이상을 실행할 수 있을 때 정리합니다. 실행 결과에는 백업 경로, 제거 결과, 갱신 실패 항목을 적습니다.

TigerKit 갱신 화면에는 실행 모드, 단계별 진행·완료 상태, 전역 스킬 갱신 건수와 실패 상세를 표시합니다. `TigerKit 스킬` 단계는 설치 장부를 비교해 추가·변경된 스킬의 이름과 개수를 완료 표시 바로 위에 보여 줍니다. 스킬 확인 단계는 호스트마다 설치된 파일을 설치 장부에 적힌 커밋의 Git 해시와 대조해, 모두 같은지 또는 어느 폴더가 다른지 커밋과 함께 보여 줍니다. 갱신한 뒤 설치본을 확인할 때는 이 결과를 씁니다. 이 단계에서 skills.sh 보안 검사가 재설치를 막으면 설치된 파일을 원본 저장소의 `main`과 직접 대조합니다. 모두 같으면 보안 검사 경고만 표시하고 완료로 처리합니다. 다르거나 대조하지 못하면 실패로 처리합니다. 미리보기에는 실행할 명령을 표시합니다. 상태 색상은 터미널에서 사용하며 `NO_COLOR=1`로 끌 수 있습니다. Skills CLI의 설치 목록과 상세 진행 메시지는 생략합니다. 보안 검사에서 경고가 나오면 표를 한 줄과 상세 링크로 줄입니다.

Windows에서는 에이전트와 TigerKit을 설치한 WSL 배포판 안에서 실행합니다. [TigerKit 지원 환경](https://github.com/MTGVim/tiger-kit/blob/main/docs/adr/0034-use-wsl-on-windows.md)

`--full`은 설치된 Bun, Homebrew, GitHub CLI 확장, Rustup, 전역 npm 패키지를 각 관리자로 갱신합니다. `tk-verify`의 기본 브라우저 도구인 `playwright-cli`도 여기에 들어갑니다. npm 갱신 뒤에는 스킬이 쓰는 npm 도구가 지금 Node의 전역 폴더 밖에서 실행되는지 확인합니다. 밖에 있으면 경로와 버전, 다시 설치할 명령을 보여 주고 자동으로 옮기지는 않습니다. 마지막에 `~/.config/tiger-kit/sync.d/`에서 사용자 소유의 실행 가능한 일반 파일을 파일명 순으로 실행합니다. 앞 단계와 같은 갱신 명령이 든 파일은 이름 옆에 `기본 단계와 겹침`을 표시하고 그대로 실행합니다. CodeGraph나 Oh My Zsh를 별도 방식으로 설치한 경우에는 [사용자 갱신 스크립트](references/user-updates.md)를 참고합니다.

기본 갱신과 `full`은 uv의 도구 목록에 있는 `tiger-audio`만 `uv tool upgrade tiger-audio`로 갱신합니다. `dry-run`은 대상과 명령을 미리 보여 줍니다. 처음 설치하거나 모델을 준비할 때는 [tk-audio](../tk-audio/SKILL.md)를 사용합니다. 다른 방식으로 설치한 CLI는 그 설치 방식으로 갱신합니다.

사용자에게 보내는 마지막 응답은 [종결 카드](../tk-writing/references/delivery.md#closure-card)로 시작합니다. 제목은 TigerKit이 바뀌었으면 `⬆️ TigerKit을 갱신했습니다`, 다른 도구만 바뀌었으면 `⬆️ 도구를 갱신했습니다`, 바뀐 것이 없으면 `⬆️ 이미 최신입니다`, `dry-run`이면 `⬆️ 갱신할 내용을 미리 확인했습니다`, 실패한 단계가 있으면 `⚠️ 갱신 중 N단계가 실패했습니다`입니다. 결과물에는 추가·변경된 스킬을 쓰고 진행 줄은 생략합니다. 별칭을 적용했으면 `⬆️ 터미널 별칭을 설정했습니다`로 씁니다.

## 정리 후보

갱신과 미리보기가 끝날 때 이번 버전이 쓰지 않는 사용자 설정 파일의 값, 파일과 확장이 남아 있으면 위치와 제거 명령을 보여 줍니다. 자동으로 지우지 않으며, 남은 것이 없으면 표시하지 않습니다. 사용자가 승인한 항목만 표시된 명령으로 제거합니다. 설정값은 명령 끝의 키 목록에서 승인받은 키만 남겨 실행합니다.

## 따로 관리하는 도구

미설치 외부 도구는 실제로 사용할 작업의 담당 스킬에서 확인합니다. Open Artifacts도 [등록·조회가 필요할 때](../tk-artifacts/references/library.md#open-artifacts-준비와-복구) 확인합니다. 영상 도구인 Cinetic Studio는 영상 프로젝트마다 고정 커밋을 복사해 쓰므로 `full`에서도 갱신하지 않습니다. 버전은 TigerKit을 갱신할 때 함께 바뀌고 기존 프로젝트의 사본은 그대로 남습니다.

갱신할 때마다 `check_backends.py --all`로 [새 버전](../tk-skill-vet/references/external-tools.md#new-versions)을 조회합니다. 이미 알린 버전은 다시 표시하지 않습니다. 설치된 픽셀 도구는 새 TigerKit이 검토한 커밋으로 별도 사본에서 시험하고 성공하면 자동 전환합니다. 미설치 도구, 직접 관리하는 서버와 모델, 기존 영상 프로젝트는 그대로 둡니다. 조회나 검증이 실패하면 원인을 알리고 해당 도구의 기존 버전을 유지합니다. TigerKit을 수정해 지원할 수 있는 문제라면 `tk-retro`로 상류 회고를 작성할지 제안하고 동의한 경우에만 작성합니다.

새 영상은 Cinetic Studio로 만듭니다. 예전 도구인 ExplainRoo를 npm 전역으로 설치해 두었다면 `full`에서 함께 갱신합니다. 기본 영상 도구를 되돌리는 방법은 [ExplainRoo로 되돌리기](../tk-video/references/explainroo-rollback.md)에 있습니다.

## 사용자 공통 지침

일반 갱신과 `full`은 설치 패키지의 [TK.md](scripts/TK.md)를 구성된 호스트에 적용합니다. 관리 구역이 없으면 등록하고 이미 있으면 갱신합니다. Claude Code는 `CLAUDE.md`에 관리된 `@TK.md` 참조를 두고, Codex는 활성 사용자 지침 파일에 본문을 둡니다. Hermes는 Hermes가 초기화한 로컬 프로필의 `SOUL.md`에 관리 구역을 둡니다. 아직 정체성 파일이 준비되지 않았거나 배포형 또는 삭제된 프로필이면 파일을 보존하고 이유를 표시합니다. 기존 정체성과 사용자 글을 보존하고 변경하는 기존 파일을 백업합니다. Python 3.10 이상을 사용합니다.

터미널 미리보기와 갱신에서 바뀔 파일이 없는 호스트는 한 줄로 표시합니다. 파일이 바뀌면 대상 경로와 백업 결과를 표시합니다.

갱신이나 미리보기 끝에 `Claude Code 셸 설정`이 나오면 그 제안을 사용자에게 알립니다. `dry-run`에서는 알리기만 합니다. 승인받으면 기존 설정을 보존하며 표시된 값을 추가하고, 새 세션의 Bash 도구에서 `echo $BASH_VERSION`으로 적용을 확인합니다.

공통 지침의 관리 구역은 `TIGERKIT_USER_GUIDANCE_BEGIN/END`입니다. 일반 갱신과 최초 공통 지침 등록은 기존 `TIGERKIT_ROUTE_MODE_BEGIN/END`와 호스트 티어 프로필을 보존합니다. 위임 규칙과 프로필의 신규 설정·변경은 `/tk-route recommend`의 승인된 호스트 적용 절차를 따릅니다.

이전 최초 등록 옵션은 일반 갱신에 통합했습니다. 구판 실행 파일로 갱신했을 때 최초 등록 안내가 나오면 갱신된 `tk-update`를 다시 실행합니다. 파일을 바꾸기 전에 확인하려면 `/tk-update dry-run`을 실행합니다. 미리보기는 현재 설치본과 현재 호스트 디렉터리를 기준으로 합니다. 실제 스킬 설치에서 호스트 디렉터리가 생기면 적용 대상이 추가될 수 있습니다.

구판 실행 파일로 `--full`을 실행해 새 버전을 설치했다면, 타사 스킬까지 갱신하려면 같은 명령을 한 번 더 실행합니다.

## 터미널 별칭

설치된 `scripts/shell_alias.py`와 `scripts/tk-update.sh`의 실제 경로를 사용해 셸 변경을 미리봅니다.

```text
python3 -B <shell_alias.py 절대 경로> --shell <zsh|bash> --rc <설정 파일 절대 경로> --launcher <tk-update.sh 절대 경로>
```

대상 셸 설정과 백업 계획을 승인받은 뒤 `--apply <승인 지문>`으로 적용합니다. 설치기는 구문을 검사하고 기존 셸 설정을 백업합니다. 기존 TigerKit 관리 구역은 새 `tk-update` 별칭으로 교체합니다.
