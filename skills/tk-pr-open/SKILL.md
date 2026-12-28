---
name: tk-pr-open
description: "검증된 현재 브랜치 `commit`을 하나의 GitHub `pull request` 또는 필요한 경우 reviewable `stacked PR`로 준비·발행하며, 원격 발행은 정확한 작업 범위·대상에 대한 명시적 승인을 확인합니다. 기존 PR에 로컬 이미지·GIF·WebP·MP4만 첨부해 달라는 요청도 처리합니다."
argument-hint: "[<저장소 또는 브랜치> | <PR과 로컬 미디어 경로>]"
disable-model-invocation: false
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit, mattpocock/skills
    relationship: adapted
    upstream-skill: pr
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-pr-open [<저장소 또는 브랜치> | <PR과 로컬 미디어 경로>]
```

```text
/tk-pr-open 현재 브랜치의 PR을 준비해 줘
/tk-pr-open feature/settings 브랜치에서 draft PR을 준비해 줘
/tk-pr-open PR #42 본문에 ./screen.png를 첨부해 줘
```

검증한 커밋으로 PR을 준비합니다. 원격 발행은 정확한 범위와 대상에 대한 명시적 승인이 필요합니다. 기존 PR에 이미지나 영상만 올릴 때는 제목과 다른 본문을 그대로 둡니다.

## 공통 저작 품질 관문

사람이 읽는 글을 쓰거나 고칠 때만 설치된 [저작 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 먼저 읽고 적용합니다. 같은 작업에서 읽은 기준은 재사용하고 인계 전에 검사해 고칩니다. 코드·명령·식별자·기계 판독 형식·인용·고정 문구를 보존합니다. 기존 작성·검증·승인 절차에서 승인된 변경·전송·발행만 합니다.

<a id="open-pr-publication"></a>
# PR 발행

<a id="shared-references"></a>
## 공통 참조

현재 설치된 담당 스킬에서 해당 분기의 조건에 따라 기준을 읽습니다. 소유자나 자원이 없거나 일치하지 않으면
해당 작업을 중단합니다. 기억, 다른 설치본이나 승인되지 않은 설치 대신 `/tk-update dry-run`으로 갱신 방법을 확인합니다.
참조는 지식으로 사용하고 워크플로 실행과 변경은 기존 승인 범위에서만 수행합니다.

- 사용자 결정이나 승인이 필요해 보이면 [질문 기준](../tk-questioning/references/questions.md)을 적용합니다. 질문 직전에 [참조 색인](../tk-questioning/references/overview.md)과 질문 기준을 끝까지 읽고, 전용 도구로 한 번에 하나만 묻습니다.
- 사용자에게 완료 보고, 산출물 경로 인계나 여러 속성을 비교하는 대화 응답을 전달하기 전에 [대화 전달](../tk-writing/references/delivery.md)을 읽습니다. 작업별 구체적인 출력 계약이 우선합니다.

<a id="ui-evidence"></a>
## UI 근거

기존 UI 문구는 언어·대소문자·문장부호·공백을 보존하고 제안 문구와 구분합니다. 확인된 근거가 있는 탐색 경로만 안내합니다.
UI 문구·경로를 인용·검증·전달할 때 [UI 근거](../tk-verify/references/ui-evidence/references/ui-evidence.md)를 읽고, 대상에 맞는 근거와 충돌·미확인 사항을 보존합니다.
전달만 하는 분기는 이미 수집한 근거만 전달하고, 새 수집은 담당자의 기존 조사 권한 안에서만 수행합니다. UI와 관련된 분기에서만 이 참조를 읽습니다.

<a id="approval-continuity"></a>
## 승인 연속성

같은 작업에 대한 유효한 승인을 턴과 자식 단계(baseline/after 포함) 전반에 재사용하고,
기존 담당자를 통해 승인된 작업만 계속합니다. 자식·baseline 근거를 반환하고 승인된 담당 작업을 재개합니다.
실제 산출물과 검증 결과로 완료를 판정합니다. 새로운 중대한 결정, 범위·권한 변경이나 사용자만 제공할 수 있는
입력이 누락된 경우에만 질문합니다. 호출과 복구된 산출물은 근거로 사용하고 기존 권한을 유지합니다. 원격 작업과
파괴적 작업은 로컬 승인과 별개로 정확한 행동·대상의 명시적 승인을 받은 뒤에 수행합니다.

<a id="attach-only"></a>
## 기존 PR에 첨부만 하는 요청

기존 PR에 로컬 이미지나 영상만 올려 달라는 요청은 [첨부만 하기](references/attachments.md#attach-only)로 처리하고 아래 발행 절차는 건너뜁니다. 다른 스킬이 검증한 미디어를 기존 PR에 올려 달라고 넘긴 경우도 같습니다. 이 요청으로 커밋, push, 제목 변경이나 PR 상태 변경을 하지 않습니다.

<a id="publication-entry"></a>
## PR 발행 요청

`/tk-pr-open`, `$tk-pr-open`, 호스트 스킬 선택기를 통한 선택, `현재 브랜치로 PR 열어줘` 또는 이미 구현된 현재 브랜치를 리뷰 가능한 stacked PR로 나누라는 요청처럼 PR 발행을 생성하거나 업데이트하려는 의도가 명시적일 때 시작합니다. `tk-develop`이 구현을 보고하고 이어서 인계한 경우에도 준비 여부를 묻지 않고 발행 자료를 준비합니다. [검토 대상 대조](references/approval-packet.md#reviewed-publication-target)에서 같은 변경에 대해 허용된 리뷰 생략 결정을 재사용합니다.

입력은 이미 구현·검증된 현재 브랜치의 `commit` 또는 같은 세션에서 구현·검증을 마친 관련 미커밋 변경과 현재 상호작용에서 제공된 발행 입력입니다. 검토 대상 head/tree와 검토 범위·예외, 적용되는 리뷰 요구도 이 입력으로 받으며, 아래의 발행 대상 대조에만 사용합니다. 홈 또는 레거시 위치의 Seed를 읽거나, 별도 리뷰 상태나 구현 회고를 찾아보거나, `tk-develop`이나
`tk-review`를 호출하거나, 수정 작업으로 연결하지 않습니다. 발행은 구현 리뷰가 수렴했는지 결정하지 않습니다.

구현을 반복하거나 `worker`를 만들거나 새 제품 변경을 추가하지 않습니다. 승인된 로컬 커밋은 기존 검증 내용을 기록하는 행동만 허용하며 구현·검증을 대신하지 않습니다. 구현 후 스택 분할의 재구성 커밋도 이미 검증된 제품 트리를 그대로 나누기만 합니다.

<a id="current-state"></a>
## 현재 상태

먼저 다음을 확인합니다.

- 저장소와 인증된 GitHub 계정
- 현재 브랜치, `HEAD`와 base 브랜치
- 대상 `commit`, 트리, 커밋 범위와 변경된 경로
- 같은 `head`의 `PR`이 이미 있는지와 그 `observed draft | ready` 상태
- 무관한 dirty·staged 경로
- 관련 미커밋 변경이 있으면 정확한 전체 경로·diff와 검증 범위, 기존 로컬 커밋 승인 여부
- 대상 저장소의 `PR template`
- 현재 규범적인 제목 지침. 지침이 없을 때만 관례를 파악하기에 충분한 수의 최근 merge `PR` 제목을 확인합니다.

정확한 현재 `commit`을 입증할 수 없거나 무관한 변경이 섞였다면 범위를 넓히지 말고 `Blocked`/`Unverifiable`을 반환합니다.
현재 `HEAD`는 입증되지만 같은 세션에서 검증한 관련 변경만 미커밋 상태이면 [발행 전 로컬 커밋](references/approval-packet.md#local-publication-commit)을 읽고 그 행동을 승인 자료에 넣습니다. 필요한 로컬 승인과 커밋 후 검증을 마친 뒤에만 아래 사전 점검과 최종 원격 발행 자료를 준비합니다. 검증되지 않았거나 작업 소유권이 불명확한 변경은 구현 담당자에게 반환하며, 무관한 dirty·staged 변경을 정리하거나 함께 커밋하지 않습니다.

<a id="reviewability-preflight"></a>
## 리뷰 가능성 사전 점검

단일 `PR`을 선택하기 전에 `base...HEAD`를 살펴보고 발행 형태를 선택합니다.

```text
single | stacked
```

형태를 고르기 전에 base를 확인합니다. base가 기본 브랜치가 아니면 `gh pr list --repo <owner>/<repo> --head <base> --state open --json number,baseRefName,isCrossRepository,url`로 부모 PR을 찾고, 포크에서 온 동명 브랜치(`isCrossRepository: true`)는 제외합니다. 부모 PR이 있으면 관심사가 하나여도 `stacked`이며, [열린 PR 위에 추가](references/split-to-stack.md#stack-on-open-pr)를 따릅니다. 관심사가 둘 이상이면 PR 하나로 올릴지, 작업을 나눈 뒤 다시 발행할지 사용자에게 확인합니다. `develop`처럼 계속 쓰는 통합 브랜치에서 연 배포 PR은 부모로 보지 않습니다.

엄격한 LOC 기준을 사용하지 않습니다. 큰 diff는 신호일 뿐이며, 원시 diff가 크더라도 일관된 변경 하나는 `single`로 유지합니다. 이미 검증된 브랜치에 하나의 일관된 선형 의존 관계를 이루는 독립적으로 리뷰 가능한 관심사가 둘 이상 있다면 `stacked`를 우선합니다. 특히 관심사마다 리뷰어 집단이 다르거나 기반 → 구현 → 통합 경계가 분명한 경우에 해당합니다.

인계에 여러 PR 그룹이 이미 계획되어 있다면 발행 형태를 선택하기 전에 [다중 PR 전달의 안전](references/multi-pr-delivery.md)을 읽습니다. 해당 그룹 구성과 중간 상태 안전 검사를 보존합니다. 대응 관계가 없거나 바뀌었다고 새 분할을 만들거나 하나로 합친 PR을 발행할 권한이 생기는 것은 아닙니다.

생성 출력, lockfile, 스냅샷, vendoring된 산출물이나 기계적 대량 변경만으로 스택이 정당화되지는 않습니다.

구현 후 분할은 같은 `head`의 PR이 생기기 전 새 발행에만 적격입니다. 리뷰 댓글이나 원격 상태가 있는 기존 PR을 알리지 않고 대체하거나 재구성하지 않습니다. 스택이 타당한 후보이거나 사용자가 명시적으로 요청했다면 발행 계획을 준비하기 전에 [구현 후 스택 분할](references/split-to-stack.md)을 읽습니다.

한 번의 호출은 하나의 일관된 발행 이야기를 담당합니다. PR 하나 또는 선형 스택 하나입니다. 무관한 작업에 별도 스택이나 독립 PR이 필요하다면 그 범위 확대를 하나의 발행 안에 숨기지 말고 중단합니다.

저장소 동작이나 도메인 의미를 해석하기 전에 관련된 저장소 소유 [도메인 맥락](../tk-ask-repo/references/domain-context.md)이 있다면 읽습니다.

<a id="pr-title-and-body"></a>
## PR 제목과 본문

PR 제목·본문을 작성하거나 업데이트하기 전에 [PR 본문 준비](references/pr-body.md)를 읽고 따릅니다. 발행은 필수 검증·QA 등 필요한 근거를 확보한 뒤에만 진행합니다. 동작의 의도나 합의에 대한 외부 확인은 [Draft 기준](references/approval-packet.md#external-confirmation)을 적용합니다. 이 단계의 작업 범위는 확보한 근거로 제목·본문을 준비하는 데 한정합니다.

<a id="evidence"></a>
## 근거

스택에서 아직 만들지 않은 계층 커밋이 촬영이나 검증에 필요하면 [로컬 재구성 순서](references/split-to-stack.md#reconstruct-beside-the-source-branch)를 먼저 따릅니다. 커밋을 확정한 뒤 발행 자료를 준비하기 전에 [PR 미디어 근거](references/media-evidence.md)를 읽고, 화면과 사용자 동작이 달라지는지 판단해 필요한 브라우저 확인과 캡처를 마칩니다.

<a id="publication-approval-packet"></a>
## 발행 승인 자료

발행 점검 지점 전에 [승인 자료](references/approval-packet.md)를 읽고, 그 기준으로 정확한 최종 자료, 렌더링한 미리보기와 [올리기 전에 확인할 점](references/approval-packet.md#before-publishing)을 준비합니다.

<a id="-checkpoint---stop--publication-boundary"></a>
## 🔴 점검 지점 · 🛑 중단 · 발행 경계

스택 재구성과 원격 쓰기 전에는 각 단계의 활성 자료와 필수 산출물을 다시 읽습니다. 발행을 막는 결정을 해소하고, [외부 확인이 남았으면](references/approval-packet.md#external-confirmation) 발행을 보류합니다. 사용자가 확인용 발행을 선택한 경우 Draft 계획을 미리보기에 표시합니다. 정확한 최종 자료를 렌더링해 보여 주고 필요한 원격 행동의 범위를 전용 승인 절차로 한 번 확인합니다. 승인 자료에 이미 유효한 범위는 재사용하고 바뀐 항목의 승인만 갱신합니다. 명시적인 사용자 요구에 따른 사전 확인과 필수 호스트 승인은 유지합니다. 스택 재구성은 정확한 계층 계획을 승인 범위에 포함합니다.

단일 PR을 올려 달라는 요청은 사용자가 구현 보고를 봤는지에 따라 다르게 다룹니다.

- **구현 보고를 본 뒤 요청:** 현재 변경을 올리라고 명시했으면 현재 브랜치를 같은 이름의 원격 브랜치로 push하고 그 저장소의 기본 대상 브랜치를 base로 PR을 만드는 승인으로 봅니다. 기본 대상 브랜치에 직접 push하는 승인은 아닙니다. 보고에서 밝힌 리뷰 생략 범위도 이 승인에 포함합니다. 보고에 없던 유의사항, 티켓 변경, 범위나 대상의 차이가 생겼을 때만 발행 질문을 한 번 합니다. 원격 쓰기 전에 승인 자료를 만들고 `올리기 전에 확인할 점`을 보고와 대조합니다. 새로 알릴 것이 없으면 이 요청이 위의 최종 확인을 겸하므로, 아직 보여 주지 않은 미리보기를 보여 주고 다시 묻지 않고 발행합니다.
- **구현 보고를 보기 전에 요청:** 구현 전에 PR까지 요청했거나 보고 없이 현재 브랜치의 PR을 요청한 경우입니다. 초안을 만든 뒤 발행 질문을 한 번 합니다. 대상 저장소, PR에 담을 내용과 리뷰어 지정 같은 영향을 먼저 설명했고 사용자가 그 설명에 답해 올리라고 했으면 이 요청을 발행 승인으로 봅니다. 이때도 원격 쓰기 전에 승인 자료를 만들고 `올리기 전에 확인할 점`을 설명과 대조합니다. 구현 결과가 설명과 달라졌거나, 설명에 없던 유의사항·미검증 항목·티켓 변경이 생겼을 때만 그 내용을 알리고 한 번 묻습니다.

`stacked`에서 계층 커밋을 먼저 만들어야 하면 [로컬 재구성 순서](references/split-to-stack.md#reconstruct-beside-the-source-branch)대로 승인받습니다. 이미 근거가 확정된 경우에는 최종 원격 승인에 정확한 로컬 재구성까지 포함할 수 있습니다. 추가 계층이나 무관한 브랜치 정리는 허용하지 않습니다.
계획, 승인된 `commit`, 템플릿·근거 상태, 스택 도구 출처나 현재 저장소 상태를 재검증할 수 없으면 중단합니다.

<a id="publication"></a>
## 발행

원격 작업 직전에 저장소, 계정, 소스 브랜치, `HEAD`, base, 기존 `PR`, 템플릿 출처와 스택 브랜치 이름 충돌 여부를 다시 확인합니다. 첨부가 있으면 push 전에 [올리기 전 확인](references/attachments.md#before-upload)을 마칩니다.
승인 자료의 [검토 대상 대조](references/approval-packet.md#reviewed-publication-target)에 따라 현재 head/tree와 diff 기준을 다시 읽고 승인한 비교 결과가 여전히 유효한지 확인합니다. 최종 승인한 후보에서 추가 변경이 생겼거나 승인한 비교 결과를 입증할 근거가 없으면 원격 쓰기를 보류하고 해당 선택·확인 단계로 돌아갑니다.
기존 `PR`의 실제 상태가 승인한 계획과 중대하게 다르거나 그 밖에 중대한 차이가 생기면 승인을 무효화합니다.

[외부 확인 제한](references/approval-packet.md#external-confirmation)을 다시 대조합니다. 확인이 남은 변경은 사용자가 확인용으로 발행하기로 선택하고 Draft 상태를 승인했을 때만 생성·갱신합니다. 기존 PR이 `ready`이면 승인된 Draft 전환을 확인한 뒤 변경을 발행합니다.

원격 상태 변경(`push`, PR 생성·업데이트, `gh pr ready`, `gh pr edit`)은 로컬 정리와 별도의 도구 호출에서 실행합니다. 정리 거부가 발행 결과를 차단하거나 가리지 않도록 원격 결과를 독립적으로 기록하고 재확인합니다.
연결 티켓이 있으면 발행 전에 [티켓 인수 조건과 부가 원격 행동](references/approval-packet.md#additional-remote-actions)을 따릅니다. Draft PR에도 적용하며, 승인 범위에 든 조치만 PR 발행 성공을 확인한 뒤 수행합니다.

필수 근거와 선택한 첨부는 [첨부 절차](references/attachments.md#write-and-attach)에 따라 올립니다. `single`과 열린 PR 위에 추가할 때는 PR을 만들거나 고치는 명령에 `--attach`를 함께 넘기고, 한 브랜치를 나눈 `stacked`에서는 제출한 뒤 계층별 PR 본문을 고칠 때 함께 넘깁니다.

`single`에서는 정확히 승인된 `refspec`만 push하고 지정된 `PR`만 생성하거나 업데이트합니다.
`create`에서는 승인된 `PR state`를 적용하고, `update`에서는 명시적으로 승인된 경우에만 상태를 바꿉니다.

열린 PR 위에 추가하는 `stacked`는 `single`과 같은 방법으로 PR을 만든 뒤 [스택으로 연결](references/split-to-stack.md#stack-on-open-pr)합니다.

한 브랜치를 나누는 `stacked`에서는 [구현 후 스택 분할](references/split-to-stack.md)을 따릅니다. 이미 검증한 계층은 그대로 사용하고, 아직 만들지 않은 계층만 승인대로 재구성합니다.

`merge`, `close`, `tag`, `release`를 수행하거나 보존된 소스 브랜치를 삭제하거나 무관한 ref를 정리하지 않습니다.

제목·본문 수정, 첨부와 스택 연결까지 마친 뒤, PR마다 열린 상태, head SHA, base, 스택 연결, `draft | ready`와 정확한 제목·본문의 대조를 설치된 도우미 한 번으로 수행합니다. 첨부를 반영한 최종 승인 본문을 UTF-8 파일로 넘깁니다. `gh --attach`로 올렸으면 로컬 경로를 적은 승인 본문을 그대로 넘기고 파일마다 `--attach=<로컬 파일>`을 붙입니다. 줄바꿈 형식(CRLF)과 본문 끝 공백 차이는 같다고 봅니다.

```sh
python3 /absolute/installed-skills/tk-pr-open/scripts/pr_verify.py --repo=<owner>/<repo> --number=<PR> --head=<pushed-full-sha> --base=<base-branch> --state=<draft|ready> --title=<승인 제목> --body-file=<최종 승인 본문 파일> [--attach=<로컬 파일> ...]
```

종료 코드 0은 모든 값 일치(`Match`), 1은 불일치(`problems`에 필드별 기대값·실제값, 본문은 처음 다른 줄), 2는 PR을 읽지 못한 `Blocked`나 인자 오류입니다. 제목·본문·상태 불일치는 승인 범위의 `gh pr edit`·`gh pr ready`로 고친 뒤 다시 실행합니다. head·base 불일치나 고칠 수 없는 불일치, 2가 남으면 아래 부분 발행 규칙을 적용합니다. `stack` 문제는 같은 저장소의 열린 PR 위에 있는데 그 PR과 같은 스택으로 묶이지 않았다는 뜻입니다. 승인 범위에서 [연결](references/split-to-stack.md#stack-on-open-pr)한 뒤 다시 실행합니다. 스택 없이 발행하기로 승인받았거나 base가 통합 브랜치일 때만 `--allow-unstacked`를 붙입니다. 발행 뒤 외부 연동이 본문 끝에 참조 링크 정의(`[키]: URL`)만 덧붙였으면 불일치로 보지 않고 `appended_references`에 표시합니다. URL은 출력의 `url`을 사용합니다. `--attach`를 주면 승인 본문의 그 경로 자리에 온 업로드 주소(폭만 지정한 `<img>` 포함)를 일치로 보고, 내려받은 바이트를 원본과 대조합니다. 본문에 경로가 없어 끝에 덧붙은 첨부는 불일치입니다. 템플릿 준수, 근거 상태, 첨부의 역할·캡션과 렌더링은 직접 확인합니다. `stacked`에서는 기계 판독 스택 상태도 다시 읽습니다.
PR이 하나라도 생성되었지만 필수 메타데이터·근거나 승인 범위에 포함된 부가 자료 발행이 실패했다면 실제 원격 상태를 보존하고
부분 발행을 숨기지 말고 완료 상태를 `Blocked`로 보고합니다.

<a id="completion"></a>
## 완료

사용자에게 중요한 결과만 보여줍니다.

마지막 응답은 [종결 카드](../tk-writing/references/delivery.md#closure-card)로 씁니다. 제목은 `🎉 PR 올렸습니다`, 진행 줄은 `구현 → 검증 → PR → CI와 리뷰 → 머지`입니다. 새로 만든 Draft면 `🎉 Draft PR 올렸습니다`, 기존 PR을 고쳤으면 Draft 여부와 관계없이 `🎉 PR 갱신했습니다`로 씁니다. 갱신한 PR이 아직 Draft면 메모에 그 상태를 적습니다. 그 밖의 메모는 승인 전에 알린 유의사항과 발행 뒤 새로 생긴 사실 중에서 사용자의 다음 판단이 달라지는 것만 고릅니다. 승인 전에 알 수 있었던 사실을 빠뜨렸다면 누락했다고 밝힙니다. PR을 만들거나 갱신했지만 본문, 필수 근거나 승인된 부가 행동이 실패했으면 완료가 아니라 `⚠️`를 씁니다. 단일 PR이 모두 확인됐으면 카드만 쓰고 아래 항목은 따로 나열하지 않습니다. 스택이나 부분 실패에서는 아래에서 필요한 항목을 카드 밑에 붙입니다.

- `PR` URL이나 하위→상위 스택 PR URL을 보여줍니다.
- 발행을 생성했는지 업데이트했는지 보여줍니다.
- 현재 소스 `head`를 보여줍니다. 한 브랜치를 나눈 스택이라면 보존된 소스 브랜치와 스택 tip을 보여줍니다.
- 현재 `PR state`를 보여줍니다.
- 검증·근거 결과를 보여줍니다.
- 한 브랜치를 나눈 스택이라면 stack-tip 트리가 원본 트리와 같은지 보여줍니다.
- 남은 차단 요인이나 부분 원격 상태를 보여줍니다.

출처 전체 덤프나 제품 구현 receipt는 보여주지 않습니다.

<a id="artifact-paths"></a>
## 산출물 경로

승인된 산출물 쓰기, checkout·전송이나 임시 입력 소비 전에
[산출물 경로](../tk-ask-repo/references/output-paths.md)를 읽습니다. 저장소 임시 파일은 소유권과 nonsymlink 경계를 확인한 worktree 상태 경로에 둡니다. 검사에 실패하면 해당 파일 분기를 중단합니다. 명시적인 최종 목적지와
담당자별 기본값을 보존합니다. 미리 채워진 입력은 완료된 입력이 아닙니다.
정리는 기록된 리터럴 형태의 해석 완료된 실행 소유 절대 경로만 대상으로 하며, cwd 상대 경로나 glob을 사용하지 않습니다.
