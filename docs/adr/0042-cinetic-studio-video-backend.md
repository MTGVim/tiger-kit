# ADR 0042 · 새 영상의 기본 도구를 Cinetic Studio로 변경

상태 · 2026-12-23 채택. ExplainRoo 유지와 되돌리기는 [ADR 0046](0046-end-explainroo-support.md)에서 종료

## 배경

[2026-12-14 결정](0033-motionmaxxing-video-backend.md#상태) 뒤로 새 영상은 ExplainRoo 0.6.2로 만들었습니다. ExplainRoo에는 화면 렌더에 쓰지 않는 음성 모델과 게시 연동이 함께 들어 있고, 한국어 프로젝트를 거부해 음성을 따로 조립합니다. npm `latest`는 0.6.2이고 0.7.0부터 0.11.0까지의 변경은 [병합되지 않은 PR](https://github.com/vincentsch/explainroo/pull/55)에 있습니다.

2026-12-22에 같은 소재 5편을 두 도구로 만들었습니다. 블라인드 채점은 동률이었습니다. 다섯 편의 제작 시간은 ExplainRoo 52분 13초, Cinetic Studio 72분 21초였고 API 정가 비용은 각각 $15.78, $17.64였습니다. Cinetic Studio의 품질이 더 낫다는 근거는 아닙니다. 사용자는 별도 시험 기간 없이 기본값을 바꾸고, 결과가 별로면 되돌리기로 했습니다. [이슈 592](https://github.com/MTGVim/tiger-kit/issues/592)

## 결정

- 새 설명·소개·캐릭터 애니메이션의 기본 화면 도구는 [cinetic-studio 고정 커밋](https://github.com/Leonxlnx/cinetic/tree/3f7836b6b7b49f09c4b9768d8930b1ca8004164b/skills/cinetic-studio)입니다. 영상 프로젝트마다 복사하고 지문을 확인합니다. 같은 저장소의 Cinetic 2 Remotion 키트와 플러그인 설치는 쓰지 않습니다.
- 한국어 음성, 음악, 효과음은 `tk-audio`와 Supertonic 3를, 자막·합성 고지·음원 대조는 기존 조립기를 유지합니다.
- 3D는 필요한 장면만 그 편의 프로젝트에서 만듭니다. 공용 3D 엔진 캐시는 두지 않습니다.
- 기존 ExplainRoo 프로젝트는 원래 도구로 수정합니다. 제품 검증 녹화와 PR 영상 경로는 바꾸지 않습니다.
- [ADR 0029](0029-motion-backend-explainroo.md)와 [ADR 0033](0033-motionmaxxing-video-backend.md)의 기본 도구 배정을 대체합니다. 명시적 도구 선택과 편집 가능한 타임라인 경로는 유지합니다.

## 되돌리기

[ExplainRoo로 되돌리기](https://github.com/MTGVim/tiger-kit/blob/3859fc7f344eeae0f09912db52146c77391c9b78/skills/tk-video/references/explainroo-rollback.md)에 영상 한 편, 사용자 설정, TigerKit 기본값의 방법을 한 표로 모았습니다. 코드의 기본값은 [make_film_project.py](../../skills/tk-video/references/video/scripts/make_film_project.py)의 `DEFAULT_BACKEND` 한 곳입니다.

## 알려진 제약

- 고정한 `skia-python` 144.1에서 Cinetic의 글자 배치를 그대로 쓰면 공백 뒤 글자가 밀리고 마지막 글자가 사라집니다. 프로젝트의 `film.py`가 보정합니다. 버전을 올릴 때 공백이 있는 한글 문장으로 다시 확인합니다.
- 화면을 CPU로 그립니다. 메시가 많거나 반사·물리 계산이 필요한 3D에는 ExplainRoo와 Three.js가 더 알맞을 수 있습니다.
- 글자 겹침과 화면 밖으로 나간 요소를 찾는 자동 검사가 없어 장면마다 스틸을 직접 봅니다.
