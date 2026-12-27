# 외부 이미지 제작 도구

현재 세션에서 [후보와 표현](backend-selection.md#선택과-질문)을 확정하고, 실제 호스트의 스킬 목록과 선택한 패키지의 `SKILL.md`를 확인합니다. 이미 쓸 수 있으면 그 세션에서 작업합니다. 필요한 경우에만 [외부 스킬 검토와 설치 승인](../../tk-skill-vet/references/workflow.md#review-and-approval)을 적용합니다.

## 공식 설치 경로

선택한 스킬만 승인된 호스트의 사용자 전역에 준비합니다. Baoyu와 특화 제작 도구에 같은 설치·확인 절차를 적용하되, 실제 설치 명령은 해당 저장소의 안내를 따릅니다.

### Baoyu

[Baoyu 공식 설치 안내](https://github.com/JimLiu/baoyu-skills#installation)의 Skills CLI를 사용합니다. 승인된 호스트와 필요한 Baoyu 스킬만 선택해 사용자 전역에 설치합니다. Skills CLI의 기본 심볼릭 링크 방식을 사용합니다.

```sh
npx skills add JimLiu/baoyu-skills -g -a "$AGENT" --skill "$SKILL_ID"
```

### 아이콘·캐릭터 로고·포스터

[voxel-icon](https://github.com/BIAsia/voxel-icon#install)과 [ip-as-logo](https://github.com/s1dashu/ip-as-logo-skill#install)는 Skills CLI를 지원합니다. 승인된 호스트에 전역으로 설치할 때는 기본 심볼릭 링크 방식을 사용합니다.

[mono-color 공식 안내](https://github.com/yanliudesign/mono-color-skill#install)와 [regional-culture-poster 공식 안내](https://github.com/dacnay816y62-hub/regional-culture-poster/blob/a980a4ac21a073608a182cec49d6bf1fba273c79/README.md)는 사용자 스킬 디렉터리에 저장소를 두는 방법을 설명합니다. 별도 위치에 공식 저장소를 내려받아 `SKILL.md`가 있는 전체 스킬 디렉터리를 호스트가 지원하는 사용자 스킬 경로에 심볼릭 링크할 수 있습니다. 실제 호스트에서 링크를 읽는지 확인합니다. `regional-culture-poster`는 내려받은 뒤 정적 검토한 커밋 `a980a4ac21a073608a182cec49d6bf1fba273c79`를 `git checkout --detach`로 선택하고 나서 링크합니다.

## 공통 확인

선택한 패키지가 추가로 요구하는 도구와 모델은 패키지의 문서를 확인합니다. 미설치이면 얻을 수 있는 기능과 필요한 설치를 제시하고, 필수 조건을 충족할 수 없으면 설치·보완 또는 중단을 제안합니다. 명령으로 확인할 수 있는 조건은 스크립트로 검사하고, 오류나 모호한 결과는 현재 세션에서 해당 환경의 실제 경로와 실행 결과로 재확인합니다.

설치 후에는 현재 에이전트가 실제 패키지와 도구를 로드하는지 확인합니다. 스킬 목록이 고정된 호스트에서는 호스트가 지원하는 갱신 또는 재시작 절차를 안내합니다. 작업 전에는 로컬 시험 버전만 확인합니다. 새 버전은 [외부 도구 준비](../../tk-skill-vet/references/external-tools.md#new-versions)에 따라 `tk-update` 실행 시 확인합니다. 실행 환경을 분리해야 하는 비교·평가에서는 [독립 제작 세션](../../tk-delegation/references/external-production.md#independent-production)을 사용합니다.
