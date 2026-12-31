# main 반영 전 확인

이 저장소는 Agent Skills와 실제 설치 도우미를 배포합니다. 저장소 전용 테스트 suite, eval catalog,
문구 잠금 검사와 릴리즈 비교 framework는 유지하지 않습니다. 제거한 파일과 과거 검증 근거는 Git 이력에서
확인할 수 있습니다. 이 정책은 스킬이 사용자의 다른 프로젝트에서 요구하는 TDD·리뷰·검증을 면제하지 않습니다.

## 기본 명령

저장소 루트에서 승인된 Python 환경을 사용합니다. 메타데이터 검사는 `Python 3.9+`와 `PyYAML`이 필요하며
없으면 자동 설치하지 않습니다. PyYAML이 `uv` 캐시에 있으면 도우미가 `INFO`를 출력하고 그것으로 스스로 다시 실행하며, 이때 모든 검사는 uv가 고른 Python 버전으로 실행됩니다.

```bash
python3 scripts/release_check.py
```

도우미는 검사마다 `PASS`, `WARN`, `FAIL`을 출력하고 `FAIL`이 하나라도 있으면 종료 코드 1로 끝납니다. `WARN`은 종료 코드를 바꾸지 않으므로 출력된 위치나 건너뛴 이유를 직접 판단합니다. PyYAML을 찾지 못해 `의존성 메타데이터`와 `Codex 표시명`이 `FAIL`이면 PyYAML이 있는 승인된 Python으로 다시 실행합니다. 검사별 판정 규칙과 보지 않는 형식은 `python3 scripts/release_check.py --help`에 있으며, 결과를 판단하거나 검사를 고칠 때 읽습니다.

`dependencies.json`을 바꿨으면 동일한 실제 설치 도우미로 bundled catalog를 갱신한 후 위 검사를 실행합니다.

```bash
python3 scripts/skill_dependencies.py build-catalog \
  --root . --output scripts/tk_sync/install-catalog.json
```

## 외부 도구 장부

- 작업 전 검사는 네트워크 조회 없이 시험 버전을 확인하고, 일반 갱신은 직전 조회일과 무관하게 최신판을 조회하는지 확인합니다. 제작·검증·GitHub 도구는 임시 홈에서 미설치 건너뛰기, 검증 성공 후 전환, 실패 시 기존 설치본 보존과 원인 표시, 다른 도구의 갱신 계속을 확인합니다. Cinetic은 새 프로젝트에만 적용하고 기존 프로젝트의 엔진과 패키지 버전이 유지되는지 확인합니다.

