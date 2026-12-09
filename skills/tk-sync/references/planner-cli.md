<a id="dependency-planner-cli"></a>
# 의존성 planner CLI

Python 3.9+가 필요합니다. 출처나 설치된 `SKILL.md`를 읽으려면 추가로 PyYAML이 필요합니다(6.0.3으로 검증했습니다). 파서 지원 누락은 확정적인 중단 조건이며, 성공한 패키지 확인이 아닙니다. 빈 목적지에 포함된 카탈로그로 계획할 때는 표준 라이브러리만 필요합니다. 승인된 설치 전에는 설치 후 확인을 수행할 Python 환경에서 파서 이용 가능 여부를 검증합니다. 환경·패키지 준비에는 해당하는 별도 승인이 필요합니다. 이 도우미는 파서를 설치하거나 regex 기반 YAML 검증으로 대체하지 않습니다.
일반 `plan --source`와 metadata-only `check`는 설치된 패키지의 `scripts/skill_dependencies.py`로 실행합니다. 같은 릴리스의 `tk-skill-vet` 명세 도우미가 필요하며 실행 전에 파일 해시를 대조합니다. 전체 package `check --root`, `plan --upgrade`, replacement `retire`는 tracked helper가 있는 Git checkout에서 실행하고 같은 checkout root를 지정합니다. 저장소 유지보수자는 repo wrapper `scripts/skill_dependencies.py`를, source checkout 안에서는 패키지 경로 `skills/tk-sync/scripts/skill_dependencies.py`를 사용할 수 있습니다. 다른 checkout, `.git` 없는 임시 복사본, checkout 밖의 untracked helper는 provenance를 증명하지 못해 해당 분기에서 거부됩니다. 통과한 결과에는 Git `HEAD`, CLI entrypoint·helper, catalog, retirement policy 지문과 checkout identity를 담은 `source_provenance`가 포함됩니다. 모든 예시 값을 검증된 사용자 선택으로 바꿉니다.

도우미는 확인한 `HEAD` 커밋의 [퇴역 정책](retired-skills.json)을 `git --no-replace-objects cat-file blob <source_head>:skills/tk-sync/references/retired-skills.json`으로 읽고 작업 트리의 정책과 바이트 단위로 대조합니다. 바이트가 일치할 때만 같은 내용으로 퇴역 판단과 승인 지문을 계산합니다. 정책이 다르면 스테이징 여부와 관계없이 전체 검증, 업그레이드 계획, 퇴역 미리보기와 적용을 중단합니다.

<a id="read-only-commands"></a>
## 읽기 전용 명령

```sh
python3 scripts/skill_dependencies.py validate --root /absolute/trusted/checkout
python3 scripts/skill_dependencies.py validate --root /absolute/trusted/checkout --catalog skills/tk-sync/references/install-catalog.json
python3 scripts/skill_dependencies.py plan --skill tk-review tk-develop --source owner/repository --target /absolute/project --agent codex --scope project
python3 scripts/skill_dependencies.py plan --root /absolute/trusted/checkout --skill tk-review --source /absolute/trusted/checkout --target /absolute/project --agent claude-code --scope project
python3 scripts/skill_dependencies.py check --installed-root /absolute/project/.agents/skills --skill tk-review
python3 scripts/skill_dependencies.py check --root /absolute/trusted/checkout --installed-root /absolute/project/.agents/skills --skill tk-review
```

