# ExplainRoo로 되돌리기

Cinetic Studio 결과가 마음에 들지 않으면 필요한 범위만 되돌립니다. 이미 만든 프로젝트는 어느 경우든 원래 도구로 수정합니다.

| 범위 | 방법 |
| --- | --- |
| 이번 영상 | 요청에 “ExplainRoo로”라고 적습니다. 제작자는 `make_film_project.py`에 `--backend explainroo`를 붙이고 [ExplainRoo 절차](motion/explainroo.md)를 따릅니다. |
| 내 컴퓨터의 새 영상 | 사용자 설정 `~/.config/tigerkit/settings.json`의 `evidenceMedia.explainerRenderer`를 `"explainroo"`로 저장합니다. 저장은 [승인 절차](media-preferences.md#approved-save-only)를 따르고, 필드를 지우면 기본값으로 돌아갑니다. |
| TigerKit 기본값 | [make_film_project.py](video/scripts/make_film_project.py)의 `DEFAULT_BACKEND`를 `"explainroo"`로 바꾸고 아래 문서의 기본 도구 이름을 함께 고칩니다. |

TigerKit 기본값을 되돌릴 때 고칠 문서는 [제작 경로](backend-selection.md)의 첫 항목, [tk-video](../SKILL.md)의 `description`과 기본 도구 문장, [미디어 설정](media-preferences.md)의 `explainerRenderer` 대체값과 마지막 문단, [Cinetic](motion/cinetic.md)과 [ExplainRoo](motion/explainroo.md) 문서의 첫 문단, `tk-update`가 설치하는 공통 지침 `TK.md`의 모션 문장, 저장소 README의 스킬 표와 모션 안내, `MIGRATION.md`의 「새 영상의 기본 도구 변경」 절입니다. 결정과 이유는 새 ADR에 남기고, 이전 ADR의 상태 문구가 새 ADR을 가리키게 합니다. 바꾼 뒤 `git grep -niE 'cinetic|explainroo'`로 남은 문구를 확인하고 `/tk-update`로 설치본에 반영합니다.
