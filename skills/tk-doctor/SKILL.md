---
name: tk-doctor
description: "[user/auto] 에이전트 환경의 스킬 설치·갱신, 기존 스킬·규칙·메모리·런타임 진단, 외부 스킬·플러그인의 설치·갱신과 worktree 상태 이전·정리를 요청할 때 사용합니다. 위임 모델 설정은 tk-route를 사용합니다. 독립 정적 검토는 tk-skill-vet을 사용합니다. 일반 제품 개발이나 코드 오류 진단은 해당 업무 흐름에서 처리합니다."
disable-model-invocation: false
argument-hint: "[sync [<스킬·도구>] [--agent <호스트>] [--dry-run] [--full] [--force] | migrate [--cleanup] | cleanup [restore <키> | sessions | retro] | audit [<범위>] [--apply] | vet <대상> [--revision <리비전>]]"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-doctor [sync [<스킬·도구>] [--agent <호스트>] [--dry-run] [--full] [--force] | migrate [--cleanup] | cleanup [restore <키> | sessions | retro] | audit [<범위>] [--apply] | vet <대상> [--revision <리비전>]]
```

- `sync` · TigerKit 전체 또는 지정한 스킬·도구의 동기화를 진행합니다.
- `migrate` · 현재 worktree의 기존 상태 이전을 준비합니다.
- `cleanup` · 기존 기록을 조사합니다. `restore`는 복원 후보를, `sessions`와 `retro`는 해당 기록의 정리 후보를 확인합니다.
- `audit` · 에이전트 환경을 감사합니다.
- `vet` · 외부 스킬·플러그인을 정적으로 검토합니다.
- `--agent <호스트>` · 대상 없는 sync를 Codex(`codex`), Claude Code(`claude-code`), Hermes(`hermes-agent`) 중 한 호스트로 제한합니다.
- `--dry-run` · 동기화 계획을 표시합니다.
- `--full` · 전체 동기화 범위에 사용자 소유 sync.d 실행을 포함합니다.
- `--force` · 전체 동기화에서 현재와 동일한 관리 스킬도 갱신 후보에 포함합니다.
- `--cleanup` · 복사를 검증한 원본의 정리를 준비합니다.
- `--apply` · 환경 감사에서 확인된 기계적 변경의 적용 분기를 선택합니다.
- `--revision <리비전>` · 외부 정적 검토 대상을 지정한 리비전으로 고정합니다.

```text
/tk-doctor sync --agent codex --dry-run
/tk-doctor vet owner/skills --revision v1.2.0
```

인자 없는 점검과 예행 실행은 상태와 계획을 보고합니다. 설치·정리·적용은 각 절차에서 확인한 승인 범위로 제한합니다.

<!-- tigerkit:universal-authoring-gate -->
## 공통 저작 품질 관문

이 스킬에서 질문·메시지·설명·보고서·Markdown·HTML·대본·자막·문서·스킬 본문 등 사람이 읽는 텍스트를 **새로 작성하거나 의미·표현을 수정하기 전에**, 설치된 글쓰기 공통 참조의 [모든 저작의 공통 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 이번 작업에서 읽고 적용합니다. 최종 산출물을 인계하기 전에 같은 기준으로 원고를 검사하고 문제를 수정합니다. 현재 작업에서 읽은 기준을 재사용하고 별도 재작성 스킬·에이전트·승인 라운드 없이 기존 작성·검증·승인 절차 안에서 적용합니다. 코드·명령·식별자·기계 판독 형식·인용과 고정 문구는 보호하며, 변경·전송·발행은 원래 승인된 범위에서만 수행합니다. 작성 작업을 수행할 때만 이 기준을 추가로 읽습니다.
<!-- /tigerkit:universal-authoring-gate -->


<a id="explicit-skill-setup"></a>
# 에이전트 환경 점검 및 관리

<a id="scope"></a>
## 범위

모든 사용자 질문 직전에 [공통 질문 정본](../tk-questioning/references/questions.md)을 실제로 읽고, 채팅 전송 전에 `../tk-questioning/scripts/check_chat_questions.py`로 실제 본문을 검사합니다. 검사 불가 시 정본과 직접 대조합니다. User Guidance 설치 여부와 무관하게 적용합니다.

선택한 TigerKit 스킬과 함께 필요한 의존성을 계획합니다. 초기 읽기 전용 설치 계획은 이 패키지의 도우미와 카탈로그로 작성합니다. 질문·저작·정적 검토 단계에서는 같은 설치 컬렉션의 `tk-questioning`, `tk-writing`, `tk-skill-vet`에서 해당 기준을 읽습니다. 필수 참조가 없거나 소유자가 일치하지 않으면 영향받는 행동을 중단하고 정확한 누락과 명시적으로 설치를 요청하는 방법을 안내합니다. 부분 설치나 별도 설정 변경은 승인받습니다. 명시적 sync 호출은 아래 동기화 범위의 실행 승인입니다.

초기 프로젝트 설정을 별도로 요청받으면 기존 저장소 정책·설정 출처를 읽기 전용으로 확인하고 현재 담당자를 식별합니다. 프로젝트별 규칙은 그 출처에 유지하며 병렬 지침 저장소를 만들지 않습니다. 사람이 담당하는 provisioning이나 인증 단계에만 `tk-wizard`를 제안하고, 참조를 읽었다는 이유로 시작하지 않습니다. 필요한 담당 스킬이 설치되어 있지 않으면 조용히 설치하는 대신 새롭고 명시적인 선택 설치 계획을 작성합니다.

- `sync [--dry-run] [--full] [--force]`는 [전체 동기화](references/sync.md)를 읽고 번들 Python 스크립트로 TigerKit 스킬과 필수 TigerKit 의존성을 맞춥니다. 외부 도구·백엔드·모델은 상태와 필요한 조치를 보고합니다. `--dry-run`은 변경 없이 실행 대상을 미리 보여 줍니다. 종료 후 `pending-update`·`pending-install`·`pending-add`·`pending-remove`·`unresolved`를 확인합니다. 기존 전역 스킬의 갱신은 확인한 기존 에이전트 범위에만 적용합니다. 누락된 설치 후보는 첫 선택을 `아니오`로 제시하고, 사용자가 선택한 항목만 준비합니다. `sync <스킬·도구>`는 아래 선택 설치 절차를 사용합니다. `audit`는 감사, `vet`은 외부 정적 검토를 담당합니다. 자연어 요청도 같은 분기로 연결합니다.
- 위임 모델·effort 조회·추천·설정은 `tk-route`가 담당합니다. Doctor의 sync는 `tk-route`가 설치된 경우에만 해당 호스트 프로필을 갱신합니다.
- **인자 없는 호출**은 아래 간편 설정에서 가벼운 읽기 전용 점검과 필요한 조치 제안까지 진행합니다. 설치·갱신, 공통 지침 변경, 런타임 로그 감사는 각각 해당 요청과 승인 범위에서 진행합니다.
- FFmpeg 자막 필터나 영상 고지 준비 상태를 묻는 요청은 [외부 제작 도구](references/external-production.md)의 읽기 전용 진단을 실행하고, 필터를 확인한 FFmpeg 경로나 실패 이유를 보고합니다.
- 기존 스킬·규칙·메모리 감사 또는 관련 hook·plugin·런타임 증상 진단 요청에는 [감사 절차](references/grooming/workflow.md)를 읽습니다. 최근 7일의 기본 진단은 호스트 런타임 전반의 감사를 요청받았을 때 적용합니다. 명시적인 옵션 위치의 `--apply`는 확인된 기계적 변경에만 적용하며 그 절차의 승인·보존 조건을 따릅니다.
- 외부 스킬·플러그인의 안전성 검토 요청에는 [정적 검토 기준](../tk-skill-vet/references/workflow.md)을 읽습니다. 설치 요청에서도 실제 외부 스킬·플러그인 snapshot을 정적 검토합니다. 검토 범위 안의 설치 권고가 있을 때만 별도 설치 승인을 확인하며, `Hold`·`Reject`는 근거와 필요한 다음 조치를 보고합니다. 독립 검토 요청에는 tk-skill-vet을 선택합니다. `vet <대상> --revision <리비전>`은 지정한 리비전을 검토합니다. 기존 vet 명시 호출과 설치 전 검사는 유지합니다. 다른 담당자는 필요할 때 해당 검토 기준만 읽을 수 있습니다.

<a id="quick-start"></a>
## 간편 설정

- **인자 없는 첫 호출**에서는 호스트(Claude Code·Codex·Hermes), 현재 작업 디렉터리, 기존 설치 위치·스킬 및 설정 상태를 가능한 범위에서 읽기 전용으로 먼저 조사합니다. 인증 정보·비밀 값은 읽지 않고, 확인하지 못한 값은 미확인으로 표시합니다. 사용자의 목적이 이미 명확하면 메뉴 질문을 생략하고 해당 분기를 수행합니다.
- Hermes의 설치 버전, 스킬 로딩 또는 위임 상태를 확인할 때는 [Hermes 환경 확인](references/grooming/runtime-evidence.md#hermes-environment-check)을 읽습니다.
- 인자 없는 호출은 읽기 전용 환경 점검과 상황에 맞는 호출 안내를 제공하고 종료합니다. 목적이 명확한 자연어 호출은 해당 분기로 연결합니다.
- **사용자가 내부 식별자를 조사하게 하지 않습니다.** 스킬의 용도를 설명하면 설치된 목록·카탈로그·실제 SKILL.md에서 후보와 정확한 ID를 조사합니다. 출처·revision·절대 경로·호스트·범위는 현재 환경·설치 lock·신뢰할 수 있는 출처에서 확인 가능한 것부터 채웁니다. 조회 불가한 값은 미확인으로 유지합니다.
- 호스트가 하나로 확인되면 이를 제안하고, 기존 설치 범위가 명확하면 유지합니다. 신규 설치는 작업 프로젝트가 확인되면 `project`를, 여러 프로젝트 공통 사용 요청이면 `global`을 우선 제안합니다. 어느 쪽이든 정확한 대상과 범위를 설치 계획에 표시합니다. 서로 경쟁하는 후보나 신뢰할 출처처럼 **사용자의 결정이 꼭 필요한 항목만** 질문합니다.
- 상태 점검·사용법 확인은 안전하게 조회 가능한 사실을 직접 조사한 뒤 필요한 안내로 마칩니다. 설치나 설정 변경은 사용자가 해당 행동을 요청한 경우에만 진행합니다.
- 공통 질문 정본이나 기타 필수 참조가 설치되지 않았다면 기억이나 다른 설치본으로 대체하지 않습니다. 해당 질문·적용 분기를 차단하고 읽기 전용으로 확인된 상태와 필요한 의존성을 안내합니다. 필요한 의존성은 사용자가 설치를 승인한 뒤에 설치합니다.
<a id="procedure"></a>
## sync — 대상 지정

`sync <스킬·도구>`는 지정한 대상과 의존성의 설치·갱신을 준비합니다. 선택한 프로젝트·전역 범위와 에이전트에 적용합니다. `--dry-run`이면 계획과 누락만 보고합니다. Cua Driver·Open Artifacts·로컬 모델과 GitHub CLI 확장은 [도구별 준비 절차](references/sync.md#누락-도구와-모델-선택)를, 외부 제작 스킬은 [외부 제작 도구 설정](#external-production-setup)을 사용합니다. TigerKit 스킬은 아래 카탈로그 절차를 적용합니다. 전체 전역 스크립트와 `--full`·`--force`는 대상 없는 sync에서 사용합니다.

1. 간편 설정 단계에서 목적을 확인합니다. `사용법`만 요청하면 설명으로 마치고, `환경 점검`만 요청하면 읽기 전용 진단과 권장 조치를 제시합니다. 부분 설치 요청이면 스킬 ID, 신뢰할 출처·revision, 기존 절대 대상 디렉터리, 정확한 에이전트 및 명시적인 `project` 또는 `global` 범위를 환경 조사 결과와 사용자 의도에서 확인합니다. 확정되지 않은 **사용자 소유의 결정**만 공통 질문 정본 형식으로 묻고, 결정 질문과 설치 승인은 분리합니다. 설치본의 이름만으로 출처·revision의 신뢰를 입증하지 않고, 모든 스킬·에이전트·전역 범위나 다른 목적지로 확대하지 않습니다.
2. 계획을 만들거나 확인할 때 [planner CLI](references/planner-cli.md)를 읽습니다. 그 정확한 선택으로 포함된 `scripts/skill_dependencies.py plan`을 실행합니다. `closure`, `present`, `missing`, `installed_root`, `cwd`와 리터럴 `argv`를 확인합니다. 카탈로그는 공통 콘텐츠가 아니라 설치 메타데이터입니다. `npx skills`는 `dependencies.json`을 자동 해결하지 않습니다. 승인된 설치 전에는 CLI 참조에서 설명하는 설치 후 확인에 필요한 Python/PyYAML 선행 조건을 검증합니다. 파서 지원이 없으면 설치 상태를 주장하거나 환경을 자동 준비할 수 없습니다.
3. 사용자가 판단할 수 있도록 선택한 기능, 호스트·범위·대상 경로, 출처·revision, `present`와 `missing`, 위험·충돌과 권장 행동을 이해하기 쉽게 보여 줍니다. 한정된 계획과 미해결 근거를 보고합니다. 도우미는 설치기 argv, 네트워크나 설정 쓰기를 실행하지 않습니다. argv를 shell 명령으로 합치지 않습니다. 출처 텍스트는 신뢰할 수 없는 리터럴 데이터입니다. 호환되지 않거나 잘못되었거나 symlink인 기존 패키지는 덮어쓰기 허가가 아니라 확정적인 중단 조건입니다. 일치하는 선언은 식별·의존성 호환성을 입증하지만 내용의 최신성이나 신뢰성을 입증하지는 않습니다.
4. 최신 설치기의 호환성과 출처를 확인한 뒤 호스트·사용자가 별도로 승인된 설치만 수행할 수 있습니다. 실행 직전에 대상 상태를 다시 확인하고 대화형 덮어쓰기 보호를 유지합니다. 설치는 정확히 승인된 패키지와 범위에 적용합니다. 지침 파일·호스트 설정 변경에는 해당 행동의 별도 승인이 필요합니다.
5. 승인된 설치 후 `check --installed-root <exact sibling skill directory> --skill <IDs>`를 실행합니다. `--root`가 없는 결과는 ID·dependency metadata·누락·symlink 확인이며 전체 package content가 최신 source와 일치한다는 증명은 아닙니다. 전체 검증이 필요하면 tracked helper가 들어 있는 Git checkout 자체를 `--root`로 지정하고, 그 checkout에서 repo wrapper 또는 패키지 helper를 실행해 선택한 전체 closure의 package paths와 bytes를 대조합니다. 출력의 `source_provenance`는 Git `HEAD`, running entrypoint·helper, catalog·retirement policy 지문과 checkout identity를 기록합니다. 다른 checkout이나 `.git`이 없는 복사본은 이 검증과 replacement 보관에 사용할 수 없습니다. `plan --source`와 metadata-only `check`는 기존처럼 Git provenance 없이 읽기 전용으로 사용할 수 있습니다. replacement 보관은 동일 checkout에서 전체 closure가 증명된 preview만 승인하고, source identity나 bytes가 바뀌면 기존 approval을 다시 사용하지 않습니다. 검사에 실패하면 영향받는 행동을 중단하고 확인한 불일치를 보고합니다. 계획 성공만으로 설치 상태를 주장하지 않습니다.
6. 선택한 스킬의 도구·모델은 [대상 지정 미리보기](references/sync.md#누락-도구와-모델-선택)에서 확인합니다. 계획 단계에서 이미 확인한 후보는 같은 라운드에 제시합니다. 소유 스킬이 새로 설치되어야 확인할 수 있는 후보는 설치 후 확인하고 아직 결정하지 않은 항목만 묻습니다.

## 기존 설치 이전

진입점 변경 전의 설치를 업데이트할 때는 [업그레이드와 폐기 사본 보관](references/planner-cli.md#upgrade-and-retirement)을 읽습니다. 현재 설치를 대조하고 사용자가 승인한 사본만 이전합니다. 먼저 새 스킬과 전이 참조를 검사한 뒤 구 사본 보관을 별도로 제안합니다.

<a id="external-production-setup"></a>
## sync — 외부 제작 도구 설정

motion-graphics와 baoyu-skills 등 외부 패키지 설치 요청은 [외부 제작 도구 기준](references/external-production.md)을 따릅니다. TigerKit 내부 의존성 planner에 외부 패키지를 넣지 않습니다. 공식 호스트별 설치법, 출처, 버전, 대상과 범위를 확인한 뒤 별도 승인된 설치만 수행하고 실제 로딩 및 필요한 기능을 검증합니다. 설치 완료 후 원래 업무를 재개할 수 있도록 결과를 전달합니다.

<a id="user-guidance-install"></a>
## 사용자 레벨 공통 지침 설정

명시적 sync는 [사용자 공통 지침](references/TK.md)에서 호스트별 배포물을 갱신하는 승인도 포함합니다. [호스트별 경로와 복구](references/sync.md#user-guidance)를 따릅니다. 스킬 선택 설치와 의존성 계획 단계는 사용자 지침을 변경하지 않습니다.

- 읽기 전용 점검에는 설치된 패키지의 `python3 scripts/install_user_guidance.py --check --agent all`을 사용합니다. 단일 호스트만 지정했다면 `--agent claude-code`, `--agent codex` 또는 `--agent hermes-agent`를 사용합니다. 명령은 `tk-doctor` 패키지 디렉터리에서 실행합니다. 다른 홈이나 임의 경로를 편집하는 플래그는 없습니다.
- 구형 `route-mode:begin/end`는 일반 `--check`에서 **별도의 이전 후보로만 제안**합니다. 이 스킬은 위임 규칙의 본문을 새로 생성하거나 바꾸지 않습니다. 사용자가 마커 이전을 승인하면 `--check --migrate-route-mode`로 마커만 바뀌는 내용을 미리 확인하고, 해당 승인 범위에서 `--apply --migrate-route-mode`를 실행합니다. `--apply`만 실행하면 route-mode 마커는 그대로 유지됩니다. 위임 규칙 관리는 `tk-route`의 승인된 `rule migrate` 명령도 사용할 수 있습니다.
- sync가 지침 파일을 거절하면 해당 호스트의 실패 사유를 확인합니다. 실제 로딩과 지침 준수는 새 세션에서 각각 확인합니다.
- 소스 문구는 이 스킬의 설치 패키지에 포함되므로 `tigeryoo-ai-setup` 저장소가 없어도 설치할 수 있습니다. 사용자 지침은 일반 세션의 기본 판단·실행 책임과 짧은 대화 원칙을 다루고, 상세 문체·결과 전달 기준은 필요할 때 글쓰기 공통 참조가 소유합니다. 상황 복구와 다음 행동 판단 및 판단 교정은 `tk-adhd`가 맡으며 해당 의도가 명확할 때만 자동 선택합니다. 어느 지침도 다른 스킬의 동작이나 발행·설치·자격 증명 접근 권한을 확장하지 않습니다.

<a id="bootstrap-and-failure"></a>
## 초기 준비와 실패

이 패키지만 설치되어 있으면 포함된 카탈로그를 사용합니다. 저장소 checkout은 필요하지 않습니다. 이 패키지가 없으면 사용자가 신뢰하는 TigerKit 출처에서 `tk-doctor`만 가져오도록 명시적인 에이전트·범위·대상 승인과 함께 제안합니다. 누락 의존성을 보고하기만 하는 동안 설치하지 않습니다. 카탈로그·출처·선언 검증이 실패하면 실패를 유지하고 일치하는 신뢰할 수 있는 release를 요청합니다. 내용을 재구성하거나 의존성 ID를 추측하거나 traversal 경로를 따르거나 확인을 조용히 우회하지 않습니다.


## 통합 산출물 경로 확인

산출물 라이브러리 관련 진단이나 sync에서 홈의 `~/.tigerkit/artifacts/` 쓰기 가능 여부와 심볼릭 링크 경계를 확인합니다. 필요한 경우 정확한 경로와 호스트 권한을 안내하고 승인 없이 권한이나 sandbox 설정을 확대하지 않습니다. 기존 저장소 산출물 및 legacy durableRoot 설정은 자동 이동·삭제하지 않습니다. 라이브러리 생성·등록·관리 요청은 tk-artifacts에 인계합니다.


## Worktree 상태 이전과 정리

`migrate`는 현재 worktree의 저장소 내부 레거시 파일 이전을, `migrate --cleanup`은 복사 검증이 끝난 원본 정리를 준비합니다. `cleanup`은 사용자 홈의 worktree 기록을 조사하고, `cleanup restore <키>`는 선택한 기록의 복원을 준비합니다. 이 인자나 명시적인 같은 요청에서만 [공통 worktree 상태 경로](references/repository/references/worktree-state.md)의 해당 분기를 읽고 정확한 설치본의 도우미를 실행합니다. 읽기 전용 계획과 확인 결과를 먼저 보여주고, 사용자가 정확한 대상과 행동을 승인하면 계획을 재검증하고 적용합니다. `cleanup sessions`는 같은 참조의 Git 외부 세션 기록 분기에 따라 14일 지난 임시 기록을 조사하고 승인된 대상만 휴지통으로 이동합니다. `cleanup retro`는 `scripts/retro_state.py cleanup`으로 기존 전역 폴더의 2일 지난 비활성 회고를 정리하고 삭제 목록을 보고합니다. 새 작업 디렉터리의 회고는 작업 공간과 함께 관리합니다. 인자 없는 점검은 자동 이전이나 정리를 실행하지 않습니다.
