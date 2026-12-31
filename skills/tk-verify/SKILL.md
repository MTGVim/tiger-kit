---
name: tk-verify
description: "웹과 데스크톱 앱의 실제 화면·동작·접근성이 기준에 맞는지 판정하고 근거를 보고하거나, 승인된 데모 근거를 캡처합니다. 구현한 화면의 검증과 변경 전후 비교에 사용합니다. 판정 없이 앱을 조작하는 일은 tk-computer-use, 웹 페이지를 열어 조작하거나 파일을 받는 일은 tk-browser-use가 맡습니다."
disable-model-invocation: false
argument-hint: "[<대상과 검증 요청>]"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: adapted
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-verify [<대상과 검증 요청>]
```

```text
/tk-verify https://example.com의 모바일 메뉴를 검증해 줘
/tk-verify 앱 설정 창에서 테마 전환 데모를 캡처해 줘
```

승인된 화면·동작을 기준별로 판정하고 데모 근거를 캡처합니다. 앱과 창의 조작은 [tk-computer-use](../tk-computer-use/SKILL.md), 브라우저 조작은 [tk-browser-use](../tk-browser-use/SKILL.md)의 절차를 읽고 따릅니다. 제품 수정은 tk-develop이 담당합니다.

# 웹·데스크톱 검증

검증할 대상, 빌드·환경과 기준, 현재 승인된 동작을 확인합니다. 요청이나 부모의 인계에서 확인한 사실과 승인을 재사용합니다.

쓸 도구의 이름으로 [프로젝트 시험 버전](../tk-skill-vet/references/external-tools.md#new-versions)을 확인합니다(`check_backends.py "Playwright CLI"` 또는 `"Cua Driver"`). 검증 도구가 빠져 있으면 [외부 도구 준비](../tk-skill-vet/references/external-tools.md)에 따라 설치 가능한 범위와 현재 가능한 대안을 확인합니다.

- URL·DOM·네트워크·웹 렌더링은 [브라우저 검증](references/browser/workflow.md)을 읽습니다. 기본 제공자는 Playwright CLI이며 headless로 확인합니다. 사용자의 로그인된 브라우저는 검증에 쓰지 않습니다.
- 실제 창·메뉴·네이티브 대화상자와 접근성 상호작용은 [데스크톱 검증](references/desktop/workflow.md)을 읽습니다. Electron의 웹 렌더링과 네이티브 창을 모두 확인해야 하면 기준별 모듈을 선택합니다.
- 데모 캡처만 요청되면 해당 모듈의 미디어 수집 단계와 권한·정리·실제 시간 근거 계약을 적용합니다. 편집·내레이션·완성 미디어 검사는 [tk-video](../tk-video/SKILL.md)에 인계합니다. 제품 판정이 필요한 경우 각 기준을 별도의 런타임 근거에 연결합니다.

명령 예시의 모듈 경로는 해당 workflow.md가 있는 디렉터리입니다. 제공자를 사용하기 전에 해당 실행 모듈의 환경·인증·근거와 정리 절차를 적용합니다. 사용자 결정이나 승인을 물어야 할 때는 먼저 [공통 질문 정본](../tk-questioning/references/questions.md)을 읽습니다. 필수 참조의 설치 경로나 소유자가 확인되지 않으면 해당 검사를 중단하고 `/tk-update`를 안내합니다.

사용자에게 보내는 마지막 응답은 [종결 카드](../tk-writing/references/delivery.md#closure-card)로 시작합니다. 제목은 모든 기준이 `Pass`면 `🧪 검증 통과, 기준 N개를 확인했습니다`, 확인하지 못한 기준 없이 `Fail`만 있으면 `🧪 검증 끝, 맞지 않는 기준 N개`, `Blocked`나 `Unverifiable`이 있으면 `⚠️ 기준 N개 중 M개를 확인하지 못했습니다`이고 `Fail`도 있으면 뒤에 `, 맞지 않는 기준 K개`를 붙입니다. 캡처만 맡았으면 `🧪 화면을 캡처했습니다`로 씁니다. 결과물에는 맞지 않는 기준을 먼저 쓰고 근거 파일을 연결합니다. 진행 줄은 생략합니다. 모듈이 정한 `Status: <token>`과 나머지 보고는 카드 아래에 둡니다.
