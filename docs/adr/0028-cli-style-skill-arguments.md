# ADR 0028 · 스킬 인자의 CLI 관례

상태: 채택

## 배경

스킬마다 인자 표기와 해석이 달랐고, 도움말이 필요한 경우 모델이 본문을 요약했습니다. `tk-artifacts template`이 제거되면서 설치본만 있는 환경에서 Design System Playground를 열 수 있는 진입점도 사라졌습니다.

## 결정

사용자가 직접 호출하는 스킬은 Git과 GitHub CLI의 인자 관례를 따릅니다. 동작은 `sync` 같은 하위 명령, 수식어는 `--dry-run` 같은 플래그로 표기합니다. [공통 CLI 인자 규칙](../../skills/tk-writing/references/cli-arguments.md)은 도움말, 오류와 공용 어휘를 정의합니다. 각 설치본의 `## 사용법`은 정확한 구문, 지원하는 동작과 플래그, 사용 예와 권한 범위를 표시합니다. `argument-hint`는 사용법의 구문과 같습니다.

첫 인자가 `--help`, `-h` 또는 `help`이면 사용법을 그대로 출력하고 종료합니다. 알 수 없는 최상위 플래그가 들어오면 오류와 같은 사용법을 출력합니다. 기존 실행 분기와 승인 조건은 계속 각 스킬이 소유합니다.

Design System Playground는 `tk-artifacts` 설치 패키지에 포함합니다. `--playground`는 설치된 페이지를 열고, 기존 `template` 호출은 새 명령을 안내합니다.

## 결과

사용자는 설치본만 있어도 명령 구문과 Playground를 확인할 수 있습니다. 호출을 변경할 때 사용법과 힌트를 함께 갱신하고, 기존 하위 명령이나 플래그를 제거할 때 대체 진입점이나 폐기 안내를 같은 변경에 포함합니다.

[Superpowers의 스킬 작성 지침](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/writing-skills/SKILL.md)에서 발견에 필요한 구문을 짧게 유지한다는 원칙을 유지합니다(`keep`). 테스트 사례는 TigerKit의 도움말·오류·설치 확인에 맞춥니다(`adapt`). 실행기와 저작 절차는 TigerKit의 기존 체계를 따릅니다(`omit`).
