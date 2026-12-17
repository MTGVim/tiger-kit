<a id="pr-comic-comment"></a>
# PR 만화 전용 댓글

`tk-comics`에서 사용자가 요청한 PR 만화의 댓글 발행을 준비할 때만 읽습니다. 실제 쓰기는 승인된 인계를 받은 뒤에만 진행합니다. 대상 저장소와 PR, 승인한 base·head의 저장소와 ref 및 SHA, 제목, 한 줄 시놉시스, 검사한 이미지와 댓글 생성·갱신 범위를 승인 자료와 대조합니다. 이 예외는 승인된 PR의 일반 댓글 한 건에 적용합니다.

## 댓글 확인

기존 PR의 승인 미리보기를 준비할 때는 현재 원격 base·head를 기준으로 아래 목록을 읽어 생성 또는 수정할 대상을 정합니다. 아직 push하지 않은 발행 예정 SHA는 현재 값과 구분합니다. 새 PR은 생성 후 처음 조회합니다. 업로드 직전에는 최신 PR의 base·head가 승인한 발행 결과와 일치할 때만 아래 절차를 진행합니다.

1. 해당 PR의 `issue_url`과 `html_url` 및 쓰기에 사용할 인증 계정의 GitHub 고유 ID를 확인합니다. `gh`에서는 `GET /user`의 `.id`를 사용합니다. 브라우저를 첨부에 사용하더라도 댓글을 쓰는 API 계정을 별도로 확인합니다.
2. 해당 PR의 일반 댓글 원문을 모든 페이지에서 읽습니다. 리뷰 인라인 댓글은 대상에서 제외합니다. `gh` 예시에서 `$OWNER`, `$REPO`, `$PR`, `$ISSUE_URL`, `$PR_URL`, `$AUTHOR_ID`는 위 단계에서 확인한 리터럴입니다. `$COMMENTS_JSON`은 실행 소유 임시 파일입니다. 목록 조회의 종료 코드가 0이고 페이지를 끝까지 받았을 때만 판별기를 실행합니다.

   ```sh
   gh api --method GET --paginate --slurp "repos/$OWNER/$REPO/issues/$PR/comments?per_page=100" > "$COMMENTS_JSON"
   python3 -B "$SKILL/scripts/select_comic_comment.py" \
     --issue-url "$ISSUE_URL" --pr-url "$PR_URL" --author-id "$AUTHOR_ID" < "$COMMENTS_JSON"
   ```

3. 판별기의 `action: create`는 표식이 있는 댓글이 0건임을 뜻합니다. `action: update`는 같은 PR에서 현재 인증 계정이 작성한 표식 댓글이 하나이며 `comment_id`와 `comment_url`을 확인했다는 뜻입니다. 표식은 원문의 첫 줄에 한 번 들어가는 `<!-- tigerkit:pr-comic -->`입니다. 판별 실패나 `action: blocked`는 해당 쓰기를 보류할 조건입니다. 페이지 조회 실패, PR 불일치, 작성자 불명·불일치, 표식 중복과 표식 위치가 모호한 경우도 보류합니다. 이 도우미는 로컬 후보만 판별합니다. 쓰기 권한과 목록 조회의 완결성은 호출자가 확인합니다.

## 작성과 검증

제목과 한 줄 시놉시스는 접힌 블록 앞에 씁니다. 시놉시스는 문제, 해결, 먼저 볼 곳 순서로 씁니다. `<details>` 블록은 펼치기 라벨과 그림으로 구성합니다. 승인 미리보기에는 같은 제목과 시놉시스, 실제 그림을 표시합니다.

```markdown
<!-- tigerkit:pr-comic -->
### <승인한 만화 제목>

<문제 → 해결 → 먼저 볼 곳>

<details>
<summary>PR 만화 펼치기</summary>

<img src="<생성 URL>" alt="PR 만화" width="480">

</details>

*🤖 본 댓글은 AI가 작성했습니다.*
```

표시 너비는 확인한 원본 픽셀 폭을 2로 나눈 정수에서 최대 480px로 제한합니다. 원본 폭이 960px 이상이면 480px로 표시합니다. 생성 URL의 경로·쿼리·인코딩을 보존하고 HTML 속성에 필요한 이스케이프만 적용합니다. [GFM 확인](../../tk-pr-open/references/gfm-rendering.md)에서 제목과 시놉시스가 `<details>` 밖에, 지정한 너비의 이미지가 `<details>` 안에 있는지 확인합니다. 렌더러가 이미지 URL을 프록시로 바꾸면 원래 URL은 원문 `src`와 렌더러의 원본 URL 속성으로 대조합니다.

### 쓰기 직전 확인과 복구

같은 PR의 만화는 한 실행만 발행합니다. 자산 URL과 GFM 검사를 마치면 다음 순서로 진행합니다.

