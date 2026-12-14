---
name: tk-groom
description: "에이전트 환경의 기존 스킬·규칙·메모리·훅·플러그인과 런타임을 읽기 전용으로 점검하거나, 별도로 승인된 기계적 정리 작업을 할 때 사용합니다."
disable-model-invocation: false
argument-hint: "[yolo] [<감사 범위>] [apply]"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

직접 호출하거나 상위 작업에서 `yolo`를 이어받으면 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-groom [yolo] [<감사 범위>] [apply]
```

- `yolo` · 감사 결과를 정리합니다. 수정은 적용을 요청한 범위에서만 진행합니다. [공통 실행 기준](../tk-writing/references/cli-arguments.md#yolo)을 적용합니다.
- `<감사 범위>`는 점검할 에이전트, 작업 디렉터리와 스킬·규칙·메모리·훅·플러그인·런타임 범위를 나타냅니다. 생략하면 현재 호스트와 설치 상태를 가볍게 확인합니다.
- `apply`는 확인된 기계적 변경의 적용 분기를 선택합니다. 대상과 백업 범위를 먼저 확인합니다. 요청과 기존 승인에 포함된 가역적 정리는 한 줄로 알리고 진행합니다. 삭제 등 추가 권한이 필요한 항목만 정확한 대상을 보여 주고 승인받습니다.

```text
/tk-groom
/tk-groom Claude Code의 스킬과 훅을 점검해 줘
```

<!-- tigerkit:universal-authoring-gate -->
## 공통 저작 품질 관문

이 스킬에서 질문·메시지·설명·보고서·Markdown·HTML·대본·자막·문서·스킬 본문 등 사람이 읽는 텍스트를 **새로 작성하거나 의미·표현을 수정하기 전에**, 설치된 글쓰기 공통 참조의 [모든 저작의 공통 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 이번 작업에서 읽고 적용합니다. 최종 산출물을 인계하기 전에 같은 기준으로 원고를 검사하고 문제를 수정합니다. 현재 작업에서 읽은 기준을 재사용하고 별도 재작성 스킬·에이전트·승인 라운드 없이 기존 작성·검증·승인 절차 안에서 적용합니다. 코드·명령·식별자·기계 판독 형식·인용과 고정 문구는 보호하며, 변경·전송·발행은 원래 승인된 범위에서만 수행합니다. 작성 작업을 수행할 때만 이 기준을 추가로 읽습니다.
<!-- /tigerkit:universal-authoring-gate -->

인자 없는 호출은 호스트와 작업 디렉터리, 현재 로드 범위와 설치 상태를 읽기 전용으로 확인합니다. 확인할 수 없는 값은 미확인으로 남기고, 확인된 문제와 제안되는 조치를 보고합니다. 구체적인 범위나 런타임 증상이 있으면 [감사 절차](references/grooming/workflow.md)를 적용합니다. 호스트 전반의 런타임 감사에 기간이 없으면 최근 7일을 확인합니다. Hermes 설치·로딩·위임 상태는 [Hermes 환경 확인](references/grooming/runtime-evidence.md#hermes-environment-check)을 따릅니다. 외부 스킬의 설치 전 독립 정적 검토는 [tk-skill-vet](../tk-skill-vet/SKILL.md)이 담당합니다.
