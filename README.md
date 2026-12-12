# TigerKit

`Claude Code`, `Codex`, `Hermes Agent`에서 골라 쓰는 작고 조합 가능한 에이전트 스킬 모음입니다.

각 스킬은 필요한 작업에 맞게 선택하여 조합할 수 있습니다.

## 설치

Git과 PyYAML을 읽을 수 있는 Python 환경에서 신뢰한 TigerKit checkout의 루트로 이동합니다. 이미 검토한 checkout이 있으면 그 경로를 사용합니다. 부트스트랩은 Python 3.12에서 확인했습니다.

```bash
git clone https://github.com/MTGVim/tiger-kit.git
cd tiger-kit
git log -1 --oneline
python3 -B scripts/tk_sync/install_terminal.py
```

출처·리비전과 설치 경로를 확인하고 승인한 뒤 CLI를 설치합니다. 기본 명령 경로인 `~/.local/bin`이 PATH에 있어야 합니다. 아래 예시는 Codex 전역 범위에 초기 설정 스킬과 의존성을 설치합니다. Claude Code는 `claude-code`, Hermes Agent는 `hermes-agent`를 지정합니다.

```bash
python3 -B scripts/tk_sync/install_terminal.py --apply
tk-sync --help
tk-sync --agent codex --skill tk-init --scope global --dry-run --output details
```

설치할 목록과 범위를 확인한 뒤 위 선택 명령의 `--dry-run`을 `--apply --approval <미리보기의 approval>`로 바꿉니다. 필요한 스킬은 `--skill` 뒤에 함께 지정할 수 있습니다. 프로젝트 설치는 `--scope project --target <절대 프로젝트 경로>`를 사용합니다.

