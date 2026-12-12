---
name: tk-update
description: "[user/auto] TigerKit 스킬, 공통 지침과 위임 설정의 변경을 확인하고 승인한 범위에 적용합니다."
argument-hint: "[alias | third-party | <스킬 설치 또는 갱신 요청>]"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

## 사용법

```text
/tk-update [alias | third-party | <스킬 설치 또는 갱신 요청>]
```

설치한 TigerKit 스킬과 공통 지침을 갱신하거나 필요한 TigerKit 스킬과 의존성을 추가합니다. 첫 설치는 [TigerKit 설치 안내](https://github.com/MTGVim/tiger-kit#설치)의 `npx skills add`를 사용합니다. `--full`은 전체 카탈로그 설치를 미리봅니다. 기존 선택을 유지하려면 기본 갱신을 사용합니다.

설치된 패키지의 `scripts/update.py`를 찾고 Python 3.10 이상과 PyYAML을 확인합니다. 미리보기는 `python3 -B <update.py 절대 경로> --dry-run --output details`로 실행합니다. 호스트는 `--agent codex|claude-code|hermes-agent`로 지정합니다. 선택 설치는 `--skill <ID...> --scope <global|project>`를 지정하고 프로젝트에는 `--target <절대 경로>`를 추가합니다. 변경을 승인받으면 `--dry-run`을 `--revision <리비전> --approval <계획 지문>`으로 바꾸고, 선택 설치에는 `--apply`를 추가합니다. 폐기된 스킬의 후보가 표시되면 [이전 절차](https://github.com/MTGVim/tiger-kit/blob/main/MIGRATION.md#sync-handoff)로 보관 범위를 확인합니다.

Open Artifacts는 TigerKit 산출물 라이브러리의 백엔드입니다. 등록된 CLI 갱신 스크립트는 미리보기에서 확인하고 승인 범위에서 실행할 수 있습니다. 갱신 후 실제 설치 정보를 확인해 아래 기록에 남깁니다. 플러그인 연결과 공유 런타임은 [Open Artifacts 절차](../tk-artifacts/references/library.md)를 따릅니다.

## 외부 도구 점검

`third-party`는 사용자가 요청한 외부 도구의 설치 상태와 새 버전 후보를 읽기 전용으로 확인합니다. 일반 갱신을 마칠 때 외부 도구도 확인할 수 있다고 한 줄로 안내합니다. [외부 도구 준비와 기록](../tk-skill-vet/references/external-tools.md)에서 설치 기록과 실제 설치를 대조하고 공식 출처를 비교합니다. 결과에는 현재 버전, 확인한 후보와 담당 스킬을 적습니다. 적용 요청을 받으면 담당 스킬의 검토·설치·검증 절차로 이어갑니다.

다른 스킬이 작업에 필요한 도구 하나를 확인해 달라고 요청하면 해당 도구만 조사합니다. 설치가 필요한 경우 얻을 수 있는 기능과 현재 사용 가능한 대안을 보여 주고 선택을 받습니다.

## 터미널 명령

`alias` 요청에는 [기존 별칭 설치기](../tk-sync/SKILL.md#터미널-alias)에 `--command tk-update`와 `--launcher <update.py 절대 경로>`를 전달합니다. 실제 셸 설정과 백업을 미리보고 승인받은 뒤 적용합니다. 터미널에서 `tk-update`와 기존 `tk-sync` alias는 같은 실행 파일을 사용합니다.
