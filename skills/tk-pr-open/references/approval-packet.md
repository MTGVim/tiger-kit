<a id="publication-approval-packet"></a>
## 발행 승인 자료

활성 승인 자료에 다음의 정확한 정보를 기록합니다. 호스트가 단순한 단일 PR 자료를 충실하게
유지하고 다시 읽을 수 있다면 현재 대화에 보관합니다. 단일 파일 `<state-root>/pr-open.md`는 스택,
명시적인 `save`, 여러 턴에 걸친 인계·복구 필요 또는 정확한 승인 상태를 다른 방식으로 유지할 수 없을 때만 사용합니다.
PR 본문 파일 외에 실행별 발행 파일은 만들지 않습니다. 산출물을 사용한다면 같은 담당자의 오래된 완료 내용을 원자적으로
교체하고 승인 전에 다시 읽습니다.

```text
Repository
Publication shape: single | stacked
PR operation: create | update
PR state: draft | ready
Base repository + ref + SHA
Original head ref + SHA + tree
Local commit (when needed): exact paths/diff + parent HEAD + message + verification + approval + resulting head/tree
Template source/compliance
Template checklist: exact item + checked/unchecked + required/observed environment + evidence/limitation
PR evidence requirement/state
Evidence manifest entries/paths + selected images or omission reason
Reviewed head/tree + diff basis + coverage/evidence (publication input)
Review requirement/basis + per scope: reviewed | intentional omission | no review performed | missing review evidence
Publication candidate head/tree + comparison with reviewed target
Known exclusions: unreviewed delta + re-review result | optional omission reason/approval
Remote actions: operation + exact target + proposed change + order + explicit approval

Single publication:
Head ref + SHA
Push refspec
Title
Title convention basis: <repository instruction | normative template/docs | merged-title evidence | fallback>
Body
Additional remote actions: selected tracker target + current/goal state + transition ID + field changes (current -> new), or N/A

Stacked publication:
See the required plan fields in [retrospective stack split](split-to-stack.md).
On top of an open PR: use the Single publication fields plus parent PR number/base/stack and the link action in [stack on open PR](split-to-stack.md#stack-on-open-pr).
```

