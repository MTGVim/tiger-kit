<h1 align="center">
  <img src="assets/tigerkit.webp" alt="TigerKit" width="360">
</h1>

`Claude Code`, `Codex`, `Hermes Agent`에서 골라 쓰는 작고 조합 가능한 에이전트 스킬 모음입니다.

각 스킬은 필요한 작업에 맞게 선택하여 조합할 수 있습니다.

## 설치

TigerKit의 공식 실행 환경은 macOS와 Linux입니다. Windows에서는 Ubuntu 같은 WSL 배포판 안에서 에이전트와 TigerKit을 설치하고 실행합니다. 네이티브 Windows는 공식 지원 범위에서 제외합니다. [지원 범위와 T3 Code의 WSL 설정](docs/adr/0034-use-wsl-on-windows.md)

아래 명령은 확인 질문 없이 기본 심볼릭 링크 방식으로 TigerKit 스킬을 Codex, Claude Code, Hermes Agent에 전역 설치합니다. 사용하는 에이전트만 설치하려면 `-a` 뒤에 해당 이름만 남깁니다.

```bash
npx -y skills add MTGVim/tiger-kit -g -a codex claude-code hermes-agent --skill '*' -y
```

새 에이전트 세션에서 [`/tk-update`](skills/tk-update/SKILL.md)를 실행해 TigerKit을 갱신하고 공통 사용자 지침을 등록하거나 갱신합니다. uv로 설치한 `tiger-audio`도 함께 갱신합니다. 새 리비전의 TigerKit은 위 세 호스트에 추가합니다. 타사 전역 스킬과 Homebrew 등도 함께 갱신하려면 `/tk-update full`을 사용합니다. 터미널 명령은 `/tk-update alias`로 설정합니다. 이전 설치의 보관과 전환은 [이전 안내](MIGRATION.md#sync-handoff)를 참고하세요.

## 시작하기

스킬의 사용법은 `/tk-스킬이름 --help` 또는 `$tk-스킬이름 --help`로 확인할 수 있습니다. `-h`와 `help`도 같은 도움말을 표시합니다. 예를 들어 `/tk-audit axis bugs scope "결제 흐름"`은 원격 기본 브랜치에서 결제 흐름의 버그를 조사하고 다음 감사에 이어 쓸 장부를 갱신합니다. [공통 호출 규칙](skills/tk-writing/references/cli-arguments.md)

일반 작업은 목적에 맞는 스킬 하나로 시작합니다. 이후 필요한 리뷰, 검증 및 다른 스킬은 기존 작업 절차에 따라 조합합니다. 모든 호출 순서를 외울 필요는 없습니다.

**일반 모드에서는 사용자가 근무 중입니다.** 실무는 에이전트가 처리하고 중요한 판단은 추천안과 함께 상의합니다.

**`yolo`에서는 사용자가 휴가 중이고 업무를 전권 위임했습니다.** 에이전트가 맡은 범위의 중요한 판단까지 직접 내리고, 복귀 후 검토할 수 있게 근거와 결과를 남깁니다. [두 모드를 나눈 이유](docs/adr/0039-delegating-decisions-in-yolo-mode.md)

모든 스킬에서 이름 바로 뒤에 [`yolo`](skills/tk-writing/references/cli-arguments.md#yolo)를 붙여 사용합니다. 같은 작업에서 자동으로 호출되는 스킬도 이 방식을 이어받습니다. 기존 권한 안에서 스스로 되돌릴 수 있고 타인에게 영향이나 새 비용이 없는 설치·설정은 먼저 처리합니다. 추가 승인은 질문 도구로 한 번 요청하고 다른 일을 계속합니다. 끝까지 답이 없으면 해당 항목만 미처리로 남깁니다.

메인 세션이 [보고서](skills/tk-writing/references/cli-arguments.md#yolo-report) 한 부를 `.tigerkit/yolo/<session-id>/REPORT.md`에 남깁니다. 같은 세션에서 다른 스킬에 맡긴 `yolo` 요청도 이 파일에 이어 쓰고, 자동으로 호출한 하위 스킬의 결과는 해당 요청에 모읍니다. 완료한 일과 검증 근거, 중요한 판단, 환경 변경과 복구 방법, 문제 해결 과정과 남은 일을 확인할 수 있습니다. 읽기 전용 작업처럼 파일을 쓸 수 없으면 같은 내용을 결과로 전달합니다.

```text
/tk-video yolo 개기일식이 생기는 원리를 한국어 내레이션과 함께 보여 줘
/tk-brainstorm yolo 첫 방문자가 바로 체험할 수 있는 가입 흐름을 제안해 줘
/tk-pr-sweep yolo
```

영상의 구성과 화자는 기존 선호와 요청을 바탕으로 정합니다. 브레인스토밍에서는 대안을 비교해 방향을 정하고 가정과 위험을 남깁니다. PR 정리 중 로그인이 필요한 PR이 있으면 다른 PR부터 처리합니다. `yolo`만으로 새 원격 쓰기 권한이 생기지는 않습니다. 직접 `/tk-develop yolo <구현 요청>`으로 맡긴 경우에만 새 작업 브랜치와 Draft PR 하나까지 발행합니다.

| 하고 싶은 일 | 권장 시작 스킬 |
| --- | --- |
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
| 완성한 자료의 Page 등록·조회와 고아 항목 정리 | [tk-artifacts](skills/tk-artifacts/SKILL.md) |
| 새 음성·배경음악·효과음 생성과 WAV 검증 | [tk-audio](skills/tk-audio/SKILL.md) |
| 웹·데스크톱 앱 확인 | [tk-verify](skills/tk-verify/SKILL.md) |
| 현재 작업을 파일로 인계하거나 재개 | [tk-handoff](skills/tk-handoff/SKILL.md) |
| 현재 상황을 복구하고 다음 행동 결정하기 | [tk-adhd](skills/tk-adhd/SKILL.md) |

### 산출물 라이브러리

Seed·인수인계·검증 근거는 현재 worktree의 `.tigerkit/`에 저장합니다. 기존 설치의 자료가 필요하면 [레거시 자료 이전과 복구](MIGRATION.md#worktree-state-migration)를 참고합니다.

새 독립 제작물과 Lab 실험은 작업공간의 `.tigerkit/artifacts/<제목>/`에 보관합니다. 미디어 공유본은 이미지·영상·자막을 내장한 HTML로 전달합니다. 개인 라이브러리 등록을 요청하면 Open Artifacts에서 Page로 엽니다. Page 등록을 완료할 수 없으면 tk-artifacts가 실제 파일 경로와 실패 이유를 안내합니다. 기존 `index.html`은 원본 ZIP과 휴지통 관리에 사용할 수 있습니다. 고아 항목을 확인하려면 `/tk-artifacts gc`를 실행합니다. 관리 목록이 필요하면 `using tk-artifacts, 라이브러리 갱신`으로 재생성합니다. [등록 및 관리](skills/tk-artifacts/references/library.md)

### 대표 사용 예시

```text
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

[`/tk-update`](skills/tk-update/SKILL.md#사용자-공통-지침)와 `/tk-update full`은 공통 사용자 지침을 처음 등록하고 이후 갱신합니다. Claude Code는 `CLAUDE.md`에서 `@TK.md`를 읽고, Codex는 활성 사용자 지침 파일에서, Hermes는 초기화된 로컬 프로필의 `SOUL.md`에서 읽습니다. 바뀌는 기존 파일은 백업합니다.

위임 규칙과 티어 프로필을 설정하거나 갱신할 때는 [`/tk-route recommend`](skills/tk-route/SKILL.md#호스트-설정-적용)의 호스트 적용 절차를 사용합니다.

### 위임 모델 비교하기

`/tk-route recommend`는 🔵 OpenAI, 🟠 Anthropic, 🟣 Google의 티어별 추천을 한 표에 보여 줍니다. Visual은 다른 후보가 있을 때만 바로 아래에 `↳ 대안 모델`을 표시합니다. ✅는 이 환경에서 연결을 확인한 공급사입니다. 🛠️ Standard는 구현과 리뷰, 🧠 Top은 설계와 연구, 🎨 Visual은 시각 작업을 맡습니다. ⚡ Light는 설정이 다르거나 비어 있을 때만 표시합니다. 공개 후보를 비교한 뒤 연결된 환경에서 승인한 항목만 변경합니다.

### 모션·이미지·영상 담당 모델 고르기

`/tk-route recommend`에 “Visual만 추천해 주세요”라고 요청하세요. 회사별 상위 두 모델의 Low·Medium·High를 비교해 우선 추천과 대안을 보여 줍니다. 모델마다 지능 상승폭과 추가 비용으로 한 설정씩 고릅니다. 비용과 지능을 함께 비교해 한쪽이 확실히 앞서면 그 모델을 추천합니다. 그 외에는 공식 출시일을 모두 확인하면 최근 모델을 우선합니다. 같은 요청으로 짧은 장면이나 이미지 한 장을 각각 만들어 보고 완성도와 실제 비용을 비교해 보세요.

한 설정을 골라 적용하면 `tk-video`와 `tk-image` 등에서 기획·제작·시각 검증을 위임할 때 사용합니다. 미설정이면 기존 Top을 사용합니다. `/tk-route set visual`은 현재 worktree에서 모든 위임을 Visual로 고정할 때만 사용하세요.

### 캐릭터와 만화 만들기

`/tk-char 엘프 소라의 세 방향 시트를 만들어 줘`로 시작하세요. 캐릭터 작업실에서 표정과 옷, 소품을 바꾸고 SVG나 대본 코드를 저장할 수 있습니다.

`/tk-comics 토비와 라미가 지각한 이유를 네 컷으로 그려 줘`로 대본부터 렌더링까지 맡기거나 `/tk-comics 갤러리를 만들어 줘`로 예시 일곱 편과 에셋을 살펴보세요. 만화에는 캐릭터 스킬이, PR 만화에는 두 스킬이 함께 필요합니다. [설계 결정과 원본 그림](docs/adr/0037-comics-and-character-engines.md)

### PR 변경을 만화로 설명하기

현재 변경을 만화로 보려면 `/tk-pr-comics`를 실행하세요. 이미 열린 PR이나 연결된 이슈는 `/tk-pr-comics MTGVim/tiger-kit#583`처럼 지정합니다. 변경 전후와 리뷰 순서를 설명하는 만화와 브라우저 미리보기를 만듭니다. 일반 PR은 발행 준비 중에 필요한 만화를 만들고 첨부 범위까지 한 번에 승인받습니다. `tk-develop yolo`는 검수한 만화를 Draft에 포함합니다.

일반 만화와 PR 만화는 Python 3.10 이상과 rsvg-convert로 그립니다. cwebp가 있으면 무손실 WebP를 기본으로 전달하고, 없으면 PNG를 전달합니다. 편집용 SVG도 남깁니다. Node.js가 있으면 손그림 효과를 더합니다. [캐릭터](skills/tk-char/references/characters.md)와 [말풍선·글꼴·Rough.js](skills/tk-comics/NOTICE.md)는 패키지에 들어 있어 npm 설치나 외부 이미지 서비스가 필요 없습니다. 로컬 변경은 Git으로 읽고 원격 자료를 가져올 때는 GitHub 연결이 필요합니다.

### 세션 인수인계

현재 작업을 저장하려면 `using tk-handoff`, 다음 세션에서 이어가려면 `using tk-handoff, resume`을 요청하세요. 인계 파일은 worktree에 저장되므로 삭제 전에 필요한 파일을 보존하세요.

### 위임 모드

`tk-route`로 모델 대응표를 확인·추천합니다. `/tk-route compare`는 OpenAI, Anthropic, Google 모델의 지능과 작업당 벤치마크 비용을 인터랙티브 HTML로 비교합니다. `/tk-route set standard`로 현재 worktree의 위임 티어를 지정하고 `/tk-route unset`으로 지정을 해제합니다. [사용법](skills/tk-route/SKILL.md)을 참고하세요.

## 스킬 구성

`user`는 직접 호출하는 스킬, `hybrid`는 자연어 요청에서도 선택할 수 있는 스킬입니다.

### 개발·기획

| 스킬 | 호출 | 소유 범위 |
| --- | --- | --- |
| [tk-develop](skills/tk-develop/SKILL.md) | `hybrid` | 오류를 진단하고 요청한 기능을 구현합니다. `/tk-develop yolo <구현 요청>`은 새 작업 브랜치를 올리고 검증 근거와 만화를 담은 Draft PR 하나를 엽니다. T3 Code에서는 발행 확인 후 해당 스레드의 정리를 요청합니다. |
| [tk-audit](skills/tk-audit/SKILL.md) | `hybrid` | 버그·보안·성능·구조·테스트·제품 중 여러 축을 골라 한 라운드씩 이어 가거나 전체를 탐색합니다. `/tk-audit show`로 현황과 티켓 후보를 보고, `/tk-audit show pending repo admin axis bugs`로 검증 대기를 조회합니다. |
| [tk-verify](skills/tk-verify/SKILL.md) | `hybrid` | 브라우저와 데스크톱 앱의 실제 화면·동작·접근성을 검증하고 데모 근거를 캡처합니다. |
| [tk-docs](skills/tk-docs/SKILL.md) | `hybrid` | 프로젝트 문서와 탐색 경로, 저장소 용어, ADR과 트러블슈팅을 정리합니다. |
| [tk-merge-conflict](skills/tk-merge-conflict/SKILL.md) | `hybrid` | 활성 Git 충돌의 의도를 복원하고 해결합니다. |

### 검토·검증

| 스킬 | 호출 | 소유 범위 |
| --- | --- | --- |
| [tk-review](skills/tk-review/SKILL.md) | `hybrid` | 지정한 변경을 명세와 품질 기준으로 검토합니다. |

### PR 관리

| 스킬 | 호출 | 소유 범위 |
| --- | --- | --- |
| [tk-pr-open](skills/tk-pr-open/SKILL.md) | `hybrid` | 검증된 변경의 PR 발행을 준비하고 승인된 작업을 수행합니다. |
| [tk-pr-respond](skills/tk-pr-respond/SKILL.md) | `hybrid` | 한 PR의 리뷰와 지원 CI에 대응합니다. |
| [tk-pr-rebase](skills/tk-pr-rebase/SKILL.md) | `hybrid` | 지정 PR의 기준 브랜치 갱신과 `tk-pr-sweep`·`tk-pr-respond`의 승인된 작업 넘김을 처리합니다. |
| [tk-pr-sweep](skills/tk-pr-sweep/SKILL.md) | `user` | 여러 PR을 분류하고 승인된 유지보수를 처리합니다. Draft에 남은 브라우저 검증은 PR별로 이어갑니다. |
| [tk-pr-comics](skills/tk-pr-comics/SKILL.md) | `hybrid` | 현재 변경이나 PR을 리뷰어용 만화로 만듭니다. |
| [tk-pr-media](skills/tk-pr-media/SKILL.md) | `hybrid` | PR에 로컬 이미지·GIF·영상을 올립니다. |

### 이해·연구·학습

채팅 설명과 답변에 맞춘 후속 설명은 `tk-writing`의 공통 기준을 사용합니다. 저장소 변경은 `tk-ask-repo`에서 비교 기준과 실제 동작을 확인합니다.

| 스킬 | 호출 | 소유 범위 |
| --- | --- | --- |
| [tk-ask-repo](skills/tk-ask-repo/SKILL.md) | `hybrid` | 저장소의 동작과 근거를 설명합니다. |
| [tk-explain](skills/tk-explain/SKILL.md) | `hybrid` | HTML 설명과 지식 도감을 제작해 Page로 등록합니다. |
| [tk-char](skills/tk-char/SKILL.md) | `hybrid` | 캐릭터를 만들고 표정·동작·코디를 조합해 SVG와 시트로 내보냅니다. |
| [tk-comics](skills/tk-comics/SKILL.md) | `hybrid` | 대본과 연출을 정해 4컷 만화, 세로 웹툰과 개념 설명 만화를 만듭니다. |
| [tk-video](skills/tk-video/SKILL.md) | `hybrid` | ExplainRoo와 Three.js로 2D·3D 영상을 만들거나 녹화를 조립해 MP4와 전달용 HTML을 등록합니다. |
| [tk-artifacts](skills/tk-artifacts/SKILL.md) | `hybrid` | 완성된 산출물의 Open Artifacts 등록·조회·갱신·전달과 고아 항목 정리를 맡습니다. |
| [tk-audio](skills/tk-audio/SKILL.md) | `hybrid` | 새 음성·음악·효과음을 만들고 검증한 WAV와 제작에 필요한 기록을 전달합니다. |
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
| [tk-update](skills/tk-update/SKILL.md) | `hybrid` | TigerKit 스킬을 설치·갱신하고, 선택하면 사용자 도구도 갱신합니다. |
| [tk-groom](skills/tk-groom/SKILL.md) | `hybrid` | 기존 스킬·규칙·메모리·훅·플러그인·런타임을 점검합니다. |
| [tk-wizard](skills/tk-wizard/SKILL.md) | `hybrid` | 설정·인증·이관을 대화나 일회성 Bash Wizard로 안내합니다. |

### 공용 역량

다른 스킬과 일반 세션에서도 모델이 선택할 수 있는 공용 역량입니다.

| 스킬 | 호출 | 소유 범위 |
| --- | --- | --- |
| [tk-image](skills/tk-image/SKILL.md) | `hybrid` | 실제 이미지 생성·편집, 게임 에셋·삽화 등 래스터 파일이 필요할 때 사용합니다. 외부 제작 스킬의 이미지 생성 요청에도 적용합니다. |
| [tk-writing](skills/tk-writing/SKILL.md) | `hybrid` | 사람이 읽는 글을 작성·수정·검수할 때 명확한 글쓰기, 저작 품질 및 전달 기준을 적용합니다. 외부 스킬과 일반 대화에도 사용합니다. |
| [tk-questioning](skills/tk-questioning/SKILL.md) | `hybrid` | 사용자의 결정이나 승인이 필요한지 판단하고, 필요한 질문만 호스트의 질문 도구로 하나씩 묻습니다. 일반 대화와 외부 스킬에도 적용합니다. |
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

새 모션은 `/tk-video`에서 2D와 3D를 함께 지원합니다. 녹화 조립과 편집이 필요할 때는 [영상 제작 경로](skills/tk-video/references/backend-selection.md)를 참고하세요.

## 참고

- [설치 마이그레이션](MIGRATION.md)
- [TigerKit 라이선스](LICENSE)

제3자 라이선스와 저작권 고지는 해당 스킬의 배포 파일에 포함합니다.
