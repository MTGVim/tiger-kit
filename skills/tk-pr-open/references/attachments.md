<a id="attachments"></a>
# PR 이미지·영상 첨부

PR을 발행하면서 이미지나 영상을 올릴 때와 [기존 PR에 첨부만 할 때](#attach-only) 읽습니다. PNG, JPEG, GIF, WebP, MP4를 모두 GitHub CLI의 `--attach`로 올립니다. 별도 확장은 쓰지 않습니다.

<a id="before-upload"></a>
## 올리기 전 확인

1. `python3 -B <tk-skill-vet>/scripts/check_backends.py tk-pr-open`으로 [프로젝트 시험 버전](../../tk-skill-vet/references/external-tools.md#new-versions)을 확인합니다. `gh --version`이 2.99.0 이상이고 `gh pr edit --help`에 `--attach`가 있는지 봅니다. 버전이 낮으면 임의로 올리지 말고 설치에 사용한 도구로 갱신하는 방법을 안내합니다. 예를 들어 Homebrew로 설치했으면 `brew upgrade gh`입니다.
2. `gh auth status`와 `gh api repos/<owner>/<repo> --jq .permissions.push`로 인증과 쓰기 권한을 확인합니다. 대화형 로그인이나 권한 변경은 `tk-wizard`에 넘깁니다. 쓰기 권한이 없으면 업로드하지 않고 [브라우저 대체 경로](cdp-fallback.md)를 제안합니다. GitHub Enterprise Server는 `--attach`를 지원하지 않으므로 같은 대체 경로를 제안합니다.
3. 파일을 하나씩 실제로 열어 내용을 봅니다. GitHub는 깨진 이미지도 받아서 종료 코드 0을 돌려주므로, 올리기 전에 디코딩되는지 확인해야 합니다.
4. 개인정보와 비밀이 보이지 않는지, 승인한 파일과 같은지 확인합니다. 합성 비교 이미지는 [비교 이미지 발행 확인](media-evidence.md#comparison-publication-check)을 적용합니다. 필수 근거로 넘겨받은 파일은 [발행할 근거 확인](media-evidence.md#evidence-requirements)을 통과해야 합니다.

| 종류 | 한도 | 추가 확인 |
| --- | --- | --- |
| 이미지, GIF, WebP | 10,000,000바이트 | GIF는 여러 프레임이 디코딩되는지, 움직이는 WebP는 `webpmux -info <file>`에 여러 프레임이 나오는지 봅니다. |
| MP4 | 무료 요금제 저장소 10MB, 유료 요금제 100MB | [영상 확인](#video)의 도우미를 실행합니다. |

`gh`는 10MB를 넘은 이미지, 지원하지 않는 형식, 빈 파일과 없는 파일을 업로드 전에 거부하고 본문도 바꾸지 않습니다. 무료 요금제의 영상 한도는 미리 알려 주지 않으므로 위 도우미로 확인합니다. 한 명령에 50개까지 첨부합니다.

<a id="video"></a>
### 영상 확인

`ffprobe`와 `ffmpeg`가 있으면 설치된 도우미로 확인합니다. 올린 뒤 내려받은 파일에도 같은 명령을 씁니다.

```sh
python3 /absolute/installed-skills/tk-pr-open/scripts/check_video.py <file> [--max-bytes <bytes>]
```

도우미는 MP4 컨테이너, 8비트 `yuv420p` H.264 영상 스트림 하나, 소리 없음 또는 AAC 모노 스트림 하나, 크기 한도(기본 10,000,000바이트)와 오류 없는 전체 디코딩을 확인합니다. 표지 이미지 스트림도 영상 스트림으로 셉니다. 출력 JSON의 `status`가 `pass`이면 종료 코드 0, 실패는 1과 `reasons`, 도구 누락이나 인자 오류는 2입니다. 대상 소유자가 유료 요금제임을 확인했을 때만 `--max-bytes`를 올립니다. 예상한 길이와 화면 크기는 출력값과 직접 대조합니다. 도우미를 쓸 수 없으면 같은 항목을 직접 확인합니다.

<a id="write-and-attach"></a>
## 본문 작성과 업로드

`--attach`는 업로드와 본문 변경을 한 번에 처리합니다. 최종 본문을 파일로 쓰고 첨부할 자리에 로컬 경로를 적습니다. 본문 안의 상대 경로는 본문 파일이 있는 폴더를, `--attach`의 상대 경로는 명령을 실행한 폴더를 기준으로 합니다. 두 폴더가 다르면 `--attach`에 절대 경로를 씁니다. 본문 파일은 [산출물 경로](../../tk-ask-repo/references/output-paths.md)에 따라 저장소가 추적하지 않는 상태 경로에 둡니다.

```markdown
![저장 후 새 주소가 보입니다](./comparison.png)

![](./demo.mp4)
```

| 올릴 곳 | 명령 |
| --- | --- |
| 새 PR 본문 | `gh pr create … --body-file <file> --attach <path>` |
| 기존 PR 본문 | `gh pr edit <number> --repo <owner/repo> --body-file <file> --attach <path>` |
| 새 댓글 | `gh pr comment <number> --repo <owner/repo> --body-file <file> --attach <path>` |
| 인증한 계정이 그 PR에 쓴 마지막 댓글 | `gh pr comment <number> --repo <owner/repo> --edit-last --body-file <file> --attach <path>` |

- 파일마다 `--attach`를 반복합니다. `gh`는 본문의 Markdown 이미지 경로만 업로드 주소로 바꾸고 나머지 본문은 그대로 둡니다. 본문에 없는 첨부는 끝에 덧붙습니다.
- 대체 텍스트에는 화면에서 확인할 결과를 씁니다. MP4는 대체 텍스트를 비우고 문단에 단독으로 둡니다. 문장 안에 넣으면 플레이어 대신 링크로 표시됩니다.
- 명령을 실행하기 전에 [GFM 렌더링](gfm-rendering.md#combined-media-write)의 결합 경로 기준으로 본문 파일을 검사합니다.
- `--edit-last`는 댓글 ID를 받지 않고 마지막 댓글의 본문 전체를 바꿉니다. 실행 직전에 `gh api --paginate "repos/<owner>/<repo>/issues/<number>/comments?per_page=100"`으로 댓글을 모두 읽어, 승인한 댓글 ID가 이 계정이 쓴 마지막 댓글인지 확인하고 그 원문을 보관합니다. 아니면 이 명령을 실행하지 않고 다음 항목의 방법을 고릅니다.
- 예전 댓글을 골라 이미지를 바꾸는 명령은 없습니다. 새 댓글로 올리거나 [브라우저 대체 경로](cdp-fallback.md)를 쓰는 방법을 안내하고 사용자가 고르게 합니다. 이미 올라간 주소를 다시 쓰는 글자 수정은 그 댓글 ID만 API로 고칩니다.

<a id="layout"></a>
### 배치

기존 `## 스크린샷` 제목이 있으면 그 아래에, 없으면 AI 표시 문구 앞이나 본문 끝에 넣습니다. 캡션에는 확인한 경로, 상태와 화면 크기를 쓰고 빠진 근거는 빠졌다고 적습니다.

- **세로형 비교 이미지**는 폭 380으로 표시합니다. 움직이는 비교가 있으면 같은 문단에 같은 폭으로 나란히 둡니다. PR 본문의 폭이 782px라서 380이면 두 장이 한 줄에 들어갑니다. 폭은 [업로드한 뒤에 지정](#html-width)합니다.
- **가로형 비교 이미지**는 본문 폭으로 표시하고 움직이는 비교는 바로 아래에 둡니다.
- **MP4**는 비교 형식과 관계없이 아래의 별도 문단에 둡니다.
- **원본 쌍과 `visual-preservation` 쌍**은 2열 표로 싣습니다. 확인한 화면 이름과 기대 동작 한 문장을 쓰고, `수정 전`과 `수정 후` 머리글 아래에 이미지 행과 캡션 행을 둡니다.
- 비교 이미지의 캡션에는 비교 상황, 판정에 쓰인 커밋 두 개와 모의 데이터 사용 여부를 적습니다. 원본 쌍은 로컬에 보존하고, 원본도 필수이면 함께 올립니다.

<a id="html-width"></a>
### 폭 지정

`gh`는 `<img src="./file.png">`의 로컬 경로를 바꾸지 않습니다. 폭이 필요한 이미지도 먼저 Markdown으로 올립니다. 그다음 원격 본문을 다시 읽어 해당 이미지 토큰만 `<img src="<생성된 주소>" width="380" alt="<설명>">`으로 바꾸고, GFM 렌더링을 확인한 뒤 같은 PR 본문이나 같은 댓글 ID에 씁니다.

<a id="partial-failure"></a>
## 업로드가 실패한 경우

업로드가 실패하면 종료 코드가 0이 아닙니다. 먼저 대상 PR이나 댓글이 있는지, 그 본문에 새 첨부 주소가 있는지 원격에서 다시 읽습니다.

**새 첨부 주소가 하나도 없으면** 본문은 쓰이지 않았습니다. 파일이 하나도 올라가지 않으면 `gh`가 본문을 쓰지 않고, 표준 오류에 `no pull request was created`, `the pull request was not changed`, `no comment was posted`, `the comment was not changed` 중 하나를 출력합니다. 제목도 함께 고치는 `gh pr edit`에서는 제목만 바뀌고 이 문구가 나오지 않습니다. 새 PR과 새 댓글은 만들어지지 않았음을 원격 목록과 표준 오류로 먼저 확인하고, 확인할 수 없으면 `Unverifiable`로 멈춥니다. 확인했으면 원인을 해결한 뒤 처음 승인한 본문 파일로 같은 명령을 다시 실행합니다.

**일부만 있으면** PR이나 댓글은 이미 만들어지거나 바뀌었습니다. 올라간 파일은 주소로 바뀌고, 실패한 파일은 로컬 경로로 남거나 본문에서 빠집니다. 같은 명령을 그대로 다시 실행하면 PR이나 댓글이 중복되므로 다음 순서로 복구합니다.

1. 표준 출력의 URL과 대상 목록으로 실제 대상을 찾고 원격 본문을 다시 읽습니다. 만들어졌는지 확인할 수 없으면 `Unverifiable`로 멈춥니다.
2. 다시 읽은 원격 본문을 파일로 저장하고, 실패한 파일만 `--attach`로 지정해 `gh pr edit`를 실행합니다. 댓글은 그 댓글이 계정의 마지막 댓글인지 확인한 뒤 `--edit-last`를 씁니다. 이미 올라간 파일은 주소가 있으므로 다시 올리지 않습니다.
3. 다시 실패하면 어떤 파일이 올라갔고 어떤 파일이 로컬 경로로 남았는지 보고합니다. 알리지 않고 다른 경로로 바꾸지 않습니다.

**모두 있으면** 쓰기는 끝난 것이므로 다시 실행하지 않고 [올린 뒤 확인](#verification)으로 넘어갑니다. 리뷰어나 라벨 지정처럼 표준 오류에 남은 실패만 따로 처리합니다.

<a id="verification"></a>
## 올린 뒤 확인

PR 본문을 발행하면서 올렸으면 [발행](../SKILL.md#publication)의 `pr_verify.py`에 `--attach`를 넘겨 1번의 주소와 본문 대조, 2번의 바이트 대조를 한 번에 합니다. 댓글과 [첨부만 하기](#attach-only)에서는 아래 항목을 직접 확인합니다.

1. 원격 본문을 다시 읽습니다. 승인한 첨부마다 주소가 한 번씩 있고 로컬 경로가 남지 않았는지, 역할과 캡션이 맞는지, 첨부 외의 본문이 그대로인지 봅니다. `gh --jq`는 출력 끝에 줄바꿈을 하나 더하므로 비교할 때 뺍니다. 최종 본문의 GFM 렌더링도 확인합니다.
2. `gh api <첨부 주소> > <새 파일>`로 받은 바이트가 원본과 같은지, `gh api -i <첨부 주소> | LC_ALL=C grep -a -i -m1 '^content-type:'`의 값이 `image/*` 또는 `video/mp4`인지 확인합니다. 비공개 저장소의 첨부는 로그인하지 않은 요청에 404를 돌려줍니다.
3. 움직임이나 재생을 주장하려면 렌더링한 본문을 브라우저에서 확인합니다. GIF와 WebP는 몇 초 간격으로 캡처해 화면이 바뀌는지, MP4는 재생 뒤 `currentTime`이 늘어나는지 봅니다. HTML 요소가 있다는 사실만으로 표시나 재생을 입증하지 않습니다. 브라우저를 쓸 수 없으면 바이트 확인과 구분해 재생은 `Unverifiable`로 보고합니다.

GitHub는 화면에서 첨부 주소를 `private-user-images.githubusercontent.com`의 서명된 주소로 바꿉니다. 서명된 주소, JWT와 비밀이 든 쿼리는 로그, 근거, 답변과 본문에 남기지 않습니다. 진단 출력에서는 그 값만 가리고, 가린 주소를 본문에 다시 넣지 않습니다. 확인한 `display_route`의 경로와 쿼리는 그대로 둡니다.

확장으로 올렸던 예전 이미지는 각 저장소의 전용 ref에 있습니다. 본문에 남은 그 주소는 바꾸지 않습니다.

<a id="attach-only"></a>
## 기존 PR에 첨부만 하기

이미지나 영상만 올려 달라는 요청에는 이 절차만 적용합니다. 현재 브랜치 확인, 커밋, push, 제목 작성과 PR 템플릿 점검은 하지 않습니다.

1. 저장소와 PR 번호, 올릴 곳(본문이 기본)과 파일을 확인합니다. PR의 제목, 상태, head와 본문 원문을 읽어 두고, 댓글을 고칠 때는 그 댓글의 원문도 읽어 둡니다. 사용자가 PR과 파일을 정확히 지정했으면 그 요청이 첨부 승인입니다. 파일, 대상이나 새 댓글 작성이 정해지지 않았으면 그 항목만 확인합니다.
2. [올리기 전 확인](#before-upload)을 마칩니다.
3. 읽어 둔 본문이나 댓글에 이미지 참조와 캡션만 추가한 파일을 만듭니다. 올리기 직전에 원문을 다시 읽어 그동안 바뀌었으면 새 본문에 다시 적용합니다. `gh pr edit`에는 `--body-file`과 `--attach`만 넘기고 제목, 상태, 리뷰어 옵션은 쓰지 않습니다.
4. [올린 뒤 확인](#verification)을 하고 제목, 상태, head와 첨부 외의 본문이나 댓글이 처음 읽은 값과 같은지 대조합니다.
5. 모두 확인했으면 `PR #N 스크린샷 N장 첨부 성공`처럼 한 줄로 보고합니다. 실패하거나 확인하지 못한 항목이 있으면 이유와 함께 적습니다.

<a id="receipt"></a>
## 기록과 상태

다른 스킬에 결과를 넘기거나 실패를 남길 때 다음 값을 기록합니다. 확인하지 못한 값은 `unavailable`로 둡니다.

```text
Repository / PR / Target: <owner>/<repo> #<number> body | comment <comment-id>
Source files: <absolute paths>
Route: gh --attach | playwright-cli | CDP
Attachment URLs: <github.com/user-attachments URLs | none>
Verification: placement <Pass | Fail | unavailable>; bytes/type <…>; gfm <…>; rendering <checked | not performed | unavailable>
Changed: <changed | unchanged | unknown>
Status: Pass | Fail | Pending | Blocked | Unverifiable
```

- `Pending`은 `gh` 갱신이나 `tk-wizard` 완료를 기다릴 때, `Blocked`는 권한이 없고 고른 브라우저 경로도 없거나 필수 근거가 유효하지 않을 때, `Unverifiable`은 원격 상태나 바이트를 확인할 수 없을 때, `Fail`은 업로드나 검증이 실패했을 때 씁니다.
- 첨부 실패가 이미 만든 PR이나 따로 검증한 결과를 무효로 만들지는 않습니다. 필수 근거와 사용자가 요청한 첨부는 미완료로 보고합니다.
- 이번 실행이 만든 본문 파일과 임시 파일만 기록해 둔 절대 경로로 지웁니다.

## 출처와 적용 판단

[GitHub CLI로 파일 첨부하기](https://docs.github.com/en/github-cli/github-cli/attaching-files-with-github-cli)와 `gh` 2.108.0 도움말을 기준으로 정리했습니다. 2026-12-23에 비공개 저장소의 시험 PR에서 본문의 PNG, GIF, 움직이는 WebP와 MP4, 새 댓글의 PNG, WebP와 MP4를 올려 주소 치환, 바이트 일치와 Chrome 표시를 확인했습니다. WebP는 [공식 형식 목록](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/attaching-files)에 없지만 [본문 표시](https://github.blog/changelog/2025-08-28-added-support-for-webp-images/)와 [CLI 업로드](https://github.blog/changelog/2026-09-01-github-cli-media-in-issues-pull-requests-and-comments)를 지원합니다.
