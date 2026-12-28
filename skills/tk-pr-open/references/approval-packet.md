<a id="publication-approval-packet"></a>
## 발행 승인 자료

활성 승인 자료에 다음의 정확한 정보를 기록합니다. 호스트가 단순한 단일 PR 자료를 충실하게
유지하고 다시 읽을 수 있다면 현재 대화에 보관합니다. 단일 파일 `<state-root>/pr-open.md`는 스택,
명시적인 `save`, 여러 턴에 걸친 인계·복구 필요 또는 정확한 승인 상태를 다른 방식으로 유지할 수 없을 때만 사용합니다.
실행별 발행 파일은 만들지 않습니다. 산출물을 사용한다면 같은 담당자의 오래된 완료 내용을 원자적으로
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
- 본문과 함께 검사한 비교 이미지와 움직이는 비교를 직접 보여 줍니다. 움직이는 비교가 필요한 변화인데 만들지 못했으면 `움직이는 비교 없음: <이유>`를 적습니다. 화면 이미지가 없으면 `이미지 없음: <이유>`를 적습니다. 담당자 합의가 `미확인`인 동작과 캡처 없이 확인한 위험도 표시합니다.
- 로컬 커밋 분기를 사용했다면 승인한 경로·메시지와 실행 결과 head/tree를 제시합니다.
- 검토 대상과 발행 후보의 비교 결과, 바뀐 범위의 재검토 결과 또는 허용된 생략 사유를 제시합니다.
- 원격 행동별 대상·변경·순서와 개별 승인 여부를 제시합니다. 부가 행동이 없으면 `N/A`로 둡니다.
- 미리보기 블록 밖의 메타 필드는 필드마다 목록 항목 하나로 쓰고, 원격 행동은 번호 목록으로 순서를 보입니다.
- 마지막으로 발행 질문 바로 앞에 [올리기 전에 확인할 점](#before-publishing)을 둡니다.

<a id="external-confirmation"></a>
### 외부 확인이 남은 PR

기획자나 운영 담당자의 확인이 필요하다고 정해진 변경은 필수 검증·리뷰와 원격 발행 승인을 거쳐 Draft로만 발행합니다. 사용자가 `ready`를 요청했으면 Draft로 제한하는 이유를 미리보기에 알리고 Draft 발행 승인을 받습니다. 변경 방향을 뒷받침하는 확인을 이미 받았다고 사용자가 밝히면 누구에게 무엇을 확인했고 결과가 무엇인지 본문에 적고 새 PR의 기본 `ready` 규칙을 적용합니다. 담당자 합의가 단순히 `미확인`이면 본문과 미리보기에 그 상태를 표시하고 기본 발행 절차를 따릅니다.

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

해당 사항이 없으면 확인한 범위와 함께 없다고 씁니다. 질문 도구에도 항목 수와 결정을 바꿀 만한 항목을 적습니다.

[PR 미디어 근거](media-evidence.md)에 따라 미결 항목을 해소하고 검사한 첨부 내용과 대상을 미리보기에 넣습니다. 편집과 로컬 제작·검수는 요청과 근거에서 정할 수 있으면 한 줄로 알리고 진행합니다.

<a id="local-publication-commit"></a>
## 발행 전 로컬 커밋

같은 세션에서 이미 구현·검증한 관련 미커밋 변경만 있을 때 읽습니다. 현재 저장소·브랜치·부모 `HEAD`, staged/unstaged/untracked 전체 경로와 diff를 조사하여 작업 소유권과 기존 검증의 대응을 입증합니다. rename·삭제·새 파일·파일 모드도 범위에 포함합니다. 무관한 변경, 미해결 충돌이나 진행 중인 merge/rebase 등 Git 작업이 있으면 `Blocked`로 보존하고 구현 담당자에게 반환합니다. 아직 필요한 구현·검증이 남아 있으면 이 분기에서 대신 수행하지 않습니다.

승인 자료에 `로컬 커밋` 행동으로 정확한 경로 목록·전체 후보 diff·부모 `HEAD`·커밋 메시지·검증 근거를 제시합니다. 같은 작업에서 요청한 구현 범위에 속하는 가역적 로컬 커밋은 작업 소유권과 검증을 확인하고 한 줄로 알린 뒤 진행합니다. 사용자 소유 변경이나 별도 승인이 필요한 커밋은 해당 권한을 먼저 확인합니다. PR 호출만으로 무관한 변경을 포함하지 않습니다. 원격 발행의 최종 확인은 실제 커밋 결과를 얻은 뒤에 받으므로, 이 단계의 승인을 원격 쓰기에 사용하지 않습니다.

승인 뒤 stage하기 전에 저장소·브랜치·부모 `HEAD`와 경로별 현재 내용·전체 작업 상태가 승인 자료와 같고 진행 중인 Git 작업이 없음을 다시 확인합니다. 불일치하면 변경하지 않고 보류합니다. 이 대조는 설치된 도우미로 합니다. 승인 자료에 넣을 후보 diff를 읽은 직후 `snapshot`의 `digest`를 자료에 적고, stage 직전에 `verify`로 확인합니다. stage하면 staged diff가 바뀌어 `Stale`이 되므로 커밋 직전 재확인에는 `verify`를 쓰지 않습니다. 종료 코드 0(`Fresh`)일 때만 계속하고, 1(`Stale`)이나 2(`Blocked`: 진행 중인 Git 작업, 충돌, dirty submodule, 읽을 수 없는 경로)이면 보류합니다. 도우미는 index와 파일을 쓰지 않으며, 경로 목록과 diff가 승인한 후보와 같은지는 직접 대조합니다.

```sh
python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_snapshot.py snapshot --repo <worktree>
python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_snapshot.py verify --repo <worktree> --expect <digest>
```

전체 stage나 `commit -a` 대신 승인된 정확한 경로만 stage합니다. staged 전체 경로·diff가 승인된 후보와 같고 검증 근거가 그 전체 후보를 다룸을 확인한 뒤 `git write-tree`로 예상 tree를 고정합니다. 커밋 직전에도 저장소·브랜치·부모 `HEAD`가 승인 값 그대로인지 재확인하고, 불일치하면 stage 결과를 보존한 채 보류합니다. 일치할 때만 저장소의 정상 commit·hook·서명 절차로 커밋 하나를 만듭니다. hook·서명 요건을 끄거나 우회하지 않습니다.

커밋 뒤 실제 부모·메시지·변경 경로·head/tree가 승인 내용과 고정한 tree에 맞는지, 추적·미추적·staged 상태에 예상하지 못한 변경이 없는지 확인합니다. hook이 후보를 수정했거나 실패·불확실성이 있으면 원격 쓰기를 보류하고 실제 결과를 보존합니다. 자동 amend·reset이나 구현 수정으로 맞추지 않습니다. 성공하면 승인 자료에 실제 head/tree를 기록하고 그 commit을 입력으로 사전 점검·검토 대상 대조·최종 발행 확인을 계속합니다. 예상 SHA를 최종 head로 미리 확정하지 않습니다.

<a id="reviewed-publication-target"></a>
## 검토 대상 대조

최종 발행 확인 전에 적용되는 저장소·사용자 지침과 구현 담당 절차의 리뷰 요구를 확인합니다. 검토 대상 입력이 있으면 head/tree와 현재 발행 후보의 head/tree 및 검토 diff 기준을 비교합니다. head가 달라도 tree와 diff 기준이 같다고 입증되면 내용 차이 없음으로 기록합니다.

구현 단계에서 사용자가 생략하기로 한 리뷰는 저장소와 비교 기준, 대상 내용, 생략 범위와 이유, 적용되는 리뷰 요구를 대조합니다. 현재도 생략이 허용되고 대상이 일치하면 해당 범위는 미검토로 표시하고 `Known exclusions`에 사유와 결정을 적습니다. 전체 변경의 리뷰를 생략했을 때도 같은 결정을 재사용합니다. 리뷰나 생략 승인을 다시 요청하지 않고 미검토 범위를 최종 미리보기에 포함해 원격 발행 승인을 받습니다. 이후 추가되거나 달라진 내용은 아래 변경 범위 대조 절차를 따릅니다.

이전 결정이 적용되지 않는 범위는 별도로 확인합니다. 리뷰 입력이 없으면 실제로 수행하지 않은 경우와 수행했지만 대상 근거가 누락된 경우를 구분합니다. 리뷰가 선택 사항이고 수행하지 않았음이 확인되면 기준 base/head/tree, 리뷰 요구의 근거와 미검토 범위(전체라면 `전체 base...HEAD diff`)를 `Known exclusions`에 적습니다. 해당 범위를 검토하지 않았다는 사실을 최종 발행 승인에 명시해 함께 확인합니다. 사용자의 PR 요청이 이 승인을 겸하는지는 [발행 경계](../SKILL.md#-checkpoint---stop--publication-boundary)를 따르고, 실제 검토한 범위만 검토 완료로 표시합니다.

필수 리뷰를 수행하지 않았거나, 리뷰 요구·수행 여부를 확인할 수 없거나, 수행한 리뷰의 대상 근거가 누락·불명확하면 `Unverifiable`로 발행을 보류합니다. 필수 리뷰를 완료하고 유효한 대상 근거가 있는 경우에는 위의 정상 대조 경로를 따릅니다. 보류할 때는 필요한 base/head/tree와 미충족 범위를 명시하고 구현 담당자의 기존 리뷰 절차로 돌아가거나 그 정확한 대상으로 `/tk-review`를 요청하도록 안내합니다. 이 스킬이 리뷰를 자동 호출하지 않으며, 테스트·정적 검사나 생략 승인으로 필수 독립 리뷰를 대신하지 않습니다.

검토하거나 생략하기로 한 대상과 내용이 다르면 `Known exclusions`에 바뀐 범위를 기록합니다. 변경된 범위에만 리뷰 요구를 다시 확인합니다. 재검토가 필수이거나 구현 담당자가 기존 권한으로 재검토를 이어갈 수 있으면 해당 담당자에게 반환하고, 결과를 받으면 새 후보를 대조합니다. 사용자만 정할 선택적 재검토 여부가 남으면 질문 도구로 한 가지를 확인합니다. 선택적 검토 생략이 허용되면 미검토 범위와 사유를 최종 발행 자료에 적고 한 번의 발행 승인에 포함합니다. 검토 여부는 실제 근거대로 표시합니다. 스택은 원본 검토 트리와 최종 tip의 일치 및 계층별 검증을 함께 보존합니다.

<a id="additional-remote-actions"></a>
## 부가 원격 행동

PR 본문이나 발행 입력으로 연결이 확인된 티켓이 있으면, 지원된 읽기 도구로 티켓의 완료 조건(AC)을 모두 추출하고 PR 본문·첨부 근거·검증 receipt와 항목별로 대조합니다. 특히 수정 전/후 스크린샷과 실제 앱 결과 비교를 요구하면 각 조건의 근거가 있는지 확인합니다. 확인되지 않은 조건은 추측해서 충족 처리하지 않고 승인 자료의 `Known exclusions`에 티켓 키·AC 원문 요지·누락된 근거·검증 상태를 적습니다.

절차가 허용하는 인수 조건의 제외나 검증 한계는 최종 자료에 표시하고 발행 승인에 포함합니다. 연결된 티켓이 있으면 현재 상태와 전이 목록, 팀 규칙을 항상 조회하고, PR 상태에 맞는 후속 조치를 발행 질문 하나에 함께 제안합니다.

- **상태:** 현재 상태와 다를 때 ready PR은 팀 규칙이나 트래커 근거로 확인한 리뷰 단계를, draft PR은 팀 규칙이 정한 상태를 제안합니다. [외부 확인이 남았으면](#external-confirmation) 리뷰 단계 전이는 뺍니다. 이 경우 PR 생성이 티켓을 자동으로 옮기는 프로젝트에서는 승인된 티켓 조치가 없어도 PR 생성 30초 뒤 티켓을 다시 읽고 실제 상태를 알립니다.
- **유형, 스프린트, 버전:** PR과 맞지 않으면 바꿀 값을 근거와 함께 제안합니다.
- **근거가 부족한 조치:** 제안에서 빼고 현재 값과 정하지 못한 이유를 [올리기 전에 확인할 점](#before-publishing)에 적습니다.
- **선택지:** A. PR 발행과 후속 조치(추천), B. PR만 발행, C. 보류로 나눕니다. 제안할 후속 조치가 없으면 발행과 보류만 둡니다.

승인하지 않은 조치는 실행하지 않습니다.

연결된 티켓이 없거나 트래커의 현재 상태·전이 목록을 조회할 수 없으면 후속 조치 제안을 생략하고, 부가 행동을 `N/A`와 이유로 기록한 뒤 기존 PR 발행 절차를 계속합니다. 전이를 제안하지 못했다는 이유만으로 PR을 보류하거나 도구 설치·연결을 요구하지 않습니다.

조치마다 서비스·계정·프로젝트, 정확한 티켓, 현재·목표 상태와 전이 식별자 또는 필드의 현재 값과 바꿀 값, PR 발행 성공 뒤라는 순서를 기록합니다. 상태와 전이 ID는 현재 티켓에서 확인한 값을 사용합니다. 전이 경로가 여전히 미결이면 해당 행동만 보류합니다.
발행 질문에는 그중 대상 티켓, 현재 값과 목표 값, 전이 ID와 순서를 적고, 자동화가 상태를 먼저 바꿀 수 있으면 그 점도 적습니다. 정확한 전이 자체가 이미 명시적으로 승인됐으면 재사용합니다.

PR의 URL·head·승인한 draft/ready 상태와 실제 상태의 일치 및 필수 본문·근거 발행의 성공을 검증한 뒤 전이 직전에 대상·현재 상태·전이 목록을 다시 조회합니다. 팀 규칙이나 같은 프로젝트의 티켓 이력에서 PR 생성 뒤 자동 전이가 확인되면, 자동화와 겹치지 않도록 PR을 만들고 30초가 지난 뒤에 이 조회를 합니다. 승인한 대상·현재 상태·목표 상태·전이 ID가 여전히 적용될 때만 지원된 쓰기 도구로 정확한 전이 하나를 수행하고 결과 상태를 다시 읽습니다. 승인한 필드 변경은 다시 읽은 값이 승인 자료에 적은 현재 값 그대로일 때만 바꿀 값으로 수정하고 결과를 확인합니다. 이미 목표 상태이면 추가 전이 없이 달성 상태를 보고합니다. 대상·현재 상태·전이 경로가 바뀌거나 실행 직전 조회가 실패하면 해당 행동을 보류하고 바뀐 제안이나 조회 실패를 보고합니다. 변경된 제안은 다시 확인받습니다. 응답이 유실되면 재시도 전에 실제 상태를 먼저 조회합니다. PR 생성 실패 시 전이를 실행하지 않으며, 부가 행동이 실패하거나 차단되면 성공한 PR과 나누어 보고하고, PR을 되돌리거나 요청하지 않은 댓글·메시지·다른 상태 변경을 추가하지 않습니다.
