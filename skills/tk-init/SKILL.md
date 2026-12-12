---
name: tk-init
description: "[user/auto] TigerKit을 처음 설치하거나 tk-sync 명령의 경로·손상·설치 충돌을 복구할 때 사용합니다. 호스트와 범위를 확인하고 승인된 초기 배포와 이전을 안내합니다."
disable-model-invocation: false
argument-hint: "[<초기 설정 또는 복구 요청>]"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

## 사용법

```text
/tk-init [<초기 설정 또는 복구 요청>]
```

```text
/tk-init Codex 프로젝트에 TigerKit을 설치하고 싶어요
/tk-init tk-sync 명령이 PATH에서 다른 파일을 찾아요
```

호스트의 도움말 인수에는 이 사용법을 표시합니다. 명시 호출은 [공통 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 초기 설정과 복구

1. 설치할 스킬, 호스트, 전역 또는 프로젝트 범위와 실제 경로를 확인합니다. 설치 명령의 존재 여부와 셸에서 선택되는 파일을 확인합니다. 기존 alias·함수나 다른 출처의 실행 파일과 충돌하면 각각의 출처와 사용자 의도를 확인합니다.
2. 명령이 없거나 실행판이 손상됐으면 사용자가 신뢰한 TigerKit Git checkout에서 `python3 -B scripts/tk_sync/install_terminal.py`로 미리봅니다. 신규 설치·교체의 정확한 출처와 목적지를 승인받은 뒤 같은 명령에 `--apply`를 붙입니다. 다른 파일을 교체해야 하면 소유권과 현재 SHA-256을 확인하고 승인 범위에 포함합니다. `tk-sync --help`가 의도한 실행 파일에서 나오는지 확인하고 `tk-sync --dry-run`으로 동작을 확인합니다. PATH나 셸 설정을 바꿀 때는 해당 파일과 변경 범위를 승인받습니다.
3. 선택 설치는 `tk-sync --agent <호스트> --skill <ID...> --scope <global|project> --dry-run --output details`로 확인합니다. 프로젝트를 지정할 때는 `--target <절대 프로젝트 경로>`를 전달합니다. 스킬과 의존성의 대상·변경 범위를 승인받은 뒤 `--dry-run`을 `--apply --approval <미리보기의 approval>`으로 바꿉니다. 사용자 지침이나 호스트 설정의 초기 배포가 필요하면 `tk-sync --agent <호스트> --dry-run --output details`로 일반 갱신 전체를 확인하고 승인된 범위에서 `--dry-run`을 뺍니다. 미해결 충돌은 출력에 근거해 필요한 결정만 요청합니다.
4. 이전 설치에서는 CLI와 새 스킬을 검증한 뒤 신뢰 checkout의 `scripts/skill_dependencies.py retire` 도움말로 보관 계획을 확인합니다. 구 사본 이동은 정확한 후보·지문·범위·백업 위치에 대해 별도로 승인받습니다. 결과와 남은 충돌을 전달합니다.

일상 갱신은 터미널의 `tk-sync`를 사용합니다. 도구·모델이 필요하면 이를 소비하는 스킬의 준비 절차를 사용합니다. CLI 설치와 이전 안내는 신뢰 checkout의 `README.md`, `MIGRATION.md`와 `scripts/tk_sync/usage.md`에서 확인합니다.

## 공통 참조

사용자에게 결정을 묻거나 승인을 요청하기 직전에 [질문 개요](../tk-questioning/references/overview.md)와 [질문 정본](../tk-questioning/references/questions.md)을 읽습니다. 사람이 읽는 글을 작성하거나 수정할 때는 [공통 저작 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 적용합니다. 필요한 설치 자원이 없거나 일치하지 않으면 해당 분기에서 멈추고, 신뢰 checkout의 CLI 부트스트랩을 안내합니다.
