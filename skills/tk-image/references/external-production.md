# 외부 이미지 제작 도구

메인 세션이 [후보와 표현](backend-selection.md#선택과-질문)을 확인하고 [외부 스킬 검토와 설치 승인](../../tk-skill-vet/references/workflow.md#review-and-approval)을 적용합니다. 출처와 버전, 선택 패키지 경로와 파일 지문, 필수 의존성, 호스트와 설치 위치를 확인합니다. 선택한 스킬이 요구하는 별도 도구나 모델도 같은 범위에서 검토합니다.

## Baoyu 패키지 캐시

기본 후보와 추가로 찾은 Baoyu 스킬 모두 필요한 패키지만 [공통 외부 스킬 캐시](../../tk-skill-vet/references/external-skill-cache.md)에서 준비합니다. 기존 기본 위치인 `${XDG_CACHE_HOME:-$HOME/.cache}/tigerkit/baoyu`를 재사용합니다. 설치가 필요한 경우 [외부 도구 준비와 기록](../../tk-skill-vet/references/external-tools.md)에 따라 설치의 이점과 현재 가능한 대안을 보여주고 선택을 받습니다.

`TREE`는 검토한 [공식 저장소](https://github.com/JimLiu/baoyu-skills)의 고정 커밋에서 `skills/<ID>`에 해당하는 Git 트리 ID(파일 내용·구조·실행 여부를 식별하는 값)입니다. 공식 Git 트리 조회나 신뢰할 수 있는 원본의 `git rev-parse "$REV:skills/$ID"`로 확인합니다. 캐시에서 읽은 값을 검증 기준으로 삼지 않습니다. 같은 트리라도 커밋·의존성·권한이 달라지면 기존 검토와 승인 범위를 다시 확인합니다.

[캐시 도우미](../scripts/baoyu_cache.py)는 검토한 트리를 확인하고 작업별 링크를 만듭니다. `LINK`는 새 제작 프로젝트의 호스트별 스킬 경로입니다. 캐시를 처음 채울 때만 검토한 패키지 디렉터리를 `--source "$SOURCE"`로 전달합니다.

```bash
python3 "$TK_IMAGE/scripts/baoyu_cache.py" --cache "$CACHE" --skill "$ID" --tree "$TREE" --link "$LINK"
```

성공하면 검증한 패키지와 링크 경로를 반환합니다. 이전 검토의 출처와 범위를 확인할 수 없으면 다시 검토합니다. 자동 버전 조회는 생략하고, 사용자가 `/tk-update third-party`에서 갱신을 요청하면 승인한 트리만 추가하고 설치 기록을 갱신합니다.

## 실행과 회수

[독립 제작 세션](../../tk-delegation/references/external-production.md#independent-production)에서 프로젝트 링크가 검증한 캐시를 가리키는지와 작업공간의 실제 로드 경로를 확인합니다. 호스트 호환성이나 캐시의 쓰기 격리가 확인되지 않으면 같은 트리의 검증한 작업별 사본을 사용합니다. 메인 세션은 결과 파일과 제작 근거를 원래 요청과 대조합니다.
