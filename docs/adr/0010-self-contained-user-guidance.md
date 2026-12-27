# ADR 0010: 사용자 레벨 한국어 지침을 TigerKit에 포함

- 상태: 채택
- 작성: 2026-11-21

## 배경

이전에는 개인 `tigeryoo-ai-setup` 저장소가 `fluent-korean` 전체 본문을 Claude Code의 `CLAUDE.md`, Codex의 `AGENTS.md`, Hermes의 `SOUL.md`에 설치했습니다. 긴 지침은 자연스러운 채팅 말투를 충분히 개선하지 못했고, 개인 저장소를 삭제하면 재설치 경로도 사라집니다.

TigerKit의 `tk-writing/references/clear-writing.md`는 스킬을 실행할 때 조건에 따라 읽는 문서입니다. 에이전트의 일반 채팅에서는 파일이 자동으로 로드되지 않으므로 짧은 사용자 레벨 지침을 따로 제공해야 합니다.

## 결정

1. 공개해도 되는 공통 문체·작업 보고·도구 호출·Git 지침을 `tk-setup-skills/references/user-guidance.md`에 포함합니다. 이 파일이 설치본의 정본이며, 개인 저장소나 네트워크에 의존하지 않습니다.
2. `tk-setup-skills/scripts/install_user_guidance.py`가 이를 `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`와 이미 존재하는 `~/.hermes/SOUL.md`에 설치합니다. 읽기 전용 `--check`가 기본이고 명시적인 사용자 설정 변경 승인 후에만 `--apply`를 실행합니다.
3. 최초에는 `MTGVIM_SHARED_AGENT_BASE` 마커를 재사용했습니다. 2026-11-22부터 관리 마커를 `TIGERKIT_USER_GUIDANCE_BEGIN/END`로 통일합니다. 기존 `MTGVIM_SHARED_AGENT_BASE_START/END`와 `MTGVIM_FLUENT_KOREAN_START/END`는 설치 시 감지해 공통 지침 교체와 함께 정리합니다. 이전 본문과 무관한 사용자 문구는 유지하며 백업합니다. 손상·중복·중첩된 마커와 심볼릭 링크는 수정하지 않습니다.
4. `tk-rewrite`는 이미 작성된 글의 어조와 뉘앙스 변경을 담당합니다. `tk-writing`의 명확한 글쓰기 기준은 스킬을 통한 산출물에 적용합니다. 사용자 지침 전체를 매번 읽는 새로운 에이전트·훅·라우터를 만들지 않습니다.
5. `tigeryoo-ai-setup` 저장소를 유지하거나 삭제할지는 사용자에게 남깁니다. TigerKit은 해당 저장소에 대한 읽기 권한, 파일 경로, API 접근을 요구하지 않습니다.

## 제외

- `SOUL.md`의 생성이나 기존 역할·정체성 지침 교체
- 스킬 설치 승인만으로 사용자 환경 수정
- `tk-writing`의 전체 기준을 사용자 지침에 복제
- 모델 A/B 효과에 대한 검증 없는 주장, 강제 AI 문체 탐지기나 점수 체계

## 검증

격리된 홈 디렉터리에서 `--check`와 `--apply`의 차이, 재실행 멱등성, 백업, 사용자 영역 보존, 구 마커 제거, 손상된 마커·심볼릭 링크 거부와 Hermes 파일 부재를 확인합니다. 런타임에서 실제 모델의 자연스러움 향상 여부는 별도로 평가합니다.

## 2026-11-22 후속 결정: 공통 관리 마커 형식

