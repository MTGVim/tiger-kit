---
name: tk-artifacts
description: "완성된 로컬 산출물을 Open Artifacts Page에 등록·갱신하고, 등록 결과를 조회하거나 고아 항목을 정리합니다."
disable-model-invocation: false
argument-hint: "<등록·갱신·조회 요청 | gc>"
metadata:
  tigerkit:
    kind: hybrid
    origin: tigerkit
    relationship: adapted
---

명시 호출은 업무 실행 전에 [공통 CLI 인자 규칙](../tk-writing/references/cli-arguments.md)을 적용합니다.

## 사용법

```text
/tk-artifacts <등록·갱신·조회 요청 | gc>
```

```text
/tk-artifacts 이 완성된 설명 HTML을 Page로 등록해 줘
/tk-artifacts 등록한 페이지의 열람 경로를 찾아 줘
/tk-artifacts gc
```

## 공통 저작 품질 관문

사람이 읽는 글을 쓰거나 고칠 때만 설치된 [저작 관문](../tk-writing/references/authoring-gate.md)과 [명확한 글쓰기](../tk-writing/references/clear-writing.md)를 먼저 읽고 적용합니다. 같은 작업에서 읽은 기준은 재사용하고 인계 전에 검사해 고칩니다. 코드·명령·식별자·기계 판독 형식·인용·고정 문구를 보존합니다. 기존 작성·검증·승인 절차에서 승인된 변경·전송·발행만 합니다.

# Open Artifacts 연동

완성 파일의 기본 위치는 [작업공간 산출물 경로](references/artifact-paths.md)에서 정합니다. 사용자가 개인 아티팩트 등록을 명시적으로 요청하면 [준비](references/library.md#open-artifacts-준비와-복구)와 [등록과 조회](references/library.md#등록-및-전달)에서 기존 묶음 ID와 등록 범위를 확인합니다. 제작자가 검증한 공유 HTML과 지정된 공개 부속 파일을 받아 Open Artifacts의 `page` 타입으로 등록합니다. 별도로 지정한 네이티브 타입의 제작은 해당 공식 Open Artifacts 흐름을 따릅니다.

등록한 산출물에 피드백을 받으면 종류와 관계없이 [기존 항목 갱신](references/library.md#feedback-update)을 적용합니다. 같은 작업의 등록 승인을 이어받아 기존 묶음 ID와 Page 링크를 유지합니다. 사용자가 별도 사본을 요청한 경우에만 항목을 추가합니다.

등록 결과로 실제 Page를 열고 리비전과 파일의 연결을 확인합니다. 영상은 제작자 또는 검증자가 확보한 재생·다운로드 결과를 같은 리비전에 기록합니다. 등록과 확인을 마친 뒤 열람 경로를 전달합니다. 실패한 경우에는 로컬 원본·manifest·열람 경로와 오류를 보존하고 동일 묶음의 재시도를 안내합니다. 사용자 소유 결정은 [공통 질문 기준](../tk-questioning/references/questions.md), 별도 외부 공유는 그 대상의 승인을 따릅니다.

`/tk-artifacts gc`는 [고아 항목 정리](references/library-management.md#고아-항목-정리)를 적용합니다. 영상 파일이 누락된 Page 수와 제목, 링크, 누락 파일 경로를 보여 줍니다. 스크립트가 출력한 정리 대상과 예상 회수 용량을 보여 주고, 해당 계획을 승인받은 뒤 실행합니다. 정상 검사에서 대상이 0건이면 그대로 보고합니다. 예상한 누락 항목이 있다면 현재 버전의 삭제 기록과 조회 범위를 읽기 전용으로 확인하고 근거가 부족한 항목은 보존합니다. 조회 오류는 검사 실패로 보고합니다.

사용자에게 보내는 마지막 응답은 [종결 카드](../tk-writing/references/delivery.md#closure-card)로 시작합니다. 제목은 새로 등록했으면 `🗂️ 아티팩트를 등록했습니다`, 기존 항목을 고쳤으면 `🗂️ 아티팩트를 갱신했습니다`, 등록했지만 Page에서 확인하지 못했으면 `⚠️ 등록했지만 열어서 확인하지 못했습니다`, `gc`를 마쳤으면 `🗂️ 고아 항목 N건을 정리했습니다`, 대상이 없으면 `🗂️ 정리할 고아 항목이 없습니다`입니다. 결과물에는 Page 링크를 쓰고 진행 줄은 생략합니다. 등록 결과만 조회할 때는 쓰지 않습니다.

로컬 목록 갱신(`rebuild`), ZIP, 휴지통과 복구, 예전 라이브러리 피드백 파일은 [로컬 목록 관리](references/library-management.md#관리-및-피드백)를 따릅니다. 예전 `--playground`와 `template` 호출에는 `/tk-explain playground`를 안내합니다. 옛 제작 요청을 받으면 지정된 매체의 담당자를 안내합니다. HTML 설명은 tk-explain, 영상은 tk-video, 비교는 tk-research, 그 밖의 네이티브 자료 제작은 공식 Open Artifacts 방식으로 연결합니다.