1. `git worktree list --porcelain -z`의 첫 작업 트리와 현재 작업 트리가 같은 Git 공용 디렉터리를 사용하는지 확인합니다. 첫 작업 트리의 [공통 상태 경로](../../tk-ask-repo/references/repository/references/worktree-state.md)에서 `tmp/tk-pr-media/pr-<키>.lock`을 빈 디렉터리로 배타 생성합니다. 키는 GitHub가 반환한 해당 PR의 정식 `html_url`을 소문자로 바꾼 UTF-8 바이트의 SHA-256입니다. 생성과 해제 각각에 공통 쓰기 잠금을 적용하고 이 전용 잠금만 최종 조회부터 쓰기 결과 확인까지 유지합니다.
2. 잠금이 이미 있거나 공유 경로를 확인할 수 없으면 쓰기를 보류합니다. 별도 클론이나 다른 호스트는 이 잠금을 공유하지 않습니다. 여러 곳에서 발행할 수 있다면 발행 담당자가 종료된 실행까지 포함해 미확정 쓰기가 없고 한 실행만 쓰도록 조정했음을 확인한 뒤에만 생성하거나 갱신합니다. 이전 쓰기 결과가 불명확하면 아래 복구 절차를 먼저 적용합니다.
3. 잠금 안에서 같은 계정으로 모든 페이지를 다시 판별하고, POST 또는 PATCH 직전에 PR을 새로 읽어 대상과 승인한 base·head를 대조합니다. 조회 실패나 불일치가 있으면 쓰기를 보류하고 발행 담당자에게 반환합니다. 이미 업로드한 자산과 실제 변경 상태를 알립니다.

`create`는 승인 범위 안에서 `POST /repos/{owner}/{repo}/issues/{issue_number}/comments`로 한 번 생성합니다. `update`는 승인 범위 안에서 그 댓글 ID 하나만 `PATCH /repos/{owner}/{repo}/issues/comments/{comment_id}`로 갱신합니다. 현재 원문이 검사한 후보와 같으면 쓰기를 생략하고 확인을 계속합니다. 최초 조회 뒤 선택 결과나 갱신할 원문이 바뀌면 원격 상태를 재검토하고 정확히 승인된 대상으로 확정되었을 때만 후보를 다시 검사해 진행합니다. 브라우저에서 파일을 첨부한 경우에도 전용 댓글 쓰기는 검증한 API 또는 동등한 구조화된 경로로 수행합니다.

시간 초과, 연결 단절 또는 응답 누락으로 쓰기 결과가 모호하면 원격 PR과 댓글 목록을 다시 읽습니다. 한 건이 확인되고 작성자·표식·대상·승인한 원문이 모두 일치하면 해당 댓글로 검증을 이어갑니다. 댓글이 아직 보이지 않거나 목록을 확인할 수 없으면 `Unverifiable`로 반환하고 자동 재전송과 경로 전환을 보류합니다. 다른 내용이 확인되면 갱신을 반복하지 말고 실제 원격 상태를 반환합니다. 재개할 때는 이전 시도의 결과를 먼저 확인합니다.

원격 쓰기를 시도하지 않았거나 결과가 확정된 경우에만 자신이 얻은 동일한 빈 잠금 디렉터리를 해제합니다. 전송 결과가 불확실하면 잠금을 유지하고 소유 실행과 경로를 발행 담당자에게 알립니다. 후속 실행도 이 잠금에서 멈춥니다. 복구할 때는 기존 작성자가 멈췄고 해당 요청의 반영 또는 거절이 확인된 뒤에만 소유권을 대조해 해제합니다. 댓글 0건이나 시간 경과만으로 거절을 추정하지 않습니다.

성공 응답도 같은 PR의 최신 base·head, 새 목록 및 원문으로 확인합니다. 쓰는 동안 대상이 바뀌었다면 실제로 작성된 댓글을 보고하고 후속 쓰기를 보류합니다. 표식의 유일성, 작성자, 정확한 원문과 이미지 위치·토큰·바이트를 확인하고 [미디어 경로별 검증](../SKILL.md#workflow)을 마칩니다. `Pass`일 때만 GitHub가 반환하고 재확인한 댓글의 `html_url`을 `comic_comment_url`로 호출자에게 인계합니다. 호출자가 승인에 포함된 PR 배경 링크를 채웁니다.

## 출처와 적용 범위

- **keep** GitHub의 `<details>`와 `<summary>`에 따른 접기와 일반 댓글 REST 조회·생성·수정 계약을 적용합니다. [github/docs@0fa72a9의 접힌 섹션](https://github.com/github/docs/blob/0fa72a9c34602ee5c989d42b661b57ecfe276f3d/content/get-started/writing-on-github/working-with-advanced-formatting/organizing-information-with-collapsed-sections.md), [GitHub 댓글 API](https://docs.github.com/en/rest/issues/comments), [인증 사용자 API](https://docs.github.com/en/rest/users/users#get-the-authenticated-user)
- **adapt** GitHub의 댓글 ID·작성자·원문의 조합으로 갱신 대상을 확인합니다. 제목과 시놉시스를 펼침 상태와 무관하게 보여 주고 검증한 댓글 URL을 호출자에게 반환합니다.
- **omit** 별도 댓글 저장소와 자동 재시도·중복 삭제는 적용 범위에서 제외합니다. GitHub를 댓글 원본으로 사용하고 쓰기 결과가 모호하면 원격 상태를 조회합니다.