`plan`의 기본값은 구현 옆에 포함된 카탈로그입니다. `--root`를 사용하면 대신 현재 저장소 선언을 검증합니다. `--catalog <path>`는 다른 신뢰할 수 있는 메타데이터 카탈로그를 명시적으로 선택합니다. `--skill`은 glob이나 경로가 아니라 하나 이상의 정확한 ID를 받습니다. 출력은 결정론적 JSON입니다.
`validate`는 출처 선언이 유효하지 않으면 `errors`와 함께 종료 코드 1을 반환합니다. 선택적인 카탈로그 비교는 오래된 메타데이터를 거부합니다. `check`는 기본적으로 선택한 설치 의존성 폐쇄의 ID와 dependency metadata만 읽으며 결과에 `verification: metadata-only`를 표시합니다. 이 결과는 package content가 현재 후보와 일치함을 증명하지 않습니다. 전체 검증의 `--root`는 실행 중인 tracked helper와 같은 Git checkout root여야 합니다. 도우미는 Git `HEAD`, running entrypoint·helper hash, catalog와 retirement policy hash를 확인한 뒤 전체 dependency closure의 모든 일반 파일 경로·바이트 fingerprint를 설치 사본과 비교합니다. Source package 안의 ignored/untracked file도 지문에 포함하므로 installer copy에서 누락되면 오류로 종료하고 기존 사본을 보존합니다. 이 경우 같은 Git revision의 깨끗한 checkout에서 helper와 source를 다시 검증합니다. 다른 checkout, Git provenance가 없는 복사본 또는 바뀐 approval provenance는 실패합니다. 통과 시 `verification: full-source`, `source_root`, `source_provenance`, package별 `fingerprints`를 반환합니다. Package 안의 ignored/untracked file도 지문에 포함되며 source copy에 없는 파일이 있으면 오류로 기존 사본을 보존합니다. 이 경우 같은 Git revision의 깨끗한 checkout에서 helper와 source를 다시 검증합니다. `plan --upgrade`도 같은 provenance를 확인하고 반환합니다. CLI 사용 오류는 2를 반환합니다. 검증·계획 실패는 traceback 없이 1을 반환합니다. 어떤 명령도 설치, 출처 가져오기나 설정 복구로 대체하지 않습니다. 인수 없이 호출하면 변경 없이 사용법을 출력합니다.

저장소 API `validate_dependencies(root: Path) -> list[str]`는 생성된 카탈로그 없이 출처 선언을 검증합니다. 누락·잘못된 선언은 예외를 발생시키는 대신 실행 가능한 오류로 반환합니다. 각 패키지는 정확히 `{"version":1,"requires":["tk-..."]}`를 담은 `dependencies.json`을 소유합니다. 디렉터리 basename과 `SKILL.md` frontmatter의 단일 일반·인용 `name:` 값은 정확히 일치해야 합니다. JSON 중복 키, 중복 edge, 알 수 없는 ID, 잘못된 schema, traversal과 symlink는 거부합니다. 순환과 공유 의존성은 유효합니다. 폐쇄에는 각 패키지가 정렬된 순서로 한 번씩 포함됩니다.

설치 점검은 `read_package(base: Path, name: str) -> list[str]`을 사용합니다. 이는 정확한 패키지 하나의 메타데이터, 선언과 symlink 경계를 검증하여 직접 요구 사항을 반환합니다. 설치된 전체 의존성 폐쇄를 검증하거나 설치를 승인하지 않습니다. 갤러리와 영상 피드백 플레이어는 PyYAML로 같은 컬렉션의 실제 앞쪽 frontmatter에서 소유자의 ID를 먼저 확인합니다. 갤러리는 그 뒤 `runpy.run_path`로 tk-skill-vet의 명세 검증 도우미를 로드하여 패키지 선언도 확인합니다. 영상은 소유자 ID와 실제 자원 경계를 확인한 뒤 글쓰기 도우미만 로드합니다. 두 CLI를 소유한 `tk-artifacts`는 실제 사용하는 명세 및 글쓰기 자원을 직접 의존성으로 선언합니다. 실행 분기에서 사용하는 `read_manifest(base, name)`은 패키지 식별과 의존성 선언만 검사합니다. 각 도우미는 선택된 분기의 실제 입력 자원과 정확한 경계를 별도로 확인합니다. 파서는 메타데이터를 읽을 때 로드합니다. 빈 대상 카탈로그 계획에는 여전히 표준 라이브러리만 필요합니다. 이 API는 코드 진위 증명이 아닙니다.

<a id="exact-destination-and-installer-guidance"></a>
## 정확한 목적지와 설치기 안내

