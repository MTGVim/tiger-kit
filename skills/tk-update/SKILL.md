---
name: tk-update
description: "TigerKit과 공통 사용자 지침, 설치된 외부 도구를 갱신합니다. full로 호출하면 타사 전역 스킬과 패키지 관리자도 갱신하고 사용자 갱신 스크립트를 실행합니다."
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

- 인자 없이 호출하면 TigerKit을 갱신하고 공통 사용자 지침을 등록하거나 갱신합니다. uv로 설치한 `tiger-audio`도 함께 갱신합니다. 외부 도구의 최신 버전을 매번 조회하고, 설치된 제작·검증 도구와 GitHub 도구는 호환성 검사를 통과하면 자동으로 갱신합니다. `full`은 설치된 타사 전역 스킬과 도구도 갱신합니다. `force`는 같은 리비전의 TigerKit 재설치, `dry-run`은 실행할 명령과 지침 대상 확인입니다.
- `alias`는 터미널에서 같은 스크립트를 호출하는 별칭을 설정합니다.

## 실행

처음 설치할 때는 [TigerKit 설치 안내](https://github.com/MTGVim/tiger-kit#설치)의 `npx skills@latest add`를 사용합니다. 이 스킬과 터미널 별칭은 설치된 `scripts/tk-update.sh`를 Bash로 실행합니다. 스킬 인자 `full`, `force`, `dry-run`은 각각 `--full`, `--force`, `--dry-run`으로 전달합니다. Windows에서는 에이전트와 TigerKit을 설치한 WSL 배포판 안에서 실행합니다. [TigerKit 지원 환경](https://github.com/MTGVim/tiger-kit/blob/main/docs/adr/0034-use-wsl-on-windows.md)

```text
NO_COLOR=1 bash <tk-update.sh 절대 경로> [--full | --force | --dry-run]
```

종료 코드와 출력의 실패 줄로 결과를 판정하고, 갱신한 뒤 설치본을 확인할 때는 스크립트의 스킬 확인 결과를 씁니다. 사용자가 단계의 세부 동작을 묻거나 단계가 실패해 원인을 찾을 때만 [갱신 단계의 동작](references/behavior.md)을 읽습니다. 실행 결과에는 백업 경로, 제거 결과, 갱신 실패 항목을 적습니다.

구판 실행 파일로 갱신했을 때 최초 등록 안내가 나오면 갱신된 `tk-update`를 다시 실행합니다. 구판 실행 파일로 `--full`을 실행해 새 버전을 설치했다면, 타사 스킬까지 갱신하려면 같은 명령을 한 번 더 실행합니다.

사용자에게 보내는 마지막 응답은 [종결 카드](../tk-writing/references/delivery.md#closure-card)로 시작합니다. 제목은 TigerKit이 바뀌었으면 `⬆️ TigerKit을 갱신했습니다`, 다른 도구만 바뀌었으면 `⬆️ 도구를 갱신했습니다`, 바뀐 것이 없으면 `⬆️ 이미 최신입니다`, `dry-run`이면 `⬆️ 갱신할 내용을 미리 확인했습니다`, 실패한 단계가 있으면 `⚠️ 갱신 중 N단계가 실패했습니다`입니다. 결과물에는 추가·변경된 스킬을 쓰고 진행 줄은 생략합니다. 별칭을 적용했으면 `⬆️ 터미널 별칭을 설정했습니다`로 씁니다.

## 정리 후보

갱신과 미리보기가 끝날 때 이번 버전이 쓰지 않는 사용자 설정 파일의 값, 파일과 확장이 남아 있으면 위치와 제거 명령을 보여 줍니다. 자동으로 지우지 않으며, 남은 것이 없으면 표시하지 않습니다. 사용자가 승인한 항목만 표시된 명령으로 제거합니다. 설정값은 명령 끝의 키 목록에서 승인받은 키만 남겨 실행합니다.

## 외부 도구의 자동 갱신

ComfyUI 접속 정보만으로 서버를 재설치할 수는 없습니다. 직접 관리하는 서버, 모델 가중치, 별도 외부 스킬과 번들 글꼴은 변경을 알리고 해당 설치 절차를 따릅니다.

외부 도구 검증이 실패하면 도구별 원인과 기존 버전 유지 여부를 알리고 나머지 도구를 계속 확인합니다. TigerKit 수정으로 지원할 수 있으면 `tk-retro`로 상류 회고를 작성할지 제안하고 동의한 뒤에만 작성합니다.

## 사용자 공통 지침

일반 갱신과 `full`은 설치 패키지의 [TK.md](scripts/TK.md)를 구성된 호스트에 적용합니다. 호스트별 위치와 보존 규칙은 [갱신 단계의 동작](references/behavior.md#user-guidance)에 있습니다. 파일을 바꾸기 전에 확인하려면 `/tk-update dry-run`을 실행합니다.

일반 갱신 끝에 `Claude Code 셸 설정`이 나오면 결과를 사용자에게 알립니다. bash에서 사라지는 변수는 이름만 안내하고 필요한 변수를 먼저 옮기도록 권합니다. 추가할 값이 표시된 경우에만 적용을 제안합니다. `dry-run`은 사용자 셸을 시작하지 않고 정리 후보만 표시합니다. 승인받으면 기존 설정을 보존하며 표시된 값을 추가하고, 새 세션의 Bash 도구에서 `echo $BASH_VERSION`으로 적용을 확인합니다.

지침 파일의 사용자 글, `TIGERKIT_ROUTE_MODE_BEGIN/END` 구역과 호스트 티어 프로필은 보존합니다. 위임 규칙과 호스트 티어 프로필의 신규 설정·변경은 `/tk-route recommend`의 승인된 호스트 적용 절차를 따릅니다.

## 터미널 별칭

설치된 `scripts/shell_alias.py`와 `scripts/tk-update.sh`의 실제 경로를 사용해 셸 변경을 미리봅니다.

```text
python3 -B <shell_alias.py 절대 경로> --shell <zsh|bash> --rc <설정 파일 절대 경로> --launcher <tk-update.sh 절대 경로>
```

대상 셸 설정과 백업 계획을 승인받은 뒤 `--apply <승인 지문>`으로 적용합니다. 설치기는 구문을 검사하고 기존 셸 설정을 백업합니다. 기존 TigerKit 관리 구역은 새 `tk-update` 별칭으로 교체합니다.
