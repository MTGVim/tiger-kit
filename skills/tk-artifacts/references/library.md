# 통합 산출물 라이브러리

사용자 소유의 `~/.tigerkit/artifacts/index.html`이 독립 산출물의 공통 진입점입니다. 로컬 HTML, 미디어 원본, 실험 묶음을 유형별로 관리합니다. 별도 데몬·서버·전용 런타임 없이 설치된 Python 표준 라이브러리 도구를 필요한 시점에 한 번 실행합니다.

## 등록 및 전달

[경로 계약](artifact-paths.md)에 따라 새 묶음을 확보하고 실제 결과를 검증한 뒤, 해당 묶음의 파일만 등록합니다. 명시적 외부 목적지와 저장소 검증 근거는 임의 복사하거나 이동하지 않습니다. 설치된 tk-artifacts의 scripts/artifact_library.py를 절대 경로로 실행합니다.

```bash
python3 <installed-tk-artifacts>/scripts/artifact_library.py register --id videos/topic --title "제목" --project "프로젝트" --entry player.html --studio player.html --thumbnail poster.png --export movie.mp4
python3 <installed-tk-artifacts>/scripts/artifact_library.py rebuild
```

명령의 id와 파일명은 예시입니다. 묶음 ID는 유형/안전한 slug이며 entry·studio·thumbnail·export는 묶음 안의 상대 경로입니다. 태그는 --tag를 반복합니다. thumbnail이나 studio가 없으면 생략합니다. 묶음 안 artifact.json을 등록 정본으로 사용하고, index.html은 이를 재생성한 목록입니다. 기존 등록 내용을 갱신할 때 원래 ID와 생성일을 보존합니다. 다른 실행의 묶음은 등록하지 않습니다. 파일 이름·태그·제목에 비밀을 넣지 않습니다.

원본 저장은 실제 소비할 파일과 원본이 의존하는 모든 공개 부속 파일을 --export로 개별 명시합니다. 피드백 래퍼, 주석, 비공개 키, 입력 비밀, 로그, 내부 기록을 내보내기 목록에 넣지 않습니다. Lab의 공개 Gallery는 필요한 결과 파일까지 명시하되 비공개 원본·정본 기록은 별도 권한 없이 내보내지 않습니다. 원본 HTML 자체에 피드백이 섞여 있으면 먼저 깨끗한 원본을 별도로 준비합니다. 영상은 기존 피드백 플레이어와 원본 MP4를 분리합니다. 외부 이미지 사용은 출처와 허용 범위를 확인합니다.

최종 산출물과 index.html의 존재를 확인하고 홈 축약이나 상대 경로 없는 절대 경로로 전달합니다. 등록 실패 시 실제 산출물과 미등록 상태를 보고합니다. 등록과 인덱스 성공은 산출물 품질 검증을 대체하지 않습니다.

## 관리 및 피드백

라이브러리에서 유형을 필터링하고, 제목·프로젝트·태그로 검색하고, 정렬할 수 있습니다. 카드를 누르면 같은 탭에서 산출물이 열립니다. 미리보기 이미지를 사용할 수 없으면 해당 영역에 유형과 제목을 표시합니다. 피드백은 개별 산출물에서 제공하는 기능을 사용합니다.

카드의 체크박스로 항목을 선택하고 상단의 휴지통 이동을 요청합니다. 검색이나 필터로 숨겨진 항목은 선택에서 해제됩니다. 복원은 상단의 휴지통을 열어 요청합니다. 실제 파일 이동에는 저장한 요청 파일을 사용자 또는 담당 에이전트가 전달해야 합니다. 기존 ZIP 요청 파일도 다음 절차로 처리할 수 있습니다.

```bash
python3 <installed-tk-artifacts>/scripts/artifact_library.py inspect <absolute-request-path>
python3 <installed-tk-artifacts>/scripts/artifact_library.py apply <absolute-request-path>
```

inspect 결과의 정확한 경로·유형·개수를 확인합니다. export는 허용된 원본만 유형/묶음별 디렉터리로 나누어 ZIP에 넣고 무결성을 확인합니다. 결과 ZIP의 절대 경로를 전달합니다. trash/restore는 실제 이동 대상과 Lab 이력 포함 영향을 확인하고 사용자가 승인한 정확한 선택에만 apply --confirm을 실행합니다. 휴지통은 .trash 아래 동일 ID를 보존하며 복원 충돌과 오래된 revision은 거부합니다. 영구 삭제는 이 도구에서 제공하지 않습니다. 기존 파일 정리 안전 규약을 우회하지 않습니다. 잠금 경합은 기다리거나 자동 제거하지 않고 소유권을 확인합니다. 요청 처리 후 목록을 갱신하고 실제 결과를 보고합니다.

기존 라이브러리 피드백 파일은 artifact ID 및 revision을 확인해 해당 소유 스킬이 별도 기록에 반영합니다. Lab의 채택·써보기·보류·폐기는 사용자의 명시 결정과 이유를 Markdown 정본에 남깁니다. 원본 자체를 자동 수정하거나 원격 전송하지 않습니다.

## 최종 검증

실제 전달 index.html을 file://로 열어 검색, 필터, 정렬, 카드 열기, 선택, 휴지통 요청 저장을 확인합니다. 밝은·어두운 테마에서 일반 텍스트 4.5:1, 큰 텍스트 3:1 이상 및 작은 화면·키보드 조작을 확인합니다. 실제 ZIP과 휴지통 이동·복원 검증은 격리된 픽스처를 사용합니다. 기존 Open Test 색상 및 유형별 미디어 검증은 유지합니다.
