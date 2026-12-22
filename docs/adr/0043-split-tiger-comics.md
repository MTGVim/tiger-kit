# ADR 0043 · 만화와 캐릭터 엔진을 tiger-comics로 분리한다

상태 · 2026-12-23 채택. [ADR 0037](0037-comics-and-character-engines.md)을 대체합니다.

## 배경

ADR 0037은 외부에서 엔진을 쓰거나 독립된 출시 일정이 필요해지면 분리를 검토하기로 했습니다. 만화만 쓰려는 사람도 TigerKit의 질문, 글쓰기와 HTML 전달 스킬을 함께 설치해야 했습니다. 작은 그림을 고쳐도 TigerKit 전체의 배포 검사를 거쳤습니다. `tiger-audio`는 이미 독립 CLI로 설치하고 갱신합니다.

## 결정

- 만화와 캐릭터 엔진은 [MTGVim/tiger-comics](https://github.com/MTGVim/tiger-comics)에서 개발하고 배포합니다. 한 저장소에서 CLI와 `tiger-comics` 스킬을 함께 제공합니다. 스킬은 CLI로 그림을 만들며 TigerKit 없이 동작합니다.
- 캐릭터와 만화를 두 저장소로 나누지 않습니다. 만화 엔진이 캐릭터를 바로 불러오므로, 나누면 두 버전의 조합을 따로 검증해야 합니다. ADR 0037에서 검토한 `tiger-char` 분리는 진행하지 않습니다.
- TigerKit에서 `tk-comics`와 `tk-char`를 제거합니다. TigerKit 스킬로 대체하지 않으므로 [퇴역 목록](../../scripts/tk_sync/retired-skills.json)의 대체 스킬은 비워 둡니다.
- TigerKit 스킬은 당분간 `tiger-comics`를 사용하지 않습니다. `tk-explain`은 도식으로 설명하고, 만화는 사용자가 요청했을 때만 받은 그림이나 `tk-image`로 만든 그림을 넣습니다.
- PR 변경을 만화로 그려 전용 댓글에 올리는 기능은 옮기지 않고 폐기합니다. PR의 화면 변화는 [전후 비교 이미지와 움직이는 비교](../../skills/tk-pr-open/references/media-evidence.md)로 보여 줍니다.

## 옮긴 것과 뺀 것

대본의 모듈과 함수 이름을 유지했습니다. 예시 11편의 SVG, PNG와 WebP 42개, 모든 캐릭터의 방향과 옷을 조합한 시트가 분리 전 출력과 바이트까지 같습니다. 캐릭터 작업실에서도 같은 조작으로 같은 코드와 SVG를 얻었습니다.

작업실과 심화편 HTML은 TigerKit의 문서 빌더 대신 작은 자체 틀로 만듭니다. 그래서 TigerKit 페이지의 피드백 도구는 들어가지 않습니다. 에셋 갤러리와 단편집 HTML도 옮기지 않았습니다. 필요하면 [분리 직전 소스](https://github.com/MTGVim/tiger-kit/tree/b8d5ab8255a993224c63938a22587a243ae2288c/skills)에서 볼 수 있습니다.

## 결과와 재검토 조건

만화를 쓰려면 CLI와 스킬을 따로 설치해야 합니다. 대신 TigerKit 설치본이 작아지고 만화 엔진을 독립적으로 바꿀 수 있습니다. PR 만화를 다시 찾는 요청이 이어지면 TigerKit에 엔진을 되돌리지 않고 `tiger-comics` 스킬에 추가하는 방안을 먼저 검토합니다.
