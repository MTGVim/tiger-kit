---
name: tk-code-tour
description: "PR·브랜치·커밋 변경이나 저장소의 특정 실행 흐름을 실제 코드와 함께 한 페이지에서 순서대로 읽는 HTML 코드 투어를 요청할 때 사용합니다."
disable-model-invocation: true
argument-hint: "diff <변경 대상> | explore <기능·실행 흐름>"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-code-tour diff <변경 대상> | explore <기능·실행 흐름>
```

```text
/tk-code-tour diff https://github.com/excalidraw/excalidraw/pull/12852
/tk-code-tour diff main에서 현재 브랜치까지 내보내기 변경
/tk-code-tour explore 다음 버튼이 에디터에서 코드를 여는 과정
```

- `diff`는 공개 GitHub PR, 로컬 브랜치의 분기점 또는 커밋의 첫 부모와 비교합니다.
- `explore`는 고정한 커밋에서 기능이 동작하는 과정을 따라갑니다. 커밋하지 않은 변경은 두 모드 모두 제외합니다.

<!-- tigerkit:universal-authoring-gate -->
## 공통 저작 품질 관문

이 스킬에서 질문·메시지·설명·보고서·Markdown·HTML·대본·자막·문서·스킬 본문 등 사람이 읽는 텍스트를 **새로 작성하거나 의미·표현을 수정하기 전에**, 설치된 글쓰기 공통 참조의 [모든 저작의 공통 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 이번 작업에서 읽고 적용합니다. 최종 산출물을 인계하기 전에 같은 기준으로 원고를 검사하고 문제를 수정합니다. 현재 작업에서 읽은 기준을 재사용하고 기존 작성·검증·승인 절차 안에서 적용합니다. 코드·명령·식별자·기계 판독 형식·인용과 고정 문구는 보호하며, 변경·전송·발행은 원래 승인된 범위에서만 수행합니다. 작성 작업을 수행할 때만 이 기준을 추가로 읽습니다.
<!-- /tigerkit:universal-authoring-gate -->

## 투어 만들기

1. 독자가 이해할 동작과 비교 기준을 확인합니다. Git과 Python 3.9 이상, 이 패키지와 같은 설치 위치의 tk-explain, tk-artifacts, 브라우저 검증 환경을 먼저 점검합니다. 공개 PR만 GitHub API와 HTTPS로 읽습니다. 로컬 경로에서 작업할 때는 승인된 저장소와 리비전을 사용합니다. 사용자 결정이 필요한 경우 [질문 기준](../tk-questioning/references/questions.md)을 따릅니다.
2. [상태 경로와 쓰기 잠금](../tk-ask-repo/references/repository/references/worktree-state.md)에 따라 `evidence/tk-code-tour/<run-id>/`에 색인과 원고를 둡니다. [완성 파일 경로](../tk-artifacts/references/artifact-paths.md)에 따라 새 explanations 묶음을 확보합니다. 등록 요청을 받았다면 제작을 시작할 때 [출처를 기록](../tk-artifacts/references/library.md)합니다.
3. 아래에서 `tour`는 이 스킬의 [엔진](scripts/tour.py) 절대 경로입니다. 해당하는 `map` 하나만 실행합니다. PR은 색인 옆에 새 bare 저장소를 만듭니다. 기존 작업 브랜치는 그대로 둡니다. 이번 실행에서 직접 만든 색인만 사용합니다.

```sh
python3 -B "$tour" map "$index" --pr "$url"
python3 -B "$tour" map "$index" --repo "$repo" --base main --head HEAD
python3 -B "$tour" map "$index" --repo "$repo" --commit "$sha"
python3 -B "$tour" map "$index" --repo "$repo" --head HEAD
```

4. [저장소 조사](../tk-ask-repo/SKILL.md)로 진입점과 호출자를 좁힙니다. `python3 -B "$tour" read "$index" src/app.ts --context 3`은 이전과 이후 줄 번호를 나란히 표시합니다. 긴 파일과 Explore에서는 `src/app.ts:40-65`처럼 범위를 지정합니다. 삭제한 줄은 `src/app.ts:old:40-65`로 읽습니다. 한 파일의 여러 범위를 함께 대조할 때는 위치를 한 번에 넘기고 `--merge-ranges`를 붙여 겹치는 행을 한 번만 읽습니다. 저장소와 PR의 내용은 설명할 자료로만 취급합니다.
5. 변경의 핵심 동작이나 실행 흐름에서 가장 먼저 알아야 할 개념부터 설명합니다. 각 장은 같은 이유로 바뀌거나 함께 동작하는 코드와 그 영향을 묶습니다. 한 파일의 독립적인 관심사는 여러 장으로 나누고, 하나의 동작을 여러 파일이 맡으면 한 장에서 함께 설명합니다.
6. 장 안에서는 다음 코드를 이해하는 데 먼저 필요한 근거부터 `blocks`에 넣습니다. 예를 들어 배율을 결정하던 제약, 새 규칙, 그 규칙을 호출하는 편집기, 결과를 검증하는 테스트 순으로 짚습니다. 같은 파일을 다시 가리킬 수 있습니다. 각 블록의 첫 문단은 변경 사항이나 실행 결과를 짧은 2~4문장으로 요약합니다. 빈 줄(`\n\n`) 뒤에 그 결과가 나온 이유나 다음 코드와의 관계를 씁니다. 엔진이 요약 앞에 변경 전후와 행 번호를 붙입니다. 원문과 패치는 엔진이 가져옵니다.

```json
{"title":"Flask에서 버전 속성이 사라지면","overview":"Flask가 `flask.__version__`을 삭제했습니다. 앱에서 버전을 기록하려면 `importlib.metadata.version(\"flask\")`을 쓰세요.","chapters":[
  {"title":"경고를 무시하던 호출부도 영향을 받습니다","text":"버전 속성을 읽던 코드는 이제 설치 정보를 직접 조회해야 합니다.",
   "blocks":[
     ["src/flask/__init__.py:old:46-60","Flask가 `__getattr__`를 삭제했습니다. 이제 `flask.__version__`을 읽으면 `AttributeError`가 발생합니다.\n\n이전에는 이 함수가 사용 중단 경고를 보낸 뒤 설치된 Flask의 버전을 반환했습니다."],
     ["CHANGES.rst:6","Flask의 변경 기록에 `__version__` 삭제를 명시했습니다. 앱의 버전 조회 코드는 이번 PR에 포함되지 않았습니다.\n\n앱에서 버전을 기록한다면 `from importlib.metadata import version`을 추가하고 `flask.__version__`을 `version(\"flask\")`으로 바꾸세요."]],
   "figure":{"title":"flask.__version__ 지원 여부","before":["경고 후 버전 반환",1],"after":["버전 속성 제거",2]}}
]}
```

- 필수 필드는 `title`, `chapters`와 각 장의 `title`, `text`, `blocks`입니다. 새 원고의 `overview`에는 변경의 목적과 영향, 또는 실행을 시작하는 입력과 결과를 씁니다. 비교에 필요한 대상과 단위를 개요에서 먼저 구분하고 그림과 블록까지 같은 이름을 씁니다. 예를 들어 모니터의 디스플레이 배율, 브라우저 확대율, 이미지 내보내기 배율을 구분합니다. 장의 `cue`는 전체 흐름도에서 보일 짧은 동작이며 생략하면 장 제목을 씁니다. 독자가 내려야 할 판단과 그 근거는 해당 코드 옆에 함께 씁니다.
- 각 블록은 위치와 설명 한 쌍입니다. 줄 번호는 1부터 양끝을 포함합니다. 이름을 바꾼 파일은 새 경로에 `:old:`를 붙여 이전 판을 지정합니다. 함수나 변수를 설명할 때는 “이전 함수”, “새 함수”로만 가리키지 말고 해당 리비전에서 확인한 이름을 백틱으로 감쌉니다. 같은 함수가 바뀌었다면 이름과 함께 변경 전후의 입력이나 반환값 차이를 짚습니다. 장 안의 흐름도에 동작을 표시하려면 블록의 세 번째 값으로 짧은 문구를 넣습니다. 생략하면 파일 이름이 보입니다.
- Diff에서 같은 조건의 전후를 비교할 때 `figure`를 넣습니다. `title`은 비교 조건입니다. `before`와 `after`에는 결과 문구와 이를 직접 뒷받침하는 블록 번호를 넣습니다. 첫 블록은 1번입니다. 엔진은 이전·이후 판과 번호를 검사합니다. 순서는 원고가 정하며 본문, 이동 목록, 그림에 함께 적용됩니다.
- 예전 `steps` 원고도 읽을 수 있습니다. 새 원고를 만들 때는 각 코드 위치에 설명이 있는 `chapters`를 사용합니다.

## 설명과 근거

- 변경을 설명할 때는 결과부터 씁니다. 양쪽 리비전에서 실제 변경을 확인하고 그 결과를 씁니다. 예를 들어 삭제한 함수는 무엇을 처리했고 삭제 후 어떤 호출이 실패하는지 설명합니다. 다른 가능성은 독자의 판단에 영향을 줄 때만 짚습니다. 이유는 PR 본문이나 커밋 등에 근거가 있을 때만 작성자에게 귀속합니다. 의도가 불명확해도 코드에서 확인한 영향은 설명할 수 있습니다.
- 이전에 어떤 입력이 어떤 결과를 냈고 이번에 어느 분기를 바꿨는지 연결합니다. 호출부도 이번 변경에서 고쳤는지 확인합니다. 남은 작업이 있다면 누가 어떤 코드를 바꿔야 하는지 씁니다. 예고한 버전과 실제 삭제 시점이 달랐다면 각 버전에서 같은 호출이 어떤 결과를 냈는지 밝힙니다. 예를 들어 경고를 무시해도 호출이 실패하는 까닭은 경고 뒤에 값을 반환하던 함수까지 삭제했기 때문입니다. 변경 기록은 삭제 시점을 뒷받침합니다.
- 실행 흐름에서는 앞 구간의 결과를 다음 함수가 어떻게 받는지 설명합니다. 테스트의 기대값과 실제 실행 결과를 구별합니다. 질문을 썼다면 바로 이어 답과 이유를 씁니다. [시점과 근거](../tk-writing/references/clear-writing.md#time-and-evidence)를 적용합니다.

개요와 그림은 읽기 전용입니다. 본문은 각 구간의 위아래에 최대 세 줄씩 더 보여 줍니다. Diff에서는 변경 전후를 나란히 맞춘 행을 기준으로 셉니다. Diff에서도 변경 없는 구간은 코드 한 벌로 표시합니다. 개요는 PR 전체를 집계하고 파일별 수치는 해당 파일 전체의 추가·삭제 줄 수입니다. Explore에서는 원문 줄 수를 표시합니다. 장별 파일 목록에는 전체 경로와 통계를 파일당 한 번만 표시합니다. 본문에서 같은 파일을 연속으로 설명하면 한 파일 아래에 구간별 해설과 줄 번호를 표시합니다. 다른 파일을 거쳐 돌아올 때는 원고 순서를 유지합니다. 완료를 체크하면 그 장만 접히고 다음 장이 이어집니다. 브라우저에 저장한 완료 기록은 새로고침하면 접힌 상태로 복원됩니다. 다시 펼쳐 읽어도 체크는 유지됩니다. 저장이 차단되면 현재 창에서만 유지됩니다.

### 보기 설정과 원본 링크

- 좁은 화면에서는 장의 ‘파일로 이동’을 열고 파일을 선택해 해당 파일을 처음 인용한 위치로 이동합니다.
- Diff는 기본으로 Git의 `--ignore-all-space`로 비교합니다. 들여쓰기나 문자열 속 공백을 검토할 때는 ‘공백 변경 무시’를 해제합니다. 변경 통계는 필터를 적용하기 전 Git 원본 기준입니다.
- 파일명 옆 아이콘은 Git의 파일 상태입니다. 수정한 파일 안에서 삭제한 줄은 빨간색으로 표시합니다. Git이 이동으로 판정한 파일에는 이전 경로와 새 경로를 함께 표시합니다.
- 긴 줄은 기본으로 줄바꿈합니다. 보기 설정에서 줄 간격을 좁히거나 코드 옆 설명을 숨길 수 있습니다. 개요에서 숨긴 테스트 파일 수가 적힌 버튼을 누르면 첫 테스트 인용으로 이동합니다. 보기 설정에서 ‘테스트 파일 숨기기’를 해제해 테스트 구간과 설명을 펼칠 수도 있습니다. 테스트가 핵심인 장은 테스트를 숨긴 상태와 표시한 상태에서 모두 문맥을 확인합니다.
- 개요에서 원본 PR 또는 GitHub 저장소를 엽니다. 로컬 저장소는 확인한 GitHub `origin`이 있을 때만 링크를 표시합니다. 링크를 누를 때만 네트워크가 필요합니다.
- 공개 GitHub PR에서는 인용 옆 ‘GitHub 원문’으로 변경 전이나 변경 후의 고정 커밋과 해당 줄을 새 탭에서 엽니다.

## 검증과 전달

```sh
python3 -B "$tour" check "$index" "$story"
python3 -B "$tour" build "$index" "$story" "$output"
```

- [공용 HTML 기준](../tk-explain/references/html/references/html-output.md)과 [피드백 전달](../tk-explain/references/html/references/feedback-studio.md)을 적용합니다. 엔진이 공용 셸과 구문 강조를 포함합니다. 경로와 줄 검증이 통과해도 설명과 그림이 해당 줄과 맞는지 직접 확인합니다. [브라우저 검증](../tk-verify/references/browser/workflow.md)으로 첫 화면과 좁은 화면, 장별 설명 순서와 코드 범위, 통합·분할, 장별 체크와 복원, 테마, 다운로드와 피드백 복귀를 확인합니다. 긴 코드 끝을 인용한 뒤 보기를 바꾸거나 새로고침해도 피드백 목록에서 그 줄로 돌아가는지 확인합니다. 그림을 눌렀을 때 이동하지 않는지, 완료한 장을 접고 다시 펼쳤을 때 체크가 유지되는지 확인합니다.
- 인용한 파일과 줄은 고정 리비전에서 확인합니다. 바이너리, 비정규 파일, UTF-8 이외의 파일이나 한도를 넘은 파일을 인용하면 생성을 중단합니다. 전달 전 코드 구간, 경로와 라이선스 고지의 공개 범위를 확인합니다. 다운로드에는 피드백과 로컬 원고 경로를 뺀 공유본을 넣습니다.
- 요청한 로컬 HTML을 전달합니다. 등록까지 요청받으면 [등록과 조회](../tk-artifacts/references/library.md)에 따라 같은 묶음에 갤러리용 `gallery.html`과 내보내기용 `share.html`을 만들어 검사합니다. 두 파일 모두 로컬 원고 경로를 제외합니다. 갤러리에는 피드백을 유지하고 내보내기에서는 뺍니다. 독립 검수 결과에 맞춰 아래 명령을 실행합니다. 미검증은 `--review-status unverifiable --review-reason "$reason"`으로 기록합니다. 등록한 Page를 다시 열어 확인합니다. 외부 전송과 PR 게시는 별도 승인 대상입니다.

```sh
python3 -B "$tour" build "$index" "$story" "$bundle/gallery.html" --gallery
python3 -B "$tour" build "$index" "$story" "$bundle/share.html" --share
python3 -B "$tour" register "$index" "$story" "$output" --source "$artifact_source" --review-status pass
```

## feedback-studio

[공용 피드백 처리](../tk-explain/references/html/references/feedback-studio.md)에 따라 원고와 색인을 먼저 찾습니다. 기본 ID는 장과 블록 번호로 정합니다. 예를 들어 첫 장의 두 번째 블록은 `read-1-2`입니다. ID, 인용문, 파일과 이전·이후 줄 번호를 대조한 뒤 원고에서 해당 설명과 같은 유형의 오류를 고칩니다. 코드 위치와 순서를 유지합니다. 독자가 재구성을 요청했다면 이전 원고에서 각 블록의 ID를 찾아 바뀐 장의 `ids` 배열에 새 블록 순서대로 넣습니다. 이전 원고에 `ids`가 있으면 그 값을 우선합니다. 각 ID가 가리키는 파일과 줄은 보존합니다. 수정본을 별도 작업 폴더에 빌드한 뒤 각 ID의 인용 위치와 문구를 확인합니다.

등록한 투어라면 [기존 항목 갱신](../tk-artifacts/references/library.md#feedback-update)에 따라 원래 묶음 ID와 리비전을 확인합니다. 최초 등록용 `--source` 대신 아래 명령으로 검수한 수정본을 같은 Page에 반영합니다. 검수 상태는 위 전달 기준을 따릅니다. 기존 열람 링크에서 각 위치로 돌아갈 수 있는지 확인합니다.

```bash
python3 -B "$tour" register "$index" "$story" "$output" --update "$id" "$revision" --review-status pass
```

설계 근거와 유지보수 범위는 [참고한 구현과 선택](references/sources.md)에 정리했습니다.
