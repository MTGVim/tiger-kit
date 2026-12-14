# main 반영 전 확인

이 저장소는 Agent Skills와 실제 설치 도우미를 배포합니다. 저장소 전용 테스트 suite, eval catalog,
문구 잠금 검사와 릴리즈 비교 framework는 유지하지 않습니다. 제거한 파일과 과거 검증 근거는 Git 이력에서
확인할 수 있습니다. 이 정책은 스킬이 사용자의 다른 프로젝트에서 요구하는 TDD·리뷰·검증을 면제하지 않습니다.

## 기본 명령

저장소 루트에서 승인된 Python 환경을 사용합니다. 메타데이터 검사는 `Python 3.9+`와 `PyYAML`이 필요하며
없으면 자동 설치하지 않고 중단합니다.

```bash
python3 scripts/skill_dependencies.py validate \
  --root . --catalog scripts/tk_sync/install-catalog.json
# Codex 표시명 재정의 검사
python3 - <<'PYTHON'
from pathlib import Path
import yaml

for path in sorted(Path('skills').glob('tk-*/agents/openai.yaml')):
    metadata = yaml.safe_load(path.read_text(encoding='utf-8')) or {}
    if 'display_name' in (metadata.get('interface') or {}):
        raise SystemExit(f'{path}에서 interface.display_name을 제거하세요.')
print('Codex 스킬 표시명 검사 통과')
PYTHON
(
  pycache_dir=$(mktemp -d) || exit
  trap 'rm -rf -- "$pycache_dir"' EXIT
  PYTHONPYCACHEPREFIX="$pycache_dir" python3 -m compileall -q skills scripts
)
find skills -type f \( -name '*.mjs' -o -name '*.js' \) \
  -exec bash -c 'for file; do node --check "$file" || exit; done' bash {} +
git diff --check
# 확장자별 파일명 규칙: 위반 시 exit 1
python3 - <<'PY'
import re
import subprocess
from pathlib import PurePosixPath

paths = subprocess.check_output(['git', 'ls-files', '-z']).decode('utf-8').split('\0')
patterns = {
    '.py': re.compile(r'[a-z0-9]+(?:_[a-z0-9]+)*\.py'),
    **{ext: re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*' + re.escape(ext))
       for ext in ('.js', '.mjs', '.css', '.html', '.json')},
}
bad = [path for path in paths if path and (pat := patterns.get(PurePosixPath(path).suffix))
       and not pat.fullmatch(PurePosixPath(path).name)]
if bad:
    raise SystemExit('파일명 규칙 위반:\n' + '\n'.join(bad))
print('파일명 규칙: PASS')
PY
```

`dependencies.json`을 바꿨으면 동일한 실제 설치 도우미로 bundled catalog를 갱신한 후 위 검사를 실행합니다.

```bash
python3 scripts/skill_dependencies.py build-catalog \
  --root . --output scripts/tk_sync/install-catalog.json
```

## 파일명 변경과 참조 검증

- [ADR 0008](docs/adr/0008-unify-source-filenames.md)에 따라 **저장소 전체 Git 추적 파일**을 검사합니다. `.py`는 `snake_case`, `.js`·`.mjs`·`.css`·`.html`·`.json`은 `kebab-case`입니다. 추가 점·밑줄·대문자 등 위반이 있으면 `main` 반영을 중단합니다. 고정 파일명 예외는 근거와 범위를 먼저 문서화합니다.
- 이름을 바꾼 파일마다 과거 경로 참조가 남았는지 `git grep -n -F '<이전 파일명>' -- .`으로 확인합니다. 결과가 있으면 서로 다른 소유자의 동명 파일인지 실제로 확인합니다. 새 파일의 정확한 경로 존재, Python·JS import, 설치·패키징 명령과 생성물의 상대 자원을 확인합니다.
- 변경된 Markdown 상대 링크는 원본 파일 위치를 기준으로 해석하여 대상 파일과 `#anchor`를 확인합니다. 파일명 검사나 문자열 검색만으로 링크·런타임 검증을 대신하지 않습니다. 실제 빌드와 실행이 불가능하면 미검증으로 보고하고 통과를 선언하지 않습니다.

## 변경에 맞는 실행 확인

