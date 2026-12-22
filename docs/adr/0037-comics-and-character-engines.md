# ADR 0037 · 캐릭터와 만화 엔진의 배포 경계

상태 · 2026-12-23 [ADR 0043](0043-split-tiger-comics.md)으로 대체했습니다. 아래 내용은 당시의 결정입니다.

## 배경

PR 만화에서 쓰던 한글 식자와 말풍선을 일반 만화에서도 쓸 수 있었다. 캐릭터는 표정과 포즈, 시점, 옷, 소품을 조합한 SVG로 그렸다. 같은 인물을 여러 대본에서 재사용했고, 캐릭터만 따로 그릴 때는 글꼴과 컷 배치가 필요하지 않았다. 네 컷 만화와 세로 웹툰, 개념 설명 만화를 포함한 [일곱 대본](https://github.com/MTGVim/tiger-kit/tree/b8d5ab8255a993224c63938a22587a243ae2288c/skills/tk-comics/examples)을 배포 예시로 남긴다.

## 결정

[공통 자원의 단일 소유 원칙](0004-shared-reference-skills.md)과 [독립 호출 기준](0021-model-invocable-cross-skill-capabilities.md)에 따라 TigerKit에 두 스킬을 제공한다. 아래 화살표는 왼쪽이 오른쪽에 의존한다는 뜻이다. 글쓰기와 HTML 전달 등 공통 의존성은 각 스킬의 `dependencies.json`에 둔다.

```text
tk-comics → tk-char
```

- [tk-char](https://github.com/MTGVim/tiger-kit/blob/b8d5ab8255a993224c63938a22587a243ae2288c/skills/tk-char/SKILL.md)는 인물 속성, 의상, 소품, 손과 몸의 윤곽, 시점과 그리기 순서를 소유한다. Python만으로 독립 SVG와 시트를 만든다. 작업실과 만화 갤러리는 TigerKit 공용 문서 빌더로 조립하고 하단에서 피드백을 받는다.
- [tk-comics](https://github.com/MTGVim/tiger-kit/blob/b8d5ab8255a993224c63938a22587a243ae2288c/skills/tk-comics/SKILL.md)는 대본과 배역을 정하고 컷과 배경, 글자와 말풍선을 합성한다. 일반 만화와 PR 만화 모두 편집용 SVG를 보존하고 완성본은 무손실 WebP로 전달한다. 한글과 선의 경계를 그대로 유지하면서 파일 크기를 줄일 수 있다. 변환 도구가 없거나 WebP의 크기 제한을 넘으면 PNG를 쓴다.
- [PR·변경 설명 만화](https://github.com/MTGVim/tiger-kit/blob/b8d5ab8255a993224c63938a22587a243ae2288c/skills/tk-comics/references/pr-comics.md)는 사용자가 직접 요청하면 변경 근거와 전후 비교, 리뷰어용 플롯을 맡는다. 기존 JSON의 자세와 표정은 [대본 규격](https://github.com/MTGVim/tiger-kit/blob/b8d5ab8255a993224c63938a22587a243ae2288c/skills/tk-comics/references/pr-story.md)에 따라 새 배역에 맞춘다. Dee 전용 그림은 제외했다.

## 만화 엔진과 제작 지침의 역할

[저장소 공통 원칙](../../AGENTS.md#조사와-지침-경제성)에 따라 컷마다 반복하는 좌표 계산과 배치 검사는 엔진이 맡는다. 예를 들어 [카드 배열을 그리는 `lineup`](https://github.com/MTGVim/tiger-kit/blob/b8d5ab8255a993224c63938a22587a243ae2288c/skills/tk-comics/scripts/direction.py)에서 강조 카드 옆의 효과음이 말풍선 꼬리와 겹치면 엔진이 효과음 위치를 바꾼다. 반전을 어느 컷에서 드러낼지처럼 이야기의 흐름과 독자가 아는 정보에 따라 달라지는 판단은 제작 지침에서 다룬다.

## 설명 만화의 배치와 검수

[Comical-JS의 말풍선과 꼬리](https://github.com/BloomBooks/comical-js/blob/cfc6e537a76b1eb096a9f1029db7179e55b0ad47/src/bubble.ts)는 같은 층의 말풍선이 겹치면 경계를 합칠 수 있다. 기존 윤곽은 유지하고, 대화 순서와 화자 구분이 필요한 정적 만화에서는 겹침을 경고한다. 대화형 편집기와 Paper.js 런타임은 도입하지 않는다. [퀵정렬 대본](https://github.com/MTGVim/tiger-kit/blob/b8d5ab8255a993224c63938a22587a243ae2288c/skills/tk-comics/examples/quicksort.py)은 동일한 컷을 이미지와 선택형 심화 문서에 사용한다. HTML 제작은 작업실에서 사용하던 공용 문서 조립 함수를 재사용한다.

## 독립 배포를 다시 검토할 조건

처음부터 별도 저장소로 운영하는 방안도 검토했다. 현재 두 엔진은 별도 모델 다운로드 없이 같은 Python 환경에서 동작한다. 한 저장소에서 대본과 에셋을 함께 검증하면 버전 조합과 설치 단계를 줄일 수 있다.

영상이나 외부 도구가 캐릭터 엔진을 실제로 사용하거나, 외부 의상 팩과 독립된 출시 일정이 필요해지면 캐릭터 엔진을 먼저 `tiger-char`로 분리하는 방안을 검토한다. 이때 [캐릭터 코드](https://github.com/MTGVim/tiger-kit/blob/b8d5ab8255a993224c63938a22587a243ae2288c/skills/tk-char/scripts/tigerchar.py)와 [그림 부품](https://github.com/MTGVim/tiger-kit/tree/b8d5ab8255a993224c63938a22587a243ae2288c/skills/tk-char/scripts/tkchar)은 TigerKit 없이 실행할 수 있어야 한다. 작업실의 공용 HTML 처리와 제작 지침은 TigerKit에 남길 수 있다.

분리 전에는 저장한 인물 속성, 얼굴 중심 좌표, 앞뒤 가림과 양손 위치를 같은 입력에서 대조한다. 이름으로 속성을 뽑는 규칙이 달라질 수 있으므로 장기 보관할 인물은 `person()`의 반환값을 함께 저장한다. 영상에는 인물과 자세를 먼저 공유하고, 중간 동작과 입 모양은 따로 검증한다. 만화 엔진은 일곱 대본의 출력과 이전 PR 대본의 읽기 호환성을 확인한 뒤 독립 배포 여부를 판단한다.

## 컷의 크기와 간격은 장면마다 정한다

[WEBTOON 제작 안내서 12쪽](https://webtoons-static.pstatic.net/creator101/en/pdf/Creators-Resource-Handbook-Updated.pdf#page=12)의 컷 크기와 여백, [CLIP STUDIO의 장면 구성 가이드](https://www.clipstudio.net/en/comics-manga/comic-creation/)의 시점과 거리 변화를 한 대본에서 조합한다. 같은 이야기 안에서도 표정은 크게 당기고, 순서나 크기를 비교할 때는 같은 축에 나란히 놓는다. 여백은 반응을 기다리거나 시간이 흐르는 자리에 쓴다. 정형 컷과 웹툰을 별도 형식으로 나누면 장면을 섞기 어렵다.

[Comic Layout CAD](https://github.com/francescoperchiazzi/comic-layout-cad/tree/1bf9affed1c60eeac4d0c63587d5395a8a3fe621)의 사선 경계와 볼록성 검사, [sticky-fig](https://github.com/namuan/sticky-fig/tree/d01d2d7288d41ac37c03dd006cecdc729314a631)의 그림 부품 조합을 참고했다. 인쇄 규격과 편집기를 도입하지 않고 기존 SVG 레이어 위에 구현했다. 잘라 낼 영역과 경계 위에 남길 대사를 분리해 의도한 연출과 실수를 구별한다. 글자 영역 검사는 근삿값을 쓰므로 최종 그림에서도 확인한다.

[연출 함수](https://github.com/MTGVim/tiger-kit/blob/b8d5ab8255a993224c63938a22587a243ae2288c/skills/tk-comics/references/direction.md)는 인물, 대사와 카드 상태를 받아 좌표·크기·꼬리·간격을 정한다. 특수한 장면만 직접 배치한다. 제작량을 비교할 때는 같은 네 컷의 [기존 대본](https://github.com/MTGVim/tiger-kit/blob/b8d5ab8255a993224c63938a22587a243ae2288c/skills/tk-comics/examples/quicksort.py)과 [단축 대본](https://github.com/MTGVim/tiger-kit/blob/b8d5ab8255a993224c63938a22587a243ae2288c/skills/tk-comics/examples/compact.py)에서 제목과 설정부터 본편 끝까지 같은 범위를 센다. 대본 길이만으로 전체 세션 비용을 판단할 수 없다.

## 소개 자료

![TigerKit Comics](https://raw.githubusercontent.com/MTGVim/tiger-kit/b8d5ab8255a993224c63938a22587a243ae2288c/skills/tk-comics/assets/logo.svg)

[토비 말풍선 심벌](https://github.com/MTGVim/tiger-kit/blob/b8d5ab8255a993224c63938a22587a243ae2288c/skills/tk-char/assets/logo.svg)과 [글자를 포함한 로고](https://github.com/MTGVim/tiger-kit/blob/b8d5ab8255a993224c63938a22587a243ae2288c/skills/tk-comics/assets/logo.svg)는 글꼴 설치 없이 열리는 SVG다. 아래 그림은 작업실에서 쓰는 [표지 원본 SVG](https://github.com/MTGVim/tiger-kit/blob/b8d5ab8255a993224c63938a22587a243ae2288c/skills/tk-comics/assets/cover.svg)를 렌더한 [PNG](../comics/cover.png)다.

![톰과 다섯 친구가 모인 갤러리 표지](../comics/cover.png)

[처음 제공된 캐릭터 콘셉트 원본](../comics/concept.png)은 디자인 배경을 설명할 때 사용한다. 그림 속 역할은 초기 예시이며 실제 배역은 대본마다 달라진다. 별도 프로젝트의 README에 옮길 때는 원본과 로고의 사용 범위, [글꼴과 라이브러리 고지](https://github.com/MTGVim/tiger-kit/blob/b8d5ab8255a993224c63938a22587a243ae2288c/skills/tk-comics/THIRD_PARTY_NOTICES.txt)를 함께 확인한다.
