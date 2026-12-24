<a id="new-isolated-checkout"></a>
# 새 격리 체크아웃

[작업 공간 안전](local-execution.md#workspace-safety)에서 기존 격리를 재사용할 수 없어 새 작업 체크아웃이 필요할 때 생성·초기화 경로를 정하기 전에 읽습니다.

새 workspace의 생성·초기화 경로를 선택하기 전에 [호스트 workspace와 setup 경계](workspace-setup.md)를 읽습니다. 호스트 경로를 쓸 수 없으면 [공통 폴백](workspace-setup.md#workspace-setup-fallback)을 적용합니다. `EnterWorktree`, `WorktreeCreate`, `/worktree`, `--worktree`처럼
에이전트가 호출할 수 있는 사용 가능한 호스트 기본 기능을 우선한 다음, 그 경로, 브랜치나 detached 상태,
HEAD를 새로 조회합니다. 정확한 계획과 격리 체크아웃에 대한 승인은 해당 호스트 기본 기능의 사용도 승인합니다.
동일한 승인 범위 안에서는 도구 이름과 관계없이 기존 결정을 재사용합니다.

안전한 호스트 기본 기능이 없을 때만 수동 `git worktree`를 사용합니다. 승인된 원천 HEAD에서 시작하고, 무관한
작업과 경로·브랜치 충돌을 피하며 결과를 검증합니다. 현재 HEAD가 아닌 ref에서 작업 브랜치를 만들 때는
상위 브랜치 추적이 상속되지 않게 합니다. 예를 들어 `git worktree add ... -b <branch> --no-track <base-ref>`를 사용합니다. 제품
변경 전에 작업 브랜치가 `origin/main`, `origin/dev`, `origin/production` 같은 공유 통합 브랜치를 추적하지 않는지
검증합니다. 해당 upstream 설정을 해제하거나, 안전한 격리를 입증할 수 없으면 `Blocked`를 반환합니다.
무관한 ignore 수정이나 격리 설정용 커밋을 만들지 않습니다.

수정하지 않고 이전 코드와 비교하거나 기준 테스트만 실행할 때는 작업 브랜치 대신 아래 명령으로 임시 checkout을 만들고, 끝나면 같은 `--repo`, `--skill`, `--run-id`로 `remove`를 실행합니다.

```sh
python3 /absolute/installed-skills/tk-ask-repo/scripts/base_checkout.py create --repo <절대-worktree> --skill tk-develop --run-id <run-id> --rev <commit> [--copy <비추적 파일>]
```

