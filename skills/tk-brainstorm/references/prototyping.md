# 실행형 시제품과 비교

`tk-brainstorm`은 독립 UI·로직 시제품과 제품 설계 비교에, `tk-develop`은 현재 구현 준비의 미결 결정을 실제 화면·행동으로 판단할 때 이 참조를 읽습니다. 호출자가 기존 근거·결정·승인을 이어받습니다.

## 범위와 경로

- 시제품은 승인된 가설·비교 범위·인수 기준만 검증합니다. 사용자 선택이나 제품 변경 승인을 대신하지 않고, 시제품 코드를 제품으로 자동 승격하거나 commit하지 않습니다.
- 같은 작업에서 이미 유효한 승인을 턴과 하위 단계에 이어 적용하고, 기존 소유자가 승인한 범위만 진행합니다. 상위 실행에 필요한 결정과 근거를 반환하며 새 중요 결정·범위·권한 변화·사용자만 제공할 입력이 생겼을 때만 다시 묻습니다. 정확한 원격 전송과 파괴적 실행은 대상·행동의 별도 승인을 받습니다.
- 저장소에서 실행하는 기본 산출물과 receipt 경로는 `<state-root>/prototypes/<slug>/`입니다. 이 경로는 기존 시제품과 결과를 읽기 위한 경로이기도 합니다. 기존 파일과 receipt를 이름 변경하거나 `<state-root>/designs/<slug>/`로 자동 이동하지 않습니다.
- 제품 설계를 지속하는 `SPEC.md`와 `DESIGN.md`는 승인된 경우 `<state-root>/designs/<slug>/`에 둡니다. 시제품은 두 문서를 대신하지 않습니다. 독립 prototype 요청은 prototype만 검증하며 전체 설계 문서를 요구하지 않습니다.
- 쓰기 전에 [산출물 경로](../../tk-ask-repo/references/output-paths.md)에 따라 worktree 상태 루트와 경로의 nonsymlink 소유권을 확인합니다. 경로가 안전하게 확인될 때만 진행합니다. 의존성, manifest, lockfile 또는 기존 제품 route를 보존합니다.
- `<state-root>/prototypes/<slug>/`를 쓰지 않고 호스트 인라인 HTML을 전달하는 예외는 해당 호스트의 시각화 스킬이 실제 활성화되어 있고 지정 출력 경로의 소유권·쓰기 가능성을 확인했을 때만 적용합니다. Orca에서는 `orca-native-chat:orca-chat-visuals`와 `ORCA_CHAT_SCRATCH_DIR`가 모두 확인되어야 합니다. 환경변수 이름만으로 호스트 계약이나 경로 안전성을 추정하지 않습니다. 이 예외는 제품 route, 실제 데이터·네트워크 연동, 보존할 사용자 피드백 또는 사용자가 파일을 요청한 경우에는 적용하지 않습니다.
- mock과 실제 통합을 분리합니다. mock 결과는 mock 범위만 입증합니다. 승인되지 않은 계정, 인증, 설치, 전송, 원격 발행이나 사용자 데이터를 사용하지 않습니다.

<a id="reference-structure-comparison"></a>
## UI 배치 비교

배치·크기·가림을 판단할 때는 [UI 배치 비교](ui-layout-comparison.md)를 따릅니다. 실제 조작이나 제품 검증에는 아래 실행·인계 계약을 적용합니다.

## 독립 시제품이 필요한 경우

선택을 되돌리기 어렵고 스케치만으로 차이를 가릴 수 없으면 승인된 범위에서 [독립 후보 비교와 합성](../../tk-delegation/references/candidate-comparison.md)을 적용합니다. 같은 초기 상태와 사용자 과제로 서로 다른 구조를 시험합니다. 예를 들어 두 요금 규칙에는 같은 경계 입력을 주고, 두 화면에는 같은 조작 순서를 적용합니다. 실제로 확인한 차이와 사용자가 선택할 부분을 나눠 제시합니다.

## 비교와 표현 경로

