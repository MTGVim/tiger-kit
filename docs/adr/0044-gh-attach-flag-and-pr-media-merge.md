# ADR 0044 · PR 첨부를 gh의 --attach로 바꾸고 tk-pr-media를 tk-pr-open에 통합

상태 · 2026-12-23 채택

## 배경

`gh`로 이미지를 올릴 수 없던 때에 `gh-attach` 확장을 기본 이미지 경로로 정하고 포크를 관리했습니다. [`gh` 2.99.0](https://github.com/cli/cli/releases/tag/v2.99.0)부터 PR과 이슈의 생성, 수정, 댓글에서 `--attach`로 이미지와 영상을 올릴 수 있습니다. `tk-pr-media`는 영상에만 이 기능을 쓰고 이미지에는 확장을 썼습니다. 그래서 확장의 출처와 버전을 확인하는 절차, 도우미와 포크를 계속 관리해야 했습니다.

`tk-pr-media`와 `tk-pr-open`은 서로를 필수 의존성으로 요구해 따로 설치할 수 없었습니다. 별도 스킬로 둔 큰 이유는 확장 설치와 출처 확인이었습니다. [이슈 591](https://github.com/MTGVim/tiger-kit/issues/591)

## 결정

- 이미지, GIF, WebP와 MP4를 모두 `gh`의 `--attach`로 올립니다. `gh-attach` 확장의 설치, 출처 확인, 프레임 조립과 `refs/uploads/issues` 검사는 제거합니다.
- 첨부 절차는 [tk-pr-open의 첨부 참조](../../skills/tk-pr-open/references/attachments.md)로 옮기고 `tk-pr-media`를 퇴역시킵니다. 기존 PR에 첨부만 하는 요청도 `tk-pr-open`이 맡습니다.
- 발행 승인, 다른 본문 보존, 바이트와 형식 확인, 서명된 주소 가림과 브라우저 대체 경로는 유지합니다.
- PR 만화 댓글은 [ADR 0043](0043-split-tiger-comics.md)에서 폐기했으므로 옮기지 않습니다.
- [ADR 0006](0006-playwright-cli-browser-default.md)의 `gh-attach` 기본 경로 유지 결정을 대체합니다. 브라우저 대체 경로에 Playwright CLI를 우선 제안하는 결정은 그대로입니다.

제거 직전 판은 [`222dd91e`의 tk-pr-media](https://github.com/MTGVim/tiger-kit/tree/222dd91e949558ed9276fa3254b7952e3c5e059e/skills/tk-pr-media)에 있습니다.

## 시험 결과

2026-12-23에 `gh` 2.108.0으로 비공개 저장소의 시험 PR에서 확인했습니다. `XDG_DATA_HOME`을 빈 폴더로 지정해 `gh extension list`가 비어 있는 상태에서 실행했습니다.

- PR 본문과 새 댓글에서 Markdown 이미지의 로컬 경로만 업로드 주소로 바뀌었습니다. 2열 표, HTML 주석, 체크리스트와 다른 문단은 그대로였습니다.
- `<img src="./file.png">`의 로컬 경로는 바뀌지 않았습니다. 폭이 필요한 이미지는 Markdown으로 올린 뒤 같은 대상을 한 번 더 고칩니다.
- 두 파일 중 하나만 올라간 뒤 연결을 끊으면 종료 코드 1이 나왔지만 PR과 댓글은 바뀌었습니다. 원격 본문을 다시 읽어 실패한 파일만 첨부하면 중복 없이 복구됐습니다. 첫 파일부터 실패하면 PR과 댓글은 만들어지거나 바뀌지 않았습니다.
- GitHub는 깨진 PNG도 받았습니다. 올리기 전에 파일을 열어 확인해야 합니다.

## 알려진 제약

- 예전 댓글을 골라 이미지를 바꿀 수 없습니다. 계정의 마지막 댓글만 `--edit-last`로 고칩니다.
- 쓰기 권한이 필요하고 GitHub Enterprise Server는 지원하지 않습니다.
- 확장으로 올린 예전 이미지는 각 저장소의 `refs/uploads/issues/<번호>`에 있습니다. 그 ref를 지우면 이미지가 사라집니다.