산출물은 현재 PR 발행 계획만 담당하며, 제품 작업 계획이나 `worker` 상태를 담당하지 않습니다.
새 PR은 사용자가 `draft`를 요청했거나 [외부 확인](#external-confirmation)이 남으면 `draft`로, 그 외에는 `ready`로 만듭니다.
같은 `head`의 기존 PR은 승인된 상태 변경이 있을 때만 바꿉니다.

다음을 사용자에게 자연스럽게 제시합니다. 사용자가 승인 전에 읽어야 할 내용은
대화 안에 표시하거나, 자료 규칙이 파일을 요구할 때 현재 worktree의 상태 산출물에 표시합니다.
세션 비공개 임시 메모 경로를 읽을 자료로 인용하지 않습니다. 사용자에게 보이는 미리보기에서
상용구를 생략하더라도 정확한 전체 제목·본문은 활성 자료에 유지합니다.

- 포함된 변경의 요약, 유효한 `PR state`, 검사·근거 상태와 발행 권고 하나를 제시합니다.
- 권고하는 `single | stacked` 발행 형태와 이유를 제시합니다.
- 생성하거나 업데이트할 PR의 미리보기는 인용 블록 하나로 감쌉니다. 블록 안에는
  `base ← head`, `### <실제 PR 제목>`, 구분선, 템플릿 섹션 순서의 본문, footer를 차례로
  렌더링합니다. “제목”·“본문 시작” 같은 안내 라벨은 넣지 않습니다. 대상 저장소·검증·트래커
  메타 정보는 블록 밖에 둡니다. 체크리스트는
  정확한 문구와 최종 상태를 보여 줍니다. 코드 fence로 감싸거나 발행 본문을 미리보기 서식으로 바꾸지 않습니다.
- 발행의 최종 미리보기와 근거는 승인 직전에 보여 줍니다. 승인 도구에는 정확한 대상과 변경·영향, 원격 행동의 순서를 넣어 단독으로도 범위를 판단할 수 있게 합니다. 피드백이나 새 지시는 먼저 반영합니다.
- 제목 관례의 근거와 템플릿 지침과의 불일치를 제시합니다.
- base/head를 제시합니다. 열린 PR 위에 추가하면 부모 PR과 스택 연결도 제시합니다. 한 브랜치를 나눈 스택이라면 정확한 하위→상위 브랜치와 보존되는 원본 트리 불변 조건도 제시합니다.
- 미리보기 인용 블록(스택은 마지막 블록) 바로 아래에 원본 파일 링크를 다음 라벨·순서·형식으로 항상 둡니다. 호스트와 이미지 표시 여부가 달라도 같게 씁니다.

  ```markdown
  - PR 본문 원본: [pr-body.md](</절대/경로/pr-body.md>)
  - 비교 이미지: [compare.png](</절대/경로/compare.png>)
  - 움직이는 비교: 없음: <이유>
  ```

  파일이 여러 개면 같은 라벨로 파일마다 한 줄씩 쓰고, 파일이 없는 라벨에는 `없음: <이유>`를 씁니다. 미리보기를 보여 주기 전에 첨부할 로컬 경로까지 적은 최종 본문을 `<state-root>/tmp/tk-pr-open/<run-id>/pr-body.md`(스택은 PR마다 `pr-body-<계층>.md`)에 쓰고, 링크한 파일이 모두 있는지 확인합니다. `--body-file`과 `pr_verify.py`에는 이 파일을 그대로 넘깁니다. 본문이나 이미지를 고치면 파일과 링크를 갱신해 다시 보여 줍니다.
- 본문과 함께 검사한 비교 이미지와 움직이는 비교는 발행 질문 전에 `![설명](</절대/경로/compare.png>)`로 **채팅 안에 표시합니다**. 코드 블록이나 일반 링크는 표시로 보지 않습니다. 미리보기 블록 안에 본문의 상대 경로 이미지가 있으면 화면에서만 절대 경로로 바꿔 보여 줍니다. 초안을 고쳐 다시 물을 때도 바뀐 이미지를 다시 표시합니다. 담당자 합의가 `미확인`인 동작과 캡처 없이 확인한 위험도 표시합니다.
- 로컬 커밋 분기를 사용했다면 승인한 경로·메시지와 실행 결과 head/tree를 제시합니다.
- 검토 대상과 발행 후보의 비교 결과, 바뀐 범위의 재검토 결과 또는 허용된 생략 사유를 제시합니다.
- 원격 행동별 대상·변경·순서와 개별 승인 여부를 제시합니다. 연결된 티켓이 있으면 미리보기를 만들기 전에 [부가 원격 행동](ticket-actions.md)을 읽고 따릅니다. 티켓이 없거나 부가 행동이 없으면 이유와 함께 `N/A`로 둡니다.
- 미리보기 블록 밖의 메타 필드는 필드마다 목록 항목 하나로 쓰고, 원격 행동은 번호 목록으로 순서를 보입니다.
- 마지막으로 발행 질문 바로 앞에 [올리기 전에 확인할 점](#before-publishing)을 둡니다.

<a id="external-confirmation"></a>
### 외부 확인이 남은 PR

기획자나 운영 담당자의 확인이 필요하다고 정해진 변경은 기본적으로 발행을 보류합니다. 확인용 발행을 사용자가 명시적으로 선택하면 필수 검증·리뷰와 원격 발행 승인을 거쳐 Draft로만 발행합니다. `ready`를 요청받으면 제한 이유와 확인용 Draft 선택지를 알립니다. 확인용 발행을 선택한 경우에는 Draft 계획을 미리보기에 표시하고 승인받습니다. 변경 방향을 뒷받침하는 확인을 이미 받았다고 사용자가 밝히면 누구에게 무엇을 확인했고 결과가 무엇인지 본문에 적고 새 PR의 기본 `ready` 규칙을 적용합니다. 담당자 합의가 단순히 `미확인`이면 본문과 미리보기에 그 상태를 표시하고 기본 발행 절차를 따릅니다.

- 배경 섹션 맨 위에 확인할 사람의 역할, 질문, 답에 따라 달라지는 동작을 적습니다.
- 답이 변경 방향을 뒷받침하면 기존 질문을 확인 결과와 공유할 수 있는 근거 링크로 교체합니다. 본문 반영을 확인한 뒤에만 `gh pr ready`를 제안하고 전환 승인을 받습니다. 답에 따라 변경이 필요하면 구현과 검증으로 돌려보냅니다.
- 기존 `ready` PR에서 외부 확인이 필요해지면 `gh pr ready --undo`로 Draft 전환을 제안하고 승인을 받습니다. 해당 변경을 발행할 수 있는 시점은 Draft 전환이 확인된 뒤입니다. 저장소에서 전환을 지원하지 않으면 실제 PR 상태와 발행이 막힌 이유를 알립니다.
- 연결 티켓의 리뷰 단계 전이는 제안과 승인 자료에서 제외합니다. PR 생성 자동화가 티켓 상태를 옮겼으면 관찰한 상태를 알립니다.

<a id="before-publishing"></a>
### 올리기 전에 확인할 점

사용자가 알면 발행을 미루거나 내용을 바꿀 수 있는 사실을 빠짐없이 적습니다. 항목마다 그 사실과 그래서 달라질 수 있는 점을 씁니다. 다음을 하나씩 확인하고 해당하는 것만 적습니다.

1. 재현하지 못했거나 가짜 데이터로만 확인한 전제
2. 요청이나 티켓에 없는데 함께 바꾼 것
3. 사용자가 달라졌다고 느낄 기존 동작과 버그로 판단한 근거 또는 합의 상태(`확인됨`, `미확인`, `외부 확인 필요`)
4. 금액, 권한, 데이터처럼 민감한 영역에서 바꾼 것과 바꾸지 않은 것
5. 확인하지 않은 화면, 남은 한계, 제외한 범위와 범위 밖에서 찾은 문제
6. 리뷰 뒤에 더한 변경과 리뷰하지 않은 범위
7. 주기 실행, 비용, 배포 순서, 시크릿 등록처럼 운영에서 필요한 일
8. 티켓 유형·스프린트·버전과 PR 제목의 불일치

2번과 3번 가운데 요청이나 기획에 근거가 없는 변화는 [의도하지 않은 변화 관문](../../tk-develop/references/side-effects.md)에서 결정이 끝난 것만 결정 근거와 함께 적습니다. 미결이면 발행 질문을 띄우지 않고 구현 담당자에게 돌려보냅니다. 돌려보낼 구현 담당자가 없으면 미결인 변화를 수정 전후 예시와 함께 모두 보여 주고, 이 PR에 모두 남길지를 결정 하나로 발행 질문보다 먼저 묻습니다. 선택지는 모두 남기기, 일부나 전부 빼기, 보류입니다. 뺄 변화가 있으면 발행을 보류하고 `tk-develop`으로 고치도록 안내합니다. 발행 승인을 부작용의 승인으로 해석하지 않습니다.

해당 사항이 없으면 확인한 범위와 함께 없다고 씁니다. 질문 도구에도 항목 수와 결정을 바꿀 만한 항목을 적습니다.

[PR 미디어 근거](media-evidence.md)에 따라 미결 항목을 해소하고 검사한 첨부 내용과 대상을 미리보기에 넣습니다. 편집과 로컬 제작·검수는 요청과 근거에서 정할 수 있으면 한 줄로 알리고 진행합니다.

<a id="reviewed-publication-target"></a>
## 검토 대상 대조

최종 발행 확인 전에 적용되는 저장소·사용자 지침과 구현 담당 절차의 리뷰 요구를 확인합니다. 검토 대상 입력이 있으면 head/tree와 현재 발행 후보의 head/tree 및 검토 diff 기준을 비교합니다. head가 달라도 tree와 diff 기준이 같다고 입증되면 내용 차이 없음으로 기록합니다.

구현 단계에서 사용자가 생략하기로 한 리뷰는 저장소와 비교 기준, 대상 내용, 생략 범위와 이유, 적용되는 리뷰 요구를 대조합니다. 현재도 생략이 허용되고 대상이 일치하면 해당 범위는 미검토로 표시하고 `Known exclusions`에 사유와 결정을 적습니다. 전체 변경의 리뷰를 생략했을 때도 같은 결정을 재사용합니다. 리뷰나 생략 승인을 다시 요청하지 않고 미검토 범위를 최종 미리보기에 포함해 원격 발행 승인을 받습니다. 이후 추가되거나 달라진 내용은 아래 변경 범위 대조 절차를 따릅니다.

이전 결정이 적용되지 않는 범위는 별도로 확인합니다. 리뷰 입력이 없으면 실제로 수행하지 않은 경우와 수행했지만 대상 근거가 누락된 경우를 구분합니다. 리뷰가 선택 사항이고 수행하지 않았음이 확인되면 기준 base/head/tree, 리뷰 요구의 근거와 미검토 범위(전체라면 `전체 base...HEAD diff`)를 `Known exclusions`에 적습니다. 해당 범위를 검토하지 않았다는 사실을 최종 발행 승인에 명시해 함께 확인합니다. 사용자의 PR 요청이 이 승인을 겸하는지는 [발행 경계](../SKILL.md#-checkpoint---stop--publication-boundary)를 따르고, 실제 검토한 범위만 검토 완료로 표시합니다.

필수 리뷰를 수행하지 않았거나, 리뷰 요구·수행 여부를 확인할 수 없거나, 수행한 리뷰의 대상 근거가 누락·불명확하면 `Unverifiable`로 발행을 보류합니다. 필수 리뷰를 완료하고 유효한 대상 근거가 있는 경우에는 위의 정상 대조 경로를 따릅니다. 보류할 때는 필요한 base/head/tree와 미충족 범위를 명시하고 구현 담당자의 기존 리뷰 절차로 돌아가거나 그 정확한 대상으로 `/tk-review`를 요청하도록 안내합니다. 이 스킬이 리뷰를 자동 호출하지 않으며, 테스트·정적 검사나 생략 승인으로 필수 독립 리뷰를 대신하지 않습니다.

검토하거나 생략하기로 한 대상과 내용이 다르면 `Known exclusions`에 바뀐 범위를 기록합니다. 변경된 범위에만 리뷰 요구를 다시 확인합니다. 재검토가 필수이거나 구현 담당자가 기존 권한으로 재검토를 이어갈 수 있으면 해당 담당자에게 반환하고, 결과를 받으면 새 후보를 대조합니다. 사용자만 정할 선택적 재검토 여부가 남으면 질문 도구로 한 가지를 확인합니다. 선택적 검토 생략이 허용되면 미검토 범위와 사유를 최종 발행 자료에 적고 한 번의 발행 승인에 포함합니다. 검토 여부는 실제 근거대로 표시합니다. 스택은 원본 검토 트리와 최종 tip의 일치 및 계층별 검증을 함께 보존합니다.