LLM으로 만든 시안은 해당 갤러리 항목에 실제 모델 ID와 추론 강도를 표시합니다. 변형 갤러리 빌더의 `items`에는 시안마다 `"llm": {"model": "모델 ID", "effort": "추론 강도"}`를 넣습니다. 제작 기록에 값이 없으면 `미확인`, 호스트가 추론 강도 설정을 제공하지 않으면 `해당 없음`으로 표시합니다.

후보를 보며 선택을 기록하는 경우 [변형 갤러리 빌더](../scripts/build_variant_gallery.py)를, 화면 영역의 실측값을 비교하는 경우 [UI 배치 비교 빌더](../scripts/build_ui_layout_comparison.py)를 사용합니다. 자체 인터페이스가 필요한 시제품은 요구 동작을 직접 구현하고 [오프라인·접근성](../../tk-explain/references/html/references/html-output.md#common-single-html-contract)과 [공용 HTML 전달 절차](../../tk-explain/references/html/references/feedback-studio.md#deliver-procedure)를 적용합니다. 선택 기록이나 측정 결과를 전달할 시제품에는 공용 결과 복사와 결과 다운로드를 붙입니다.

질문에 맞는 가장 작은 출력 방식을 고릅니다.

- **정적 출력:** 형태·위계·공간 비교가 질문이고 조작이 필요 없을 때 이미지나 고정 프레임을 사용합니다.
- **동적 시제품:** 상태 전이, 입력 순서, 키보드 동작이나 사용자가 순서를 바꾸어야 판단할 수 있을 때만 조작 화면을 만듭니다.
- **순수 로직 harness:** 입력·출력 규칙을 비교할 때 현실적인 예시 I/O와 최소 adapter를 사용합니다. 단순 I/O 비교를 위해 HTML이나 조작 화면을 만들지 않습니다.

대안을 만들 때는 콘텐츠·데이터·상태를 같게 유지하고 결정에 영향을 주는 속성만 바꿉니다. 실질적인 대안이 2–3개 있으면 같은 기준으로 비교하고, 세 번째 선택지가 새 판단을 돕지 않으면 추가하지 않습니다. 넓은 화면에서는 읽기 쉬운 경우 2–3개를 나란히 보이고, 좁은 화면에서는 세로로 쌓습니다. 전환형 비교는 변형 ID와 비밀이 아닌 시나리오 ID를 보존해 새로고침·직접 열기에서도 같은 상태를 복원합니다. 입력·인증·개인정보를 URL에 넣지 않습니다.

기존 UI 선택을 비교할 때는 [UI 패턴 비교 기준](ui-pattern.md#ui-pattern-comparison)을 적용합니다. 미결 결정에 관계된 차원만 바꾸고, 색상·대비·상태 식별 질문에서는 나머지 레이아웃과 동작을 유지합니다. 흐름·아키텍처·탐색은 그것이 결정 질문일 때만 바꿉니다. 새 웹 UI의 시각 방향이 미결이고 적용할 디자인 가이드나 선례가 없을 때만 [신규 웹 UI 디자인 기준](../../tk-develop/references/frontend-design.md)을 읽습니다.

URL이나 파일 fragment의 variant·scenario ID는 알 수 없는 값이면 기본값을 명시하고, 화면 전환 뒤에도 같은 상태 스냅샷을 재사용합니다. 상태 구조가 달라 스냅샷을 공유할 수 없으면 공통 초기 상태와 같은 행동 순서로 재생합니다. 비교 전환 UI는 평가할 제품 UI와 구분하고 키보드 포커스와 선택 상태를 확인하며, 입력·편집 영역의 키를 가로채지 않습니다.

저장소 UI stack, 기존 component, token과 route/harness를 조사한 뒤 승인된 범위 안에서 재사용합니다. 의존성이나 manifest/lockfile을 바꾸지 않습니다. 사람에게 보여 주는 HTML 시안은 저장소 token 사용 여부와 관계없이 [공용 컴포넌트](../../tk-explain/references/html/references/html-output.md#frozen-delivery-theme), [오프라인·접근성](../../tk-explain/references/html/references/html-output.md#common-single-html-contract), [독자 계약](../../tk-explain/references/html/references/html-output.md#reader-contract), [공통 테마](../../tk-explain/references/html/references/html-output.md#shared-theme), [정적 검사](../../tk-explain/references/html/references/html-output.md#static-checks-and-render-verification)와 [공용 전달 절차](../../tk-explain/references/html/references/feedback-studio.md#deliver-procedure)를 적용합니다. 비교표·코드 인용·다운로드·도해·미디어가 있으면 [비교표](../../tk-explain/references/html/references/html-output.md#comparison-table), [코드와 참조](../../tk-explain/references/html/references/html-output.md#code-and-reference-components), [다운로드](../../tk-explain/references/html/references/html-packaging.md#download-and-file-sharing), [도해](../../tk-explain/references/html/references/html-output.md#conditional-figure-authoring), [미디어 내장](../../tk-explain/references/html/references/html-packaging.md#self-contained-media)을 추가로 적용합니다. 외부 도구를 자동 설치하지 않습니다.

사람이 여는 HTML 전달본에는 공통 studio 계약을 적용합니다.

결정 대상이 반응형이거나 사용자가 크기를 바꾸는 컨테이너 안에 놓이면 실제 폭(최소·기본·최대)을 근거와 함께 정하고 시안 안에 CSS 기반 폭 전환을 둡니다. 각 폭의 실제 화면과 전환 동작을 확인하고 캡처를 비교 근거로 남깁니다.

비교 산출물의 표시 순서를 정할 때 [추천안 순서](../../tk-questioning/references/questions.md#recommended-option-order)를 적용합니다. 첫 번째 추천안에 배지와 강조 테두리를 붙이고, 비교표의 해당 행에도 추천을 표시합니다. 추천할 근거가 없으면 그 이유를 산출물에 씁니다.

변형 갤러리에 추천안을 표시할 때는 추천 후보의 기존 `id`를 manifest의 `recommended_id`에 넣습니다. 갤러리는 추천 후보를 첫 번째 A안으로 표시하고, 나머지 후보에는 입력 순서대로 B안부터 붙입니다. 자료에 표시할 후보 이름에는 순서 라벨을 미리 넣지 않습니다. 이 비교에서는 기준안도 판정할 수 있고, 결과를 저장할 때는 각 후보의 기존 `id`를 씁니다. 질문 도구와 비교표도 갤러리의 표시 순서와 라벨을 따릅니다.

## 실행과 receipt

실행은 `가설·인수 기준 → 격리 경로와 fake/real 경계 → 정적·동적 출력 또는 순수 harness 선택 → 실제 실행 → 비교와 인계` 순서로 합니다. 필요할 때 `tk-verify`가 실제 브라우저 제공자를 선택하고 headless profile, 서버, capture와 정리를 담당합니다. 선택된 제공자를 임의로 바꾸거나 검증 없이 화면·행동 `Pass`를 주장하지 않습니다. 비시각 순수 harness에는 browser provider를 강제하지 않습니다.

개발 서버가 필요하면 `tk-verify`에 정확한 `command`, `cwd`, 대상 URL, 인증 방식과 readiness 조건을 인계합니다. 시작·대기·종료는 `tk-verify`가 맡고, 검증을 위해 만든 실행 소유 harness만 정리합니다. 기존 route, 의존성과 제품 소스는 보존합니다.

각 실행은 결과의 `## Tested` 아래에 실제 receipt를 기록합니다. 명령을 요약하거나 경로를 추정하지 않습니다.

```text
Command: <exact command and arguments>
CWD: <absolute worktree or route path>
Provider: <actual provider, version and execution path | N/A (non-web)>
Exit code: <integer>
Output: <bounded summary or absolute output path>
Artifact: <absolute path | none>; ownership: run-owned | pre-existing
Screenshot: <absolute path | N/A>; actual inspection: yes | no | N/A
```

기존 PNG/GIF와 직접 확인한 이미지 내용을 보존합니다. 캡처, 이미지 확인, 미디어 제작과 웹 비교 검증은 서로 다른 결과입니다. `tk-verify`가 반환한 실제 제공자와 기준별 runtime 근거가 있을 때만 prototype 비교를 `Pass`로 판정합니다. 제공자를 거치지 않은 웹 실행, 임의 전환, 출력 미수집, 캡처 미확인, fake를 실제 연동으로 취급한 결과는 해당 범위에서 `Unverifiable`입니다.

상위 승인 Seed 또는 PR 검토 계획에 `PR evidence: required`가 있고 비교가 `Pass`이며 screenshot이 해당 기준을 직접 입증할 때만 발행 측이 소비하는 manifest를 냅니다. `evidence_required: true`, `evidence_kind: visual-change`, `verification_status: Pass`, 검증 기준·비교·한계와 role, 실행 소유 절대 경로, origin이 없는 정확한 `display_route`, state/region, viewport를 포함합니다. 검증자가 반환한 metadata를 재사용하고 원시 URL이나 생성자 식별자를 만들지 않습니다. 이 manifest는 시제품 비교 근거이지 제품 runtime 인수 판정이 아닙니다. `Fail | Blocked | Unverifiable`이면 `verification_status: Pass`인 manifest를 내보내지 않습니다.

선택이 후속 구현에 영향을 주면 [선택 prototype 인계](selection-handoff.md)를 읽습니다. 결정 ID, 변형 ID, 원래 절대 경로, 출처, 정확한 command/receipt와 검증 상태를 같은 작업에 연결합니다. 추천이나 시제품 결과를 사용자의 선택·승인으로 기록하지 않습니다.

## 실패와 정리

| 조건 | 첫 행동 | 계속 실패하는 경우 |
|---|---|---|
| 쓰기가 중단되거나 일부만 완료됨 | 실행 소유임을 입증한 미완성 산출물만 정리합니다. | `Fail`; 안전하게 정리할 수 없는 경로를 보고합니다. |
| 서버 또는 harness가 실패함 | 명령, 종료 코드와 fake/real 경계를 보존합니다. | `Fail`; 제품·의존성 범위로 넓히지 않습니다. |
| 실행은 됐지만 출력 또는 screenshot 근거가 없음 | 같은 경계에서 한 번만 수집을 재시도합니다. | `Unverifiable`; `Pass`를 주장하지 않습니다. |
| 기존 산출물과 소유권·상태가 충돌함 | 기존 경로를 보존하고 근거를 기록합니다. | `Blocked`; 다른 경로를 고르기 전에 결정권자에게 돌려보냅니다. |
| 정리가 실패함 | 실행 소유 프로세스와 경로를 다시 식별합니다. | `Fail | Unverifiable`; 기존 route·프로세스를 보존하고 잔여물을 보고합니다. |
| 요청이 제품 반영·승격·commit으로 확장됨 | 시제품 범위를 멈추고 `tk-develop`에 별도 구현 요청으로 분리합니다. | `Blocked`; 자동 승격하지 않습니다. |

서버·브라우저·route/harness, temporary copy와 임시 lock은 이번 실행의 소유 자원만 종료·정리합니다. 기존 산출물, 다른 실행, 사용자 profile과 무관한 worktree를 지우거나 종료하지 않습니다. 최종 출력은 `## Confirmed`, `## Production implication`, `## Tested`, `## Variants or harness`, `## Still fake` 중 해당하는 절을 사용하고 정확히 하나의 `Pass | Fail | Blocked | Unverifiable` 상태를 표시합니다. 이 상태는 시제품 실행 결과이며 SPEC lifecycle이나 결정 행 상태를 대신하지 않습니다. 제품 결정·근거·인계 상태의 분리는 공통 [설계 속성 정본](design-attributes.md#decision-state-separation)을 따릅니다. 실제 제품 통합과 사용자 피드백을 시제품 자체의 근거로 주장하지 않습니다.

문서 빌더로 조립한 나란히 비교가 본문 열보다 넓으면 `[[figure-wide:id]]`를 사용합니다. 66rem과 1440px에서 그림 경계와 고정 조작 요소가 겹치는지 측정하고 비교 근거에 남깁니다.