- 스킬이 쓰는 외부 도구와 모델의 고정값은 그 스킬의 `backends.json`에서 관리합니다. 새 외부 도구나 모델을 추가한 변경이면 장부에도 넣었는지 확인합니다. 기준은 [새 버전 확인](skills/tk-skill-vet/references/external-tools.md#new-versions)에 있습니다.
- `외부 도구 점검일`이 `WARN`이면 새 버전을 실제로 조회합니다.

  ```bash
  python3 -B skills/tk-skill-vet/scripts/check_backends.py --all --now
  ```

  항목마다 올릴지 보류할지 정하고 `checked_on`을 그날로 바꿉니다. 올리면 짧은 결과물을 실제로 만들어 확인하고, 보류하면 `held`에 검토한 버전과 이유를 적습니다. tiger-audio의 엔진은 [tiger-audio 저장소](https://github.com/MTGVim/tiger-audio)의 `engines.json`에서 같은 방식으로 관리합니다.

## 파일명 변경과 참조 검증

- [ADR 0008](docs/adr/0008-unify-source-filenames.md)에 따라 **저장소 전체 Git 추적 파일**을 검사합니다. `.py`는 `snake_case`, `.js`·`.mjs`·`.css`·`.html`·`.json`은 `kebab-case`입니다. 추가 점·밑줄·대문자 등 위반이 있으면 `main` 반영을 중단합니다. 고정 파일명 예외는 근거와 범위를 먼저 문서화합니다.
- 이름을 바꾼 파일의 과거 경로 참조는 기본 명령의 `이전 경로 참조` 검사로 확인합니다. `WARN` 위치마다 실제 남은 참조인지, 의도한 기록(예: ADR의 과거 경로 설명)이나 다른 파일을 가리키는 같은 문자열인지 판단합니다. 같은 이름의 파일이 남아 있으면 이 검사는 이름만 쓴 참조와, 다른 스킬에서 스킬 이름과 상대 경로를 따로 쓴 참조(예: 스킬 폴더 이름과 `scripts/` 아래 파일 이름을 코드에서 이어 붙인 경우)를 찾지 않습니다. 이때는 `git grep -n -F '<이전 파일명>' -- .`으로 확인하고, 결과가 서로 다른 소유자의 동명 파일인지 실제로 확인합니다. 새 파일의 정확한 경로 존재, Python·JS import, 설치·패키징 명령과 생성물의 상대 자원을 확인합니다.
- Markdown 상대 링크의 대상 파일과 `#anchor`는 기본 명령의 `Markdown 링크` 검사가 원본 파일 위치를 기준으로 확인합니다. HTML 등 다른 형식 안의 링크와 런타임 자원은 직접 확인하고, 파일명 검사나 문자열 검색만으로 링크·런타임 검증을 대신하지 않습니다. 실제 빌드와 실행이 불가능하면 미검증으로 보고하고 통과를 선언하지 않습니다.

## 변경에 맞는 실행 확인

- 도구 출력을 줄이면 같은 입력에서 원래 결과와 대조합니다. 감사 JSON의 문자와 값, PR 단건 조회의 전체 큐·실패와 대상 근거, 문구 검사의 파일별·규칙별 모든 위치와 중복 횟수·차단 항목, HTML·영상 검사의 상세 파일과 실패 종료 코드를 확인합니다. 밝기 검사에서 `--details`의 모든 후보 시각과 복귀 시각을 원문과 대조합니다. 영상 사전 검사의 `--compact` 표에서 모든 자막의 필드와 순서를 복원해 일반 출력과 대조하고, 경고·오류와 실제 조립의 기존 출력도 확인합니다. 감사 대기열을 하나만 조회할 때는 제외한 ID를 반영한 각 묶음의 순서, 상세와 전체 통계를 일반 조회와 대조합니다. 대상 누락·중복, 기존 파일 덮어쓰기와 상세 저장 실패도 검사합니다.
- diff 전달을 바꾸면 마지막 hunk와 이름 변경·바이너리 고지를 확인합니다. PR 대응에서 base·tree·매핑이나 diff가 달라지면 전체를 다시 대조하는지 확인합니다.

- 다음 주제를 바꾸면 그 문장이 어느 파일에 있든 [스킬별 실행 확인](docs/release-checklist-skill-specific.md)에서 해당 절을 함께 읽고 따릅니다. 영상 제작 도구·자막 기본값·캡처 구간 조합(`skills/tk-video/`, `skills/tk-update/scripts/TK.md`의 모션 문장), ComfyUI 이미지 생성(`skills/tk-image/`의 ComfyUI 실행기·모델·규약), 감사(`skills/tk-audit/`), 위임 티어·모델 추천(`skills/tk-route/`, `skills/tk-delegation/references/dispatch.md`의 티어 표, `TK.md`의 위임 문장), 글쓰기 검사(`skills/tk-writing/scripts/`, `skills/tk-writing/references/writing-checks.md`, `skills/tk-writing/references/copy-review.md`), 종결 카드(`skills/tk-writing/references/delivery.md`와 각 스킬의 완료 절), PR 스윕 조회(`skills/tk-pr-sweep/scripts/triage.mjs`), 저장소 개선과 장부(`skills/tk-improve/`, `skills/tk-ledger/`), 아티팩트 갱신(`skills/tk-artifacts/`), 앱·브라우저 조작(`skills/tk-computer-use/`, `skills/tk-browser-use/`, `TK.md`의 조작 문장), HTML 빌더·저장 방식(`skills/tk-explain/references/html/`과 그 빌더를 쓰는 스킬), 블라인드 비교 화면(`skills/tk-research/references/blind-comparison/`), PR 비교 이미지(`skills/tk-pr-open/`의 미디어 첨부와 승인 자료의 비교 이미지 표시, `skills/tk-verify/`의 PR 비교 캡처), 개발·리뷰·PR 절차(`skills/tk-brainstorm/`, `skills/tk-magi/`, `skills/tk-writing/references/verdict-report.md`, `skills/tk-develop/`, `skills/tk-review/`, `skills/tk-pr-open/`, `skills/tk-pr-respond/`, `skills/tk-pr-sweep/`, `skills/tk-pr-rebase/`, `skills/tk-delegation/`의 후보 비교·위임 범위, `skills/tk-research/`의 성능 측정·행동 평가, `skills/tk-verify/`의 시각·픽셀 판정과 그 밖의 작업별 검증 절차), 공통 호출 규칙, 커밋 지침, 질문 기준·추천안 순서, 외부 도구가 필요한 작업, 비밀 입력 인계(`skills/tk-wizard/`와 `skills/tk-browser-use/`의 입력 파일 안내), 설치·공통 자원·공통 사용자 지침 갱신·부트스트랩·설치 이전.
- `skills/tk-code-tour/`나 README의 코드 투어 호출 안내를 바꾸면 [코드 투어 확인](docs/release-checklist-code-tour.md)을 함께 읽고 따릅니다. 공용 HTML 빌더 항목은 스킬별 실행 확인에 있습니다.
- 지침 변경: 바뀐 본문 전체와 참조 진입 조건을 읽고, 이전 동작·필요한 분기·건너뛸 분기·승인/실패 경계를 비교합니다. 지침 정리는 공통 기준과 조건부 예시의 진입점, 감사·회고의 제안 권한과 적용 권한을 확인합니다.
- 한국어 명세: `SKILL.md` 본문과 패키지 참조 Markdown의 자연어 제목·실행 지침이 한국어 정본인지 확인합니다. ID·경로·명령·코드·기계 판독 문자열·직접 인용·라이선스 등은 [ADR 0005](docs/adr/0005-korean-skill-instructions.md)의 원문 유지 예외를 따릅니다. 지침 작성 언어와 사용자가 지정한 출력 언어를 혼동하지 않습니다.
- 공통 자원 경로: 글쓰기 기준과 검사기는 `tk-writing`, HTML 자산과 빌더·전달 도우미는 `tk-explain`, 조작 제공자 레지스트리는 앱이면 `tk-computer-use`, 브라우저면 `tk-browser-use`, 두 레지스트리를 읽는 설정 도우미는 `tk-computer-use` 설치본에서 확인합니다. 문서 링크·CLI 예제·직접 의존성·번들 카탈로그가 같은 소유자를 가리키는지 확인합니다. 검증 도우미의 `guide`는 각 제공자의 등록 정보와 해당 절을 하위 제목까지 대조하고 설정에 접근하지 않는지 확인합니다.
- 실행 도우미 변경: 실제 CLI의 정상 출력·상태 변화와 바뀐 실패 조건을 재현합니다. HTML 등 표현 자원 이동은 이전/이후 출력 바이트를 비교하고, 표현 동작이 달라지면 해당 browser/app verifier를 사용합니다.
- 근거는 실행 위치·revision·명령·실제 exit·관찰 결과와 함께 확인한 worktree 상태 루트의 `evidence/`에 둡니다. 구문 검사나 reviewer 의견을 런타임 실행 증거로 바꾸지 않습니다. 수행하지 못한 것은 `Unverifiable`로 남깁니다.

## 배포 라이선스와 고지

릴리즈마다 저장소와 개별 스킬의 배포 파일을 기준으로 확인합니다. 스킬이나 자원을 추가·이동·제거하거나 고지를 정리하는 변경에서도 영향받는 패키지에 같은 절차를 적용합니다.

1. 제3자 자료를 배포하는 스킬마다 루트의 `THIRD_PARTY_NOTICES.txt` 한 곳에서 필요한 라이선스 원문과 저작권 고지를 찾을 수 있는지 확인합니다. 저장소와 스킬 자체의 라이선스는 `LICENSE` 또는 `LICENSE.txt`에 둡니다. 코드 헤더나 자산 옆에서 라이선스가 요구하는 고지도 확인합니다.
2. 제3자 고지마다 고정한 upstream 리비전과 라이선스 조건을 현재 배포 파일 및 이동·삭제 이력에 대조합니다. 복사·번역·각색해 함께 배포하는 문구, 코드, 템플릿과 자산에는 필요한 라이선스·저작권·`NOTICE`를 보존합니다. 다른 패키지로 옮긴 자료는 새 배포본에 해당 고지가 포함되는지 확인합니다.
3. 관련 원본이나 각색물이 배포본에서 모두 빠졌거나 설계 참고만 했음이 확인되면 해당 고지를 제외합니다. 참고한 출처와 리비전은 출처 문서나 Git 이력에서 추적할 수 있게 합니다. 근거가 부족하면 고지를 보존하고 미확인 범위를 기록합니다.
4. 이름을 통일하거나 중복을 정리한 뒤 실제 설치되는 스킬 폴더에서 통합 고지와 링크를 확인합니다. 이동 전후의 고유 저작권·출처 표시와 법적 본문을 대조합니다. 생성물이 글꼴 파일 등 제3자 저작물을 함께 배포하는 경우 해당 라이선스가 요구하는 고지가 배포본에 포함되는지 확인합니다.

## 배포 스킬과 설치 안내 검수

- Codex 목록에서 `skills:tk-*` 형식으로 표시되도록 `agents/openai.yaml`의 `interface.display_name`을 생략합니다. 호스트가 `SKILL.md`의 `name`을 사용하도록 두고, 한국어 설명은 `interface.short_description`에 씁니다. 위 기본 명령으로 전체 스킬의 표시명 재정의 여부를 검사합니다.
- 스킬의 호출 정책이나 표기, README의 설치 명령이나 지원 환경을 바꾸거나 스킬을 폐기하면 [스킬별 실행 확인](docs/release-checklist-skill-specific.md#배포-스킬과-설치-안내)의 해당 항목을 함께 읽고 따릅니다.
- 실제 사용자 환경의 갱신도 요청받았으면 반영 후 `tk-update`가 출력하는 설치본 대조 결과가 모두 같음이고 커밋과 스킬 수가 최종 리비전과 맞는지 확인합니다. 필수 의존성도 최종 리비전과 대조합니다. 퇴역 스킬을 정리하는 경우 제거 명령이 성공한 뒤에도 공용 사본, 호스트 링크와 설치 장부를 확인합니다. 필요할 때 설치하는 외부 도구의 상태는 필수 스킬 의존성과 구분해 보고합니다.

## 문서와 반영

- 모든 스킬의 `argument-hint`와 `## 사용법`을 [ADR 0028](docs/adr/0028-cli-style-skill-arguments.md)에 맞춥니다. 기본 `validate` 검사가 사용법 누락과 구문 불일치를 검사합니다.
- 하위 명령이나 플래그를 바꾸면 같은 변경에 대체 진입점 또는 폐기 안내를 넣고 `git grep -n -F '<이전 키워드>' -- skills README.md`로 기존 안내를 확인합니다.
- 사용자 환경에 남는 설정값, 파일이나 확장을 폐기하면 같은 변경에서 [정리 후보 표](skills/tk-update/scripts/retired_items.py)에 추가합니다. 격리 홈에서 남은 항목이 있을 때만 표시되고 파일이 그대로인지, 지정한 설정 키만 지워지는지 확인합니다.
- README와 사용법이 가리키는 사용자 진입 파일이 Git checkout 또는 설치된 스킬 컬렉션에 배포되는지 확인합니다. 격리 설치에서 변경된 스킬의 `--help` 출력이 `## 사용법`과 일치하고 업무 실행이 시작되지 않는지 확인합니다.
- 공개 스킬 추가·삭제·이름·호출 방식·역할이 달라지면 README 카탈로그와 설치 문서를 함께 갱신합니다. 내부 구현만 바뀌면 의례적인 README 수정이나 변경 manifest를 만들지 않습니다.
- README에는 짧은 소개, 설치, 사용자 진입점과 대표 워크플로, 스킬 카탈로그 및 참고 링크를 둡니다. 상세 동작과 권한의 정본은 각 `SKILL.md`와 해당 참조입니다.
- 정확한 전체 변경 범위에 대한 독립 리뷰, 필요한 보정과 최종 기능 확인을 마칩니다.
- `origin/main`을 fresh fetch하여 최신 변경을 보존하고, 최종 통합본에 영향을 주는 검증을 다시 실행합니다.
- 승인된 범위만 commit하고 작업 트리 상태를 확인합니다. 원격 발행은 정확한 사용자 승인 범위에서만 수행하며, 이 체크리스트는 push/merge/force 권한을 부여하지 않습니다.

일반 작업과 릴리스 확인은 로컬에서 수행합니다. CI나 임시 GitHub Actions로 우회하지 않습니다. 2026-11-08 승인한 Dependabot 보안 PR 전용 검사와 patch 자동 병합만 예외로 둡니다.
