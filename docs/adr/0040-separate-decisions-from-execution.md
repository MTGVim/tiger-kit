# ADR 0040 · 미결 사항을 남기고 준비된 범위부터 실행한다

상태 · 2026-12-15 채택. [ADR 0039](0039-delegating-decisions-in-yolo-mode.md)를 대체하고 [ADR 0035](0035-outcome-driven-autonomy-and-verification.md)의 목표와 권한 안에서 실행하는 원칙을 유지합니다.

## 배경

사용자는 기획에 예외 처리 규칙이 빠지거나 연동할 API가 아직 없는 일을 자주 겪습니다. 티켓을 먼저 발급해 논의를 이어가기도 하고, 사람이 남긴 PR 코멘트는 직접 검토해 대응 방향을 정하기를 원합니다.

기존 `yolo`는 한 단어로 중요한 판단을 위임하고, 직접 요청한 개발에서는 새 브랜치와 Draft PR 발행까지 허용했습니다. 자리를 비운다는 사실만으로 할인 정책을 정할 수는 없습니다. 반대로 정책 하나가 미정이어도 독립적인 쿠폰 목록 조회는 구현하고 검증할 수 있습니다. 어느 부분이 그 결정에 의존하는지 구분해야 합니다.

## 결정

1. **기획의 종료점은 요청한 목적에 따라 정합니다.** [tk-brainstorm](../../skills/tk-brainstorm/SKILL.md#completion)은 아이디어 비교, 방향 합의, 티켓 초안까지 요청한 깊이로 대화에서 정리합니다. 선행 결정 때문에 보류한 질문과 아직 구체화하기 어려운 영역을 구분합니다. 티켓에 미결 사항과 영향을 받는 범위를 남길 수 있습니다. 파일 작성, 실제 발급과 구현은 각각 맡긴 범위에서 진행합니다.
2. **구현 준비는 작업별로 판단합니다.** [tk-develop](../../skills/tk-develop/references/preparation.md#understanding-readiness)은 단독 호출에서도 요구사항과 API, 선행 작업, 검증 조건을 조사합니다. 이미 정한 선택과 승인은 재사용합니다. 결과를 바꾸는 미결 정책은 사용자와 정하고, 그 답에 의존하지 않는 승인된 작업은 계속합니다. 구현 도중 전제가 깨지면 같은 기준으로 다시 판단합니다. 필수 테스트, 런타임 검증과 독립 리뷰는 유지합니다.
3. **사람이 남긴 리뷰의 대응 방향은 사용자가 정합니다.** [단일 PR 대응](../../skills/tk-pr-respond/references/comment-authorship.md)과 [여러 PR 처리](../../skills/tk-pr-sweep/SKILL.md#briefing-layout)에 같은 기준을 적용합니다. 사람의 지적은 사용자가 원문과 권장안을 보고 결정합니다. 봇의 지적은 코드와 테스트로 확인합니다. 작성자가 불분명하면 사람의 기준을 적용합니다. 로컬 수정, 정확한 답글과 원격 쓰기의 승인 범위를 구분합니다.
4. **결과는 기존 보고에 남깁니다.** 실제로 내린 중요한 결정, 기획과 구현의 차이, 추가로 발견한 문제, 검증 한계와 재개 조건을 해당 결과에 연결합니다. 일부만 끝났다면 그 범위를 밝히고 미해결 스레드는 열어 둡니다.

## 폐기와 호환성

36개 스킬의 `yolo` 접두어와 상속, 전용 비동기 온콜, 설치·설정 변경의 특별 승인, 세션 보고서 생성과 `yolo-report` 명령을 폐기합니다. 이전 접두어로 호출하면 현재 사용법을 안내하고 종료합니다. 기존 `.tigerkit/yolo/` 자료는 그대로 보존합니다. 과거 기록과 호출 예시는 실행 권한이 없습니다. 새 `afk` 옵션도 추가하지 않습니다.

새 Draft PR은 사용자가 명시적으로 요청할 때 [기존 PR 발행 절차](../../skills/tk-pr-open/SKILL.md)로 처리합니다. 브라우저 검증을 미루고 발행하는 예외와 무조건 만화를 첨부하는 조건은 폐기합니다. 이미 열린 Draft의 검증 대기는 [기존 PR별 후속 검증](../../skills/tk-pr-sweep/references/browser-follow-up.md)에서 이어갈 수 있습니다.

## 대안과 근거

2026-12-15에 확인한 원문을 기준으로 판단했습니다. 도구의 실행 속도나 성공률을 비교한 결과는 아닙니다.

- **유지(keep)** · [Superpowers의 질문 기준](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/brainstorming/SKILL.md)처럼 조사할 수 있는 사실을 먼저 확인하고 사용자의 답이 결과를 바꿀 때 묻습니다.
- **조정(adapt)** · Matt Pocock의 [Wayfinder](https://github.com/mattpocock/skills/blob/665a2d04a818b88e57e5f535f958794134857c25/skills/engineering/wayfinder/SKILL.md)에서 결정의 선후 관계를, [Triage](https://github.com/mattpocock/skills/blob/665a2d04a818b88e57e5f535f958794134857c25/skills/engineering/triage/SKILL.md)와 [Implement](https://github.com/mattpocock/skills/blob/665a2d04a818b88e57e5f535f958794134857c25/skills/engineering/implement/SKILL.md)에서 구현 준비와 실행의 구분을 가져옵니다. [Ralph의 인계 방식](https://github.com/mattpocock/ai-hero-cli/blob/2978c525c8ee17e26f45304e64e656af15f36dd4/ralph/prompt.md)은 사용자에게 전달하는 기존 결과 보고에 적용합니다.
- **조정(adapt)** · Addy Osmani의 [계약 우선 개발](https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/incremental-implementation/SKILL.md)과 [계획을 합의한 뒤 연속 실행하는 방식](https://github.com/addyosmani/agent-skills/blob/57d90c8b288b6d87787e6451f24af6e095ef4488/.claude/commands/build.md)을 적용합니다. 대화와 기존 자료로 충분하면 명세 파일이나 별도 계획 승인을 요구하지 않습니다.
- **제외(omit)** · 별도 Wayfinder 스킬, 티켓 그래프와 필수 라벨, 자동 발급·종료, 상주 실행기는 도입하지 않습니다. 기획은 기존 대화에서 다루고 오류 진단과 구현 준비까지 담당하는 `tk-develop`의 이름과 진입점을 유지합니다.

## 비용과 재검토 조건

작은 변경에도 장부를 유지하는 비용은 줄지만, 여러 세션에 걸친 미결 사항은 대화만으로 복원하기 어려울 수 있습니다. 기존 티켓이나 요청한 설계 문서로도 같은 결정을 반복하거나 누락해 재작업이 생긴다면, 어떤 근거가 전달되지 않았는지 확인한 뒤 지속 기록의 필요성을 다시 검토합니다.