- 사용자 지침: `<!-- TIGERKIT_USER_GUIDANCE_BEGIN -->` / `<!-- TIGERKIT_USER_GUIDANCE_END -->`.
- 위임 규칙: `<!-- TIGERKIT_ROUTE_MODE_BEGIN -->` / `<!-- TIGERKIT_ROUTE_MODE_END -->`.
- 마커 이름은 대문자 `SCREAMING_SNAKE_CASE`와 `TIGERKIT_` 접두어로 통일합니다. 사용자 지침 및 위임 규칙은 각 담당 스킬이 별도로 관리합니다.
- `tk-setup-skills`는 일반 점검에서 과거 `route-mode:begin/end`를 발견하면 이전을 제안합니다. `--migrate-route-mode` 인자를 명시하지 않으면 위임 규칙을 변경하지 않습니다. 승인된 `--apply --migrate-route-mode`는 기존 위임 규칙의 본문을 그대로 두고 마커 문자열만 교체합니다.
- `tk-route-mode`는 새/구 마커를 조회·갱신·제거할 수 있고, `rule migrate`로 본문 내용이 변하지 않는 별도 마커 이전을 지원합니다. 기존 백업과 적용 기록을 유지합니다.
- 두 형식이 동시에 나타나거나 마커가 빠지거나 서로 겹치면 임의 복구하지 않고 중단합니다. 기존 설정의 사용자 소유 영역이나 승인 범위를 확대하지 않습니다.

