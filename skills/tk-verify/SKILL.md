---
name: tk-verify
description: "웹과 데스크톱 앱의 실제 화면·동작·접근성을 검증하거나 승인된 데모 근거를 캡처합니다. 웹의 headless 세션과 데스크톱의 실제 창에서 기준에 맞는 제공자를 사용합니다."
disable-model-invocation: false
argument-hint: "[yolo] [<대상과 검증 요청>]"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: adapted
---

직접 호출하거나 상위 작업에서 `yolo`를 이어받으면 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-verify [yolo] [<대상과 검증 요청>]
```

- `yolo` · 허용된 환경에서 가능한 검증을 끝내고 실패와 미검증을 구분합니다. [공통 실행 기준](../tk-writing/references/cli-arguments.md#yolo)을 적용합니다.

```text
/tk-verify https://example.com의 모바일 메뉴를 검증해 줘
/tk-verify 앱 설정 창에서 테마 전환 데모를 캡처해 줘
```

승인된 화면·동작을 확인하고 데모 근거를 캡처합니다. 제품 수정은 tk-develop이 담당합니다.

# 웹·데스크톱 검증

검증할 대상, 빌드·환경과 기준, 현재 승인된 동작을 확인합니다. 요청이나 부모의 인계에서 확인한 사실과 승인을 재사용합니다.

검증 도구가 빠져 있으면 [외부 도구 준비](../tk-skill-vet/references/external-tools.md)에 따라 설치 가능한 범위와 현재 가능한 대안을 확인합니다.

- URL·DOM·네트워크·웹 렌더링은 [브라우저 검증](references/browser/workflow.md)을 읽습니다. 기본 제공자는 Playwright CLI이며 headless로 확인합니다.
- 실제 창·메뉴·네이티브 대화상자와 접근성 상호작용은 [데스크톱 검증](references/desktop/workflow.md)을 읽습니다. Electron의 웹 렌더링과 네이티브 창을 모두 확인해야 하면 기준별 모듈을 선택합니다.
- 데모 캡처만 요청되면 해당 모듈의 미디어 수집 단계와 권한·정리·실제 시간 근거 계약을 적용합니다. 편집·내레이션·완성 미디어 검사는 [tk-video](../tk-video/SKILL.md)에 인계합니다. 제품 판정이 필요한 경우 각 기준을 별도의 런타임 근거에 연결합니다.

명령 예시의 모듈 경로는 해당 workflow.md가 있는 디렉터리입니다. 제공자를 사용하기 전에 해당 실행 모듈의 환경·인증·근거와 정리 절차를 적용합니다. 사용자 결정이나 승인을 물어야 할 때는 먼저 [공통 질문 정본](../tk-questioning/references/questions.md)을 읽습니다. 필수 참조의 설치 경로나 소유자가 확인되지 않으면 해당 검사를 중단하고 `/tk-update`를 안내합니다.
