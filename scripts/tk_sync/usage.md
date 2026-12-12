# TigerKit 설치 유지보수 참고

<a id="terminal-command"></a>
일상 설치와 갱신은 [README](../../README.md#설치)와 [tk-update](../../skills/tk-update/SKILL.md)를 따릅니다.

<a id="user-guidance"></a>
공통 사용자 지침의 등록과 갱신은 [tk-update의 사용자 공통 지침](../../skills/tk-update/SKILL.md#사용자-공통-지침)을 참고합니다.

<a id="upgrade-and-retirement"></a>
## 업그레이드 계획과 구 사본 보관

승인된 신뢰 checkout에서 `python3 -B scripts/skill_dependencies.py plan --help`, `check --help`, `retire --help`로 기존 도우미의 인수를 확인합니다. `plan --upgrade`는 `--root`와 `--source`에 같은 깨끗한 Git checkout을 받습니다. 설치를 적용한 뒤 같은 checkout을 지정한 `check --root`로 설치 사본과 전체 의존성의 파일을 확인합니다.

`retire`에 같은 호스트·범위와 [폐기 목록](retired-skills.json)의 ID, 필요한 `--replacement`, 같은 파일시스템에서 스킬 탐색 범위 밖에 있는 `--backup`을 지정해 `--preview`를 실행합니다. 대체 ID가 있으면 실행 중인 도우미와 같은 Git checkout을 `--root`로 지정합니다. 미리보기의 출처·후보와 대체 지문·남은 소비자·백업 위치를 확인한 뒤 별도로 승인받습니다. 승인한 범위의 `--preview`를 `--approval <미리보기 지문>`으로 바꿔 적용합니다. `preserved`에 남은 사본과 일부 이동 실패는 출력에 적힌 원래 경로와 백업을 비교합니다. 복구 시 승인을 받은 뒤 백업 사본을 비어 있는 원래 위치에 돌려놓습니다. [현재 이전 순서](../../MIGRATION.md#sync-handoff)
