---
name: tk-pr-rebase
description: "특정 PR의 기준 브랜치 변경이나 충돌에 rebase가 필요할 때 사용합니다. 활성 `tk-pr-sweep` 또는 `tk-pr-respond`가 정확한 PR/base/head와 승인된 rebase 범위를 넘기는 handoff도 받습니다. 일반 브랜치 작업과 rebase 근거가 확인되지 않은 리뷰 대응에는 자동 적용하지 않습니다."
disable-model-invocation: false
argument-hint: "<PR 또는 저장소>"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-pr-rebase <PR 또는 저장소>
```

```text
/tk-pr-rebase PR #42를 main 기준으로 rebase해 줘
/tk-pr-rebase PR #42의 base를 develop로 바꿀 수 있는지 확인해 줘
```

지정한 PR의 base와 head를 확인합니다. rebase와 원격 갱신은 각 행동의 승인 범위에서 수행합니다.

## 공통 저작 품질 관문

사람이 읽는 글을 쓰거나 고칠 때만 설치된 [저작 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 먼저 읽고 적용합니다. 같은 작업에서 읽은 기준은 재사용하고 인계 전에 검사해 고칩니다. 코드·명령·식별자·기계 판독 형식·인용·고정 문구를 보존합니다. 기존 작성·검증·승인 절차에서 승인된 변경·전송·발행만 합니다.

<a id="rebase-one-pr"></a>
# PR 하나의 rebase

<a id="shared-references"></a>
## 공통 참조

현재 설치된 담당 스킬에서 해당 분기의 기준을 읽습니다. 소유자나 자원이 없거나 일치하지 않으면 해당 작업을 중단합니다. 기억, 다른 설치본, 미승인 설치로 대체하지 않고 `/tk-update dry-run`으로 갱신 방법을 확인합니다. 참조는 지식으로 사용하고 실행과 변경은 기존 승인 범위에서만 수행합니다.

- 사용자 결정이나 승인이 필요해 보이면 [질문 기준](../tk-questioning/references/questions.md)을 적용합니다. 질문 직전에 [참조 색인](../tk-questioning/references/overview.md)과 질문 기준을 끝까지 읽고, 전용 도구로 한 번에 하나만 묻습니다.
- 사용자에게 완료 보고, 산출물 경로 인계나 여러 속성을 비교하는 대화 응답을 전달하기 전에 [대화 전달](../tk-writing/references/delivery.md)을 읽습니다. 작업별 출력 계약이 우선합니다.

<a id="approval-continuity"></a>
## 승인 연속성

같은 작업의 유효한 승인은 턴과 자식 단계(baseline/after 포함)에도 재사용합니다. 기존 담당자를 통해 승인된 작업만 계속하고 자식·baseline 근거를 반환한 뒤 승인된 담당 작업을 재개합니다. 완료는 실제 산출물과 검증 결과로 판정하며, 호출과 복구된 산출물은 근거로 사용하고 기존 권한을 유지합니다. 새로운 중대한 결정, 범위·권한 변경이나 사용자만 제공할 입력이 누락된 경우에만 질문합니다. 원격 작업과 파괴적 작업은 로컬 승인과 별개로 정확한 행동·대상의 명시적 승인을 받은 뒤에 수행합니다.

`/tk-pr-rebase`, `$tk-pr-rebase`, 호스트 스킬 선택기 또는 활성 `tk-pr-sweep`이나 `tk-pr-respond`의 정확히 승인된 rebase 인계를 통해서만 시작합니다.
일반적인 브랜치 `rebase`, 단순한 `conflict marker edit`나 일반 리뷰 대응에는 자동 적용하지 않습니다.

PR 하나의 정확한 `base/head rebase`, `conflict resolution`, `verification`과 범위가 제한된 `force-with-lease`를 담당합니다.
`merge`, `close`, `tag`, `release`나 무관한 피드백 구현은 수행하지 않습니다.

<a id="fresh-identity-and-workspace"></a>
## 최신 신원과 워크스페이스

시작할 때 저장소·인증 신원·열린 PR 번호, base와 head 각각의 저장소/ref/SHA, 리뷰·스레드·검사, 로컬 브랜치·HEAD·활성 Git 작업과 워크스페이스 출처를 새로 읽습니다. base 업데이트 권고·실행 전 [PR base와 rebase 준비 상태](references/rebase-readiness.md)를 적용합니다. 신원·소유권이 모호하거나 fork 발행 경계의 안전성을 입증할 수 없으면 변경 전에 `Blocked`로 중단합니다.

생성 전에 저장소 루트, 브랜치·HEAD, linked worktree 여부와 submodule 상태를 설치된 `tk-ask-repo/scripts/worktree_snapshot.py snapshot --repo <checkout>` 한 번으로 확인합니다. 출력의 `linked_worktree`는 submodule을 제외한 판정이며 PR 소유권은 별도로 입증합니다. 출력 항목과 `Blocked`·`facts_error`일 때 Git 명령으로 확인하는 방법은 [작업 공간 안전](../tk-develop/references/local-execution.md#workspace-safety)에 있습니다.

확인한 PR head SHA를 `old_head`로 두고 해당 PR/head에 새로 할당된 전용 격리 워크스페이스에서만 rebase합니다.

- 호스트가 이미 배정한 전용 공간은 출처를 확인해 재사용합니다. 호스트가 수명주기를 관리하므로 이 스킬은 제거·prune·이동 등 정리를 하지 않습니다.
- 새로 만들어야 하면 현재 작업이나 Sweep 인계의 생성 승인과 사용자의 별도 동의 규칙을 확인합니다. 기존 승인을 재사용하고 빠진 결정만 생성 전에 받습니다. 생성·초기화 경로를 정하기 전 [호스트 workspace와 setup 경계](../tk-develop/references/workspace-setup.md)를 읽습니다.
- 현재 도구 목록에서 에이전트가 호출할 수 있는 호스트 기본 기능을 먼저 확인해 사용합니다. 안전한 기능이 없을 때만 [공통 폴백](../tk-develop/references/workspace-setup.md#workspace-setup-fallback)과 해당 Sweep 행의 기존 결정을 적용합니다. 수동 `git worktree`는 설정 커밋 없이 정확한 `old_head`에서 시작하고 경로·브랜치 충돌과 무관한 작업을 피합니다.

생성·재사용 후 경로, 브랜치 또는 detached 상태와 HEAD를 다시 읽습니다. 전용 격리와 깨끗한 상태, 로컬 `HEAD == old_head`를 입증할 수 없으면 변경 전에 `Blocked`를 반환합니다.

생성·재사용 직후와 rebase 직전의 워크스페이스 재확인은 설치된 도우미 한 번으로 수행합니다. 도우미는 PR을 다시 읽고, linked worktree 여부(submodule 제외), 메인 checkout·Git 공통 디렉터리 밖의 경로, 깨끗한 작업 트리, 활성 Git 작업 없음, 로컬 HEAD와 원격 PR head가 모두 `old_head`인지, `old_head`가 워크스페이스에 있는지 확인합니다. rebase 직전 호출에는 `--fetched`를 붙여 현재 base ref SHA도 fetch돼 있는지 확인합니다.

```sh
python3 /absolute/installed-skills/tk-pr-rebase/scripts/base_readiness.py --repo <owner>/<repo> --number <PR> --workspace <path> --old-head <full-sha> [--fetched]
```

`status`가 `Blocked`이면(종료 코드 2) 변경 전에 `Blocked`를 반환합니다. 워크스페이스 관문 실패는 `workspace.problems`에, PR 조회 실패나 닫힌 PR은 `error`에 이유가 있습니다. 출력의 `workspace.branch`, `workspace.head`와 `base.current_sha`를 기록하고 `base.current_sha`를 `base_sha`로 씁니다. 출력의 `verdict`가 직전 평가와 다르면 준비 상태를 다시 평가합니다. 이 도우미는 신원·리뷰·스레드·검사와 워크스페이스의 PR 소유권을 판정하지 않으므로 이 항목들은 따로 확인합니다. 도우미를 쓸 수 없으면 아래 확인을 직접 수행합니다.

격리를 확인한 뒤 승인된 전용 공간에서 정확한 원격 head와 최신 base를 fetch합니다. 최초 `old_head`는 유지하고 `base_sha`, 전체 head ref, remote와 예상 force-with-lease를 고정합니다. rebase 직전에 시작 시 확인한 신원·열린 PR·양쪽 ref와 SHA·리뷰·스레드·검사·로컬 상태를 새로 읽습니다. fetch한 head·현재 로컬 HEAD·원격 PR head가 모두 최초 `old_head`와 같고, fetch한 `base_sha`가 최신 PR base인지 확인합니다. base가 바뀌면 준비 상태도 다시 평가합니다. 값이 다르거나 최신성·승인 범위를 입증하지 못하면 변경 전에 `Blocked`를 반환합니다.

<a id="rebase-and-conflict"></a>
## rebase와 충돌

정확한 `base_sha` 위로 rebase합니다. 충돌이 나면 해결하기 전에 [tk-merge-conflict](../tk-merge-conflict/SKILL.md)를 읽고 의도·index·마커·검증 계약을 적용합니다. 의미가 모호하면 선택을 보류합니다. 충돌 직후 `snapshot`으로 상태를 기록하고, 해결한 경로를 stage한 뒤 `git rebase --continue` 직전에 `verify`로 다시 확인합니다. 다음 커밋에서 또 충돌하면 새로 기록합니다.

```sh
python3 /absolute/installed-skills/tk-merge-conflict/scripts/conflict_state.py snapshot --repo <worktree> > <snapshot.json>
python3 /absolute/installed-skills/tk-merge-conflict/scripts/conflict_state.py verify --repo <worktree> --snapshot <snapshot.json>
```

Git 작업 완료, 깨끗한 워크스페이스와 index, 새 HEAD의 조상인 `base_sha`, 의도한 커밋·diff 보존과 관련 테스트·검사 통과를 검증합니다. 재작성할 필요가 없으면 강제 push하지 않습니다.

<a id="standalone-publication"></a>
## 독립 실행의 발행

명시적인 독립 호출이 자동으로 허용하는 범위는 로컬 rebase뿐입니다.
원격 발행 전에 정확한 PR/base/head, 이전·새 SHA, 검증, 정확한 lease/refspec,
답글·스레드 행동과 제외 사항을 활성 승인 자료에 기록합니다. 같은 턴의 단순한 자료는
충실하게 유지하고 다시 읽을 수 있다면 대화에 보관합니다. 단일 파일 `<state-root>/pr-rebase.md`는 명시적인 `save`,
여러 턴에 걸친 인계·복구, 복잡한 충돌 상태 또는 호스트가 정확한 자료를 유지할 수 없을 때만 사용합니다. 실행별
보관 파일은 만들지 않습니다. 파일을 사용하면 이 담당자의 오래된 완료 내용을 원자적으로 교체하고 다시 읽습니다.

<a id="-checkpoint---stop--standalone-publication-boundary"></a>
## 🔴 점검 지점 · 🛑 중단 · 독립 실행 발행 경계

사용자에게 단순히 산출물을 읽으라고만 하지 않습니다. 변경된 내용, 검증한 내용과
정확히 어떤 발행을 수행할지를 자연스럽게 요약합니다. 이 대상에 대한 rebase와 push를 명시적으로 허용한 사전 요청을 재사용하며, 발행 권한이 없을 때만 한 번 질문합니다.
원격 쓰기 직전에 저장소·신원·열림 상태·base·head·refspec·lease를 재확인할 수 없거나
중대한 변동으로 승인이 무효화되면 즉시 중단합니다.

발행에는 정확한 `--force-with-lease=<full-head-ref>:<old_head>`만 허용합니다.
일반 `--force`는 금지합니다.

<a id="execution-under-a-parent-skill"></a>
## 상위 스킬 아래에서 실행

활성 `tk-pr-sweep` 또는 `tk-pr-respond`의 인계에서 저장소·PR, base와 head 각각의 저장소/ref/SHA, rebase 경로, 발행 대상 브랜치·경로와 제한된 이력 재작성 발행 승인을 확인합니다. 유효한 승인은 재사용합니다.

자식 실행 직전에 PR/base/head와 인계받은 새 전용 워크스페이스의 경로·HEAD·PR 귀속 근거를 대조합니다. 승인·경로·HEAD·출처가 누락되거나 오래됐거나 base/head가 승인 범위 밖으로 바뀌면 변경 전에 해당 PR만 `Blocked`로 반환합니다. 자식은 검증한 호스트 공간 또는 안전한 수동 대체 경로에서 실행합니다. 호스트 공간에 수동 worktree를 중첩하거나 상위의 `main`·`develop` checkout을 PR 브랜치로 바꾸지 않습니다.

자식은 리뷰 답글·해결 처리를 상위에 맡기며 `<state-root>/pr-sweep.md`, `<state-root>/pr-respond.md`, `<state-root>/pr-rebase.md`를 만들지 않습니다. 상위에는 저장소/PR, 사용한 `base_sha`와 `old_head`, 검증한 `new_head`, 테스트·검사, 정확한 lease/refspec, 남은 충돌·발견 사항과 상태만 간결하게 반환합니다. `tk-pr-respond`에는 `new_head`를 예상 전이로 전달합니다. 상위는 계속하기 전에 PR을 새로 읽고 해당 head에서 피드백·스레드 근거를 다시 구성합니다.

<a id="after-publication"></a>
## 발행 후

원격 PR head가 `new_head`인지 검증하고 모든 스레드·리뷰·검사를 새로 읽습니다. 미해결 사항을 완료로 보고하지 않습니다. 독립 실행에서는 rebase로 실제 충족된 리뷰 스레드에만 답글을 달거나 해결 처리합니다. 자식은 최신 상태를 상위에 반환합니다.

필요하다면 작성자, 인증된 사용자, 봇과 여전히 유효한 승인자를 제외한 기존 인간 리뷰어에게 리뷰를 재요청합니다.
생성한 GitHub 댓글은 `_🤖 본 코멘트는 AI가 작성했습니다._`로 끝냅니다.

<a id="status"></a>
## 상태

| 상태 | 의미 |
| --- | --- |
| `Pass` | 최신 근거가 정확한 rebase와 필수 발행을 확인합니다. |
| `Pending` | 독립 실행의 발행 승인을 기다립니다. |
| `Blocked` | 신원, 권한, 의미상 충돌이나 최신성이 안전하게 해결되지 않았습니다. |
| `Unverifiable` | 필요한 Git·GitHub 근거를 읽을 수 없습니다. |
| `Fail` | 로컬이나 원격 작업이 실패했으며 정확하게 적용된 상태를 보고해야 합니다. |

관찰하지 않은 답글·해결 처리·리뷰·검사 상태에 대해 성공을 주장하지 않습니다.

사용자에게 보내는 마지막 응답은 [종결 카드](../tk-writing/references/delivery.md#closure-card)로 시작합니다. 진행 줄은 `rebase → 검증 → push → CI`입니다. 제목은 push한 뒤 원격 head가 `new_head`인지 확인했으면 `🔀 rebase해서 PR에 올렸습니다`, `Pending`이면 `⏳ 로컬에서 rebase했고 push 승인을 기다립니다`, 사용자가 로컬까지만 요청했으면 `🔀 로컬에서 rebase를 마쳤습니다`, 재작성할 필요가 없었으면 `🔀 이미 최신 기준 위에 있어 rebase하지 않았습니다`입니다. 진행 줄에는 맡은 단계만 쓰고, rebase하지 않았으면 생략합니다.

<a id="artifact-paths"></a>
## 산출물 경로

승인된 산출물 쓰기, checkout·전송이나 임시 입력 소비 전에
[산출물 경로](../tk-ask-repo/references/output-paths.md)를 읽습니다. 저장소 임시 파일은 소유권과 nonsymlink 경계를 확인한 worktree 상태 경로에 둡니다. 검사에 실패하면 해당 파일 분기를 중단합니다. 명시적인 최종 목적지와
담당자별 기본값을 보존합니다. 미리 채워진 입력은 완료된 입력이 아닙니다.
정리는 기록된 리터럴 형태의 해석 완료된 실행 소유 절대 경로만 대상으로 하며, cwd 상대 경로나 glob을 사용하지 않습니다.