- 영상 제작 도구를 바꾸면 새 설치와 기존 지침 갱신에서 기본 경로, 예전 저장값과 명시적 선택을 확인합니다. 대표 장면의 로컬 3D 모듈, 구간 렌더와 외부 WAV 조립, 자막 동기와 합성 고지를 확인합니다.

- 점진 감사 변경 시 격리 저장소에서 두 worktree의 장부 공유, 축별 격리와 기존 버그 ID 유지, 삭제·복귀한 근거와 렌즈 간 중복, 중단 후 재개, 의존 파일 변경에 따른 재검토, 독립 유효표 부족과 중복 판정, 잠금 충돌 및 오래된 쓰기 거부를 확인합니다.

- 위임 티어와 추천 변경 시 기존 대응표 보존, Visual 프로필 생성과 대응표 해제 후 Top 복귀와 worktree 정책 우선순위를 확인합니다. 공급사별 후보 격리, 출시일 누락과 동점, 추가 비용의 중앙값과 급증 경계, 후보 부족을 검사합니다. 현행 지수·구버전·Deprecated·미측정과 과거 조회일의 처리, Top 기본값과 Standard 하한·비용·시간 선택, 비교 화면의 Google 기준점을 대조합니다. 추천표에서 세 공급사와 연결 표시, 버전·effort, 단일 추천 열, Visual에만 표시하는 `↳ 대안 모델`과 변경 없는 Light 생략을 확인합니다.

