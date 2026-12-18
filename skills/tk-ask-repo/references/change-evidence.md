<a id="evidence-binding"></a>
# 근거 결합

변경 모드에서는 초안을 작성하기 전에 저장소와 요청 대상을 확정합니다. 전체
base/head SHA와 비교 의미를 고정합니다. PR/브랜치는 보통 merge base를 사용하고, 명시적인
범위는 그 양 끝점을 사용합니다. worktree는 `python3 /absolute/installed-skills/tk-ask-repo/scripts/worktree_snapshot.py snapshot --repo <worktree>`
한 번으로 HEAD·staged/unstaged diff·untracked 내용을 묶은 `digest`를 고정합니다. 초안을 넘기기 전에
`verify --expect <digest>`로 다시 확인합니다. `Stale`이면 새로 고정해 근거를 다시 읽고, `Blocked`이면 해당 근거를 `Unverifiable`로 기록합니다. PR에 접근할 수 없으면 PR 근거의 공백을 별도로 기록합니다.
두 스냅샷에서 주변 호출자, 모델, 테스트와 설정을 읽습니다. 삭제된
코드는 base 행으로, 새 코드는 head 행으로 인용합니다. 커밋하지 않은 파일은 고정한 `digest`와
그 스냅샷에서 읽은 행 번호로 검사한 원본을 식별합니다.
변경된 행만이 아니라 동작, 보존된 불변 조건과 중요한 경계 사례를 추적합니다.
참조된 issue/RFC/ADR의 의도는 코드로 확인한 동작과 별도로 읽습니다. 깨졌거나
검증되지 않은 불변 조건은 설명의 한계로 공개한 상태를 유지합니다. 결함 판정은 `tk-review`가 담당합니다.
의미 있는 동작을 묶고, 확인된 기계적 변경은 덜 강조하되
보안, 스키마, 호환성, 마이그레이션 또는 생성된 API의 변경을 숨기지 않습니다.

개념 모드에서는 저장소 예시를 특정 commit에 고정합니다. 최신성에 민감하거나 전문적이거나
불확실한 주장은 1차 출처에서 검증합니다. 웹 URL, 접근 날짜, 관련 버전과
뒷받침하는 구절을 기록합니다. 검색 스니펫은 탐색 수단이며, 직접 확인한 근거가 아닙니다. 커뮤니티
용어의 기원을 논하기 전에 정의·용어집과 1차 사용례를 확인합니다. 무엇을 확인했는지 명시한 뒤에만
기원이 검증되지 않았다고 말합니다. 한 번의 검색에서 나오지 않았다고 기원이 없다는 뜻은 아닙니다.
불확실성, 충돌, 필수 조건과 제공된 질문·그림 입력을 보존합니다.
측정값, 시뮬레이션값과 예시값을 구분하여 표시합니다. 벤치마크나 런타임 근거인 것처럼 암시하지 않습니다.

아래의 간결한 근거 형식을 사용하고, 적용되지 않는 필드는 생략합니다. 대화에서는 해당 사실과 출처를 현재 맥락에 유지하고 주장 옆에 인용합니다. 파일 산출물을 요청한 경우에만 `evidence.md`로 저장하고, 일반 대화에서는 확인한 근거를 직접 전달합니다.

```text
mode / reader goal / run ID:
repository / base / head / comparison meaning:
worktree snapshot: staged, unstaged, untracked hashes
claim | version-qualified path:line or URL | access date | supporting passage | observed/inferred/example
preserved invariants / verification limits:
supplied finite set: used / partial / unavailable / omitted-with-reason
```

전달하기 전에 행 범위와 이동하는 ref를 다시 확인합니다. 고정한
스냅샷을 유지하고 공개하거나, 영향받은 설명 전체를 갱신합니다. 동일한 확인 revision의 근거를 사용합니다. 검토자에게도 같은
대화 근거 또는 산출물의 근거 파일과 실제 출처를 그대로 제공합니다. 비공개 코드는 웹 검색어와 공개 산출물에 넣지 않습니다.

<a id="page-reproduction"></a>
## 런타임 값과 부재 주장

설정값은 코드 기본값, 환경별 프로파일, DB·원격 override, 실제 응답 측정 순으로 확인하고 어느 계층까지 확인했는지 값 옆에 적습니다. 이 순서를 모든 시스템의 실제 우선순위로 가정하지 말고 해당 시스템의 override 관계도 확인합니다. 운영·DB 접근은 기존 승인 범위 안에서만 하며 필요한 필드만 추출하고 비밀 값을 출력하지 않습니다. 측정하지 못한 기본값을 운영값으로 쓰지 않습니다.
“없다”는 주장은 검색 계층(프런트엔드·백엔드·설정)과 검색어를 함께 적고, 한 계층만 봤으면 “백엔드에서는 찾지 못했다”로 범위를 제한합니다. 위임받은 `path:line`은 직접 열어 결론과 대조합니다. 어느 팀이나 화면이 값을 바꾼다고 서술하기 전에 실제 화면·API 호출부와 접근 가능한 근거를 확인하고, 없으면 담당 주체를 추측하지 않습니다.
