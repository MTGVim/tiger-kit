# 질문 기준의 출처와 적용 판단

2026-12-14 · 질문 반복과 로컬 승인 줄이기

- **adapt** · 같은 [Superpowers 판본의 대화 기준](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/brainstorming/SKILL.md#the-conversation)을 제작과 설정에도 적용합니다. 근거 있는 가역적 세부 사항은 직접 정하고, 브레인스토밍의 목적과 우선순위처럼 사용자의 답에 따라 결과가 달라지는 결정은 남깁니다. 같은 실행에 필요한 권한을 한 번 확인하되 선택적 설정 변경이나 발행까지 허용하지 않습니다.

- **keep** · [Superpowers의 대화 원칙](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/brainstorming/SKILL.md#the-conversation)처럼 요청과 프로젝트에서 확인할 수 있는 사실을 먼저 조사합니다. 결과를 바꾸지 않는 진행 방법은 근거와 함께 알립니다.
- **adapt** · GSD의 자유 응답 처리([제보 판본](https://github.com/gsd-build/get-shit-done/blob/b0e5717e1ab805e8105b5ead391396d433335f05/get-shit-done/references/questioning.md), [확인한 최신 판본](https://github.com/gsd-build/get-shit-done/blob/bdcaab2c752d9a33a1a1ca9acf3a3c81fb991815/get-shit-done/references/questioning.md))를 되묻기와 새 지시에도 적용합니다. TigerKit에서는 그대로 남은 결정만 한 줄로 알립니다.
- **adapt** · gstack의 `never-ask`는 사용자가 지정한 질문에 추천을 적용하고 되돌리기 어려운 행동은 다시 확인합니다([제보 판본](https://github.com/garrytan/gstack/blob/f4fd7b362d6916762c56b7d687a7d3680f6a3876/plan-tune/SKILL.md), [확인한 최신 판본](https://github.com/garrytan/gstack/blob/6bcdf07b377de1a4a51e62b1bc225b0d377a8701/plan-tune/SKILL.md)). TigerKit에서는 요청이 허용한 가역적 작업에 한해 근거 있는 방법을 직접 정합니다.
- **adapt** · [Superpowers의 대화 원칙](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/brainstorming/SKILL.md#the-conversation)에서 한 번에 한 질문을 적용합니다. 사용자 요청에 따라 호스트의 전용 도구를 사용하고, 답을 받을 때마다 지금 답할 수 있는 결정을 다시 고릅니다.
- **omit** · 채팅 번호 질문과 일괄 선택, 매번 검사기를 실행하는 절차와 사용자별 자동 응답 설정은 제외합니다. 예전 채팅 검사기는 이전 형식의 회귀 확인용으로만 보존합니다. 제보의 세션 통계는 독립적으로 재집계하지 않았습니다.

[현재 질문 기준](questions.md)

## 추천안 순서

- **keep** · [Superpowers의 대화 원칙](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/brainstorming/SKILL.md#the-conversation)에 따라 후보의 차이와 추천 근거를 함께 설명합니다.
- **adapt** · [같은 판본의 시각 자료 예시](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/brainstorming/visual-companion.md)는 A와 B를 표시합니다. TigerKit에서는 추천을 먼저 정한 뒤 추천안이 A가 되도록 정렬하고 질문 도구와 시제품에 같은 순서를 씁니다.
- **omit** · 브라우저 선택 이벤트를 답변으로 수집하는 방식은 제외합니다. 답변은 기존 질문 도구로 받습니다.

## 이전 판본의 적용 기록

2026-12-14 · 채팅 질문에서 추천안 일괄 선택

- **keep** · 질문 번호별 답변과 별도 승인 형식을 유지합니다.
- **adapt** · [Superpowers writing-skills, `522986dabe61efd8bee711a6ffe30df679cf6195`](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/writing-skills/SKILL.md)의 조건부 지침과 출력 예시 원칙을 적용합니다. `aa`의 의미는 TigerKit에서 정합니다.
- **omit** · 채팅 안내 형식은 기존 검사기로 확인하고 사용자 답변은 이 지침에 따라 해석합니다.

2026-12-11 · 채팅 질문의 추천 위치와 승인 형식

- **keep** · 기존 질문 라운드와 별도의 승인 절차를 유지합니다.
- **adapt** · [Superpowers writing-skills, `22f0b463e7a5e579904dd6211a520321035526f7`](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/writing-skills/SKILL.md)의 출력 예시와 검사 원칙을 추천·승인 예시 및 기존 검사기의 회귀 사례에 적용합니다. 채팅 형식은 TigerKit에서 정합니다.
- **omit** · 새 평가 도구의 역할은 기존 검사기의 selftest가 맡습니다.

2026-11-17: [#514](https://github.com/MTGVim/tiger-kit/pull/514)의 변경은 단순 길이 또는 추측만으로 도구를 피하지 않도록 한 것입니다. 실제 사용자 지속 지침과 구조 보존에 필요한 예외는 이 목적과 양립합니다.

2026-11-02에 다음 정본을 확인했습니다. 도구 계약이 달라지면 현재 호스트의 설명·스키마를 다시 확인합니다.

- **keep:** [`mattpocock/skills`의 grilling, `8497ce434abe59d36dc159ef47d46b4f84912c4f`](https://github.com/mattpocock/skills/blob/8497ce434abe59d36dc159ef47d46b4f84912c4f/skills/productivity/grilling/SKILL.md)의 선행 조건별 질문 집합, 번호·추천, 사실 조사와 결정의 구분을 유지합니다.
- **adapt:** 포콕식 질문은 채팅 형식으로 유지하고 호스트의 필수 절차를 보존합니다. [Superpowers writing-skills, `2ce8aa15d05bd57213e6f746f953aafb7ded7a8b`](https://github.com/obra/superpowers/blob/2ce8aa15d05bd57213e6f746f953aafb7ded7a8b/skills/writing-skills/SKILL.md)의 조건별 참조 진입과 실제 출력 확인을 적용합니다.
- **omit:** 필수 하위 에이전트·실행 framework, 일반 업무에 새 상호 이해 확인 관문을 추가하는 동작과 상시 eval 모음은 도입하지 않습니다. `tk-brainstorm` 고유의 확인 관문은 유지합니다.
- 도구명·제약: [Claude Code 공식 사용자 입력 문서](https://code.claude.com/docs/en/agent-sdk/user-input), [Codex Default 계약, `a09812981de703f18f38015cd5d500ab373f616c`](https://github.com/openai/codex/blob/a09812981de703f18f38015cd5d500ab373f616c/codex-rs/collaboration-mode-templates/templates/default.md), [Codex 입력 처리](https://github.com/openai/codex/blob/a09812981de703f18f38015cd5d500ab373f616c/codex-rs/core/src/tools/handlers/request_user_input.rs), [Hermes 도구](https://hermes-agent.nousresearch.com/docs/reference/tools-reference), [Hermes 배포별 도구](https://hermes-agent.nousresearch.com/docs/reference/toolsets-reference)를 확인했습니다. 실제 세 호스트에서의 UI 호출 검증은 수행하지 않았습니다.

원본 MIT 고지는 호출 패키지의 `THIRD_PARTY_NOTICES.txt`에 있습니다.
