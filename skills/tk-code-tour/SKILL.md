---
name: tk-code-tour
description: "PR·브랜치·커밋 변경이나 기능의 실행 흐름을 HTML 코드 투어로 읽습니다. 인자 없이 호출하면 현재 작업에 맞는 투어를 제안합니다."
disable-model-invocation: true
argument-hint: "[diff <변경 대상> | explore <기능·실행 흐름>]"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-code-tour [diff <변경 대상> | explore <기능·실행 흐름>]
```

```text
/tk-code-tour
/tk-code-tour --help
/tk-code-tour diff https://github.com/excalidraw/excalidraw/pull/12852
/tk-code-tour diff main에서 현재 브랜치까지 내보내기 변경
/tk-code-tour explore 다음 버튼이 에디터에서 코드를 여는 과정
```

- 인자를 생략하면 현재 대화와 저장소에 맞는 투어를 제안합니다.
- 첫 인자가 `--help`, `-h`, `help`이면 이 사용법만 표시합니다.
- `diff`는 공개 GitHub PR, 로컬 브랜치의 분기점 또는 커밋의 첫 부모와 비교합니다.
- `explore`는 고정한 커밋에서 기능이 동작하는 과정을 따라갑니다. 커밋하지 않은 변경은 두 모드 모두 제외합니다.

## 공통 저작 품질 관문

사람이 읽는 글을 쓰거나 고칠 때만 설치된 [저작 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 먼저 읽고 적용합니다. 같은 작업에서 읽은 기준은 재사용하고 인계 전에 검사해 고칩니다. 코드·명령·식별자·기계 판독 형식·인용·고정 문구를 보존합니다. 기존 작성·검증·승인 절차에서 승인된 변경·전송·발행만 합니다.

## 인자 없이 호출할 때

1. 현재 대화에서 사용자가 살펴보던 대상을 먼저 찾습니다. 공개 PR, 커밋 또는 브랜치 변경이면 `diff` 후보로, 기능이 동작하는 과정이면 `explore` 후보로 삼습니다.
2. 대화만으로 대상을 고를 수 없으면 현재 Git 저장소의 브랜치와 최근 커밋을 읽기 전용으로 확인합니다. 비교 기준이 확인되고 그 기준 이후의 커밋이 있으면 브랜치에 커밋된 변경을 `diff` 후보로 삼습니다. 그 외에는 `HEAD`의 README나 추적 파일에서 대표 기능 하나를 찾아 `explore` 후보로 삼습니다.
3. `explore` 후보는 대화와 저장소 어느 쪽에서 찾았든 투어가 읽을 커밋에서 해당 기능이나 진입점을 확인합니다. 추천 이유 한 줄과 복사해 실행할 명령 하나를 보여 주고 멈춥니다. 저장소나 대상을 확인할 수 없으면 PR 링크·커밋·브랜치 또는 살펴볼 기능을 알려 달라고 안내합니다. 사용자가 대상을 선택하거나 해당 명령을 실행하면 투어를 시작합니다.

## 투어 만들기

`diff`·`explore`를 실행할 때는 [제작과 검증](references/production.md)에서 [검증과 전달](references/production.md#verify-and-deliver)까지 읽습니다. 공개 PR이나 승인된 로컬 저장소의 고정 리비전만 사용합니다. 요청받은 경우에만 등록하고 외부 전송과 PR 게시는 별도 승인을 받습니다.

사용자에게 보내는 마지막 응답은 [종결 카드](../tk-writing/references/delivery.md#closure-card)로 시작합니다. 제목은 새로 만들었으면 `🗺️ 코드 투어를 만들었습니다`, 피드백을 반영했으면 `🗺️ 코드 투어를 고쳤습니다`이고 진행 줄은 생략합니다. 인자 없이 호출해 대상만 추천할 때는 쓰지 않습니다.

## feedback-studio

기존 투어를 고칠 때는 [피드백 처리](references/production.md#feedback-studio)를 읽습니다. 이 문맥에 검사 규칙이 없으면 [검증과 전달](references/production.md#verify-and-deliver)을 함께 읽습니다. 수정한 원고로 다시 검사하고 빌드합니다.

설계 근거와 유지보수 범위는 [참고한 구현과 선택](references/sources.md)에 정리했습니다.
