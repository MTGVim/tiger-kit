---
name: tk-groom
description: "에이전트 환경의 기존 스킬·규칙·메모리·훅·플러그인과 런타임을 읽기 전용으로 점검하거나, 별도로 승인된 기계적 정리 작업을 할 때 사용합니다."
disable-model-invocation: false
argument-hint: "[apply] [<감사 범위>]"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-groom [apply] [<감사 범위>]
```

- `<감사 범위>`는 점검할 에이전트, 작업 디렉터리와 스킬·규칙·메모리·훅·플러그인·런타임 범위를 나타냅니다. 생략하면 현재 호스트와 설치 상태를 가볍게 확인합니다.
- `apply`는 확인된 기계적 변경의 적용 분기를 선택합니다. 대상과 백업 범위를 먼저 확인합니다. 요청과 기존 승인에 포함된 가역적 정리는 한 줄로 알리고 진행합니다. 삭제 등 추가 권한이 필요한 항목만 정확한 대상을 보여 주고 승인받습니다.

```text
/tk-groom
/tk-groom Claude Code의 스킬과 훅을 점검해 줘
/tk-groom apply Claude Code의 중복 훅
```

## 공통 저작 품질 관문

사람이 읽는 글을 쓰거나 고칠 때만 설치된 [저작 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 먼저 읽고 적용합니다. 같은 작업에서 읽은 기준은 재사용하고 인계 전에 검사해 고칩니다. 코드·명령·식별자·기계 판독 형식·인용·고정 문구를 보존합니다. 기존 작성·검증·승인 절차에서 승인된 변경·전송·발행만 합니다.

인자 없는 호출은 호스트와 작업 디렉터리, 현재 로드 범위와 설치 상태를 읽기 전용으로 확인합니다. 확인할 수 없는 값은 미확인으로 남기고, 확인된 문제와 제안되는 조치를 보고합니다. 구체적인 범위나 런타임 증상이 있으면 [감사 절차](references/grooming/workflow.md)를 적용합니다. 호스트 전반의 런타임 감사에 기간이 없으면 최근 7일을 확인합니다. Hermes 설치·로딩·위임 상태는 [Hermes 환경 확인](references/grooming/runtime-evidence.md#hermes-environment-check)을 따릅니다. 외부 스킬의 설치 전 독립 정적 검토는 [tk-skill-vet](../tk-skill-vet/SKILL.md)이 담당합니다.

사용자에게 보내는 마지막 응답은 [종결 카드](../tk-writing/references/delivery.md#closure-card)로 시작합니다. 제목은 점검이면 `🩺 환경 점검 끝, 고칠 것 N건`이나 `🩺 환경 점검 끝, 고칠 것이 없습니다`, 승인받은 정리면 `🩺 정리 N건을 마쳤습니다`입니다. 진행 줄은 생략하고 근거와 제안은 카드 아래에 씁니다.
