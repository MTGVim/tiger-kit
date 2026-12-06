<!-- tigerkit:universal-authoring-gate -->
## 공통 저작 품질 관문

이 스킬에서 질문·메시지·설명·보고서·Markdown·HTML·대본·자막·문서·스킬 본문 등 사람이 읽는 텍스트를 **새로 작성하거나 의미·표현을 수정하기 전에**, 설치된 글쓰기 공통 참조의 [모든 저작의 공통 관문](../../../tk-doctor/references/writing/references/authoring-gate.md)과 [명확한 글쓰기](../../../tk-doctor/references/writing/references/clear-writing.md)를 이번 작업에서 읽고 적용합니다. 최종 산출물을 인계하기 전에 같은 기준으로 원고를 검사하고 문제를 수정합니다. 현재 작업에서 읽은 기준을 재사용하고 기존 작성·검증·승인 절차 안에서 적용합니다. 코드·명령·식별자·기계 판독 형식·인용과 고정 문구는 보호하며, 변경·전송·발행은 원래 승인된 범위에서만 수행합니다. 작성 작업을 수행할 때만 이 기준을 추가로 읽습니다.
<!-- /tigerkit:universal-authoring-gate -->

# 움직이는 지식 도감

사용자가 지식 도감 제작을 요청하면 주제와 독자, 근거를 확인하고 단일 오프라인 HTML을 제작합니다. 이미 지정하거나 위임한 선택을 재사용합니다. 사용자 결정·승인·미충족 선행 조건을 묻기 직전에 [공통 질문 정본](../../../tk-doctor/references/questioning/references/questions.md)을 현재 설치본에서 실제로 읽고 적용합니다. 정본을 확인하지 못하면 해당 분기를 중단하고 tk-doctor를 안내합니다. 승인된 범위에서 제작과 검증을 끝냅니다.

## 제작

1. 출처와 버전을 확인하고 독립적으로 이해할 수 있는 항목을 선정합니다. 비교 항목은 같은 기준과 예시 조건을 사용합니다.
2. 개념 도감형, 쌍 비교형, 패턴 카탈로그형 중 소재에 맞는 표현을 설계합니다. 전체 항목의 제목과 핵심 정의를 처음부터 제공하고 화면 크기에 맞춰 재배치합니다.
3. [표현 및 동작 계약](references/design.md)에 따라 HTML/CSS/SVG/JavaScript로 항목별 반복 모션, 강조와 자막, 테마를 구현합니다. [HTML 출력](../../../tk-doctor/references/writing/references/html-output.md)의 오프라인·접근성·공통 테마 계약을 적용합니다. 별도 프레임워크, CDN, 외부 폰트, 설치나 빌드 없이 열리는 파일 하나를 기본으로 제공합니다.
4. [검증 기준](references/verification.md)에 따라 최종 전달 바이트를 PC와 모바일에서 실제로 열어 화면과 동작을 검사하고 오류를 수정합니다.
5. [채팅 전달](../../../tk-doctor/references/writing/references/delivery.md)에 따라 파일과 실제 검증 결과, 미검증 범위를 전달합니다.

## 산출물과 권한

파일 쓰기 전 [산출물 경로](../artifact-paths.md)를 읽고 명시한 목적지를 우선합니다. 공통 경로 결정 도우미의 `--kind atlases`와 `artifacts.durableRoot`를 적용합니다. 기본은 .tigerkit/artifacts/atlases/<slug>.html이며 기존 파일은 보존하고 필요한 경우 고유 접미사를 사용합니다. 임시 작업과 근거는 각각 .tigerkit/tmp/tk-artifacts/atlases/<run-id>/와 .tigerkit/evidence/tk-artifacts/atlases/<run-id>/에 둡니다. 설치된 의존 소유자가 없으면 해당 단계는 중단하고 tk-doctor를 안내합니다. HTML 후처리 및 피드백은 공통 출력 계약을 따르고 실제 전달본의 동작도 검증합니다.

MP4/GIF 또는 내레이션은 명시 요청에 한해 조합합니다. MP4/GIF는 [영상 모듈](../video/workflow.md)을 사용하며, 선택한 내레이션에 쓸 새 음성 파일이 필요하면 합성 전에 [tk-tts](../../../tk-tts/SKILL.md)를 호출합니다. 선택된 모듈의 도구와 승인 경계를 확인합니다. HTML 제작은 음성 합성, 외부 전송, 설치 또는 발행 권한을 부여하지 않습니다.