- PR 만화 변경 시 기존 대본의 렌더를 이전 빌더와 대조하고, 새 보드·구획 배지·pair·가변 높이와 375px 미리보기를 확인합니다. `build.py --check`로 컷 참조와 제목·코드 폭 오류가 함께 표시되는지 확인합니다. 발행 흐름은 로컬 대본과 만화 검수, 일반 발행 승인 한 번과 접힌 GFM 블록의 원본 URL 및 표시 너비를 확인합니다.
- 공통 `yolo`를 변경하면 모든 스킬의 첫 인자와 도움말, 본문·인용·`--` 뒤의 단어, 필수 입력 누락과 기존 기본 동작을 비교합니다. 같은 요청의 자동 호출·위임에서만 판단 방식을 이어받고, 기존 권한과 읽기 전용 경계를 지키는지 확인합니다. 주제 없는 영상, 주제가 있는 영상의 음성 인계, 일반·자율 브레인스토밍, Sweep 보고·일부 차단·기존 승인을 대조합니다.
- `yolo`에서 복구 가능한 설치·모델·설정과 비용·권한·타인에게 미치는 영향을 구분합니다. 비동기 온콜의 중간 승인·거절·무응답과 동기 전용 도구를 대조합니다. Jira 게시만 보류한 채 위임받은 Draft를 여는 경우를 확인합니다.
- 실행 보고서의 다섯 항목과 하위 작업 취합, 산출물별 미처리 사항을 확인합니다. 대상별 불릿에서 조치와 결과가 연결되는지, 검증 한계와 실제 남은 일이 구분되는지 확인합니다. Git 안팎에서 한 세션의 서로 다른 스킬 요청 누적, 하위 호출 취합, 다른 세션 분리, 중복 요청과 본문 충돌, 잠금·기존 파일·링크 충돌 및 읽기 전용 대체 보고를 확인합니다. 이전 스킬별 보고서와 일반 요청의 권한이 보존되는지 확인합니다.
- `tk-develop yolo` 변경 시 명시 호출과 본문 언급, 로컬 기본 경로를 구분합니다. 단일 신규 Draft의 대상과 범위, 테스트 실패 차단, 검증 근거와 만화 첨부, 브라우저 검증 대기의 PR별 재개와 읽기 전용 보고, 부분 발행 복구를 확인합니다. T3 Code에서는 PR을 연결한 뒤에도 스레드 상태를 자동으로 변경하지 않는지 확인합니다.
- 질문 기준을 바꾸면 요청한 가역적 로컬 수정의 한 줄 안내와 결과 보고, 질문 도구의 한 번에 한 결정, 답변 후 남은 결정 재검토, 되묻기와 새 지시, 승인 분리, 도구가 없거나 취소된 경우의 보류를 확인합니다. 호출 스킬과 배포용 공통 지침에 이전 채팅 질문이나 일괄 질문 지시가 남았는지 검사합니다. 브레인스토밍의 미결 우선순위와 이미 맡긴 세부 사항, 독립 TTS와 영상 내레이션의 선호 재사용, 승인된 준비와 추가 비용 발생을 각각 비교합니다. 하위 스킬에서 같은 승인을 다시 받거나 조회·제안만 요청한 사용자에게 적용을 요구하지 않는지 확인합니다.
- 지침 변경: 바뀐 본문 전체와 참조 진입 조건을 읽고, 이전 동작·필요한 분기·건너뛸 분기·승인/실패 경계를 비교합니다.
- 외부 도구가 필요한 작업을 바꾸면 조사와 기획 전에 하위 스킬의 실행 환경까지 확인하는지 검수합니다. 스킬은 설치됐지만 모델이 없는 경우, 첫 도구가 없어도 나머지 누락을 찾는 경우, 기존 파일만 써서 합성이 필요 없는 경우를 대조합니다. 진단 명령의 종료 코드와 출력 상태를 함께 확인하고 승인 전 설치나 생성이 없는지 확인합니다.
- 한국어 명세: `SKILL.md` 본문과 패키지 참조 Markdown의 자연어 제목·실행 지침이 한국어 정본인지 확인합니다. ID·경로·명령·코드·기계 판독 문자열·직접 인용·라이선스 등은 [ADR 0005](docs/adr/0005-korean-skill-instructions.md)의 원문 유지 예외를 따릅니다. 지침 작성 언어와 사용자가 지정한 출력 언어를 혼동하지 않습니다.
- 설치·공통 자원 변경: 격리된 대상에 실제 dependency closure를 복사 설치하고 source checkout 없이 명령·자원 읽기를 확인합니다. 소유자 누락·식별 불일치·안전하지 않은 경로는 해당 작업을 중단해야 합니다. 사용자 설치본은 검증 대상으로 덮어쓰지 않습니다.
- 공통 사용자 지침 갱신 변경: 배포 패키지의 안내 명령을 격리 홈에서 실행해 기존 관리 구역만 갱신되는지 확인합니다. 최초 등록, 읽기 전용 미리보기, 사용자 편집 보존, 변경 파일 백업과 갱신 실패 후 재시도를 확인합니다.
- 부트스트랩 변경: checkout 없는 격리 홈에서 진입 문서의 직접 설치, 갱신 미리보기·승인 적용, 선택형 alias 설정과 기존 셸 설정 백업을 확인합니다. 스킬과 alias의 공용 실행 파일이 필요한 공식 파일만 내려받는지, 받은 파일 검증이 실패하면 적용을 중단하는지 확인합니다.
- 설치 이전 변경: 알려진 두 기준과 혼합 설치에서 유지 ID의 업그레이드와 구 사본 보관을 각각 실행합니다. 수정·미확인·소비자·거절·symlink와 부분 이동·복구에서 실제 경로와 바이트를 확인합니다. 새 설치 확인 및 정확한 승인 범위를 보존합니다.
- 공통 자원 경로: 글쓰기 기준과 검사기는 `tk-writing`, HTML 자산과 빌더·전달 도우미는 `tk-explain`, 검증 제공자 레지스트리와 설정 도우미는 `tk-verify` 설치본에서 확인합니다. 문서 링크·CLI 예제·직접 의존성·번들 카탈로그가 같은 소유자를 가리키는지 확인합니다.
- 라이선스 중복 정리: 파일별 고유 완전 고지, 저작권·attribution과 다른 법적 본문을 전후 비교합니다. 독립 배포 패키지 사이의 필요한 고지는 제거하지 않습니다.
- 실행 도우미 변경: 실제 CLI의 정상 출력·상태 변화와 바뀐 실패 조건을 재현합니다. HTML 등 표현 자원 이동은 이전/이후 출력 바이트를 비교하고, 표현 동작이 달라지면 해당 browser/app verifier를 사용합니다.
- 근거는 실행 위치·revision·명령·실제 exit·관찰 결과와 함께 확인한 worktree 상태 루트의 `evidence/`에 둡니다. 구문 검사나 reviewer 의견을 런타임 실행 증거로 바꾸지 않습니다. 수행하지 못한 것은 `Unverifiable`로 남깁니다.

## 배포 스킬과 설치 안내 검수

