# TigerKit 저장소 지침

## 제품과 소유권

TigerKit은 조합 가능한 Agent Skills 저장소입니다. 범용 workflow runner, plugin, scheduler, shared-state framework를 만들지 않습니다. 지원되는 호스트의 예약과 `/goal`은 해당 호스트가 담당합니다. 폐기된 `tk-goal`과 동등한 상주 오케스트레이터는 [ADR 0007](docs/adr/0007-retire-tk-goal-use-ralphex-plan.md)에 따라 재도입하지 않습니다. 별도 런타임, 세션 교체 컨트롤러, TUI, 전역 스케줄러와 승인 확대를 TigerKit에 추가하지 않습니다.

- `skills/tk-*/SKILL.md`가 현재 동작·권한·완료 조건의 정본입니다. `references/`는 조건부 지식, `scripts/`는 실제 실행 도우미, `assets/`는 표현 자원입니다.
- 공통 기준과 자원은 실제 책임 스킬 아래 한 번 둡니다. 업무 스킬은 필요한 조건에서만 정확한 문서를 직접 읽고 설치 의존성을 dependencies.json에 명시합니다. [ADR 0004](docs/adr/0004-shared-reference-skills.md)의 공통 계약과 [ADR 0015](docs/adr/0015-consolidate-skill-entrypoints.md)의 배포 결정을 따릅니다.
- TigerKit의 독립 HTML과 템플릿을 작성하거나 수정할 때는 [DESIGN.md](DESIGN.md)와 그 문서가 가리키는 공용 HTML 출력 기준을 적용합니다.
- 참조 읽기는 업무 실행·파일 변경·설치·비밀 접근·원격 발행 권한을 부여하지 않습니다. 소유 스킬이나 자원이 없거나 식별이 다르면 해당 단계만 중단하고 사용자에게 필요한 소유 스킬과 현재 설치 범위를 안내합니다. 기억, 다른 설치본, 저장소 전역 경로, 하드코딩한 홈이나 배포 심볼릭 링크로 우회하지 않습니다.
- 최초 설치는 [README](README.md#설치)의 Skills CLI를 사용합니다. [tk-update](skills/tk-update/SKILL.md)는 스킬과 등록된 공통 사용자 지침을 갱신합니다. 구 설치 전환은 [설치 이전 안내](MIGRATION.md#sync-handoff)를 따릅니다. 외부 도구·모델은 실제 소비 스킬에서 필요할 때 준비하고 외부 설치·복구는 해당 범위의 승인을 확인합니다. `tk-groom`은 읽기 전용 환경 감사와 승인된 정리, `tk-skill-vet`은 외부 스킬 정적 검토, `tk-route`는 위임 규칙 설정을 각각 담당합니다.
- `tk-adhd`는 명시 호출 또는 상황 복구·다음 행동 판단 요청에서 현재 맥락과 판단을 읽기 전용으로 정리합니다. 기존 업무가 승인되어 있어도 이 호출 안에서는 실행·재개·Task/Worker 변경을 하지 않습니다. 필요한 결정은 공통 질문 정본을 따르고 사용자 선택 이후 원래 담당 흐름에서 실행합니다. 일반 결과 전달에는 글쓰기 공통 참조를 적용합니다.
- 공통 도우미를 실행해도 결과·임시 경로·승인·정리 책임은 호출한 업무에 있습니다. 공통 패키지 안에 실행 결과를 쓰지 않습니다.
- 독립 역량의 승격 기준은 [ADR 0021](docs/adr/0021-model-invocable-cross-skill-capabilities.md)을 따릅니다. TigerKit 외부에서도 모델이 발견·사용할 가치가 있는 역량은 독립 스킬로 노출하고 업무별 세부 지식은 조건부 참조로 유지합니다. 필수 직접 읽기와 검사 의무는 자동 선택에 맡기지 않습니다.
- 업무 스킬을 합치거나 삭제하려면 독립 호출·특별한 절차·완료 조건·소유 권한이 실제로 필요한지 확인합니다. 참조 전용 스킬은 좁은 읽기 조건과 독립적인 기준을 소유해야 합니다. 범용 `tk-common`이나 중앙 router를 만들지 않습니다.

## 파일명 규칙

- [ADR 0008](docs/adr/0008-unify-source-filenames.md)에 따라 `.py` 파일은 소문자 `snake_case`, `.js`·`.mjs`·`.css`·`.html`·`.json` 파일은 소문자 `kebab-case`로 통일합니다. 대상 확장자 앞에 추가 점이나 밑줄을 넣지 않습니다. 외부 도구가 고정한 이름은 근거를 확인한 예외로만 취급합니다.
- 이름을 바꿀 때는 저장소 전체 추적 파일명, 스킬 본문과 문서 링크·앵커, Python·JS import, CLI 예시, 설치·패키징 호출부와 소유권을 확인합니다. 다른 스킬이 소유한 동명 파일은 바꾸지 않습니다. 변경 후 [릴리즈 체크리스트](RELEASE_CHECKLIST.md)의 파일명 검사를 통과하지 못하면 `main` 반영을 중단합니다. 단순 파일명 규칙을 위해 독립 스킬을 추가하지 않습니다.

## 조사와 지침 경제성

- 엔진, 빌더 등 스크립트를 사용하는 모든 스킬은 코드를 먼저 개선합니다. 반복되는 계산과 변환, 규칙으로 판별할 수 있는 오류 검사를 자동화해 결과물의 품질을 높이고 작업마다 드는 토큰을 줄입니다. 코드로 해결할 수 없는 부분만 스킬 지침으로 보완합니다.
- 스킬 본문과 참조의 행동 규칙은 금지 대상과 대신 할 행동을 함께 쓰거나 실행 조건을 긍정형으로 명시합니다. 권한 경계도 정확한 승인 후 실행처럼 표현합니다. 비밀 노출 금지처럼 대체 행동이 없는 순수 경계는 금지문으로 유지합니다. 변경한 본문은 `skills/tk-writing/scripts/prose_lint.py --profile skill --since <수정 전 커밋> <파일>`로 검사하고 고친 문단의 경고를 문맥에 따라 검토합니다. 기존 권한과 실패 조건을 보존합니다.

- skill·SDD·review 품질에 영향을 주는 변경은 먼저 최신 upstream을 고정 revision으로 조사합니다. SDD는 `obra/superpowers`를 primary upstream으로 삼습니다. 현재 구현·설계 근거·관련 검증을 함께 확인하고 읽지 못한 것은 `unverified`로 남깁니다.
- TigerKit의 구체적인 차이와 `keep | adapt | omit` 판단을 기록합니다. 행동 계약과 실패 조건만 증류하고 제공자·모델 선택, 실행 framework, workspace나 전역 상태를 복사하지 않습니다. 차이가 입증되지 않으면 더 단순한 기존 계약을 유지합니다.
- 항상 필요한 안전·권한 조건은 짧게 본문에 둡니다. 일부 분기만 필요한 기준은 그 분기의 정확한 pointer 뒤로 내립니다. description과 pointer는 본문을 요약하지 않고 읽을 조건을 명시합니다.
- 환경·설정·명령을 한 번의 저렴한 fresh lookup으로 알 수 있으면 문서에 목록을 복제하지 않습니다. 줄 수나 토큰 목표를 맞추려고 필요한 실패·승인 guard를 없애지 않습니다.
- 사용자용 문서와 사람이 검수하는 `SKILL.md` 및 패키지 참조의 자연어 제목·실행 지침은 한국어를 기본으로 작성합니다. exact ID/path/status/command, 기계 판독 문자열, 코드, 외부 인용과 라이선스 고지는 원문을 유지합니다. 지침 작성 언어와 결과물의 출력 언어는 별개이며, 기존 출력 언어 계약을 바꾸지 않습니다. 전환 원칙과 예외는 [ADR 0005](docs/adr/0005-korean-skill-instructions.md)를 따릅니다.
- 사용자 스킬 호출의 명령·선택 옵션은 `foo` 형태의 키워드로 통일합니다. 사용자 호출에는 `--foo` 표기나 호환 별칭을 두지 않고, 예외는 [ADR 0028](docs/adr/0028-cli-style-skill-arguments.md)의 도움말 `--help`·`-h`와 원격 쓰기 권한을 가르는 `tk-improve`의 `--push`뿐입니다. 실제 셸·Python·외부 CLI의 플래그와 보호된 리터럴은 기존 문법을 유지합니다. 사용자 호출의 argument-hint, 본문, 예시와 관련 참조는 같은 문법을 사용합니다. 자유 텍스트 속 일반 단어를 옵션으로 오인하지 않으며 기존 권한·승인 경계를 유지합니다.
- 공개 동작·명령·경로·설치 계약을 바꾸면 그 사실을 소유한 기존 문서만 같은 변경에서 갱신합니다. 의례적인 변경 문서·상태표·새 lifecycle을 만들지 않습니다.
- 대화 형식과 결과 전달에는 글쓰기 공통 참조를, 질문·승인에는 공통 질문 정본을 적용합니다. 사용자 결정이 필요하면 [설명과 질문 도구](skills/tk-writing/references/delivery.md#results)를 구분하고 전용 도구로 하나씩 묻습니다. 실제 업무의 더 구체적인 미리보기·출력 계약이 우선합니다.

## 실행·승인 경계

- `tk-brainstorm`은 아이디어·목표·방향·대안 탐색과 합의를 대화로 소유합니다. 제품 설계와 독립 UI·로직 시제품도 같은 흐름에서 다룹니다. 배치·크기·가림의 판단에는 `tk-develop`에서도 쓰는 [UI 배치 비교](skills/tk-brainstorm/references/ui-layout-comparison.md)를 사용합니다. 설계 및 시제품 승인과 제품 구현 권한은 구분합니다.
- `tk-develop`은 오류 원인만 묻는 읽기 전용 진단과 대화형 구현 준비, 승인된 격리 로컬 구현·검증·commit을 담당합니다. 독립 `tk-debug`는 흡수하고 진단 절차는 `tk-develop/references/debug.md`에서 조건부로 읽습니다. 장기 목표의 방향 논의는 `tk-brainstorm`에서 [공통 전략 기준](skills/tk-brainstorm/references/project-planning/strategy-planning.md)을 필요할 때 읽습니다. 구현에 필요한 미결 결정은 기존 근거와 승인 범위를 유지해 같은 작업에서 구체화합니다. `direct/no-Seed | Ready Seed direct | SDD | handoff`는 실제 작업 구조에 맞게 선택합니다. `direct/no-Seed`에서는 SDD 상세 문서를 읽지 않습니다.
- Ready Seed는 실제 지속 맥락이 필요할 때만 상태 루트의 `SEED.md`에 만듭니다. 이전 checkout의 Seed는 읽기 전용 호환용이며, identity·충돌·승인 전 보존은 [공통 Seed 경로 계약](skills/tk-develop/references/seed-files.md)을 따릅니다. 같은 checkout의 모든 Seed writer는 공통 worktree write lock과 Seed lock을 최종 재확인부터 쓰기 결과 확인까지 유지합니다. lock 지원이나 writer 협조를 입증할 수 없으면 쓰기를 `Blocked`로 멈춥니다. `direct/no-Seed`와 진단 전용 분기는 홈과 레거시 위치의 Seed 경로와 Seed lock에 접근하지 않습니다. 최종 승인 전 기존 Ready Seed를 보존합니다. 대화 없이 목표·근거·범위·확정 결정·AC/검증·함정·실행 방향을 복원할 수 있어야 하며, transcript·progress ledger·secret store로 쓰지 않습니다.
- SDD 행동 정본은 엔지니어링 공통 참조에 둡니다. 실제 자식 기능은 현재 호스트에서 확인합니다. 업무 실행 중 provider/model/effort routing, durable worker cursor, 세션 상태 파일을 제품에 추가하지 않습니다.
- 승인은 같은 작업의 필요한 후속 단계까지 보존하되 새 범위·보안·권한·발행을 추론하지 않습니다. 근거가 승인된 계약을 깨면 임의로 재해석하지 않고 준비·재승인으로 돌아갑니다.
- 로컬 구현 승인은 push·PR·merge·publish·release 승인이 아닙니다. 원격 변경은 정확한 대상·행동의 사용자 승인과 해당 담당 절차를 거칩니다. 강제 push나 보호 규칙 우회를 가정하지 않습니다. 새 tag나 별도 release는 발행하지 않습니다.
- PR 상태의 정본은 필요한 시점에 다시 읽은 GitHub state입니다. Markdown snapshot으로 PR/head/thread/check/identity를 대신하지 않습니다.
- 사용자-facing 상태는 간결하게 전달하고 이미 확인한 내용을 반복 질문하지 않습니다. 승인된 가역적 엔지니어링 판단은 이유와 영향을 설명하고 자율 처리하되 권한을 확대하지 않습니다.

## 산출물과 비밀

- 기존 목표 장부와 폐기된 실행 기록은 [과거 목표와 실행 기록](skills/tk-ask-repo/references/output-paths.md#goal-state)에 따라 원래 위치에 보존합니다. 기존 파일은 새 실행 권한을 부여하지 않습니다.
- 저장소 귀속 임시 실행 파일과 검증 근거는 [공통 worktree 상태 경로](skills/tk-ask-repo/references/repository/references/worktree-state.md)의 `tmp/<skill>/<run-id>/`와 `evidence/<skill>/<run-id>/`에 둡니다. 설명과 조사는 소유 스킬 정책과 사용자 지정 목적지를 따릅니다.
- 쓰기 전에 설치된 tk-ask-repo의 resolver로 절대 경로와 소유권을 확인하고 공통 worktree write lock을 적용합니다. 이전 저장소 내부 자료와 ignore 규칙의 보존·정리는 공통 상태 경로의 이전 절차를 따릅니다.
- 비밀은 chat·Seed·logs·receipt·Git에 넣지 않습니다. 환경변수나 인증 설정을 조회하기 전에는 [비밀 보호 조회 기준](skills/tk-wizard/references/protected-input.md#secret-safe-inspection)을 적용합니다. 보호 입력은 상태 루트의 `secret-input/` 아래 디렉터리 `0700`, 파일 `0600`으로 둡니다. 값 수집·감시·소비·정리는 tk-wizard의 [보호 입력](skills/tk-wizard/references/protected-input.md)과 [앱 인증](skills/tk-wizard/references/authentication.md)을 따릅니다.
- 승인된 비운영 앱 인증 입력은 같은 작업·worktree·앱·환경·계정에 묶어 보존할 수 있습니다. 보존은 로그인·주입·갱신 권한이 아닙니다. 만료/거부된 access 값을 사용하지 않고 지원된 복구 경로를 확인합니다. 일회성 비밀의 소비 후 삭제와 잔여 확인은 유지합니다.
- 사용자 입력 파일은 필요한 키와 빈 문자열을 담은 UTF-8 일반 `input.json` 객체로 준비합니다. 값을 명령줄에 넣거나 편집기·GUI를 자동으로 열지 않습니다. 사용자 대기 전 실행 소유 자원을 정리하고 해당 소유 스킬의 최종 경로 안내/재개 계약을 따릅니다.
- 외부 도구 자체 캐시와 격리 단위 검증 데이터는 해당 도구의 임시 공간을 사용할 수 있습니다. 실행 소유권이 확인된 자원만 정리하며 다른 worktree·사용자 파일·인증 입력을 임의 삭제하지 않습니다.

## 설정과 검증

- 저장소 정책은 `tigerkit.config.json`과 현재 worktree 상태 루트의 `repository.json`, Orca 설정은 `orca.yaml`, PR triage 사용자 범위는 `$XDG_CONFIG_HOME/tigerkit/pr-triage.json`이 소유합니다. 설정 작성 승인은 원격 변경이나 실행 승인이 아닙니다.
- 기계가 소비하는 필드는 엄격한 타입을 유지합니다. 검증 제공자의 제한된 재검증 문제 해결 메모 외에 pitfall corpus, 범용 memory backend, 원시 로그, 세션이나 저장소 수준 모델 routing 설정을 추가하지 않습니다. tk-route의 설정 분기는 사용자 수준의 호스트 설정만 승인받아 준비할 수 있으며, 일반 업무 실행의 자동 라우터나 전역 장부를 추가하지 않습니다. 관찰만으로 규칙이나 메모리를 자동 승격하지 않습니다.
- 이 저장소는 상시 테스트 suite, eval catalog, 문구 잠금 검사나 릴리즈 비교 framework를 유지하지 않습니다. 필요한 검증은 변경한 실제 기능·설치 경계에 맞추어 실행하고 근거를 해당 worktree의 `evidence/`에 둡니다. 삭제된 검증 코드는 Git 이력에 남습니다.
- 이 결정은 업무 스킬이 다른 프로젝트에서 적용하는 TDD·리뷰·검증 의무를 완화하지 않습니다. 계속 배포할 실행 코드의 실제 실패 조건을 확인하고, 실행하지 못한 것은 `Unverifiable`로 보고합니다.
- 일반 PR에서 Python 구문 오류를 발견하기 위해 `python3 -m compileall -q skills scripts/tk_sync scripts/skill_dependencies.py`만 CI에서 실행할 수 있습니다. 일반 작업과 릴리스의 나머지 검증은 로컬에서 수행합니다. 2026-11-08 승인한 Dependabot 보안 PR에 한해 전용 검증과 patch 자동 병합을 허용합니다. 일반 PR·수동 발행의 로컬 검증 의무는 유지합니다.
- 변경할 때마다 [릴리즈 체크리스트](RELEASE_CHECKLIST.md)를 읽고, 새로 확인해야 할 항목이나 바뀐 검증 절차가 있는지 검토합니다. 검수 기준이 달라지면 같은 변경에서 체크리스트를 갱신합니다. `main`에 반영하기 전에는 최종 변경본에 해당하는 항목을 반드시 하나씩 검수하고 결과와 미검증 항목을 기록합니다.
- README는 소개, 설치·갱신 방법, 사용자 진입점과 대표 사용 예시, 짧은 기능 카탈로그를 소유합니다. 내부 실행 절차·검증·권한 계약은 해당 SKILL.md 또는 소유 참조에 두고, 저장소 공통 유지보수 규칙만 AGENTS.md에 둡니다. README에 이미 정본이 있는 규칙을 복제하지 않습니다.

## 위임 역할과 독립 평가

Subagent-driven 실행의 정본은 [위임과 독립 평가](skills/tk-delegation/references/delegation.md)입니다. 메인 컨트롤러는 사용자 의도·작업 분배·판정을 맡고 구현·수정과 상세 검수는 분리합니다. 역할별 능력 티어와 effort는 독립적인 요청 축이며 공급자 모델 ID를 소유하는 라우터나 전역 상태를 추가하는 정책이 아닙니다. 호스트가 실제 지원하는 설정만 사용하고 필수 독립 리뷰를 자체 재독으로 대체하지 않습니다.
