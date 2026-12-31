<a id="doctor-migration"></a>
<a id="worktree-state-migration"></a>
## 레거시 Worktree 상태 이전과 복구

레거시 worktree 자료의 이전·정리·복원은 [레거시 상태 이전과 정리](skills/tk-ask-repo/references/repository/references/legacy-state.md)의 읽기 전용 미리보기와 승인된 적용 명령을 사용합니다. 이전 전에 관련 스킬을 같은 판본으로 갱신하고 기존 writer를 종료합니다. Git 추적 파일, 독립 Artifact Library와 Lab은 기존 범위에 둡니다. 전역 회고는 [tk-retro](skills/tk-retro/SKILL.md#레거시-전역-회고-정리)에서 정리합니다.

## #584 설치 전환과 보관

기존 설치가 사용하던 호스트와 범위를 먼저 확인합니다. 과거 선택 설치를 시작할 때는 당시의 신뢰 checkout에서 `skills@1.7.4 add <과거 checkout> --skill tk-setup-skills --agent <호스트> --copy`를 사용했습니다. 현재 진입점은 [동기화와 감사 전환](#sync-handoff)을 따릅니다. Codex의 탐색 위치는 .agents/skills, Claude Code는 .claude/skills, Hermes Agent는 .hermes/skills입니다. 프로젝트 범위는 대상 프로젝트 아래, 전역 범위는 실제 사용자 홈 아래입니다. 다른 경로를 사용하는 환경은 현재 호스트의 지원 경로를 확인합니다.

승인된 신뢰 checkout에서 [업그레이드 계획](scripts/tk_sync/usage.md#upgrade-and-retirement)을 만듭니다. #584의 역사적 기준은 `fc30d53ac8ace44d7703efa4e759a7ca822c1e91`와 `f3bc54e3334d3efeafda025831bf3a056f8544ea`입니다. 이후 기준을 포함한 현재 지원 범위는 [폐기 목록](scripts/tk_sync/retired-skills.json)에서 패키지별로 확인합니다. 전체 선택은 새 카탈로그 전체를 사용하며 이전 선택은 아래 새 담당 역할에 맞춰 복원합니다.

새 선택과 전이 의존성을 설치하고 확인한 뒤 별도 승인으로만 구 사본을 보관합니다. `check --root`가 없는 결과는 ID와 dependency metadata만 확인하므로 전체 package content의 source 일치를 뜻하지 않습니다. replacement가 있는 `retire`의 preview·apply는 실행 중인 tracked helper가 포함된 동일 Git checkout root를 `--root`로 지정해야 합니다. Git provenance를 증명할 수 없거나 다른 checkout·Git 없는 추출본이면 중단하며, Git `HEAD`·running entrypoint·helper/catalog/retirement policy hash·checkout identity가 승인에 묶인 결과만 적용합니다. `retire` 미리보기의 보존 결과와 다른 범위·호스트의 소비자를 확인합니다. 사용자나 vendor의 수정본, 출처·소유가 불명확하거나 사용 중인 사본은 원래 위치에 둡니다. 역할에 맞는 새 선택의 `--replacement`와 탐색 범위 밖의 `--backup`을 지정해 검증된 `--preview`를 실행합니다. 같은 지문·범위를 승인받은 경우에만 `--approval`로 적용합니다. 직접 대체가 없는 tk-ralplan 단독 보관은 기존 자료 보존을 확인하고 대체 선택 없이 검증된 미리보기를 승인받습니다. 같은 파일시스템을 사용하며 보고된 경로에서 빈 원래 위치로 승인받아 복구할 수 있습니다. 사용자 문서·이전 작업 기록은 설치 보관 대상과 구분합니다.

## 이전 통합 이력

`tk-setup-skills`와 `tk-grooming`을 `tk-doctor`에 통합했던 당시의 구문은 [이전 가이드](https://github.com/MTGVim/tiger-kit/blob/c8ef3bd6501827d5a12ea483f1059e7d7522aa6d/MIGRATION.md#에이전트-환경-스킬을-tk-doctor로-통합)에 남아 있습니다. 현재 설치에는 [동기화와 감사 전환](#sync-handoff)을 적용합니다.

<a id="docs-migration"></a>
## 프로젝트 문서 관리를 tk-docs로 확장

기존 `tk-domain` 선택은 [tk-docs](skills/tk-docs/SKILL.md)로 바꿉니다. `tk-doctor`에서 이전과 같은 호스트·범위로 `tk-docs`와 필요한 의존성을 계획하고, 승인된 설치 후 설치본의 선택과 전체 의존성을 확인합니다. 기존 `CONTEXT.md`, `CONTEXT-MAP.md`와 ADR은 저장소의 현재 경로와 관례대로 계속 사용합니다. 구 설치본의 출처·내용·소비자를 확인하고, 현재 폐기 목록에서 지원되는 사본만 승인된 [기존 설치 이전 절차](#entrypoint-consolidation)에 따라 보관합니다. 비교나 지원 범위를 확인하지 못한 사본은 보존합니다.

## 아이디어 탐색 및 UI 패턴 이전

기존 `tk-grill` 선택은 [tk-brainstorm](skills/tk-brainstorm/SKILL.md)으로 바꿉니다. 기존 `tk-ui-pattern` 사용 중 아이디어와 UX 대안 논의도 tk-brainstorm, 제품 과업의 사용성 감사에는 [tk-audit](skills/tk-audit/SKILL.md), 승인된 구현 준비에는 현재 [tk-develop](skills/tk-develop/SKILL.md)을 선택합니다. 당시 독립 시제품을 맡았던 `tk-prototype`은 #587에서 `tk-design`으로 이름을 바꾸고 제작·receipt 계약을 옮겼습니다. 이 2026-11 migration history는 유지 대상 `tk-brainstorm`을 퇴역시키는 신규 #587 mapping이 아닙니다. [UI 패턴](skills/tk-brainstorm/references/ui-pattern.md)은 tk-brainstorm, 사용성 자료는 tk-audit와 함께 설치합니다. 교체할 선택과 의존성을 기존 호스트·범위에서 확인합니다. 현재 폐기 목록으로 식별할 수 없는 구 설치본은 보존합니다.

## 목표 장부 진입점 제거

`tk-ralplan`은 활성 설치 선택에서 빠졌습니다. 장기 목표의 방향·대안·성과 마일스톤은 [tk-brainstorm](skills/tk-brainstorm/SKILL.md)과 [공통 전략 기준](skills/tk-brainstorm/references/project-planning/strategy-planning.md)을 사용합니다. `/goal` 실행은 이를 지원하는 호스트 자체의 기능입니다.

기존 `.tigerkit/ralph/` 장부, 과거 `.tigerkit/goal/` 기록 및 사용자 계획 문서는 원래 위치에 보존합니다. 설치와 갱신 과정에서 장부를 새로 생성하거나 검사·이전·실행·삭제하는 절차는 없습니다. 현재 폐기 목록이 자동 보관을 지원하지 않는 구 설치본은 보존합니다.

## 기존 설치 이전

<a id="entrypoint-consolidation"></a>

이전 설치와 같은 호스트·범위에서 갱신합니다. `tk-artifacts`는 제작, `tk-explain`은 채팅 설명, `tk-verify`는 브라우저·데스크톱 검증, `tk-audit`는 읽기 전용 제품 사용성 검토를 담당합니다. 공통 참조는 각각의 소유 스킬과 함께 설치합니다.

1. 현재 범위와 기존 선택을 조회합니다. 폐기된 제작 스킬은 tk-artifacts, 브라우저·앱 검증은 tk-verify, 사용성 검토는 tk-audit로 선택을 옮깁니다. 참조 전용 스킬은 업무 스킬의 설치 의존성으로 가져옵니다. 전체를 설치했던 경우에는 새 카탈로그의 전체 ID를 선택합니다.
2. 승인된 릴리스의 깨끗한 로컬 checkout을 지정해 [업그레이드 계획](scripts/tk_sync/usage.md#upgrade-and-retirement)을 먼저 확인합니다. 기존 전체 사본의 경로와 바이트가 기준 revision과 일치할 때만 자동 비교에서 갱신 대상으로 제안합니다. 다른 버전, 수정 사본, 심볼릭 링크는 별도로 조사해 보존합니다.
3. 호스트·범위·출처·덮어쓰기 대상을 확인해 승인받은 뒤 계획대로 복사 설치합니다. 설치된 새 도우미의 `check`로 선택한 스킬과 전이 의존성을 확인합니다.
4. [폐기 목록](scripts/tk_sync/retired-skills.json)에서 현재 범위에 보이는 구버전만 선택해 `retire` 미리보기를 실행합니다. 타사·수정본과 기존 설치가 여전히 참조하는 패키지는 보존합니다. 다른 공유 컬렉션이나 사용자 패키지에서 직접 링크하는 구 경로도 확인합니다. 검증된 미리보기의 지문·대상·백업 경로를 승인받고 `--approval`로 확인한 뒤 동일 파일시스템의 스킬 탐색 범위 밖으로 옮깁니다.
5. 새 세션에서 보관한 구 진입점이 사라지고 필요한 기능이 새 스킬에 보이는지 확인합니다. 현재 활성 ID인 `tk-questioning`과 `tk-writing`은 갱신하고, 과거 `tk-route-mode`는 폐기 목록에 따라 보관 후보인지 확인합니다. `preserved`에 남은 사본은 계속 표시될 수 있습니다. 이전 설정·산출물은 기존 소유자가 확인한 경로에서 계속 사용합니다.

아래 이후 기록은 각 변경 당시의 안내입니다.

2026-11-30에 `tk-ui-pattern`을 추가했습니다. 현재는 공통 참조로 옮겼습니다. 신규 UI 또는 컴포넌트 교체 시 기능별 디자인 가이드와 동일 목적·계층·맥락의 선례를 우선 확인하고, 미결 패턴은 자동으로 탐색합니다. 필요한 경우 `tk-research`와 `tk-prototype`을 조합하며 제품 구현은 `tk-prep`이 계속 담당합니다. 기존 `tk-prep` 선택 설치도 `tk-doctor`로 새 의존성 전체를 함께 갱신하세요. 사용자 환경을 자동으로 변경하지 않습니다.

## `tk-tasks` 폐기 및 호스트 작업 관리로 복귀 (2026-11-25)

`tk-tasks` 스킬을 삭제했습니다. Orca Bot Items·Worker·Task 상태는 호스트 규칙이 직접 담당하므로 별도 스킬로 다시 등록하지 않습니다. 다른 호스트에서도 제공되는 기본 Todo/Task 도구를 사용합니다. 하위 실행 브리프에 필요한 TigerKit 스킬 호출 지시와 설치 여부 점검은 `tk-engineering/references/delegation.md`로 옮겼습니다. 기존 스킬의 `tk-tasks` 필수 의존성과 설치 카탈로그 항목은 제거했습니다. 이전 설치본은 파일이 남아 있을 수 있으므로 설치 상태를 확인한 뒤 별도로 정리해야 하며, 패키지 갱신만으로 자동 삭제됐다고 주장하지 않습니다. Worktree 정리 질문과 Orca 부모 관계 복구 절차는 이식하지 않고 호스트에 맡깁니다.

## `tk-handoff`를 파일 생성·재개 전용으로 복원 (2026-11-24)

`$tk-handoff` 또는 `/tk-handoff`의 **인자 없는 호출은 항상** 현재 worktree의
`.tigerkit/handoffs/YYYYMMDD-HHmmss-<topic>.md`에 새 스냅샷을 만듭니다.
`resume`은 해당 worktree에 저장된 파일과 레거시 `.tigerkit/handoff.md` 중
후보가 하나면 자동 선택하고, 복수면 `tk-questioning`으로 선택을 묻습니다.
`resume <path>`는 정확한 파일을 지정합니다.

과거 `tk-status`에서 옮겨왔던 **대화 전용 현황 조회는 제거**했습니다. `현황만`,
`output`, `strategy`는 더 이상 이 스킬의 사용자 옵션이 아닙니다.
일반적인 현황 질문은 일반 대화에서 답하고 인수인계 파일을 생성하지 않습니다.
신규 스냅샷은 이전 파일을 덮어쓰지 않으며, worktree 삭제 시 함께 사라지는
로컬 파일이므로 정리 전에 필요한 자료를 별도로 보존하세요. 기존 레거시
파일은 삭제·자동 변환하지 않고 읽기 전용 재개 후보로 남깁니다.
설치본을 갱신해야 변경된 동작이 적용되며 설치 자체를 자동 수행하지 않습니다.

## 판단 교정 스킬과 출력 규칙 통합 (2026-11-24)

`tk-sowhat`을 명시 호출 전용으로 추가했습니다. 직전 답변의 판단·책임·미완료를 검토하고 `tk-questioning`으로 후속 행동의 사용자 결정을 받습니다. **호출만으로 기존 Task·Worker를 재개하거나 코드·Git·상태를 변경하지 않습니다.** 승인 이후의 실행은 원래 담당 스킬과 기존 작업에서 수행합니다.

`tk-adhd`의 출력 구조화·선택적 후속 제안 기준은 `tk-writing/references/authoring-gate.md`로 흡수하고 독립 패키지는 제거했습니다. 기존 `tk-adhd` 설치본은 setup 업데이트만으로 자동 삭제되지 않으므로, 소유자와 다른 스킬의 참조를 확인한 뒤 별도로 정리하세요. 새로운 `tk-sowhat`은 `tk-questioning`, `tk-writing` 의존성을 함께 설치해야 합니다. 당시 `tk-setup-skills`의 사용자 공통 지침은 목표 달성 판단·책임과 실행 상태 구분을 보강했으며, 승인된 `user-guidance` 재설치 후 새 세션부터 적용됩니다.

## 호스트 Task 연동 스킬 추가 (2026-11-24)

`tk-tasks`를 추가했습니다. Orca Bot Chat의 Items와 필요 시 Orchestration을 먼저 활용하며, 일반 Claude Code·Codex·Hermes 세션에서는 실제로 제공되는 Todo/Task 도구만 사용합니다. 자체 Task 장부나 CLI는 설치하지 않습니다. 기존 `tk-prep` 등 업무 스킬은 설치된 `tk-tasks`의 공통 생명주기를 참조해 업무 시작과 상태·결과를 연결합니다. 선택 설치를 쓰고 있다면 `tk-doctor`로 변경된 의존성 폐쇄와 최신 패키지를 확인·갱신하세요. 설치 상태를 확인하지 않은 채 기존 사용자 환경에 적용되었다고 주장하지 않습니다.

## 진단 통합 및 로드맵 스킬 제거 (2026-11-24)

독립 `tk-debug`는 당시 `tk-prep`의 읽기 전용 진단 분기로 통합했습니다. 현재 같은 진단 계약은 [tk-develop 진단 참조](skills/tk-develop/references/debug.md)에 있습니다. 오류 원인 조사만 요청하면 코드·설정·Git을 수정하지 않고 보고하며, 수정 요청에는 담당 SWE 스킬의 승인·검증 절차를 적용합니다.

독립 `tk-roadmap`은 제거했습니다. 당시 `tk-ralplan`으로 옮긴 전략·우선순위·마일스톤 기준과 출처·고지는 현재 [공통 전략 참조](skills/tk-brainstorm/references/project-planning/strategy-planning.md)에서 제공합니다. 기존 `.tigerkit/roadmap.md` 또는 사용자 문서는 자동 삭제·이관하지 않습니다. [ADR 0011](docs/adr/0011-consolidate-debug-and-roadmap.md)을 참고합니다.

당시에는 대체 스킬과 의존성이 로드된 뒤 같은 범위의 구 설치를 정리했습니다. 아래는 당시의 전역 예시입니다. 현재 보관은 위 기존 설치 이전 절차를 따릅니다.

```bash
npx skills list --global
npx skills remove tk-debug tk-roadmap --global --agent claude-code codex hermes-agent
```

## 과거 `tk-goal` 제거와 `tk-ralplan` 장부 도입

`tk-mission`에서 `tk-goal`로 전환했던 과거 절차는 더 이상 유효하지 않습니다. `tk-goal`은 장기 메인 LLM 세션에 위임과 목표 반복의 제어권을 두던 방식의 한계 때문에 제거했습니다. 해당 이름의 호출·`status`·`resume`·`pause`·`stop`은 더 이상 제공하지 않습니다. 제거 배경과 재도입 전 심사 기준은 [ADR 0007](docs/adr/0007-retire-tk-goal-use-ralphex-plan.md)을 참조합니다.

당시 `tk-ralplan`은 호스트 `/goal`에 인계할 Markdown 장부와 정적 검사를 담당했습니다. 이 진입점은 현재 제거됐으며 기존 장부는 사용자 자료로 보존합니다. 이전 `tk-goal` 설치본은 사용자가 소유권과 실행 중인 작업의 종료를 확인한 후 별도로 정리하며 자동 대체하지 않습니다.

`.tigerkit/goal/<run-id>/`에 남은 과거 승인·전략·단계·근거 파일은 지우거나 자동 변환하지 않습니다. 실행 중이었다면 이전 쓰기·자식 프로세스의 종료 여부와 Git 상태를 확인해야 합니다. 새로운 범용 계획은 기존 기록을 근거로 별도로 준비할 수 있지만, 이전 권한·승인·진척이나 자동 재개를 승계하지 않습니다. 선택한 외부 실행기의 설치, 실행, 자동 커밋과 원격 발행에는 각각 별도의 범위와 승인을 적용합니다.

## 공통 참조 스킬과 의존성 설치 이력

아래는 공통 참조를 tk-doctor에 모았던 당시 절차입니다. 현재 설치는 [동기화와 감사 전환](#sync-handoff)을 따릅니다.

공통 문서의 패키지별 사본을 제거하고 참조 전용 스킬에 정본을 둡니다. 기존 업무 스킬의 이름과 권한은
유지하며, 각 `dependencies.json`이 필요한 설치 의존성을 선언합니다. 참조 호출은 다른 업무의 실행을
시작하거나 변경·비밀 접근·게시 권한을 부여하지 않습니다. 필요한 소유 스킬이 없으면 해당 단계만
중단하고 `tk-doctor`로 안내합니다. 기억한 내용이나 구 사본을 대체 정본으로 사용하지 않습니다.

처음에는 전체 묶음을 설치하거나 `tk-doctor`를 먼저 설치합니다. 선택 설치는 이 스킬로 필요한
업무 스킬과 공통 의존성을 함께 계획합니다. `npx skills` 자체의 자동 의존성 해결을 전제하지 않습니다.
지원하는 설치기는 `skills@1.7.4`이며 `add --copy`로 물리 사본을 설치합니다. 선택 설치를 시작할 때
필요하면 다음 bootstrap만 명시적으로 승인해 실행한 뒤, 아래 이름 변경의 현재 ID를 doctor에 전달합니다.

```bash
npx --yes skills@1.7.4 add MTGVim/tiger-kit --global --agent claude-code codex hermes-agent --skill tk-doctor --copy
```

선택한 ID와 전이 의존성 전체를 같은 컬렉션에 설치한 뒤 아래 확인·제거 절차를 진행합니다. 기존 symlink
설치의 전환은 내용·대상·범위를 확인한 별도 승인 대상이며 자동 삭제하거나 안전 검사를 완화하지 않습니다.
기존 프로젝트·전역 범위와 호스트 대상을 확인하고 승인한 명령만 실행하며, 기존 설치와 프로젝트 정책을
자동 삭제·이동·덮어쓰지 않습니다. 이 저장소의 로컬 변경만으로 사용자 설치본이 갱신되지는 않습니다.

모든 공통 기준을 한 번에 읽지 않습니다. 기존 분기에 도달했을 때 요청한 참조만 읽습니다.
공통 HTML 테마, 전달 셸과 빌드·패키징·캡처 도우미는 [tk-explain의 HTML 출력](skills/tk-explain/references/html/references/html-output.md)에
있습니다. 글쓰기 기준과 검사기는 [tk-writing](skills/tk-writing/SKILL.md), 앱·브라우저 공통
`verify_preferences.py`는 [tk-computer-use](skills/tk-computer-use/SKILL.md)에, `providers.json`은 앱과 브라우저로 나뉘어
[tk-computer-use](skills/tk-computer-use/SKILL.md)와 [tk-browser-use](skills/tk-browser-use/SKILL.md)에 있습니다. 기존 명령·자동화는 같은 설치 컬렉션에서 확인한 실제 소유 경로로 갱신합니다. 공유 도우미의 출력·
임시 파일·승인·정리 책임은 호출한 업무에 남고 설치 패키지 안에 결과를 쓰지 않습니다.

공통 빌더의 기본 reader 출력은 유지합니다. HTML을 직접 작성하거나 빌더를 사용한 뒤 같은
[전달 절차](skills/tk-explain/references/html/references/html-output.md)를 따릅니다.
프로젝트별 정책은 기존 `tigerkit.config.json`과 `.tigerkit/repository.json`을 재사용하며 새 범용 상태
저장소나 전역 실행기를 만들지 않습니다. 한 LICENSE 안의 byte-identical 완전 MIT notice만 중복을 줄이고
고유 완전 고지·저작권·attribution은 보존합니다. 독립 배포 패키지 사이의 필요한 LICENSE 반복은 유지합니다.

설계 근거는 [ADR 0004](docs/adr/0004-shared-reference-skills.md)에 있습니다. 기존 ADR 0003의 독립 설치·
문서 사본 계약은 이 전환 범위에서 대체되며, 전환 전 설치는 과거 동작입니다.

## AI 삽화 제작을 `tk-illustrate`로 분리

`tk-explain`은 설명·근거·HTML과 기존 F1~F9 형식 선택을 유지하고, AI 래스터 제작만
`tk-illustrate`에 위임합니다. 기존에 `tk-explain`을 선택 설치했다면 `tk-doctor`로
`tk-illustrate`를 포함한 최신 dependency closure를 같은 컬렉션에 준비하세요. 자동 설치나 새로운
선택적 의존성 스키마는 사용하지 않습니다. 일반 대화와 정밀 PNG·SVG는 제작 카탈로그를 읽지 않습니다.

`tk-illustrate`는 단일 그림·문서 삽화·인포그래픽의 독립 진입점이며, `tk-comic`은 독립적인
만화 제작자로 유지합니다. 두 스킬 모두 이미지 도구가 없으면 콘티와 완전한 프롬프트를 준비하고
미생성 상태를 밝힙니다. `tk-comic`의 SVG 콘티는 별도 수락 후에만 만듭니다. 기존 결과물은
이동하거나 덮어쓰지 않으며, 부분 제작·재생성에는 해당 패키지의 현재 선행 산출물 계약을 적용합니다.

## 영상 조립을 `tk-video`로 분리

- `tk-browser-verify`의 조립·내레이션 스크립트는 `tk-video`로 이동합니다. 영상을 사용하는 경우 이 스킬도 설치하세요.
- 브라우저·데스크톱 검증은 캡처와 판정을 계속 담당하며 `tk-video` 없이도 기본 스크린샷 검증을 수행합니다.
- 기존 증거 매니페스트는 `mode: evidence`로 호환됩니다. 설명용 스틸은 별도의 `explainer` 모드를 씁니다.

## PR 미디어 첨부 스킬 전환 (`tk-pr-media`)

`tk-pr-image`는 GIF와 MP4 첨부를 지원하는 `tk-pr-media`로 바뀌었습니다. 이전 호출명 별칭은 없습니다. 새 패키지를 설치한 뒤 이전 패키지를 제거하고 문서·자동화의 호출명을 갱신합니다. 기존 이미지·비교 쌍과 선택된 게시 대상은 유지됩니다.

```bash
# tk-doctor로 tk-pr-media와 의존성의 설치를 완료한 뒤 확인합니다.
npx skills remove tk-pr-image --global --agent claude-code codex hermes-agent
```

## PR 미디어 첨부를 `tk-pr-open`에 통합

`/tk-pr-media`로 하던 요청은 `/tk-pr-open PR #42 본문에 ./screen.png를 첨부해 줘`처럼 바꿉니다. 이미지, GIF, WebP와 영상을 모두 GitHub CLI의 `--attach`로 올리므로 `gh` 2.99.0 이상이 필요합니다. [첨부 절차](skills/tk-pr-open/references/attachments.md) · [바꾼 이유](docs/adr/0044-gh-attach-flag-and-pr-media-merge.md)

`/tk-update`를 실행하면 원본에서 삭제된 `tk-pr-media`를 수정한 내용까지 백업한 뒤 제거합니다. 직접 정리하려면 [기존 설치 이전](#entrypoint-consolidation)에 따라 `--skill tk-pr-media --replacement tk-pr-open`으로 보관을 미리 봅니다. 직접 정리할 때는 수정한 사본과 다른 패키지가 아직 사용하는 사본을 보존합니다.

TigerKit은 `gh-attach` 확장을 더 이상 쓰지 않습니다. 다른 곳에서 쓰지 않으면 `gh extension remove attach`로 제거할 수 있습니다. 스택 PR에 쓰는 `gh-stack`은 그대로 둡니다. 확장으로 올린 예전 이미지는 각 저장소의 `refs/uploads/issues/<번호>`에 있으므로 그 ref를 지우지 않습니다.

<a id="tiger-comics"></a>
## `tk-comics`와 `tk-char`를 tiger-comics로 분리

2026-12-23에 두 스킬을 제거하고 독립 저장소 [tiger-comics](https://github.com/MTGVim/tiger-comics)로 옮겼습니다. 계속 쓰려면 CLI와 스킬을 설치하세요. `rsvg-convert` 준비 방법은 저장소의 README에 있습니다.

```bash
uv tool install git+https://github.com/MTGVim/tiger-comics
npx skills add MTGVim/tiger-comics
```

| 이전 | 이후 |
| --- | --- |
| `/tk-comics`로 만화 요청 | `tiger-comics` 스킬에 요청하거나 `tiger-comics render page.py -o out` 실행 |
| `/tk-char`로 캐릭터 시트 요청 | `tiger-comics character tom -o tom.svg` |
| 캐릭터 작업실 | `tiger-comics studio -o studio.html` |
| 에셋 갤러리, 단편집 HTML | 옮기지 않았습니다. |
| PR 만화와 전용 댓글(`/tk-comics`, 이전 이름 `/tk-pr-comics`) | 폐기했습니다. `tk-pr-open`이 만드는 전후 비교 이미지를 사용하세요. |

`from comic import *`로 시작하는 기존 대본은 그대로 그릴 수 있습니다. PR 만화의 `story.json`은 [분리 직전 커밋](https://github.com/MTGVim/tiger-kit/tree/b8d5ab8255a993224c63938a22587a243ae2288c) 전체를 체크아웃해야 다시 빌드할 수 있습니다. 이미 만든 만화와 대본, PR 댓글은 그대로 남습니다.

Skills CLI로 설치한 TigerKit 전역 사본은 [tk-update](skills/tk-update/SKILL.md)가 원본에서 제거된 것을 확인하면 백업 후 정리합니다. 이전 방식으로 설치한 사본은 [기존 설치 이전](#entrypoint-consolidation)에 따라 `--skill tk-comics tk-char`로 미리 봅니다. `tk-pr-comics`가 남아 있으면 함께 지정하세요. 빼면 이 스킬이 쓰는 `tk-comics`도 보존됩니다. [결정과 이유](docs/adr/0043-split-tiger-comics.md)

## 설명 스킬 통합

`tk-explain-diff`와 `tk-teach`를 제거했습니다. PR·브랜치·커밋 범위 설명은
`tk-explain`의 `change` 모드, 실제 답변을 바탕으로 한 다음 수업은 `follow-up` 경로를 사용합니다.
현재 채팅 설명은 [tk-writing](skills/tk-writing/SKILL.md), 독립 설명 HTML 제작은
[tk-explain](skills/tk-explain/SKILL.md)을 사용합니다. 블라인드 갤러리·시제품·시각 질문은
별도 인터페이스를 유지합니다. 수동 QA 시트의 전환 방법은 [tk-qa-sheet 퇴역 기록](docs/deprecated/tk-qa-sheet.md)을 참고하세요. 기존 학습 자료와 학습 공간은 원래 위치에 보존합니다.


## 질문 초안 스킬 이름 변경 (`tk-inquiry`)

`tk-to-questionnaire`의 현재 이름은 `tk-inquiry`입니다. 이전 이름을 호출하는
문서·예약·자동화는 새 이름으로 바꿔야 하며, 이전 호출명을 위한 별칭은 제공하지
않습니다. 새 스킬은 다른 담당자에게 보낼 질문 초안만 작성하며 게시나 전송은
수행하지 않습니다. 조사에서 경위를 재구성한 경우에는 관찰 사실과 추정을 구분한
뒤 확인 요청을 작성합니다. `Slack`, `GitHub`, `Jira`, 이메일, 독립 Markdown 문서는
채널별 레퍼런스에 따라 서식을 적용합니다. 선택적인 `questionnaire.templates`에는
채널별 문자열 템플릿을 저장할 수 있습니다.

전역 설치에서 새 이름을 확인한 뒤 이전 패키지를 제거합니다.

```bash
# tk-doctor로 tk-inquiry와 의존성의 설치를 완료한 뒤 확인합니다.
npx skills list --global
npx skills remove tk-to-questionnaire --global --agent claude-code codex hermes-agent
```

프로젝트 공유 정책은 `tigerkit.config.json`, 개인 정책은 무시된 `.tigerkit/repository.json`에 둡니다. 스크립트가 소비하는 ID와 경로는 정형 타입을 유지하고, 모델이 판단하는 정책은 `key: string`으로 작성합니다. 설정 저장은 원격 변경 권한이 아닙니다.

격리 체크아웃은 기존 `tk-prep` 절차를 사용합니다. `Orca` 작업 공간은 `Orca`가 계속 관리하며, 여러 PR의 분류와 사용자 단위 `pr-triage.json` 설정은 `tk-pr-sweep`이 유지합니다. 기존 설정에 남은 이슈 분류·워크트리 예시는 자동 실행하거나 다른 설정으로 옮기지 않습니다.

## README 카탈로그 최신화

README는 짧은 프로젝트 소개, 설치 방법, 사용자 진입점과 대표 워크플로, 간결한 스킬 카탈로그 및 참고 링크를 소유합니다. 스킬의 상세 동작은 각 `SKILL.md`와 패키지 참조에 둡니다.

스킬 동작 본문만 바뀌면 README를 갱신하지 않습니다. 스킬 추가·삭제·이름 변경이나 공개 카탈로그 메타데이터(호출 방식·한 줄 역할)가 바뀌면 카탈로그와 링크를 갱신합니다. 별도 변경 manifest는 만들지 않습니다.

게시 전 실제 기능·설치·문서 확인은 [릴리즈 체크리스트](RELEASE_CHECKLIST.md)를 따릅니다. 저장소 전용 테스트·eval·문구 검사 framework는 제거했으며 과거 파일은 Git 이력에서 확인합니다.

---

# TigerKit 마이그레이션

이 문서는 이전 TigerKit 설치를 `Seed-first` 구조로 갱신할 때 필요한 현재 절차만 다룹니다.
과거 CHANGELOG, `closed` `issue`/PR은 `provenance`이며 `current` `execution` `contract`가 아닙니다.

현재 동작의 정본 순서:

1. `README.md`
2. 현재 `skills/tk-*/SKILL.md`
3. `AGENTS.md`와 [릴리즈 체크리스트](RELEASE_CHECKLIST.md)

## 세션 회고 통합 (`tk-retro`)

`tk-learn`과 `tk-skill-diagnose`를 `tk-retro` 하나로 통합했습니다. 세션 회고·스킬 장애 원인 조사·개선안 제안은 `tk-retro`가 맡고, 기존 `tk-learn`의 스킬 생성·수정/적용 권한은 폐기했습니다. 구현은 별도 승인된 변경 담당자가 수행합니다.

```bash
# tk-doctor로 tk-retro와 의존성의 설치를 완료한 뒤 확인합니다.
npx skills list --global
npx skills remove tk-learn tk-skill-diagnose --global --agent claude-code codex hermes-agent
```

옛 이름에 대한 실행 별칭은 없습니다. 진행 중인 `learn-ready` 핸드오프는 이전 권한의 증거가 아니며 현재 근거를 다시 확인해 회고 요청으로 변환합니다.

## 연구 스킬 통합

`tk-autoresearch`와 기존 일회성 `tk-research`를 하나의 `tk-research`로 통합했습니다. 이전 `tk-discover`의 연구 계보도 이어집니다. 일회성 비교부터 지속 연구·실험·재개까지 같은 이름으로 호출하고 연구 과정에서 필요한 단계만 승격합니다. 별칭은 제공하지 않습니다.

전역 설치 예시는 다음과 같습니다. 프로젝트 설치는 기존과 같은 범위에서 처리합니다. 새 스킬이 발견되는지 확인한 뒤 구버전을 제거하세요.

```bash
# tk-doctor로 tk-research와 의존성의 설치를 완료한 뒤 확인합니다.
npx skills list --global
npx skills remove tk-autoresearch tk-discover --global --agent claude-code codex hermes-agent
```

새 호출은 `$tk-research <goal>` 또는 `$tk-research resume`이며 외부 예약에도 `/tk-research resume`을 사용합니다. 기본 상태는 필요할 때만 `.tigerkit/research/<slug>/state.md`에 만들고 HTML은 같은 홈의 `report.html`에 제공합니다. 기본 `hybrid` 설정·자동 추적 사본·지식 체크포인트 커밋을 제거했습니다. 명시적인 공유 요청만 정제한 지식을 추적 경로로 저장하며 HTML은 실행 정본이 아닙니다.

기존 `.tigerkit/autoresearch/state.md`는 [이관 계약](skills/tk-research/references/persistence.md#legacy-migration)에 따라 저장소·연구 식별·홈 소유권을 검증한 뒤 실패 근거·실험·출처·전제·질문·현재 탐색 가능 항목·재개 조건·인계 후보와 안정적인 ID를 보존하여 새 로컬 정본으로 옮깁니다. 원자적 저장과 전체 핵심 필드 재확인 성공 전 원본을 삭제하지 않습니다. 성공 후 이전 정본을 역사 자료로 표시하여 중복 재개를 방지합니다. 기존 `local | hybrid | tracked` 설정은 검증하는 이관 입력이며 새 실행 권한이 아닙니다. 알 수 없는 키·모드·버전, 안전하지 않은 경로, 식별 불일치와 여러 소유 후보는 입력을 고치거나 추측하지 않고 중단합니다. 추적 문서·상태 사본은 역사 자료로 보존하며 자동 갱신·삭제하지 않습니다.

옛 `.tigerkit/discover.md`만 있는 경우에는 목표와 저장소를 확인해 새 연구로 준비하며 실행 상태나 권한을 추측하지 않습니다. 운영·보호 데이터와 원격 발행 권한은 기존과 마찬가지로 별도입니다.

<a id="sync-handoff"></a>
## 기존 tk-sync 설치에서 tk-update로 이전

1. [README 설치 명령](README.md#설치)으로 사용하는 호스트에 TigerKit을 설치하고 새 세션에서 `/tk-update`를 엽니다.
2. 터미널 명령은 `/tk-update alias`로 설정합니다. 적용 전에 기존 셸 설정을 백업합니다. 셸 설정에 Python `tk-sync`를 직접 호출하는 별칭이 있으면 `tk-update` 전환을 확인한 뒤 제거합니다.
3. 기존 전역 `tk-sync` 패키지가 Skills CLI로 관리되며 사용자 수정이 없는지 확인합니다. 해당 사본의 제거를 승인받았으면 `npx -y skills remove tk-sync -g -y`로 정리합니다. 사용자가 수정한 사본을 보관하려면 다른 사용처와 백업 경로를 먼저 확인합니다.
4. `~/.config/tiger-kit/`의 `backends.d/`와 `backend-approvals.json`은 이제 읽지 않습니다. 계속 쓸 스크립트는 [`sync.d/`](skills/tk-update/references/user-updates.md)로 옮긴 뒤 두 경로를 지웁니다. `sync-history.jsonl`과 `last-success.json`도 예전 `tk-sync`의 기록이므로 지울 수 있습니다. `/tk-update`가 끝날 때 남아 있는 항목과 제거 명령을 보여 줍니다.

## 글 재작성과 시각 설명 스킬 개편

| 이전 이름 | 현재 이름 | 달라진 동작 |
|---|---|---|
| `tk-plain-writing`, `tk-humanizer-kr` | `tk-rewrite` | 내용 재구성 후 표현을 정제하며 최종 본문 하나를 반환합니다. |
| `tk-eli5` | `tk-explain` | 필요한 배경지식과 실제 작동 방식을 설명하며 비유와 분량 제한을 기본값에서 제거합니다. |

기존 이름의 별칭은 제공하지 않습니다. 기존 설치의 업데이트만으로 새 이름이 추가되거나 구버전이 제거됐다고
가정하지 마세요. 현재 사용 중인 에이전트를 대상으로 새 이름을 설치하고 발견되는지 확인한 뒤,
남은 `tk-plain-writing`, `tk-humanizer-kr`, `tk-eli5` 설치를 제거합니다. 전역 설치 예시는 다음과 같습니다.

```bash
# README 방식으로 TigerKit의 설치를 완료한 뒤 확인합니다.
npx skills list --global
npx skills remove tk-plain-writing tk-humanizer-kr tk-eli5 --global --agent claude-code codex hermes-agent
```

프로젝트에 설치했다면 같은 설치 범위에서 처리합니다. 확인 후 재작성 호출은 `/tk-rewrite`,
시각 설명 자료 요청은 `/tk-explain`으로 변경합니다. 외부 `fluent-korean`은 변경하지 않습니다.
두 새 패키지의 업무는 별개이며, 현재 설치에는 각 `dependencies.json`에 선언된 공통 참조 스킬도 필요합니다.
공통 참조 도입 전의 패키지별 사본·독립 설치 설명은 현재 설치 계약이 아닙니다.

## 현황 안내의 과거 통합 이력

2026년 10월 7일에는 `tk-status`와 당시 `tk-adhd`의 대화 전용 현황 기능을
`tk-handoff`에 합친 적이 있습니다. 이 과거 동작은 위 2026-11-24 변경으로
폐기되었습니다. 현재 `tk-handoff`는 인계 파일 생성·재개만 담당하며,
출력 정리는 `tk-writing`이 맡습니다. 폐기된 `tk-status`·`tk-adhd`
패키지를 현황 조회용으로 다시 설치하지 않습니다.

## `Adaptive prep` 전환

다음 `public` `skill`은 `retired`됩니다.

```text
tk-drive
tk-to-spec
tk-to-tickets
tk-implement
tk-grill-me
```

새 `product-work` `entry` `point`는 `tk-prep`입니다.

```text
$tk-prep <request / issue / bug / review>
→ conversational interview
→ final local-mutation approval
→ direct/no-Seed | Ready Seed direct | SDD | handoff
→ local implementation/review/verification/commit
```

인터뷰 중 `Pending Seed`를 쓰지 않습니다. 지속 가능한 맥락이 필요할 때만 표시된 현재 작업의 Ready `Seed`를 쓰고,
SDD는 `tk-engineering`이 소유한 참조 절차를 필요한 분기에서 읽습니다. 제공자와 `model` 값 및 원격
발행 권한은 지속되는 산출물이나 로컬 실행에서 확장하지 않습니다.

## 이전 `.tigerkit` `artifact`

다음 `artifact`는 `active` `authority`가 아닙니다.

```text
.tigerkit/spec.md
.tigerkit/tickets.md
.tigerkit/implement.md
.tigerkit/session.md
.tigerkit/drive.md
.tigerkit/pr-respond.md
.tigerkit/pr-sweep.md
```

자동 `migration`하지 않습니다.
새 작업은 `current` `request` + `repository`/PR `fresh` `evidence`에서 새 `Seed`를 만듭니다.

이 파일이 기존 `checkout`에 남아 있다는 이유로 `continuation`/`approval` `authority`를 부여하지 않습니다.
TigerKit은 `consumer` `.gitignore`를 수정하지 않습니다.

## `Model` `routing` 제거

이전 `session`/`model` `routing` `contract`는 제거합니다.

```text
cheapest
standard
strongest
model selector
reasoning effort
session.md routing
```

`Seed`는 필요하면 “중간급 `coding` `model`”, “더 강한 `final` `review`”, “`N-way` `fan-out` 권장”처럼
사람 친화적인 실행 추천을 남깁니다.

`host`가 모델 선택이나 `fan-out`을 지원하지 않는다는 이유만으로 작업을 `Blocked` 처리하지 않습니다.

## PR `workflow`

`tk-pr-open`, `tk-pr-respond`, `tk-pr-rebase`, `tk-pr-sweep`의 `remote` `authority`는 유지합니다.

변경점:

- `Respond`/`Sweep`는 `stale` `lifecycle` Markdown보다 GitHub `fresh` `state`를 `truth`로 사용합니다.
- `code-changing` `Respond`는 작은 명확한 수정이면 승인된 현재 대화의 의미론적 리뷰 계획으로 `direct-TDD`를 실행하고, 격리된 자식 실행·복잡한 검증·다중 `Unit` `SDD`처럼 지속 가능한 컨텍스트가 필요할 때만 해당 `worktree`의 표시된 현재 PR Ready `seed.md`를 사용합니다.
- `Sweep` 전체를 `giant` `Seed`로 만들지 않습니다.
- `Sweep`은 SDD `Unit`을 직접 실행하지 않고 중첩 SDD PR 제어기를 기본 순차 실행으로 제한합니다.
- `parent` `Sweep`에서 이미 승인한 `material` `decision`을 `child`가 반복 질문하지 않습니다.
- `user-level` `pr-triage.json`은 `repository` 범위와 선택적인 댓글별
  `toolAuthoredCommentMarkers` 및 `informationalCommentMarkers` HTML 주석 접두어를 유지합니다. 작성자
  마커는 해당 댓글의 대응 방향과 답글을 사용자에게 확인할 때 적용합니다. 사람이 쓴 지적은 사용자와 대응 방향을 정하고, 도구가 쓴 지적은 근거를 확인해 승인된 계획 안에서 처리합니다. 정보성 마커는 해당 댓글만 답글 대상에서 제외합니다. 재검토 대상은 계속 계정 상태로 판정합니다.

## 대화형 UX

`tk-prep`, `tk-wizard`, `tk-ask-repo`, `tk-pr-respond`, `tk-pr-sweep`은
“대화는 자연스럽게, 상태는 엄격하게”를 공통 원칙으로 사용합니다.

내부 `stage`/`category`/`routing`/`receipt`를 사용자에게 결재 문서처럼 기본 출력하지 않습니다.

`tk-ask-repo`는 마지막에 타팀 공유용 3~10줄 요약을 제공합니다.

## 반복 발견

별도 `tk-evolve`, `user-level` `pitfalls.md`, `troubleshooting.md`는 만들지 않습니다.

- `current` `task` `contract`가 틀림 → `Seed` `revision`
- `repository` `reusable` `fact` → `repo-native` `owner` 개선 후보
- TigerKit `skill` 반복 `failure`·세션 비효율 → `tk-retro` 진단 및 예방안 제안
- 개인 `cross-repo` `memory` → 외부 `memory`

## 릴리즈 체크리스트

현재 [릴리즈 체크리스트](RELEASE_CHECKLIST.md)에 따라 실제 기능·설치·문서와 최종 변경을 확인합니다. 이전 eval/기준 비교 runner는 폐기했으며 저장소의 현재 실행 계약이 아닙니다.

## tk-questioning 재활성화 (2026-12-03)

일반 대화에서 사용자에게 질문해야 할 때도 자동 선택되는 hybrid 스킬을 복원했습니다. 재활성화 당시 질문 정본과 검사기는 tk-doctor에 있었습니다. 현재는 [tk-questioning](skills/tk-questioning/SKILL.md)이 두 자원을 소유합니다. 선택 설치에서는 설치 계획에 표시된 의존성을 함께 준비하고 새 세션에서 확인합니다. 기존 user-guidance를 쓰는 경우 승인된 갱신으로 직접 참조하는 경로도 반영합니다. tk-questioning은 폐기 대상으로 선택하지 않습니다.

## `tk-brainstorm`, `tk-design`, `tk-develop` 및 Ready Seed 경로 (2026-12-03, #587)

`tk-brainstorm`은 아이디어·목표·방향·대안 탐색 진입점으로 유지합니다. 당시에는 제품 설계와 prototype 제작·비교 책임을 `tk-design`으로 옮겼으며 오류 진단·SWE 구현은 `tk-develop`이 담당합니다. 기존 `tk-prototype`과 `tk-prep`은 호환 alias로 새 설치에 넣지 않습니다. 이전 migration의 `tk-grill → tk-brainstorm` 기록은 그 당시 유효한 history로 유지하며, #587 퇴역 매핑에는 포함하지 않습니다. 구 설치는 사용자가 현재 선택·범위·대상을 확인한 뒤 격리 복사본에서 아래 순서로 진행합니다.

```sh
python3 scripts/skill_dependencies.py plan --upgrade --root /absolute/new-tiger-kit --source /absolute/new-tiger-kit --target /absolute/project --agent codex --scope project --skill tk-brainstorm tk-develop
python3 scripts/skill_dependencies.py plan --root /absolute/new-tiger-kit --source /absolute/new-tiger-kit --target /absolute/project --agent codex --scope project --skill tk-brainstorm tk-develop
python3 scripts/skill_dependencies.py check --root /absolute/new-tiger-kit --installed-root /absolute/project/.agents/skills --skill tk-brainstorm tk-develop
python3 scripts/skill_dependencies.py retire --root /absolute/new-tiger-kit --target /absolute/project --agent codex --scope project --skill tk-prototype tk-prep --replacement tk-brainstorm tk-develop --backup /absolute/approved-backup-parent/archived-skills --preview
```

`check --root`는 선택한 전체 closure의 설치 사본과 지정한 trusted source의 모든 package file bytes를 대조합니다. Replacement를 포함한 `retire --preview`와 apply도 실행 helper와 동일한 tracked Git checkout root를 요구합니다. Git `HEAD`·running entrypoint·helper/catalog/retirement policy hash·checkout identity, replacement closure와 전체 package 지문이 모두 확인된 경우에만 구 사본을 eligible로 표시하며, `.git` 없는 추출 복사본과 다른 checkout은 지원하지 않습니다. 미리보기에서 source path·closure·fingerprints·설치 경로·구 사본별 `matched_revisions`·외부 소비자·보존 및 이동 후보를 확인합니다. 일부 파일만 있는 패키지, 수정 사본, 타사 링크, 사용자 파일, symlink, 다른 source의 active dependency와 불명확한 소유권은 기존 복사본을 eligible로 만들지 않으며 보존합니다. `tk-brainstorm`은 새 catalog의 활성 스킬이므로 preview 선택·archive 대상에 넣지 않습니다. `tk-prototype` pristine 사본은 `tk-brainstorm`, `tk-prep` pristine 사본은 `tk-develop`으로 각각 대응합니다. 기존 `.tigerkit/prototypes/<slug>/`의 artifact와 receipt는 원래 경로·소유권·승인을 유지하며 `.tigerkit/designs/<slug>/`로 옮기지 않습니다. Source path·closure·fingerprint·scope 중 하나라도 바뀌면 preview approval을 다시 받습니다. 이동은 승인된 미리보기의 정확한 지문을 별도 사용자 승인으로 확인한 후에만 수행합니다. #587의 역사적 기준 `035c1654d780832676847e127e53c5accf8611ba`는 당시 카탈로그 전체의 지문과 `tk-prototype`·`tk-prep`의 보관 기준을 제공합니다. `7df2958aa297b7713db8cac9bdd2de65b942a880`은 이후 바뀐 활성 `tk-doctor`·`tk-route-mode`의 업그레이드 지문을 추가합니다. `67ee8d3ac7d13b0b859342e7f401c4425353fca9`와 `a2a389d5773d143d2ae2c78d8148abe09377be44`에는 각각 질문 지침 변경 및 위임 설정 통합으로 바뀐 활성 `tk-doctor`의 지문이 추가됩니다. 이 후속 revision에서도 #587의 두 퇴역 사본은 035와 바이트가 같아 `matched_revisions`에 035가 표시됩니다. `tk-brainstorm`의 035 지문은 동일 ID로 유지·업데이트할 기존 active package를 식별하며 퇴역 대상으로 만들지 않습니다. 이전 `tk-grill → tk-brainstorm` 안내는 그 당시 유효한 별도 migration 기록입니다.

새 Ready Seed의 정본은 `.tigerkit/SEED.md`입니다. 기존 `.tigerkit/seed.md`는 승인된 Seed 작업에서만 읽습니다. 모든 협조 가능한 같은-checkout Seed writer는 `.tigerkit/.seed-write.lock`의 같은 배타 잠금을 공유하고 최종 identity/hash/task/owner/approval 재확인부터 publish와 legacy cleanup까지 보유합니다. 잠금과 재확인을 보장할 수 없으면 덮어쓰지 않고 `Blocked`로 끝냅니다. 파일 ID와 소유권을 확인하고, 두 경로가 서로 다른 실제 파일이면 둘 다 보존해 차단합니다. 두 경로가 같은 파일 identity(`samefile`)로 확인되면 하나의 사본으로 취급합니다. 기존 Seed를 대문자 경로로 옮기는 일은 승인된 원자적 갱신에만 포함됩니다. 이 변경은 package-local `skills/tk-develop/references/seed.md` 문서명에는 적용하지 않습니다. `direct/no-Seed`와 진단 전용 흐름은 두 Seed 경로와 writer lock 모두에 접근하지 않습니다. 소비자별 상세 조건은 공통 [Seed 경로 계약](skills/tk-develop/references/seed-files.md)과 각 소유 스킬의 현재 문서를 따릅니다.

설계 산출물은 승인된 경우 `.tigerkit/designs/<slug>/SPEC.md`에 둡니다. 기존 프로젝트 디자인 시스템을 적용하고, 시각 언어를 새로 정의할 때만 `DESIGN.md`를 추가합니다. 두 파일은 Git 제외 작업 근거이며 자동 제품 구현·문서화 권한을 주지 않습니다. 장기 보존은 `tk-docs`의 명시적 승인과 기존 추적 문서 경로를 사용합니다.

## 질문 규약과 위임 설정 통합 (2026-12-04)

당시에는 `tk-questioning`과 `tk-route-mode`를 Doctor에 통합했습니다. 현재는 [tk-questioning](skills/tk-questioning/SKILL.md)이 질문 정본과 검사기를, [tk-route](skills/tk-route/SKILL.md)가 사용자 대응표와 worktree 위임 정책을 담당합니다. `/tk-update`로 등록된 사용자 지침을 갱신한 후 새 세션을 시작합니다. 기존 대응표와 호스트 설정은 보존합니다. 구 `tk-route-mode`를 보관하기 전에 같은 범위에 설치한 `tk-route`에서 기존 대응표를 읽을 수 있는지 확인합니다. 보관 미리보기는 `--skill tk-route-mode --replacement tk-route --preview`를 사용합니다. `tk-route`와 선언된 의존성의 전체 설치본이 검증되면 구 사본의 지문과 외부 소비자를 확인해 승인받습니다.

## UI 배치 비교 통합

설계 결정과 독립 UI·로직 시제품은 [tk-brainstorm](skills/tk-brainstorm/SKILL.md)을 선택합니다. 구현을 진행 중이면 [tk-develop](skills/tk-develop/SKILL.md)이 같은 작업에서 결정을 이어받습니다. 두 작업에서 쓰는 [UI 배치 비교](skills/tk-brainstorm/references/ui-layout-comparison.md)는 tk-brainstorm과 함께 설치됩니다.

새 설치에는 `tk-design`을 포함하지 않습니다. 기존 설치는 먼저 `tk-brainstorm`·`tk-develop`의 최신 closure와 설치본을 대조한 뒤, 기존 보관 절차에서 `--skill tk-design --replacement tk-brainstorm tk-develop --preview`로 보관 후보를 확인합니다. 정확한 사본 지문과 별도 승인으로 확인된 사본만 옮깁니다. 기존 설계·시제품 경로는 유지합니다.

## 공용 역량 진입점 복원 및 추가 (2026-12-06)

[ADR 0021](docs/adr/0021-model-invocable-cross-skill-capabilities.md)에 따라 `tk-image-gen`, `tk-tts`, `tk-writing`, `tk-questioning`, `tk-delegation`, `tk-skill-vet`을 당시 활성 선택으로 복원했습니다. 현재 이미지 스킬 이전은 [CLI 전환 안내](#sync-handoff)를 따릅니다. 당시 복원 ID는 폐기·대체 대상에서 제외했고 기존 지문은 역사적 업그레이드 비교에 보존합니다. 기존 선택 설치는 필요한 신규 ID와 의존성을 승인된 tk-doctor install로 준비하고 기존 범위에서 갱신합니다. 구 사본을 자동 삭제하지 않습니다. User Guidance도 승인된 갱신으로 반영합니다. 기존 참조 경로와 로컬 TTS 캐시는 유지합니다.

## 비교 실험 진입점 전환

독립 `tk-lab` 호출을 제거했습니다. 기존 비교는 아래 담당 스킬에서 이어갑니다.

제작 비교는 tk-research에 기존 Gallery 경로와 요청을 전달합니다. 예를 들어 “이 제작 비교에서 A 채택만 기록해 주세요”라고 요청합니다. 갤러리 없는 기술 비교는 tk-research에 기존 Markdown 경로와 요청을 전달합니다. 예를 들어 “이 기술 비교에서 B 보류만 기록해 주세요”라고 요청합니다. 두 스킬은 [비교 실험 기록](skills/tk-research/references/comparison-records.md)을 사용합니다. 기존 Lab 경로와 Gallery 주소를 사용합니다. 전역 설치본은 자동으로 삭제되지 않습니다. [ADR 0026](docs/adr/0026-retire-tk-lab.md)을 참고합니다.

## 설명·영상 제작과 Page 등록 분리

채팅 설명은 tk-writing을 사용합니다. 기존 tk-explain 설치는 같은 호스트 범위에서 갱신하며, 명시 호출의 출력은 HTML 설명으로 바뀝니다. `/tk-video`는 새 영상 제작 진입점입니다. 옛 조립용 동명 사본은 등록된 지문과 출처가 일치할 때만 새 패키지로 갱신하며 은퇴 도우미로 옮기지 않습니다. 현재 설치에는 [README 설치 절차](README.md#설치)를 사용합니다.

등록·조회는 계속 tk-artifacts를 사용합니다. 기존 묶음 ID·Page ID와 경로는 보존합니다. 도감은 tk-explain에서 제작합니다. `/tk-artifacts --playground`는 `/tk-explain playground`로 옮겼습니다.

## 오디오 스킬 통합

`tk-tts`, `tk-music`, `tk-sfx`의 새 합성 요청은 [tk-audio](skills/tk-audio/SKILL.md)로 옮깁니다. `tk-audio`가 사용하는 `tiger-audio`는 0.0.3 이상이 필요합니다. uv 설치본은 일반 `/tk-update`에서 갱신합니다. 구판 `tk-update`가 새 스킬을 처음 설치했다면 갱신된 버전에서 같은 명령을 한 번 더 실행합니다. 아직 CLI가 없으면 `/tk-audio`에서 사용 시 설치할 수 있습니다. 다음 `/tk-update`에서 새 스킬과 CLI 준비 상태가 확인되면 기존 스킬을 보관하고 백업 경로를 표시합니다.

`tiger-audio` 0.0.4부터 로컬 음악 생성에는 이전 `tk-music`과 같은 1~600초 정수 범위를 사용합니다. 영상 조립에서 사용할 길이는 `tiger-audio`가 출력한 WAV의 실측값을 확인합니다.

이전 Supertonic 유지보수 명령은 이전 경로에서 대체 진입점을 안내합니다. 설치 상태는 `tiger-audio doctor --json`으로 확인하고, 새 합성과 필요한 모델 준비는 `/tk-audio`에서 진행합니다. 기존 WAV와 모델 캐시는 보존합니다. 일치하는 모델 파일을 재사용하려면 [tiger-audio의 모델 경로 설정](https://github.com/MTGVim/tiger-audio#저장-위치와-제거)을 사용합니다.

## 새 영상의 기본 도구 변경

2026-12-23부터 `/tk-video`는 새 설명·소개·캐릭터 애니메이션을 [Cinetic Studio](skills/tk-video/references/motion/cinetic.md)로 만듭니다. `/tk-update`로 스킬과 공통 사용자 지침을 함께 갱신하면 적용됩니다. 도구는 영상 프로젝트를 만들 때 준비하므로 미리 설치할 것은 없으며, `uv`와 FFmpeg가 필요합니다.

당시에는 ExplainRoo를 남겼고, 2026-12-29에 [지원을 끝냈습니다](#explainroo-지원-종료).

## tk-improve 반복과 등록 주제 폐지

2026-12-30부터 `/tk-improve`는 한 번 부르면 한 차례만 하고 끝냅니다. 회차 사이 `sleep`, 반복 스펙, 등록 주제와 잠금, Orca 메모 표시를 없앴습니다. 되풀이하려면 `/goal`이나 호스트의 예약에서 `/tk-improve`를 부릅니다. 이유는 [ADR 0049](docs/adr/0049-tk-improve-single-pass-and-ledger.md)에 있습니다.

- 도는 반복은 갱신하기 전에 끝냅니다. 사용량 한도 확인도 없앴으므로 예전 스펙의 `goal_check.py` 명령은 파일이 없어 실패합니다. 한도는 `/tk-improve`를 부르는 예약이나 사용자가 살핍니다.
- 장부는 같은 위치에서 [새 형식](skills/tk-ledger/SKILL.md#옛-형식의-장부)으로 바꿔 씁니다. `~/.tigerkit/tk-improve/`의 파일은 자동으로 바꾸거나 지우지 않습니다.
- `~/.tigerkit/tk-improve/loops/`의 반복 스펙에 적힌 방향과 제약은 장부의 `지금`으로 옮깁니다. 옮긴 뒤에는 지워도 되며 `/tk-update`의 정리 후보에도 표시합니다.
- 등록 주제 폴더(이름이 64자리 16진수)의 `ledger.md`에는 거절 이력과 채택 커밋이 있으므로 지우지 않습니다. 남은 일과 아직 기준에 없는 채택 커밋은 장부의 `할 일`로, `topic.md`의 작업 저장소는 `지금`으로 옮기고 `ledger.md`의 경로를 `찾아볼 곳`에 적습니다.

## PulipTTS와 VoxCPM2 지원 종료

2026-12-29부터 `/tk-audio`의 로컬 음성 엔진은 Supertonic 3 하나이고, 한국어 해설의 기본 화자는 F2입니다. `tiger-audio` 0.0.7에서 `--engine pulip`, `--engine voxcpm2`와 두 엔진 전용 옵션을 없앴습니다. 이유는 [ADR 0047](docs/adr/0047-supertonic-only-local-speech.md)에 있습니다. `/tk-update`로 스킬과 CLI를 함께 갱신하면 적용됩니다.

- 사용자 설정에 저장한 `ttsEngine`의 `pulip`, `voxcpm2`와 `voice`의 `baram`, `seori`, `pulip`은 무시하고 기본값을 적용합니다. `/tk-update`가 남은 값과 제거 명령을 보여 주며 파일은 자동으로 바꾸지 않습니다.
- `~/.tigeraudio/`에 남은 두 엔진의 모델, 실행 환경과 wheel 캐시는 자동으로 지우지 않고 `/tk-update`의 정리 후보에 표시합니다. 이미 만든 WAV와 영상은 그대로 씁니다.

## ExplainRoo 지원 종료

2026-12-29부터 `/tk-video`는 ExplainRoo를 제공하지 않습니다. 되돌리기 절차와 `--backend`, `--explainroo` 옵션도 없앴습니다. 이유는 [ADR 0046](docs/adr/0046-end-explainroo-support.md)에 있습니다.

- 기존 ExplainRoo 프로젝트의 원본과 MP4는 그대로 두고, 완성된 MP4는 계속 씁니다. 내용을 고치려면 Cinetic Studio로 새로 만듭니다. `timing.js`가 있는 폴더를 프로젝트 도우미에 넘기면 파일을 바꾸지 않고 실패합니다.
- 사용자 설정의 `explainerRenderer`에 저장한 `explainroo`는 `cinetic`으로 처리하고 한 번 알립니다. `/tk-update`가 남은 값과 제거 명령을 보여 주며 파일은 자동으로 바꾸지 않습니다.
- 직접 설치한 `explainroo` 패키지는 지우지 않습니다. 일반 `/tk-update`는 더는 갱신하지 않고, `/tk-update full`은 다른 npm 전역 패키지처럼 갱신합니다.

## 저장할 수 있는 영상 설정 축소

`evidenceMedia`에는 `enabled`, `ttsEngine`, `voice`, `explainerRenderer`만 저장합니다. `format`, `narration`, `captions`, `emphasis`, `callouts`, `slideTheme`은 저장되어 있어도 무시하고, 영상마다 요청과 [제작 기준](skills/tk-video/references/media-preferences.md)에 따라 정합니다. 원하는 방식이 있으면 영상을 요청할 때 적습니다. 새 버전의 `/tk-update`가 끝날 때 사용자 설정 파일에 남은 값과 제거 명령을 보여 주며, 파일은 자동으로 바꾸지 않습니다. 저장소의 `tigerkit.config.json`과 worktree별 `repository.json`에 남은 값은 그 설정을 읽는 작업에서 알립니다.