지원되는 `skills@latest` 에이전트 ID는 `codex`, `claude-code`, `hermes-agent`입니다. 프로젝트 대상은 임의의 스킬 폴더가 아니라 기존 절대 프로젝트 디렉터리(설치기 `cwd`)를 뜻합니다. 각각의 프로젝트 형제 루트는 `.agents/skills`, `.claude/skills`, `.hermes/skills`입니다. 명시적인 `global` 범위에서는 대상이 현재의 절대 HOME이어야 합니다. 같은 상대 루트가 적용됩니다. 전역 환경 override(`CODEX_HOME`, `CLAUDE_CONFIG_DIR`, `HERMES_HOME`)는 재작성하지 않고 거부하여 호스트별 수동 안내를 받게 합니다. 운영체제 디렉터리 별칭을 먼저 해석합니다. symlink인 루트, 패키지 파일과 목적지 경계는 지원하지 않으며 dangling symlink도 포함됩니다. 다른 에이전트나 임의 목적지에는 추측한 옵션이 아니라 최신 설치기 근거와 수동 안내가 필요합니다.

`plan`은 정확한 목적지에서 선택한 의존성 폐쇄만 확인합니다. 호환되는 기존 패키지는 `present`에 나타나고, `missing`만 설치기 `--skill` 인수에 나타납니다. 호환되지 않는 선언이나 안전하지 않은 경로는 계획을 중단합니다. 누락 항목이 없으면 `argv`는 비어 있습니다. 기존 선언은 내용의 최신성, 출처 revision이나 진위를 증명하지 않습니다. 담당 워크플로를 계속하기 전에 이를 별도로 검증합니다.

설치기 argv는 배열이며, `cwd`와 `installed_root`는 별도로 출력됩니다. `npx --yes skills@latest add SOURCE --skill ID... --agent AGENT --copy`를 사용하며, 명시적인 경우에만 `--global`을 사용합니다. 앞쪽 npx의 `--yes`는 패키지 해석만 허용합니다. 덮어쓰기 질문을 억제하지 않도록 설치기 `--yes`는 의도적으로 빠져 있습니다. `--copy`는 symlink를 배포 계약으로 사용하지 않게 합니다. `skills@latest`를 사용하며, 실행 전 `add --help`에 필요한 옵션(`--copy`, `--agent`, `--skill`, `--global`, `--yes`)이 있는지 확인합니다. 필수 옵션이 없거나 도움말을 확인할 수 없으면 설치 단계를 멈추고 tk-retro를 안내합니다. 버전 변경 자체는 중단 조건이 아니며 확인한 버전은 기록용입니다. sync만 설치기 -y를 사용합니다.
나중에 사람이 실행하면 npx가 코드를 가져오고 설치기가 출처 가져오기, lock 메타데이터 생성과 파일 설치를 수행할 수 있습니다. 계획 자체는 이를 하지 않습니다. 이어 붙인 문자열을 shell에 넘기지 않습니다. 출처의 shell 메타문자는 하나의 리터럴 argv 항목으로 남습니다. 옵션처럼 보이거나 제어 텍스트인 출처는 거부합니다. 승인된 설치 직전에 출처 신뢰, 정확한 목적지, 관련 기존 내용과 최신 설치기의 현재 동작을 다시 확인합니다. 오래된 계획을 실행하거나 덮어쓰기 질문을 무시하지 않습니다.

<a id="upgrade-and-retirement"></a>
## 기존 설치 업그레이드와 폐기 사본 보관

`plan --upgrade`는 `--root`와 `--source`에 새 릴리스의 같은 절대 Git checkout을 받습니다. 실행 helper가 tracked file이며 `--root`가 그 checkout 자체인지 확인하고 Git `HEAD`와 source provenance를 결과에 포함합니다. 선택한 설치 범위만 검사하며, 새 출처와 동일한 사본은 `present`, 지원하는 고정 기준 중 하나의 해당 ID 지문과 일치하는 사본은 `upgrade`, 미설치 대상은 `missing`으로 보고합니다. 수정·다른 버전·경계 불일치는 덮어쓰기 전에 중단합니다. `argv`는 이전 내용을 재확인하고 별도로 승인받은 뒤에만 실행합니다. 일반 `plan --source`는 Git checkout 없이 기존처럼 읽기 전용으로 사용할 수 있습니다.

