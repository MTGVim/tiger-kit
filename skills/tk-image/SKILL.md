---
name: tk-image
description: "이미지·만화·카드뉴스 제작과 실제 이미지 생성·편집, 게임 에셋·삽화 등 래스터 파일이 필요할 때 사용합니다. 외부 제작 스킬의 이미지 생성 요청에도 적용합니다."
disable-model-invocation: false
argument-hint: "<이미지 생성 또는 편집 요청> | setup"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: native
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-image <이미지 생성 또는 편집 요청> | setup
```

- `setup` · 이미지를 만들 ComfyUI 서버(내 컴퓨터 또는 다른 컴퓨터)와 모델을 연결하거나 바꿉니다.

```text
/tk-image 투명 배경의 고양이 캐릭터를 PNG로 만들어 줘
/tk-image 첨부한 사진에서 배경을 제거해 줘
```

래스터 이미지 파일을 만듭니다. 요청된 이미지와 승인된 생성 도구 범위에서 작업합니다.

# 이미지 생성과 편집

첫 인자가 `setup`이면 [ComfyUI 설정](references/comfyui-setup.md)만 진행하고, 바꾼 내용과 시험 결과를 알립니다.

기획·제작·시각 검증을 위임할 때는 [위임 기준](../tk-delegation/references/delegation.md)에 따라 `visual` 티어를 우선합니다. 이 설정은 작업을 맡는 에이전트에 적용하며 제작 도구는 기존 선택을 유지합니다.

요청 또는 부모가 승인한 프롬프트·참조 이미지·비율·출력 위치와 비용·외부 전송 제약을 받아 실제 래스터 파일을 반환합니다. 콘텐츠 기획·콘티·페이지 조립은 호출자가 담당하고 편집 시 원본을 보존합니다. 호출자가 넘긴 화풍·배치와 정확한 문구는 프롬프트에 보존합니다. 외부 제작 스킬을 사용 중이면 그 스킬이 제공하지 않아 호출자가 위임한 이미지 생성·편집만 수행합니다.

1. [백엔드와 표현 선택](../tk-questioning/references/backend-decisions.md)을 적용합니다. 실제 호스트의 도구 설명·스키마와 현재 설치된 생성 도구를 확인합니다. 사용자가 지정한 백엔드, 유효한 저장 선호, 요구 기능을 지원하는 네이티브 도구 순으로 검토합니다. 모델명만으로 호출 가능성을 추정하지 않습니다.
2. 인포그래픽·만화·카드뉴스 등은 [제작 백엔드 목록](references/backend-selection.md#목적별-기준)을 확인합니다. 복셀 아이콘, 캐릭터 로고, 단색 이미지와 지역 문화 포스터도 [해당 제작 후보](references/backend-selection.md#specialized-image-backends)에서 같은 기준으로 검토합니다. 목록과 현재 도구로 요청을 충족하지 못하면 [Baoyu 추가 탐색](references/backend-selection.md#baoyu-discovery)에서 압축·변환 등 빠진 기능을 확인합니다. 필요한 패키지는 [설치와 현재 세션 사용](references/external-production.md)을 거칩니다. 지원하는 경로가 없으면 한계와 대안을 알립니다. 모델이나 API를 명시한 경우 실제 제공자, 입출력과 실행 권한을 확인합니다. 작업 중에 새 API 클라이언트를 만들지 않고 이미 있는 실행기를 씁니다.
3. 새 설치·다운로드·인증·비용·외부 전송은 [외부 제작 도구](references/external-production.md) 및 [비밀 보호](../tk-wizard/references/protected-input.md#secret-safe-inspection)의 경계를 따릅니다. 선택이 위임되었으면 승인 범위 내에서 진행하고 실패 시 몰래 다른 모델로 변경하지 않습니다.
   - 요청에 맞는 경로가 없으면 [로컬 이미지 폴백](references/local-image-fallback.md)을 읽고 기존 선택과 승인을 적용합니다. 등록된 ComfyUI 서버가 있으면 [ComfyUI 실행기](references/comfyui-api.md)를 먼저 씁니다. 없으면 로컬 텍스트→이미지 폴백은 MOSS 4-step v2.0입니다. 승인된 Apple Silicon 구성에서는 [MOSS 실행기](scripts/generate_moss.py)로 `sd-cli`를 직접 실행합니다. 명시적으로 선택한 다른 백엔드는 해당 경로의 기존 계약을 따릅니다. 사용 선택, 환경과 기능 확인, 설치 계획 및 프롬프트 인계는 공통 참조를 따릅니다.
4. 실제 호출 전 입력 기능 및 [산출물 경로](../tk-artifacts/references/artifact-paths.md)를 확인합니다. 생성 파일을 디코딩하고 실제 픽셀·크기·비율·요청 요소·편집 제약을 검사합니다. 최종 래스터는 [래스터 공유 형식](references/image/references/verification.md#raster-sharing)에 따라 압축한 WebP로 전달합니다. 사용자가 지정한 형식과 상위 작업에 필요한 입력 형식은 우선합니다. 프롬프트만 만들었거나 파일을 확인하지 못했다면 이미지 생성 완료로 보고하지 않습니다.
5. 실제 파일 경로, 선택된 백엔드·모델(확인 가능한 경우), 검증 결과와 차단·미검증 범위를 반환합니다. 부모의 제작·발행 책임은 유지합니다.

사용자에게 보내는 마지막 응답은 [종결 카드](../tk-writing/references/delivery.md#closure-card)로 시작합니다. 제목은 `🎨 이미지 N장을 만들었습니다`, 편집이면 `🎨 이미지를 고쳤습니다`, 만화·카드뉴스 같은 묶음이면 `🎨 만화를 만들었습니다`처럼 결과물 이름을 씁니다. 결과물에는 파일 링크를 쓰고 진행 줄은 생략합니다. ComfyUI의 기본 모델로 만들었으면 끝에 [다른 모델 안내](references/comfyui-api.md#model-tasting) 한 줄을 붙입니다. 만화를 외부 도구에 넘길 때는 카드 대신 [외부 인계](references/comic/references/handoff.md)의 첫 줄 형식을 따릅니다.

질문 전에는 [질문 정본](../tk-questioning/references/questions.md)을, 저작에는 [저작 관문](../tk-writing/references/authoring-gate.md)을 적용합니다.

## 편집물 제작

사용자와 기획할 때는 [제작 방식과 표현 선택](references/backend-selection.md#선택과-질문)을 먼저 적용합니다. 기본 후보가 요청을 충족하지 못하면 [Baoyu 추가 탐색](references/backend-selection.md#baoyu-discovery)에서 필요한 기능을 찾습니다.

콘티와 연속 페이지를 포함한 만화 의뢰에는 [만화 제작](references/comic/workflow.md)을, 삽화·인포그래픽·카드뉴스·이미지 슬라이드에는 [이미지 제작](references/image/workflow.md)과 [백엔드 선택](references/backend-selection.md)을 적용합니다. 상위 스킬이 정한 형식과 승인 범위를 재사용합니다. 픽셀 생성만 위임받았으면 상위 스킬이 콘티·조판을 맡습니다. 선택한 외부 제작 스킬은 [설치와 현재 세션 사용](references/external-production.md)에 따라 메인 세션에서 사용합니다.