- Codex 목록에서 `skills:tk-*` 형식으로 표시되도록 `agents/openai.yaml`의 `interface.display_name`을 생략합니다. 호스트가 `SKILL.md`의 `name`을 사용하도록 두고, 한국어 설명은 `interface.short_description`에 씁니다. 위 기본 명령으로 전체 스킬의 표시명 재정의 여부를 검사합니다.
- 스킬의 호출 정책이나 표기를 바꾸면 `SKILL.md`의 `description`, Codex의 `agents/openai.yaml` 표시 문구와 README 카탈로그를 함께 대조합니다. 각 호스트에서 자동 호출이 꺼진 설명에만 `[user]`를 표시합니다. `disable-model-invocation`과 `allow_implicit_invocation`은 호출 동작을 바꾸는 요청이 있을 때 수정합니다.
- README의 설치 명령이나 지원 환경을 바꾸면 안내한 명령을 격리 홈에서 실행합니다. 비대화형 명령은 표준 입력 없이 실행해 확인 질문이 없는지, 선택한 호스트마다 안내된 심볼릭 링크가 만들어지는지, 카탈로그의 필수 스킬이 모두 있는지 확인합니다. 변경본을 검증할 때 원격 주소 대신 로컬 소스를 썼다면 그 차이를 기록합니다. 실행하지 못한 플랫폼은 미검증으로 표시합니다.
- 스킬을 폐기하면 README의 카탈로그와 예시, 활성 스킬의 참조, 설치 카탈로그, 기존 설치본 정리에 쓰는 퇴역 정책을 함께 확인합니다. 깨끗한 설치에서 빠졌는지와 기존 설치에서 정리가 필요한지는 각각 확인합니다.
- 실제 사용자 환경의 갱신도 요청받았으면 반영 후 호스트별 설치 파일과 필수 의존성을 최종 리비전과 대조합니다. 퇴역 스킬을 정리하는 경우 제거 명령이 성공한 뒤에도 공용 사본, 호스트 링크와 설치 장부를 확인합니다. 필요할 때 설치하는 외부 도구의 상태는 필수 스킬 의존성과 구분해 보고합니다.

## 문서와 반영

- 모든 스킬의 `argument-hint`와 `## 사용법`을 [ADR 0028](docs/adr/0028-cli-style-skill-arguments.md)에 맞춥니다. 기본 `validate` 검사가 사용법 누락과 구문 불일치를 검사합니다.
- 하위 명령이나 플래그를 바꾸면 같은 변경에 대체 진입점 또는 폐기 안내를 넣고 `git grep -n -F '<이전 키워드>' -- skills README.md`로 기존 안내를 확인합니다.
- README와 사용법이 가리키는 사용자 진입 파일이 Git checkout 또는 설치된 스킬 컬렉션에 배포되는지 확인합니다. 격리 설치에서 변경된 스킬의 `--help` 출력이 `## 사용법`과 일치하고 업무 실행이 시작되지 않는지 확인합니다.
- 공개 스킬 추가·삭제·이름·호출 방식·역할이 달라지면 README 카탈로그와 설치 문서를 함께 갱신합니다. 내부 구현만 바뀌면 의례적인 README 수정이나 변경 manifest를 만들지 않습니다.
- README에는 짧은 소개, 설치, 사용자 진입점과 대표 워크플로, 스킬 카탈로그 및 참고 링크를 둡니다. 상세 동작과 권한의 정본은 각 `SKILL.md`와 해당 참조입니다.
- 정확한 전체 변경 범위에 대한 독립 리뷰, 필요한 보정과 최종 기능 확인을 마칩니다.
- `origin/main`을 fresh fetch하여 최신 변경을 보존하고, 최종 통합본에 영향을 주는 검증을 다시 실행합니다.
- 승인된 범위만 commit하고 작업 트리 상태를 확인합니다. 원격 발행은 정확한 사용자 승인 범위에서만 수행하며, 이 체크리스트는 push/merge/force 권한을 부여하지 않습니다.

일반 작업과 릴리스 확인은 로컬에서 수행합니다. CI나 임시 GitHub Actions로 우회하지 않습니다. 2026-11-08 승인한 Dependabot 보안 PR 전용 검사와 patch 자동 병합만 예외로 둡니다.
