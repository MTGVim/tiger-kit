# 통합 산출물 라이브러리

<a id="open-artifacts-준비와-복구"></a>
## Open Artifacts 준비와 복구

등록이나 조회가 필요한 시점에 실제 `open-artifacts --version`과 `open-artifacts runtime status --json`을 확인합니다. 네이티브 타입이나 에이전트 직접 연동이 필요한 경우에만 해당 기능과 호스트의 연동을 확인합니다. 지원되는 CLI에서 `open-artifacts agents list --json`으로 현재 호스트의 출처와 상태를 확인하고, 실제 세션에서도 도구가 로드되는지 대조합니다. 정적 Page 등록에는 CLI와 로컬 데몬을 사용합니다. [공식 도구](https://open-artifacts.ai/docs/integrating/tools/)

CLI·플러그인·런타임이 없거나 필요한 기능이 작동하지 않으면 [공식 호스트별 설치 안내](https://open-artifacts.ai/install/)에서 해당 경로를 확인합니다. [검토와 설치 승인](../../tk-skill-vet/references/workflow.md#review-and-approval)을 거쳐 정확히 승인한 변경만 수행한 뒤 실제 기능을 다시 확인합니다. 준비를 점검할 때 `check_backends.py tk-artifacts`로 [새 버전](../../tk-skill-vet/references/external-tools.md#new-versions)도 확인합니다. 버전 차이가 보여도 필요한 기능을 사용할 수 있으면 기존 설치를 사용합니다. 공유 런타임 갱신은 `open-artifacts runtime status --check`에서 후보를 확인하고 사용자가 일반 터미널에서 `open-artifacts runtime update`를 실행하는 공식 절차를 따릅니다. 등록 실패 시에도 로컬 원본과 목록을 전달합니다. [공유 런타임 갱신](https://open-artifacts.ai/docs/integrating/runtime/#updates)

<a id="등록-및-전달"></a>
## 등록 및 전달

Open Artifacts 개인 라이브러리 등록은 사용자 요청이 있을 때 진행합니다. 일반 제작 요청은 작업공간의 로컬 파일로 전달합니다. 후속 적재 요청 자체를 승인으로 사용하며 대상 라이브러리가 없거나 모호하면 짧게 확인합니다. 원본, 제작 출처와 Lab 기록은 작업한 곳의 로컬 묶음에 보관합니다. 정적 Page에는 사용자가 열람하도록 지정한 공유본을 올립니다.

제작안에서 등록할 라이브러리와 등록 범위를 명시합니다. 후속 판과 부속 산출물이 예상되면 같은 작업에서 이들까지 포함할지 제안하고, 확인한 대상에 기존 승인을 재사용합니다. 외부 공유는 해당 대상과 별도의 승인 범위를 확인합니다.

`explanations` 묶음은 독립 리뷰를 통과하면 `--review-status pass`를 전달합니다. 리뷰를 마치지 못했거나 생략을 승인받았으면 `--review-status unverifiable --review-reason "사유"`로 구체적인 차단 사유 또는 승인된 생략을 기록합니다. 수정 후에는 최종 파일에 여전히 적용되는 근거를 재사용하고 변경되었거나 근거가 없는 승인 범위를 확인합니다.

[경로 계약](artifact-paths.md)에 따라 새 묶음을 확보하고 실제 결과를 검증한 뒤, 해당 묶음의 파일만 등록합니다. 명시적 외부 목적지와 저장소 검증 근거는 임의 복사하거나 이동하지 않습니다. 설치된 tk-artifacts의 scripts/artifact_library.py를 절대 경로로 실행합니다.

```bash
python3 <installed-tk-artifacts>/scripts/artifact_library.py register --id videos/topic --title "제목" --project "프로젝트" --source "$artifact_source" --from-dir "/absolute/worktree/.tigerkit/artifacts/topic" --entry player.html --export player.html
```

작업공간 묶음을 등록할 때는 `--from-dir`에 절대 경로를 전달합니다. 이 경로는 명시한 파일을 상대 경로 그대로 복사합니다. 이미 개인 라이브러리에 있는 묶음은 `--from-dir`을 생략하고 기존 ID로 등록합니다. 같은 파일로 등록을 재시도할 때는 내용이 일치해야 합니다.

<a id="capture-source"></a>
### 출처 캡처

제작을 시작할 때 첫 명령을 실행해 그 시점의 출처를 확정합니다. 다른 셸에서 등록할 경우 출력 JSON을 작업 맥락에 보관했다가 `--source`에 전달합니다. 브랜치를 전환하거나 임시 폴더로 이동한 뒤에도 등록에는 시작 시점에 받은 값을 사용합니다. 최초 등록은 Git 저장소 식별자와 브랜치 전체 ref를 저장합니다. 원격 주소가 있는 저장소는 주소에서 얻은 식별자의 해시를 저장합니다. 원격 주소가 없는 저장소는 Git 공통 디렉터리에서 실제 저장소 경로를 찾아 식별합니다. 브랜치에서 작업하지 않았거나 Git 저장소 밖에서 작업했다면 시작 디렉터리로 출처를 기록합니다. 기존 등록 명령에서는 이 옵션을 생략할 수 있습니다. 재등록은 첫 등록의 출처를 유지하며, 출처가 없는 기존 항목은 프로젝트로 탐색합니다.

```bash
artifact_source=$(python3 <installed-tk-artifacts>/scripts/artifact_library.py capture-source --cwd "$(pwd -P)")
```

### 등록 옵션과 공개 범위

명령의 ID와 파일명은 예시입니다. 묶음 ID는 유형/안전한 slug이며 entry·studio·thumbnail·export는 묶음 안의 상대 경로입니다. 태그는 `--tag`를 반복합니다. 묶음의 `artifact.json`은 원본 관리의 정본입니다. 등록은 기존 ID와 생성일을 보존합니다. 최초 등록에는 `--title`이 필요합니다. 같은 ID를 다시 등록할 때 `--title`이나 `--project`를 생략하면 기존 manifest 값이 적용됩니다. 프로젝트를 비우려면 `--project ""`를 전달합니다. `--thumbnail`, `--studio`, `--tag`도 생략하면 기존 값을 쓰고, 최초 등록에서는 비워 둡니다. 비우려면 `--thumbnail ""`처럼 빈 문자열을 전달합니다. 생략한 썸네일이나 스튜디오 파일이 `--from-dir`에 없으면 등록된 묶음의 파일을 그대로 씁니다.

기본 등록은 설치된 `open-artifacts artifact`의 `list`와 로컬 `publish`를 사용합니다. 확인한 계약은 Open Artifacts 0.25.0의 기본 `page` 타입입니다. 같은 로컬 묶음 ID의 전용 폴더를 공식 목록에서 찾아 기존 OA ID를 재사용합니다. 기존 묶음은 이 명령으로 다시 등록할 때만 Page에 반영합니다. [공식 Page](https://open-artifacts.ai/docs/types/page/) · [공식 도구](https://open-artifacts.ai/docs/integrating/tools/)

제작자가 최종 검사한 진입 HTML을 전달합니다. 영상·이미지·자막을 담은 Page는 미디어를 내장한 공유본을 사용합니다. 라이브러리는 그 바이트를 수정하지 않고 등록합니다. 기존 직접 미디어 등록은 설치된 공용 셸 또는 기본 브라우저 재생·다운로드를 사용합니다.

Page에 열 파일은 카드의 대표 결과와 `--export`입니다. 플레이어, CSS, 스크립트, Lab 공개 Gallery 부속 자료처럼 열람에 필요하지만 ZIP에 넣지 않을 파일은 `--page-asset`으로 개별 지정합니다. 묶음 안의 상대 경로를 유지합니다. 비공개 원본·키·입력·로그·피드백 기록의 제외 여부는 등록 전에 확인하고, 다른 묶음의 파일은 기존 로컬 경로에서 엽니다. Page에 OA 런타임 권한은 선언하지 않으며 기존 플레이어와 그 피드백 기능은 원래 파일을 그대로 사용합니다.

카드에서 별도 대표 결과를 열려면 `--primary`에 묶음 안의 상대 경로를 지정합니다. 이 경우 기존 `entry`를 상세 기록으로 엽니다. 카드가 `entry`를 열고 다른 `studio`가 등록돼 있으면 해당 스튜디오를 상세 기록으로 엽니다. 기존 항목을 다시 등록할 때 `--primary`를 생략하면 지정한 대표 결과를 유지하고, `--primary ""`를 전달하면 카드에서 `entry`를 엽니다.

등록한 대표 파일이 사라지면 카드는 `entry`를 엽니다. 별도 `studio` 파일이 있으면 상세 기록으로 열 수 있습니다. 대표 파일이 다른 필수 경로를 겸하지 않는 경우 기존 원본의 ZIP과 휴지통 이동·복원도 가능합니다. 대표 파일을 복구한 다음 목록을 갱신하면 카드에서 대표 결과를 다시 엽니다.

원본 저장은 실제 소비할 파일과 원본이 의존하는 모든 공개 부속 파일을 --export로 개별 명시합니다. 피드백 래퍼, 주석, 비공개 키, 입력 비밀, 로그, 내부 기록을 내보내기 목록에 넣지 않습니다. Lab의 공개 Gallery는 필요한 결과 파일까지 명시하되 비공개 원본·정본 기록은 별도 권한 없이 내보내지 않습니다. 원본 HTML 자체에 피드백이 섞여 있으면 먼저 깨끗한 원본을 별도로 준비합니다. 영상은 기존 피드백 플레이어와 원본 MP4를 분리합니다. 외부 이미지 사용은 출처와 허용 범위를 확인합니다.

표준 영상·모션 플레이어가 포스터로 `--thumbnail`의 공개 이미지를 가리키면 Page에도 포함합니다. 영상 Page에 복사하는 H.264 MP4는 FFmpeg와 FFprobe를 사용할 수 있을 때 Page에 구간 파일도 준비합니다. 공용 플레이어는 지원되는 브라우저에서 필요한 구간부터 읽어 재생과 탐색을 시작합니다. 구간 파일을 사용할 수 없으면 부분 전송 또는 전체 파일 재생으로 이어집니다. 다운로드는 구간 생성 전 MP4를 그대로 제공합니다. 음원은 재생을 눌렀을 때 해당 파일을 불러옵니다. GIF와 미리보기 이미지는 Page에서 바로 표시합니다. Page의 다운로드 링크는 `--export`로 지정한 원본을 제공합니다.
기존 직접 미디어와 로컬 목록의 공용 셸을 사용하면 현재 설치된 `tk-explain`의 자산을 검증합니다.

영상·음원이 있는 single 비교 갤러리는 미디어를 내장한 `gallery.html`을 `--entry`로 등록합니다. 별도 HTML 미리보기나 공개 링크 파일이 있으면 필요한 중립 파일을 `--page-asset`으로 개별 지정합니다. 사용자가 split을 요청했다면 진입 파일은 `index.html`입니다.

재등록에서 `--page-asset`을 생략하면 현재 Page에 적용된 목록을 재사용합니다. 활성 Page에 목록 기록이 없는 이전 등록에서는 로컬 manifest의 목록을 사용합니다. 최초 성공 전에는 등록 시 입력한 목록으로 재시도합니다. 옵션을 전달하면 목록 전체를 교체하고, `--page-asset ""`를 단독으로 전달하면 비웁니다.

Page를 만들면 OA ID가 담긴 `url`과 로컬 `view_url`을 manifest에 기록합니다. 영상을 내장하거나 MP4를 게시한 `motions`와 `videos` 묶음에는 `page_verification.status: pending`이 함께 반환됩니다. [최종 검증](#최종-검증)에서 재생과 다운로드를 검사하고 그 결과를 기록합니다. `open_artifacts_error`가 있으면 원본, manifest와 갱신한 로컬 목록의 절대 경로 및 등록 실패 원인을 전달합니다. 설치나 외부 공유가 필요하면 기존 승인 경계를 적용합니다.

첫 등록은 완성된 디렉터리를 OA에 넘깁니다. 갱신은 새 파일을 모두 복사한 뒤 Page 진입 파일과 적용한 부속 목록을 한 파일에 담아 원자적으로 교체합니다. 중단되면 이전 또는 새 진입 파일이 남고, 이전 복사본 정리가 남으면 다음 성공 때 처리합니다. 응답을 받기 전에 중단된 등록은 공식 목록에서 기존 ID를 찾아 재사용합니다. 공유하는 주소는 Page 상세 URL입니다. 내부 프레임 경로는 갱신할 때 바뀔 수 있으므로 보관할 피드백은 기존 로컬 플레이어에서 기록합니다.

등록 직전에 최신 사용자 지시와 위임 범위를 대조합니다. 등록 취소 지시가 오면 후속 등록을 멈추고 이미 등록한 항목의 상태를 알립니다. 항목 제거는 기존 권한 절차를 따릅니다.

등록한 `open_artifacts.view_url`을 열고 본문과 필요한 상대 경로를 확인합니다. 로컬 목록과 휴지통을 다룰 때는 [관리 및 피드백](#관리-및-피드백)을 읽습니다. 고아 항목을 정리할 때는 [고아 항목 정리](#고아-항목-정리)를 읽습니다. 영상 Page의 재생과 다운로드를 확인할 때는 [최종 검증](#최종-검증)을 읽습니다. 이미 등록한 항목을 고칠 때는 [피드백 반영](#feedback-update)을 읽습니다.

<a id="feedback-update"></a>
## 등록한 산출물의 피드백 반영

등록한 결과를 수정할 때는 원고에서 다시 만든 파일을 검사한 뒤 **기존 항목을 갱신**합니다. 새 작업 폴더는 검증용입니다. 사용자가 별도 사본을 요청한 경우에만 새 ID를 발급합니다.

1. 최초 등록 결과에서 묶음 ID와 `artifact.json`을 찾습니다. 피드백을 보낸 Page의 `art_…`와 `files-…`를 각각 `open_artifacts.url`의 ID와 `revision`에 대조합니다. 프레임 주소가 없으면 해당 작업의 등록 결과와 상세 링크로 대상을 확인합니다. 예전 판의 피드백이면 최신 원고에서 인용 위치와 기존 수정을 먼저 대조합니다. 대상이 불분명할 때는 등록을 보류하고 검증한 파일을 보존합니다.
2. 기존 `--id`와 확인한 `--update-revision`을 함께 전달합니다. 기존 공개 범위와 파일명, 태그, 검수 조건을 유지합니다. 추가 공개가 필요한 파일은 먼저 승인 범위를 확인합니다.

```bash
python3 <installed-tk-artifacts>/scripts/artifact_library.py register --id "$id" --update-revision "$revision" --from-dir "$rebuilt" --entry player.html --export player.html
```

3. 판본이 바뀌었거나 원래 Page가 사라졌다면 최신 상태를 다시 확인합니다. 새 항목 생성으로 우회하지 않습니다. 갱신 후에는 기존 상세 링크에서 새 내용을 확인하고 그 링크를 전달합니다.

<a id="관리-및-피드백"></a>
## 관리 및 피드백

기존 `~/.tigerkit/artifacts/index.html`은 로컬 열람과 원본 관리에 사용합니다. 로컬 목록에서 ZIP·휴지통을 관리하거나 예전 결과를 찾을 때 `artifact_library.py rebuild`로 목록을 갱신합니다. 로컬 휴지통은 TigerKit 원본 묶음을 이동하며, OA의 Page 사본은 Open Artifacts에서 관리합니다. 로컬 목록에서는 제작 출처, 프로젝트, 유형 필터와 검색·정렬을 사용할 수 있습니다. 카드의 `상세 기록`은 별도 기록을 엽니다. 피드백은 개별 산출물에서 제공하는 기능을 사용합니다.

`항목 선택`을 누르면 개별 체크박스와 `표시된 항목 전체 선택`이 나타납니다. 선택한 항목은 상단에서 휴지통 이동을 요청합니다. 검색이나 필터로 숨겨진 항목은 선택에서 해제됩니다. `선택 종료` 또는 Esc로 선택을 해제하고 열람으로 돌아갑니다. 복원하려면 상단의 `휴지통`에서 `항목 선택`을 누릅니다. 실제 파일 이동에는 저장한 요청 파일을 사용자 또는 담당 에이전트가 전달해야 합니다. 기존 ZIP 요청 파일도 다음 절차로 처리할 수 있습니다.

```bash
python3 <installed-tk-artifacts>/scripts/artifact_library.py inspect <absolute-request-path>
python3 <installed-tk-artifacts>/scripts/artifact_library.py apply <absolute-request-path>
```

inspect 결과의 정확한 경로·유형·개수를 확인합니다. export는 허용된 원본만 유형/묶음별 디렉터리로 나누어 ZIP에 넣고 무결성을 확인합니다. 결과 ZIP의 절대 경로를 전달합니다. trash/restore는 실제 이동 대상과 Lab 이력 포함 영향을 확인하고 사용자가 승인한 정확한 선택에만 apply --confirm을 실행합니다. 휴지통은 .trash 아래 동일 ID를 보존하며 복원 충돌과 오래된 revision은 거부합니다. 영구 삭제는 이 도구에서 제공하지 않습니다. 기존 파일 정리 안전 규약을 우회하지 않습니다. 잠금 경합은 기다리거나 자동 제거하지 않고 소유권을 확인합니다. 요청 처리 후 목록을 갱신하고 실제 결과를 보고합니다.

기존 라이브러리 피드백 파일은 artifact ID 및 revision을 확인해 해당 소유 스킬이 별도 기록에 반영합니다. Lab의 채택·써보기·보류·폐기는 사용자의 명시 결정과 이유를 Markdown 정본에 남깁니다. 원본 자체를 자동 수정하거나 원격 전송하지 않습니다.

로컬 관리 화면을 변경한 경우 실제 `file:` 목록에서 검색, 필터, 정렬, 카드와 상세 기록, 뒤로 가기, 선택 모드, 휴지통 요청 저장과 테마·접근성을 확인합니다. ZIP과 휴지통 이동·복원 검증은 격리된 픽스처에서 실행합니다. 기존 Open Test 색상 및 유형별 미디어 검증은 유지합니다.

<a id="고아-항목-정리"></a>
## 고아 항목 정리

`/tk-artifacts gc`는 TigerKit 원본과 Open Artifacts 등록을 대조합니다. 설치된 스크립트가 정상·로컬 고아·OA 고아·보호 항목 수, 정리 대상의 이름·경로·사유·용량·예정 조치를 출력합니다. 보호 항목(`protected`)은 사유별 건수(`count`)와 목록(`items`)으로 묶습니다. 각 항목은 `root` 기준 경로와 제목이고, 제목을 확인하지 못하면 경로만 적습니다. 로컬 휴지통 이동의 회수 용량은 0바이트입니다. OA 게시용 사본은 파일 크기의 합으로 회수 예상치를 계산합니다.

첫 검사에서 TigerKit 게시 폴더의 HTML과 내부 프레임에 적힌 로컬 영상 경로를 확인합니다. 파일이 빠진 Page 수와 각 Page의 제목, 열람 링크, 누락 파일 경로를 출력합니다. 이 결과는 재생 문제를 확인하는 데 사용합니다. 정리 대상과 예상 회수 용량은 기존 고아 판정으로 계산합니다.

```bash
python3 <installed-tk-artifacts>/scripts/artifact_library.py gc
python3 <installed-tk-artifacts>/scripts/artifact_library.py gc --apply <plan-id> --confirm
```

첫 명령의 출력에 있는 대상 목록과 예상 회수 용량을 전달하고 일괄 승인을 받습니다. 승인받은 계획 ID로 두 번째 명령을 호출합니다. 실행 직전에 잠금을 유지하면서 상태를 다시 확인합니다. 승인 이후 상태가 바뀐 대상은 실패 사유를 보고합니다. 새로 발견한 대상은 새 계획에 넣어 승인받습니다. 일부만 처리됐으면 완료한 항목과 실패한 조치를 보고합니다. 같은 계획으로 재시도하면 완료한 항목은 건너뛰고 남은 게시용 사본을 다시 확인합니다. 비정상 종료로 라이브러리 잠금이 남았다면 잠금 소유자의 실행이 끝났는지 확인한 뒤 기존 잠금 복구 절차를 따릅니다.

- 로컬 고아는 정상적으로 등록한 원본이 남아 있고, OA 등록이 삭제된 상태입니다. OA 공식 목록과 로컬 OA 휴지통의 삭제 기록을 대조합니다. 휴지통은 현재 OA 홈에서 읽기 전용으로 조회하며 등록 ID, Page 유형과 전용 게시 경로가 일치할 때만 정리합니다. TigerKit 휴지통으로 옮긴 원본은 기존 방식으로 복원할 수 있습니다.
- OA 고아는 TigerKit 원본 폴더가 일반 보관 위치와 휴지통 모두에 없고 OA 등록이 남은 상태입니다. 탐지할 때 OA 공식 목록의 경로에서 TigerKit이 서명한 기록을 확인합니다. 승인 후에는 공식 OA 조회로 같은 기록을 다시 확인합니다. 게시용 사본의 내용과 전용 경로를 검증한 뒤, 공식 OA 등록 해제가 확인되면 사본을 정리합니다. OA가 웹 공유 링크를 반환하면 링크가 계속 열릴 수 있다는 점을 실행 결과와 함께 전달합니다.
- TigerKit이 새 OA ID를 등록한 경우부터 소유권 기록을 남깁니다. 소유권 기록을 검증할 수 있는 Page는 갱신 뒤에도 정리 대상이 될 수 있습니다. 기존 ID를 재사용할 때 소유권 기록이 없으면 보호합니다. 미완성·등록 실패·등록 후 수정·휴지통 원본, 외부 항목, 공유 경로, 링크 또는 확인할 수 없는 파일은 보존합니다. OA 조회 실패나 불완전한 목록은 정리를 차단합니다.

<a id="최종-검증"></a>
## 최종 검증

영상 Page는 등록 결과의 `open_artifacts.view_url`에서 확인합니다. `tk-explain`이 설치되어 있으면 아래 명령 하나로 모든 영상을 음소거한 채 끝까지 재생하고, 다운로드한 파일을 원본과 대조하고, 결과를 기록합니다. Page가 다운로드로 제공하는 영상의 원본을 모두 넘깁니다.

```bash
node <installed-tk-explain>/references/html/scripts/check-media.mjs "$page_view_url" a.mp4 b.mp4 \
  | python3 <installed-tk-artifacts>/scripts/artifact_library.py record-page-verification \
      --id videos/topic --revision "$page_revision" --view-url "$page_view_url" --media-check -
```

사용자가 반복을 요청했으면 두 명령에 모두 `--expect-loop`를 붙입니다. 검사하지 않은 영상 다운로드나 Page 안에 또 다른 프레임이 있으면 기록하지 않고 이유를 출력합니다. 대사 자막이 있으면 첫 발화에서 합의한 방식대로 자막을 표시하는지는 Page를 열어 따로 확인합니다.

도우미를 쓸 수 없거나, 영상 밖의 버튼으로만 재생하거나, 안에 다른 프레임이 있는 Page는 직접 확인합니다. [검증 세션 음소거](../../tk-verify/references/browser/references/media-playback-mute.md)를 적용한 뒤 최신 버전을 재생하고, 마지막에 멈추거나 사용자가 요청한 대로 반복하는지 확인합니다. Page의 영상 다운로드를 직접 실행하고 받은 파일과 의도한 원본을 지정합니다. 이 형식은 영상 하나의 결과만 남기므로 영상이 여럿이면 마지막에 부른 결과가 남습니다.

```bash
python3 <installed-tk-artifacts>/scripts/artifact_library.py record-page-verification \
  --id videos/topic --revision "$page_revision" --view-url "$page_view_url" \
  --playback stopped --original movie.mp4 --downloaded /<run-dir>/movie.mp4
```

`page_revision`과 `page_view_url`에는 방금 받은 `page_verification.revision`과 `page_verification.view_url`을 사용합니다. 사용자가 반복을 요청한 경우에만 `--expect-loop`를 전달합니다. 실제로 반복되는 것을 관찰했으면 `--playback looped`로 기록합니다. 내장형 Page는 `--original`에 HTML의 다운로드 파일명을 전달합니다. 명령은 다운로드를 해당 Page 리비전과 로컬 공유 HTML에 내장된 영상의 SHA-256으로 대조합니다. 기존 분리형 Page는 `--original`에 상대 영상 경로를 전달합니다. 재생 관찰과 파일 대조를 기록한 `page_verification.status: pass`를 확인한 뒤 전달 완료로 보고합니다. 종료 동작이나 다운로드 바이트가 기대값과 다르면 `fail`을 기록합니다. 재생 또는 다운로드를 시작할 수 없으면 같은 리비전과 URL에 `--playback failed --reason "관찰 결과"`를 전달합니다. 이 호출은 `fail`을 기록하고 종료 코드 1을 반환합니다. 재확인 후 같은 리비전의 결과를 갱신할 수 있으며, 다시 등록하면 새 리비전에서 재생과 다운로드를 확인합니다.