기존 설치는 터미널에서 `tk-sync --dry-run`으로 확인하고 `tk-sync`로 갱신합니다. 초기 설정이나 명령 충돌을 해결할 때는 [tk-init](skills/tk-init/SKILL.md)을, 환경 감사는 [tk-groom](skills/tk-groom/SKILL.md)을 사용합니다. 구 설치를 사용하는 경우 [전환 안내](MIGRATION.md#sync-handoff)를 참고하세요. [CLI 운영 참고](scripts/tk_sync/usage.md)

## 시작하기

스킬의 사용법은 `/tk-스킬이름 --help` 또는 `$tk-스킬이름 --help`로 확인할 수 있습니다. `-h`와 `help`도 같은 도움말을 표시합니다. 예를 들어 `/tk-audit --scope branch --focus perf`는 현재 브랜치에서 바뀐 코드와 직접 소비자의 성능을 감사합니다. [공통 호출 규칙](skills/tk-writing/references/cli-arguments.md)

일반 작업은 목적에 맞는 스킬 하나로 시작합니다. 이후 필요한 리뷰, 검증 및 다른 스킬은 기존 작업 절차에 따라 조합합니다. 모든 호출 순서를 외울 필요는 없습니다.

| 하고 싶은 일 | 권장 시작 스킬 |
| --- | --- |
| 새 프로젝트 초기화와 개발 환경 구성 | [tk-scaffold](skills/tk-scaffold/SKILL.md) |
| 기능 개발, 수정 또는 리팩터링 | [tk-develop](skills/tk-develop/SKILL.md) |
| 오류 원인 조사와 수정 | [tk-develop](skills/tk-develop/SKILL.md) |
| 프로젝트 아이디어·목표·방향과 일반 계획 검토 | [tk-brainstorm](skills/tk-brainstorm/SKILL.md) |
| UI 배치 비교 및 제품 설계 | [tk-brainstorm](skills/tk-brainstorm/SKILL.md) · [UI 배치 비교](skills/tk-brainstorm/references/ui-layout-comparison.md) |
| 제품 사용성 불만과 과업별 개선점 조사 | [tk-audit](skills/tk-audit/SKILL.md) |
| 프로젝트 문서·용어·ADR·트러블슈팅 정리 | [tk-docs](skills/tk-docs/SKILL.md) |
| 제작 결과 비교, 갤러리 갱신 또는 “이 제작 비교에서 A 채택만 기록해 주세요” | [tk-research](skills/tk-research/SKILL.md) |
| 갤러리 없는 기술 비교 재개 또는 “이 기술 비교에서 B 보류만 기록해 주세요” | [tk-research](skills/tk-research/SKILL.md) |
| 코드·개념의 채팅 설명 | [tk-writing](skills/tk-writing/SKILL.md) |
| 설명 HTML·지식 도감 | [tk-explain](skills/tk-explain/SKILL.md) |
| 설명 영상·모션·데모 | [tk-video](skills/tk-video/SKILL.md) |
| 완성한 자료의 Page 등록·조회 | [tk-artifacts](skills/tk-artifacts/SKILL.md) |
| 새 배경음악·보컬곡 생성과 WAV 검증 | [tk-music](skills/tk-music/SKILL.md) |
| 새 효과음·폴리·환경음과 효과음 세트 생성 | [tk-sfx](skills/tk-sfx/SKILL.md) |
| 웹·데스크톱 앱 확인 | [tk-verify](skills/tk-verify/SKILL.md) |
| 현재 작업을 파일로 인계하거나 재개 | [tk-handoff](skills/tk-handoff/SKILL.md) |
| 현재 상황을 복구하고 다음 행동 결정하기 | [tk-adhd](skills/tk-adhd/SKILL.md) |

### 산출물 라이브러리

Seed·인수인계·검증 근거는 현재 worktree의 `.tigerkit/`에 저장합니다. 기존 설치의 자료가 필요하면 [레거시 자료 이전과 복구](MIGRATION.md#worktree-state-migration)를 참고합니다.

새 독립 제작물과 Lab 실험은 `~/.tigerkit/artifacts/`에 보관하고 Open Artifacts 라이브러리에서 Page로 엽니다. Page 등록을 완료할 수 없으면 tk-artifacts가 실제 파일 경로와 실패 이유를 안내합니다. 기존 `index.html`은 원본 ZIP과 휴지통 관리에 사용할 수 있습니다. 관리 목록이 필요하면 `using tk-artifacts, 라이브러리 갱신`으로 재생성합니다. [등록 및 관리](skills/tk-artifacts/references/library.md)

### 대표 사용 예시

```text
using tk-scaffold, 기존 프로젝트에 오프라인 개발·검증 기반을 구성해 주세요.
using tk-develop, 검색 화면에 필터 기능을 추가해 주세요.
using tk-develop, 결제 버튼을 누르면 오류가 발생하는 원인만 조사해 주세요.
using tk-brainstorm, 사이드 프로젝트 후보를 비교하고 방향을 함께 정해 주세요.
using tk-brainstorm, 다음 분기 목표와 성과 마일스톤의 대안을 함께 검토해 주세요.
using tk-brainstorm, 사용자 프로필 설정의 작은 화면·키보드 흐름·시각 언어를 결정할 수 있게 비교해 주세요.
using tk-brainstorm, 두 가지 요금 규칙의 경계 입력을 순수 로직 시제품으로 비교해 주세요.
using tk-handoff, 현재 작업을 다음 세션에 인계해 주세요.
using tk-adhd, 지금 무슨 상황이고 제가 무엇을 해야 하나요?
```

### 사용자 공통 한국어 지침

터미널에서 `tk-sync --dry-run`으로 변경할 사용자 지침을 확인하고 `tk-sync`로 관리 영역을 갱신합니다. Claude Code는 사용자 `CLAUDE.md`의 관리 영역에서 `@TK.md`를 읽고, Codex는 활성 사용자 지침 파일의 관리 영역에서 정본 내용을 읽습니다. [호스트별 지침과 복구](scripts/tk_sync/usage.md#user-guidance)

### 세션 인수인계

현재 작업을 저장하려면 `using tk-handoff`, 다음 세션에서 이어가려면 `using tk-handoff, resume`을 요청하세요. 인계 파일은 worktree에 저장되므로 삭제 전에 필요한 파일을 보존하세요.

### 위임 모드

`tk-route`로 모델 대응표를 확인·추천합니다. `/tk-route compare`는 OpenAI, Anthropic, Google 모델의 지능과 작업당 벤치마크 비용을 인터랙티브 HTML로 비교합니다. `/tk-route set standard`로 현재 worktree의 위임 티어를 지정하고 `/tk-route unset`으로 지정을 해제합니다. [사용법](skills/tk-route/SKILL.md)을 참고하세요.

## 스킬 구성

`user`는 직접 호출하는 스킬, `hybrid`는 자연어 요청에서도 선택할 수 있는 스킬입니다.

### 개발·기획

| 스킬 | 호출 | 소유 범위 |
| --- | --- | --- |
| [tk-scaffold](skills/tk-scaffold/SKILL.md) | `hybrid` | 개발 기반의 초기화·도입·전환과 프로젝트별 전문 도구 구성을 담당합니다. |
| [tk-develop](skills/tk-develop/SKILL.md) | `hybrid` | 읽기 전용 오류 진단과 자연어 SWE 착수·구현을 담당하고 승인된 로컬 구현·검증을 진행합니다. |
| [tk-audit](skills/tk-audit/SKILL.md) | `hybrid` | 저장소의 기술적 문제와 제품 사용성 개선 기회를 읽기 전용으로 조사합니다. |
| [tk-verify](skills/tk-verify/SKILL.md) | `hybrid` | 브라우저와 데스크톱 앱의 실제 화면·동작·접근성을 검증하고 데모 근거를 캡처합니다. |
| [tk-docs](skills/tk-docs/SKILL.md) | `hybrid` | 프로젝트 문서와 탐색 경로, 저장소 용어, ADR과 트러블슈팅을 정리합니다. |
| [tk-merge-conflict](skills/tk-merge-conflict/SKILL.md) | `hybrid` | 활성 Git 충돌의 의도를 복원하고 해결합니다. |

### 검토·검증

| 스킬 | 호출 | 소유 범위 |
| --- | --- | --- |
| [tk-review](skills/tk-review/SKILL.md) | `hybrid` | 지정한 변경을 명세와 품질 기준으로 검토합니다. |
| [tk-qa-sheet](skills/tk-qa-sheet/SKILL.md) | `user` | 수동 점검을 기록하는 HTML 시트를 만듭니다. `--md`로 Markdown 시트를 받습니다. |

### PR 관리

| 스킬 | 호출 | 소유 범위 |
| --- | --- | --- |
| [tk-pr-open](skills/tk-pr-open/SKILL.md) | `hybrid` | 검증된 변경의 PR 발행을 준비하고 승인된 작업을 수행합니다. |
| [tk-pr-respond](skills/tk-pr-respond/SKILL.md) | `hybrid` | 한 PR의 리뷰와 지원 CI에 대응합니다. |
| [tk-pr-rebase](skills/tk-pr-rebase/SKILL.md) | `hybrid` | 지정 PR의 기준 브랜치 갱신과 `tk-pr-sweep`·`tk-pr-respond`의 승인된 작업 넘김을 처리합니다. |
| [tk-pr-sweep](skills/tk-pr-sweep/SKILL.md) | `user` | 여러 PR을 분류하고 승인된 유지보수를 처리합니다. |
| [tk-pr-media](skills/tk-pr-media/SKILL.md) | `hybrid` | PR에 로컬 이미지·GIF·영상을 올립니다. |

### 이해·연구·학습

채팅 설명과 답변에 맞춘 후속 설명은 `tk-writing`의 공통 기준을 사용합니다. 저장소 변경은 `tk-ask-repo`에서 비교 기준과 실제 동작을 확인합니다.

| 스킬 | 호출 | 소유 범위 |
| --- | --- | --- |
| [tk-ask-repo](skills/tk-ask-repo/SKILL.md) | `hybrid` | 저장소의 동작과 근거를 설명합니다. |
| [tk-explain](skills/tk-explain/SKILL.md) | `hybrid` | HTML 설명과 지식 도감을 제작해 Page로 등록합니다. |
| [tk-video](skills/tk-video/SKILL.md) | `hybrid` | Explainroo 설명 영상·모션·데모를 제작해 MP4와 전달용 HTML을 등록합니다. |
| [tk-artifacts](skills/tk-artifacts/SKILL.md) | `hybrid` | 완성된 산출물의 Open Artifacts 등록·조회·갱신과 전달을 맡습니다. |
| [tk-music](skills/tk-music/SKILL.md) | `hybrid` | 승인된 ACE-Step 로컬 실행기로 새 배경음악과 보컬곡을 합성하고 WAV 및 실행기·모델을 검증합니다. |
| [tk-sfx](skills/tk-sfx/SKILL.md) | `hybrid` | 전용 가상환경의 Earshot으로 효과음·폴리·반복 환경음·기본 세트를 CPU에서 만들고 WAV를 검증합니다. |
| [tk-research](skills/tk-research/SKILL.md) | `hybrid` | 근거를 조사하고 접근법을 비교합니다. |

### 대화·글쓰기

| 스킬 | 호출 | 소유 범위 |
| --- | --- | --- |
| [tk-brainstorm](skills/tk-brainstorm/SKILL.md) | `hybrid` | 프로젝트 방향과 제품 설계를 논의하고, 필요할 때 UI 배치와 독립 시제품을 비교합니다. |
| [tk-inquiry](skills/tk-inquiry/SKILL.md) | `hybrid` | 다른 담당자에게 보낼 질문 초안을 작성합니다. |
| [tk-adhd](skills/tk-adhd/SKILL.md) | `hybrid` | 현재 맥락을 복구하고 사용자·에이전트의 다음 행동을 구분하며 잘못된 판단도 읽기 전용으로 교정합니다. |
| [tk-rewrite](skills/tk-rewrite/SKILL.md) | `hybrid` | 기존 글을 요청에 맞춰 다듬습니다. `--mode check`로 글을 검수합니다. |

### 세션·환경 관리

| 스킬 | 호출 | 소유 범위 |
| --- | --- | --- |
| [tk-retro](skills/tk-retro/SKILL.md) | `hybrid` | 세션을 회고하고 개선안을 제안합니다. |
| [tk-compound](skills/tk-compound/SKILL.md) | `user` | 완료 PR에서 반복 문제와 예방책을 찾습니다. |
| [tk-handoff](skills/tk-handoff/SKILL.md) | `hybrid` | 세션의 인수인계 파일을 시간·주제별로 생성하고, 선택한 파일에서 작업을 재개합니다. |
| [tk-init](skills/tk-init/SKILL.md) | `hybrid` | TigerKit 초기 설정, 호스트와 설치 범위 확인, CLI 부트스트랩·복구를 돕습니다. |
| [tk-groom](skills/tk-groom/SKILL.md) | `hybrid` | 기존 스킬·규칙·메모리·훅·플러그인·런타임을 점검합니다. |
| [tk-wizard](skills/tk-wizard/SKILL.md) | `hybrid` | 설정·인증·이관을 대화나 일회성 Bash Wizard로 안내합니다. |

### 공용 역량

다른 스킬과 일반 세션에서도 모델이 선택할 수 있는 공용 역량입니다.

| 스킬 | 호출 | 소유 범위 |
| --- | --- | --- |
| [tk-image](skills/tk-image/SKILL.md) | `hybrid` | 실제 이미지 생성·편집, 게임 에셋·삽화 등 래스터 파일이 필요할 때 사용합니다. 외부 제작 스킬의 이미지 생성 요청에도 적용합니다. |
| [tk-tts](skills/tk-tts/SKILL.md) | `hybrid` | 텍스트에서 새 음성 파일을 만들기 전에 반드시 호출합니다. 산출물의 기본 TTS는 Supertonic 3 ONNX CPU/F2입니다. 현재 요청의 선택과 유효한 저장 선호를 우선합니다. |
| [tk-writing](skills/tk-writing/SKILL.md) | `hybrid` | 사람이 읽는 글을 작성·수정·검수할 때 명확한 글쓰기, 저작 품질 및 전달 기준을 적용합니다. 외부 스킬과 일반 대화에도 사용합니다. |
| [tk-questioning](skills/tk-questioning/SKILL.md) | `hybrid` | 사용자에게 명확화·결정·선택·확인·승인 또는 선행 조건을 질문할 때 호출합니다. 외부 스킬과 일반 대화의 질문 형식 및 검사에도 적용합니다. |
| [tk-delegation](skills/tk-delegation/SKILL.md) | `hybrid` | 다른 에이전트에 작업을 위임하거나 역할·능력 티어·독립 리뷰·재수정 반복을 결정할 때 사용합니다. 외부 스킬의 위임에도 적용합니다. |
| [tk-skill-vet](skills/tk-skill-vet/SKILL.md) | `hybrid` | 외부 에이전트 스킬·플러그인의 설치 전 또는 업데이트 후 안전성·설명 주장·공급망 위험을 읽기 전용으로 정적 검토할 때 사용합니다. |

### 콘텐츠 제작

다음 콘텐츠는 목적에 맞는 제작 스킬을 사용합니다.

`/tk-explain playground` 또는 `$tk-explain playground`로 설치본의 [Design System Playground](skills/tk-explain/references/design-system-playground.html)를 엽니다. 이 페이지에서 공용 HTML 컴포넌트와 전달 동작을 확인할 수 있습니다. 이전 `--playground`와 `template` 호출은 새 명령을 안내합니다.

| 형식 | 제작 예시 |
| --- | --- |
| 인포그래픽·카드뉴스 | 개념 설명, 지식 요약, SNS 캐러셀 |
| 삽화·표지·포스터 | 본문 그림, 기사 표지, 시각 포스터 |
| 다이어그램 | 흐름도, 시퀀스, 시스템 구조 |
| 만화 | 교육·지식 만화 |
| 슬라이드 | 이미지 기반 설명 자료 |
| 모션·영상 | 작동 원리 설명, 캐릭터 애니메이션, 데모 |
| 음성·문서·도감 | 내레이션, HTML 문서, 지식 도감 |

제작 목적과 필요한 편집성에 따라 코드 기반 렌더링 또는 이미지 생성 도구를 선택합니다. [제작 백엔드 목록](skills/tk-video/references/backend-selection.md)을 참고하세요.

## 참고

- [설치 마이그레이션](MIGRATION.md)
- [TigerKit 라이선스](LICENSE)

제3자 라이선스와 저작권 고지는 해당 스킬의 배포 파일에 포함합니다.
