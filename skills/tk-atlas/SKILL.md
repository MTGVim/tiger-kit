---
name: tk-atlas
description: "[user/auto] 여러 기술 개념, UI 패턴 또는 비교 항목을 독립 반복 모션과 순차 설명이 있는 한 장의 인터랙티브 지식 도감으로 제작해 달라는 요청에 사용합니다. 일반 설명, 만화, 순차 영상에는 해당 스킬을 사용합니다."
disable-model-invocation: false
argument-hint: "[topic or source] [theme name] [layout name] [lang code]"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: original
---
<!-- tigerkit:universal-authoring-gate -->
## 공통 저작 품질 관문

이 스킬에서 질문·메시지·설명·보고서·Markdown·HTML·대본·자막·문서·스킬 본문 등 사람이 읽는 텍스트를 **새로 작성하거나 의미·표현을 수정하기 전에**, 설치된 `tk-writing`의 [모든 저작의 공통 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 이번 작업에서 읽고 적용합니다. 최종 산출물을 인계하기 전에 같은 기준으로 원고를 검사하고 문제를 수정합니다. 현재 작업에서 읽은 기준을 재사용하고 기존 작성·검증·승인 절차 안에서 적용합니다. 코드·명령·식별자·기계 판독 형식·인용과 고정 문구는 보호하며, 변경·전송·발행은 원래 승인된 범위에서만 수행합니다. 작성 작업을 수행할 때만 이 기준을 추가로 읽습니다.
<!-- /tigerkit:universal-authoring-gate -->

# 움직이는 지식 도감

사용자가 지식 도감 제작을 요청하면 주제와 독자, 근거를 확인하고 단일 오프라인 HTML을 제작합니다. 이미 지정하거나 위임한 선택을 재사용합니다. 필요한 결정만 [질문 규약](../tk-questioning/references/questions.md)에 따라 묻고 승인된 범위에서 제작과 검증을 끝냅니다.

## 제작

1. 출처와 버전을 확인하고 독립적으로 이해할 수 있는 항목을 선정합니다. 비교 항목은 같은 기준과 예시 조건을 사용합니다.
2. 개념 도감형, 쌍 비교형, 패턴 카탈로그형 중 소재에 맞는 표현을 설계합니다. 전체 항목의 제목과 핵심 정의를 처음부터 제공하고 화면 크기에 맞춰 재배치합니다.
3. [표현 및 동작 계약](references/design.md)에 따라 HTML/CSS/SVG/JavaScript로 항목별 반복 모션, 강조와 자막, 테마를 구현합니다. [HTML 출력](../tk-writing/references/html-output.md)의 오프라인·접근성·공통 테마 계약을 적용합니다. 별도 프레임워크, CDN, 외부 폰트, 설치나 빌드 없이 열리는 파일 하나를 기본으로 제공합니다.
4. [검증 기준](references/verification.md)에 따라 최종 전달 바이트를 PC와 모바일에서 실제로 열어 화면과 동작을 검사하고 오류를 수정합니다.
5. [채팅 전달](../tk-writing/references/delivery.md)에 따라 파일과 실제 검증 결과, 미검증 범위를 전달합니다.

## 산출물과 권한

파일 쓰기 전 [산출물 경로](../tk-artifacts/references/artifact-paths.md)를 읽고 명시한 목적지를 우선합니다. 기본은 .tigerkit/atlases/<slug>.html이며 기존 파일은 보존하고 필요한 경우 고유 접미사를 사용합니다. 임시 작업과 근거는 각각 .tigerkit/tmp/tk-atlas/<run-id>/와 .tigerkit/evidence/tk-atlas/<run-id>/에 둡니다. 설치된 의존 소유자가 없으면 해당 단계는 중단하고 tk-setup-skills를 안내합니다. HTML 후처리 및 피드백은 공통 출력 계약을 따르고 실제 전달본의 동작도 검증합니다.

MP4/GIF 또는 내레이션이 필요하면 명시 요청에 한해 tk-video 또는 tk-tts와 조합할 수 있습니다. 해당 스킬의 설치 여부와 승인 경계를 확인합니다. HTML 제작은 음성 합성, 외부 전송, 설치 또는 발행 권한을 부여하지 않습니다.
