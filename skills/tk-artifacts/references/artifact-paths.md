<a id="artifact-paths"></a>
# 등록용 산출물 경로

최종 파일은 기본적으로 `~/.tigerkit/artifacts/<type>/<slug>/`에 묶습니다. `explanations`, `documents`, `slides`, `motions`, `videos`, `audio`, `images`, `comics`, `atlases`, `whiteboards`, `data`, `comparisons`, `lab`을 사용합니다. 명시한 목적지와 기존 묶음을 보존합니다. 이전 작업 디렉터리 묶음은 등록 요청에 한해 [호환 복사 절차](library.md)를 사용합니다. 공개 부속 파일은 개별 지정하고, 비공개 비교 키·비밀·원시 기록은 등록 범위에서 제외합니다.

임시 파일과 검증 근거는 [작업 출력 경로](../../tk-ask-repo/references/output-paths.md)를 적용합니다.

<a id="optional-durable-final-artifacts"></a>
## 선택적 지속 최종 산출물

새 독립 산출물은 `scripts/durable_artifacts.py resolve --kind <type> --slug <safe-topic-slug> --create`로 준비합니다. 절대 경로인 path와 묶음 bundle을 반환합니다. 단일 HTML 종류의 path는 묶음 안의 파일이며 나머지는 묶음 디렉터리입니다. 명시적 목적지는 --explicit으로 전달합니다. 독립 제작물은 Git 없이 준비할 수 있습니다. Git이 있는 경우 도우미는 저장소와 worktree 경계를 함께 확인하며 목적지의 심볼릭 링크를 거부합니다. 새 묶음은 배타적으로 디렉터리를 만들어 확보합니다. 기존 산출물은 덮어쓰지 않습니다. 학습 공간을 찾거나 새 기본 학습 공간을 준비하는 `study` 분기는 `--repo`와 설치된 `tk-ask-repo/scripts/worktree_state.py`의 절대 경로를 가리키는 `--state-resolver`를 전달합니다. 기존 study 공간과 `durableRoot` 설정은 재개에 사용할 수 있습니다. 새 최종 산출물에는 별도 경로 선택 인터뷰를 하지 않습니다. 기존 작업의 재개는 기존 위치를 확인합니다.