```sh
python3 scripts/skill_dependencies.py plan --upgrade --root /absolute/new-tigerkit --source /absolute/new-tigerkit --target /absolute/project --agent codex --scope project --skill tk-artifacts tk-verify
python3 scripts/skill_dependencies.py check --root /absolute/new-tigerkit --installed-root /absolute/project/.agents/skills --skill tk-artifacts tk-verify
python3 scripts/skill_dependencies.py retire --target /absolute/project --agent codex --scope project --skill tk-video tk-browser-verify
python3 scripts/skill_dependencies.py retire --root /absolute/new-tigerkit --target /absolute/project --agent codex --scope project --skill tk-video tk-browser-verify --replacement tk-artifacts tk-verify --backup /absolute/approved-backup-parent/archived-skills --preview
python3 scripts/skill_dependencies.py retire --root /absolute/new-tigerkit --target /absolute/project --agent codex --scope project --skill tk-video tk-browser-verify --replacement tk-artifacts tk-verify --backup /absolute/approved-backup-parent/archived-skills --approval <approved-preview-fingerprint>
```

갱신 후 `retire`에서 [폐기 목록](retired-skills.json)에 있는 정확한 ID를 지정합니다. 목록의 기준과 파일 지문은 비교 근거입니다. 원래 `revision`·`packages`·`fingerprints`가 첫 기준이며 `additional`은 같은 구조의 후속 기준입니다. 활성 ID는 지원 기준 중 해당 ID의 전체 지문이 일치할 때 업그레이드 후보가 됩니다. `packages`가 빈 기준은 해당 `revision`에서 바뀐 활성 패키지의 전체 지문을 추가합니다. 퇴역 여부는 모든 기준의 `packages` 목록에서 확인합니다. 해당 목록에 있는 ID의 설치 사본은 그 ID에 대해 알려진 어느 기준의 전체 지문과 일치해도 보관 후보가 됩니다. `matched_revisions`는 확인한 퇴역 사본의 기준을 보여 줍니다. `check` without `--root`는 선택된 폐쇄의 ID와 dependency metadata만 검사하며 `verification: metadata-only`를 반환합니다. `retire --replacement`의 preview와 apply는 tracked helper가 있는 동일 Git checkout root를 요구합니다. 도우미는 Git `HEAD`, CLI entrypoint·helper, catalog, retirement policy 지문과 checkout identity를 확인한 뒤 source declarations와 catalog를 대조하고 replacement closure의 모든 package 경로·바이트를 비교합니다. 일부 파일만 있거나 수정·구버전·symlink·경로가 다른 package가 있으면 replacement closure를 증명하지 못하며 퇴역 package를 `eligible`로 반환하지 않습니다. Preview와 apply approval에는 exact checkout root, Git `HEAD`, entrypoint/helper/catalog/policy hashes, checkout identity, replacement closure, source·installed fingerprints, old candidate, backup·host·scope가 묶입니다. 이 정보가 바뀌거나 Git provenance를 다시 확인할 수 없으면 기존 approval을 거부하고 새 preview를 요구합니다. 기본은 미리보기이며 `eligible`과 `preserved`를 보여 줍니다. 같은 컬렉션의 스킬과 하위 참조에서 의존성 선언과 직접 링크를 확인합니다. 사용자·타사 사본과 현행 스킬 이름을 가진 수정본에도 같은 링크 검사를 적용합니다. 일반 컬렉션 메타데이터 파일은 그대로 둡니다. 배포한 Pretendard 글꼴 두 개는 경로와 SHA-256이 확인되면 참조 검사에서 제외합니다. 같은 project 또는 global 대상의 알려진 다른 호스트 컬렉션도 읽습니다. 형제 컬렉션에서 자기 식별과 자기 컬렉션 안으로 안전하게 해석되는 명시적 경로는 제외합니다. 형제 소비자의 의존성 선언은 그 컬렉션의 정확한 소유자와 필수 전이 폐쇄를 설치 검사로 확인한 경우에만 충족으로 처리합니다. 실제 대상 컬렉션을 가리키거나 해석이 불분명한 참조는 보존 근거입니다. 범위 밖 컬렉션, 호스트 override, 코드를 실행하며 만드는 참조는 실행 전에 별도로 확인하고 불명확하면 보존합니다. 바이트 일치만으로 설치 소유권·출처 신뢰 또는 사용자 승인이 생기지는 않습니다.

