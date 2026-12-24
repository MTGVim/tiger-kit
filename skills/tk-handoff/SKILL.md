---
name: tk-handoff
description: "현재 작업의 인수인계 스냅샷을 파일로 저장하거나 기존 스냅샷을 선택해 재개합니다. 인자 없는 호출은 반드시 파일을 생성합니다. 일반 현황 질문에는 적용하지 않습니다."
disable-model-invocation: false
argument-hint: "[<주제> | resume [<경로>]]"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-handoff [<주제> | resume [<경로>]]
```

- `resume [<경로>]` · 경로를 지정한 인수인계를 복원합니다. 경로를 생략하면 기존 파일에서 선택합니다.

```text
/tk-handoff
/tk-handoff resume
```

인자 없는 호출은 인수인계 파일을 작성합니다. 재개 시에는 저장된 승인 범위를 확인합니다.

## 공통 저작 품질 관문

사람이 읽는 글을 쓰거나 고칠 때만 설치된 [저작 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 먼저 읽고 적용합니다. 같은 작업에서 읽은 기준은 재사용하고 인계 전에 검사해 고칩니다. 코드·명령·식별자·기계 판독 형식·인용·고정 문구를 보존합니다. 기존 작성·검증·승인 절차에서 승인된 변경·전송·발행만 합니다.

일반 현황 질문·문서 요약·평범한 “계속”에는 자동 적용하지 않습니다. `현황만`, `output`, `strategy`나 주제·경로 안의 단어를 별도 명령으로 해석하지 않습니다.
<a id="handoff"></a>
# 인수인계

<a id="shared-references"></a>
## 공통 참조

현재 설치된 소유 스킬에서 해당 분기 조건에 따른 기준을 읽습니다. 소유 스킬이나 자원이 없거나
일치하지 않으면 해당 행동을 중단합니다. 기억, 다른 설치본이나 승인받지 않은 설치를 이용하지 말고
`/tk-update dry-run`으로 갱신 방법을 확인합니다. workflow 실행과 변경은 기존 승인 범위에서만 수행합니다.

- 사용자 결정이나 승인이 필요해 보이면 [질문 기준](../tk-questioning/references/questions.md)을 적용합니다. 질문 직전에 [참조 색인](../tk-questioning/references/overview.md)과 질문 기준을 끝까지 읽고, 전용 도구로 한 번에 하나만 묻습니다.
- 사용자에게 완료 보고, 산출물 경로 인계나 여러 속성을 비교하는 채팅 응답을 전달하기 전에 [채팅 전달](../tk-writing/references/delivery.md)을 읽습니다. 해당 작업의 구체적인 출력 계약이 우선합니다.

<a id="ui-evidence"></a>
## UI 근거

기존 UI 문구는 언어·대소문자·문장부호·공백을 보존하고 제안 문구와 구분합니다. 확인된 근거가 있는 탐색 경로만 안내합니다.
UI 문구·경로를 인용·검증·전달할 때 [UI 근거](../tk-verify/references/ui-evidence/references/ui-evidence.md)를 읽고, 대상에 맞는 근거와 충돌·미확인 사항을 보존합니다.
전달만 하는 분기는 이미 수집한 근거만 전달하고, 새 수집은 담당자의 기존 조사 권한 안에서만 수행합니다. UI와 관련된 분기에서만 이 참조를 읽습니다.

<a id="approval-continuity"></a>
## 승인 연속성

같은 작업에 대한 유효한 승인을 턴과 자식 단계 사이에서 재사용합니다. 변경 전 기준·변경 후 단계도
포함하며, 기존 담당자를 통해 승인된 작업만 계속합니다. 자식 단계·변경 전 기준 근거를 반환하고
승인된 담당 작업을 재개합니다. 실제 산출물과 검증 결과로 완료를 판정합니다. 새로운 중대한 결정, 범위·권한 변경이나
사용자만 제공할 수 있는 누락 입력이 있을 때만 질문합니다. 호출과 복구된 산출물은 권한을 부여하지
않습니다. 원격 행동과 파괴적 행동은 로컬 승인과 별개로 정확한 행동·대상의 명시적 승인을 받은 뒤에 수행합니다.

- 명시적인 `resume`은 [인수인계 재개](references/resume.md)에 따라 지정한 파일을 읽거나 후보를 선택합니다. 작성·재개 경계에서 현재 Git 근거와 작업 식별자·승인 범위를 확인한 뒤 원래 작업을 계속합니다.
- 그 외 명시 호출은 주제 지정 여부와 관계없이 **새 인수인계 파일을 작성**합니다. 현재 세션의 접근 가능한 근거만 사용하고 저장·재독 및 짧은 보고 후 턴을 종료합니다. 현황 요약만으로 마치지 않습니다.

현재 작업에 Seed가 있으면 [공통 Seed 경로 계약](../tk-develop/references/seed-files.md)에 따라 정본 `<state-root>/SEED.md`와 기존 소문자 파일의 식별 정보, 경로와 상태를 확인합니다. 관련 없거나 모호한 Seed는 제외합니다. 계약은 복사하지 않고 정확한 경로와 절을 참조합니다. direct/no-Seed라면 새 Seed 없이 `Seed: none`을 명시합니다. 두 경우 모두 Handoff 자체에 목표, 범위·제외 사항, AC와 확인된 승인 경계를 남깁니다.

<a id="new-handoff"></a>
## 새 인수인계

명세 항목은 원문 그대로 인용하고 출처·절을 남깁니다. 단위 변경·치환 등 해석은 별도 `inferred` 항목으로 기록하고 승인 여부를 구분합니다. 원문 미확인은 명시합니다.

현재 저장소에서 실제 변경 파일, 실행한 명령과 검증 결과, 끝낸 일과 남은 일, 차단 요인과 다음 행동을 확인합니다.

다음 행동에 영향을 주는 실패는 실제 실행한 명령 또는 접근, 당시 조건, 관찰한 오류, 확인된 원인·해결책과 근거를 기존 실행·검증 항목이나 `Resume hints`에 남깁니다. 추정 원인과 미실행 해결책의 상태를 표시합니다.

관찰한 사실만 `verified`로, 사용자와 확인한 결정만 `confirmed`로 표시합니다.
실행하지 않은 명령, 이전 주장과 모델의 추론은 `unverified`입니다.

저장소와 **정확한 worktree 절대 경로**, 확인한 호스트 세션·Task 식별자를 적습니다. 사용자가 지정한 주제를 우선하고, 없으면 현재 목표·Task 이름에서 추출합니다. 파일명에는 짧은 소문자 영문 `kebab-case`를 씁니다. 실제 목표가 불분명할 때만 필요한 주제와 맥락을 묻습니다. 아래 스냅샷 저장 절차를 따릅니다.

Handoff에는 적어도 다음 의미를 보존합니다.

```text
Topic: <current work item, not guessed>
Created at: <local ISO 8601 timestamp with timezone offset>
Worktree: <verified absolute worktree root>
Session/Task: <verified identifiers | unverified>
Goal/Seed: <seed path 또는 current goal reference>
Status: pending | in_progress | completed | aborted | Blocked | Unverifiable
Repository state: <branch, HEAD, worktree>
Decisions: <confirmed progress-relevant decisions>
Approval boundary: <confirmed prior approvals, exact targets, unapproved actions>
Changed files: <observed paths | none>
Commands: <actually executed commands | none>
Verification: <check/result/evidence>
Completed work: <done items | none>
Remaining work: <unfinished items | none; criterion IDs must include definitions or exact definition file paths>
Open questions: <required decisions | none>
Risks: <remaining failure/regression risk>
Owner skill: <verified owner skill and remaining generation/verification/delivery phase | none>
Next step: <one executable immediate action>
Resume hints: <owner phase plus environment/order/command hints>
Disposition: reported | applied | pending
```

`Remaining work`에서 이전 세션에만 정의된 기준 ID를 참조할 때는 각 ID마다 실행 가능한 한 줄 정의 또는 정의가 있는 정확한 파일 경로를 함께 적습니다. ID 이름만 남겨 재개한 세션이 기준을 재구성하도록 하지 않습니다.

`Disposition`은 이 인수인계에 기록된 작업을 설명합니다. 조사·보고 전용 작업은 `reported`,
이미 수행한 승인된 변경은 `applied`, 아직 적용하지 않은 제안은 `pending`입니다. 권한을 부여하지 않습니다.

<a id="-checkpoint---stop--writeresume-boundary"></a>
## 🔴 CHECKPOINT · 🛑 STOP · 작성·재개 경계

새 `Handoff`를 작성하거나 `resume`을 계속하기 전에 다음을 확인합니다.

- branch, HEAD, worktree와 필요한 근거를 새로 읽습니다. 새 Handoff가 미리 존재할 필요는 없으며, 선택적인 Seed가 없는 것도 정당할 수 있습니다. 재개할 때는 참조한 Handoff와 작업에 연결된 Seed를 읽을 수 있어야 합니다. 필요한 산출물이 없거나 읽을 수 없으면 `Unverifiable`이며, 추측으로 재구성할 권한이 생기는 것은 아닙니다.
- 근거가 충돌하면 STOP하고 `Blocked`로 표시하며, `Seed` 계약에 변동이 있어도 동일하게 처리합니다. 두 조건 모두 `Handoff` 안에서 해결하지 않습니다.
- [저장 절차](#handoff-snapshots)를 마친 뒤에만 성공으로 보고합니다.
- 제품, Git이나 원격 발행의 승인 경계에서는 STOP합니다. 산출물은 해당 권한을 부여하지 않습니다.
- 위 조건에 해당하지 않으면 일상적인 산출물 갱신에 추가 질문을 하지 않고 계속합니다.

<a id="output"></a>
## 출력

새 `handoff`를 성공적으로 생성한 뒤에는 채팅에 경로, 현재 상태와 다음 행동만 짧게 표시합니다.
이때 [종결 카드](../tk-writing/references/delivery.md#closure-card)를 씁니다. 제목은 `🤝 인수인계 파일을 저장했습니다`, 결과물은 파일 경로이고 진행 줄은 생략합니다. 현재 상태와 다음 행동은 카드 아래에 씁니다.
`Handoff` 본문 전체나 근거 대장을 출력하지 않습니다.

재개할 때는 완료한 작업, 남은 작업, 차단 요인과 바로 다음 행동을 사람이 이해하기 쉽게 설명합니다.

<a id="artifact-paths"></a>
## 산출물 경로

인수인계는 [저장 절차](#handoff-snapshots)만으로 저장합니다. 그 밖의 산출물 작성, checkout·전송이나 임시 입력 소비 전에
[산출물 경로](../tk-ask-repo/references/output-paths.md)를 읽습니다. 저장소 임시 작업에는 소유권이
nonsymlink인 실행 소유 경로를 사용합니다. 점검에 실패하면 해당 파일 분기를
중단합니다. 명시적인 최종 목적지와 담당자별 기본값을 보존합니다. 미리 채워진 입력은 완료된 입력이 아닙니다.
정리 대상은 기록된 리터럴 형태의 해석된 절대 경로 중 해당 실행이 소유한 경로뿐입니다.
cwd 상대 경로나 glob은 사용하지 않습니다.

<a id="handoff-snapshots"></a>
## Worktree별 인수인계 스냅샷

```sh
S="<설치된 스킬 폴더>/tk-ask-repo/scripts/worktree_state.py"; W="<worktree 절대 경로>"; N="$(date +%Y%m%d-%H%M%S)-<topic>"
python3 "$S" create --repo "$W" --scope handoffs && python3 "$S" state-write --repo "$W" --path "handoffs/$N.md" <<'HANDOFF_END'
<본문>
HANDOFF_END
```

- 저장할 때마다 새 파일을 만듭니다. 0으로 끝나면 배타적 발행과 다시 읽기까지 끝났습니다. `Created at`에는 시간대 오프셋을 남깁니다.
- 이름이 겹치면(`does not match --expect`) `N`에 `-02`, `-03`을 붙이고, 잠금 충돌이면 잠시 뒤 다시 실행합니다. 잠금이 계속 남으면 `Blocked`입니다.
- Git 밖에서는 [상태 경로](../tk-ask-repo/references/repository/references/worktree-state.md)의 폴더와 잠금을 쓰고, 대상이 없을 때만 배타적·원자적으로 발행해 다시 읽습니다.
- 장기 작업 인계를 명시적으로 요청한 경우에만 [장기 전략](references/strategy.md)에 따라 새 스냅샷과 짝을 이루는 고유한 별도 전략 문서를 연결합니다.
- 같은 worktree의 여러 세션이 디렉터리를 공유합니다. 단일 `latest` 포인터, 전역 상태 파일, 자동 정리 규칙이나 별도 DB를 만들지 않습니다. 작업 공간 삭제 뒤에도 필요하면 사전에 별도 목적지에 보관합니다.
- 기존 `.tigerkit/handoff.md`는 읽기 전용 재개 후보로만 보존합니다. 이전에 홈에 저장한 인수인계는 `resume <path>`에 절대 경로를 지정합니다. 과거 `Goal run:` 기록은 정확한 장부 경로와 원래 승인·Git 상태를 읽기 전용으로 대조합니다. 폐기된 실행기를 재개하거나 일반 Handoff만으로 해당 작업을 실행하지 않으며, 필요하면 새 계획 준비를 별도로 요청합니다.
