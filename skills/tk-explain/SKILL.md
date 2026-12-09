---
name: tk-explain
description: "[user/auto] 개념·상황·코드 변경의 배경, 원리와 영향을 채팅 텍스트로 설명합니다. 이해 실패를 짚어 다시 설명하거나 학습자의 실제 답변에 맞춰 이어서 가르칠 때 사용합니다."
disable-model-invocation: false
argument-hint: "[<설명하거나 다시 다룰 내용>]"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: adapted
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-doctor/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-explain [<설명하거나 다시 다룰 내용>]
```

```text
/tk-explain Git rebase가 커밋을 어떻게 다시 적용하는지 설명해 줘
/tk-explain 이 변경이 기존 사용자 데이터에 주는 영향을 설명해 줘
```

채팅에서 설명합니다. 독립 설명 자료 제작은 tk-artifacts가 담당합니다.

# 개념과 변경 설명

개념이나 변경을 이해하는 데 필요한 결론, 배경, 원리와 사례를 현재 대화에서 연결합니다. 독자가 지정한 언어를 우선하고, 별도 요청이 없으면 현재 대화의 언어를 사용합니다. 단순 저장소 위치·값 조회는 `tk-ask-repo`가 담당합니다.

## 설명과 후속 수업

1. 명시 호출에 설명 대상이 없으면 이전 결정과 현재 대화로 확인합니다. 질문이 남으면 [공통 질문 정본](../tk-questioning/references/questions.md)을 질문 직전에 읽고 대상만 확인합니다.
2. PR, 브랜치, 커밋이나 worktree에는 `change` 기준을, 나머지에는 `concept` 기준을 적용합니다. [근거](references/evidence.md)와 [문서 목적](../tk-writing/references/diataxis.md)을 읽습니다. 대상과 버전, 전후 차이, 출처, 관찰·추론·예시를 구별합니다. 이 작업에서 산문을 작성하기 전에 [공통 저작 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 읽습니다.
3. 결론을 먼저 말하고 이전에 공유한 배경을 재사용합니다. 이해 실패 신호나 실제 학습자 답변을 받으면 [후속 설명](references/follow-up.md)을 읽습니다. 설명과 정확성 검토는 채팅 텍스트로 끝냅니다.
4. 이해 실패가 두 번 연속이면 이해가 끊긴 지점에 맞는 자료 하나와 도움이 되는 이유를 짧게 제안합니다. 질문이 필요한 경우에는 [후속 설명의 질문 계약](references/follow-up.md)을 적용합니다. 사용자가 수락하면 아래 기준으로 인계합니다.

5. 설명 대상이 흐름·순서·구조·시간 변화라서 그림이나 모션이 채팅보다 낫다면, 첫 답 끝에 자료로 볼지 한 줄로 제안합니다. 선택지 라벨에는 백엔드를 표시합니다(예: 문서 [HTML] / 모션 [motion-graphics]). 설명 전에 형식을 묻지 않으며, 사용자가 처음부터 형식을 지정하면 묻지 않고 tk-artifacts에 인계합니다.

<a id="explanation-delivery"></a>
## 설명을 파일로 남기는 요청

처음부터 파일 작업을 요청했거나 설명 뒤에 파일 반영을 요청하면 결과물의 소유자를 확인합니다.

- 직전 설명을 독립 문서로 남겨 달라는 요청은 근거·내용과 지정된 형식을 인계해 [`tk-artifacts`의 설명 자료 분기](../tk-artifacts/references/explanation/workflow.md)에 인계합니다. 같은 작업에서 확정했거나 사용자가 지목한 페이지만 형식 선례로 사용합니다. 채팅만 요청하거나 제작을 취소하면 파일을 만들지 않습니다.
- README.md·AGENTS.md·docs처럼 저장소가 계속 관리할 문서에 반영하는 작업은 `tk-docs`를 안내합니다. 대상 경로와 확인한 근거를 함께 전달하고, 문서 쓰기는 해당 담당자의 승인 절차를 따릅니다. 이미 승인된 구현에 필요한 문서 갱신은 `tk-develop` 등 기존 구현 담당자가 계속 맡습니다.
- 별도로 읽거나 공유할 독립 설명 파일·시각 자료 제작을 요청하거나 위임받으면 [tk-artifacts](../tk-artifacts/SKILL.md)에 학습 목표, 근거, 이해가 끊긴 지점, 확정 형식·제약과 위임 범위를 전달합니다.

현재 스킬과 같은 컬렉션의 참조를 읽습니다. 필수 참조를 찾을 수 없거나 소유자가 다르면 해당 분기를 중단하고 `tk-doctor`를 안내합니다.

## 정확성 검토

`change` 및 명시적 리뷰 요청에는 독립 검토를 적용합니다. 검토자에게 정확한 최종 텍스트, 확인한 출처와 독자 제약을 제공하고 [검토 기준](references/review-rubric.md)과 [위임과 독립 평가](../tk-delegation/references/delegation.md)의 해당 분기를 따릅니다. 리뷰 발견 사항을 수정한 뒤 정확한 최종 텍스트를 다시 확인합니다. 필수 독립 검토를 실행할 수 없으면 해당 검사를 `Unverifiable`로 기록합니다.

정확한 버전의 직접 근거로 모든 주장을 대조할 수 있는 좁은 동작 설명은 작성자가 확인할 수 있습니다. 새로운 추론·권고·복잡한 인과나 여러 경계의 영향, 보안·권한·영속 데이터·호환성 판단, 근거 충돌, 명시적인 리뷰 요청이나 더 엄격한 기준이 있으면 독립 검토를 적용합니다. 실제 확인과 그 한계를 밝힙니다.

[설명과 수업의 출처](references/teaching-provenance.md)와 [변경 설명의 출처](references/change-provenance.md), [라이선스](LICENSE.txt)를 보존합니다.