서로 링크하는 기준 릴리스의 `tk-writing`과 `tk-questioning`은 두 사본을 모두 선택하고 바이트·경계가 일치하며 남은 외부 소비자가 없을 때 같은 백업에 보관합니다. 변경·확인 불가 참조나 다른 순환은 보존합니다. 그룹 이동에 실패하면 이미 옮긴 구성원을 원래 위치에 되돌립니다. 되돌리기까지 실패하거나 중단되면 백업에 남은 사본을 보존합니다. 보고된 백업 경로와 원래 위치를 대조하고, 승인받아 빈 원래 위치에 복구한 뒤 두 ID로 다시 미리보기합니다.

보관 전 검사는 컬렉션 루트의 Markdown과 각 스킬 아래 모든 깊이의 파일을 읽습니다. 의존성 선언, 상대·절대 설치 경로, Markdown 인라인 링크와 참조 정의, 슬래시·달러 호출을 확인합니다. 남을 소비자에서는 중첩 문서의 `invoke <skill-id>`나 `<skill-id>를 호출` 형태도 확인합니다. 처음에 폐기 대상으로 확인한 원본이 보존되면 남을 소비자로 다시 검사합니다. 같은 기준을 단일 후보와 그룹에 적용합니다. 하위 문서에 단독으로 등장하는 과거 이름과 함께 폐기하는 기준 릴리스 원본 사이의 산문 호출은 보관 순서를 바꾸지 않습니다. 직접 링크와 선언은 계속 검사합니다. 선언이 잘못되었거나 파일을 읽을 수 없거나 링크 경계가 불명확하면 영향받는 사본을 보존합니다. 실행 중 조합하는 경로는 별도로 확인합니다.

남을 소비자에 구 스킬의 구체적인 로컬 경로가 있으면 블록 인용·목록·중첩·줄바꿈과 관계없이 보존 근거로 사용합니다. 코드 예시 속 경로도 포함합니다. 이 검사는 Markdown 렌더링이나 실행 중 경로 조합을 재현하지 않습니다. 보관 범위 밖의 역사적 경로를 남길 때는 해당 리비전의 링크를 사용합니다.

새 선택과 전체 전이 의존성을 실제 설치한 뒤, tracked helper와 같은 Git checkout을 `--root`로 지정한 `check --root`로 설치된 전체 package bytes와 source를 검사합니다. 통과 결과의 `source_provenance`는 migration approval 근거와 함께 검토합니다. 출처·소유권과 남은 소비자를 확인하고 보관할 ID·호스트·범위·대상·백업 경로를 사용자에게 보여 줍니다. 이동 예정 경로, 정확한 replacement, source root, backup과 scope로 `--preview`를 실행합니다. `--replacement` 폐쇄에 각 구 역할의 [유효 대체 정책](retired-skills.json)이 충족되어야 합니다. 영상의 대체에는 tk-artifacts가 필요합니다. 공통 자원이 이동한 항목은 현재 대체 정책의 소유 스킬을 사용합니다. tk-ui-pattern은 현재 사용 목적에 맞는 담당자 중 하나를 선택합니다. 직접 대체를 두지 않은 tk-ralplan만 보관할 경우 `--replacement` 없이 후보·범위와 사용자 자료 보존을 승인받습니다.

