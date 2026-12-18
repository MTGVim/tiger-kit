<a id="pr-base-and-rebase-readiness"></a>
# PR base와 rebase 준비 상태

특정 pull request 하나의 base 업데이트를 권고하거나 실행하기 전에 이 참조를 사용합니다. 목적과 base 준비 상태를 평가하며, rebase, push, 답글, 종료나 해결 처리를 허용하지는 않습니다.

<a id="fresh-evidence"></a>
## 최신 근거

정확한 저장소와 번호로 GitHub에서 현재 열린 pull request를 읽습니다. base 저장소/ref/SHA, head 저장소/ref/SHA와 최신 `mergeable`, `mergeable_state` 값을 확보합니다. merge 가능성이 `null`이나 `unknown`이면 잠시 기다린 뒤 같은 pull request를 한 번 다시 읽습니다. 원격 PR head는 현재 원격에서 확인한 값을 사용합니다.

merge 가능 상태만으로 base 상태를 확정할 수 없다면 현재 base ref SHA를 읽고, base 저장소에서 그 정확한 SHA를 정확한 PR head SHA와 비교합니다. GitHub가 두 커밋 모두의 근거를 반환한 경우에만 비교를 사용합니다. fork 간 비교이거나 비교가 불가능한 경우에는 브랜치가 최신이라는 근거가 되지 않습니다.

인증된 `gh`가 있으면 이 절과 아래 [base 평가](#base-assessment)의 상태 분류를 설치된 도우미 한 번으로 수행합니다.

```sh
python3 /absolute/installed-skills/tk-pr-rebase/scripts/base_readiness.py --repo <owner>/<repo> --number <PR>
```

도우미는 PR을 읽고 merge 가능성이 `null`이나 `unknown`이면 3초 뒤 한 번 다시 읽습니다. 출력 JSON에는 base·head의 저장소/ref/SHA, 현재 base ref SHA(`base.current_sha`), `mergeable`, `mergeable_state`, 검증된 비교(`compare`)가 들어 있습니다. GitHub가 두 커밋을 모두 돌려주지 않은 비교는 `compare`를 비우고 `compare_error`에 이유를 남깁니다. 250개를 넘는 head 커밋처럼 응답이 잘린 경우도 여기에 해당합니다. `verdict`는 `conflict`(`dirty`), `behind`, `no_rebase_evidence`, `unverifiable` 중 하나입니다. `clean`은 PR의 base SHA가 현재 base ref와 같거나 검증된 비교의 `behind_by`가 0일 때만 `no_rebase_evidence`입니다. fork 비교에서는 `behind_by > 0`만 판정 근거로 씁니다. 종료 코드 2는 PR이 열려 있지 않거나 GitHub를 읽지 못한 `Blocked`와 인자 오류입니다. 아래 목적 확인은 도우미 결과와 별도로 수행합니다. 도우미를 쓸 수 없으면 이 절을 직접 수행합니다.

<a id="purpose-before-refresh"></a>
## 갱신 전 목적 확인

먼저 PR의 diff와 연결된 의도에서 목표를 요약합니다. 최신 base에서 merge-base 이후 발생한
변경을 PR이 건드린 경로와 비교하며, 새 파일의 상위 디렉터리가 삭제되거나 이름이 바뀐 경우도
포함합니다. 경과 시간과 뒤처진 커밋 수만으로 전체 이력 조사를 정당화하지 않습니다.
경로와 동작이 영향을 받지 않았다면 이 검사는 간단히 유지합니다. 겹치는 변경, 제거된 아키텍처,
바뀐 소유권·API, 대체 가능성이나 명시적 재평가 요청이 있다면 관련 base 커밋을 살펴보고
목적과 경로를 기준으로 열려 있거나 merge된 대체 PR을 검색합니다. 열린 대안이 있다는 사실만으로
목표가 이미 충족되었다고 볼 수는 없습니다. 비교나 의도 근거를 확보할 수 없다면
목적 평가를 `Unverifiable`로 표시하고, 유효성을 추론하지 말고 업데이트를 중단합니다.

rebase나 갱신 전에 결정을 정확한 base/head SHA에 연결합니다.

- `Update`: 목표가 여전히 필요하며 접근 방식이 현재 구조에 맞습니다.
  base 평가와 기존 승인·lease 관문으로 진행합니다.
- `Rework`: 목표가 여전히 필요하지만 기계적인 업데이트가 제거된 구조를 복원하거나
  낡은 접근 방식을 유지하게 됩니다. 현재 구조에서 필요한 최소 변경을 설명하고,
  범위 결정을 위해 일반 업데이트 경로를 중단합니다.
- `Close`: 검증된 대체 구현이나 의도적인 제거로 목표가 불필요해졌습니다.
  근거를 인용하고 종료를 권고합니다. 이 판정 자체로 PR을 종료하지는 않습니다.

일반 갱신은 `Update`인 경우에만 진행합니다. 충돌 없는 rebase는 목적의 유효성을
입증하지 않습니다. base/head가 바뀌거나 충돌 해결 중 새로운 의도가 드러나면 재평가합니다.
발행 전에 최종 diff와 커밋 열을 비교하여 제거된 내용의 복원,
중복 수정이나 빈 결과가 있는지 확인합니다. 호출자의 최신성·권한 규칙을 유지합니다.

<a id="base-assessment"></a>
## base 평가

- `dirty`는 GitHub가 merge 충돌을 보고했다는 뜻입니다. merge하려면 먼저 브랜치 통합·업데이트가 필요합니다. `tk-pr-rebase` 경로가 승인되었다면 사용하되, 저장소 정책이 rebase를 특정하여 요구하지 않는 한 rebase만이 유일한 해결책이라고 주장하지 않습니다.
- `behind`이거나 검증된 비교에서 `behind_by > 0`이면 PR head에 없는 커밋이 base에 있다는 뜻입니다. 브랜치 업데이트를 권고합니다. 검증된 브랜치 보호나 저장소 정책이 최신 base를 요구하는 경우에만 필수 업데이트라고 표현합니다. 사용자가 해당 작업을 승인하면 rebase가 TigerKit의 정식 경로가 됩니다. 리뷰 대응을 알리지 않고 이력 재작성으로 확대하지 않습니다.
- 정확한 base/head 근거와 함께 최신 `clean` 상태가 확인되면 base 최신성을 위한 rebase가 필요하다는 근거가 없습니다.
- `unstable`, `blocked`, `draft`, 실패한 검사, 해결되지 않은 피드백이나 누락된 리뷰만으로는 rebase가 필요하다고 볼 수 없습니다. 결정에 영향을 준다면 정확한 base 상태를 별도로 확인합니다.
- 상태가 계속 불명확하고 정확한 비교도 불가능하다면 rebase 평가를 검증 불가로 보고합니다. 근거가 없으면 rebase 필요 여부를 미확인으로 보고합니다.

실질적인 결과를 자연어로 설명합니다. 충돌이 있는지, base가 앞서 있는지, rebase 필요성이 확인되지 않았는지, 상태를 검증하지 못했는지 설명합니다. 근거를 정확한 PR과 현재 SHA에 연결해 유지합니다.
