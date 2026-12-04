# ADR 0019: 제품 설계 속성·명세·Ready Seed 경로

## 상태

승인됨 — 이슈 [#587](https://github.com/MTGVim/tiger-kit/issues/587)의 승인된 로컬 범위에서 적용합니다. 로컬 인수 검증은 작업 근거와 구분해 기록합니다.

## 맥락

아이디어 탐색과 SWE 준비는 별도 진입점이었지만, 제품 UI·게임·영상 결정에 기능, 공간, 동작, 시각 언어와 인수 기준을 연결하는 공통 계약이 없었습니다. 스크린샷이나 시제품의 추천이 승인된 결정처럼 전달될 수 있었고, `SPEC.md`와 `DESIGN.md`의 책임도 정해져 있지 않았습니다. 런타임 Ready Seed는 기존 소문자 경로를 사용했습니다. 기존 `tk-brainstorm`의 아이디어·목표·방향 탐색과 기존 `tk-prototype`의 실행·비교 시제품 책임을 구분해 유지할 필요도 있었습니다.

TigerKit은 조합 가능한 Agent Skills입니다. 공통 설계 참조는 `tk-doctor`의 engineering 자원에 둡니다. `tk-brainstorm`은 대화형 아이디어·대안 탐색을 유지하고, `tk-design`은 제품 설계와 기존 `tk-prototype`의 시제품 실행·비교 책임을 소유하며, `tk-develop`은 SWE 구현을 소유합니다. 이 역할들은 기존 질문·검증·Seed·SDD·handoff·PR 근거 계약을 호출합니다. 별도 studio, 실행기, 결정 DB, alias 스킬이나 새 승인 경계를 두지 않습니다.

## 결정

### 역할과 라우팅

- `tk-brainstorm`은 아이디어·목표·방향·대안을 대화로 탐색하고 합의합니다. 제품 과업의 실제 경험을 관찰하는 읽기 전용 감사는 `tk-audit`가 소유합니다. 중요한 제품 설계 결정이 남으면 근거와 기존 결정을 유지해 같은 작업에서 `tk-design`으로 연결하고 돌아옵니다.
- `tk-design`은 명시적인 제품 설계와 근거 기반 대안을 소유하고, 독립적으로 요청된 UI·로직 prototype 및 이전 `tk-prototype`의 실행·비교·receipt 계약도 이어받습니다. Prototype은 `.tigerkit/prototypes/<slug>/`의 기존 승인된 산출물 경로를 유지합니다. `tk-design`은 아이디어 탐색과 제품 구현을 흡수하지 않으며, 설계 권한은 제품 구현 승인이 아닙니다.
- `tk-develop`은 오류 진단·기능 개발·수정을 계속 소유합니다. 명확한 버그, 명세 복원, 내부 리팩터링과 비시각 로직에는 설계를 강제하지 않습니다. 중요한 제품 소유 결정이 남으면 동일 작업의 근거를 `tk-design`으로 보내고 돌아옵니다.
- `tk-doctor`의 [설계 속성 정본](../../skills/tk-doctor/references/engineering/references/design-attributes.md)은 적용 가능한 맥락·기능·정보·구성·적응·상호작용·행동·모션·표현·접근성·통합 속성만 선택하도록 합니다. 고정 질문지가 아닙니다.
- 결정은 안정된 ID, 유형·상태, 값·조건·단위, 출처·승인 주체, 이전 보존 제약과 측정 가능한 인수 방법을 가집니다. 결정 상태(`Proposed | Approved | Unresolved | Superseded`), `SPEC.md` lifecycle(`Draft | In Review | Frozen`)과 실행·인계 결과(`Pass | Fail | Blocked | Unverifiable`)를 별도 위치에 기록합니다. 실행 결과를 결정 상태에 넣거나 확인 불가 근거로 기존 승인을 바꾸지 않습니다. 관찰, 추론, 적용·변형·제외·미확인을 구분합니다. 추천을 사용자 선택으로 기록하지 않습니다.
- 기본 단계는 `Discover → Define → Structure → Behavior → Appearance → Integrate`이며 필요 없는 단계는 합치거나 건너뜁니다. 각 반복은 미결 속성 선택, 최소 비용 prototype, 실제 화면·행동 확인, 결정 협의와 영향받은 결정만 갱신하는 순서로 진행합니다. 기존 `Quick | Explore | Prototype` UI 패턴 의미를 재사용합니다.
- 선택 handoff에는 결정 ID·prototype 변형 ID·원래 실행의 절대 경로·출처·명령·검증 상태를 담습니다. 다른 stack에서도 승인된 속성을 보존합니다. 원본 근거에 접근할 수 없으면 근거 결과를 `Unverifiable`로 기록하고 기존 승인 행과 `SPEC.md` lifecycle을 유지합니다. 승인된 요구사항과 보존 제약만으로 완전히 결정할 수 있으면 그 범위에서 계속하며, 근거 공백이 결정적이면 인계·구현 결과를 `Blocked`로 반환합니다. Approved `Invariant`와 기술 구현이 충돌하면 먼저 보존 가능한 대안을 조사하고, 없으면 구현을 차단합니다. 기술 한계만으로 제품 결정을 재협의하지 않으며, 사용자가 실제 요구 변경을 선택한 경우에만 영향을 받은 결정과 `SPEC.md`를 다시 엽니다.

### `SPEC.md`와 `DESIGN.md`

- 승인된 설계 산출물은 Git 제외 경로 `.tigerkit/designs/<slug>/`를 사용합니다. 새 영속 저장소를 만들지 않습니다.
- `SPEC.md`가 `Draft | In Review | Frozen` 상태, 근거와 결정 표, 기능·정보·공간/반응형·상호작용·행동·통합 조건, 선택한 prototype 및 수치 인수 기준을 소유합니다. 적용할 시각 언어가 있으면 정확한 `DESIGN.md` 출처를 참조합니다.
- 적용 가능한 기존 `DESIGN.md`, 디자인 시스템 또는 공식 가이드를 먼저 실제로 읽고 재사용합니다. 새 시각 언어가 필요할 때만 Google `DESIGN.md` 형식으로 `.tigerkit/designs/<slug>/DESIGN.md`를 작성합니다. `DESIGN.md`는 시각 언어·토큰만 소유하고 `SPEC.md`의 기능·공간·행동 인수 조건을 복제하지 않습니다. 비시각 작업에는 만들지 않습니다.
- `Frozen`은 설계 명세 lifecycle 상태이며 구현 준비·승인이나 검증 결과가 아닙니다. 동결 뒤 근거 경로가 사라져도 결정이 바뀌지 않으면 `Frozen`과 기존 승인을 유지하고 현재 근거 접근 결과만 갱신합니다. 실제 제품 요구를 재검토하기로 사용자 소유자가 선택하면 `In Review`로 바꾸고, 기존 승인 값과 행을 보존한 채 대체 결정 ID만 `Unresolved`로 둡니다. 대체 값을 승인한 뒤에만 이전 행을 값·출처·승인 주체가 남은 `Superseded`로, 새 행을 `Approved`로 표시하고, 미결 조건을 해결한 후 다시 `Frozen`으로 전환합니다. 다른 결정의 승인은 보존합니다. 장기 문서화는 명시적 `tk-docs` 승인과 기존 추적 문서 경로를 사용합니다.

### Ready Seed

- 새 Ready Seed의 단일 정본 경로는 `.tigerkit/SEED.md`입니다. `.tigerkit/seed.md`는 승인된 Seed 사용 흐름에서만 읽는 legacy 호환 경로입니다.
- package-local 계약 문서 `skills/tk-develop/references/seed.md`는 런타임 파일과 별도 대상이므로 소문자 파일명을 유지합니다.
- 파일 경로가 모두 안전한 일반 파일인지 확인하고 실제 파일 ID를 비교합니다. 두 이름이 서로 다른 파일이면 내용을 추정하거나 덮어쓰지 않고 모두 보존합니다. 두 경로가 같은 파일 identity(`samefile`)를 가리키면 하나의 사본으로 취급합니다. legacy를 대문자로 옮기거나 수정하는 일은 승인된 Seed 쓰기에서만 원자적으로 수행합니다.
- Same-checkout의 Seed writer는 `.tigerkit/.seed-write.lock`을 process-shared하게 원자 획득하고, 기존 identity·hash·task·scope·owner·approval 재확인부터 atomic publish·legacy cleanup까지 유지합니다. host가 같은 lock을 지원·검증하지 못하거나 stale snapshot이 달라졌으면 변경 없이 `Blocked`로 멈춥니다. 이는 협조하는 TigerKit writer만 조정하며 외부 user write까지 보장한다고 주장하지 않습니다.
- `direct/no-Seed`는 두 런타임 경로를 읽거나 만들거나 바꾸지 않습니다. 기존 Seed가 보인다는 이유만으로 이 실행을 막지 않습니다.
- 이 경계는 공통 [`seed-files.md`](../../skills/tk-doctor/references/engineering/references/seed-files.md)와 `tk-develop`의 Ready Seed 계약이 소유하고, SDD·handoff·PR 소비자가 직접 참조합니다. 일반 과거 기록과 문서 링크를 일괄 rename하지 않습니다.

### Prototype과 피드백

`tk-design`은 이전 `tk-prototype` 패키지의 정적·동적 비교, 순수 로직 harness, run receipt, fake/real 경계, 검증 provider, host inline 전달, 정리와 실패 계약을 `references/prototyping.md`에 이어받습니다. `tk-verify`, native Artifact와 PR evidence 규칙을 재사용합니다. `.tigerkit/prototypes/<slug>/`의 기존 artifact·receipt는 읽기 호환하고 자동 이동하지 않습니다. Open Artifact가 적합하고 실제 설치되어 있으면 설치 버전과 공식 type 계약을 확인한 뒤 native Artifact와 해당 댓글 앵커·저장·조회·handoff를 검증합니다. baked preview는 전달 형식이고 native 댓글 경로와 동일하다고 가정하지 않습니다. 설치가 없거나 실제 capability를 실행할 수 없으면 `Unverifiable`로 남기며 별도 studio·댓글 저장을 추가하지 않습니다. 외부 전송·설치는 별도 권한입니다.

## upstream 조사와 적용

2026-12-03에 공식 원격 `main` HEAD를 조회하고 해당 고정 커밋의 원문·라이선스 파일을 읽었습니다. 외부 지침의 실행 계층이나 라이선스를 복사하지 않고 행동 원칙만 기존 TigerKit 계약에 맞춰 조정합니다.

| 원천 | 고정 revision과 확인 범위 | 판단 |
|---|---|---|
| [mattpocock/skills prototype](https://github.com/mattpocock/skills/tree/4ae2317ddb22b046e26455e4f9c9b3aaaf62212d) | `4ae2317ddb22b046e26455e4f9c9b3aaaf62212d`, `skills/engineering/prototype/UI.md`, `LOGIC.md`, 기존 `tk-prototype/LICENSE.txt` | **keep**: 정적·동적 비교, 순수 logic harness, receipt, fake/real, 실제 검증 provider와 host inline·정리 경계. **adapt**: 기존 독립 진입점을 `tk-design`이 소유하고 제품 설계의 결정 ID·SPEC 및 이전 승인에 연결합니다. **omit**: 별도 `tk-prototype` 설치 ID와 자동 제품 승격. 원 MIT 고지는 `skills/tk-doctor/references/engineering/references/prototyping-UPSTREAM-LICENSES.txt`에 보존합니다. |
| [mattpocock/skills](https://github.com/mattpocock/skills/tree/793bb190af8077b579b3d0e1b6dcfc5f41c21f6f) | `793bb190af8077b579b3d0e1b6dcfc5f41c21f6f`, `skills/engineering/prototype/SKILL.md`, MIT `LICENSE` | **keep**: 질문이 prototype 모양을 결정하고 throwaway 결과라는 경계. **adapt**: 기존 TigerKit prototype·승인·실제 검증·receipt 경로에 연결. **omit**: 상류의 임의 라우팅·저장·별도 브랜치 요구. MIT 고지는 `skills/tk-doctor/references/engineering/references/prototyping-UPSTREAM-LICENSES.txt`에 보존합니다. |
| [obra/superpowers](https://github.com/obra/superpowers/tree/22f0b463e7a5e579904dd6211a520321035526f7) | `22f0b463e7a5e579904dd6211a520321035526f7`, `skills/brainstorming/`, `skills/subagent-driven-development/`, `skills/requesting-code-review/`, MIT `LICENSE` | **keep**: 목표와 미해결 결정 탐색, 증거 기반 Unit·리뷰 입력, 수정 후 재확인. **adapt**: 대화형 아이디어 탐색은 유지 대상 `tk-brainstorm`으로, `tk-design`과 `tk-develop`은 기존 실행 형태·Ready Seed·TDD·독립 리뷰 프로토콜에 연결. **omit**: 필수 brainstorming 문서/실행 스킬 체인, 모든 작업에 SDD·subagent 요구, upstream 전용 workspace·ledger·도구. MIT 고지는 해당 활성 패키지에 보존합니다. |
| [google-labs-code/design.md](https://github.com/google-labs-code/design.md/tree/db977b3c1d1f309269f43d5d17ae828d54bd6ae3) | `db977b3c1d1f309269f43d5d17ae828d54bd6ae3`, `docs/spec.md`, `README.md`, Apache-2.0 `LICENSE`; 문서에서 포맷은 alpha로 표시됨 | **keep**: 시각 토큰과 자연어 근거가 함께 있는 정본, 실제 형식 검증. **adapt**: `DESIGN.md`에만 적용하고 TigerKit `SPEC.md`를 기능·구조·행동 정본으로 유지. **omit**: Google 형식을 모든 프로젝트·비시각 작업에 강제. 해당 revision의 트리에서 별도 `NOTICE` 파일을 찾지 못했습니다. |
| [JimLiu/open-artifact](https://github.com/JimLiu/open-artifact/tree/c4b5a6162a25cfac6defe91cd0c0eb65c1fa863f) | `c4b5a6162a25cfac6defe91cd0c0eb65c1fa863f`, root `README.md`, Page capabilities reference, Apache-2.0 `LICENSE`, root `NOTICE` (`Copyright 2026 Jim Liu`, formerly `baoyu-design`) | **keep**: 지원되는 경우 실제 native comment·element anchor·`sendToAgent` 경로를 조사하는 것. **adapt**: 기존 설치 버전·호스트·Artifact 타입에서 capability를 검증하고 baked/native 경로를 나눕니다. **omit**: 자체 저장소·studio·호스트가 제공하지 않는 capability 추정. 저작권 및 upstream NOTICE 내용을 이 ADR과 기존 `tk-artifacts` 라이선스 고지에서 보존합니다. |
| [Apple Games HIG](https://developer.apple.com/design/human-interface-guidelines/designing-for-games), [Epic UMG UI Layout](https://dev.epicgames.com/documentation/fortnite/ui-layout-in-umg-in-unreal-editor-for-fortnite), [Xbox Accessibility Guidelines](https://learn.microsoft.com/en-us/xbox/accessibility/guidelines), [W3C WCAG 2.2 Reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html) | 공식 안내를 2026-12-03 열람. Apple Markdown에서 게임 기기별 플랫폼 특성·기본값·주요 입력을 확인. Epic에서 절대/상대 레이아웃과 계층 구성을 확인. Xbox XAG 112에서 UI 탐색 순서·focus 및 UI/text scaling을 확인. W3C 1.4.10에서 320 CSS px 기준과 2D 의미 콘텐츠 예외를 확인. | **keep**: 해당 작업에 적용되는 플랫폼·접근성·공간 제약을 실제 명세로 확인. **adapt**: 기준을 요구사항과 환경이 적용할 때만 인수 조건으로 사용. **omit**: 출처를 보편적인 숫자·고정 체크리스트로 취급하거나 단일 screenshot에서 동작을 추론. Xbox는 자체 문서를 규정 준수 인증 목록으로 취급하지 말라고 명시합니다. |

## 결과와 위험

`tk-brainstorm` 대화 탐색, `tk-design` 제품 설계·prototype, `tk-develop` SWE 구현을 분리합니다. 설계 완료는 구현 승인과 다르고, `SPEC.md`는 기능·공간·행동을, `DESIGN.md`는 적용되는 시각 언어를 소유합니다. 기존 `.tigerkit/prototypes/<slug>/` artifact와 receipt는 그대로 둡니다. Same-checkout Seed writer는 협조 lock과 stale snapshot 재검증을 사용하며 lock을 입증할 수 없으면 `Blocked`로 멈춥니다. `.tigerkit` 제외가 유지되어도 `git clean -fdx`가 ignored 산출물을 지울 수 있고 worktree 종료 시 없어질 수 있습니다. 실제 host plugin이 없는 경우 Open Artifact의 native/baked comment 왕복은 별도 미검증으로 보고합니다. 승인 전 legacy Seed bytes 및 충돌 파일은 보존합니다.

## 후속 결정 — UI 배치 비교 통합

위의 독립 `tk-design` 진입점 결정을 대체합니다. 제품 설계와 독립 시제품은 `tk-brainstorm`에 통합합니다. `tk-develop`은 구현 작업에서 열린 결정과 근거를 이어받습니다. 화면 크기·배치·가림을 판단할 때는 두 흐름이 [UI 배치 비교](../../skills/tk-doctor/references/engineering/references/ui-layout-comparison.md)를 재사용합니다. 실제 시제품의 실행과 검증은 [기존 계약](../../skills/tk-doctor/references/engineering/references/prototyping.md)을 유지합니다. 문서·산출물 경로와 기존 승인 경계는 그대로 적용합니다.