검증된 미리보기의 `candidate_fingerprints`·`matched_revisions`·`replacement_fingerprints`와 정확한 ID·호스트·범위·백업 위치를 보여 줍니다. 거절하면 파일을 움직이지 않습니다. 승인 뒤 같은 범위에 `--preview` 대신 `--approval`로 미리보기의 `approval` 값을 전달합니다. 지문은 사람의 승인 기록을 대신하지 않습니다. 알려진 다른 세대라도 바뀌거나 범위가 달라지면 새 미리보기와 승인을 받습니다. 묶음을 옮기기 전에는 후보와 남을 소비자 및 승인된 대체 폐쇄를 확인합니다. 이동 직후에는 실제 백업을 읽어 승인된 지문과 비교하고 남은 소비자와 대체 폐쇄를 다시 확인합니다. 변화가 발견되면 해당 묶음을 중단합니다. 이번에 옮긴 사본이 확인되고 원래 경로가 비어 있으면 새로 편집된 바이트까지 그대로 되돌립니다. 원래 위치가 차 있거나 안전하게 되돌릴 수 없으면 양쪽을 보존하고, 확인할 백업과 복구 대상 경로를 보고합니다. 검사 사이와 완료 뒤에도 다른 프로세스가 경로를 바꿀 수 있으므로 보관 중에는 대상 설치와 소비자 편집을 멈춥니다. 설치 선언 검사는 새 출처 파일의 진위를 대신하지 않습니다. 같은 파일시스템에서 스킬 탐색 범위 밖에 있는 안전한 기존 부모 아래 새 경로를 지정합니다. 설치 백업은 제거할 worktree의 외부에 있는 사용자 소유의 기존 부모를 선택합니다. 보관은 소비자부터 진행합니다. 이동에 실패하면 그 시점에서 멈추고 종료 코드 1과 `archived`·`preserved`에 이미 옮긴 사본과 남은 사본을 보고합니다. 실패 원인을 해결한 뒤 남은 사본을 다시 확인하고, 재시도에는 새 백업 경로를 지정합니다. 이전 백업, 설치기의 잠금 메타데이터와 호스트 설정은 보존합니다.

<a id="maintainer-only-catalog-generation"></a>
## 유지보수자 전용 카탈로그 생성

```sh
python3 scripts/skill_dependencies.py build-catalog --root /absolute/trusted/checkout
python3 scripts/skill_dependencies.py build-catalog --root /absolute/trusted/checkout --output skills/tk-sync/references/install-catalog.json
```

`--output`이 없으면 생성은 메타데이터만 출력합니다. 명시적인 출력은 파일을 쓰는 유일한 명령입니다. 부모 디렉터리가 있어야 하며 symlink 경계를 넘어서는 안 됩니다. 승인된 소스 checkout에서만 다시 생성하고, 자동 런타임 복구로 사용하지 않습니다. 생성된 카탈로그를 같은 출처 선언과 대조하여 검증합니다. 카탈로그에는 정확한 ID와 의존성 edge가 들어가며 스킬·참조 콘텐츠 사본, 네트워크 URL이나 추론한 출처 권한은 들어가지 않습니다. 포함된 카탈로그와 호환되는 신뢰할 수 있는 출처·revision을 명시적으로 선택합니다.

설치기 lock의 computedHash를 기존 checkout 기반 바이트 검증의 대체로 사용하는 것은 미검증 가설입니다. 검증 전에는 기존 check 계약을 유지합니다.

구 `tk-route-mode`의 보관에는 `--replacement tk-route`를 지정합니다. 같은 설치 범위에서 `tk-route`와 선언된 의존성의 전체 파일을 확인합니다.

## 서드파티 버전 정책

검토된 실행 확장인 gh-attach는 기존 검토 커밋 고정을 유지합니다. 다른 일반 서드파티 패키지·도구는 최신 버전을 사용하고 실제 기능·옵션 검사로 계약을 확인합니다. 버전 차이 자체를 실패로 처리하지 않습니다. 외부 스킬의 설치 전 출처·revision 검토와 TTS 모델 가중치의 HF 저장소·revision·파일 SHA-256 검증은 이 정책으로 완화하지 않습니다.
