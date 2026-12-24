<a id="artifact-paths"></a>
# 최종 산출물 경로

최종 파일과 원본은 작업한 곳에 보관합니다. 기본 위치는 현재 저장소 worktree의 `.tigerkit/artifacts/<slug>/`입니다. Git 없이 작업하면 현재 작업 디렉터리 아래 같은 경로를 사용합니다. 사용자가 지정한 목적지와 기존 작업을 재개할 때의 경로는 그대로 사용합니다.

사용자가 개인 라이브러리 등록을 요청하면 [등록 절차](library.md#등록-및-전달)에서 공유 파일을 지정합니다. Open Artifacts에는 공유용 HTML과 지정한 파일만 등록하고 원본은 작업 묶음에 보관합니다. 영상, 이미지, 자막이 있는 공유본에는 [HTML 내장 기준](../../tk-explain/references/html/references/html-packaging.md#self-contained-media)을 적용합니다.

임시 파일과 검증 근거는 [작업 출력 경로](../../tk-ask-repo/references/output-paths.md)를 적용합니다.

<a id="optional-durable-final-artifacts"></a>
## 선택적 지속 최종 산출물

새 독립 산출물은 `scripts/durable_artifacts.py resolve --kind <type> --slug <safe-topic-slug> --create`로 준비합니다. 절대 경로인 `path`와 묶음 `bundle`을 반환합니다. `--repo`로 실제 작업 위치를 전달합니다. 단일 HTML 종류의 path는 묶음 안의 파일이며 나머지는 묶음 디렉터리입니다. 명시적 목적지는 --explicit으로 전달합니다. 독립 제작물은 Git 없이 준비할 수 있습니다. Git이 있는 경우 도우미는 저장소와 worktree 경계를 함께 확인하며 목적지의 심볼릭 링크를 거부합니다. 새 묶음은 배타적으로 디렉터리를 만들어 확보합니다. 기존 산출물은 덮어쓰지 않습니다. 학습 공간을 찾거나 새 기본 학습 공간을 준비하는 `study` 분기는 `--repo`와 설치된 `tk-ask-repo/scripts/worktree_state.py`의 절대 경로를 가리키는 `--state-resolver`를 전달합니다. 기존 study 공간과 `durableRoot` 설정은 재개에 사용할 수 있습니다. 새 최종 산출물에는 별도 경로 선택 인터뷰를 하지 않습니다. 기존 작업의 재개는 기존 위치를 확인합니다.
