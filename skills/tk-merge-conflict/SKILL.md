---
name: tk-merge-conflict
description: "의도 증거를 바탕으로 활성 `merge`, `rebase`, `cherry-pick`, `revert` 충돌을 해결하고 작업을 완료합니다. 활성 충돌이 없는 일반 파일 수정에는 적용하지 않습니다."
disable-model-invocation: false
argument-hint: "[<충돌 해결 요청>]"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-merge-conflict [<충돌 해결 요청>]
```

```text
/tk-merge-conflict
/tk-merge-conflict 현재 rebase의 설정 파일 충돌을 해결해 줘
```

활성 Git 작업의 충돌을 해결합니다. 일반 코드 수정은 tk-develop이 담당합니다.

## 공통 저작 품질 관문

사람이 읽는 글을 쓰거나 고칠 때만 설치된 [저작 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 먼저 읽고 적용합니다. 같은 작업에서 읽은 기준은 재사용하고 인계 전에 검사해 고칩니다. 코드·명령·식별자·기계 판독 형식·인용·고정 문구를 보존합니다. 기존 작성·검증·승인 절차에서 승인된 변경·전송·발행만 합니다.

<a id="resolve-merge-conflicts"></a>
# merge 충돌 해결

<a id="shared-references"></a>
## 공통 참조

현재 설치된 담당 스킬에서 해당 분기의 조건에 따라 기준을 읽습니다. 소유자나 자원이 없거나 일치하지 않으면
해당 작업을 중단합니다. 기억, 다른 설치본이나 승인되지 않은 설치 대신 `/tk-update dry-run`으로 갱신 방법을 확인합니다.
참조 참조는 지식으로 사용하고 업무 실행과 변경은 기존 승인 범위에서만 수행합니다.

- 사용자 결정이나 승인이 필요해 보이면 [질문 기준](../tk-questioning/references/questions.md)을 적용합니다. 질문 직전에 [참조 색인](../tk-questioning/references/overview.md)과 질문 기준을 끝까지 읽고, 전용 도구로 한 번에 하나만 묻습니다.
- 사용자에게 완료 보고, 산출물 경로 인계나 여러 속성을 비교하는 대화 응답을 전달하기 전에 [대화 전달](../tk-writing/references/delivery.md)을 읽습니다. 작업별 구체적인 출력 계약이 우선합니다.

<a id="approval-continuity"></a>
## 승인 연속성

같은 작업에 대한 유효한 승인을 턴과 자식 단계(baseline/after 포함) 전반에 재사용하고,
기존 담당자를 통해 승인된 작업만 계속합니다. 자식·baseline 근거를 반환하고 승인된 담당 작업을 재개합니다.
실제 산출물과 검증 결과로 완료를 판정합니다. 새로운 중대한 결정, 범위·권한 변경이나 사용자만 제공할 수 있는
입력이 누락된 경우에만 질문합니다. 호출과 복구된 산출물은 권한을 부여하지 않습니다. 원격 작업과
파괴적 작업에는 행동·대상에 대한 명시적 승인이 필요하며, 로컬 승인에서 추론하지 않습니다.

충돌이 있는 활성 `merge`, `rebase`, `cherry-pick` 또는 `revert` 중에만 적용합니다.
일반 수정이나 아직 시작하지 않은 작업에는 적용하지 않습니다.

<a id="contract"></a>
## 계약

처음에는 활성 작업 마커와 미병합 index 항목만 확인합니다. 둘 다 없으면 `Blocked: no active conflict`를 한 번 보고하고 출처·파일 마커·검사 조회 없이 끝냅니다. 필요한 상태나 근거를 읽을 수 없으면 `Unverifiable`, 작업 목표와 양쪽 1차 출처로 의도를 확정하지 못하면 `Blocked`입니다. 모든 명령 근거의 완료 신호를 확인해야 `Pass`입니다.

<a id="-checkpoint---stop--resolvecontinue-boundary"></a>
## 🔴 점검 지점 · 🛑 중단 · 해결/계속 경계

명시적인 충돌 해결 요청은 활성 작업 완료에 한정됩니다. `abort`, `reset --hard`, `clean`, 일반·강제 `push`, 근거 없는 일괄 삭제나 무관한 서식 변경은 별도 권한이 필요합니다. 작업 상태·모든 충돌 hunk·양쪽 1차 출처·해결 근거를 입증해야 `finalize`, `stage`, `continue`, `abort`가 가능합니다. 근거가 없으면 `Blocked`입니다.

<a id="workflow"></a>
## 워크플로

아래 명령 근거를 확인하고 검증 직전과 계속 명령 직전에 각각 작업 최신성 관문을 적용합니다. 앞 단계 결과가 없으면 멈추고, 새 충돌이 생기면 `conflict inventory`부터 다시 시작합니다.

1. `operation state`와 `conflict inventory`에서 활성 작업 종류·단계, 미병합 index, 모든 충돌 경로·마커·hunk와 기존 staged 경로를 확인합니다. 설치된 도우미의 `snapshot` 출력을 [산출물 경로](#artifact-paths)에 따른 실행 소유 임시 파일에 저장해 최신성 기준점으로 고정하고 hunk는 직접 읽습니다.
2. `intent evidence`에서 작업 메타데이터와 커밋 내용을 읽고 index stage 1/2/3을 실제 base·현재 커밋·작업 대상 또는 재적용 커밋에 대응시켜 ID와 경로를 기록합니다. `ours`와 `theirs`만으로 의도나 사용자 브랜치를 추정하지 않습니다.
3. 각 hunk의 양쪽 1차 출처(커밋 메시지, issue/PR, spec/ticket, 인접 테스트, 기존 브랜치 동작)로 의도를 확인합니다. `resolution`에서는 근거가 있는 충돌 파일만 수정해 양쪽 의도를 보존합니다. 양립하지 않으면 목표와 근거로 선택하고 절충을 기록·보고합니다. 새 동작은 만들지 않습니다.
4. `stage and verify`에서 마커 검사, 정확한 경로의 stage, 미병합 index 0건과 staged diff 확인, 관련 검증을 마친 뒤에만 `continue`를 실행합니다.
5. `receipt`에 결과를 기록하고 상태와 미검증 항목, `operation`/`verification`/`follow-up` 참조를 반환합니다.

<a id="resolution-receipt--single-evidence-record"></a>
## 해결 `receipt` · 단일 근거 기록

모든 해결 실행을 아래 단일 `receipt`에 기록합니다. 별도 결과 섹션이 아니라
`Operation` → `Resolution` → `Verification` → `Follow-up` 보고의 유일한
근거 기록입니다. 알 수 없는 값은 추측 대신 `unavailable`이나 `not run`으로 표시합니다.

```text
Operation: <merge | rebase | cherry-pick | revert> / <state + step>
Repository HEAD: <commit>
Conflict paths: <path list | none>
Index / markers: <unmerged count, marker count>
Intent basis: <source refs and hunk mapping | unavailable>
Resolution: <Path | Intent | Result rows>
Staged: <exact paths | none>
Verification: <checks and result | Unverifiable>
Continue: <exact continue command and result | not run>
Follow-up: <remaining work | none>
Status: Pass | Fail | Blocked | Unverifiable
```

<a id="command-evidence"></a>
### 명령 근거

| 근거 | 명령 계약 | 완료 신호 | 실패 경로 |
|---|---|---|---|
| 작업 상태·작업/index | [도우미](#operation-freshness-gate)의 `snapshot` 한 번으로 작업 마커(`git rev-parse --git-path`로 해석), 종류·단계·대상, HEAD, 미병합 stage, 기존 `staged` 경로와 충돌 경로의 마커 줄 수를 읽습니다. `snapshot`이 성공했으면 `git status`·`ls-files -u`를 따로 다시 조회하지 않습니다. `snapshot`이 `no active operation`으로 끝났을 때만 `git ls-files -u`를 한 번 실행합니다. | 정확히 하나의 활성 작업 종류와 단계가 출력되고, 출력된 미병합 경로를 모두 검토 목록에 올렸습니다. | 종료 코드 2의 JSON `status`는 늘 `Blocked`이므로 그대로 옮기지 않습니다. `no active operation`이고 `ls-files -u` 출력도 없을 때만 `Blocked: no active conflict`입니다. 작업 없이 미병합 항목만 있거나, 작업이 둘 이상이거나, Git·기준점 파일을 읽지 못하면 `Unverifiable`입니다. `.git/` 경로에서 추론하지 않습니다. |
| 마커 | `verify`가 처음 충돌 경로의 작업 트리와 stage된 blob에서 `<<<<<<<`·`>>>>>>>` 줄을 셉니다. `=======` 줄, `--allow`로 더한 경로, `conflict-marker-size`를 바꾼 저장소와 CRLF 파일은 hunk를 직접 읽어 확인합니다. | `markers_left`가 비었고 직접 확인한 hunk에 실제 충돌 마커가 없습니다. `markers_left` 항목이 문서·테스트 픽스처의 의도된 문자열이면 맥락과 근거를 기록하고 충돌 마커에서 제외합니다. 정상적인 Markdown 구분선은 충돌이 아닙니다. | 실제 충돌 마커가 남으면 `Fail`이며 계속하지 않습니다. |
| stage | `git add -- <supported-path...>`를 실행한 뒤 `verify`(근거를 기록한 새 경로만 `--allow`)로 다시 읽습니다. | `Fresh`(종료 코드 0): 근거가 뒷받침하는 경로만 stage되어 있고 `unmerged_left`가 비었습니다. | stage 실패나 `Fail`이면 계속하지 않고, `Stale`(작업이 사라진 경우 포함)이면 목록부터 다시 구성합니다. |
| 검증 | 관련 테스트, 빌드와 정적 검사를 실행합니다. | 명령, 결과와 범위를 기록하며, 변경과 관련된 실패가 없습니다. | 실행 불가능하면 `Unverifiable`, 실패하면 `Fail`입니다. |
| 계속 | 작업에 맞는 `git merge --continue`, `git rebase --continue`, `git cherry-pick --continue`, `git revert --continue` 중 정확히 하나를 실행합니다. | 새 충돌 없이 의도대로 작업이 끝납니다. | 실패·새 목록을 기록하고 다시 시작합니다. |

<a id="operation-freshness-gate"></a>
### 작업 최신성 관문

첫 목록에서 작업 종류, HEAD, Git이 제공한 단계·대상,
병합되지 않은 경로와 기존 `staged` 경로를 고정합니다. 해결 근거에 포함된 경로만
stage합니다. 새 경로는 그 이유와 의도 근거를 목록에 기록한 뒤에만 추가합니다.

검증·계속 전에 메타데이터, HEAD와 index를 다시 읽습니다. 작업이
사라지거나 종류·단계·HEAD가 바뀌거나 검토하지 않은 미병합 내용 또는 `staged` 내용이 나타나면,
이전 해결은 오래된 상태입니다. 목록, 근거와 검증을 다시 구성합니다.
원인을 알 수 없는 변동은 `Unverifiable`입니다. 사라진 작업을 이번 실행에서 완료했다고
주장하지 않습니다.

도우미의 `verify`가 이 재확인과 마커 검사를 한 번에 수행합니다.

```sh
python3 /absolute/installed-skills/tk-merge-conflict/scripts/conflict_state.py snapshot --repo <worktree> > <snapshot.json>
python3 /absolute/installed-skills/tk-merge-conflict/scripts/conflict_state.py verify --repo <worktree> --snapshot <snapshot.json> [--allow <의도를 기록한 새 경로>]
```

`snapshot`은 작업 종류(`merge`, `rebase`, `am`, `cherry-pick`, `revert`), rebase·am 단계, 대상 커밋, HEAD, 경로별 미병합 stage, 기존 `staged` 경로의 blob과 충돌 경로의 `<<<<<<<`·`>>>>>>>` 줄 수를 JSON으로 출력합니다. 하위 디렉터리에서 실행해도 worktree 최상위 기준으로 읽습니다. `verify`는 다음 순서로 판정합니다.

- `Stale`(종료 코드 1): 작업이 사라졌거나 종류·단계·HEAD가 바뀌었거나, stage가 달라졌거나 새로 나타난 미병합 경로가 있거나, 처음 충돌 경로와 `--allow` 밖의 `staged` 경로·내용이 새로 생겼습니다. 목록부터 다시 구성합니다.
- `Fail`(종료 코드 1): 처음 충돌 경로의 작업 트리나 stage된 blob에 마커 줄이 남았거나 미병합 경로가 남았습니다.
- `Fresh`(종료 코드 0): 위 두 조건이 모두 없습니다.

`snapshot`에서 활성 작업이 없거나, 어느 명령에서든 작업이 둘 이상이거나 Git·기준점 파일을 읽지 못하면 `Blocked` JSON을 표준 오류로 내고 종료 코드 2를 반환하므로 위 실패 경로를 따릅니다. 마커는 기본 7자 크기만 셉니다. `conflict-marker-size`를 바꾼 저장소, `=======` 줄, hunk 내용과 의도는 직접 확인합니다.

<a id="completion-report"></a>
## 완료 보고

사용자에게 보내는 마지막 응답은 [종결 카드](../tk-writing/references/delivery.md#closure-card)로 시작합니다. 제목은 `🧩 충돌을 해결했습니다`, 진행 줄은 `충돌 해결 → 검증 → 마무리 → push`입니다. `push`는 요청받았을 때만 넣습니다.

비어 있지 않은 섹션만 `Operation`, `Resolution`, `Verification`, `Follow-up` 순서로 사용합니다.
`Operation`에는 `kind`, `state`, `stage`, `status`, 미검증 항목, `reference`와
`continue` 결과를 넣습니다. `Resolution`에는 충돌, 의도와 선택한 결과를 넣고, `Verification`에는
테스트, 마커 검사와 index 검사를 넣습니다. `Follow-up`에는 남은 작업만 넣습니다. 원격 발행에는
별도 요청이 필요합니다.

해결한 충돌 경로가 여러 개라면 `Resolution`을 간결한 `Path | Intent | Result`
표로 표시합니다. 사용자에게 중요한 행이 하나뿐이면 문장으로 작성합니다. 해결 결과부터 제시하고
행을 반복하거나 메타데이터를 덧붙이지 않습니다. 복합 의도, 해결한 경로 그룹과
검증을 짧은 행·목록으로 요약합니다. 여러 경로가 같은 의도를 공유하면 하나의
의도·결과 행으로 묶고 해당 행이 다루는 정확한 경로를 인용합니다.

<a id="artifact-paths"></a>
## 산출물 경로

승인된 산출물 쓰기, checkout·전송이나 임시 입력 소비 전에
[산출물 경로](../tk-ask-repo/references/output-paths.md)를 읽습니다. 저장소 임시 파일은 소유권과 nonsymlink 경계를 확인한 worktree 상태 경로에 둡니다. 검사에 실패하면 해당 파일 분기를 중단합니다. 명시적인 최종 목적지와
담당자별 기본값을 보존합니다. 미리 채워진 입력은 완료된 입력이 아닙니다.
정리는 기록된 리터럴 형태의 해석 완료된 실행 소유 절대 경로만 대상으로 하며, cwd 상대 경로나 glob을 사용하지 않습니다.