현재 공통 지침은 [tk-update](../../skills/tk-update/SKILL.md#사용자-공통-지침)가 등록·갱신합니다. 기존 `tk-sync`의 위임 규칙 및 프로필 갱신 단계는 일반 업데이트에서 제외됐습니다. [tk-route](../../skills/tk-route/SKILL.md#호스트-설정-적용)가 별도 승인으로 위임 규칙과 프로필을 적용하며, 구 마커만 바꿀 때는 `rule migrate`를 사용합니다.

처음 등록하는 절차도 일반 갱신과 `full`에 포함합니다. 이전 최초 등록 옵션은 종료합니다. 기존 파일은 백업하고 안전성 확인을 거친 관리 구역에만 공통 지침을 적용합니다. Hermes는 [프로필 선택](https://github.com/NousResearch/hermes-agent/blob/07ff4c21706bff404d6de7fc4d7b8bdd932e4e21/hermes_cli/main.py#L431)과 [정체성 로더](https://github.com/NousResearch/hermes-agent/blob/07ff4c21706bff404d6de7fc4d7b8bdd932e4e21/agent/prompt_builder.py#L1527)를 기준으로 Hermes가 초기화한 로컬 프로필의 `SOUL.md`에 관리 구역을 추가합니다. 기존 정체성 본문은 보존합니다. 기본 정체성 초기화와 배포형 프로필의 관리 책임은 Hermes에 둡니다.

## 2026-11-22 후속 결정: 공통 지침 축약과 호스트 권한 보존

- 사용자 공통 지침은 짧은 일반 채팅·판단·실행·도구 원칙을 소유하고, 자연스러운 한국어와 AI Slop 세부 기준은 설치된 `tk-writing`의 `authoring-gate.md` 및 `clear-writing.md`를 조건부로 참조합니다. 일반 채팅에서 불필요한 참조 파일 로딩을 강제하지 않습니다.
- 사용자 대신 실제 외부에 발행하는 산문 저작물의 AI 작성 고지는 `tk-writing/references/authoring-gate.md`에서 담당합니다. 기존 채널별 고지·HTML 파일 예외와 기계 판독/도구 인자 보호를 유지합니다.
- 정상적인 호스트 위임·승인된 구현에 필요한 branch/worktree 생성을 전역 지침 하나로 막지 않습니다. 호스트의 실제 도구 스키마·승인 절차와 작업별 권한 경계가 우선합니다. 이 결정만으로 새로운 원격 발행·파괴적 변경 권한은 생기지 않습니다.

## 2026-11-24 후속 결정: 판단·실행 원칙의 정밀화

- 일반 세션에서 목표 달성 여부와 확인된 실패를 우선 판단합니다. 이미 확인한 실패를 미확인으로 표현하거나, 작업 내역만 나열하고 후속 조치를 사용자가 설계하도록 떠넘기지 않습니다.
- 승인된 실제 업무는 담당 작업에서 계속 수행하지만, 사용자가 진단·검토·제안만 요청했거나 명시적 `tk-sowhat` 교정 중이면 실행하지 않습니다. 판단 교정과 사용자 결정은 [ADR 0013](0013-judgment-correction-boundaries.md)이 담당합니다.
- 출력의 세부 구성과 선택적 후속 작업 제안은 `tk-writing`에서만 소유합니다. 사용자 공통 지침의 짧은 판단 원칙을 유지하며 매번 참조 로드나 새 자동 스킬 호출을 강제하지 않습니다.

## 2026-12-09 후속 결정

[공통 사용자 지침 TK.md](../../skills/tk-update/scripts/TK.md)를 정본으로 유지하고, 위 결정의 설치 경로와 형식은 [호스트별 공통 지침 안내](../../skills/tk-update/references/behavior.md#user-guidance)로 갱신합니다.

당시 설치된 Doctor는 신뢰한 출처를 임시 checkout에 고정하고, 그 리비전의 Doctor에 동기화 실행을 넘겼습니다. 실행을 넘겨받은 Doctor는 해당 checkout에서 카탈로그와 `TK.md`를 읽습니다.

- `keep` RTK는 Claude Code의 `CLAUDE.md`에서 같은 폴더의 `RTK.md`를 참조하고 기존 인라인 영역을 이전합니다. TigerKit도 상대 import를 사용하고 두 파일을 각각 관리 마커로 식별합니다. [RTK Claude Code 소스](https://github.com/rtk-ai/rtk/blob/15bbde24ccd73d2c823edafad5037915133fed47/src/hooks/init/claude.rs), [Claude Code 설정 경로](https://code.claude.com/docs/en/settings)
- `adapt` RTK의 Codex 통합에는 `AGENTS.md` 참조 추가와 관리 블록 갱신이 모두 있습니다. Codex 공식 지침에서 파일 import를 확인하지 못해 활성 사용자 지침에 본문을 삽입합니다. 고정 소스에서 비어 있지 않은 override의 우선순위와 `CODEX_HOME` 디렉터리 검사를 확인했습니다. Doctor는 호출 위치에 따라 달라질 수 있는 상대 경로와 심볼릭 링크를 거절합니다. [RTK Codex 초기화](https://github.com/rtk-ai/rtk/blob/15bbde24ccd73d2c823edafad5037915133fed47/src/hooks/init/codex.rs), [RTK AGENTS.md 갱신](https://github.com/rtk-ai/rtk/blob/15bbde24ccd73d2c823edafad5037915133fed47/src/hooks/init/agents_md.rs), [Codex 사용자 지침 선택](https://github.com/openai/codex/blob/0861c8e3c48f330876110607552f5af486013f7f/codex-rs/codex-home/src/instructions/mod.rs), [Codex 홈 선택](https://github.com/openai/codex/blob/0861c8e3c48f330876110607552f5af486013f7f/codex-rs/utils/home-dir/src/lib.rs)
- `omit` RTK의 Hermes 통합은 명령 재작성 플러그인을 설치·제거합니다. Hermes는 `HERMES_HOME`과 활성 프로필로 정체성 파일 위치를 결정하며, 프로젝트 지침은 작업 디렉터리에서 탐색합니다. `@file:`은 사용자 메시지에서 동작합니다. 별도 전역 정책 진입점을 확인하지 못해 기존 관리 영역을 남깁니다. [RTK Hermes 소스](https://github.com/rtk-ai/rtk/blob/15bbde24ccd73d2c823edafad5037915133fed47/src/hooks/init/hermes.rs), [Hermes 문맥 로더](https://github.com/NousResearch/hermes-agent/blob/1e801ff623d4ddb31601cfe4ed8354b563ae9d8e/agent/prompt_builder.py), [Hermes 프로필 선택](https://github.com/NousResearch/hermes-agent/blob/1e801ff623d4ddb31601cfe4ed8354b563ae9d8e/hermes_cli/main.py), [Hermes 메시지 참조](https://hermesagent.com/docs/user-guide/features/context-references)
